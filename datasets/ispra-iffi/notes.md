# ispra-iffi — Note

## Fonte
- API REST IdroGEO: `https://idrogeo.isprambiente.it/api`
- Specifica OpenAPI: `https://idrogeo.isprambiente.it/api/`
- Aggiornamento dichiarato: giornaliero (non versionato).
- Endpoint usati: `/iffi/italia`, `/iffi/regioni`, `/iffi/province`,
  `/iffi/province/{uid}` (107 province).

## Scope e grano
Si parte dal **dettaglio provinciale (107 province)** + riepilogo Italia
usato come controllo di quadratura; le regioni vengono aggregate in mart.
Le province sono il compromesso 20/80: ~108 richieste piccole (~170 KB di
dettagli) contro 7.899 richieste per i comuni e l'export eventi che è un
flusso enorme con geometrie (non adatto alla pipeline).

L'API espone anche `/iffi/comuni`, `/iffi/comuni/{id}`, `/iffi/macroregioni/{id}`
e `/iffi/export/frane_eventi_databili`: non usati qui. L'export contiene solo
frane/eventi con almeno una data certa/incerta e geometrie GeoJSON (EPSG:32632);
è un prodotto GIS separato, non la fonte dei totali di inventario.

## Verifica di additività
Lo script somma le 107 province e confronta con `/iffi/italia` su:
totali scalari, `frane_stats` per cod (12 tipi), `eventi_stats`, siti e
strumenti di monitoraggio, `frane_monitorate_stats`. Se non torna fallisce.

Verificato in sede di probe:
- Piemonte: 8 province = regione (37.786 frane, stessi 12 codici, monitorate
  445, eventi 110, siti 387, foto 893, ...);
- Trieste: 6 comuni = provincia (110 frane, stessi codici, eventi 2, foto 69).

## Raw / clean / mart
- **RAW**: CSV long `livello, uid, cod_reg, regione, cod_prov, nome, metrica,
  chiave, valore`; entità `italia` (1) e `provincia` (107); metriche scalari,
  `frane_tipo` (chiave=cod 0-11), `eventi_anno` (chiave=anno),
  `siti_tipo`/`siti_strumento` (chiave=cod), `frane_monitorate_tipo`.
- **CLEAN**: stessi 9 campi tipizzati — `VARCHAR` per `livello`, `regione`,
  `nome`, `metrica`, `chiave`; `INTEGER` per `uid`, `cod_reg`, `cod_prov`;
  `BIGINT` per `valore`.
- **MART**:
  - `mart_italia` — colonne storiche invariate (compatibilità dashboard);
  - `mart_regioni` — colonne storiche invariate (aggregate province);
  - `mart_province` — riepilogo 107 province (frane, monitorate, eventi, siti,
    documenti, foto, video, webcam, segnalazioni, itinerari);
  - `mart_frane_tipo` — provincia × cod tipo frana;
  - `mart_eventi_anno` — provincia × anno;
  - `mart_siti_monitoraggio` — provincia × tipo (`sito`/`strumento`) × cod.

## Quirks
- L'API può restituire `eventi_stats`, `siti_monitoraggio_stats`,
  `frane_monitorate_stats` = `null`: lo script salta le liste assenti e la
  quadratura usa 0.
- `frane_monitorate_stats` risulta `null` nelle risposte campione; il campo è
  gestito se popolato (`frane_monitorate_tipo`).
- Discrepanza nota della fonte: `frane_monitorate` Italia/regioni = 1.079,
  somma province = 1.080 (Emilia-Romagna: regione 110, somma province 111).
  Lo script la registra come warning non bloccante; `mart_province` somma le
  province (1.080).
- Gli errori HTTP/JSON sono fail-fast (niente più `nr_frane=0` su errore).
- Il dettaglio `frane_stats` ha 12 codici (0-11), anche con valore 0: sono
  mantenuti nel raw/clean/mart.

## Esecuzione
```bash
TOOLKIT_ALLOW_SCRIPT_SOURCE=1 toolkit run --config datasets/ispra-iffi/dataset.yml
```
Fetch: ~108 richieste HTTP, pochi secondi; output long ~5-6K righe.
