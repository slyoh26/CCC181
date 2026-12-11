
from uuid import uuid4

from app import app
from models import db, Service, Ticket, User


client = app.test_client()
prefix = uuid4().hex[:10]
email = f"api-test-{prefix}@example.com"
document_name = f"API Test Document {prefix}"

service_id = None
checks = 0


def check(condition, description):
    global checks

    assert condition, f"FAIL: {description}"

    checks += 1
    print(f"PASS: {description}")


def expect(response, status, description):
    check(
        response.status_code == status,
        f"{description} - HTTP {status}; "
        f"actual={response.status_code}",
    )

    if status == 204:
        check(
            response.data == b"",
            "204 response body is empty",
        )
        return None

    check(response.is_json, "Response is JSON")

    body = response.get_json()

    if status >= 400:
        check(
            body["status"] == status
            and isinstance(body["title"], str),
            "Consistent error format",
        )

    return body


try:
    # --------------------------------------------------------
    # Document creation
    # --------------------------------------------------------

    r = client.post(
        "/api/v1/services",
        json={
            "name": document_name,
            "avg_minutes": 10,
            "active": True,
        },
    )

    if r.status_code == 201:
        service_id = r.get_json()["id"]

    service = expect(r, 201, "Create academic document")

    service_url = f"/api/v1/services/{service_id}"

    check(
        r.headers["Location"] == service_url,
        "Document Location header",
    )

    expect(
        client.get(service_url),
        200,
        "Read academic document",
    )

    expect(
        client.post(
            "/api/v1/services",
            json={"name": "", "avg_minutes": -1},
        ),
        422,
        "Invalid document fields",
    )

    expect(
        client.post(
            "/api/v1/services",
            json={"name": document_name, "avg_minutes": 10},
        ),
        409,
        "Duplicate document name",
    )

    # --------------------------------------------------------
    # Document update and availability
    # --------------------------------------------------------

    updated = expect(
        client.patch(
            service_url,
            json={"avg_minutes": 15, "active": False},
        ),
        200,
        "Update academic document",
    )

    check(
        updated["avg_minutes"] == 15
        and updated["active"] is False,
        "Document changes persisted",
    )

    services = client.get("/api/v1/services").get_json()

    check(
        all(s["id"] != service_id for s in services),
        "Inactive document excluded from public list",
    )

    payload = {
        "name": "API Test Requester",
        "email": email,
        "requester_type": "Student",
        "service_id": service_id,
    }

    expect(
        client.post("/api/v1/tickets", json=payload),
        422,
        "Cannot join inactive document",
    )

    expect(
        client.patch(service_url, json={"active": True}),
        200,
        "Reactivate academic document",
    )

    expect(
        client.patch(
            service_url,
            json={"avg_minutes": -10},
        ),
        422,
        "Invalid document update",
    )

    # --------------------------------------------------------
    # Ticket validation
    # --------------------------------------------------------

    expect(
        client.post(
            "/api/v1/tickets",
            data="not json",
            content_type="text/plain",
        ),
        400,
        "Non-JSON ticket body",
    )

    invalid = expect(
        client.post(
            "/api/v1/tickets",
            json={
                "name": "",
                "email": "invalid",
                "requester_type": "invalid",
                "service_id": True,
            },
        ),
        422,
        "Invalid ticket fields",
    )

    check(
        {
            "name",
            "email",
            "requester_type",
            "service_id",
        } <= invalid["errors"].keys(),
        "All field errors collected",
    )

    # --------------------------------------------------------
    # Ticket creation and duplicate prevention
    # --------------------------------------------------------

    r = client.post("/api/v1/tickets", json=payload)

    ticket = expect(r, 201, "Join queue")

    ticket_id = ticket["id"]
    ticket_url = f"/api/v1/tickets/{ticket_id}"

    check(
        r.headers["Location"] == ticket_url,
        "Ticket Location header",
    )

    check(
        ticket["status"] == "waiting"
        and ticket["position"] == 1
        and ticket["in_line"] == 1,
        "New ticket has correct queue position",
    )

    expect(
        client.post("/api/v1/tickets", json=payload),
        409,
        "Duplicate active ticket rejected",
    )

    expect(
        client.delete(service_url),
        409,
        "Referenced document cannot be deleted",
    )

    # --------------------------------------------------------
    # Invalid status transitions
    # --------------------------------------------------------

    expect(
        client.patch(
            ticket_url,
            json={"status": "served"},
        ),
        409,
        "Waiting ticket cannot be served directly",
    )

    expect(
        client.patch(
            ticket_url,
            json={"status": "invalid"},
        ),
        422,
        "Invalid status rejected",
    )

    # --------------------------------------------------------
    # Call next
    # --------------------------------------------------------

    call_url = f"{service_url}/call-next"

    called = expect(
        client.post(call_url),
        200,
        "Call next",
    )

    check(
        called["id"] == ticket_id
        and called["status"] == "called",
        "Correct ticket called",
    )

    check(
        called["called_at"] is not None,
        "Called timestamp recorded",
    )

    expect(
        client.post(call_url),
        409,
        "Empty waiting queue handled",
    )

    # --------------------------------------------------------
    # Complete ticket
    # --------------------------------------------------------

    served = expect(
        client.patch(
            ticket_url,
            json={"status": "served"},
        ),
        200,
        "Serve called ticket",
    )

    check(
        served["status"] == "served",
        "Served status persisted",
    )

    expect(
        client.patch(
            ticket_url,
            json={"status": "waiting"},
        ),
        409,
        "Terminal ticket cannot return to waiting",
    )

    expect(
        client.delete(ticket_url),
        409,
        "Completed ticket protected from deletion",
    )

    # --------------------------------------------------------
    # New ticket and eligible deletion
    # --------------------------------------------------------

    second = expect(
        client.post("/api/v1/tickets", json=payload),
        201,
        "Requester can rejoin after completion",
    )

    second_url = f"/api/v1/tickets/{second['id']}"

    expect(
        client.delete(second_url),
        204,
        "Delete eligible waiting ticket",
    )

    expect(
        client.delete(second_url),
        404,
        "Repeated ticket deletion returns 404",
    )

    # --------------------------------------------------------
    # Leave queue
    # --------------------------------------------------------

    third = expect(
        client.post("/api/v1/tickets", json=payload),
        201,
        "Join again after deletion",
    )

    left = expect(
        client.patch(
            f"/api/v1/tickets/{third['id']}",
            json={"status": "left"},
        ),
        200,
        "Leave waiting queue",
    )

    check(left["status"] == "left", "Left status persisted")

    # --------------------------------------------------------
    # Missing resources
    # --------------------------------------------------------

    expect(
        client.patch(
            "/api/v1/tickets/2147483647",
            json={"status": "called"},
        ),
        404,
        "Missing ticket update",
    )

    expect(
        client.get("/api/v1/services/2147483647"),
        404,
        "Missing academic document",
    )

    expect(
        client.post(
            "/api/v1/services/2147483647/call-next"
        ),
        404,
        "Missing call-next service",
    )

    # --------------------------------------------------------
    # Remove only our synthetic tickets before testing
    # deletion of the synthetic document.
    # --------------------------------------------------------

    with app.app_context():
        db.session.execute(
            db.delete(Ticket).where(
                Ticket.service_id == service_id
            )
        )
        db.session.commit()

    expect(
        client.delete(service_url),
        204,
        "Delete unreferenced academic document",
    )

    expect(
        client.delete(service_url),
        404,
        "Repeated document deletion",
    )

    print(f"\nALL {checks} PART 8 CHECKS PASSED")

finally:
    with app.app_context():
        db.session.rollback()

        if service_id is not None:
            db.session.execute(
                db.delete(Ticket).where(
                    Ticket.service_id == service_id
                )
            )

            db.session.execute(
                db.delete(Service).where(
                    Service.id == service_id
                )
            )

        user = db.session.scalar(
            db.select(User).where(User.email == email)
        )

        if user is not None:
            db.session.delete(user)

        db.session.commit()

        print("Synthetic test records cleaned up.")
