-- ISPRA Pesticidi — CLEAN (wide: una riga per anno × matrice × stazione × sostanza)
-- Solo metriche di misura/conteggio: cmax, cavg, msrs, posmsr.
-- Le concentrazioni sono in µg/l (campi *_ug_l); i conteggi sono interi.
WITH base AS (
    SELECT
        normalize_string(station_id) AS station_id,
        cast_int(anno) AS anno,
        normalize_string(matrice) AS matrice,
        normalize_string(sostanza_cod) AS sostanza_cod,
        normalize_string(metrica) AS metrica,
        cast_double(valore) AS valore
    FROM raw_input
    WHERE station_id IS NOT NULL
      AND anno IS NOT NULL
      AND matrice IS NOT NULL
      AND sostanza_cod IS NOT NULL
      AND metrica IN ('cmax', 'cavg', 'msrs', 'posmsr')
      AND cast_double(valore) IS NOT NULL
)
SELECT
    station_id,
    regexp_replace(lower(station_id), '[^a-z0-9]', '', 'g') AS station_key,
    anno,
    matrice,
    sostanza_cod,
    CASE
        WHEN regexp_full_match(sostanza_cod, '[0-9]+-[0-9]{2}-[0-9]')
        THEN sostanza_cod
    END AS cas_number,
    ROUND(MAX(CASE WHEN metrica = 'cmax' THEN valore END), 4) AS concentrazione_max_ug_l,
    ROUND(MAX(CASE WHEN metrica = 'cavg' THEN valore END), 4) AS concentrazione_media_ug_l,
    CAST(MAX(CASE WHEN metrica = 'msrs' THEN valore END) AS BIGINT) AS n_misure,
    CAST(MAX(CASE WHEN metrica = 'posmsr' THEN valore END) AS BIGINT) AS n_misure_positive
FROM base
GROUP BY station_id, anno, matrice, sostanza_cod
