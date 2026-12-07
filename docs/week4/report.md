# RegistrarQueue — Week 4 Report

## 1. Title Details

- **Application:** RegistrarQueue
- **Setting:** University Registrar's Office
- **Student Name:** Sammy R. Ditanongun
- **Course:** CCC181
- **Date:** December 7, 2026
- **Topic:** PostgreSQL, Docker and Data Persistence
- **Repository:** [CCC181](https://github.com/slyoh26/CCC181)
- **Pull Request:** [Week 4 — Pull Request #5](https://github.com/slyoh26/CCC181/pull/5)

RegistrarQueue is a queue management application designed for students and alumni requesting academic documents from the university registrar's office.

The application allows requesters to join a queue, monitor their ticket status, determine how many people are ahead of them and leave the queue when necessary. Registrar staff can manage tickets and document services through a dedicated dashboard.

For Week 4, the application was upgraded from in-memory Python lists to a persistent PostgreSQL database running in Docker.

## 2. Requirements

The requirements were designed around the needs of students, alumni and registrar staff.

### Requirements Summary

- Functional requirements: 22
- Non-functional requirements: 7

### Minimum Viable Product

The minimum viable product provides the following functionality:

- Queue registration using name, email, requester type and document service.
- Viewing ticket numbers, statuses and queue positions.
- Live ticket status updates.
- Leaving the queue before being called.
- Staff dashboard for managing active tickets.
- Calling, serving and marking tickets as no-show.
- Filtering tickets by document service.
- Displaying waiting ticket counts.
- Creating, editing and deactivating document services.
- Deleting tickets and unused services.
- Persistent database storage.
- Validation of requester and service information.
- Prevention of duplicate active tickets for the same requester and service.

These features address the primary problem of managing registrar queues while allowing requesters to monitor their position without continuously standing in a physical line.

### Setting-Specific Requirements

RegistrarQueue distinguishes between two requester types:

- Student
- Alumni

The application provides three initial academic document services:

- Transcript of Records (TOR)
- Certificate of Registration (COR)
- Report of Grades

These features distinguish RegistrarQueue from a general-purpose queue management application.

### Requirements Feedback

The requirements review and corresponding feedback are documented in the feedback section of the requirements document.

The application design emphasizes service-specific queues, requester classification, queue visibility and the preservation of ticket records.

The requirements were further refined during the schema self-review to prevent duplicate active tickets and support service availability management.

### Deferred Functionality

The following features are deferred to future development weeks:

- Staff authentication and authorization.
- Advanced reporting and analytics.

Full requirements, priorities, MVP requirement IDs and feedback documentation: [Requirements](../requirements.md).

## 3. Entity Relationship Diagram

![RegistrarQueue ERD](erd.png)

The database consists of three related tables:

- users
- services
- tickets

### Relationships

1. One user can have many tickets, but each ticket belongs to exactly one user.

2. One service can have many tickets, but each ticket belongs to exactly one service.

3. Users and services are indirectly associated through their tickets.

The foreign keys are stored in the tickets table because it represents the many side of both relationships.

The queue itself is not a separate database table. It is represented by waiting tickets belonging to a particular service, ordered by their creation time and ticket ID.

Full schema documentation: [Database Schema](schema.md).

## 4. Database Schema

PostgreSQL 17 is used as the relational database management system. SQLAlchemy models define the application-level representation of the database tables.

### Users Table

The users table stores information about requesters and provides support for staff roles.

| Column | PostgreSQL Type | Constraints |
| --- | --- | --- |
| id | INTEGER | PRIMARY KEY |
| name | VARCHAR(80) | NOT NULL, CHECK nonblank |
| email | VARCHAR(120) | NOT NULL, UNIQUE, CHECK email format |
| role | VARCHAR(20) | NOT NULL, CHECK allowed roles |
| requester_type | VARCHAR(20) | CHECK valid requester type based on role |

The email address uniquely identifies a user, allowing the same requester to obtain tickets for different services without creating duplicate user records.

The requester_type column distinguishes students from alumni. Staff users are not required to have a requester type.

### Services Table

The services table stores information about the academic document services offered by the registrar.

| Column | PostgreSQL Type | Constraints |
| --- | --- | --- |
| id | INTEGER | PRIMARY KEY |
| name | VARCHAR(120) | NOT NULL, UNIQUE, CHECK nonblank |
| avg_minutes | INTEGER | NOT NULL, CHECK greater than zero |
| active | BOOLEAN | NOT NULL, DEFAULT true |

The active column allows staff to deactivate a service without deleting its existing ticket records.

The avg_minutes column stores an estimated processing duration and rejects zero or negative values.

### Tickets Table

The tickets table stores individual queue registrations.

| Column | PostgreSQL Type | Constraints |
| --- | --- | --- |
| id | INTEGER | PRIMARY KEY |
| user_id | INTEGER | NOT NULL, FOREIGN KEY, ON DELETE RESTRICT |
| service_id | INTEGER | NOT NULL, FOREIGN KEY, ON DELETE RESTRICT |
| status | VARCHAR(20) | NOT NULL, CHECK allowed statuses |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() |
| called_at | TIMESTAMPTZ | CHECK timestamp consistency |

### Supported Ticket Statuses

| Status | Description |
| --- | --- |
| waiting | The requester is waiting to be called. |
| called | The requester has been called by staff. |
| served | The request has been completed. |
| no-show | The requester did not respond or appear. |
| left | The requester voluntarily left the queue. |

### Database Constraints

The database uses the following integrity mechanisms:

- PRIMARY KEY to uniquely identify records.
- FOREIGN KEY to ensure tickets reference existing users and services.
- NOT NULL to prevent missing required information.
- UNIQUE to prevent duplicate email addresses and service names.
- CHECK to reject invalid values and inconsistent timestamps.
- RESTRICT to protect referenced records from deletion.
- A partial unique index to prevent duplicate active tickets for the same user and service.

The schema also uses timezone-aware timestamps to ensure consistent storage of ticket creation and calling times.

### PostgreSQL Schema Inspection

The database schema can be inspected using the following commands:

```sql
\d users
\d services
\d tickets
```

The database structure is defined by the committed SQLAlchemy models and migration files.

Additional schema documentation: [schema.md](schema.md).

## 5. Design Decisions

### Decision 1: Separate Users, Services and Tickets

**Related requirements:** FR-01, FR-10, FR-11 and FR-17.

I separated requester information, document services and queue registrations into three tables instead of storing all information in a single table.

This reduces unnecessary duplication because a requester may need several academic documents on different occasions.

The requester_type column belongs to the users table because being a student or alumnus describes the requester rather than the document being requested.

This design also makes it easier to retrieve all tickets associated with a particular requester or service.

### Decision 2: Calculate Queue Positions Dynamically

**Related requirements:** FR-02, FR-06 and FR-18.

I decided not to store queue positions as a separate database column.

Instead, the application calculates the number of people ahead of a requester by counting earlier waiting tickets belonging to the same service.

Tickets are ordered using created_at and ticket ID to ensure consistent ordering, including when tickets have identical creation timestamps.

This approach prevents outdated queue positions and eliminates the need to update multiple database records whenever a ticket is called, removed or marked as left.

### Decision 3: Preserve Historical Records

**Related requirements:** FR-04, FR-14, FR-15 and FR-16.

I implemented soft deletion for requesters leaving the queue and service deactivation.

When a requester leaves, the ticket status changes to left instead of deleting the record.

Similarly, a service can be deactivated without removing its associated tickets.

Foreign keys use RESTRICT to prevent the deletion of users or services that are still referenced by tickets.

Hard deletion remains a separate operation for cases where a record must be permanently removed.

Preserving historical records will make future reporting and analysis more useful to registrar staff.

## 6. Schema Self-Review

Before implementing the database models, I reviewed the proposed schema to identify potential integrity and consistency problems.

### Problem 1: Duplicate Active Tickets

A requester could accidentally submit multiple tickets for the same document service.

This could result in inaccurate queue counts and allow one requester to occupy multiple positions in the same queue.

**Change made:** A partial unique index was introduced to prevent multiple active tickets for the same user and service.

The restriction applies to waiting and called tickets. Requesters can obtain another ticket after their previous ticket reaches a terminal status.

### Problem 2: Invalid Email Addresses

A VARCHAR column alone does not guarantee that the stored value is a valid email address.

Invalid email addresses could result in inaccurate requester information.

**Change made:** An email-format CHECK constraint was introduced at the database level.

Flask also validates the email address before attempting to save the requester.

### Problem 3: Inconsistent Ticket Timestamps

A ticket could contain a called_at timestamp earlier than its created_at timestamp.

A called or served ticket could also incorrectly have no calling timestamp.

**Change made:** CHECK constraints were introduced to ensure that:

- called_at cannot be earlier than created_at.
- Called and served tickets must have a called_at timestamp.

### Additional Improvements

- Queue positions are calculated instead of stored.
- Service processing durations must be positive.
- Foreign keys protect related historical records.
- Timestamps use timezone-aware database types.
- Services can be deactivated without deleting their history.
- Duplicate service names are rejected.

Full self-review: [Schema Self-Review](schema-review.md).

## 7. Database Migrations

Flask-Migrate and Alembic are used to manage database schema changes.

Using migrations allows the database structure to be reproduced consistently without manually creating tables.

### Migration 1: Initial Tables

File: `migrations/versions/beb2dd16b8ba_initial_tables.py`

Creates the users, services and tickets tables, including their primary keys, foreign keys, CHECK constraints, UNIQUE constraints and partial unique index.

### Migration 2: Service Availability

File: `migrations/versions/6e17ca5a586c_add_services_active.py`

Adds the active Boolean column to the services table, allowing staff to deactivate services while preserving historical ticket records.

The column defaults to true so that existing services remain available after applying the migration.

### Seed Data

The seed command initializes the registrar's document services.

| Service | Estimated Processing Duration |
| --- | ---: |
| Transcript of Records (TOR) | 10 minutes |
| Certificate of Registration (COR) | 5 minutes |
| Report of Grades | 5 minutes |

These processing durations are initial development estimates rather than measured registrar processing times.

The seed command is designed to avoid creating duplicate services when executed repeatedly.

### Database Initialization

```bash
docker compose up -d
flask --app app db upgrade
flask --app app seed
flask --app app run --debug
```

The migration files are included in the repository so that another developer can reproduce the database structure.

## 8. CRUD Operations

The application uses PostgreSQL for its queue operations instead of in-memory Python lists.

### Create — Join Queue

**Route:** POST /join

**Requirement:** FR-01

The requester enters their name, email address, requester type and selected document service.

Flask validates the submitted information, creates or retrieves the corresponding user and creates a new ticket in PostgreSQL.

Duplicate active tickets for the same requester and service are prevented.

![Create ticket evidence](screenshots/07-valid-post.png)

### Read — My Place

**Route:** GET /ticket/<ticket_id>

**Requirement:** FR-02

The requester can view their ticket number, current status, selected document service and the number of waiting requesters ahead of them.

The information is retrieved from PostgreSQL, and the queue position is calculated dynamically.

The page also periodically retrieves updated ticket information.

![My Place page](screenshots/08-my-place.png)

### Update — Call Next

**Route:** Staff Call Next POST route

**Requirement:** FR-06

The staff member calls the earliest waiting ticket for the selected service.

The application changes the ticket status from waiting to called and records the called_at timestamp.

Database row locking is used when selecting the next waiting ticket to reduce conflicting updates.

![Call next evidence](screenshots/09-call-next.png)

### Soft Delete — Leave Queue

**Route:** Ticket Leave POST route

**Requirement:** FR-04

A requester can voluntarily leave the queue while their ticket is waiting.

The application changes the ticket status to left instead of permanently deleting the record.

The ticket is excluded from the active queue but remains available in the database for future reporting.

![Soft delete evidence](screenshots/09-soft-delete.png)

### Hard Delete — Delete Ticket

**Route:** POST /staff/tickets/<ticket_id>/delete

**Requirement:** FR-15

Staff can permanently delete a ticket after confirming the operation.

Unlike soft deletion, this operation removes the corresponding database record.

The operation can be verified by querying PostgreSQL for the deleted ticket ID.

![Hard delete evidence](screenshots/09-hard-delete.png)

### Additional CRUD Functionality

The staff dashboard and service management interface also support:

- Serving called tickets.
- Marking tickets as no-show.
- Filtering tickets by document service.
- Displaying waiting ticket counts.
- Creating document services.
- Updating service names and processing durations.
- Activating and deactivating services.
- Deleting unused services.

Services referenced by existing tickets cannot be deleted.

Operations that modify database records use POST requests rather than GET requests.

## 9. Validation

RegistrarQueue implements validation at three layers: the browser, Flask and PostgreSQL.

This approach ensures that invalid information is rejected even when a user bypasses one validation layer.

### Layer 1: Browser Validation

The join form uses HTML validation attributes to improve the user experience.

These include:

- Required input fields.
- Email input validation.
- Maximum input lengths.
- Selection of an available document service.

Browser validation provides immediate feedback before information is submitted to Flask.

### Layer 2: Flask Validation

Flask validates incoming requests independently of browser validation.

The application checks requester names, email addresses, requester types and selected services before saving information.

Invalid POST requests were submitted using curl.

| Test | Result |
| --- | --- |
| Invalid email address | HTTP 400 |
| Empty requester name | HTTP 400 |
| Nonexistent service ID | HTTP 400 |

All three invalid requests were rejected.

The application also prevents requesters from joining inactive services and handles duplicate active ticket submissions.

### Layer 3: PostgreSQL Validation

Database constraints were tested directly using psql.

| Constraint | Invalid Operation | Result |
| --- | --- | --- |
| FOREIGN KEY | Insert ticket referencing nonexistent service | Rejected |
| CHECK | Assign invalid ticket status | Rejected |
| UNIQUE | Insert duplicate email address | Rejected |
| CHECK | Set processing duration to zero | Rejected |
| NOT NULL | Insert service with NULL name | Rejected |
| RESTRICT | Delete service referenced by tickets | Rejected |

All six invalid database operations were rejected.

These tests demonstrate that PostgreSQL protects the integrity of the data independently of the application interface.

### Most Useful PostgreSQL Error

The most useful database error was the foreign key restriction encountered when attempting to delete a service referenced by existing tickets.

```text
ERROR: update or delete on table "services" violates
foreign key constraint "tickets_service_id_fkey"
on table "tickets"

DETAIL: Key (id)=(1) is still referenced from table
"tickets".
```

This error demonstrates why foreign key constraints are important.

Without this restriction, deleting a document service could leave existing tickets referencing a nonexistent service.

The constraint preserves the relationship between tickets and services even when an operation bypasses Flask.

### Database Defaults and Rollback

A valid ticket insertion was also performed to verify that PostgreSQL automatically assigns default values.

The insertion returned the following record:

| ID | Status | Created At |
| --- | --- | --- |
| 7 | waiting | 2026-12-06 19:54:10.694411+00 |

The transaction was rolled back successfully, leaving the original four tickets in the database.

This demonstrates how transactions can be used to test database operations without permanently modifying existing records.

### SQL Injection Prevention

The application uses SQLAlchemy ORM queries instead of constructing SQL statements by directly inserting user input into SQL strings.

The Git search for SQL statements constructed using Python f-strings returned no matches.

Database IntegrityError exceptions are handled with transaction rollback where implemented.

Full validation commands and recorded results: [Validation Tests](validation.md).

## 10. Persistence

The purpose of the persistence test is to determine whether queue records survive the restart of Flask and PostgreSQL.

The application uses a PostgreSQL named Docker volume to store database information independently of the container lifecycle.

### Before Restart

#### Staff Dashboard

![Staff dashboard before restart](screenshots/11-dashboard-before.png)

#### PostgreSQL Records

![PostgreSQL records before restart](screenshots/11-database-before.png)

The database records are inspected using the following query:

```sql
SELECT id, status, service_id, created_at
FROM tickets
ORDER BY id;
```

### Restart Procedure

The persistence testing procedure consists of the following steps:

1. Stop the Flask application.
2. Run docker compose down.
3. Verify that the PostgreSQL container is stopped.
4. Run docker compose up -d.
5. Wait until PostgreSQL becomes healthy.
6. Restart the Flask application.
7. Open the staff dashboard.
8. Execute the same PostgreSQL query.
9. Compare the records before and after restarting.

The named Docker volume is retained during this procedure.

### After Restart

#### Staff Dashboard

![Staff dashboard after restart](screenshots/11-dashboard-after.png)

#### PostgreSQL Records

![PostgreSQL records after restart](screenshots/11-database-after.png)

### Persistence Result

The acceptance criterion for NFR-01 is that all ticket IDs, statuses, service IDs and creation timestamps remain unchanged after restarting Flask and PostgreSQL.

The before-and-after evidence above and the recorded results in the persistence testing document provide the basis for evaluating this requirement.

### Rebuild from Scratch

The rebuild procedure verifies whether the application can reconstruct its database using the committed migrations and seed command.

The following commands are used:

```bash
docker compose down -v
docker compose up -d
flask --app app db upgrade
flask --app app seed
flask --app app run --debug
```

Unlike a normal restart, docker compose down -v removes the existing database volume.

The migrations recreate the database structure, while the seed command restores the initial registrar document services.

A successful rebuild requires the application to open normally, display the initial services and accept a new queue registration.

The actual persistence comparison and rebuild outcome are documented in [Persistence Testing](persistence.md).

## 11. Reflection

### What Was the Hardest Part This Week?

The hardest part of this activity was transitioning RegistrarQueue from in-memory Python lists to a relational PostgreSQL database while maintaining the functionality of the existing application.

Previously, queue operations were relatively straightforward because tickets and services were stored directly in Python lists. After introducing PostgreSQL, I needed to consider relationships between tables, foreign keys, database constraints, transactions and migrations.

Configuring Docker and connecting Flask to PostgreSQL also introduced challenges. One issue encountered during development involved the database connection configuration, which required using the correct host address before Flask could communicate successfully with PostgreSQL.

Another challenge was ensuring that existing queue operations continued to work correctly after replacing the original data storage implementation.

Through this activity, I learned that database integration involves more than simply saving information. It also requires designing the data carefully, protecting its integrity and ensuring that application operations remain consistent.

### Which Requirement Was the Hardest to Make Testable?

The requirement I found hardest to make testable was NFR-01, which concerns data persistence.

It is easy to state that an application must retain its data, but this statement needs specific conditions before it can be properly tested.

For RegistrarQueue, persistence means that ticket IDs, statuses, associated services and creation timestamps must remain unchanged after stopping and restarting both Flask and PostgreSQL.

To evaluate this requirement, the database records must be inspected before and after restarting the application and its database container.

This taught me the importance of defining measurable acceptance criteria rather than writing requirements that are too general.

### What Report Would Registrar Staff Want in Week 5?

A useful report for registrar staff would show the number of document requests received per service per day, grouped by ticket status.

The report could include:

- Total document requests received.
- Number of requests successfully served.
- Number of requests still waiting.
- Number of no-show requesters.
- Number of requesters who left the queue.

For example, registrar staff could determine how many students and alumni requested transcripts, certificates of registration or reports of grades on a particular day.

They could also identify which document services experience the highest demand and which services have the most requesters leaving before being served.

This information could help the registrar improve resource allocation, identify potential queue management problems and make better operational decisions.

The existing users, services and tickets tables provide the information needed to implement this report in Week 5.

### Overall Learning

This activity helped me understand the relationship between software requirements, database design and application implementation.

I learned why database constraints are necessary even when validation already exists in the browser and application.

I also gained practical experience with Docker, PostgreSQL, SQLAlchemy, Flask-Migrate, relational database design and database testing.

Most importantly, I learned that a reliable application must not only provide the expected functionality but also preserve accurate and consistent data throughout its lifecycle.

## 12. Declaration

ChatGPT by OpenAI was used as an AI-assisted development and learning tool throughout this activity.

Its assistance included:

- Understanding and organizing the assignment requirements.
- Planning the database implementation.
- Drafting and reviewing functional and non-functional requirements.
- Designing database tables, relationships and constraints.
- Generating and revising implementation code.
- Configuring Docker and PostgreSQL.
- Debugging Flask and database connection issues.
- Preparing SQL validation commands.
- Explaining database migrations and transactions.
- Explaining Git and GitHub workflows.
- Drafting technical documentation, reflections and this report.

The Week 4 activity instructions and their example implementation were also used as references.

The application was adapted to the university registrar setting, including its document services, requester classifications and queue management requirements.

Local development and testing used Flask, Docker, PostgreSQL, curl and psql.

The current application is intended for local development and testing using fictional requester information.

Staff authentication and authorization remain deferred to Week 11. Therefore, the application is not yet suitable for production deployment or processing real student records.