-- ISPRA IFFI — MART Siti di monitoraggio
-- Siti di monitoraggio per provincia × tipo (sito/strumento) × codice
SELECT
    cod_prov,
    nome AS provincia,
    cod_reg,
    regione,
    CASE metrica
        WHEN 'siti_tipo' THEN 'sito'
        ELSE 'strumento'
    END AS tipo,
    CAST(chiave AS INTEGER) AS cod,
    CAST(valore AS BIGINT) AS nr_siti
FROM clean_input
WHERE livello = 'provincia'
  AND metrica IN ('siti_tipo', 'siti_strumento')
ORDER BY cod_prov, tipo, cod
