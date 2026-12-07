
# RegistrarQueue Schema Self-Review

## 1. Coverage

**Works well:** The three core tables support the
requester identity, academic document services, and
ticket management requirements.

**Problem:** Review Question 1 identified that the
avg_minutes column did not have an explicit purpose
in the original functional requirements.

**Change:** Clarified FR-13 to include updating the
estimated processing duration of a document service.

## 2. One Fact in One Place

**Works well:** User names and email addresses are stored
in users, while document service names are stored in
services.

**Problem:** Review Question 2 considered whether storing
requester and document details directly in tickets would
introduce duplicated information.

**Change:** Retained the normalized three-table design.
Tickets reference users and services using foreign keys
instead of duplicating their attributes.

## 3. Facts, Not Results

**Works well:** Queue positions and waiting counts are
calculated using ticket statuses and creation timestamps.

**Problem:** Review Question 3 identified that storing
queue positions would require updating multiple tickets
whenever a requester leaves or is called.

**Change:** Retained the computed queue position design.
No position or waiting-count column was added.

## 4. Duplicate Active Tickets

**Works well:** Every ticket has a unique database-generated
primary key.

**Problem:** Review Question 4 identified that a unique
ticket ID does not prevent a requester from accidentally
creating multiple active tickets for the same document.

**Change:** Added a partial unique index to the schema
design for user_id and service_id when the ticket status
is waiting or called. Added the corresponding functional
requirement.

## 5. Email Validation

**Works well:** The email column is required and unique.

**Problem:** Review Question 4 identified that checking
only for an @ symbol does not reject all common malformed
email addresses.

**Change:** Improved the email CHECK constraint and
documented application-level email normalization.

## 6. Foreign Key Delete Rules

**Works well:** Foreign keys connect every ticket to an
existing user and document service.

**Problem:** Review Question 5 identified that cascading
deletion could remove historical ticket records when
a user or service is deleted.

**Change:** Retained ON DELETE RESTRICT for both foreign
keys. Services with existing tickets can be deactivated
instead of deleted.

## 7. Timestamp Integrity

**Works well:** The created_at and called_at columns use
timestamptz, which supports timezone-aware timestamps.

**Problem:** Review Questions 4 and 6 identified that the
original schema could allow a ticket to be called before
it was created or allow a called ticket without a call
timestamp.

**Change:** Added CHECK constraints requiring called_at
to be greater than or equal to created_at when present
and requiring called_at for called and served tickets.

## Conclusion

The reviewed schema retains three related tables while
improving data integrity and requirements traceability.

Queue positions remain computed, historical records are
protected by foreign key delete rules, and additional
constraints prevent inconsistent ticket records.

The revised schema and ERD are documented in:

- [Database schema](schema.md)
- [Entity-Relationship Diagram](erd.png)
