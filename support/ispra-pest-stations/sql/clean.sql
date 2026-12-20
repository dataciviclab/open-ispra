-- ISPRA Pesticidi Stazioni — CLEAN
-- Punti di campionamento (feature) con slug completo e chiave canonica.
SELECT
    cast_int(year) AS anno,
    normalize_string(feature_uri) AS feature_uri,
    normalize_string(station_id) AS station_id,
    normalize_string(station_key) AS station_key,
    cast_double(lat) AS lat,
    cast_double(lon) AS lon,
    normalize_string(label) AS label
FROM raw_input
WHERE station_id IS NOT NULL
  AND station_key IS NOT NULL
  AND lat IS NOT NULL
  AND lon IS NOT NULL
