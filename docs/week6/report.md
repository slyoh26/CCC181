# RegistrarQueue — Week 6 Report

## 1. Title details

**Application:** RegistrarQueue — University Registrar’s Office digital document-request queue.

**Author:** Sammy R. Ditanongun

**Student ID:** 2024-0709

**Section:** CS3B

**Date:** December 11, 2026

**Pull request:** [#7 — Week 6 queries, reports and REST API](https://github.com/slyoh26/CCC181/pull/7)

**Issue:** [#6](https://github.com/slyoh26/CCC181/issues/6)

## 2. Plan

RegistrarQueue lets students and alumni request a document, monitor their position and leave a queue. Registrar staff can filter tickets by document, call and serve requesters, manage document availability and examine demand and outcomes. The staff persona, Mrs. Reyes, needs daily document-level and requester-type reports.

- [Week 6 planning tables](plan.md) — questions, personas, requirement IDs and endpoint plan.
- [Requirements](../requirements.md) — implementation status.
- [API documentation](../api.md) — 14 endpoints with parameters and examples captured through actual HTTP requests.

## 3. Queries and where they appear

The following SQL is embedded directly from `queries.py` at report-generation time. Full testing notes and dashboard SELECT comparisons are in [queries.md](queries.md).

### Staff dashboard: SELECT reduction

| Request | Before SELECT statements | After SELECT statements | Rows verified |
| --- | ---: | ---: | ---: |
| `/staff` | 8 | 2 | 5 |
| `/staff?service_id=1` | 5 | 2 | 2 |

The dashboard also runs a separate waiting-count query based on a LEFT JOIN; therefore the measured result is **two SELECT statements**, not one total query per HTTP request.

```sql
SELECT s.id, s.name, COUNT(t.id) AS waiting_count
    FROM services AS s
    LEFT JOIN tickets AS t ON t.service_id = s.id AND t.status = 'waiting'
    GROUP BY s.id, s.name
    ORDER BY s.name
```

### Staff dashboard JOIN + scalar waiting-time subquery

**Requirements:** FR-05, FR-09, FR-19.

Returns requester, academic document, status, timestamps and a waiting-long flag in one joined query. Bind parameters prevent SQL string interpolation.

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
    ORDER BY t.created_at, t.id
```

![Staff dashboard JOIN + scalar waiting-time subquery](screenshots/dashboard-join.png)

![Waiting-long scalar subquery badge](screenshots/waiting-long.png)

### Queue position window functions

**Requirements:** FR-02, FR-03.

ROW_NUMBER and COUNT are partitioned by service. Ordering by created_at then id breaks timestamp ties.

```sql
WITH line AS (
        SELECT id,
               ROW_NUMBER() OVER (PARTITION BY service_id ORDER BY created_at, id) AS position,
               COUNT(*) OVER (PARTITION BY service_id) AS in_line
        FROM tickets
        WHERE status = 'waiting'
    )
    SELECT position, in_line FROM line WHERE id = :ticket_id
```

![Queue position window functions](screenshots/place-before.png)

![Same ticket after the first requester was served](screenshots/place-after.png)

### Daily Manila-date summary

**Requirements:** FR-20.

CTE + filtered aggregates compute joined, served, no-show, left and served percentage.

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
    LIMIT 7
```

![Daily Manila-date summary](screenshots/reports.png)

### Daily document demand and average wait

**Requirements:** FR-20.

LEFT JOIN retains services with zero tickets; Manila-day filter stays in ON.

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
    ORDER BY tickets DESC, s.name
```

![Daily document demand and average wait](screenshots/reports.png)

### Mrs. Reyes requester-type outcome report

**Requirements:** FR-10, FR-20.

Groups by Manila join date, document and Student/Alumni requester type, with filtered counts for each status.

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
    ORDER BY day DESC, s.name, u.requester_type
```

![Mrs. Reyes requester-type outcome report](screenshots/persona-report.png)

The staff persona report uses the current status and requester type with the **join date**. The current schema does not store a separate `served_at` field, so the daily grouping is not the calendar date service was completed.

## 4. Correctness: independently checked expectations versus results

Five fictional tickets were submitted on December 9, 2026: four COR (Student), one TOR (Alumni), with two served, one left and two waiting. The expected/actual values below come from [queries.md](queries.md), compared against independent SQL inspection.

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

![Report screenshot](screenshots/reports.png)

## 5. Concurrency and transactional safety

**Requirements:** FR-06, FR-22, NFR-02.

Two independent PostgreSQL terminals selected waiting tickets in the TOR queue. Terminal A locked ticket #20. Ordinary `FOR UPDATE` caused Terminal B to block. Repeating with `FOR UPDATE SKIP LOCKED` allowed Terminal B to select ticket #21 while Terminal A still held #20.

```sql
BEGIN;
SELECT id FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE SKIP LOCKED;
```

![FOR UPDATE blocking](screenshots/for-update-blocking.png)

![SKIP LOCKED selects separate tickets](screenshots/skip-locked.png)

`call_next_ticket(service_id)` in `queries.py` uses `.with_for_update(skip_locked=True)`, selects the oldest waiting ticket per document, and leaves commit/rollback to the caller. The API and HTML staff dashboard reuse it.

**RegistrarQueue-specific race:** two simultaneous joins could both check that no active ticket exists. The PostgreSQL partial unique index `uq_tickets_active_user_service` prevents two waiting/called tickets for the same `(user_id, service_id)` even when application-side checks overlap. The API rolls back conflicts and returns HTTP 409.

![Document-specific Call next](screenshots/call-next-by-document.png)

Full evidence: [concurrency.md](concurrency.md).

## 6. Performance and reviewed migration

**Benchmark:** 50 additional users and 200,000 additional tickets across approximately 90 days in an isolated database. Total tickets: 200,009. The original nine records remained in the original database.

**Migration:** `938fb46b7b12_add_ticket_indexes.py`, creating `ix_tickets_user_id`, `ix_tickets_waiting` (partial index on service_id and created_at WHERE status is waiting), and `ix_tickets_created_at`.

| Measure | Before | After |
| --- | --- | --- |
| Index chosen | `uq_tickets_active_user_service` | `ix_tickets_waiting` |
| Matching waiting tickets | 51 | 51 |
| Execution time | 0.130 ms | 0.107 ms |
| Planning time | 0.616 ms | 0.731 ms |

Measured execution time decreased by **17.69%** (approximately **1.21×**). Both plans used bitmap index scans and retained a sort. This is one measurement, not proof that all future queries will be that much faster. Most importantly, PostgreSQL selected the dedicated waiting index after migration.

### Actual baseline EXPLAIN ANALYZE

```text
QUERY PLAN                                                                   
-----------------------------------------------------------------------------------------------------------------------------------------------
 Sort  (cost=211.34..211.49 rows=59 width=12) (actual time=0.093..0.096 rows=51 loops=1)
   Sort Key: created_at, id
   Sort Method: quicksort  Memory: 26kB
   ->  Bitmap Heap Scan on tickets  (cost=9.51..209.60 rows=59 width=12) (actual time=0.039..0.051 rows=51 loops=1)
         Recheck Cond: ((service_id = 2) AND ((status)::text = ANY ('{waiting,called}'::text[])))
         Filter: ((status)::text = 'waiting'::text)
         Heap Blocks: exact=2
         ->  Bitmap Index Scan on uq_tickets_active_user_service  (cost=0.00..9.49 rows=59 width=0) (actual time=0.022..0.023 rows=51 loops=1)
               Index Cond: (service_id = 2)
 Planning Time: 0.616 ms
 Execution Time: 0.130 ms
(11 rows)
```

![Before](screenshots/explain-before.png)

### Actual indexed EXPLAIN ANALYZE

```text
QUERY PLAN                                                             
-----------------------------------------------------------------------------------------------------------------------------------
 Sort  (cost=244.46..244.64 rows=71 width=12) (actual time=0.074..0.077 rows=51 loops=1)
   Sort Key: created_at, id
   Sort Method: quicksort  Memory: 26kB
   ->  Bitmap Heap Scan on tickets  (cost=4.70..242.28 rows=71 width=12) (actual time=0.036..0.046 rows=51 loops=1)
         Recheck Cond: ((service_id = 2) AND ((status)::text = 'waiting'::text))
         Heap Blocks: exact=2
         ->  Bitmap Index Scan on ix_tickets_waiting  (cost=0.00..4.68 rows=71 width=0) (actual time=0.028..0.028 rows=51 loops=1)
               Index Cond: (service_id = 2)
 Planning Time: 0.731 ms
 Execution Time: 0.107 ms
(10 rows)
```

![After](screenshots/explain-after.png)

All three Alembic migrations were successfully applied on a clean rebuild database, and the three seed documents were verified. The original database was updated without removing its nine tickets.

![Clean database rebuild evidence](screenshots/database-rebuild.png)

![Large benchmark report](screenshots/benchmark-reports.png)

Full evidence: [performance.md](performance.md).

## 7. REST API

The Flask blueprint exposes 14 REST endpoints under `/api/v1`. It supports list/read/create/update/delete for tickets and document services, plus transaction-safe Call next. The separately named document-services routes share validation and service-model handlers. JSON errors use `{ "title": ..., "status": ..., "errors": ... }` (where `errors` appears for field-level validation).

The API validates required fields, requester type, email domain, service existence and availability, supported state transitions and allowed deletions. Lists use stable `created_at, id` order and limited pagination.

[Endpoint list and real request/response examples](../api.md).

![Successful HTTP 201 request](screenshots/postman-success.png)

![Expected HTTP 422 field errors](screenshots/postman-error.png)

## 8. Tests

The Postman Collection Runner completed **36 HTTP requests, 95 assertions passed, zero failures, zero errors** on December 11, 2026 at 08:50:37 AM. Average response time was 25 ms during the 5.509-second run.

- 36/36 actual HTTP statuses verified by `generate_part9.py --capture`.
- 88 Part 8 validation and lifecycle checks passed.
- Eight additional document-management checks passed.
- Part 7 JSON error and read-endpoint tests passed.
- Seven Part 5 route checks passed; rollback retained database data.
- Original nine tickets remained after API tests.

![95 passing Postman assertions](screenshots/postman-runner.png)

[Importable Postman v2.1 collection](RegistrarQueue.postman_collection.json) · [HTTP run output](test-output.txt) · [Part 8 test output](api-write-tests.txt) · [Management test output](api-management-tests.txt)

The collection was generated in Postman v2.1 JSON format, imported into Postman Scratch Pad and executed. Scratch Pad did not provide individual collection export; the generated importable collection is committed instead. Its successful execution is documented by the Runner screenshot.

## 9. Reflection

The most technically challenging part was preserving correctness when two staff members call the next ticket concurrently. The two-terminal experiment demonstrated why a simple SELECT followed by UPDATE can be unsafe and how `FOR UPDATE SKIP LOCKED` avoids assigning one ticket twice. I also had to adapt the generic API sample to the Student/Alumni roles, document availability, PostgreSQL CHECK constraints and eligible deletion rules specific to RegistrarQueue.

Before integrating a Flutter client, the most important improvement would be staff authentication and authorization for all destructive and administrative API routes. The current activity intentionally defers FR-21, so the API must remain local and use fictional data until staff actions are protected. Another possible future enhancement is batching queue positions rather than querying the window function once for each listed ticket.

## 10. AI tools and outside sources declaration

I used **ChatGPT (OpenAI)** as an AI programming assistant during Week 6 to plan the workflow, adapt and draft Python/Flask code, propose SQL queries and migration steps, generate API verification scripts and a Postman v2.1 collection, diagnose errors, and draft documentation/report text. I executed the commands locally, reviewed the implementation and evidence, captured actual PostgreSQL and Postman outputs, and verified the tests. I remain responsible for understanding and accurately presenting the submitted work.

External technical references used included the course-provided `hw6_queue_app_api.md` assignment and the project’s own Week 3 and Week 4 requirements, personas and prior implementation. No external test results were substituted for local measurements.

---

### Final verification notes

- FR-21 staff authentication remains **Later**; the app and API are not production-ready.
- Two isolated temporary databases (`registrarqueue_benchmark`, `registrarqueue_rebuild`) were left untouched after completing and documenting their tests.
- Seven-minute rehearsal record belongs in [demo-plan.md](demo-plan.md).
