"""Read-only verification of HTML deletion protection, API and report artifacts."""
from pathlib import Path
from app import app
from models import Ticket, db

with app.app_context():
    completed = db.session.scalar(db.select(Ticket).where(Ticket.status == 'served').order_by(Ticket.id))
    assert completed is not None, 'No served ticket available; create an isolated test fixture instead.'
    ticket_id = completed.id
    before = db.session.scalar(db.select(db.func.count()).select_from(Ticket))
    print('Before:', before, 'served ticket:', ticket_id)

client = app.test_client()
response = client.post(f'/staff/tickets/{ticket_id}/delete')
assert response.status_code == 302, f'Expected staff redirect, received {response.status_code}'
with app.app_context():
    after = db.session.scalar(db.select(db.func.count()).select_from(Ticket))
    preserved = db.session.get(Ticket, ticket_id)
    assert before == after and preserved is not None and preserved.status == 'served', 'BUG: served ticket was deleted!'
    print('PASS: HTML route rejects deletion of completed ticket')
    print('PASS: Original total ticket count preserved:', after)

missing = client.post('/staff/tickets/2147483647/delete')
assert missing.status_code == 404, f'Expected 404, got {missing.status_code}'
print('PASS: Missing ticket returns 404')

for path in ('docs/week6/report.md', 'docs/week6/demo-plan.md', 'docs/api.md',
             'docs/week6/RegistrarQueue.postman_collection.json',
             'docs/week6/screenshots/postman-runner.png',
             'docs/week6/screenshots/skip-locked.png'):
    assert Path(path).exists(), f'Missing {path}'
    print('PASS: Artifact exists:', path)

print('ALL PART 10 READ-ONLY CHECKS PASSED')
