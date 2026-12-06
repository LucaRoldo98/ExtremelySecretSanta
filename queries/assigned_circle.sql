-- Replace :group_id with the web group ID.
WITH ordered_circle AS (
    SELECT
        c.session_id,
        c.position,
        c.user_id AS giver_id,
        LEAD(c.user_id) OVER (
            PARTITION BY c.session_id
            ORDER BY c.position
        ) AS next_recipient_id,
        FIRST_VALUE(c.user_id) OVER (
            PARTITION BY c.session_id
            ORDER BY c.position
        ) AS first_user_id
    FROM current_circle_participants c
    WHERE c.session_id = :group_id
)
SELECT
    giver.id AS giver_id,
    COALESCE(NULLIF(giver.username, ''), giver.first_name || ' ' || COALESCE(giver.last_name, '')) AS giver,
    recipient.id AS recipient_id,
    COALESCE(NULLIF(recipient.username, ''), recipient.first_name || ' ' || COALESCE(recipient.last_name, '')) AS recipient
FROM ordered_circle circle
JOIN users giver ON giver.id = circle.giver_id
JOIN users recipient ON recipient.id = COALESCE(circle.next_recipient_id, circle.first_user_id)
ORDER BY circle.position;
