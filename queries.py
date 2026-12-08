"""Parameterized PostgreSQL queries for RegistrarQueue."""

from sqlalchemy import text

from models import db


WAITING_LIST = text("""
    SELECT t.id, u.name AS person, u.requester_type, s.name AS service,
           t.status, t.created_at, t.called_at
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
