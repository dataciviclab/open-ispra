-- ISPRA IFFI — MART Frane per tipo
-- Dettaglio frane per provincia × codice tipo frana (cod 0-11)
SELECT
    cod_prov,
    nome AS provincia,
    cod_reg,
    regione,
    CAST(chiave AS INTEGER) AS cod_frana,
    CAST(valore AS BIGINT) AS nr_frane
FROM clean_input
WHERE livello = 'provincia'
  AND metrica = 'frane_tipo'
ORDER BY cod_prov, cod_frana
