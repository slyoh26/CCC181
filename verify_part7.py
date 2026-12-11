
from unittest.mock import patch

from app import app


client = app.test_client()


def check(condition, description):
    assert condition, f"FAIL: {description}"
    print(f"PASS: {description}")


def check_error(response, status):
    check(
        response.status_code == status,
        f"HTTP {status} returned",
    )

    check(response.is_json, "Error response is JSON")

    body = response.get_json()

    check(
        body["status"] == status
        and isinstance(body["title"], str),
        "Consistent JSON error format",
    )


# 1. Services

r = client.get("/api/v1/services")

check(r.status_code == 200, "Services endpoint")
check(r.is_json, "Services returns JSON")

services = r.get_json()

check(
    isinstance(services, list) and len(services) > 0,
    "Services list contains records",
)

check(
    all(s["active"] for s in services),
    "Only active services returned",
)

check(
    all(
        {"id", "name", "avg_minutes", "active"} <= s.keys()
        for s in services
    ),
    "Service serializer fields",
)


# 2. Ticket list

r = client.get("/api/v1/tickets")

check(r.status_code == 200, "Tickets endpoint")
check(r.is_json, "Tickets returns JSON")

body = r.get_json()
items = body["items"]

check(body["limit"] == 20, "Default limit is 20")
check(body["offset"] == 0, "Default offset is zero")

check(
    all(t["status"] == "waiting" for t in items),
    "Default waiting-status filter",
)

check(
    len(items) <= 20,
    "List respects default limit",
)

check(
    body["total"] >= len(items),
    "Total count is valid",
)

order = [(t["created_at"], t["id"]) for t in items]

check(order == sorted(order), "Stable ticket ordering")


# 3. Pagination and filtering

r = client.get("/api/v1/tickets?limit=1")
body = r.get_json()

check(
    r.status_code == 200
    and body["limit"] == 1
    and len(body["items"]) <= 1,
    "Custom pagination limit",
)

r = client.get("/api/v1/tickets?limit=999")

check(
    r.status_code == 200
    and r.get_json()["limit"] == 100,
    "Maximum limit capped at 100",
)

r = client.get("/api/v1/tickets?limit=1&offset=1")

check(
    r.status_code == 200
    and r.get_json()["offset"] == 1,
    "Pagination offset",
)

sid = services[0]["id"]

r = client.get(f"/api/v1/tickets?service_id={sid}")

check(
    r.status_code == 200
    and all(
        t["service_id"] == sid
        for t in r.get_json()["items"]
    ),
    "Service filter",
)

r = client.get("/api/v1/tickets?status=served")

check(
    r.status_code == 200
    and all(
        t["status"] == "served"
        for t in r.get_json()["items"]
    ),
    "Served-status filter",
)


# 4. Individual ticket

r = client.get("/api/v1/tickets/1")

check(r.status_code == 200, "Individual ticket endpoint")

ticket = r.get_json()

check(ticket["id"] == 1, "Correct ticket returned")

check(
    {
        "id", "status", "service_id", "service",
        "position", "in_line", "created_at", "called_at",
    } <= ticket.keys(),
    "Ticket serializer fields",
)

check(
    "email" not in ticket and "user" not in ticket,
    "Personal requester details not exposed",
)


# 5. JSON errors

check_error(
    client.get("/api/v1/tickets/2147483647"),
    404,
)

check_error(
    client.get("/api/v1/not-a-route"),
    404,
)

check_error(
    client.put("/api/v1/services"),
    405,
)

check_error(
    client.get("/api/v1/tickets?status=nope"),
    400,
)

check_error(
    client.get("/api/v1/tickets?limit=abc"),
    400,
)

check_error(
    client.get("/api/v1/tickets?service_id=abc"),
    400,
)


# 6. Simulated internal failure

with patch(
    "api.queue_position",
    side_effect=RuntimeError("Simulated test failure"),
):
    check_error(
        client.get("/api/v1/tickets/1"),
        500,
    )


# 7. Existing HTML pages

r = client.get("/not-a-real-page")

check(
    r.status_code == 404 and not r.is_json,
    "HTML 404 preserved",
)

r = client.put("/staff")

check(
    r.status_code == 405 and not r.is_json,
    "HTML 405 preserved",
)

r = client.get("/staff")

check(
    r.status_code == 200 and not r.is_json,
    "Staff dashboard still works",
)

r = client.get("/staff/reports")

check(
    r.status_code == 200 and not r.is_json,
    "Reports page still works",
)


print("\nALL PART 7 CHECKS PASSED")
