-- ISPRA Balneazione — CLEAN
-- Parse URI, cast value, multi-anno; preserva il valore grezzo (incl. '3p').
-- Lo script fornisce gia' la colonna 'year'
-- URI pattern: .../bathw/indicator/{code}_{site_id}_{indicator}_{year}

SELECT
    -- Parse URI: estrai codice sito e indicatore
    REGEXP_EXTRACT(uri, '/indicator/([^_]+_[^_]+)_([a-z]+)_', 1) AS codice_sito,
    REGEXP_EXTRACT(uri, '/indicator/[^_]+_[^_]+_([a-z]+)_', 1) AS indicatore,
    cast_int(year) AS anno,
    normalize_string(value) AS valore_grezzo,
    cast_double(value) AS valore,
    CASE
        WHEN uom LIKE '%quality%' THEN 'qualita_0_4'
        WHEN uom LIKE '%number%' THEN 'numero'
        ELSE REGEXP_EXTRACT(uom, '/([^/]+)$', 1)
    END AS unita_misura
FROM raw_input
WHERE value IS NOT NULL
  AND normalize_string(value) IS NOT NULL
