# ispra-urban — Note

## Fonte
- Endpoint SPARQL: `https://dati.isprambiente.it/sparql`
- Graph: `https://w3id.org/italia/env/ld/urban/{year}/`
- Ontologia: `w3id.org/italia/env/onto/top/`

## Struttura RDF
Ogni indicatore è un nodo con:
- `rdfs:label` bilingue (IT+EN) — filtrato con `lang(?label) = 'it'`
- `top:hasValue` → valueNode → `top:value` (stringa numerica)
- `top:hasUnitOfMeasure` → UoM URI

## URI pattern
```
.../urban/indicator/00201_{istat}_{indicator}_{year}
```
- `00201`: prefisso catalogo
- `istat`: codice ISTAT — **non sempre un comune**: 6 cifre = comune
  (es. `001272` = Torino), 3 cifre = provincia, 2 cifre = regione
- `indicator`: codice indicatore (es. `ur2242`, `ur77`, `ur13`)
- `year`: anno (es. 2018)

## Anni disponibili
Anni con dati verificati (26): 1970, 1982, 1990, 1991, 1995, 1998,
2000-2018, 2019 (parziale, ~2.4K righe). 1999 esiste nel catalogo ma il
grafo è vuoto; non è più interrogato dallo script.

## Volume
~48-27.068 righe/anno (clean totale: 205.044). 151 comuni distinti (6 cifre),
125 province e 20 regioni; 468 indicatori, 39 unità di misura.
(il codice `istat` nel URI NON è sempre un comune — vedi `livello` nel clean).

## Quirks
- Il codice ISTAT nel URI è a lunghezza variabile: 6 = comune, 3 = provincia,
  2 = regione. La colonna `livello` nel clean lo esplicita.
- Non sono ~600 comuni: i comuni distinti (6 cifre) sono 151.
- Diverse unità di misura: n, t, %, si/no, n*10+6, n/h, kg/inh, ecc. —
  una media unica dei valori NON è interpretabile.
- Le label RDF contengono virgole (`0=NO,1=SI`): in `clean.read` serve
  `quote: '"'`, altrimenti DuckDB (con `columns`/`skip`) non rileva le quote
  entro il `sample_size` e perde le 3.598 righe `uom=0=no1=yes` (2010-2019).
- Il dataset è molto ampio: serve paginazione SPARQL (pages=10, step=5000)

## Chiave clean

`clean.validate.primary_key`: `[codice_istat, livello, indicatore, anno]` — 205.044 righe, 0 duplicati.
