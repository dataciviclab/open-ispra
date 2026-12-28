# open-ispra

Dati ambientali dell'Istituto Superiore per la Protezione e la Ricerca Ambientale — acque, suolo, mari, pesticidi, frane — in formato aperto e pronto per l'analisi.

## Perché questi dati

ISPRA coordina il Sistema Nazionale di Protezione dell'Ambiente, ma i dati ambientali italiani sono distribuiti su piattaforme eterogenee: SPARQL endpoint, XLSX, CSV, REST API. Questo repo li raccoglie, normalizza e rende interrogabili in un unico posto.

## Cosa contengono

| Dataset | Righe | Periodo | Copertura | Fonte |
|---|---|---|---|---|
| `rmn` — Livello idrometrico | 11.2M | 2014-2022 | 36 stazioni costiere | SPARQL + CSV |
| `pest` — Pesticidi acque | 1.53M | 2018-2021 | 7.725 stazioni, 488 sostanze, 2 matrici | SPARQL |
| `urban` — Qualità urbana | 205K | 1970-2019 | 151 comuni, 468 indicatori | SPARQL |
| `bathw` — Balneazione | 185K | 1990-2025 | 5.865 siti | SPARQL |
| `consumo-suolo` — Suolo consumato | 87K | 2012-2024 | 7.896 comuni | XLSX |
| `iffi` — Frane Italia | 5.571 | Snapshot | 721K frane, 20 regioni, 107 province | REST API |

## Esempi di domande

- Come cambiano i livelli del mare lungo le coste italiane? (**rmn**)
- Quante stazioni di monitoraggio rilevano pesticidi nelle acque? (**pest**)
- Quali comuni hanno i tassi di consumo suolo più alti? (**consumo-suolo**)
- Com'è la qualità dell'acqua di balneazione nella mia zona? (**bathw**)
- Quante frane ci sono nella mia regione? (**iffi**)

## Come accedere

### DuckDB (consigliato)

```python
import duckdb
con = duckdb.connect()
# Esempio: trend livello mare Venezia
con.execute("""
    SELECT anno, ROUND(AVG(livello), 4) AS media
    FROM 'out/data/mart/ispra_rmn/2023/mart_sintesi.parquet'
    WHERE station_id = 'venezia'
    GROUP BY anno ORDER BY anno
""").fetchdf()
```

### MCP del Lab (`dataciviclab`)

I dataset pubblicati si interrogano con il server MCP `dataciviclab`
([dcl-mcp](https://github.com/dataciviclab/dcl-mcp)):

```python
find("<tema>")          # trova dataset e slug
explore("ispra_bathw")       # colonne, anni, marts, gcs_path
gcs_query("ispra_bathw", "SELECT * FROM _data LIMIT 10")
```

`_data` è il parquet clean del dataset; per i mart aggiungi `layer="mart"`.

### Parquet diretto

I file clean e mart sono in `out/data/` in formato Parquet, leggibili da qualsiasi tool (pandas, Polars, DuckDB, DataExplorer).

## Approfondimenti

- [Discussioni del Lab](https://github.com/dataciviclab/dataciviclab/discussions)
- [Dataset ISPRA nel Source Observatory](https://github.com/dataciviclab/source-observatory)

## Partecipa

- **Hai trovato un dato mancante?** [Apri una Discussion](https://github.com/dataciviclab/dataciviclab/discussions)
- **Vuoi aggiungere un dataset ISPRA?** Segui la guida in `CONTRIBUTING.md`
- **Hai un'analisi su questi dati?** Pubblicala su `data-explorer`

## Struttura

```
datasets/<slug>/
├── dataset.yml       contratto pipeline
├── sql/
│   ├── clean.sql     RAW → CLEAN
│   └── mart_*.sql    CLEAN → MART
├── scripts/          fetch script (se type: script)
└── notes.md

support/<slug>/       anagrafiche usate dai dataset principali
scripts/              utility per probing SPARQL
```

## Licenza

Dati: CC BY 4.0 (fonti ISPRA), salvo il dataset IFFI distribuito con CC BY-SA 4.0. Codice: MIT.
