-- ISPRA Pesticidi — MART Sostanze
-- Dettaglio per anno × matrice × sostanza
SELECT
    anno,
    matrice,
    sostanza_cod,
    MAX(cas_number) AS cas_number,
    COUNT(DISTINCT station_id) AS stazioni,
    CAST(SUM(COALESCE(n_misure, 0)) AS BIGINT) AS totale_misurazioni,
    CAST(SUM(COALESCE(n_misure_positive, 0)) AS BIGINT) AS rilevazioni_positive,
    ROUND(
        100.0 * SUM(COALESCE(n_misure_positive, 0))
        / NULLIF(SUM(COALESCE(n_misure, 0)), 0),
        1
    ) AS pct_positive,
    ROUND(MAX(concentrazione_max_ug_l), 4) AS max_concentrazione_ug_l,
    ROUND(
        AVG(concentrazione_max_ug_l) FILTER (WHERE concentrazione_max_ug_l > 0),
        4
    ) AS media_cmax_positivi_ug_l
FROM clean_input
GROUP BY anno, matrice, sostanza_cod
ORDER BY anno, matrice, totale_misurazioni DESC
