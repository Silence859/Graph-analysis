CREATE CONSTRAINT FOR (n:Node) REQUIRE n.id IS UNIQUE

LOAD CSV WITH HEADERS FROM 'file:///nodes.csv' AS row
CREATE (:Node {id: toInteger(row.id), name: row.name})

LOAD CSV WITH HEADERS FROM 'file:///edges.csv' AS row
MATCH (a:Node {id: toInteger(row.source_id)})
MATCH (b:Node {id: toInteger(row.target_id)})
CREATE (a)-[:ROAD {weight: toInteger(row.weight)}]->(b)