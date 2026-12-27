-- Function: experience band (Junior < 2, Mid 2 to 5, Senior > 5)
DROP FUNCTION IF EXISTS fn_yoe_band;       -- lets you rerun the file

DELIMITER //                               -- so the ; inside the body does not end the statement
CREATE FUNCTION fn_yoe_band(p_yoe INT)
RETURNS VARCHAR(10)
DETERMINISTIC                              -- same input always gives the same result
NO SQL                                     -- it does not read any table
BEGIN
    IF p_yoe < 2 THEN
        RETURN 'Junior';
    ELSEIF p_yoe <= 5 THEN
        RETURN 'Mid';
    ELSE
        RETURN 'Senior';
    END IF;
END //
DELIMITER ;                                -- back to the normal ending

-- Demo: number of candidates in each band
SELECT fn_yoe_band(yoe) AS band, COUNT(*) AS candidates
FROM candidates
GROUP BY band
ORDER BY MIN(yoe);
