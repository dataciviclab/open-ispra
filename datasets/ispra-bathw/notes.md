# ispra-bathw — Note

## Fonte
- Endpoint SPARQL: `https://dati.isprambiente.it/sparql`
- Graph: `https://w3id.org/italia/env/ld/bathw/{year}/`
- Ontologia: `w3id.org/italia/env/onto/top/`
- 36 grafi annuali **1990-2025** (2026 non esiste nel grafo).

## Struttura RDF
Ogni indicatore è un nodo con:
- `rdfs:label` bilingue (IT+EN), filtrato `lang = 'it'`
- `top:hasValue` → valueNode → `top:value` (stringa)
- `top:hasUnitOfMeasure` → UoM URI (`.../quality` per la scala 0-4, `.../number`)

## URI pattern
```
.../bathw/indicator/{code}_{site_id}_{indicator}_{year}
```
- `code`: prefisso catalogo (es. 20201)
- `site_id`: identificativo sito balneazione (es. IT003013161002)
- `indicator`: tipo indicatore (`quality`)
- `year`: anno (es. 2025)

## Scala qualità (valore)
- 0 = Non classificato
- 1 = Eccellente
- 2 = Buona
- 3 = Sufficiente
- 4 = Scadente
- **`3p`** (solo 1990-2012): valore non numerico presente nella fonte; 6.129
  righe totali. La fonte non ne documenta il significato (l’etichetta è solo
  `3p Number`), quindi **non viene mappato**: in clean `valore_grezzo='3p'`,
  `valore` NULL, conteggiato in `non_numerico` nei mart. Le percentuali dei
  mart sono calcolate sui soli valori numerici (`COUNT(valore)`) e `totale_siti`
  include tutte le righe qualità.

## Anni disponibili
1990-2025 (**36 anni**, 184.738 indicatori totali). Nel 2013-2025 non c’è `3p`.
- 2013-2025: valori numerici coerenti con la fonte.
- 2025: 5.535 righe (ultimo anno).

## Schema
- **RAW**: `uri, label, value, uom, year`
- **CLEAN**: `codice_sito, indicatore, anno, valore_grezzo, valore, unita_misura`
  (`valore` DOUBLE, può essere NULL solo per `3p`)
- **MART**: `mart_sintesi` e `mart_sintesi_anno` con totale, categorie 0-4,
  `non_numerico`, percentuali su valori numerici.

## Quirks
- I label sono duplicati IT/EN: filtrati su italiano.
- Il graph bathw è piccolo (~5.500 indicatori/anno, `LIMIT 50000` non toccato).
- Nessun geodato: dati tabellari di qualità per sito.
- Lo script è fail-fast: un errore o un anno vuoto interrompe il fetch (niente
  RAW parziali silenziosi).

## Esecuzione
```bash
TOOLKIT_ALLOW_SCRIPT_SOURCE=1 toolkit run --config datasets/ispra-bathw/dataset.yml
```
Fetch 36 query SPARQL, ~40 s.

## Chiave clean

`clean.validate.primary_key`: `[codice_sito, indicatore, anno]` — 184.738 righe, 0 duplicati.
