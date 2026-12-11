
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4


ROOT = Path("docs/week6")
ROOT.mkdir(parents=True, exist_ok=True)

BASE = "http://127.0.0.1:5000"
PREFIX = "/api/v1"
CASES = []


def add(name, method, path, status, body=None,
        save=None, assertion="", endpoint=None,
        raw=None):

    CASES.append({
        "name": name,
        "method": method,
        "path": PREFIX + path,
        "status": status,
        "body": body,
        "save": save,
        "assertion": assertion,
        "endpoint": endpoint,
        "raw": raw,
    })


document = {
    "name": "Postman Document {{run_id}}",
    "avg_minutes": 10,
    "active": True,
}

management_document = {
    "name": "Management Document {{run_id}}",
    "avg_minutes": 15,
    "active": False,
}

ticket = {
    "name": "Postman Test Requester",
    "email": "postman-{{run_id}}@example.com",
    "requester_type": "Student",
    "service_id": "{{service_id}}",
}


# Public service list

add("List active services", "GET", "/services", 200,
    assertion="pm.expect(b).to.be.an('array');"
              "pm.expect(b.every(s => s.active)).to.be.true;",
    endpoint="GET /services")

add("Reject unsupported services method", "PUT",
    "/services", 405, endpoint="GET /services")


# Academic document creation

add("Create document", "POST", "/services", 201,
    document, save="service_id",
    assertion="pm.expect(b.active).to.eql(true);",
    endpoint="POST /services")

add("Reject invalid document", "POST", "/services", 422,
    {"name": "", "avg_minutes": -1},
    assertion="pm.expect(b.errors).to.have.property('name');"
              "pm.expect(b.errors).to.have.property('avg_minutes');",
    endpoint="POST /services")


# Read document

add("Read document", "GET", "/services/{{service_id}}", 200,
    assertion="pm.expect(b.id).to.eql(Number(pm.collectionVariables.get('service_id')));",
    endpoint="GET /services/{id}")

add("Read missing document", "GET",
    "/services/2147483647", 404,
    endpoint="GET /services/{id}")


# Update document

add("Update document estimate", "PATCH",
    "/services/{{service_id}}", 200,
    {"avg_minutes": 12},
    assertion="pm.expect(b.avg_minutes).to.eql(12);",
    endpoint="PATCH /services/{id}")

add("Reject invalid estimate", "PATCH",
    "/services/{{service_id}}", 422,
    {"avg_minutes": 0},
    assertion="pm.expect(b.errors).to.have.property('avg_minutes');",
    endpoint="PATCH /services/{id}")


# Planned management resource

add("Create inactive management document", "POST",
    "/document-services", 201,
    management_document, save="management_id",
    assertion="pm.expect(b.active).to.eql(false);",
    endpoint="POST /document-services")

add("Reject invalid management document", "POST",
    "/document-services", 422,
    {"name": "", "avg_minutes": -1},
    assertion="pm.expect(b.errors).to.have.property('name');",
    endpoint="POST /document-services")

add("List all configured documents", "GET",
    "/document-services", 200,
    assertion="pm.expect(b).to.be.an('array');"
              "pm.expect(b.some(s => s.id === Number(pm.collectionVariables.get('management_id')) && !s.active)).to.be.true;",
    endpoint="GET /document-services")

add("Reject unsupported management list method", "PUT",
    "/document-services", 405,
    endpoint="GET /document-services")

add("Activate management document", "PATCH",
    "/document-services/{{management_id}}", 200,
    {"active": True},
    assertion="pm.expect(b.active).to.eql(true);",
    endpoint="PATCH /document-services/{id}")

add("Reject invalid availability", "PATCH",
    "/document-services/{{management_id}}", 422,
    {"active": "yes"},
    assertion="pm.expect(b.errors).to.have.property('active');",
    endpoint="PATCH /document-services/{id}")


# Join queue

add("Join queue", "POST", "/tickets", 201,
    ticket, save="ticket_id",
    assertion="pm.expect(b.status).to.eql('waiting');"
              "pm.expect(b.position).to.eql(1);"
              "pm.expect(b.in_line).to.eql(1);",
    endpoint="POST /tickets")

add("Reject duplicate active ticket", "POST",
    "/tickets", 409, ticket,
    endpoint="POST /tickets")

add("Reject invalid requester details", "POST",
    "/tickets", 422,
    {"name": "", "email": "bad",
     "requester_type": "Unknown", "service_id": True},
    assertion="['name','email','requester_type','service_id'].forEach(k => pm.expect(b.errors).to.have.property(k));",
    endpoint="POST /tickets")

add("Reject non-JSON body", "POST", "/tickets", 400,
    raw="not JSON", endpoint="POST /tickets")


# List tickets

add("List waiting tickets with pagination", "GET",
    "/tickets?status=waiting&service_id={{service_id}}&limit=1&offset=0",
    200,
    assertion="pm.expect(b.items).to.be.an('array');"
              "pm.expect(b.total).to.eql(1);"
              "pm.expect(b.limit).to.eql(1);"
              "pm.expect(b.items[0].status).to.eql('waiting');",
    endpoint="GET /tickets")

add("Reject invalid ticket filter", "GET",
    "/tickets?status=nope", 400,
    endpoint="GET /tickets")


# Read ticket

add("Read individual ticket", "GET",
    "/tickets/{{ticket_id}}", 200,
    assertion="pm.expect(b.id).to.eql(Number(pm.collectionVariables.get('ticket_id')));"
              "pm.expect(b).not.to.have.property('email');",
    endpoint="GET /tickets/{id}")

add("Read missing ticket", "GET",
    "/tickets/2147483647", 404,
    endpoint="GET /tickets/{id}")


# Status transition validation

add("Reject waiting to served transition", "PATCH",
    "/tickets/{{ticket_id}}", 409,
    {"status": "served"},
    endpoint="PATCH /tickets/{id}")

add("Reject unknown status", "PATCH",
    "/tickets/{{ticket_id}}", 422,
    {"status": "invalid"},
    assertion="pm.expect(b.errors).to.have.property('status');",
    endpoint="PATCH /tickets/{id}")


# Concurrency-safe call next

add("Call next waiting ticket", "POST",
    "/services/{{service_id}}/call-next", 200,
    assertion="pm.expect(b.status).to.eql('called');"
              "pm.expect(b.id).to.eql(Number(pm.collectionVariables.get('ticket_id')));"
              "pm.expect(b.called_at).not.to.eql(null);",
    endpoint="POST /services/{id}/call-next")

add("Reject call next on empty queue", "POST",
    "/services/{{service_id}}/call-next", 409,
    endpoint="POST /services/{id}/call-next")


# Delete ticket and verify missing

add("Reject deletion of referenced document", "DELETE",
    "/services/{{service_id}}", 409,
    endpoint="DELETE /services/{id}")

add("Delete called ticket", "DELETE",
    "/tickets/{{ticket_id}}", 204,
    endpoint="DELETE /tickets/{id}")

add("Reject repeated ticket deletion", "DELETE",
    "/tickets/{{ticket_id}}", 404,
    endpoint="DELETE /tickets/{id}")


# Additional lifecycle coverage

add("Join again after deletion", "POST", "/tickets", 201,
    ticket, save="ticket_id",
    assertion="pm.expect(b.status).to.eql('waiting');",
    endpoint="POST /tickets")

add("Change ticket status to called", "PATCH",
    "/tickets/{{ticket_id}}", 200,
    {"status": "called"},
    assertion="pm.expect(b.status).to.eql('called');"
              "pm.expect(b.called_at).not.to.eql(null);",
    endpoint="PATCH /tickets/{id}")

add("Delete second called ticket", "DELETE",
    "/tickets/{{ticket_id}}", 204,
    endpoint="DELETE /tickets/{id}")


# Cleanup through the API

add("Delete unreferenced document", "DELETE",
    "/services/{{service_id}}", 204,
    endpoint="DELETE /services/{id}")

add("Reject repeated document deletion", "DELETE",
    "/services/{{service_id}}", 404,
    endpoint="DELETE /services/{id}")

add("Delete management test document", "DELETE",
    "/services/{{management_id}}", 204,
    endpoint="DELETE /services/{id}")

add("Unknown API route", "GET", "/unknown-route", 404)


# ============================================================
# Generate Postman collection
# ============================================================

def make_collection():
    items = []

    for index, c in enumerate(CASES):
        scripts = []

        if index == 0:
            scripts.append({
                "listen": "prerequest",
                "script": {
                    "type": "text/javascript",
                    "exec": [
                        "pm.collectionVariables.set('run_id', Date.now().toString() + Math.floor(Math.random()*10000));"
                    ],
                },
            })

        status = c["status"]

        tests = [
            f"pm.test('HTTP {status}', () => pm.response.to.have.status({status}));"
        ]

        if status == 204:
            tests.append(
                "pm.test('Empty body', () => pm.expect(pm.response.text()).to.eql(''));"
            )
        else:
            tests.append("const b = pm.response.json();")

            if status >= 400:
                tests.append(
                    f"pm.test('JSON error shape', () => {{pm.expect(b.status).to.eql({status}); pm.expect(b.title).to.be.a('string');}});"
                )
            else:
                tests.append(
                    "pm.test('JSON response', () => pm.expect(pm.response.headers.get('Content-Type')).to.include('application/json'));"
                )

            if c["assertion"]:
                tests.append(
                    "pm.test('Expected response values', () => {"
                    + c["assertion"] + "});"
                )

            if status == 201:
                tests.append(
                    "pm.test('Location header', () => pm.response.to.have.header('Location'));"
                )

            if c["save"]:
                tests.append(
                    f"pm.collectionVariables.set('{c['save']}', b.id);"
                )

        scripts.append({
            "listen": "test",
            "script": {
                "type": "text/javascript",
                "exec": tests,
            },
        })

        req = {
            "method": c["method"],
            "header": [],
            "url": "{{base_url}}" + c["path"],
        }

        if c["body"] is not None:
            raw = json.dumps(c["body"], indent=2)
            raw = raw.replace(
                '"{{service_id}}"', "{{service_id}}"
            )

            req["header"].append({
                "key": "Content-Type",
                "value": "application/json",
            })

            req["body"] = {
                "mode": "raw",
                "raw": raw,
                "options": {"raw": {"language": "json"}},
            }

        elif c["raw"] is not None:
            req["header"].append({
                "key": "Content-Type",
                "value": "text/plain",
            })

            req["body"] = {
                "mode": "raw",
                "raw": c["raw"],
            }

        items.append({
            "name": c["name"],
            "event": scripts,
            "request": req,
            "response": [],
        })

    collection = {
        "info": {
            "name": "RegistrarQueue Week 6 API",
            "description": "Repeatable development API tests using fictional data.",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [
            {"key": "base_url", "value": BASE},
            {"key": "run_id", "value": ""},
            {"key": "service_id", "value": ""},
            {"key": "management_id", "value": ""},
            {"key": "ticket_id", "value": ""},
        ],
        "item": items,
    }

    path = ROOT / "RegistrarQueue.postman_collection.json"

    path.write_text(
        json.dumps(collection, indent=2),
        encoding="utf-8",
    )

    print(f"Created {path}")
    print(f"Requests: {len(items)}")


# ============================================================
# Capture actual HTTP responses for API documentation
# ============================================================

DESCRIPTIONS = {
    "GET /services":
        "List active academic documents. No parameters.",
    "GET /tickets":
        "List tickets. Query parameters: status (default waiting), service_id (optional), limit (default 20, maximum 100), offset (default 0). Ordered by created_at and id.",
    "GET /tickets/{id}":
        "Read a ticket and its queue position. Path id is the ticket ID.",
    "POST /tickets":
        "Join a queue. JSON fields: name, email, requester_type (Student or Alumni), service_id. Duplicate active requests return 409.",
    "PATCH /tickets/{id}":
        "Change ticket status. Path id is the ticket ID. JSON status is required. Waiting may become called, left or no-show; called may become served or no-show.",
    "DELETE /tickets/{id}":
        "Delete a waiting or called ticket. Path id is the ticket ID. Historical completed tickets are protected.",
    "POST /services/{id}/call-next":
        "Call the oldest available waiting ticket for the selected service using the shared locking query. No request body.",
    "GET /services/{id}":
        "Read one academic document, including its availability. Path id is the service ID.",
    "POST /services":
        "Create a document. JSON name and avg_minutes are required. Optional active defaults to true.",
    "PATCH /services/{id}":
        "Update a document. Path id is the service ID. Provide one or more of name, avg_minutes and active.",
    "DELETE /services/{id}":
        "Delete a document only when no tickets reference it. Path id is the service ID.",
    "GET /document-services":
        "List all configured documents, including inactive ones. No parameters.",
    "POST /document-services":
        "Create an academic document using the same validation as POST /services.",
    "PATCH /document-services/{id}":
        "Update an academic document using the same validation as PATCH /services/{id}.",
}


def capture_examples():
    variables = {"run_id": uuid4().hex[:12]}
    records = {}
    log = []

    def replace(value):
        for key, val in variables.items():
            value = value.replace(
                "{{" + key + "}}", str(val)
            )
        return value

    for c in CASES:
        path = replace(c["path"])
        payload = None
        headers = {}

        if c["body"] is not None:
            raw = json.dumps(c["body"]).replace(
                '"{{service_id}}"', "{{service_id}}"
            )

            payload = replace(raw).encode()
            headers["Content-Type"] = "application/json"

        elif c["raw"] is not None:
            payload = c["raw"].encode()
            headers["Content-Type"] = "text/plain"

        req = Request(
            BASE + path,
            data=payload,
            headers=headers,
            method=c["method"],
        )

        try:
            response = urlopen(req, timeout=15)
        except HTTPError as e:
            response = e

        with response:
            status = response.code
            raw_body = response.read().decode()
            location = response.headers.get("Location")

        message = (
            f"{c['name']}: expected {c['status']}, got {status}"
        )

        print(message)
        log.append(message)

        if status != c["status"]:
            raise RuntimeError(message + "\n" + raw_body)

        parsed = json.loads(raw_body) if raw_body else None

        if status >= 400:
            assert parsed["status"] == status
            assert isinstance(parsed["title"], str)

        if c["save"]:
            variables[c["save"]] = parsed["id"]

        if c["endpoint"]:
            records.setdefault(c["endpoint"], []).append({
                "method": c["method"],
                "path": path,
                "payload": payload.decode() if payload else None,
                "status": status,
                "response": parsed,
                "location": location,
            })

    plan = (ROOT / "plan.md").read_text(
        encoding="utf-8-sig"
    )

    table = plan[
        plan.index("| Method and path |"):
    ].split("\n\n")[0]

    lines = [
        "# RegistrarQueue REST API",
        "",
        "Base URL: `http://127.0.0.1:5000/api/v1`",
        "",
        "Development only. Authentication is deferred.",
        "Use fictional data. Request and response bodies are JSON.",
        "",
        "## Planned endpoints",
        "",
        table,
        "",
        "The additional service routes below reuse the same academic document resource.",
        "",
        "## Endpoint reference",
        "",
    ]

    for endpoint, description in DESCRIPTIONS.items():
        method, path = endpoint.split(" ", 1)

        lines.extend([
            f"### {method} /api/v1{path}",
            "",
            description,
            "",
        ])

        examples = records[endpoint]

        success = next(
            e for e in examples if e["status"] < 400
        )

        failure = next(
            e for e in examples if e["status"] >= 400
        )

        for label, example in [
            ("Success", success),
            ("Error", failure),
        ]:
            lines.extend([
                f"**{label} example**",
                "",
                f"`{example['method']} {example['path']}`",
                "",
            ])

            if example["payload"]:
                lines.extend([
                    "Request body:",
                    "",
                    "```",
                    example["payload"],
                    "```",
                    "",
                ])

            lines.extend([
                f"HTTP {example['status']}",
                "",
            ])

            if example["location"]:
                lines.extend([
                    f"Location: `{example['location']}`",
                    "",
                ])

            if example["response"] is None:
                lines.extend(["Empty response body.", ""])
            else:
                lines.extend([
                    "```json",
                    json.dumps(
                        example["response"],
                        indent=2,
                    ),
                    "```",
                    "",
                ])

    lines.extend([
        "## Testing",
        "",
        "Import the [Postman collection](week6/RegistrarQueue.postman_collection.json).",
        "Run it from top to bottom against the local development server.",
        "The collection creates fictional documents and tickets and deletes its temporary tickets and documents.",
        "Synthetic requester accounts may remain.",
        "",
        "Examples above were captured from actual local HTTP responses.",
    ])

    Path("docs/api.md").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    readme = Path("README.md")
    content = readme.read_text(encoding="utf-8-sig")

    if "docs/api.md" not in content:
        readme.write_text(
            content.rstrip()
            + "\n\n## REST API\n\n"
            + "[API documentation](docs/api.md)\n",
            encoding="utf-8",
        )

    log.append(
        f"ALL {len(CASES)} HTTP STATUS CHECKS PASSED"
    )

    (ROOT / "test-output.txt").write_text(
        "\n".join(log) + "\n",
        encoding="utf-8",
    )

    print(log[-1])
    print("Created docs/api.md")
    print("Updated README.md")


if __name__ == "__main__":
    make_collection()

    if "--capture" in sys.argv:
        capture_examples()
