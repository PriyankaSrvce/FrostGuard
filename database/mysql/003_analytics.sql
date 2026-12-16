-- Compute Effective Remaining Shelf Life (ERSL) in days for a target batch,
-- deducting severity-weighted excursion penalties (low=1, medium=2, high=4, critical=8).
CREATE PROCEDURE sp_evaluate_ersl(IN target_batch VARCHAR(100), IN reference_date DATE, IN penalty_per_unit DOUBLE)
SQL SECURITY INVOKER
BEGIN
    IF penalty_per_unit < 0 OR reference_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid assessment parameters';
    END IF;

    SELECT
        b.batch_id,
        DATEDIFF(b.expiry_date, reference_date) AS original_remaining_days,
        COALESCE(SUM(
            CASE e.severity
                WHEN 'low'      THEN 1
                WHEN 'medium'   THEN 2
                WHEN 'high'     THEN 4
                WHEN 'critical' THEN 8
                ELSE 0
            END
        ), 0) * penalty_per_unit AS penalty_days,
        GREATEST(
            0,
            DATEDIFF(b.expiry_date, reference_date) - COALESCE(SUM(
                CASE e.severity
                    WHEN 'low'      THEN 1
                    WHEN 'medium'   THEN 2
                    WHEN 'high'     THEN 4
                    WHEN 'critical' THEN 8
                    ELSE 0
                END
            ), 0) * penalty_per_unit
        ) AS ersl_days
    FROM Batch b
    LEFT JOIN (
        SELECT DISTINCT assessed_batch_id, source_event_id
        FROM BRPE_Result
    ) r ON r.assessed_batch_id = b.batch_id
    LEFT JOIN Sensor_Breach_Event e
        ON e.event_id = r.source_event_id
        AND DATE(e.detected_at) <= reference_date
    WHERE b.batch_id = target_batch
    GROUP BY b.batch_id, b.expiry_date;
END
$$
-- Traverse split-batch descendants from an origin batch with cycle protection (max depth 20).
CREATE PROCEDURE sp_lineage(IN origin_batch VARCHAR(100))
SQL SECURITY INVOKER
BEGIN
    WITH RECURSIVE descendants AS (
        SELECT
            batch_id,
            0 AS depth,
            CAST(CONCAT('|', batch_id, '|') AS CHAR(4096)) AS visited
        FROM Batch
        WHERE batch_id = origin_batch

        UNION ALL

        SELECT
            b.batch_id,
            d.depth + 1,
            CONCAT(d.visited, b.batch_id, '|')
        FROM Batch b
        JOIN descendants d ON b.parent_batch_id = d.batch_id
        WHERE d.depth < 20
          AND LOCATE(CONCAT('|', b.batch_id, '|'), d.visited) = 0
    )
    SELECT batch_id, depth
    FROM descendants;
END
$$
