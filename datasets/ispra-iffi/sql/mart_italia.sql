-- ISPRA IFFI — MART Italia
-- Totali nazionali (da Italia ufficiale e aggregazione province/regioni)

WITH italia AS (
    SELECT CAST(valore AS BIGINT) AS totale_frane
    FROM clean_input
    WHERE livello = 'italia'
      AND metrica = 'frane_totali'
),
regioni AS (
    SELECT cod_reg, CAST(SUM(valore) AS BIGINT) AS nr_frane
    FROM clean_input
    WHERE livello = 'provincia'
      AND metrica = 'frane_totali'
    GROUP BY cod_reg
)
SELECT
    (SELECT totale_frane FROM italia) AS totale_frane,
    COUNT(*) AS totale_regioni,
    ROUND(AVG(nr_frane), 0) AS media_frane_per_regione,
    MAX(nr_frane) AS max_frane_regione,
    MIN(nr_frane) AS min_frane_regione
FROM regioni
