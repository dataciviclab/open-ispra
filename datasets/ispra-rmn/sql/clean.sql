-- ISPRA RMN — CLEAN (solo livello idrometrico)
-- Rete Mareografica Nazionale, sensore hydrometric (header UTC;Level).
-- Unità: centimetri (cm), ricavata dal DataSchema del grafo RMN.
-- I decimali RMN usano il punto (non la virgola): cast_double diretto.
WITH base AS (
SELECT
    normalize_string(station_id) AS station_id,
    cast_int(anno) AS anno,
    cast_int(mese) AS mese,
    TRY_CAST(timestamp_utc AS TIMESTAMP) AS timestamp_utc,
    cast_double(livello) AS livello
FROM raw_input
WHERE station_id IS NOT NULL
  AND anno IS NOT NULL
  AND mese IS NOT NULL
  AND TRY_CAST(timestamp_utc AS TIMESTAMP) IS NOT NULL
  AND cast_double(livello) IS NOT NULL
)
SELECT *,
    ROW_NUMBER() OVER (
        PARTITION BY station_id, timestamp_utc
        ORDER BY livello
    ) AS occorrenza
FROM base
