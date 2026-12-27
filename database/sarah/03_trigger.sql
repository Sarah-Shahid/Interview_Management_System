USE tech_recruit_course;

DROP TRIGGER IF EXISTS trg_interviews_status;
DELIMITER $$
CREATE TRIGGER trg_interviews_status
BEFORE UPDATE ON interviews
FOR EACH ROW
BEGIN
    IF NEW.status <> OLD.status AND NOT (
        (OLD.status = 'Scheduled' AND NEW.status IN ('In Progress','Cancelled'))
        OR (OLD.status = 'In Progress' AND NEW.status = 'Completed')
    ) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Invalid interview status change';
    END IF;
END$$
DELIMITER ;

-- Test 1: must FAIL with the message above
UPDATE interviews SET status = 'Scheduled' WHERE id = 101;

-- Test 2: must SUCCEED (run separately, then undone)
START TRANSACTION;
UPDATE interviews SET status = 'Cancelled' WHERE id = 113;
SELECT id, status FROM interviews WHERE id = 113;
ROLLBACK;
