
from uuid import uuid4

from app import app
from models import db, Service

client = app.test_client()
name = f"Management Test {uuid4().hex[:10]}"
service_id = None

try:
    response = client.post(
        "/api/v1/document-services",
        json={
            "name": name,
            "avg_minutes": 10,
            "active": False,
        },
    )

    assert response.status_code == 201, response.get_json()
    service_id = response.get_json()["id"]
    print("PASS: Management document creation")

    response = client.get("/api/v1/document-services")
    assert response.status_code == 200

    assert any(
        s["id"] == service_id and s["active"] is False
        for s in response.get_json()
    )
    print("PASS: Management list includes inactive documents")

    response = client.get("/api/v1/services")
    assert all(
        s["id"] != service_id
        for s in response.get_json()
    )
    print("PASS: Public list excludes inactive documents")

    response = client.patch(
        f"/api/v1/document-services/{service_id}",
        json={"active": True},
    )

    assert response.status_code == 200
    assert response.get_json()["active"] is True
    print("PASS: Management document update")

    response = client.post(
        "/api/v1/tickets",
        json={
            "name": "Validation Test",
            "email": "test@example",
            "requester_type": "Student",
            "service_id": service_id,
        },
    )

    assert response.status_code == 422, response.get_json()
    assert "email" in response.get_json()["errors"]
    print("PASS: Invalid email rejected with field error")

    response = client.post(
        "/api/v1/document-services",
        json={"name": "", "avg_minutes": -1},
    )

    assert response.status_code == 422
    print("PASS: Management creation validation")

    response = client.patch(
        f"/api/v1/document-services/{service_id}",
        json={"active": "yes"},
    )

    assert response.status_code == 422
    print("PASS: Management update validation")

    response = client.patch(
        "/api/v1/document-services/2147483647",
        json={"active": True},
    )

    assert response.status_code == 404
    print("PASS: Missing document returns 404")

    print("\nALL EXTRA PART 8 CHECKS PASSED")

finally:
    if service_id is not None:
        with app.app_context():
            service = db.session.get(Service, service_id)

            if service is not None:
                db.session.delete(service)
                db.session.commit()

        print("Synthetic document cleaned up.")
