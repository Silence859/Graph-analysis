WITH RECURSIVE bfs AS (
    SELECT id AS current_node, 0 AS depth
    FROM nodes WHERE id = 1
    UNION
    SELECT e.target_id, bfs.depth + 1
    FROM bfs
    JOIN edges e ON bfs.current_node = e.source_id
)
SELECT depth FROM bfs WHERE current_node = 8639 LIMIT 1

SELECT source_id, COUNT(*) AS degree
FROM edges
GROUP BY source_id
ORDER BY degree DESC
LIMIT 5