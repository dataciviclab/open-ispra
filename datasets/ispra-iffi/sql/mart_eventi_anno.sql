-- ISPRA IFFI — MART Eventi per anno
-- Eventi franosi databili per provincia × anno
SELECT
    cod_prov,
    nome AS provincia,
    cod_reg,
    regione,
    CAST(chiave AS INTEGER) AS anno,
    CAST(valore AS BIGINT) AS nr_eventi
FROM clean_input
WHERE livello = 'provincia'
  AND metrica = 'eventi_anno'
ORDER BY cod_prov, anno
