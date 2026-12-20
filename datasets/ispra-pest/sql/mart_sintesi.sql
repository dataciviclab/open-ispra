-- ISPRA Pesticidi — MART Sintesi
-- Sintesi per anno × matrice (sotterranea / superficiale)
SELECT
    anno,
    matrice,
    COUNT(DISTINCT station_id) AS stazioni,
    COUNT(DISTINCT sostanza_cod) AS sostanze,
    CAST(SUM(COALESCE(n_misure, 0)) AS BIGINT) AS totale_misurazioni,
    CAST(SUM(COALESCE(n_misure_positive, 0)) AS BIGINT) AS rilevazioni_positive,
    ROUND(
        100.0 * SUM(COALESCE(n_misure_positive, 0))
        / NULLIF(SUM(COALESCE(n_misure, 0)), 0),
        1
    ) AS pct_positive,
    ROUND(
        AVG(concentrazione_max_ug_l) FILTER (WHERE concentrazione_max_ug_l > 0),
        4
    ) AS media_cmax_positivi_ug_l
FROM clean_input
GROUP BY anno, matrice
ORDER BY anno, matrice
