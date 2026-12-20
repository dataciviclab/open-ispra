#!/usr/bin/env python3
"""Fetch ISPRA pest stations (punti di campionamento) con coordinate — 2018-2021.

Output: una riga per feature (punto di campionamento) × anno:
  anno, feature_uri, station_id, station_key, lat, lon, label

Lo slug completo della stazione viene preservato (può contenere underscore);
`station_key` è la chiave canonica per il join con `ispra-pest`.
Uso: python fetch_stations.py [output_path]
"""

from __future__ import annotations

import csv
import os
import re
import sys

WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, WORKSPACE)

from lab_connectors.http.sparql import execute_sparql  # noqa: E402

ENDPOINT = "https://dati.isprambiente.it/sparql"
GRAPH_BASE = "https://w3id.org/italia/env/ld/pest"
YEARS = [2018, 2019, 2020, 2021]

QUERY = """
SELECT ?feature_uri ?label ?description ?lat ?lon WHERE {{
  GRAPH <{graph}> {{
    ?feature_uri a <https://w3id.org/italia/env/onto/place/Feature> .
    ?feature_uri <http://www.w3.org/2003/01/geo/wgs84_pos#lat> ?lat .
    ?feature_uri <http://www.w3.org/2003/01/geo/wgs84_pos#long> ?lon .
    OPTIONAL {{
      ?feature_uri <http://www.w3.org/2000/01/rdf-schema#label> ?label .
      FILTER(lang(?label) = 'it')
    }}
    OPTIONAL {{
      ?feature_uri <http://purl.org/dc/terms/description> ?description .
      FILTER(lang(?description) = 'it')
    }}
  }}
}} LIMIT 50000
"""

FIELDNAMES = ["year", "feature_uri", "station_id", "station_key", "lat", "lon", "label"]


def _val(binding):
    if isinstance(binding, dict):
        return binding.get("value", "")
    return str(binding) if binding else ""


def parse_feature(uri: str, year: int):
    """Da .../feature/{prefisso}_{slug}_{anno} estrae lo slug completo."""
    feature_id = uri.rsplit("/", 1)[-1]
    m = re.match(r"^[^_]+_(?P<slug>.+)_(?P<year>\d{4})$", feature_id)
    if not m:
        raise ValueError(f"feature_uri non riconosciuta: {uri}")
    if int(m.group("year")) != year:
        raise ValueError(f"anno feature {m.group('year')} != {year}: {uri}")
    station_id = m.group("slug")
    station_key = re.sub(r"[^a-z0-9]", "", station_id.lower())
    return feature_id, station_id, station_key


def main():
    output_path = sys.argv[1] if len(sys.argv) > 1 else "raw_input.csv"
    rows = []
    seen = set()

    for year in YEARS:
        graph = f"{GRAPH_BASE}/{year}/"
        print(f"  {year}...", end="", flush=True, file=sys.stderr)
        bindings = execute_sparql(ENDPOINT, QUERY.format(graph=graph), timeout=120)
        year_rows = 0
        for b in bindings:
            uri = _val(b.get("feature_uri"))
            try:
                feature_id, station_id, station_key = parse_feature(uri, year)
            except ValueError as exc:
                raise RuntimeError(str(exc)) from exc
            key = (year, feature_id)
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                "year": year,
                "feature_uri": uri,
                "station_id": station_id,
                "station_key": station_key,
                "lat": _val(b.get("lat")),
                "lon": _val(b.get("lon")),
                "label": _val(b.get("label")),
            })
            year_rows += 1
        print(f" {year_rows} punti", file=sys.stderr)

    if not rows:
        print("Nessun dato recuperato!", file=sys.stderr)
        sys.exit(1)

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nTotale: {len(rows)} righe -> {output_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
