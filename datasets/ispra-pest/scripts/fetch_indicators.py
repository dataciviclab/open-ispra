#!/usr/bin/env python3
"""Fetch ISPRA PEST — concentrazioni e conteggi misure (2018-2021).

Fonte: endpoint SPARQL dati.isprambiente.it, graph `pest/{year}/`.
Il grafo contiene 16 metriche per stazione × sostanza (soglie EQS, LOQ,
livelli di contaminazione, conteggi, concentrazioni). Questo script estrae
solo il nucleo utile:
  - `cmax`  Concentrazione Massima (µg/l)
  - `cavg`  Concentrazione Media (µg/l, presente solo dove la fonte la espone)
  - `msrs`  Numero di misure
  - `posmsr` Numero di misure positive

Output raw long: station_id, anno, matrice, sostanza_cod, metrica, valore,
unita_misura, identifier. La matrice deriva dal codice metrica (`gw` acque
sotterranee, `sw` acque superficiali).

Uso: python fetch_indicators.py [output_path] [--max-pages N] [--years 2021]
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys
import time
import urllib.parse

WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, WORKSPACE)

from lab_connectors.http import HttpClient  # noqa: E402

ENDPOINT = "https://dati.isprambiente.it/sparql"
GRAPH_BASE = "https://w3id.org/italia/env/ld/pest"
YEARS = [2018, 2019, 2020, 2021]
PAGE_SIZE = 100000
MAX_PAGES = 1000

FIELDNAMES = [
    "station_id",
    "anno",
    "matrice",
    "sostanza_cod",
    "metrica",
    "valore",
    "unita_misura",
    "identifier",
]

IDENTIFIER_RE = re.compile(
    r"^pest_(?P<station>.+?)_(?P<matrice>gw|sw)"
    r"(?P<metrica>cmax|cavg|msrs|posmsr)_"
    r"(?P<sostanza>.+)_(?P<anno>\d{4})$"
)

MATRICE = {"gw": "sotterranea", "sw": "superficiale"}


def build_query(graph: str, offset: int) -> str:
    return (
        "PREFIX top: <https://w3id.org/italia/env/onto/top/>\n"
        "SELECT ?identifier ?value ?uom WHERE {\n"
        f"  GRAPH <{graph}> {{\n"
        "    ?indicator top:identifier ?identifier .\n"
        "    ?indicator top:hasValue ?vn .\n"
        "    ?vn top:value ?value .\n"
        "    ?vn top:hasUnitOfMeasure ?uom .\n"
        "  }\n"
        '  FILTER(REGEX(STR(?identifier), "_(gw|sw)(cmax|cavg|msrs|posmsr)_"))\n'
        f"}} LIMIT {PAGE_SIZE} OFFSET {offset}"
    )


def fetch_page(client: HttpClient, graph: str, offset: int) -> list[dict[str, str]]:
    query = build_query(graph, offset)
    url = f"{ENDPOINT}?query={urllib.parse.quote(query)}"
    last_err: Exception | None = None
    for attempt in range(5):
        try:
            result = client.get(url, headers={"Accept": "text/csv"})
            if result.response is None:
                raise RuntimeError(f"HTTP request failed at offset {offset}: {result.err}")
            status = result.response.status_code
            if status != 200:
                raise RuntimeError(f"SPARQL HTTP {status} at offset {offset}")
            content_type = result.response.headers.get("content-type", "")
            text = result.response.text
            if "csv" not in content_type.lower() or text.lstrip().startswith("<"):
                raise RuntimeError(
                    f"risposta non CSV at offset {offset} (status={status}, "
                    f"content-type={content_type!r}): {text[:120]!r}"
                )
            reader = csv.DictReader(io.StringIO(text))
            if reader.fieldnames != ["identifier", "value", "uom"]:
                raise RuntimeError(f"CSV header inatteso: {reader.fieldnames}")
            return list(reader)
        except Exception as exc:  # noqa: BLE001 - retry su errori transitori server
            last_err = exc
            if attempt < 4:
                wait = 2.0 * (2 ** attempt)
                print(
                    f" [retry {attempt + 1}/4 offset {offset} tra {wait:.0f}s: {exc}]",
                    file=sys.stderr,
                    flush=True,
                )
                time.sleep(wait)
    raise RuntimeError(f"offset {offset}: {last_err}") from last_err


def unit_code(uom: str) -> str:
    u = (uom or "").lower()
    if "ug/l" in u or "ug_l" in u:
        return "ug_l"
    if "number" in u or "numero" in u:
        return "numero"
    return (uom or "").rsplit("/", 1)[-1]


def parse_row(row: dict[str, str], year: int):
    identifier = (row.get("identifier") or "").strip()
    match = IDENTIFIER_RE.match(identifier)
    if not match:
        raise ValueError(f"identifier non riconosciuto: {identifier!r}")
    parts = match.groupdict()
    if int(parts["anno"]) != year:
        raise ValueError(f"anno identifier {parts['anno']} != {year}: {identifier}")
    raw_value = (row.get("value") or "").strip()
    if raw_value.upper() in {"", "NA", "N/A"}:
        raise ValueError(f"valore mancante: {identifier}")
    try:
        float(raw_value)
    except ValueError as exc:
        raise ValueError(f"valore non numerico {raw_value!r}: {identifier}") from exc
    return (
        parts["station"],
        str(year),
        MATRICE[parts["matrice"]],
        parts["sostanza"],
        parts["metrica"],
        raw_value,
        unit_code(row.get("uom") or ""),
        identifier,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_path", nargs="?", default="raw_input.csv")
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--years", type=str, default=None)
    args = parser.parse_args()

    years = YEARS
    if args.years:
        years = [int(x.strip()) for x in args.years.split(",") if x.strip()]

    client = HttpClient(
        timeout=120,
        max_retries=2,
        user_agent="DataCivicLab-open-ispra/1.0",
        use_session=True,
    )

    total_rows = 0
    counts: dict[tuple[int, str], int] = {}
    t0 = time.time()

    with open(args.output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDNAMES)
        for year in years:
            graph = f"{GRAPH_BASE}/{year}/"
            print(f"  {year}...", end="", flush=True, file=sys.stderr)
            year_rows = 0
            page = 0
            while True:
                if args.max_pages is not None and page >= args.max_pages:
                    print(f" [stop max-pages={args.max_pages}]", file=sys.stderr)
                    break
                offset = page * PAGE_SIZE
                rows = fetch_page(client, graph, offset)
                if not rows:
                    print(f" fine ({year_rows:,} righe, {page} pagine)", file=sys.stderr)
                    break
                parsed_rows = []
                for row in rows:
                    parsed = parse_row(row, year)
                    parsed_rows.append(parsed)
                    key = (year, parsed[4])
                    counts[key] = counts.get(key, 0) + 1
                    year_rows += 1
                writer.writerows(parsed_rows)
                total_rows += len(parsed_rows)
                page += 1
                print(f" p{page}={len(rows)}", end="", flush=True, file=sys.stderr)
                if len(rows) < PAGE_SIZE:
                    print(
                        f" {year_rows:,} righe ({page} pagine, {time.time()-t0:.0f}s)",
                        file=sys.stderr,
                    )
                    break

    print(
        f"\nTotale: {total_rows:,} righe in {args.output_path} "
        f"({time.time()-t0:.0f}s)",
        file=sys.stderr,
    )
    for year in years:
        parts = []
        for metrica in ("cmax", "cavg", "msrs", "posmsr"):
            parts.append(f"{metrica}={counts.get((year, metrica), 0):,}")
        print(f"  {year}: " + " ".join(parts), file=sys.stderr)

    if total_rows == 0:
        print("Nessun dato recuperato!", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
