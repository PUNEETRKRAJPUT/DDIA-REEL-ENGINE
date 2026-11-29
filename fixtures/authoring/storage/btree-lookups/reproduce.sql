CREATE TABLE parcels (parcel_id integer NOT NULL, payload text NOT NULL);
INSERT INTO parcels
SELECT id, repeat('parcel ', 15) || id
FROM generate_series(1, 50000) AS id;
CREATE INDEX parcels_lookup ON parcels USING btree (parcel_id);
ANALYZE parcels;

EXPLAIN (COSTS OFF) SELECT payload FROM parcels WHERE parcel_id = 25000;
EXPLAIN (COSTS OFF)
SELECT parcel_id, payload FROM parcels WHERE parcel_id BETWEEN 25000 AND 25009 ORDER BY parcel_id;
EXPLAIN (COSTS OFF) SELECT payload FROM parcels WHERE parcel_id BETWEEN 1 AND 49000;
SELECT count(*), min(parcel_id), max(parcel_id) FROM parcels WHERE parcel_id BETWEEN 25000 AND 25009;
