
BEGIN;

-- Create 50 synthetic benchmark users using valid existing user attributes.
INSERT INTO users (name, email, role, requester_type)
SELECT
    'Benchmark User ' || n,
    'week6-benchmark-' || n || '@example.com',
    sample.role,
    sample.requester_type
FROM generate_series(1, 50) AS n
CROSS JOIN (
    SELECT role, requester_type
    FROM users
    WHERE requester_type = 'Student'
    LIMIT 1
) AS sample;

-- Create one waiting ticket per benchmark user and document.
-- This respects the existing partial unique index.
INSERT INTO tickets (user_id, service_id, status, created_at, called_at)
SELECT
    u.id,
    s.id,
    'waiting',
    now() - random() * INTERVAL '90 days',
    NULL
FROM users AS u
CROSS JOIN services AS s
WHERE u.email LIKE 'week6-benchmark-%@example.com';

-- Generate the remaining historical tickets.
WITH user_ids AS (
    SELECT array_agg(id ORDER BY id) AS ids
    FROM users
    WHERE email LIKE 'week6-benchmark-%@example.com'
),
service_ids AS (
    SELECT array_agg(id ORDER BY id) AS ids
    FROM services
),
generated AS (
    SELECT
        u.ids[1 + floor(random() * array_length(u.ids, 1))::int]
            AS user_id,
        s.ids[1 + floor(random() * array_length(s.ids, 1))::int]
            AS service_id,
        now() - INTERVAL '1 hour' - random() * INTERVAL '89 days'
            AS created_at,
        random() AS outcome
    FROM user_ids AS u
    CROSS JOIN service_ids AS s
    CROSS JOIN generate_series(
        1,
        200000 - (
            SELECT COUNT(*)::int
            FROM users AS bu
            CROSS JOIN services
            WHERE bu.email LIKE 'week6-benchmark-%@example.com'
        )
    )
)
INSERT INTO tickets (user_id, service_id, status, created_at, called_at)
SELECT
    user_id,
    service_id,
    CASE WHEN outcome < 0.8 THEN 'served' ELSE 'left' END,
    created_at,
    CASE
        WHEN outcome < 0.8
        THEN created_at + INTERVAL '10 minutes'
        ELSE NULL
    END
FROM generated;

COMMIT;

ANALYZE tickets;

SELECT status, COUNT(*)
FROM tickets
GROUP BY status
ORDER BY status;

SELECT COUNT(*) AS total_tickets FROM tickets;
