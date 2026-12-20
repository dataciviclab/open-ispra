#!/usr/bin/env python3
"""Fetch ISPRA RMN (Rete Mareografica Nazionale) — solo livello idrometrico.

Query SPARQL per le URL dei CSV mensili RMN, filtra il solo sensore
`hydrometric` (header `UTC;Level`, unità cm dal DataSchema) e produce un
unico CSV con una riga per osservazione.

I 404 del catalogo (molti URL non esistono più sul server) vengono contati
come file mancanti e riportati nel log finale; errori di rete/HTTP diversi
da 404, header inattesi o valori non numerici fanno fallire lo script.

Uso: python fetch_rmn.py [output_path] [--max-files N] [--workers N]
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta

WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, WORKSPACE)

from lab_connectors.http import HttpClient
from lab_connectors.http.sparql import execute_sparql

ENDPOINT = "https://dati.isprambiente.it/sparql"
SPARQL_QUERY = """SELECT ?url ?label WHERE {
  GRAPH <https://w3id.org/italia/env/ld/rmn/> {
    ?s <https://w3id.org/italia/env/onto/top/hasDownloadURL> ?url .
    ?s rdfs:label ?label .
    FILTER(lang(?label) = 'it')
  }
} LIMIT 50000"""

SENSOR = "hydrometric"
EXPECTED_HEADER = ("UTC", "Level")
MISSING_TOKENS = {"", "NA", "N/A"}
MAX_WORKERS = 20
FIELDNAMES = ["station_id", "anno", "mese", "timestamp_utc", "livello"]


def _val(binding):
    if isinstance(binding, dict):
        return binding.get("value", "")
    return str(binding) if binding else ""


def parse_filename(url: str):
    """Estrae (station_id, sensore, anno, mese) da .../rmn/{station}_{sensore}_{YYYYMM}.csv."""
    fname = url.rsplit("/", 1)[-1]
    if not fname.endswith(".csv"):
        return None
    base = fname[:-4]
    parts = base.split("_")
    if len(parts) < 3:
        return None
    station_id = parts[0]
    sensor = "_".join(parts[1:-1])
    ym = parts[-1]
    if len(ym) != 6 or not ym.isdigit():
        return None
    return station_id, sensor, ym[:4], ym[4:]


def download_csv(client, url, station_id, year, month):
    """Scarica un CSV hydrometric RMN e ritorna (ok, rows, skipped_missing).

    ok=False indica un 404 (file non disponibile sul server): non è un errore
    fatale, viene conteggiato come missing.
    """
    result = client.get(url)
    if result.response is None:
        raise RuntimeError(f"HTTP request failed: {result.err}")
    status = result.response.status_code
    if status == 404:
        return False, [], 0
    if status != 200:
        raise RuntimeError(f"HTTP {status}")

    lines = result.response.text.splitlines()
    if not lines:
        raise ValueError("CSV vuoto")

    header = tuple(c.strip().lstrip("\ufeff") for c in lines[0].split(";"))
    if header != EXPECTED_HEADER:
        raise ValueError(f"header inatteso {header}, atteso {EXPECTED_HEADER}")

    rows = []
    skipped_missing = 0
    for line_no, line in enumerate(lines[1:], start=2):
        if not line.strip():
            continue
        parts = line.split(";")
        if len(parts) != len(header):
            raise ValueError(f"riga {line_no}: {len(parts)} colonne, attese {len(header)}")
        timestamp = parts[0].strip()
        raw = parts[1].strip()
        if not timestamp:
            raise ValueError(f"riga {line_no}: timestamp vuoto")
        if timestamp.endswith(" 24:00:00"):
            # Alcuni file storici usano 24:00:00 per la mezzanotte del giorno dopo.
            next_day = datetime.strptime(timestamp[:10], "%Y-%m-%d") + timedelta(days=1)
            timestamp = next_day.strftime("%Y-%m-%d") + " 00:00:00"
        if raw.upper() in MISSING_TOKENS:
            skipped_missing += 1
            continue
        try:
            float(raw)
        except ValueError as exc:
            raise ValueError(f"riga {line_no}: valore non numerico {raw!r}") from exc
        rows.append((station_id, year, month, timestamp, raw))
    return True, rows, skipped_missing


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_path", nargs="?", default="raw_input.csv")
    parser.add_argument("--max-files", type=int, default=None)
    parser.add_argument("--workers", type=int, default=MAX_WORKERS)
    args = parser.parse_args()

    print("Fetching URLs from SPARQL...", file=sys.stderr, flush=True)
    t0 = time.time()
    bindings = execute_sparql(ENDPOINT, SPARQL_QUERY, timeout=120)
    urls = []
    skipped_urls = 0
    skipped_sensors = 0
    for b in bindings:
        url = _val(b.get("url"))
        parsed = parse_filename(url)
        if parsed is None:
            skipped_urls += 1
            continue
        station_id, sensor, year, month = parsed
        if sensor != SENSOR:
            skipped_sensors += 1
            continue
        urls.append((url, station_id, year, month))
    print(
        f"  {len(urls)} URL {SENSOR}, {skipped_sensors} altri sensori ignorati, "
        f"{skipped_urls} nomi non validi ({time.time() - t0:.1f}s)",
        file=sys.stderr,
    )

    if args.max_files is not None:
        urls = urls[: args.max_files]
        print(f"  Limitato a {len(urls)} file", file=sys.stderr)

    if not urls:
        print("Nessun URL da scaricare", file=sys.stderr)
        return 1

    print(
        f"Download di {len(urls)} file con {args.workers} worker...",
        file=sys.stderr,
        flush=True,
    )
    t0 = time.time()
    client = HttpClient(
        timeout=30,
        max_retries=3,
        use_session=True,
        user_agent="DataCivicLab-open-ispra/1.0",
    )

    total_rows = 0
    files_ok = 0
    files_missing = 0
    skipped_missing_values = 0
    errors = []

    with open(args.output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDNAMES)
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
            futures = {
                executor.submit(
                    download_csv, client, url, station_id, year, month
                ): url
                for url, station_id, year, month in urls
            }
            done = 0
            for future in as_completed(futures):
                url = futures[future]
                done += 1
                try:
                    ok, rows, skipped = future.result()
                except Exception as exc:  # noqa: BLE001 - raccogliamo e falliamo a fine
                    errors.append(f"{url}: {type(exc).__name__}: {exc}")
                    continue
                if not ok:
                    files_missing += 1
                    continue
                files_ok += 1
                skipped_missing_values += skipped
                writer.writerows(rows)
                total_rows += len(rows)
                if done % 500 == 0:
                    elapsed = time.time() - t0
                    print(
                        f"  {done}/{len(urls)} file; ok={files_ok} "
                        f"404={files_missing} righe={total_rows:,} ({elapsed:.0f}s)",
                        file=sys.stderr,
                        flush=True,
                    )

    elapsed = time.time() - t0
    print(
        f"  Completato in {elapsed:.0f}s: file_ok={files_ok}, "
        f"file_404={files_missing}, righe={total_rows:,}, "
        f"valori_mancanti={skipped_missing_values}",
        file=sys.stderr,
    )

    if errors:
        print(f"ERRORI ({len(errors)}):", file=sys.stderr)
        for err in errors[:20]:
            print(f"  {err}", file=sys.stderr)
        if len(errors) > 20:
            print(f"  ... altri {len(errors) - 20} errori", file=sys.stderr)
        return 1

    if total_rows == 0:
        print("Nessun dato recuperato!", file=sys.stderr)
        return 1

    print(f"Scritto: {args.output_path} ({total_rows:,} righe)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
