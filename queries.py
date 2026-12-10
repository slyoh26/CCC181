"""Parameterized PostgreSQL queries for RegistrarQueue."""

from sqlalchemy import func, text

from models import Ticket, db


WAITING_LIST = text("""
    SELECT t.id, u.name AS person, u.requester_type, s.name AS service,
           t.status, t.created_at, t.called_at,
           t.status = 'waiting' AND (
               t.created_at < now() - (
                   SELECT AVG(called_at - created_at)
                   FROM tickets
                   WHERE called_at IS NOT NULL
               )
           ) AS waiting_long
    FROM tickets AS t
    JOIN users AS u ON u.id = t.user_id
    JOIN services AS s ON s.id = t.service_id
    WHERE t.status IN ('waiting', 'called')
      AND (CAST(:service_id AS integer) IS NULL OR t.service_id = :service_id)
    ORDER BY t.created_at, t.id
""")

SERVICE_FILTERS = text("""
    SELECT s.id, s.name, COUNT(t.id) AS waiting_count
    FROM services AS s
    LEFT JOIN tickets AS t ON t.service_id = s.id AND t.status = 'waiting'
    GROUP BY s.id, s.name
    ORDER BY s.name
""")


def waiting_list(service_id):
    return db.session.execute(WAITING_LIST, {"service_id": service_id}).mappings().all()


def service_filters():
    return db.session.execute(SERVICE_FILTERS).mappings().all()


POSITION = text("""
    WITH line AS (
        SELECT id,
               ROW_NUMBER() OVER (PARTITION BY service_id ORDER BY created_at, id) AS position,
               COUNT(*) OVER (PARTITION BY service_id) AS in_line
        FROM tickets
        WHERE status = 'waiting'
    )
    SELECT position, in_line FROM line WHERE id = :ticket_id
""")


def queue_position(ticket_id):
    row = db.session.execute(POSITION, {"ticket_id": ticket_id}).first()
    return (row.position, row.in_line) if row is not None else (None, None)

DAILY_SUMMARY = text("""
    WITH daily AS (
        SELECT (created_at AT TIME ZONE 'Asia/Manila')::date AS day,
               COUNT(*) AS joined,
               COUNT(*) FILTER (WHERE status = 'served') AS served,
               COUNT(*) FILTER (WHERE status = 'no-show') AS no_show,
               COUNT(*) FILTER (WHERE status = 'left') AS left_queue
        FROM tickets
        GROUP BY 1
    )
    SELECT day, joined, served, no_show, left_queue,
           ROUND(100.0 * served / joined, 1) AS served_pct
    FROM daily
    ORDER BY day DESC
    LIMIT 7
""")


def daily_summary():
    return db.session.execute(DAILY_SUMMARY).mappings().all()

SERVICES_TODAY = text("""
    SELECT s.name,
           COUNT(t.id) AS tickets,
           AVG(t.called_at - t.created_at) AS avg_wait
    FROM services AS s
    LEFT JOIN tickets AS t
           ON t.service_id = s.id
          AND (t.created_at AT TIME ZONE 'Asia/Manila')::date
              = (now() AT TIME ZONE 'Asia/Manila')::date
    GROUP BY s.id, s.name
    ORDER BY tickets DESC, s.name
""")


def services_today():
    return db.session.execute(SERVICES_TODAY).mappings().all()

REQUESTER_OUTCOMES = text("""
    SELECT (t.created_at AT TIME ZONE 'Asia/Manila')::date AS day,
           s.name AS service,
           u.requester_type,
           COUNT(*) AS joined,
           COUNT(*) FILTER (WHERE t.status = 'waiting') AS waiting,
           COUNT(*) FILTER (WHERE t.status = 'called') AS called,
           COUNT(*) FILTER (WHERE t.status = 'served') AS served,
           COUNT(*) FILTER (WHERE t.status = 'no-show') AS no_show,
           COUNT(*) FILTER (WHERE t.status = 'left') AS left_queue
    FROM tickets AS t
    JOIN users AS u ON u.id = t.user_id
    JOIN services AS s ON s.id = t.service_id
    GROUP BY 1, s.id, s.name, u.requester_type
    ORDER BY day DESC, s.name, u.requester_type
""")


def requester_outcomes():
    return db.session.execute(REQUESTER_OUTCOMES).mappings().all()

def call_next_ticket(service_id):
    """Lock and call the oldest available waiting ticket for a service."""
    stmt = (
        db.select(Ticket)
        .where(
            Ticket.service_id == service_id,
            Ticket.status == "waiting",
        )
        .order_by(Ticket.created_at, Ticket.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )

    ticket = db.session.scalar(stmt)

    if ticket is None:
        return None

    ticket.status = "called"
    ticket.called_at = func.now()

    return ticket