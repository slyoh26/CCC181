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

## My place

The bound ticket ID is applied after the window functions number the waiting rows. The ID breaks timestamp ties and the service partition gives each document its own queue.

```sql
WITH line AS (
    SELECT id,
           ROW_NUMBER() OVER (PARTITION BY service_id ORDER BY created_at, id) AS position,
           COUNT(*) OVER (PARTITION BY service_id) AS in_line
    FROM tickets
    WHERE status = 'waiting'
)
SELECT position, in_line FROM line WHERE id = :ticket_id;
```

| Scenario | Observed status JSON |
| --- | --- |
| Third ticket among three with identical timestamps | `{"status":"waiting","position":3,"in_line":3}` |
| Same ticket after the first was called and served | `{"status":"waiting","position":2,"in_line":2}` |
| Only waiting ticket in another service, before and after | `{"status":"waiting","position":1,"in_line":1}` |
| Served ticket | `{"status":"served","position":null,"in_line":null}` |

The Flask test client also verified that the initial HTML displayed 3 of 3. For the browser check, synthetic tickets #19–#21 were created in the Transcript of Records queue. The screenshots show the same waiting ticket, #21, at **3 of 3** and then **2 of 2**.

- [Before: ticket #21 at 3 of 3](screenshots/place-before.png)
- [After: ticket #21 at 2 of 2](screenshots/place-after.png)

The page polls every 10 seconds. Ticket #21 updated from 3 of 3 to 2 of 2 within 10 seconds without a manual reload.



## Dashboard JOIN screenshot

![Staff dashboard using the three-table JOIN](screenshots/dashboard-join.png)

Requirements: FR-05, FR-09, FR-18 and FR-19.

## Daily summary: CTE and filtered aggregates

Requirements: FR-20.

The daily summary answers Mrs. Reyes's question about how many
requesters joined on each Manila date and what percentage was served.

```sql
WITH daily AS (
    SELECT (created_at AT TIME ZONE 'Asia/Manila')::date AS day,
           COUNT(*) AS joined,
           COUNT(*) FILTER (WHERE status = 'served') AS served,
           COUNT(*) FILTER (WHERE status = 'no-show') AS no_show,
           COUNT(*) FILTER (WHERE status = 'left') AS left_queue
    FROM tickets
    GROUP BY 1
)
SELECT day, joined, served, no_show, left_queue,
       ROUND(100.0 * served / joined, 1) AS served_pct
FROM daily
ORDER BY day DESC
LIMIT 7;
```

The CTE groups tickets by Philippine join date. Filtered aggregates
count individual outcomes, and the outer query calculates the served
percentage using decimal arithmetic.

The query returns the seven most recent dates containing tickets,
rather than generating rows for calendar dates without tickets.

## Today's demand and average wait by document

Requirements: FR-20.

```sql
SELECT s.name,
       COUNT(t.id) AS tickets,
       AVG(t.called_at - t.created_at) AS avg_wait
FROM services AS s
LEFT JOIN tickets AS t
       ON t.service_id = s.id
      AND (t.created_at AT TIME ZONE 'Asia/Manila')::date
          = (now() AT TIME ZONE 'Asia/Manila')::date
GROUP BY s.id, s.name
ORDER BY tickets DESC, s.name;
```

The LEFT JOIN preserves all academic document services, including
services with zero tickets today. The Manila date condition is
inside the ON clause so unmatched services are not removed.

COUNT(t.id) ignores unmatched rows. AVG ignores NULL call timestamps
and calculates the average interval between joining and being called.

The Reports page displays the average in whole minutes using floor
division. Services without called tickets display a dash.

Before creating the five test tickets on December 9, 2026, the
query returned all three services with zero tickets and NULL average
waiting times. An independent PostgreSQL query confirmed that
there were no tickets created on that Manila date at that point.

![Daily summary and today's demand by document](screenshots/reports.png)

## Waiting-long scalar subquery

Requirements: FR-05 and FR-19.

The dashboard JOIN was extended with a scalar subquery that calculates
the historical average time between joining and being called.

The following is the updated WAITING_LIST query:

```sql
SELECT t.id, u.name AS person, u.requester_type, s.name AS service,
       t.status, t.created_at, t.called_at,
       t.status = 'waiting' AND (
           t.created_at < now() - (
               SELECT AVG(called_at - created_at)
               FROM tickets
               WHERE called_at IS NOT NULL
           )
       ) AS waiting_long
FROM tickets AS t
JOIN users AS u ON u.id = t.user_id
JOIN services AS s ON s.id = t.service_id
WHERE t.status IN ('waiting', 'called')
  AND (CAST(:service_id AS integer) IS NULL OR t.service_id = :service_id)
ORDER BY t.created_at, t.id;
```

The inner query returns one historical average interval. The outer
query compares each waiting ticket's creation time against that
interval.

The additional waiting-status condition prevents tickets that have
already been called from receiving the Waiting long badge.

If no tickets have ever been called, the average is NULL and no
waiting ticket receives the badge.

### Subquery correctness test

The test was performed on December 9, 2026, before creating the
five-ticket report dataset.

The historical average wait obtained directly from PostgreSQL was:

`1 day 16:11:05.244196`

| Ticket | Actual waiting interval | Expected waiting_long | Actual waiting_long | Match? |
| --- | --- | --- | --- | --- |
| 1 | 2 days 02:09:19.011084 | True | True | Yes |
| 20 | 2 days 00:55:48.966557 | True | True | Yes |
| 21 | 2 days 00:55:48.926810 | True | True | Yes |

All three tickets had waited longer than the historical average.
The unusually long intervals reflect the existing development
test data.

![Waiting-long badges on the staff dashboard](screenshots/waiting-long.png)

## Staff persona report: daily outcomes by document and requester type

Requirements: FR-10 and FR-20.

Mrs. Reyes needs to understand how document demand and queue
outcomes differ between students and alumni.

```sql
SELECT (t.created_at AT TIME ZONE 'Asia/Manila')::date AS day,
       s.name AS service,
       u.requester_type,
       COUNT(*) AS joined,
       COUNT(*) FILTER (WHERE t.status = 'waiting') AS waiting,
       COUNT(*) FILTER (WHERE t.status = 'called') AS called,
       COUNT(*) FILTER (WHERE t.status = 'served') AS served,
       COUNT(*) FILTER (WHERE t.status = 'no-show') AS no_show,
       COUNT(*) FILTER (WHERE t.status = 'left') AS left_queue
FROM tickets AS t
JOIN users AS u ON u.id = t.user_id
JOIN services AS s ON s.id = t.service_id
GROUP BY 1, s.id, s.name, u.requester_type
ORDER BY day DESC, s.name, u.requester_type;
```

The query joins tickets, users and services, then groups records by
Manila join date, academic document and requester type.

Filtered aggregates count all five supported ticket statuses.

For each group:

Joined = Waiting + Called + Served + No-show + Left.

The report uses the ticket's join date and current status, together
with the requester's current type. It does not represent the actual
date of service completion because the current schema does not
store a served_at timestamp.

![Daily outcomes by document and requester type](screenshots/persona-report.png)

## Manual correctness test

Test date: December 9, 2026 (Asia/Manila).

Five synthetic tickets were created through the RegistrarQueue
web application. Two tickets were called and served, one requester
left the queue, and two tickets remained waiting.

Existing December 7 tickets were preserved.

The intended document distribution was four COR tickets, one TOR
ticket and zero Report of grades tickets.

The intended outcomes were two served, one left and two waiting.

The actual requester-type distribution differed from the initial
test plan: all four COR requesters were Students and the TOR
requester was Alumni. The expected persona report was therefore
recalculated from the actual raw ticket records.

### Actual test dataset

| Ticket ID | Test requester | Requester type | Document | Final status |
| --- | --- | --- | --- | --- |
| 22 | week6a | Student | COR | served |
| 23 | week6b | Student | COR | served |
| 24 | week6c | Student | COR | left |
| 25 | week6d | Student | COR | waiting |
| 26 | week6e | Alumni | TOR | waiting |

COR = Certificate of registration.

TOR = Transcript of records.

### Independent verification query

The following read-only PostgreSQL query was executed on
December 9 to inspect the raw ticket records independently of
the Reports page:

```sql
SELECT t.id,
       u.name,
       u.requester_type,
       s.name AS service,
       t.status,
       t.created_at AT TIME ZONE 'Asia/Manila' AS joined_pht,
       t.called_at AT TIME ZONE 'Asia/Manila' AS called_pht,
       t.called_at - t.created_at AS wait
FROM tickets t
JOIN users u ON u.id = t.user_id
JOIN services s ON s.id = t.service_id
WHERE (t.created_at AT TIME ZONE 'Asia/Manila')::date
      = (now() AT TIME ZONE 'Asia/Manila')::date
ORDER BY t.id;
```

The query returned exactly five rows.

### Expected served percentage

Five tickets joined and two were served.

Served percentage = (2 / 5) * 100 = 40.0%.

### Expected average waiting time

The two called COR tickets had the following waiting intervals:

| Ticket | Waiting interval | Seconds |
| --- | --- | ---: |
| 22 | 00:10:01.532999 | 601.532999 |
| 23 | 00:09:20.918735 | 560.918735 |

Average wait:

(601.532999 + 560.918735) / 2 = 581.225867 seconds.

581.225867 / 60 = approximately 9.6871 minutes.

The template uses floor division to display whole minutes.
Therefore, the expected displayed average is 9 min.

### Expected versus actual results

| Query | Expected (by hand) | Actual | Match? |
| --- | --- | --- | --- |
| Daily summary, Dec. 9 | Joined 5, served 2, no-show 0, left 1, served 40.0% | Joined 5, served 2, no-show 0, left 1, served 40.0% | Yes |
| Daily summary, Dec. 7 | Joined 4, served 1, no-show 0, left 0, served 25.0% | Joined 4, served 1, no-show 0, left 0, served 25.0% | Yes |
| Today's demand: COR | 4 tickets | 4 tickets | Yes |
| Today's demand: TOR | 1 ticket | 1 ticket | Yes |
| Today's demand: Report of grades | 0 tickets | 0 tickets | Yes |
| COR average wait | 9 min after truncation | 9 min | Yes |
| TOR average wait | NULL, displayed as a dash | Dash | Yes |
| Report of grades average wait | NULL, displayed as a dash | Dash | Yes |
| Waiting-long subquery, earlier test | Tickets 1, 20 and 21 flagged | Tickets 1, 20 and 21 returned True | Yes |
| Persona: Dec. 9 COR Student | Joined 4, waiting 1, called 0, served 2, no-show 0, left 1 | Joined 4, waiting 1, called 0, served 2, no-show 0, left 1 | Yes |
| Persona: Dec. 9 TOR Alumni | Joined 1, waiting 1, called 0, served 0, no-show 0, left 0 | Joined 1, waiting 1, called 0, served 0, no-show 0, left 0 | Yes |
| Persona: Dec. 7 Report of grades Student | Joined 1, waiting 1, called 0, served 0, no-show 0, left 0 | Joined 1, waiting 1, called 0, served 0, no-show 0, left 0 | Yes |
| Persona: Dec. 7 TOR Student | Joined 3, waiting 2, called 0, served 1, no-show 0, left 0 | Joined 3, waiting 2, called 0, served 1, no-show 0, left 0 | Yes |

### Conclusion

All expected-versus-actual comparisons matched.

The daily summary correctly calculates ticket counts and served
percentages. The service report preserves services with zero tickets
and correctly calculates average waiting intervals. The scalar
subquery identifies tickets waiting longer than the historical
average. The staff persona report correctly groups ticket demand
and outcomes by date, document and requester type.

The Reports route returned HTTP 200, and the Python syntax check
for app.py and queries.py passed.

### Screenshot evidence

- [Three-table JOIN dashboard](screenshots/dashboard-join.png)
- [Queue position before serving](screenshots/place-before.png)
- [Queue position after serving](screenshots/place-after.png)
- [Waiting-long subquery](screenshots/waiting-long.png)
- [Daily summary and service reports](screenshots/reports.png)
- [Staff persona report](screenshots/persona-report.png)
