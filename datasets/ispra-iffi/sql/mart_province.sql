-- ISPRA IFFI — MART Province
-- Riepilogo per provincia (107) con totali e indicatori di monitoraggio
WITH base AS (
    SELECT
        uid,
        cod_prov,
        nome AS provincia,
        cod_reg,
        regione,
        metrica,
        valore
    FROM clean_input
    WHERE livello = 'provincia'
)
SELECT
    uid,
    cod_prov,
    provincia,
    cod_reg,
    regione,
    MAX(CASE WHEN metrica = 'frane_totali' THEN valore END) AS frane_totali,
    MAX(CASE WHEN metrica = 'frane_monitorate' THEN valore END) AS frane_monitorate,
    MAX(CASE WHEN metrica = 'eventi_totali' THEN valore END) AS eventi_totali,
    MAX(CASE WHEN metrica = 'siti_monitoraggio_totali' THEN valore END) AS siti_monitoraggio_totali,
    MAX(CASE WHEN metrica = 'documenti_totali' THEN valore END) AS documenti_totali,
    MAX(CASE WHEN metrica = 'foto_totali' THEN valore END) AS foto_totali,
    MAX(CASE WHEN metrica = 'video_totali' THEN valore END) AS video_totali,
    MAX(CASE WHEN metrica = 'webcam_totali' THEN valore END) AS webcam_totali,
    MAX(CASE WHEN metrica = 'segnalazioni_totali' THEN valore END) AS segnalazioni_totali,
    MAX(CASE WHEN metrica = 'itinerari_totali' THEN valore END) AS itinerari_totali
FROM base
GROUP BY uid, cod_prov, provincia, cod_reg, regione
ORDER BY cod_prov
