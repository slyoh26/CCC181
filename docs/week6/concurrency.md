
# Week 6 — Concurrency and Transactions

## Objective

Ensure that two registrar staff members calling the next
requester concurrently cannot claim the same available ticket.

Requirements: FR-06, FR-22, NFR-02.

## 1. Test environment

- Database: PostgreSQL 17.12 in Docker
- Application: RegistrarQueue
- Document: Transcript of records (TOR)
- Service ID: 1
- Two independent PostgreSQL sessions

The waiting tickets before the experiment were:

| Position | Ticket ID | Status |
| --- | ---: | --- |
| 1 | 20 | waiting |
| 2 | 21 | waiting |
| 3 | 26 | waiting |

## 2. Experiment A: FOR UPDATE

The following statements were executed in two PostgreSQL
terminals.

```sql
BEGIN;

SELECT id FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE;
```

### Observed results

Terminal A returned ticket #20 and held its row lock.

Terminal B attempted the same query but blocked because
Terminal A had not released the lock.

![FOR UPDATE blocking](screenshots/for-update-blocking.png)

Ordinary FOR UPDATE protects the selected row but causes
another transaction attempting to lock it to wait.

## 3. Experiment B: FOR UPDATE SKIP LOCKED

The experiment was repeated using the following statements
in both terminals.

```sql
BEGIN;

SELECT id FROM tickets
WHERE service_id = 1 AND status = 'waiting'
ORDER BY created_at, id
LIMIT 1 FOR UPDATE SKIP LOCKED;
```

### Observed results

Terminal A returned ticket #20.

Terminal B returned ticket #21 while Terminal A's transaction
was still open.

![SKIP LOCKED experiment](screenshots/skip-locked.png)

| Experiment | Terminal A | Terminal B | Result |
| --- | --- | --- | --- |
| FOR UPDATE | Ticket 20 | Blocked | Pass |
| FOR UPDATE SKIP LOCKED | Ticket 20 | Ticket 21 | Pass |

SKIP LOCKED allows another staff member to claim the next
available waiting ticket instead of waiting for the first
ticket's lock to be released.

The experiments selected and locked rows without changing
ticket statuses.

## 4. Flask implementation

The reusable call_next_ticket(service_id) function in
queries.py:

- Filters tickets by the selected document service.
- Selects only waiting tickets.
- Orders by created_at and id.
- Limits the selection to one ticket.
- Uses with_for_update(skip_locked=True).
- Changes the selected ticket to called.
- Records called_at using PostgreSQL time.

The Flask route owns the transaction. It commits successful
updates and rolls back when no ticket is available or an
exception occurs.

Keeping transaction management in the caller allows the
same function to be reused by the REST API.

The generated PostgreSQL statement was:

```sql
SELECT tickets.id, tickets.user_id, tickets.service_id,
       tickets.status, tickets.created_at, tickets.called_at
FROM tickets
WHERE tickets.service_id = %(service_id_1)s::INTEGER
  AND tickets.status = %(status_1)s::VARCHAR
ORDER BY tickets.created_at, tickets.id
LIMIT %(param_1)s::INTEGER
FOR UPDATE SKIP LOCKED;
```

The dashboard displays one Call next button per document
when no document filter is selected.

![Document-specific Call next buttons](screenshots/call-next-by-document.png)

## 5. Application verification

### Reusable function

The function was tested in the Flask shell using service 1.

| Check | Expected | Actual | Result |
| --- | --- | --- | --- |
| Selected ticket | 20 | 20 | Pass |
| Updated status | called | called | Pass |
| Called timestamp | Non-null | 2026-12-10 18:03:10.238998+00:00 | Pass |
| Status after rollback | waiting | waiting | Pass |

### Flask route

A temporary Flask test-client script created synthetic
services, a requester and a waiting ticket.

The script produced the following output:

```text
PASS: Call next selects the correct service.
PASS: Ticket status changed to called.
PASS: Called timestamp recorded.
PASS: Redirect preserves the service filter.
PASS: Empty queue handled safely.
PASS: Invalid service IDs return HTTP 400.
PASS: Nonexistent service returns HTTP 404.
Test transaction rolled back.
```

Route commits were temporarily replaced with flushes to
allow the test transaction to be rolled back. This verifies
route behavior and database updates within a transaction,
but does not independently verify durable commits.

A subsequent PostgreSQL query confirmed that all nine
existing tickets retained their original statuses.

## 6. RegistrarQueue-specific race condition

### Duplicate active document requests

A student or alumnus could submit two requests for the same
academic document simultaneously, for example by opening
the join form in two browser tabs.

Both requests might check for an existing active ticket
before either request inserts its new ticket. Without a
database constraint, both requests could create active
tickets for the same requester and document.

### Prevention

RegistrarQueue uses the partial unique index
uq_tickets_active_user_service on user_id and service_id
for tickets whose status is waiting or called.

Its uniqueness rule is equivalent to:

```sql
CREATE UNIQUE INDEX uq_tickets_active_user_service
ON tickets (user_id, service_id)
WHERE status IN ('waiting', 'called');
```

This allows a requester to have active tickets for different
documents, but prevents multiple active tickets for the
same document.

Application-level duplicate checks provide useful feedback.
The database uniqueness rule provides the final protection
when concurrent requests pass those checks simultaneously.

A conflicting insertion is rejected by PostgreSQL. The
application must roll back the failed transaction and
return a conflict response.

A UNIQUE constraint or unique index is the appropriate
protection for this race because two transactions may
attempt to insert a row that does not exist yet.

## 7. Conclusion

The two-terminal experiments demonstrated that ordinary
FOR UPDATE blocks a competing transaction, while
FOR UPDATE SKIP LOCKED allows two transactions to select
different available tickets.

The Flask implementation uses the same locking mechanism
and restricts Call next to a specific document service.

Transactions remain short, and the reusable function
supports future REST API integration.
