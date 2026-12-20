-- ISPRA Balneazione — MART Sintesi per Anno
-- Serie storica: un rigo per anno con tutti gli indicatori di qualità.
-- '3p' (non numerico) resta in valore_grezzo e va in non_numerico; le % sono
-- calcolate sui soli valori numerici.
SELECT
    anno,
    COUNT(*) AS totale_siti,
    SUM(CASE WHEN valore = 1 THEN 1 ELSE 0 END) AS eccellente,
    SUM(CASE WHEN valore = 2 THEN 1 ELSE 0 END) AS buona,
    SUM(CASE WHEN valore = 3 THEN 1 ELSE 0 END) AS sufficiente,
    SUM(CASE WHEN valore = 4 THEN 1 ELSE 0 END) AS scadente,
    SUM(CASE WHEN valore = 0 THEN 1 ELSE 0 END) AS non_classificato,
    SUM(CASE WHEN valore IS NULL THEN 1 ELSE 0 END) AS non_numerico,
    ROUND(100.0 * SUM(CASE WHEN valore IN (1, 2) THEN 1 ELSE 0 END) / NULLIF(COUNT(valore), 0), 1) AS pct_eccellente_buona,
    ROUND(100.0 * SUM(CASE WHEN valore IN (1, 2, 3) THEN 1 ELSE 0 END) / NULLIF(COUNT(valore), 0), 1) AS pct_almeno_sufficiente
FROM clean_input
WHERE indicatore = 'quality'
GROUP BY anno
ORDER BY anno
