-- Index analysis: searching candidates by name (run this file only once)

-- BEFORE: expect type = ALL, key = NULL (every row is read)
EXPLAIN SELECT id, name, yoe FROM candidates WHERE name = 'Ali Hassan';

CREATE INDEX idx_candidates_name ON candidates (name);

-- AFTER: expect type = ref, key = idx_candidates_name (only matching rows are read)
EXPLAIN SELECT id, name, yoe FROM candidates WHERE name = 'Ali Hassan';

-- Limitation: with a leading %, the index cannot jump to the matching rows
EXPLAIN SELECT id, name, yoe FROM candidates WHERE name LIKE '%Hassan';