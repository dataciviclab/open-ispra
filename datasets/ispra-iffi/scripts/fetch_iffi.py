#!/usr/bin/env python3
"""Fetch ISPRA IFFI (Inventario Fenomeni Franosi) — riepiloghi Italia + province.

Fonte: IdroGEO API `https://idrogeo.isprambiente.it/api`.
Scarica:
  - `/iffi/italia` e `/iffi/regioni` (controllo e anagrafica nomi regione)
  - `/iffi/province` (elenco 107 province)
  - `/iffi/province/{uid}` per ogni provincia (riepilogo completo: frane per
    tipo, eventi per anno, siti di monitoraggio, documenti/foto/video/...)

Output: CSV long `livello, uid, cod_reg, regione, cod_prov, nome, metrica, chiave, valore`
con una riga per:
  - metrica scalare (frane_totali, frane_monitorate, eventi_totali, ...)
  - `frane_tipo` (chiave=cod tipo frana 0-11, valore=nr_frane)
  - `eventi_anno` (chiave=anno, valore=nr_eventi)
  - `siti_tipo` / `siti_strumento` (chiave=cod, valore=nr_siti)

Le regioni non vengono scaricate a parte: sono aggregate dalle province in
clean/mart. Alla fine lo script controlla che la somma delle province coincida
con `/iffi/italia` (totali, frane_tipo, eventi, siti) e fallisce se non torna.

Uso: python fetch_iffi.py [output_path]
"""

from __future__ import annotations

import csv
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from lab_connectors.http import HttpClient

API_BASE = "https://idrogeo.isprambiente.it/api"
MAX_WORKERS = 6

FIELDNAMES = [
    "livello",
    "uid",
    "cod_reg",
    "regione",
    "cod_prov",
    "nome",
    "metrica",
    "chiave",
    "valore",
]

SCALAR_FIELDS = [
    "frane_totali",
    "frane_monitorate",
    "eventi_totali",
    "siti_monitoraggio_totali",
    "documenti_totali",
    "foto_totali",
    "video_totali",
    "webcam_totali",
    "segnalazioni_totali",
    "itinerari_totali",
]

NESTED_FIELDS = [
    ("frane_stats", "frane_tipo", "cod", "nr_frane"),
    ("eventi_stats", "eventi_anno", "anno", "nr_eventi"),
    ("siti_monitoraggio_stats", "siti_tipo", "cod", "nr_siti"),
    ("siti_monitoraggio_strumstats", "siti_strumento", "cod", "nr_siti"),
    ("frane_monitorate_stats", "frane_monitorate_tipo", "cod", "nr_frane"),
]

log = logging.getLogger("fetch_iffi")


def api_get(client: HttpClient, path: str):
    url = f"{API_BASE}{path}"
    result = client.get(url, headers={"Accept": "application/json"})
    if result.response is None:
        raise RuntimeError(f"IdroGEO API request failed per {url}: {result.err}")
    status = result.response.status_code
    if status != 200:
        raise RuntimeError(f"IdroGEO API error {status} per {url}")
    try:
        return result.response.json()
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"IdroGEO API JSON non valido per {url}: {exc}") from exc


def _nested_map(entity: dict, field: str, key_field: str, value_field: str):
    items = entity.get(field)
    if not isinstance(items, list):
        return {}
    out = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        key = item.get(key_field)
        value = item.get(value_field)
        if key is None or value is None:
            continue
        out[key] = out.get(key, 0) + int(value)
    return out


def _region_name(province: dict, regions: dict) -> str:
    cod_reg = province.get("cod_reg")
    if cod_reg in regions:
        return regions[cod_reg]
    for crumb in province.get("breadcrumb") or []:
        if crumb.get("t") == "r" and crumb.get("name"):
            return crumb["name"]
    return ""


def _entity_rows(
    livello: str,
    entity: dict,
    *,
    cod_reg,
    regione: str,
    cod_prov,
    nome: str,
):
    rows = []
    uid = entity.get("uid")
    for field in SCALAR_FIELDS:
        if field in entity:
            value = entity.get(field)
            rows.append([
                livello,
                uid,
                cod_reg,
                regione,
                cod_prov,
                nome,
                field,
                "",
                0 if value is None else value,
            ])
    for field, metrica, key_field, value_field in NESTED_FIELDS:
        items = entity.get(field)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            key = item.get(key_field)
            value = item.get(value_field)
            if key is None or value is None:
                continue
            rows.append([
                livello,
                uid,
                cod_reg,
                regione,
                cod_prov,
                nome,
                metrica,
                key,
                value,
            ])
    return rows


def _validate_sums(italia: dict, provinces: list[dict]) -> tuple[list[str], list[str]]:
    errors = []
    warnings = []
    for field in SCALAR_FIELDS:
        expected = int(italia.get(field) or 0)
        got = sum(int(p.get(field) or 0) for p in provinces)
        if expected != got:
            msg = f"{field}: Italia={expected} somma province={got}"
            # Discrepanza nota della fonte (2026-12): frane_monitorate
            # Italia=1079, regioni=1079, province=1080 (Emilia-Romagna 110 vs 111).
            if field == "frane_monitorate":
                warnings.append(msg)
            else:
                errors.append(msg)

    for field, _metrica, key_field, value_field in NESTED_FIELDS:
        expected_map = _nested_map(italia, field, key_field, value_field)
        got_map: dict = {}
        for p in provinces:
            for key, value in _nested_map(p, field, key_field, value_field).items():
                got_map[key] = got_map.get(key, 0) + value
        keys = sorted(set(expected_map) | set(got_map), key=lambda x: str(x))
        for key in keys:
            expected = expected_map.get(key, 0)
            got = got_map.get(key, 0)
            if expected != got:
                errors.append(f"{field}[{key}]: Italia={expected} somma province={got}")
    return errors, warnings


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    output_path = sys.argv[1] if len(sys.argv) > 1 else "raw_input.csv"

    client = HttpClient(
        timeout=30,
        max_retries=3,
        user_agent="DataCivicLab-open-ispra/1.0",
        use_session=True,
    )

    t0 = time.time()
    log.info("Fetching /iffi/italia, /iffi/regioni, /iffi/province...")
    italia = api_get(client, "/iffi/italia")
    regioni = api_get(client, "/iffi/regioni")
    province = api_get(client, "/iffi/province")
    if not isinstance(province, list) or not province:
        raise RuntimeError("/iffi/province non ha restituito un elenco valido")
    if not isinstance(regioni, list) or not regioni:
        raise RuntimeError("/iffi/regioni non ha restituito un elenco valido")

    reg_map = {r.get("cod_reg"): r.get("nome", "") for r in regioni if r.get("cod_reg") is not None}
    log.info(
        "  Italia + %d regioni + %d province (%.1fs)",
        len(regioni),
        len(province),
        time.time() - t0,
    )

    # Dettaglio province in parallelo (client con session thread-local)
    details_by_uid = {}
    t1 = time.time()
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(api_get, client, f"/iffi/province/{p['uid']}"): p
            for p in province
        }
        done = 0
        for fut in as_completed(futures):
            p = futures[fut]
            try:
                details_by_uid[p["uid"]] = fut.result()
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(f"Provincia {p.get('nome')} (uid={p.get('uid')}): {exc}") from exc
            done += 1
            if done % 25 == 0 or done == len(province):
                log.info("  province %d/%d (%.1fs)", done, len(province), time.time() - t1)

    details = []
    for p in province:
        d = details_by_uid[p["uid"]]
        # arricchisce con codici/nome dell'elenco se assenti nel dettaglio
        if "cod_prov" not in d and "cod_prov" in p:
            d["cod_prov"] = p["cod_prov"]
        if "cod_reg" not in d and "cod_reg" in p:
            d["cod_reg"] = p["cod_reg"]
        if "nome" not in d and "nome" in p:
            d["nome"] = p["nome"]
        details.append(d)

    errors, warnings = _validate_sums(italia, details)
    for warn in warnings:
        log.warning("  ATTENZIONE quadratura non bloccante: %s", warn)
    if errors:
        log.error("Validazione somma province vs Italia FALLITA (%d differenze):", len(errors))
        for err in errors[:30]:
            log.error("  %s", err)
        if len(errors) > 30:
            log.error("  ... altri %d", len(errors) - 30)
        return 1

    rows = []
    rows.extend(
        _entity_rows(
            "italia",
            italia,
            cod_reg="",
            regione="",
            cod_prov="",
            nome=italia.get("nome", "Italia"),
        )
    )

    for d in sorted(details, key=lambda x: (int(x.get("cod_prov") or 0), int(x.get("uid") or 0))):
        cod_reg = d.get("cod_reg")
        rows.extend(
            _entity_rows(
                "provincia",
                d,
                cod_reg=cod_reg if cod_reg is not None else "",
                regione=_region_name(d, reg_map),
                cod_prov=d.get("cod_prov", ""),
                nome=d.get("nome", ""),
            )
        )

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDNAMES)
        writer.writerows(rows)

    log.info(
        "Scritto %s: %d righe (%d province, validazione Italia ok, %.1fs)",
        output_path,
        len(rows),
        len(details),
        time.time() - t0,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
