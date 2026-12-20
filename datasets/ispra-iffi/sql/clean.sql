-- ISPRA IFFI — CLEAN (long)
-- Inventario Fenomeni Franosi: una riga per entità × metrica × chiave.
-- Entità: livello italia (1) e provincia (107); le regioni si aggregano in mart.
-- Metriche: frane_totali, frane_monitorate, evento_totali, siti_totali, ...,
--   frane_tipo (chiave=cod 0-11), eventi_anno (chiave=anno),
--   siti_tipo / siti_strumento (chiave=cod).
SELECT
    normalize_string(livello) AS livello,
    cast_int(uid) AS uid,
    cast_int(cod_reg) AS cod_reg,
    normalize_string(regione) AS regione,
    cast_int(cod_prov) AS cod_prov,
    normalize_string(nome) AS nome,
    normalize_string(metrica) AS metrica,
    normalize_string(chiave) AS chiave,
    cast_bigint(valore) AS valore
FROM raw_input
WHERE livello IS NOT NULL
  AND metrica IS NOT NULL
  AND valore IS NOT NULL
