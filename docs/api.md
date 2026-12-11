# RegistrarQueue REST API

Base URL: `http://127.0.0.1:5000/api/v1`

Development only. Authentication is deferred.
Use fictional data. Request and response bodies are JSON.

## Planned endpoints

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

The additional service routes below reuse the same academic document resource.

## Endpoint reference

### GET /api/v1/services

List active academic documents. No parameters.

**Success example**

`GET /api/v1/services`

HTTP 200

```json
[
  {
    "active": true,
    "avg_minutes": 5,
    "id": 2,
    "name": "Certificate of registration (COR)"
  },
  {
    "active": true,
    "avg_minutes": 5,
    "id": 3,
    "name": "Report of grades"
  },
  {
    "active": true,
    "avg_minutes": 10,
    "id": 1,
    "name": "Transcript of records (TOR)"
  }
]
```

**Error example**

`PUT /api/v1/services`

HTTP 405

```json
{
  "status": 405,
  "title": "Method Not Allowed"
}
```

### GET /api/v1/tickets

List tickets. Query parameters: status (default waiting), service_id (optional), limit (default 20, maximum 100), offset (default 0). Ordered by created_at and id.

**Success example**

`GET /api/v1/tickets?status=waiting&service_id=19&limit=1&offset=0`

HTTP 200

```json
{
  "items": [
    {
      "called_at": null,
      "created_at": "2026-12-11T00:54:32.164465+00:00",
      "id": 36,
      "in_line": 1,
      "position": 1,
      "service": "Postman Document 508c0fb289a4",
      "service_id": 19,
      "status": "waiting"
    }
  ],
  "limit": 1,
  "offset": 0,
  "total": 1
}
```

**Error example**

`GET /api/v1/tickets?status=nope`

HTTP 400

```json
{
  "status": 400,
  "title": "Unknown status 'nope'."
}
```

### GET /api/v1/tickets/{id}

Read a ticket and its queue position. Path id is the ticket ID.

**Success example**

`GET /api/v1/tickets/36`

HTTP 200

```json
{
  "called_at": null,
  "created_at": "2026-12-11T00:54:32.164465+00:00",
  "id": 36,
  "in_line": 1,
  "position": 1,
  "service": "Postman Document 508c0fb289a4",
  "service_id": 19,
  "status": "waiting"
}
```

**Error example**

`GET /api/v1/tickets/2147483647`

HTTP 404

```json
{
  "status": 404,
  "title": "Not Found"
}
```

### POST /api/v1/tickets

Join a queue. JSON fields: name, email, requester_type (Student or Alumni), service_id. Duplicate active requests return 409.

**Success example**

`POST /api/v1/tickets`

Request body:

```
{"name": "Postman Test Requester", "email": "postman-508c0fb289a4@example.com", "requester_type": "Student", "service_id": 19}
```

HTTP 201

Location: `/api/v1/tickets/36`

```json
{
  "called_at": null,
  "created_at": "2026-12-11T00:54:32.164465+00:00",
  "id": 36,
  "in_line": 1,
  "position": 1,
  "service": "Postman Document 508c0fb289a4",
  "service_id": 19,
  "status": "waiting"
}
```

**Error example**

`POST /api/v1/tickets`

Request body:

```
{"name": "Postman Test Requester", "email": "postman-508c0fb289a4@example.com", "requester_type": "Student", "service_id": 19}
```

HTTP 409

```json
{
  "status": 409,
  "title": "An active ticket already exists for this document."
}
```

### PATCH /api/v1/tickets/{id}

Change ticket status. Path id is the ticket ID. JSON status is required. Waiting may become called, left or no-show; called may become served or no-show.

**Success example**

`PATCH /api/v1/tickets/37`

Request body:

```
{"status": "called"}
```

HTTP 200

```json
{
  "called_at": "2026-12-11T00:54:32.693329+00:00",
  "created_at": "2026-12-11T00:54:32.631758+00:00",
  "id": 37,
  "in_line": null,
  "position": null,
  "service": "Postman Document 508c0fb289a4",
  "service_id": 19,
  "status": "called"
}
```

**Error example**

`PATCH /api/v1/tickets/36`

Request body:

```
{"status": "served"}
```

HTTP 409

```json
{
  "status": 409,
  "title": "Cannot go from waiting to served."
}
```

### DELETE /api/v1/tickets/{id}

Delete a waiting or called ticket. Path id is the ticket ID. Historical completed tickets are protected.

**Success example**

`DELETE /api/v1/tickets/36`

HTTP 204

Empty response body.

**Error example**

`DELETE /api/v1/tickets/36`

HTTP 404

```json
{
  "status": 404,
  "title": "Not Found"
}
```

### POST /api/v1/services/{id}/call-next

Call the oldest available waiting ticket for the selected service using the shared locking query. No request body.

**Success example**

`POST /api/v1/services/19/call-next`

HTTP 200

```json
{
  "called_at": "2026-12-11T00:54:32.476798+00:00",
  "created_at": "2026-12-11T00:54:32.164465+00:00",
  "id": 36,
  "in_line": null,
  "position": null,
  "service": "Postman Document 508c0fb289a4",
  "service_id": 19,
  "status": "called"
}
```

**Error example**

`POST /api/v1/services/19/call-next`

HTTP 409

```json
{
  "status": 409,
  "title": "No one is waiting for this service."
}
```

### GET /api/v1/services/{id}

Read one academic document, including its availability. Path id is the service ID.

**Success example**

`GET /api/v1/services/19`

HTTP 200

```json
{
  "active": true,
  "avg_minutes": 10,
  "id": 19,
  "name": "Postman Document 508c0fb289a4"
}
```

**Error example**

`GET /api/v1/services/2147483647`

HTTP 404

```json
{
  "status": 404,
  "title": "Not Found"
}
```

### POST /api/v1/services

Create a document. JSON name and avg_minutes are required. Optional active defaults to true.

**Success example**

`POST /api/v1/services`

Request body:

```
{"name": "Postman Document 508c0fb289a4", "avg_minutes": 10, "active": true}
```

HTTP 201

Location: `/api/v1/services/19`

```json
{
  "active": true,
  "avg_minutes": 10,
  "id": 19,
  "name": "Postman Document 508c0fb289a4"
}
```

**Error example**

`POST /api/v1/services`

Request body:

```
{"name": "", "avg_minutes": -1}
```

HTTP 422

```json
{
  "errors": {
    "avg_minutes": "Must be an integer from 1 to 1440.",
    "name": "Required, up to 80 characters."
  },
  "status": 422,
  "title": "Invalid document."
}
```

### PATCH /api/v1/services/{id}

Update a document. Path id is the service ID. Provide one or more of name, avg_minutes and active.

**Success example**

`PATCH /api/v1/services/19`

Request body:

```
{"avg_minutes": 12}
```

HTTP 200

```json
{
  "active": true,
  "avg_minutes": 12,
  "id": 19,
  "name": "Postman Document 508c0fb289a4"
}
```

**Error example**

`PATCH /api/v1/services/19`

Request body:

```
{"avg_minutes": 0}
```

HTTP 422

```json
{
  "errors": {
    "avg_minutes": "Must be an integer from 1 to 1440."
  },
  "status": 422,
  "title": "Invalid document."
}
```

### DELETE /api/v1/services/{id}

Delete a document only when no tickets reference it. Path id is the service ID.

**Success example**

`DELETE /api/v1/services/19`

HTTP 204

Empty response body.

**Error example**

`DELETE /api/v1/services/19`

HTTP 409

```json
{
  "status": 409,
  "title": "Cannot delete a document with existing tickets."
}
```

### GET /api/v1/document-services

List all configured documents, including inactive ones. No parameters.

**Success example**

`GET /api/v1/document-services`

HTTP 200

```json
[
  {
    "active": true,
    "avg_minutes": 5,
    "id": 2,
    "name": "Certificate of registration (COR)"
  },
  {
    "active": false,
    "avg_minutes": 15,
    "id": 20,
    "name": "Management Document 508c0fb289a4"
  },
  {
    "active": true,
    "avg_minutes": 12,
    "id": 19,
    "name": "Postman Document 508c0fb289a4"
  },
  {
    "active": true,
    "avg_minutes": 5,
    "id": 3,
    "name": "Report of grades"
  },
  {
    "active": true,
    "avg_minutes": 10,
    "id": 1,
    "name": "Transcript of records (TOR)"
  }
]
```

**Error example**

`PUT /api/v1/document-services`

HTTP 405

```json
{
  "status": 405,
  "title": "Method Not Allowed"
}
```

### POST /api/v1/document-services

Create an academic document using the same validation as POST /services.

**Success example**

`POST /api/v1/document-services`

Request body:

```
{"name": "Management Document 508c0fb289a4", "avg_minutes": 15, "active": false}
```

HTTP 201

Location: `/api/v1/services/20`

```json
{
  "active": false,
  "avg_minutes": 15,
  "id": 20,
  "name": "Management Document 508c0fb289a4"
}
```

**Error example**

`POST /api/v1/document-services`

Request body:

```
{"name": "", "avg_minutes": -1}
```

HTTP 422

```json
{
  "errors": {
    "avg_minutes": "Must be an integer from 1 to 1440.",
    "name": "Required, up to 80 characters."
  },
  "status": 422,
  "title": "Invalid document."
}
```

### PATCH /api/v1/document-services/{id}

Update an academic document using the same validation as PATCH /services/{id}.

**Success example**

`PATCH /api/v1/document-services/20`

Request body:

```
{"active": true}
```

HTTP 200

```json
{
  "active": true,
  "avg_minutes": 15,
  "id": 20,
  "name": "Management Document 508c0fb289a4"
}
```

**Error example**

`PATCH /api/v1/document-services/20`

Request body:

```
{"active": "yes"}
```

HTTP 422

```json
{
  "errors": {
    "active": "Must be true or false."
  },
  "status": 422,
  "title": "Invalid document."
}
```

## Testing

Import the [Postman collection](week6/RegistrarQueue.postman_collection.json).
Run it from top to bottom against the local development server.
The collection creates fictional documents and tickets and deletes its temporary tickets and documents.
Synthetic requester accounts may remain.

Examples above were captured from actual local HTTP responses.
