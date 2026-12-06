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
from sqlalchemy import func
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



REQUESTER_TYPES = ["Student", "Alumni"]



@app.get("/")
def index():
    return render_template("index.html")

def all_services():
    stmt = db.select(Service).order_by(Service.name)
    return db.session.scalars(stmt).all()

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
        services=all_services(),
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
        if service_id is not None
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

    if service is None:
        errors["service_id"] = "Choose a valid document service."

    if errors:
        flash("Please fix the highlighted fields.", "danger")

        return render_template(
            "join.html",
            services=all_services(),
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
            services=all_services(),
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
            services=all_services(),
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
    queue = [t for t in TICKETS if t["status"] in ("waiting", "called")]
    if service_id:
        queue = [t for t in queue if t["service_id"] == service_id]
    # Called tickets first, then waiting tickets by number
    queue.sort(key=lambda t: (t["status"] != "called", t["number"]))

    names = {s["id"]: s["name"] for s in SERVICES}
    # ★ waiting count per document, shown in the filter
    counts = {s["id"]: sum(1 for t in TICKETS
                           if t["service_id"] == s["id"] and t["status"] == "waiting")
              for s in SERVICES}
    return render_template("staff.html", queue=queue, services=SERVICES,
                           names=names, selected=service_id, counts=counts)


@app.post("/staff/call-next")
def call_next():
    service_id = request.form.get("service_id", type=int)
    waiting = [t for t in TICKETS if t["status"] == "waiting"
               and (not service_id or t["service_id"] == service_id)]
    if not waiting:
        flash("No one is waiting.", "warning")
    else:
        nxt = min(waiting, key=lambda t: t["number"])
        nxt["status"] = "called"
        flash(f"Called number #{nxt['number']}.", "info")
    return redirect(url_for("staff_dashboard", service_id=service_id))


@app.post("/staff/tickets/<int:ticket_id>/<action>")
def staff_action(ticket_id, action):
    new_status = {"call": "called", "serve": "served", "no-show": "no-show"}.get(action)
    t = find_ticket(ticket_id)
    if t is None or new_status is None:
        abort(404)
    if action == "serve" and t["status"] != "called":
        flash(f"Number #{ticket_id} must be called before it can be served.", "warning")
        return redirect(url_for("staff_dashboard"))
    t["status"] = new_status


def find_ticket(number):
    return next((t for t in TICKETS if t["number"] == number), None)


def people_ahead(t):
    return sum(1 for x in TICKETS
               if x["service_id"] == t["service_id"]
               and x["status"] == "waiting"
               and x["number"] < t["number"])


@app.get("/queue/<int:ticket_id>")
def ticket(ticket_id):
    t = find_ticket(ticket_id)
    if t is None:
        abort(404)
    service = next(s for s in SERVICES if s["id"] == t["service_id"])
    return render_template("ticket.html", ticket=t, service=service,
                           ahead=people_ahead(t))


@app.post("/queue/<int:ticket_id>/leave")
def leave(ticket_id):
    t = find_ticket(ticket_id)
    if t is None:
        abort(404)
    t["status"] = "no-show"
    flash("You left the queue.", "info")
    return redirect(url_for("index"))\

@app.get("/queue/<int:ticket_id>/status.json")
def ticket_status(ticket_id):
    t = find_ticket(ticket_id)
    if t is None:
        abort(404)
    return {"status": t["status"], "ahead": people_ahead(t)}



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


if __name__ == "__main__":
    # Lets you also start the app with: python app.py
    app.run(debug=True)
