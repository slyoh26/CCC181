
# RegistrarQueue Requirements

## 1. Setting and Problem Statement

**Setting:** University Registrar's Office

**People who wait:** Students and alumni requesting academic
documents, represented by Dani in the
[Week 3 personas](week3/personas.md).

**People who serve:** Registrar personnel responsible for
processing document requests and managing queues, represented
by Mrs. Reyes in the [Week 3 personas](week3/personas.md).

**Problem statement:** Students and alumni requesting academic
documents need a way to monitor their queue position without
physically standing in line. Registrar personnel need a way
to organize document requests, monitor waiting requesters,
and manage tickets according to the requested document.

Week 4 introduced PostgreSQL persistence for tickets and queue order.

## 2. Functional Requirements

| ID | Requirement | Priority | Stores data? | Status |
| --- | --- | --- | --- | --- |
| FR-01 | A requester can join the queue by providing their name, email, requester type, and requested document. | Must | Yes | Built (Week 6) |
| FR-02 | A requester can view their ticket number, current status, and number of waiting requesters ahead of them. | Must | Yes | Built (Week 6) |
| FR-03 | A requester can see when their ticket has been called through automatic status updates. | Must | Yes | Built (Week 6) |
| FR-04 | A waiting requester can leave the queue while retaining their ticket record with a status of left. | Must | Yes | Built (Week 6) |
| FR-05 | A registrar staff member can view waiting and called tickets on the staff dashboard. | Must | Yes | Built (Week 6) |
| FR-06 | A registrar staff member can call the next waiting ticket in the selected document queue. | Must | Yes | Built (Week 6) |
| FR-07 | A registrar staff member can mark a called ticket as served. | Must | Yes | Built (Week 6) |
| FR-08 | A registrar staff member can mark an active ticket as no-show. | Must | Yes | Built (Week 6) |
| FR-09 ★ | A registrar staff member can filter tickets by the requested academic document. | Must | Yes | Built (Week 6) |
| FR-10 ★ | A requester can identify themselves as a Student or Alumni when joining the queue. | Must | Yes | Built (Week 6) |
| FR-11 ★ | A requester can select an academic document service, including Transcript of Records (TOR), Certificate of Registration (COR), or Report of Grades. | Must | Yes | Built (Week 6) |
| FR-12 | A registrar staff member can add a new document service. | Must | Yes | Built (Week 6) |
| FR-13 | A registrar staff member can update an existing document service. | Must | Yes | Built (Week 6) |
| FR-14 | A registrar staff member can deactivate a document service without deleting its existing ticket records. | Must | Yes | Built (Week 6) |
| FR-15 | A registrar staff member can permanently delete an eligible ticket after confirming the action. | Must | Yes | Built (Week 6) |
| FR-16 | A registrar staff member can delete a document service only if no tickets reference it. | Must | Yes | Built (Week 4) |
| FR-17 | A requester can retrieve their existing ticket after the application or database restarts. | Must | Yes | Built (Week 4) |
| FR-18 | A registrar staff member can see the number of waiting requesters for each academic document service. | Must | Yes | Built (Week 6) |
| FR-19 | A registrar staff member can view the date and time a ticket was created and called, when applicable. | Must | Yes | Built (Week 6) |
| FR-20 | A registrar staff member can review daily counts of served, left, and no-show tickets by document service. | Should | Yes | Built (Week 6) |
| FR-21 | A registrar staff member can authenticate before accessing protected staff functions. | Must | Yes | Later |
| FR-22 | A requester can hold only one waiting or called ticket for the same document service. | Must | Yes | Built (Week 6) |

## 3. Non-Functional Requirements

| ID | Requirement | Category | Priority |
| --- | --- | --- | --- |
| NFR-01 | All saved ticket records and their statuses remain unchanged after restarting Flask and the PostgreSQL container. | Reliability | Must |
| NFR-02 | Every ticket has a unique database-generated ID, including tickets created by simultaneous requests. | Data integrity | Must |
| NFR-03 | The My Place page loads within two seconds in a local browser test with 100 stored tickets. | Performance | Should |
| NFR-04 | The join form rejects empty required fields, invalid email addresses, and invalid document services. | Validation | Must |
| NFR-05 | No actual database password or secret key is committed to the Git repository. | Security | Must |
| NFR-06 | The join form and ticket page remain usable at a viewport width of 360 pixels without horizontal scrolling. | Usability | Must |
| NFR-07 | The database rejects tickets that reference nonexistent users or document services. | Data integrity | Must |

## 4. Minimum Viable Product (MVP)

### Functional requirements

FR-01 through FR-19 and FR-21.

### Non-functional requirements

NFR-01, NFR-02, NFR-04, NFR-05, NFR-06, and NFR-07.

The MVP provides students and alumni with a persistent
digital queue for academic document requests. It also
allows registrar personnel to manage tickets and document
services without losing queue records after a restart.

Staff authentication is part of the eventual MVP but
will be implemented in a later assignment.

## 5. Out of Scope

- Online payment processing: The application manages
  queues rather than collecting registrar fees.

- Academic document generation: The application does
  not generate official transcripts, certificates,
  or reports of grades.

- Integration with the university student information
  system: This requires institutional access and
  authorization beyond the current project.

## 6. Requirements Validation

The requirements will be reviewed with one person from
the university registrar setting.

| Who (role only) | What they said | What I changed |
| --- | --- | --- |
| Pending | Pending actual feedback | Pending review |
