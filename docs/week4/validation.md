# Week 4 — Validation in Three Layers

## Browser Validation

The join form uses required fields, email input validation,
and maximum input lengths matching the database schema.

| Field | Validation |
| --- | --- |
| Name | Required, maximum 80 characters |
| Email | Required, email format, maximum 120 characters |
| Requester type | Required selection |
| Document service | Required selection |

## Flask Validation

Invalid POST requests were submitted using curl to bypass
browser validation.

| Rule | Layer | How I tested it | What happened |
| --- | --- | --- | --- |
| Email must be valid | Flask | Submitted invalid-email | HTTP 400 |
| Name must not be empty | Flask | Submitted an empty name | HTTP 400 |
| Service must exist | Flask | Submitted service_id=999999 | HTTP 400 |

All three invalid requests returned HTTP 400.

## Database Validation

PostgreSQL 17.12 was tested directly using psql to bypass
application-level validation.

| Rule | Layer | How I tested it | What happened |
| --- | --- | --- | --- |
| FOREIGN KEY | Database | Inserted a ticket with service_id=999999 | ERROR: insert or update on table "tickets" violates foreign key constraint "tickets_service_id_fkey" |
| CHECK: ticket status | Database | Updated ticket 1 to status lost | ERROR: new row for relation "tickets" violates check constraint "ck_tickets_status" |
| UNIQUE | Database | Inserted another user with test@example.com | ERROR: duplicate key value violates unique constraint "uq_users_email" |
| CHECK: processing duration | Database | Inserted a service with avg_minutes=0 | ERROR: new row for relation "services" violates check constraint "ck_services_avg_minutes" |
| NOT NULL | Database | Inserted a service with a NULL name | ERROR: null value in column "name" of relation "services" violates not-null constraint |
| RESTRICT | Database | Attempted to delete service 1 with existing tickets | ERROR: update or delete on table "services" violates foreign key constraint "tickets_service_id_fkey" on table "tickets" |

All six invalid database operations were rejected.

## Database Defaults

A valid ticket was inserted inside a transaction:

```sql
BEGIN;

INSERT INTO tickets (user_id, service_id)
VALUES (1, 3)
RETURNING id, status, created_at;

ROLLBACK;
```

The database returned:

| id | status | created_at |
| --- | --- | --- |
| 7 | waiting | 2026-12-06 19:54:10.694411+00 |

This confirms that PostgreSQL automatically generates the
ticket ID, initial status and creation timestamp.

The transaction was rolled back successfully.

```sql
SELECT COUNT(*) FROM tickets;
```

Result: 4 tickets.

## SQL Injection Prevention

RegistrarQueue uses SQLAlchemy ORM queries rather than
constructing SQL statements with user input in f-strings.

The following command was executed:

```powershell
git grep -nE 'f.*(SELECT|INSERT|UPDATE|DELETE)' -- '*.py'
```

Result: No matches were returned.

## Integrity Error Handling

The application catches IntegrityError exceptions and calls
db.session.rollback() when database operations fail.

## Conclusion

All three Flask validation requests returned HTTP 400.
All six invalid PostgreSQL operations were rejected.
Database-generated defaults and transaction rollback
were also successfully demonstrated.