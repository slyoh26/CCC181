# RegistrarQueue Week 6 plan

[Issue #6](https://github.com/slyoh26/CCC181/issues/6) tracks the work. Requirement IDs refer to the [RegistrarQueue requirements](../requirements.md). Dani and Mrs. Reyes are the [Week 3 personas](../week3/personas.md).

| Database question | Persona | Requirements | Query |
| --- | --- | --- | --- |
| Who is waiting or called, for which document, and when did they join or get called? | Mrs. Reyes | FR-05, FR-09, FR-19 | Three-table JOIN with a bound service filter |
| How many are waiting for each document? | Mrs. Reyes | FR-18 | Service LEFT JOIN with grouped waiting counts |
| What is my position and how many are waiting for my document? | Dani | FR-02, FR-03 | Window functions partitioned by service, ordered by creation time and ID |
| How many joined on each Manila date, and what share was served? | Mrs. Reyes | FR-20 | CTE with grouped and filtered counts |
| What is today's demand and average wait per document, including unused services? | Mrs. Reyes | FR-20 | LEFT JOIN with Manila-day bounds and interval average |
| Which waiting tickets have already waited longer than the average time to call? | Mrs. Reyes | FR-05, FR-19 | Scalar subquery |
| How do daily demand and outcomes vary by document and Student or Alumni? | Mrs. Reyes | FR-10, FR-20 | GROUP BY Manila join date, document and requester type with filtered counts |
| Who should the registrar call next for this document? | Mrs. Reyes | FR-06 | Ordered selection with `FOR UPDATE SKIP LOCKED` |

The outcomes report groups by join date and uses current ticket status and current requester type. The schema records creation and call timestamps.

| Method and path | Purpose | Success | Expected errors | Requirements |
| --- | --- | --- | --- | --- |
| `GET /api/v1/services` | List available academic document services | 200 | 405 | FR-11 |
| `GET /api/v1/tickets` | List tickets with status and service filters and pagination | 200 | 400 | FR-05, FR-09, FR-19 |
| `GET /api/v1/tickets/{id}` | Read a ticket and its position | 200 | 404 | FR-02, FR-03 |
| `POST /api/v1/tickets` | Join a document queue with requester details | 201 | 400, 409, 422 | FR-01, FR-10, FR-11, FR-22, NFR-04 |
| `PATCH /api/v1/tickets/{id}` | Apply a permitted status transition | 200 | 400, 404, 409, 422 | FR-03, FR-04, FR-07, FR-08 |
| `DELETE /api/v1/tickets/{id}` | Delete an eligible ticket | 204 | 404, 409 | FR-15 |
| `POST /api/v1/services/{id}/call-next` | Call the oldest available waiting ticket for the service | 200 | 404, 409 | FR-06 |
| `GET /api/v1/document-services` | List configured academic document services, including inactive ones | 200 | 400, 405 | FR-11, FR-14 |
| `POST /api/v1/document-services` | Add an academic document service | 201 | 400, 409, 422 | FR-12 |
| `PATCH /api/v1/document-services/{id}` | Update the name, estimate, or availability | 200 | 400, 404, 409, 422 | FR-13, FR-14 |
| `GET /api/v1/services/{id}` | Read a configured document, including inactive | 200 | 404 | FR-11, FR-14 |
| `POST /api/v1/services` | Add an academic document (shared handler) | 201 | 400, 409, 422 | FR-12 |
| `PATCH /api/v1/services/{id}` | Update a document (shared handler) | 200 | 400, 404, 409, 422 | FR-13, FR-14 |
| `DELETE /api/v1/services/{id}` | Remove an unreferenced document | 204 | 404, 409 | FR-16 |

Both service endpoints use the existing `services` table. The join list provides active options. The management list includes inactive services so staff can manage availability while retaining linked tickets.
