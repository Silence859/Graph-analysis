# Анализ графов поверх реляционной модели через WITH RECURSIVE

Курсовая работа по дисциплине «Программные средства манипулирования данными».

Тема: «Анализ графов поверх реляционной модели (центральности, кратчайшие пути) через WITH RECURSIVE».

## Описание
Сравнительный анализ производительности PostgreSQL и Neo4j при решении задач:
- вычисление центральности (Degree Centrality);
- поиск кратчайшего пути между вершинами.


## Структура репозитория
- docs/ - Версии пояснительной записки
- scripts/ v3/ v4/ - Python-скрипты бенчмаркинга 
- data
  - /nodes.csv
  - edges.csv
  - graph_dump.sql - Граф, на котором проводились замеры
  - v3/ v4/ - Результаты замеров соответствующих версий
- charts/
  - v3/ v4/ - Графики
- sql/
  - create_tables.sql
  - generate_data.sql
  - queries.sql
- cypher/
  - load_data.cypher
  - queries.cypher
- docker/ - Команды запуска (см. раздел «Развёртывание Neo4j в Docker»)


## Данные и воспроизводимость
- `data/graph/nodes.csv` и `data/graph/edges.csv` — **точный граф** (10 000 узлов, 29 998 рёбер), экспортированный из DBeaver 10.11.2026. Именно на нём выполнены все замеры.
- `data/graph/graph_dump.sql` — полный дамп PostgreSQL на момент эксперимента.
- `sql/create_tables.sql` — схема таблиц.
- `sql/generate_data.sql` — исходный метод генерации. Из-за `random()` без фиксированного seed не гарантирует побайтовое совпадение; приведён для документирования метода.
- `cypher/load_data.cypher` — загрузка графа в Neo4j.


## Развёртывание Neo4j в Docker

Neo4j запускается в изолированном Docker-контейнере.

1. Создание и запуск контейнера:

```
docker run -d --name neo4j-coursework \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password123 \
  neo4j:latest
```

2. Проверка, что контейнер работает:

```
docker ps
```
Доступ к Neo4j Browser: http://localhost:7474

Логин: neo4j, пароль: password123.

3. Копирование CSV внутрь контейнера (папка import):

```
docker cp data/graph/nodes.csv neo4j-coursework:/var/lib/neo4j/import/
docker cp data/graph/edges.csv neo4j-coursework:/var/lib/neo4j/import/
```

4. После этого выполнить cypher/load_data.cypher в Neo4j Browser.

PostgreSQL можно запускать локально (как в эксперименте) либо аналогично в Docker:

```
docker run -d --name pg-coursework \
  -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=graph \
  postgres:16
```


## История версий

### v1
- Два типа запросов:
  - поиск путей фиксированной глубины (все возможные пути от стартового узла до узлов на расстоянии 4 шагов);
  - поиск кратчайшего пути (оптимальный маршрут до конкретного узла с ограничением глубины до 10 шагов).
- Замеры — вручную. В PostgreSQL директива EXPLAIN ANALYZE перед запросом, в Neo4j — автоматическое время в нижней панели браузера. Python-скрипта нет.

### v2
- Поиск путей фиксированной глубины: 2, 10, 50, 100 шагов (PostgreSQL WITH RECURSIVE, Neo4j Cypher).
- Поиск кратчайшего пути до заранее известных узлов: 2, 10, 20, 50 шагов.
- Замеры через EXPLAIN ANALYZE и таймер Neo4j Browser.
- PostgreSQL на глубинах 50/100 — Out of memory; Neo4j выполняет запросы за десятки миллисекунд.

### v3
- Для статистической достоверности и построения кривой сложности:
  - глубины поиска от 1 до 100 шагов;
  - замеры с помощью скрипта на Python;
  - 50–100 итераций на глубину;
  - итоговое значение — медиана времени выполнения;
  - результаты сохраняются в CSV для построения графиков в Excel.
- В PostgreSQL — EXPLAIN ANALYZE внутри транзакции; в Neo4j — встроенный таймер драйвера.

### v4
- Python-скрипт автоматизации замеров.
- В PostgreSQL — глобальный BFS через UNION.
- В Neo4j — shortestPath.
- Расчёт Degree Centrality.
- Глубины 1–100, 50 итераций на точку, медианы, сохранение *_raw.csv и *_median.csv.


## Запуск
1. Развернуть PostgreSQL и Neo4j (см. раздел про Docker).
2. Выполнить sql/create_tables.sql, затем загрузить data/graph/nodes.csv и edges.csv.
3. Для Neo4j выполнить cypher/load_data.cypher.
4. Запустить scripts/v4/benchmark_v4.py (или соответствующий скрипт версии).
