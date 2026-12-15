MATCH p = shortestPath((start:Node {id: 1})-[:ROAD*..100]->(end:Node {id: 8639}))
RETURN p, length(p) AS path_length

MATCH (n:Node)-[r:ROAD]->()
RETURN n.id, count(r) AS degree
ORDER BY degree DESC
LIMIT 5