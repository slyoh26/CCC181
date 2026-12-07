
# RegistrarQueue Database Schema

## 1. Requirements and Data Identification

This schema is based on the functional requirements in
[RegistrarQueue Requirements](../requirements.md).

### 1.1 Noun Analysis

| Req ID | Requirement | Nouns | Table or column |
| --- | --- | --- | --- |
| FR-01 | A **requester** joins the **queue** using their **name**, **email**, **requester type**, and requested **document**. | Requester, queue, name, email, requester type, document | users, tickets, users.name, users.email, users.requester_type, services |
| FR-02 | A requester views their **ticket number**, **status**, and **people ahead**. | Ticket number, status, people ahead | tickets.id, tickets.status, computed queue position |
| FR-03 | A requester sees when their **ticket** is **called**. | Ticket, called status | tickets.status, tickets.called_at |
| FR-04 | A requester leaves the **queue** while retaining their **ticket record**. | Queue, ticket record | tickets.status |
| FR-05 | Staff view waiting and called **tickets**. | Tickets, status | tickets, tickets.status |
| FR-06 | Staff call the next waiting **ticket** in a **document queue**. | Ticket, document queue | tickets.status, tickets.created_at, tickets.called_at, tickets.service_id |
| FR-07 | Staff mark a called **ticket** as served. | Ticket, served status | tickets.status |
| FR-08 | Staff mark an active **ticket** as no-show. | Ticket, no-show status | tickets.status |
| FR-09 | Staff filter **tickets** by academic **document**. | Tickets, document | tickets.service_id, services.id |
| FR-10 | A requester identifies their **requester type** as Student or Alumni. | Requester type | users.requester_type |
| FR-11 | A requester selects an academic **document service**. | Document service | services.id, services.name |
| FR-12 | Staff add a new **document service**. | Document service | services |
| FR-13 | A registrar staff member can update the name and estimated processing duration of an existing document service. | Must | Yes | This week |
| FR-14 | Staff deactivate a **document service** while preserving its **tickets**. | Document service, tickets | services.active, tickets.service_id |
| FR-15 | Staff permanently delete an eligible **ticket**. | Ticket | tickets.id |
| FR-16 | Staff delete a **document service** only if no **tickets** reference it. | Document service, tickets | services.id, tickets.service_id |
| FR-17 | A requester retrieves their existing **ticket** after a restart. | Ticket | tickets.id and persisted records |
| FR-18 | Staff see the **waiting count** for each **document service**. | Waiting count, document service | Computed count, tickets.status, tickets.service_id |
| FR-19 | Staff view ticket **creation time** and **call time**. | Creation time, call time | tickets.created_at, tickets.called_at |
| FR-20 | Staff review daily **counts** of served, left, and no-show **tickets** by **service**. | Counts, tickets, service | tickets.status, tickets.created_at, tickets.service_id; future status-event timestamps may be needed |
| FR-21 | Staff authenticate before accessing protected **staff functions**. | Staff identity, credentials, role | users.email, users.role; credential storage deferred |
| FR-22 | A requester is prevented from creating another active ticket for the same document service while an existing ticket is waiting or called. | Must | Yes | This week |

The queue is not a separate table. It is derived from
waiting tickets belonging to a selected service, ordered
by created_at and then id.

Queue positions and waiting counts are calculated rather
than stored.

## 2. Tables and Columns

### users

Stores the identity and classification of people using
RegistrarQueue.

Columns:
- id
- name
- email
- role
- requester_type

### services

Stores the academic document services offered by the
registrar.

Columns:
- id
- name
- avg_minutes
- active

### tickets

Stores individual queue entries and their current statuses.

Columns:
- id
- user_id
- service_id
- status
- created_at
- called_at

## 3. Data Types and Constraints

| Table | Column | PostgreSQL type | Constraint | Why |
| --- | --- | --- | --- | --- |
| users | id | integer, generated | PRIMARY KEY | Uniquely identifies each user |
| users | name | varchar(80) | NOT NULL, CHECK (btrim(name) <> '') | Prevents missing or blank names |
| users | email | varchar(120) | NOT NULL, UNIQUE, CHECK (position('@' in email) > 1) | Identifies a user by email and rejects basic invalid values |
| users | role | varchar(20) | NOT NULL, DEFAULT 'requester', CHECK (role IN ('requester', 'staff')) | Restricts application roles |
| users | requester_type | varchar(20) | Conditional CHECK | Restricts requester classifications to Student or Alumni |
| services | id | integer, generated | PRIMARY KEY | Uniquely identifies a service |
| services | name | varchar(120) | NOT NULL, UNIQUE, CHECK (btrim(name) <> '') | Prevents duplicate or blank service names |
| services | avg_minutes | integer | NOT NULL, CHECK (avg_minutes > 0) | Rejects impossible processing durations |
| services | active | boolean | NOT NULL, DEFAULT true | Controls availability for new tickets |
| tickets | id | integer, generated | PRIMARY KEY | Generates unique ticket numbers |
| tickets | user_id | integer | NOT NULL, FOREIGN KEY REFERENCES users(id) ON DELETE RESTRICT | Ensures every ticket references an existing user |
| tickets | service_id | integer | NOT NULL, FOREIGN KEY REFERENCES services(id) ON DELETE RESTRICT | Ensures every ticket references an existing service |
| tickets | status | varchar(20) | NOT NULL, DEFAULT 'waiting', CHECK (status IN ('waiting', 'called', 'served', 'no-show', 'left')) | Prevents invalid ticket statuses |
| tickets | created_at | timestamptz | NOT NULL, DEFAULT now() | Records when a requester joined the queue |
| tickets | called_at | timestamptz | Nullable | Records when a ticket was called |

### Requester Classification Constraint

The requester_type column must satisfy the following
condition:

    (
        role = 'requester'
        AND requester_type IS NOT NULL
        AND requester_type IN ('Student', 'Alumni')
    )
    OR
    (
        role = 'staff'
        AND requester_type IS NULL
    )

The explicit IS NOT NULL condition prevents a requester
from having a missing classification.

### Migration Plan

The first migration creates users, services, and tickets
with their initial columns and constraints.

The active column in services will be introduced in the
second migration, as required in Part 9.

The ERD represents the intended final Week 4 schema.

Staff authentication and any additional historical reporting
fields will be introduced in later assignments.

## 4. Entity-Relationship Diagram

![RegistrarQueue ERD](erd.png)

### Relationships

**Users to Tickets (1:N)**

One user can have zero or many tickets. Each ticket belongs
to exactly one user.

**Services to Tickets (1:N)**

One service can have zero or many tickets. Each ticket
belongs to exactly one service.

### Foreign Key Delete Rules

| Foreign key | Delete rule | Reason |
| --- | --- | --- |
| tickets.user_id | RESTRICT | Prevents accidental deletion of users with associated ticket records |
| tickets.service_id | RESTRICT | Preserves historical document requests when a service is no longer offered |

A service with existing tickets can be deactivated rather
than permanently deleted.

## 5. Normalization

### First Normal Form (1NF)

Each column stores one atomic value. No column stores
a list of academic documents or tickets.

A requester who needs multiple documents creates separate
tickets, each referencing one service.

### Second Normal Form (2NF)

All tables have single-column primary keys. Every non-key
attribute depends on the primary key of its table.

There are no composite keys with partial dependencies.

### Third Normal Form (3NF)

User details are stored only in users, while document
service details are stored only in services.

Tickets reference these tables through foreign keys rather
than duplicating names, email addresses, or service names.

There are no intended transitive dependencies between
non-key attributes.

## 6. Computed Data

The following values are not stored as database columns:

- Queue position
- Number of waiting requesters ahead
- Waiting count per document service
- Elapsed waiting time

These values are calculated using ticket statuses,
service IDs, creation timestamps, and ticket IDs.

This prevents inconsistent queue positions and unnecessary
updates whenever a ticket is called, served, or removed.


### Additional Integrity Constraints

#### Email Format

Constraint name: `ck_users_email_format`

    CHECK (
        email ~ '^[^@[:space:]]+@[^@[:space:]]+[.][^@[:space:]]+$'
    )

Rejects common malformed email addresses.

The application normalizes email addresses by trimming
whitespace and converting them to lowercase before saving.

#### Unique Active Ticket

Index name: `uq_tickets_active_user_service`

    CREATE UNIQUE INDEX uq_tickets_active_user_service
    ON tickets (user_id, service_id)
    WHERE status IN ('waiting', 'called');

Prevents a requester from having multiple active tickets
for the same document service.

Tickets for different services are still allowed.

#### Chronological Ticket Timestamps

Constraint name: `ck_tickets_called_after_created`

    CHECK (
        called_at IS NULL
        OR called_at >= created_at
    )

Prevents a ticket from being called before it was created.

#### Required Call Timestamp

Constraint name: `ck_tickets_called_status_timestamp`

    CHECK (
        status NOT IN ('called', 'served')
        OR called_at IS NOT NULL
    )

Ensures that called and served tickets have a recorded
call timestamp.

### Delete Rules

Both foreign keys retain ON DELETE RESTRICT to protect
historical ticket records.

### Service Processing Duration

The avg_minutes column represents a configurable estimate
of the processing duration of a document service.

It supports FR-13 and is not a calculated historical average.
