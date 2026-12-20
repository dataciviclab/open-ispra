# ispra-rmn — Note

## Fonte
- Endpoint SPARQL: `https://dati.isprambiente.it/sparql`
- Graph: `https://w3id.org/italia/env/ld/rmn/`
- File: `https://rep.isprambiente.it/file/rmn/{stazione}_hydrometric_{YYYYMM}.csv`
- 36 stazioni costiere; catalogo hydrometric 5.138 URL.

## Scope: solo livello idrometrico (hydrometric)
Il grafo RMN espone anche altri 5 sensori (`waterTemp`, `airTemp`, `rh`,
`airPres`, `wind`) ma il dataset pubblicato copre **solo `hydrometric`**:
è il parametro più solido e il nucleo mareografico (20/80). Gli altri sensori
restano fuori scope (eventuale dataset separato futuro).

- Header CSV: `UTC;Level`
- Unità: **centimetri (cm)** — dal DataSchema RMN
  (`hydrometriclevel_2` → `hasUnitOfMeasure centimetro`).
- Frequenza tipica: 10 minuti (campioni 2014/2018: ~4.460 righe/mese).
- Decimali con **punto** (`10.5`): usare `cast_double`, **non**
  `normalize_italian_number` (che trasforma `10.5` in `105`).

## Copertura reale hydrometric (audit HEAD 2026-12-20)
Audit completo su 30.411 URL del grafo (tutti i 6 sensori; dettagli in
`_local/dossiers/toolkit/script-source-contract-2026-12/source_profiles/RMN_AVAILABILITY_AUDIT.md`):

- hydrometric: **2.714 file 200 / 5.138 dichiarati** (~290 MB).
- **2010-2013: 0 file** (il catalogo dichiara URL ma il server dà 404).
- 2014: 432/432 (36 stazioni × 12 mesi).
- 2015-2018: buchi mensili/per stazione (2015 323, 2016 201, 2017 203, 2018 194).
- 2019-2021: quasi completi (365, 422, 430 file).
- 2022: solo gennaio-aprile (144 file); 2023: 0 file.
- Stazioni con 12/12 mesi in tutti gli anni 2014-2021: **9**
  (Ancona, Carloforte, Civitavecchia, Catania, Imperia, Lampedusa,
  Reggio Calabria, Trieste, Venezia).

## Quirks
- **404**: il grafo elenca URL che il server non serve più; lo script
  considera i 404 come file mancanti (contati nel log) e fallisce su errori
  diversi (5xx/rete/header inatteso/valore non numerico).
- **Timestamp `24:00:00`**: presente in alcuni file storici (es. airPres
  Ancona 2010; gestito in generale) → normalizzato al giorno dopo `00:00:00`.
- **Valori `NA`**: scartati dallo script e conteggiati nel log.
- I valori del livello sono relativi allo zero locale della stazione, non
  un datum assoluto: confronti tra stazioni sulla media sono descrittivi.
- L'issue #4 (“cambio protocollo 2014” + `era`) è un artefatto del vecchio
  fetch misto dei 6 sensori: qui il 2014 non è un break di protocollo; la
  serie hydrometric parte nel 2014 perché prima non esistono file.

## Schema
- RAW: `station_id, anno, mese, timestamp_utc, livello` (dal 2026-12)
- CLEAN: stessi campi tipizzati (`anno`/`mese` INTEGER, `livello` DOUBLE,
  `timestamp_utc` TIMESTAMP)
- MART: `mart_stazioni` (per stazione), `mart_sintesi` (per stazione × anno),
  colonne `media_livello`/`min_livello`/`max_livello`/`std_livello` in cm.

## Esecuzione
```bash
TOOLKIT_ALLOW_SCRIPT_SOURCE=1 toolkit run --config datasets/ispra-rmn/dataset.yml
```
Fetch hydrometric completo: ~2,7k file scaricabili su ~5,1k URL (~290 MB);
preferire la pipeline CI post-merge. Per prove locali usare `--max-files`/`--workers`
sul solo script.

## Chiave clean e `occorrenza`

`clean.validate.primary_key`: `[station_id, timestamp_utc, occorrenza]`. La fonte ha 685 coppie `(station_id, timestamp_utc)` con due letture diverse di `livello`; `occorrenza` = `ROW_NUMBER()` su `(station_id, timestamp_utc)`, ordinata per `livello`, è un identificativo tecnico di riga, non un ranking, e preserva tutte le 11.217.681 righe.
