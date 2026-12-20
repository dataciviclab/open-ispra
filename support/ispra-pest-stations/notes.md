# ispra-pest-stations — Note

Anagrafica **punti di campionamento** pesticidi ISPRA dal graph `pest/`
(endpoint `dati.isprambiente.it/sparql`), 2018-2021.

## Cosa contiene
- `feature_uri`: URI della feature (punto di campionamento, es.
  `.../place/feature/00106_13gwc_m12s_2021`);
- `station_id`: slug completo dopo il prefisso numerico e prima dell'anno
  (es. `13gwc_m12s`, `05swit051030_at`, `13gwava11p`); può contenere underscore;
- `station_key`: chiave canonica `lower` + solo `[a-z0-9]` per il join con
  `ispra-pest` (`13gwava11p`, `05swit051030at`, `13gwc_m12s` → `13gwcm12s`);
- `lat`, `lon`: coordinate WGS84;
- `label`: etichetta italiana con il nome stazione (es. `13GWC-M12(S)`).

18.986 punti (2018: 4.775; 2019: 4.959; 2020: 4.388; 2021: 4.864).

## Perché è cambiato
La versione precedente:
- prendeva `segs[1]` dello slug, troncando gli ID con underscore
  (`13gwc_m12s` → `13gwc`, `05swit051030_at` → `05swit051030`);
- deduplicava per `station_id + year`, collassando 2.479 punti e perdendo
  feature/label.

Ora ogni feature è una riga, lo slug è completo e `station_key` permette il
join canonico con `ispra-pest`.

## Esecuzione
```bash
TOOLKIT_ALLOW_SCRIPT_SOURCE=1 toolkit run --config support/ispra-pest-stations/dataset.yml
```
