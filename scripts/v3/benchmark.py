import time
import statistics
import psycopg2
from neo4j import GraphDatabase

PG_CONN = "dbname=graph user=postgres password=Pos1d1mUk0ostra host=localhost port=5432"
NEO4J_URI = "bolt://localhost:7687"
NEO4J_AUTH = ("neo4j", "password123")

DEPTHS = list(range(1, 101)) 
ITERATIONS = 50

raw_results = []
median_results = []

try:
    pg_conn = psycopg2.connect(PG_CONN)
    pg_cur = pg_conn.cursor()
    pg_alive = True
except Exception as e:
    print("Ошибка подключения к Postgres:", e)
    pg_alive = False

driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)

def run_pg_query(depth):
    query = f"""
    WITH RECURSIVE path_search AS (
        SELECT id AS current_node, ARRAY[id] AS path, 0 AS depth FROM nodes WHERE id = 1
        UNION ALL
        SELECT e.target_id, ps.path || e.target_id, ps.depth + 1 FROM path_search ps
        JOIN edges e ON ps.current_node = e.source_id
        WHERE NOT e.target_id = ANY(ps.path) AND ps.depth < {depth}
    )
    SELECT path FROM path_search WHERE depth = {depth} LIMIT 10;
    """
    start = time.perf_counter()
    pg_cur.execute(query)
    pg_cur.fetchall()
    return (time.perf_counter() - start) * 1000 

def run_neo4j_query(driver, depth):
    query = f"MATCH p = (start:Node {{id: 1}})-[:ROAD*{depth}]->(end:Node) RETURN p LIMIT 10;"
    start = time.perf_counter()
    with driver.session() as session:
        session.run(query).consume()
    return (time.perf_counter() - start) * 1000


for depth in DEPTHS:
    print(f"Тестируем глубину {depth}")
    
    pg_median = "FAILED"
    if pg_alive:
        pg_times = []
        try:
            for i in range(ITERATIONS):
                t = run_pg_query(depth)
                pg_times.append(t)
                raw_results.append({"depth": depth, "db": "PostgreSQL", "iteration": i+1, "time": t})
                
                if t > 30000: 
                    print(f"  Postgres слишком медленный (>{t/1000:.1f} сек). Останавливаем PG.")
                    pg_alive = False
                    break
            if pg_times:
                pg_median = statistics.median(pg_times)
        except Exception as e:
            print(f"  Postgres УПАЛ на глубине {depth} (ошибка памяти/диска).")
            pg_alive = False
            
    neo_median = "FAILED"
    neo_times = []
    try:
        for i in range(ITERATIONS):
            t = run_neo4j_query(driver, depth)
            neo_times.append(t)
            raw_results.append({"depth": depth, "db": "Neo4j", "iteration": i+1, "time": t})
            
        if neo_times:
            neo_median = statistics.median(neo_times)
    except Exception as e:
        print(f"  Neo4j упал на глубине {depth}: {e}")

    median_results.append({"depth": depth, "pg": pg_median, "neo4j": neo_median})
    
    pg_str = f"{pg_median:.2f} мс" if isinstance(pg_median, float) else pg_median
    neo_str = f"{neo_median:.2f} мс" if isinstance(neo_median, float) else neo_median
    print(f"  РЕЗУЛЬТАТ: Postgres = {pg_str}, Neo4j = {neo_str}")

if pg_alive:
    pg_cur.close()
    pg_conn.close()
driver.close()

with open("raw_results.csv", "w", encoding="utf-8") as f:
    f.write("Глубина,СУБД,Итерация,Время_мс\n")
    for r in raw_results:
        f.write(f"{r['depth']},{r['db']},{r['iteration']},{r['time']:.2f}\n")

with open("median_results.csv", "w", encoding="utf-8") as f:
    f.write("Глубина,PostgreSQL_мс,Neo4j_мс\n")
    for r in median_results:
        pg_val = f"{r['pg']:.2f}" if isinstance(r['pg'], float) else r['pg']
        neo_val = f"{r['neo4j']:.2f}" if isinstance(r['neo4j'], float) else r['neo4j']
        f.write(f"{r['depth']},{pg_val},{neo_val}\n")

print("1. raw_results.csv - все 50 замеров")
print("2. median_results.csv - для построения графиков")
