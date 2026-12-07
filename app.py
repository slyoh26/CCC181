"""CCC181 Week 2: a "Hello, Flask" starter app.

Run it with:
    flask --app app run --debug
then open http://127.0.0.1:5000
"""

import os
import re

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_migrate import Migrate
from datetime import timedelta, timezone
from sqlalchemy import func, and_, or_
from sqlalchemy.exc import IntegrityError



from models import Service, Ticket, User, db

load_dotenv()

app = Flask(__name__)

# Keep your existing Week 3 secret key here.
app.secret_key = "dev-only-change-me"

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]

app.config["SQLALCHEMY_ECHO"] = (
    os.environ.get("SQLALCHEMY_ECHO") == "1"
)

app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "connect_args": {
        "connect_timeout": 5
    }
}

db.init_app(app)

migrate = Migrate(app, db)

PH_TIME = timezone(timedelta(hours=8))


@app.template_filter("local")
def local_time(value):
    """Display a database timestamp in Philippine time."""

    if value is None:
        return ""

    return value.astimezone(PH_TIME).strftime(
        "%b %d, %I:%M %p"
    )

REQUESTER_TYPES = ["Student", "Alumni"]



@app.get("/")
def index():
    return render_template("index.html")

def all_services():
    stmt = db.select(Service).order_by(Service.name)
    return db.session.scalars(stmt).all()

def active_services():
    return db.session.scalars(db.select(Service).filter_by(active=True).order_by(Service.name)).all()


def valid_email(email):
    return (
        len(email) <= 120
        and re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email,
        ) is not None
    )

@app.get("/join")
def join_form():
    return render_template(
        "join.html",
        services=active_services(),
        requester_types=REQUESTER_TYPES,
        form={},
        errors={},
    )



@app.post("/join")
def join():
    form = request.form

    name = form.get("name", "").strip()
    email = form.get("email", "").strip().lower()
    requester_type = form.get("requester_type", "").strip()
    service_id = form.get("service_id", type=int)

    service = (
        db.session.get(Service, service_id)
        if service_id is not None and 1 <= service_id <= 2147483647
        else None
    )

    # Validate submitted data.
    errors = {}

    if not name or len(name) > 80:
        errors["name"] = "Enter your name (up to 80 characters)."

    if not valid_email(email):
        errors["email"] = "Enter a valid email address."

    if requester_type not in REQUESTER_TYPES:
        errors["requester_type"] = "Choose Student or Alumni."

    if service is None or not service.active:
        errors["service_id"] = "Choose an available document service."

    if errors:
        flash("Please fix the highlighted fields.", "danger")

        return render_template(
            "join.html",
            services=active_services(),
            requester_types=REQUESTER_TYPES,
            form=form,
            errors=errors,
        ), 400

    # Find an existing requester by email.
    user = db.session.scalar(
        db.select(User).filter_by(email=email)
    )

    if user is not None and user.role != "requester":
        flash("This email cannot be used to join the queue.", "danger")

        return render_template(
            "join.html",
            services=active_services(),
            requester_types=REQUESTER_TYPES,
            form=form,
            errors={"email": "Use a requester email address."},
        ), 409

    # Prevent duplicate active tickets for the same service.
    if user is not None:
        existing_ticket = db.session.scalar(
            db.select(Ticket).where(
                Ticket.user_id == user.id,
                Ticket.service_id == service.id,
                Ticket.status.in_(["waiting", "called"]),
            )
        )

        if existing_ticket is not None:
            flash(
                "You already have an active ticket for this document.",
                "warning",
            )

            return redirect(
                url_for("ticket", ticket_id=existing_ticket.id)
            )

    # Create a new requester or update their current details.
    if user is None:
        user = User(
            name=name,
            email=email,
            role="requester",
            requester_type=requester_type,
        )
    else:
        user.name = name
        user.requester_type = requester_type

    # Create the ticket using model relationships.
    new_ticket = Ticket(
        user=user,
        service=service,
    )

    db.session.add(new_ticket)

    try:
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        flash(
            "Your ticket could not be saved. "
            "You may already have an active ticket. Please try again.",
            "danger",
        )

        return render_template(
            "join.html",
            services=active_services(),
            requester_types=REQUESTER_TYPES,
            form=form,
            errors={},
        ), 409

    flash(
        f"You joined the queue. Your ticket is #{new_ticket.id}.",
        "success",
    )

    return redirect(
        url_for("ticket", ticket_id=new_ticket.id)
    )


@app.get("/staff")
def staff_dashboard():
    service_id = request.args.get("service_id", type=int)

    # Retrieve waiting and called tickets.
    stmt = (
        db.select(Ticket)
        .where(Ticket.status.in_(["waiting", "called"]))
        .order_by(Ticket.created_at, Ticket.id)
    )

    # Apply the selected document filter.
    if service_id is not None:
        stmt = stmt.where(
            Ticket.service_id == service_id
        )

    queue = db.session.scalars(stmt).all()

    # Retrieve all registrar document services.
    services = all_services()

    # Count waiting tickets for each document service.
    count_stmt = (
        db.select(
            Ticket.service_id,
            func.count(Ticket.id),
        )
        .where(Ticket.status == "waiting")
        .group_by(Ticket.service_id)
    )

    counts = {
        s.id: 0 for s in services
    }

    for sid, total in db.session.execute(count_stmt):
        counts[sid] = total

    return render_template(
        "staff.html",
        queue=queue,
        services=services,
        selected=service_id,
        counts=counts,
    )




@app.post("/staff/call-next")
def call_next():
    service_id = request.form.get("service_id", type=int)

    stmt = db.select(Ticket).where(
        Ticket.status == "waiting"
    )

    if service_id is not None:
        stmt = stmt.where(
            Ticket.service_id == service_id
        )

    stmt = (
        stmt.order_by(Ticket.created_at, Ticket.id)
        .limit(1)
        .with_for_update()
    )

    t = db.session.scalar(stmt)

    if t is None:
        flash("Nobody is waiting for this document.", "info")
    else:
        t.status = "called"
        t.called_at = func.now()
        db.session.commit()

        flash(f"Ticket #{t.id} has been called.", "success")

    return redirect(
        url_for("staff_dashboard", service_id=service_id)
    )




STAFF_ACTIONS = {
    "call": "called",
    "serve": "served",
    "no-show": "no-show",
}


@app.post("/staff/tickets/<int:ticket_id>/<action>")
def staff_action(ticket_id, action):
    new_status = STAFF_ACTIONS.get(action)

    if new_status is None:
        abort(404)

    t = db.get_or_404(Ticket, ticket_id)

    allowed = {
        "waiting": {"called", "no-show"},
        "called": {"served", "no-show"},
    }

    if new_status not in allowed.get(t.status, set()):
        flash("This ticket cannot perform that action.", "danger")
        return redirect(url_for("staff_dashboard"))

    t.status = new_status

    if new_status == "called":
        t.called_at = func.now()

    db.session.commit()

    flash(
        f"Ticket #{ticket_id} marked {new_status}.",
        "success",
    )

    return redirect(url_for("staff_dashboard"))






def people_ahead(t):
    """Count earlier waiting tickets for the same document."""

    if t.status != "waiting":
        return 0

    stmt = (
        db.select(func.count())
        .select_from(Ticket)
        .where(
            Ticket.service_id == t.service_id,
            Ticket.status == "waiting",
            or_(
                Ticket.created_at < t.created_at,
                and_(
                    Ticket.created_at == t.created_at,
                    Ticket.id < t.id,
                ),
            ),
        )
    )

    return db.session.scalar(stmt)



@app.get("/queue/<int:ticket_id>")
def ticket(ticket_id):
    t = db.get_or_404(Ticket, ticket_id)

    return render_template(
        "ticket.html",
        ticket=t,
        service=t.service,
        ahead=people_ahead(t),
    )



@app.post("/queue/<int:ticket_id>/leave")
def leave(ticket_id):
    t = db.get_or_404(Ticket, ticket_id)

    if t.status == "waiting":
        t.status = "left"
        db.session.commit()

        flash("You left the queue.", "info")
    else:
        flash("This ticket can no longer leave the queue.", "warning")

    return redirect(url_for("index"))


@app.get("/queue/<int:ticket_id>/status.json")
def ticket_status(ticket_id):
    t = db.get_or_404(Ticket, ticket_id)

    return {
        "status": t.status,
        "ahead": people_ahead(t),
    }



@app.cli.command("seed")
def seed():
    """Add the initial registrar document services."""

    starting = [
        ("Transcript of records (TOR)", 10),
        ("Certificate of registration (COR)", 5),
        ("Report of grades", 5),
    ]

    added = 0

    for name, minutes in starting:
        exists = db.session.scalar(
            db.select(Service).filter_by(name=name)
        )

        if exists is None:
            service = Service(
                name=name,
                avg_minutes=minutes,
            )

            db.session.add(service)
            added += 1

    db.session.commit()

    print(f"Services are ready. Added {added} new service(s).")


@app.post("/staff/tickets/<int:ticket_id>/delete")
def delete_ticket(ticket_id):
    t = db.get_or_404(Ticket, ticket_id)
    db.session.delete(t)
    db.session.commit()
    flash(f"Ticket #{ticket_id} was deleted.", "warning")
    return redirect(url_for("staff_dashboard"))


@app.get("/staff/services")
def services_list():
    return render_template("services.html", services=all_services())


def service_fields():
    name = request.form.get("name", "").strip()
    minutes = request.form.get("avg_minutes", type=int)
    if not name or len(name) > 120 or minutes is None or not 1 <= minutes <= 2147483647:
        flash("Enter a valid name and positive processing duration.", "danger")
        return None
    return name, minutes


@app.post("/staff/services")
def service_create():
    fields = service_fields()
    if fields is not None:
        name, minutes = fields
        db.session.add(Service(name=name, avg_minutes=minutes, active=True))
        try:
            db.session.commit()
            flash("Service added.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Service could not be added. Check for a duplicate name.", "danger")
    return redirect(url_for("services_list"))


@app.post("/staff/services/<int:service_id>/edit")
def service_edit(service_id):
    s = db.get_or_404(Service, service_id)
    fields = service_fields()
    if fields is not None:
        s.name, s.avg_minutes = fields
        s.active = request.form.get("active") == "on"
        try:
            db.session.commit()
            flash("Service updated.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Service could not be updated. Check for a duplicate name.", "danger")
    return redirect(url_for("services_list"))


@app.post("/staff/services/<int:service_id>/delete")
def service_delete(service_id):
    s = db.get_or_404(Service, service_id)
    if s.tickets:
        flash("This service has tickets and cannot be deleted. Deactivate it instead.", "danger")
    else:
        try:
            db.session.delete(s)
            db.session.commit()
            flash("Service deleted.", "warning")
        except IntegrityError:
            db.session.rollback()
            flash("Service has related tickets and cannot be deleted.", "danger")
    return redirect(url_for("services_list"))


if __name__ == "__main__":
    # Lets you also start the app with: python app.py
    app.run(debug=True)
