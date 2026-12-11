
# RegistrarQueue - Week 6 Demonstration Plan

## Seven-minute presentation

| Time | Component | Demonstration |
| --- | --- | --- |
| 0:00-1:00 | Problem | Explain the registrar queue problem, student and alumni requesters, Mrs. Reyes as the staff persona, and the MVP. |
| 1:00-3:00 | User flow | Open the Join page at phone width. Join an academic document queue using fictional details. Show My Place, open the staff dashboard, select the document, call the ticket and mark it served. |
| 3:00-4:00 | Data | Show the ERD, PostgreSQL ticket records and the Reports page. Explain the daily summary, document demand and requester-type outcomes. |
| 4:00-6:00 | API | Run the 36-request Postman collection. Show the passing assertions and demonstrate a request returning 422 or 409. |
| 6:00-7:00 | Code | Explain call_next_ticket() in queries.py, including filtering, FIFO ordering, row locking and transaction handling. |

## Preparation

Before presenting:

1. Start Docker Desktop.
2. Activate the Python virtual environment.
3. Run docker compose up -d.
4. Verify the database migration is at head.
5. Verify that the academic documents are seeded.
6. Start Flask on port 5000.
7. Open the Join page, staff dashboard and Reports page.
8. Open the ERD and PostgreSQL terminal.
9. Open the Postman collection.
10. Prepare fictional requester details.
11. Keep screenshots and documentation available locally.

## Failure plan

If the internet connection fails, the Flask application,
PostgreSQL database and Postman collection can run locally.

If a live demonstration fails, show the previously captured
screenshots and actual test evidence.

Backup evidence:

- screenshots/dashboard-join.png
- screenshots/place-before.png
- screenshots/place-after.png
- screenshots/reports.png
- screenshots/persona-report.png
- screenshots/skip-locked.png
- screenshots/explain-after.png
- screenshots/postman-runner.png
- screenshots/postman-success.png
- screenshots/postman-error.png

Do not delete the development database to prepare the demo.

## Expected questions and answers

### Data: Why these tables and keys?

The users table stores requesters, services stores academic
documents, and tickets connects a requester to a document.

Primary keys uniquely identify records. Foreign keys prevent
tickets from referencing nonexistent users or documents.

ON DELETE RESTRICT protects referenced records. The partial
unique index prevents a requester from having multiple active
tickets for the same document.

### Queries: How does the JOIN work?

The tickets table contains user_id and service_id.

The dashboard joins tickets to users and services using
these foreign keys. This retrieves requester and document
information together instead of repeatedly loading each
related record.

### Queries: How is queue position calculated?

ROW_NUMBER assigns a position within each document queue.

PARTITION BY service_id keeps the queues independent.
ORDER BY created_at, id provides stable FIFO ordering.

COUNT over the partition provides the number of waiting
tickets in the same queue.

### Queries: Where is the index used?

The partial index ix_tickets_waiting contains waiting tickets
and is indexed by service_id and created_at.

EXPLAIN ANALYZE showed PostgreSQL selecting this index for
the waiting queue query.

The recorded execution time changed from 0.130 ms to
0.107 ms in the measured comparison.

### Concurrency: What if two staff call next simultaneously?

FOR UPDATE locks the selected ticket until the transaction
finishes.

SKIP LOCKED allows another transaction to skip a locked
ticket and select the next available waiting ticket.

The two-terminal experiment demonstrated that ordinary
FOR UPDATE blocked the second transaction, while SKIP LOCKED
allowed it to select a different ticket.

### Concurrency: What if a requester joins twice?

The application checks for an existing active ticket.

The PostgreSQL partial unique index provides a database-level
guarantee for the same requester and document, even when
requests overlap.

Conflicting API requests return HTTP 409.

### API design: Why PATCH instead of PUT?

PATCH modifies selected fields, such as a ticket's status
or a document's availability.

PUT normally represents replacement of the entire resource.

### API design: Why these HTTP status codes?

- 200: Successful read or update.
- 201: Resource created, with a Location header.
- 204: Successful deletion with no response body.
- 400: Malformed request or invalid query parameter.
- 404: Resource or route not found.
- 405: Unsupported HTTP method.
- 409: Duplicate request or invalid state transition.
- 422: Invalid field values.
- 500: Unexpected server error.

### Validation: What if someone bypasses the HTML form?

The API performs server-side validation.

PostgreSQL constraints provide an additional integrity layer.
Integrity errors are handled with transaction rollback and
appropriate JSON responses.

### Process: How was the feature developed?

GitHub issue #6 tracks the Week 6 requirements.

Development took place on feature/week6-api, with commits
after the major implementation and verification checkpoints.

The pull request contains the changes, requirements and
supporting evidence.

## Final demonstration extension

For the December 16 demonstration, allocate an additional
two to three minutes for the Flutter application and
incorporate feedback from the initial presentation.

## Rehearsal record

Status: Pending timed rehearsal.

Actual duration: To be recorded after rehearsal.

Adjustments: To be recorded after rehearsal.
