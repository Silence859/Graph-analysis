CREATE TABLE nodes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL
)

CREATE TABLE edges (
    source_id INT REFERENCES nodes(id) ON DELETE CASCADE,
    target_id INT REFERENCES nodes(id) ON DELETE CASCADE,
    weight INT DEFAULT 1,
    PRIMARY KEY (source_id, target_id)
)

CREATE INDEX idx_edges_source ON edges(source_id)
CREATE INDEX idx_edges_target ON edges(target_id)