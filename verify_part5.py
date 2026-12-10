
from uuid import uuid4

from app import app
from models import db, Service, Ticket, User

with app.app_context():
    client = app.test_client()
    suffix = uuid4().hex[:8]

    service = Service(
        name=f"Concurrency Test {suffix}",
        avg_minutes=5,
        active=True,
    )

    empty_service = Service(
        name=f"Empty Test {suffix}",
        avg_minutes=5,
        active=True,
    )

    user = User(
        name="Week 6 Transaction Test",
        email=f"transaction-{suffix}@example.com",
        role="requester",
        requester_type="Student",
    )

    db.session.add_all([service, empty_service, user])

    try:
        db.session.flush()

        ticket = Ticket(
            user_id=user.id,
            service_id=service.id,
            status="waiting",
        )

        db.session.add(ticket)
        db.session.flush()

        ticket_id = ticket.id
        service_id = service.id
        empty_id = empty_service.id

        # Keep all test changes inside the current transaction.
        original_commit = db.session.commit
        original_rollback = db.session.rollback

        db.session.commit = db.session.flush
        db.session.rollback = lambda: None

        try:
            response = client.post(
                "/staff/call-next",
                data={"service_id": service_id},
            )

            assert response.status_code == 302
            assert f"service_id={service_id}" in response.location

            db.session.expire_all()
            updated = db.session.get(Ticket, ticket_id)

            assert updated.status == "called"
            assert updated.called_at is not None

            print("PASS: Call next selects the correct service.")
            print("PASS: Ticket status changed to called.")
            print("PASS: Called timestamp recorded.")
            print("PASS: Redirect preserves the service filter.")

            response = client.post(
                "/staff/call-next",
                data={"service_id": empty_id},
            )

            assert response.status_code == 302
            print("PASS: Empty queue handled safely.")

            for data in [
                {},
                {"service_id": "abc"},
                {"service_id": "-1"},
                {"service_id": "2147483648"},
            ]:
                response = client.post(
                    "/staff/call-next",
                    data=data,
                )

                assert response.status_code == 400

            print("PASS: Invalid service IDs return HTTP 400.")

            missing_id = 2147483647
            assert db.session.get(Service, missing_id) is None

            response = client.post(
                "/staff/call-next",
                data={"service_id": missing_id},
            )

            assert response.status_code == 404
            print("PASS: Nonexistent service returns HTTP 404.")

        finally:
            db.session.commit = original_commit
            db.session.rollback = original_rollback

    finally:
        db.session.rollback()
        print("Test transaction rolled back.")
