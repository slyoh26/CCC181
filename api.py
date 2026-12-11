
from flask import Blueprint, current_app, request
from sqlalchemy import func
from werkzeug.exceptions import HTTPException

from models import Service, Ticket, db
from queries import queue_position


api = Blueprint("api", __name__, url_prefix="/api/v1")

STATUSES = {"waiting", "called", "served", "no-show", "left"}


# ============================================================
# Error handling
# ============================================================

def problem(status, title, errors=None):
    body = {"title": title, "status": status}

    if errors:
        body["errors"] = errors

    return body, status


@api.errorhandler(HTTPException)
def http_error(e):
    return problem(e.code, e.name)


@api.app_errorhandler(404)
@api.app_errorhandler(405)
def routing_error(e):
    if (
        request.path == api.url_prefix
        or request.path.startswith(api.url_prefix + "/")
    ):
        return problem(e.code, e.name)

    return e


@api.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    current_app.logger.exception(e)
    return problem(500, "Something went wrong.")


# ============================================================
# Serializers
# ============================================================

def service_json(s):
    return {
        "id": s.id,
        "name": s.name,
        "avg_minutes": s.avg_minutes,
        "active": s.active,
    }


def ticket_json(t):
    position, in_line = queue_position(t.id)

    return {
        "id": t.id,
        "status": t.status,
        "service_id": t.service_id,
        "service": t.service.name,
        "position": position,
        "in_line": in_line,
        "created_at": t.created_at.isoformat(),
        "called_at": (
            t.called_at.isoformat()
            if t.called_at else None
        ),
    }


# ============================================================
# GET /api/v1/services
# ============================================================

@api.get("/services")
def list_services():
    stmt = (
        db.select(Service)
        .filter_by(active=True)
        .order_by(Service.name, Service.id)
    )

    return [
        service_json(s)
        for s in db.session.scalars(stmt)
    ]


# ============================================================
# GET /api/v1/tickets
# ============================================================

@api.get("/tickets")
def list_tickets():
    status = request.args.get("status", "waiting")

    if status not in STATUSES:
        return problem(400, f"Unknown status '{status}'.")

    try:
        limit = int(request.args.get("limit", "20"))
        offset = int(request.args.get("offset", "0"))

        raw_service = request.args.get("service_id")

        service_id = (
            int(raw_service)
            if raw_service is not None else None
        )

    except ValueError:
        return problem(
            400,
            "limit, offset and service_id must be integers.",
        )

    limit = min(max(limit, 1), 100)
    offset = max(offset, 0)

    if offset > 2147483647:
        return problem(400, "Offset is too large.")

    base = db.select(Ticket).filter_by(status=status)

    if service_id is not None:
        if not 1 <= service_id <= 2147483647:
            return problem(400, "Invalid service_id.")

        if db.session.get(Service, service_id) is None:
            return problem(404, "Service not found.")

        base = base.filter_by(service_id=service_id)

    total = db.session.scalar(
        db.select(func.count()).select_from(base.subquery())
    )

    items = db.session.scalars(
        base.order_by(Ticket.created_at, Ticket.id)
        .limit(limit)
        .offset(offset)
    ).all()

    return {
        "items": [ticket_json(t) for t in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


# ============================================================
# GET /api/v1/tickets/<ticket_id>
# ============================================================

@api.get("/tickets/<int:ticket_id>")
def get_ticket(ticket_id):
    if not 1 <= ticket_id <= 2147483647:
        return problem(404, "Ticket not found.")

    return ticket_json(db.get_or_404(Ticket, ticket_id))


# ============================================================
# PART 8 - API WRITE ENDPOINTS
# ============================================================

from flask import url_for, abort
from sqlalchemy.exc import IntegrityError

from models import User
from queries import call_next_ticket


REQUESTER_TYPES = {"Student", "Alumni"}

NEXT = {
    "waiting": {"called", "left", "no-show"},
    "called": {"served", "no-show"},
}

ACTIVE_STATUSES = {"waiting", "called"}


def valid_id(value):
    return type(value) is int and 1 <= value <= 2147483647


def locked_record(model, record_id):
    if not valid_id(record_id):
        abort(404)

    record = db.session.scalar(
        db.select(model)
        .where(model.id == record_id)
        .with_for_update()
    )

    if record is None:
        abort(404)

    return record


# ============================================================
# Ticket validation
# ============================================================

def validate_ticket(data):
    errors = {}

    name = data.get("name")
    email = data.get("email")
    requester_type = data.get("requester_type")
    service_id = data.get("service_id")

    if (
        not isinstance(name, str)
        or not name.strip()
        or len(name.strip()) > 80
    ):
        errors["name"] = "Required, up to 80 characters."

    if not isinstance(email, str):
        errors["email"] = "Enter a valid email address."
    else:
        email = email.strip()

        if (
            len(email) > 120
            or email.count("@") != 1
            or any(c.isspace() for c in email)
            or not email.split("@")[0]
            or "." not in email.split("@")[-1][1:-1]
        ):
            errors["email"] = "Enter a valid email address."

    if (
        not isinstance(requester_type, str)
        or requester_type not in REQUESTER_TYPES
    ):
        errors["requester_type"] = "Must be Student or Alumni."

    if not valid_id(service_id):
        errors["service_id"] = "Required positive integer."
    else:
        service = db.session.get(Service, service_id)

        if service is None or not service.active:
            errors["service_id"] = "No such active service."

    return errors


# ============================================================
# POST /api/v1/tickets
# ============================================================

@api.post("/tickets")
def create_ticket():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return problem(400, "Body must be a JSON object.")

    errors = validate_ticket(data)

    if errors:
        return problem(422, "Invalid ticket.", errors)

    email = data["email"].strip().lower()
    name = data["name"].strip()
    requester_type = data["requester_type"]
    service_id = data["service_id"]

    try:
        service = locked_record(Service, service_id)

        if not service.active:
            db.session.rollback()
            return problem(
                422,
                "Invalid ticket.",
                {"service_id": "No such active service."},
            )

        user = db.session.scalar(
            db.select(User)
            .where(User.email == email)
            .with_for_update()
        )

        if user is None:
            user = User(
                name=name,
                email=email,
                role="requester",
                requester_type=requester_type,
            )

            db.session.add(user)
            db.session.flush()

        else:
            if user.role != "requester":
                db.session.rollback()
                return problem(
                    409,
                    "Email belongs to a non-requester account.",
                )

            duplicate = db.session.scalar(
                db.select(Ticket.id)
                .where(
                    Ticket.user_id == user.id,
                    Ticket.service_id == service_id,
                    Ticket.status.in_(ACTIVE_STATUSES),
                )
                .limit(1)
            )

            if duplicate is not None:
                db.session.rollback()
                return problem(
                    409,
                    "An active ticket already exists for this document.",
                )

            user.name = name
            user.requester_type = requester_type

        ticket = Ticket(
            user_id=user.id,
            service_id=service_id,
            status="waiting",
        )

        db.session.add(ticket)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return problem(
            409,
            "A conflicting requester or active ticket already exists.",
        )

    return (
        ticket_json(ticket),
        201,
        {
            "Location": url_for(
                "api.get_ticket",
                ticket_id=ticket.id,
            )
        },
    )


# ============================================================
# PATCH /api/v1/tickets/<ticket_id>
# ============================================================

@api.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    ticket = locked_record(Ticket, ticket_id)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return problem(400, "Body must be a JSON object.")

    new_status = data.get("status")

    if (
        not isinstance(new_status, str)
        or new_status not in STATUSES
    ):
        return problem(
            422,
            "Invalid change.",
            {"status": "Must be a valid ticket status."},
        )

    if new_status not in NEXT.get(ticket.status, set()):
        return problem(
            409,
            f"Cannot go from {ticket.status} to {new_status}.",
        )

    ticket.status = new_status

    if new_status == "called":
        ticket.called_at = func.now()

    db.session.commit()

    return ticket_json(ticket)


# ============================================================
# DELETE /api/v1/tickets/<ticket_id>
# ============================================================

@api.delete("/tickets/<int:ticket_id>")
def delete_ticket(ticket_id):
    ticket = locked_record(Ticket, ticket_id)

    if ticket.status not in ACTIVE_STATUSES:
        return problem(
            409,
            "Only waiting or called tickets may be deleted.",
        )

    db.session.delete(ticket)
    db.session.commit()

    return "", 204


# ============================================================
# POST /api/v1/services/<service_id>/call-next
# ============================================================

@api.post("/services/<int:service_id>/call-next")
def api_call_next(service_id):
    if not valid_id(service_id):
        abort(404)

    db.get_or_404(Service, service_id)

    ticket = call_next_ticket(service_id)

    if ticket is None:
        db.session.rollback()
        return problem(
            409,
            "No one is waiting for this service.",
        )

    db.session.commit()

    return ticket_json(ticket)


# ============================================================
# Academic document management
# ============================================================

def validate_service(data, partial=False):
    errors = {}

    if not partial or "name" in data:
        name = data.get("name")

        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name.strip()) > 80
        ):
            errors["name"] = "Required, up to 80 characters."

    if not partial or "avg_minutes" in data:
        minutes = data.get("avg_minutes")

        if type(minutes) is not int or not 1 <= minutes <= 1440:
            errors["avg_minutes"] = (
                "Must be an integer from 1 to 1440."
            )

    if "active" in data and type(data["active"]) is not bool:
        errors["active"] = "Must be true or false."

    if partial and not any(
        key in data
        for key in ("name", "avg_minutes", "active")
    ):
        errors["body"] = "Provide at least one supported field."

    return errors


# ============================================================
# GET /api/v1/services/<service_id>
# ============================================================

@api.get("/services/<int:service_id>")
def get_service(service_id):
    if not valid_id(service_id):
        abort(404)

    return service_json(
        db.get_or_404(Service, service_id)
    )


# ============================================================
# POST /api/v1/services
# ============================================================

@api.post("/services")
def create_service():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return problem(400, "Body must be a JSON object.")

    errors = validate_service(data)

    if errors:
        return problem(422, "Invalid document.", errors)

    name = data["name"].strip()

    existing = db.session.scalar(
        db.select(Service)
        .where(func.lower(Service.name) == name.lower())
    )

    if existing is not None:
        return problem(409, "Document name already exists.")

    service = Service(
        name=name,
        avg_minutes=data["avg_minutes"],
        active=data.get("active", True),
    )

    try:
        db.session.add(service)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return problem(409, "Document conflicts with existing data.")

    return (
        service_json(service),
        201,
        {
            "Location": url_for(
                "api.get_service",
                service_id=service.id,
            )
        },
    )


# ============================================================
# PATCH /api/v1/services/<service_id>
# ============================================================

@api.patch("/services/<int:service_id>")
def update_service(service_id):
    service = locked_record(Service, service_id)

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return problem(400, "Body must be a JSON object.")

    errors = validate_service(data, partial=True)

    if errors:
        return problem(422, "Invalid document.", errors)

    if "name" in data:
        name = data["name"].strip()

        existing = db.session.scalar(
            db.select(Service)
            .where(
                func.lower(Service.name) == name.lower(),
                Service.id != service.id,
            )
        )

        if existing is not None:
            return problem(409, "Document name already exists.")

        service.name = name

    if "avg_minutes" in data:
        service.avg_minutes = data["avg_minutes"]

    if "active" in data:
        service.active = data["active"]

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return problem(409, "Document conflicts with existing data.")

    return service_json(service)


# ============================================================
# DELETE /api/v1/services/<service_id>
# ============================================================

@api.delete("/services/<int:service_id>")
def delete_service(service_id):
    service = locked_record(Service, service_id)

    referenced = db.session.scalar(
        db.select(Ticket.id)
        .where(Ticket.service_id == service.id)
        .limit(1)
    )

    if referenced is not None:
        return problem(
            409,
            "Cannot delete a document with existing tickets.",
        )

    try:
        db.session.delete(service)
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return problem(
            409,
            "Cannot delete a document with existing tickets.",
        )

    return "", 204



# ============================================================
# Academic document management routes from the Week 6 plan
# ============================================================

@api.get("/document-services")
def list_document_services():
    services = db.session.scalars(
        db.select(Service).order_by(Service.name, Service.id)
    ).all()

    return [service_json(service) for service in services]


@api.post("/document-services")
def create_document_service():
    return create_service()


@api.patch("/document-services/<int:service_id>")
def update_document_service(service_id):
    return update_service(service_id)
