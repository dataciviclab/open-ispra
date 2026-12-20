-- ISPRA Pesticidi Stazioni — MART
-- Anagrafica punti di campionamento con coordinate e chiave canonica
SELECT
    anno,
    feature_uri,
    station_id,
    station_key,
    lat,
    lon,
    label
FROM clean_input
