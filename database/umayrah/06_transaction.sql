SELECT * FROM settings;

-- 1. A change that is undone
START TRANSACTION;
UPDATE settings SET skill_weight = 0.6, difficulty_weight = 0.2 WHERE id = 1;
SELECT * FROM settings;
ROLLBACK;
SELECT * FROM settings;

-- 2. A valid change that is kept
START TRANSACTION;
UPDATE settings SET freshness_window_days = 45 WHERE id = 1;
COMMIT;
SELECT * FROM settings;

-- 3. An invalid change: run these one by one. The UPDATE fails, then roll back.
START TRANSACTION;
UPDATE settings SET freshness_window_days = 10 WHERE id = 1;
UPDATE settings SET skill_weight = 0.9 WHERE id = 1;
ROLLBACK;
SELECT * FROM settings;
