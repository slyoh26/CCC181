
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
