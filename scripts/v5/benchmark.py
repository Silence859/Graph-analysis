import os
import time
import statistics

import psycopg2
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

PG_DB = os.getenv("PG_DB", "graph")
PG_USER = os.getenv("PG_USER", "postgres")
PG_PASSWORD = os.getenv("PG_PASSWORD")
PG_HOST = os.getenv("PG_HOST", "localhost")
PG_PORT = os.getenv("PG_PORT", "5432")

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not PG_PASSWORD:
    raise RuntimeError(
        "PG_PASSWORD не задан. Создайте .env на основе .env.example и заполните пароли."
    )
if not NEO4J_PASSWORD:
    raise RuntimeError(
        "NEO4J_PASSWORD не задан. Создайте .env на основе .env.example и заполните пароли."
    )

PG_CONN = (
    f"dbname={PG_DB} user={PG_USER} password={PG_PASSWORD} "
    f"host={PG_HOST} port={PG_PORT}"
)
NEO4J_AUTH = (NEO4J_USER, NEO4J_PASSWORD)

ITERATIONS = 50
MAX_LENGTH = 100

pg_conn = psycopg2.connect(PG_CONN)
pg_cur = pg_conn.cursor()
driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)


def run_pg_centrality():
    query = (
        "SELECT source_id, COUNT(*) AS degree "
        "FROM edges GROUP BY source_id ORDER BY degree DESC LIMIT 5;"
    )
    start = time.perf_counter()
    pg_cur.execute(query)
    pg_cur.fetchall()
    return (time.perf_counter() - start) * 1000


def run_neo_centrality(driver):
    query = (
        "MATCH (n:Node)-[r:ROAD]->() "
        "RETURN n.id, count(r) AS degree "
        "ORDER BY degree DESC LIMIT 5;"
    )
    start = time.perf_counter()
    with driver.session() as session:
        session.run(query).consume()
    return (time.perf_counter() - start) * 1000


print("ЦЕНТРАЛЬНОСТИ")
cent_raw = []
cent_median = []

pg_cent_times = []
neo_cent_times = []
for i in range(ITERATIONS):
    t_pg = run_pg_centrality()
    pg_cent_times.append(t_pg)
    cent_raw.append(f"PostgreSQL;{i + 1};{t_pg:.2f}")

    t_neo = run_neo_centrality(driver)
    neo_cent_times.append(t_neo)
    cent_raw.append(f"Neo4j;{i + 1};{t_neo:.2f}")

pg_cent_med = statistics.median(pg_cent_times)
neo_cent_med = statistics.median(neo_cent_times)
cent_median.append(f"PostgreSQL;{pg_cent_med:.2f}")
cent_median.append(f"Neo4j;{neo_cent_med:.2f}")

print(f"PostgreSQL: {pg_cent_med:.2f} мс")
print(f"Neo4j: {neo_cent_med:.2f} мс\n")

with open("centrality_raw.csv", "w", encoding="utf-8-sig") as f:
    f.write("СУБД;Итерация;Время_мс\n")
    f.write("\n".join(cent_raw))

with open("centrality_median.csv", "w", encoding="utf-8-sig") as f:
    f.write("СУБД;Время_мс\n")
    f.write("\n".join(cent_median))


def find_target_for_length(driver, length):
    query = f"""
    MATCH p = (start:Node {{id: 1}})-[:ROAD*{length}]->(end:Node)
    WHERE end.id <> 1
    RETURN end.id LIMIT 1
    """
    with driver.session() as session:
        result = session.run(query).single()
        return result[0] if result else None


def run_pg_shortest_path(start_id, target_id):
    query = f"""
    WITH RECURSIVE bfs AS (
        SELECT id AS current_node, 0 AS depth
        FROM nodes WHERE id = {start_id}
        UNION
        SELECT e.target_id, bfs.depth + 1
        FROM bfs
        JOIN edges e ON bfs.current_node = e.source_id
    )
    SELECT depth FROM bfs WHERE current_node = {target_id} LIMIT 1;
    """
    start = time.perf_counter()
    pg_cur.execute(query)
    pg_cur.fetchall()
    return (time.perf_counter() - start) * 1000


def run_neo_shortest_path(driver, start_id, target_id):
    query = f"""
    MATCH p = shortestPath((start:Node {{id: {start_id}}})-[:ROAD*..100]->(end:Node {{id: {target_id}}}))
    RETURN length(p)
    """
    start = time.perf_counter()
    with driver.session() as session:
        session.run(query).consume()
    return (time.perf_counter() - start) * 1000


print("ПОИСК ПУТЕЙ")
sp_raw = []
sp_median = []

for length in range(1, MAX_LENGTH + 1):
    target_id = find_target_for_length(driver, length)
    if target_id is None:
        print(f"Длина {length}: пути не существует, пропускаем.")
        continue

    pg_times = []
    neo_times = []
    for i in range(ITERATIONS):
        t_pg = run_pg_shortest_path(1, target_id)
        pg_times.append(t_pg)
        sp_raw.append(f"{length};{target_id};PostgreSQL;{i + 1};{t_pg:.2f}")

        t_neo = run_neo_shortest_path(driver, 1, target_id)
        neo_times.append(t_neo)
        sp_raw.append(f"{length};{target_id};Neo4j;{i + 1};{t_neo:.2f}")

    pg_med = statistics.median(pg_times)
    neo_med = statistics.median(neo_times)
    sp_median.append(f"{length};{target_id};{pg_med:.2f};{neo_med:.2f}")
    print(f"Длина {length} (узел {target_id}): PG={pg_med:.2f} мс, Neo={neo_med:.2f} мс")

with open("shortest_path_raw.csv", "w", encoding="utf-8-sig") as f:
    f.write("Длина_пути;Целевой_узел;СУБД;Итерация;Время_мс\n")
    f.write("\n".join(sp_raw))

with open("shortest_path_median.csv", "w", encoding="utf-8-sig") as f:
    f.write("Длина_пути;Целевой_узел;PostgreSQL_мс;Neo4j_мс\n")
    f.write("\n".join(sp_median))

pg_cur.close()
pg_conn.close()
driver.close()
print("\nГотово! Сохранены файлы:")
print("- centrality_raw.csv")
print("- centrality_median.csv")
print("- shortest_path_raw.csv")
print("- shortest_path_median.csv")
