# Week 6 queries

## Staff dashboard baseline

Measured on the Week 4 dashboard before changing the route or template. A Flask test-client request to `GET /staff` ran against local PostgreSQL with four synthetic waiting tickets across two services in an uncommitted transaction. A SQLAlchemy `before_cursor_execute` listener recorded the SELECT statements for that single request with parameters omitted. The request returned HTTP 200 and rendered 5 rows, matching the independent database count of 5 waiting or called tickets. The synthetic rows were rolled back.

| SELECT | Statement |
| --- | --- |
| 1 | `SELECT tickets.id, tickets.user_id, tickets.service_id, tickets.status, tickets.created_at, tickets.called_at FROM tickets WHERE tickets.status IN (%(status_1_1)s::VARCHAR, %(status_1_2)s::VARCHAR) ORDER BY tickets.created_at, tickets.id` |
| 2 | `SELECT services.id, services.name, services.avg_minutes, services.active FROM services ORDER BY services.name` |
| 3 | `SELECT tickets.service_id, count(tickets.id) AS count_1 FROM tickets WHERE tickets.status = %(status_1)s::VARCHAR GROUP BY tickets.service_id` |
| 4 | `SELECT users.id, users.name, users.email, users.role, users.requester_type FROM users WHERE users.id = %(pk_1)s::INTEGER` |

The observed count for this run was **4 SELECTs**. This run reused a test application context, so an independent browser request with a cold ORM session may issue a different number of lazy loads. Repeat the measurement with a fresh session and identical isolated fixtures before comparing the JOIN.

## Dashboard JOIN comparison

The comparison cleared the ORM identity map before each request. It used four synthetic waiting tickets across two document services and the same existing data in both runs. Each request returned HTTP 200 and the rendered IDs matched the independent database query in creation-time and ID order. Fixture rows were rolled back.

| Request | Before SELECTs | After SELECTs | Expected rows | Rendered rows |
| --- | ---: | ---: | ---: | ---: |
| `/staff` | 8 | 2 | 5 | 5 |
| `/staff?service_id=1` | 5 | 2 | 2 | 2 |

Before the JOIN, both requests issued a queue SELECT, a service SELECT, a grouped count SELECT and one user SELECT per rendered row. After the JOIN, both requests issued the following two statements. The bound service ID is null for the unfiltered request.

```sql
SELECT t.id, u.name AS person, u.requester_type, s.name AS service, t.status, t.created_at, t.called_at FROM tickets AS t JOIN users AS u ON u.id = t.user_id JOIN services AS s ON s.id = t.service_id WHERE t.status IN ('waiting', 'called') AND (CAST(%(service_id)s AS integer) IS NULL OR t.service_id = %(service_id)s) ORDER BY t.created_at, t.id
SELECT s.id, s.name, COUNT(t.id) AS waiting_count FROM services AS s LEFT JOIN tickets AS t ON t.service_id = s.id AND t.status = 'waiting' GROUP BY s.id, s.name ORDER BY s.name
```

A separate test exercised Call next from a synthetic service queue and confirmed the filtered dashboard offered Serve for the called ticket. Serve returned a redirect and changed the ticket to served. Route commits were replaced with flushes so the fixture transaction could be rolled back.
