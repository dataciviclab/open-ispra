-- ISPRA Pesticidi — MART Stazioni
-- Copertura e risultati per anno × matrice × stazione
SELECT
    anno,
    matrice,
    station_id,
    station_key,
    COUNT(DISTINCT sostanza_cod) AS sostanze,
    CAST(SUM(COALESCE(n_misure, 0)) AS BIGINT) AS totale_misurazioni,
    CAST(SUM(COALESCE(n_misure_positive, 0)) AS BIGINT) AS rilevazioni_positive,
    ROUND(
        100.0 * SUM(COALESCE(n_misure_positive, 0))
        / NULLIF(SUM(COALESCE(n_misure, 0)), 0),
        1
    ) AS pct_positive,
    ROUND(MAX(concentrazione_max_ug_l), 4) AS max_concentrazione_ug_l
FROM clean_input
GROUP BY anno, matrice, station_id, station_key
ORDER BY anno, matrice, station_id
