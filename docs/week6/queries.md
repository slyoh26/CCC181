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
