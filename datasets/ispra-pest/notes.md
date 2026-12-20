# ispra-pest — Note

## Fonte
- Endpoint SPARQL: `https://dati.isprambiente.it/sparql`
- Graph: `https://w3id.org/italia/env/ld/pest/{year}/` (2018-2021)
- Indicatori: `pest_{stazione}_{metrica}_{sostanza}_{anno}`
- Anagrafica stazioni: `support/ispra-pest-stations`

## Cosa contiene il grafo e cosa teniamo
Il grafo 2021 ha 2.912.663 indicatori su **16 metriche** (soglie EQS, LOQ,
livelli di contaminazione, conteggi, concentrazioni) e **due matrici**
(acque sotterranee `gw` ~60%, superficiali `sw` ~40%).

Questo dataset tiene solo il nucleo di misura/conteggio:

| Metrica sorgente | Significato | Uso nel clean |
|---|---|---|
| `cmax` (`gwcmax`/`swcmax`) | Concentrazione Massima (µg/l) | `concentrazione_max_ug_l` |
| `cavg` (`gwcavg`/`swcavg`) | Concentrazione Media (µg/l, solo dove esposta) | `concentrazione_media_ug_l` |
| `msrs` (`gwmsrs`/`swmsrs`) | Numero di misure | `n_misure` |
| `posmsr` (`gwposmsr`/`swposmsr`) | Numero di misure positive | `n_misure_positive` |

Fuori scope: `aa-eqs`/`mac-eqs` (soglie EQS per sostanza, non misure di
stazione), `loq` (limite di quantificazione), `contlevs` (livello di
contaminazione 0-2). Se serviranno, vanno in mart/tabelle separate, non
mescolate alle concentrazioni.

## Schema
- **RAW long**: `station_id, anno, matrice, sostanza_cod, metrica, valore,
  unita_misura, identifier` (matrice: `sotterranea`/`superficiale`; metrica:
  `cmax`/`cavg`/`msrs`/`posmsr`; unità `ug_l` o `numero`).
- **CLEAN wide**: una riga per `anno × matrice × stazione × sostanza`:
  `station_id, station_key, anno, matrice, sostanza_cod, cas_number,
  concentrazione_max_ug_l, concentrazione_media_ug_l, n_misure,
  n_misure_positive`.
  - `station_key` = `lower` + solo `[a-z0-9]` (es. `13GWAVA11(P)` →
    `13gwava11p`): join canonico con `ispra-pest-stations`;
  - `cas_number` è valorizzato solo se `sostanza_cod` ha formato CAS
    (`N-NN-N`); per aggregati (`SMM_1`, `RAGGR_2`) resta NULL e si usa
    `sostanza_cod`;
  - `concentrazione_media_ug_l` è NULL se la fonte non espone `cavg`;
  - 15.023 combinazioni (tutte acque superficiali) hanno `concentrazione_max_ug_l`
    NULL ma `concentrazione_media_ug_l` valorizzata: la fonte espone solo `cavg`.
- **MART**:
  - `mart_sintesi`: anno × matrice (stazioni, sostanze, misurazioni,
    positive, % positive, media `cmax` sui positivi);
  - `mart_sostanze`: anno × matrice × sostanza;
  - `mart_stazioni`: anno × matrice × stazione con `station_key`.

## Quirks / parsing
- L'identificatore ha stazione e sostanza che possono contenere underscore
  (`14SWI015_018_SS_3_T_01`, `SMM_1`, `RAGGR_2`): lo script ancora la regex
  sui codici metrica noti `(gw|sw)(cmax|cavg|msrs|posmsr)`.
- Molti valori sono 0 (non rilevato): restano nel dato; `n_misure` e
  `n_misure_positive` permettono di distinguere assenza/positive.
- Il fetch è filtrato in SPARQL sulle 4 metriche: nel 2021 ~1,26M righe
  (43% del grafo) invece di 2,9M; `cmax` da solo ~410k combinazioni.
- `station_id` conserva il formato sorgente (es. `13GWAVA11(P)`); il join con
  l'anagrafica stazioni va fatto su `station_key` (`lower` + solo `[a-z0-9]`,
  già presente in entrambi i dataset; join verificato su 18.986/18.986 coppie
  stazione/anno).
- `ispra-pest` ha 7.725 `station_id` distinti ma 7.724 `station_key`: le
  varianti sorgente `06SWITA0619SP_CANEO` e `06SWITA0619SP-CANEO` collassano
  sulla stessa chiave canonica.

## Esecuzione
```bash
TOOLKIT_ALLOW_SCRIPT_SOURCE=1 toolkit run --config datasets/ispra-pest/dataset.yml
```
- Run completo 2026-12-20: **4m50s** (fetch **279s**, 4 anni, 48 pagine filtrate;
  4.662.852 righe raw) → CLEAN **1.535.406 righe** (pivot da long a wide; il
  "drop 67%" è la compressione 4 metriche → 1 riga, non perdita) → MART
  22.184 righe (sintesi 8, sostanze 3.190, stazioni 18.986).
- Join con `ispra-pest-stations` via `station_key + anno`: **100%** delle coppie
  stazione/anno di pest (18.986/18.986).
- Il collo di tempo resta il server: ~6 s/pagina da 100k, anche con filtro.
