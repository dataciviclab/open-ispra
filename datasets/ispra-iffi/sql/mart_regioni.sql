-- ISPRA IFFI — MART Regioni
-- Statistiche frane per regione (aggregate dalle 107 province) con quota %

WITH regioni AS (
    SELECT
        cod_reg AS cod_regione,
        regione,
        CAST(SUM(valore) AS BIGINT) AS nr_frane
    FROM clean_input
    WHERE livello = 'provincia'
      AND metrica = 'frane_totali'
    GROUP BY cod_reg, regione
)
SELECT
    regione,
    cod_regione,
    nr_frane,
    ROUND(100.0 * nr_frane / SUM(nr_frane) OVER (), 1) AS pct_frane_nazionali
FROM regioni
ORDER BY nr_frane DESC
