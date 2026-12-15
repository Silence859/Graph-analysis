SELECT setseed(0.42)

TRUNCATE TABLE edges, nodes RESTART IDENTITY CASCADE

INSERT INTO nodes (name)
SELECT 'Узел_' || generate_series(1, 10000)

INSERT INTO edges (source_id, target_id, weight)
SELECT
    floor(random() * 10000 + 1)::int AS source_id,
    floor(random() * 10000 + 1)::int AS target_id,
    floor(random() * 1000 + 1)::int AS weight
FROM generate_series(1, 30000)
ON CONFLICT DO NOTHING