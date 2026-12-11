"""Finish RegistrarQueue Week 6 documentation and align HTML ticket deletion.
Run from the CCC181 repository root. Review the resulting git diff before committing.
"""
from pathlib import Path
import re
from datetime import date

ROOT = Path.cwd()
DOC = ROOT / 'docs' / 'week6'
QUERIES = ROOT / 'queries.py'
REQUIREMENTS = ROOT / 'docs' / 'requirements.md'
APP = ROOT / 'app.py'
PLAN = DOC / 'plan.md'
API = ROOT / 'docs' / 'api.md'
assert all(p.exists() for p in (QUERIES, REQUIREMENTS, APP, PLAN, API, DOC / 'queries.md', DOC / 'performance.md', DOC / 'concurrency.md')), 'Run from your CCC181 repo root after Parts 0-9'

# 1. Align HTML deletion with existing API policy. Preserve 404 and transaction safety.
app = APP.read_text(encoding='utf-8-sig')
old = '''@app.post("/staff/tickets/<int:ticket_id>/delete")
def delete_ticket(ticket_id):
    t = db.get_or_404(Ticket, ticket_id)
    db.session.delete(t)
    db.session.commit()
    flash(f"Ticket #{ticket_id} was deleted.", "warning")
    return redirect(url_for("staff_dashboard"))'''
new = '''@app.post("/staff/tickets/<int:ticket_id>/delete")
def delete_ticket(ticket_id):
    # Match the REST API: completed and left tickets remain in reports.
    t = db.session.scalar(
        db.select(Ticket)
        .where(Ticket.id == ticket_id)
        .with_for_update()
    )
    if t is None:
        db.session.rollback()
        abort(404)
    if t.status not in {"waiting", "called"}:
        db.session.rollback()
        flash("Only waiting or called tickets can be deleted.", "danger")
        return redirect(url_for("staff_dashboard"))
    db.session.delete(t)
    db.session.commit()
    flash(f"Ticket #{ticket_id} was deleted.", "warning")
    return redirect(url_for("staff_dashboard"))'''
if old in app:
    APP.write_text(app.replace(old, new, 1), encoding='utf-8')
    print('Updated app.py: deletion rule now matches API')
elif_check = new in app
if old not in app and not elif_check:
    raise RuntimeError('HTML deletion route has changed; inspect it manually. No report written.')

# 2. Change only requirements actually built during Week 6.
req = REQUIREMENTS.read_text(encoding='utf-8-sig')
changed = []
for line in req.splitlines():
    m = re.match(r'^\| (FR-\d{2})(?: ★)? \|', line)
    if m and m.group(1) in {*(f'FR-{i:02d}' for i in range(1, 16)), 'FR-18','FR-19','FR-20','FR-22'} and line.rstrip().endswith('| This week |'):
        changed.append(m.group(1))
        req = req.replace(line, line.replace('| This week |','| Built (Week 6) |'), 1)
REQUIREMENTS.write_text(req, encoding='utf-8')
print('Updated requirements:', ', '.join(changed))

# 3. Complete endpoint plan to reflect 14 implemented routes.
plan_path = PLAN
plan = plan_path.read_text(encoding='utf-8-sig')
anchor = '| `PATCH /api/v1/document-services/{id}` | Update the name, estimate, or availability | 200 | 400, 404, 409, 422 | FR-13, FR-14 |'
extras = '''\n| `GET /api/v1/services/{id}` | Read a configured document, including inactive | 200 | 404 | FR-11, FR-14 |
| `POST /api/v1/services` | Add an academic document (shared handler) | 201 | 400, 409, 422 | FR-12 |
| `PATCH /api/v1/services/{id}` | Update a document (shared handler) | 200 | 400, 404, 409, 422 | FR-13, FR-14 |
| `DELETE /api/v1/services/{id}` | Remove an unreferenced document | 204 | 404, 409 | FR-16 |'''
if anchor in plan and '| `DELETE /api/v1/services/{id}` |' not in plan:
    plan = plan.replace(anchor, anchor + extras, 1)
    plan_path.write_text(plan, encoding='utf-8')
    print('Expanded plan.md to all 14 routes')

# 4. Read actual query strings, preserve source SQL, no reconstruction.
qs = QUERIES.read_text(encoding='utf-8-sig')
def extract_sql(name):
    pattern = r'(?m)^' + re.escape(name) + r'\s*=\s*text\(\s*"""([\s\S]*?)"""\s*\)'
    match = re.search(pattern, qs)
    if not match:
        raise RuntimeError(f'Could not find exact SQL for {name} in queries.py')
    return match.group(1).strip()

queries_doc = (DOC / 'queries.md').read_text(encoding='utf-8-sig')
start = '### Expected versus actual results'
end = '### Conclusion'
assert start in queries_doc and end in queries_doc, 'Missing hand-checked correctness comparison'
comparison = queries_doc.split(start, 1)[1].split(end, 1)[0].strip()

index_before = (DOC / 'explain-before.txt').read_text(encoding='utf-8-sig').strip()
index_after = (DOC / 'explain-after.txt').read_text(encoding='utf-8-sig').strip()

sql_items = [
    ('Staff dashboard JOIN + scalar waiting-time subquery', 'WAITING_LIST', 'FR-05, FR-09, FR-19', 'screenshots/dashboard-join.png', 'Returns requester, academic document, status, timestamps and a waiting-long flag in one joined query. Bind parameters prevent SQL string interpolation.'),
    ('Queue position window functions', 'POSITION', 'FR-02, FR-03', 'screenshots/place-before.png', 'ROW_NUMBER and COUNT are partitioned by service. Ordering by created_at then id breaks timestamp ties.'),
    ('Daily Manila-date summary', 'DAILY_SUMMARY', 'FR-20', 'screenshots/reports.png', 'CTE + filtered aggregates compute joined, served, no-show, left and served percentage.'),
    ('Daily document demand and average wait', 'SERVICES_TODAY', 'FR-20', 'screenshots/reports.png', 'LEFT JOIN retains services with zero tickets; Manila-day filter stays in ON.'),
    ('Mrs. Reyes requester-type outcome report', 'REQUESTER_OUTCOMES', 'FR-10, FR-20', 'screenshots/persona-report.png', 'Groups by Manila join date, document and Student/Alumni requester type, with filtered counts for each status.'),
]

parts = [
    '# RegistrarQueue — Week 6 Report',
    '',
    '## 1. Title details',
    '',
    '**Application:** RegistrarQueue — University Registrar’s Office digital document-request queue.',
    '',
    '**Author:** Sammy R. Ditanongun',
    '',
    '**Student ID:** [INSERT STUDENT ID BEFORE SUBMISSION — only if required by instructor]',
    '',
    '**Section:** [INSERT CLASS SECTION BEFORE SUBMISSION]',
    '',
    '**Date:** December 11, 2026',
    '',
    '**Pull request:** [#7 — Week 6 queries, reports and REST API](https://github.com/slyoh26/CCC181/pull/7)',
    '',
    '**Issue:** [#6](https://github.com/slyoh26/CCC181/issues/6)',
    '',
    '## 2. Plan',
    '',
    'RegistrarQueue lets students and alumni request a document, monitor their position and leave a queue. Registrar staff can filter tickets by document, call and serve requesters, manage document availability and examine demand and outcomes. The staff persona, Mrs. Reyes, needs daily document-level and requester-type reports.',
    '',
    '- [Week 6 planning tables](plan.md) — questions, personas, requirement IDs and endpoint plan.',
    '- [Requirements](../requirements.md) — implementation status.',
    '- [API documentation](../api.md) — 14 endpoints with parameters and examples captured through actual HTTP requests.',
    '',
    '## 3. Queries and where they appear',
    '',
    'The following SQL is embedded directly from `queries.py` at report-generation time. Full testing notes and dashboard SELECT comparisons are in [queries.md](queries.md).',
    '',
    '### Staff dashboard: SELECT reduction',
    '',
    '| Request | Before SELECT statements | After SELECT statements | Rows verified |',
    '| --- | ---: | ---: | ---: |',
    '| `/staff` | 8 | 2 | 5 |',
    '| `/staff?service_id=1` | 5 | 2 | 2 |',
    '',
    'The dashboard also runs a separate waiting-count query based on a LEFT JOIN; therefore the measured result is **two SELECT statements**, not one total query per HTTP request.',
    '',
    '```sql',
    extract_sql('SERVICE_FILTERS'),
    '```',
    '',
]

for title, var, ids, screenshot, explanation in sql_items:
    parts.extend([
        f'### {title}', '', f'**Requirements:** {ids}.', '', explanation, '',
        '```sql', extract_sql(var), '```', '',
        f'![{title}]({screenshot})', ''
    ])
    if var == 'POSITION':
        parts.extend(['![Same ticket after the first requester was served](screenshots/place-after.png)', ''])
    if var == 'WAITING_LIST':
        parts.extend(['![Waiting-long scalar subquery badge](screenshots/waiting-long.png)', ''])
parts.extend([
    'The staff persona report uses the current status and requester type with the **join date**. The current schema does not store a separate `served_at` field, so the daily grouping is not the calendar date service was completed.',
    '',
    '## 4. Correctness: independently checked expectations versus results', '',
    'Five fictional tickets were submitted on December 9, 2026: four COR (Student), one TOR (Alumni), with two served, one left and two waiting. The expected/actual values below come from [queries.md](queries.md), compared against independent SQL inspection.',
    '', comparison, '',
    '![Report screenshot](screenshots/reports.png)', '',
    '## 5. Concurrency and transactional safety', '',
    '**Requirements:** FR-06, FR-22, NFR-02.', '',
    'Two independent PostgreSQL terminals selected waiting tickets in the TOR queue. Terminal A locked ticket #20. Ordinary `FOR UPDATE` caused Terminal B to block. Repeating with `FOR UPDATE SKIP LOCKED` allowed Terminal B to select ticket #21 while Terminal A still held #20.',
    '',
    '```sql',
    'BEGIN;',
    'SELECT id FROM tickets',
    "WHERE service_id = 1 AND status = 'waiting'",
    'ORDER BY created_at, id',
    'LIMIT 1 FOR UPDATE SKIP LOCKED;',
    '```', '',
    '![FOR UPDATE blocking](screenshots/for-update-blocking.png)', '',
    '![SKIP LOCKED selects separate tickets](screenshots/skip-locked.png)', '',
    '`call_next_ticket(service_id)` in `queries.py` uses `.with_for_update(skip_locked=True)`, selects the oldest waiting ticket per document, and leaves commit/rollback to the caller. The API and HTML staff dashboard reuse it.',
    '',
    '**RegistrarQueue-specific race:** two simultaneous joins could both check that no active ticket exists. The PostgreSQL partial unique index `uq_tickets_active_user_service` prevents two waiting/called tickets for the same `(user_id, service_id)` even when application-side checks overlap. The API rolls back conflicts and returns HTTP 409.',
    '',
    '![Document-specific Call next](screenshots/call-next-by-document.png)', '',
    'Full evidence: [concurrency.md](concurrency.md).', '',
    '## 6. Performance and reviewed migration', '',
    '**Benchmark:** 50 additional users and 200,000 additional tickets across approximately 90 days in an isolated database. Total tickets: 200,009. The original nine records remained in the original database.',
    '',
    '**Migration:** `938fb46b7b12_add_ticket_indexes.py`, creating `ix_tickets_user_id`, `ix_tickets_waiting` (partial index on service_id and created_at WHERE status is waiting), and `ix_tickets_created_at`.',
    '',
    '| Measure | Before | After |',
    '| --- | --- | --- |',
    '| Index chosen | `uq_tickets_active_user_service` | `ix_tickets_waiting` |',
    '| Matching waiting tickets | 51 | 51 |',
    '| Execution time | 0.130 ms | 0.107 ms |',
    '| Planning time | 0.616 ms | 0.731 ms |',
    '',
    'Measured execution time decreased by **17.69%** (approximately **1.21×**). Both plans used bitmap index scans and retained a sort. This is one measurement, not proof that all future queries will be that much faster. Most importantly, PostgreSQL selected the dedicated waiting index after migration.',
    '',
    '### Actual baseline EXPLAIN ANALYZE', '',
    '```text', index_before, '```', '',
    '![Before](screenshots/explain-before.png)', '',
    '### Actual indexed EXPLAIN ANALYZE', '',
    '```text', index_after, '```', '',
    '![After](screenshots/explain-after.png)', '',
    'All three Alembic migrations were successfully applied on a clean rebuild database, and the three seed documents were verified. The original database was updated without removing its nine tickets.',
    '',
    '![Clean database rebuild evidence](screenshots/database-rebuild.png)', '',
    '![Large benchmark report](screenshots/benchmark-reports.png)', '',
    'Full evidence: [performance.md](performance.md).', '',
    '## 7. REST API', '',
    'The Flask blueprint exposes 14 REST endpoints under `/api/v1`. It supports list/read/create/update/delete for tickets and document services, plus transaction-safe Call next. The separately named document-services routes share validation and service-model handlers. JSON errors use `{ "title": ..., "status": ..., "errors": ... }` (where `errors` appears for field-level validation).',
    '',
    'The API validates required fields, requester type, email domain, service existence and availability, supported state transitions and allowed deletions. Lists use stable `created_at, id` order and limited pagination.',
    '',
    '[Endpoint list and real request/response examples](../api.md).', '',
    '![Successful HTTP 201 request](screenshots/postman-success.png)', '',
    '![Expected HTTP 422 field errors](screenshots/postman-error.png)', '',
    '## 8. Tests', '',
    'The Postman Collection Runner completed **36 HTTP requests, 95 assertions passed, zero failures, zero errors** on December 11, 2026 at 08:50:37 AM. Average response time was 25 ms during the 5.509-second run.',
    '',
    '- 36/36 actual HTTP statuses verified by `generate_part9.py --capture`.',
    '- 88 Part 8 validation and lifecycle checks passed.',
    '- Eight additional document-management checks passed.',
    '- Part 7 JSON error and read-endpoint tests passed.',
    '- Seven Part 5 route checks passed; rollback retained database data.',
    '- Original nine tickets remained after API tests.',
    '',
    '![95 passing Postman assertions](screenshots/postman-runner.png)', '',
    '[Importable Postman v2.1 collection](RegistrarQueue.postman_collection.json) · [HTTP run output](test-output.txt) · [Part 8 test output](api-write-tests.txt) · [Management test output](api-management-tests.txt)',
    '',
    'The collection was generated in Postman v2.1 JSON format, imported into Postman Scratch Pad and executed. Scratch Pad did not provide individual collection export; the generated importable collection is committed instead. Its successful execution is documented by the Runner screenshot.',
    '',
    '## 9. Reflection', '',
    'The most technically challenging part was preserving correctness when two staff members call the next ticket concurrently. The two-terminal experiment demonstrated why a simple SELECT followed by UPDATE can be unsafe and how `FOR UPDATE SKIP LOCKED` avoids assigning one ticket twice. I also had to adapt the generic API sample to the Student/Alumni roles, document availability, PostgreSQL CHECK constraints and eligible deletion rules specific to RegistrarQueue.',
    '',
    'Before integrating a Flutter client, the most important improvement would be staff authentication and authorization for all destructive and administrative API routes. The current activity intentionally defers FR-21, so the API must remain local and use fictional data until staff actions are protected. Another possible future enhancement is batching queue positions rather than querying the window function once for each listed ticket.',
    '',
    '## 10. AI tools and outside sources declaration', '',
    'I used **ChatGPT (OpenAI)** as an AI programming assistant during Week 6 to plan the workflow, adapt and draft Python/Flask code, propose SQL queries and migration steps, generate API verification scripts and a Postman v2.1 collection, diagnose errors, and draft documentation/report text. I executed the commands locally, reviewed the implementation and evidence, captured actual PostgreSQL and Postman outputs, and verified the tests. I remain responsible for understanding and accurately presenting the submitted work.',
    '',
    'External technical references used included the course-provided `hw6_queue_app_api.md` assignment and the project’s own Week 3 and Week 4 requirements, personas and prior implementation. No external test results were substituted for local measurements.',
    '',
    '---', '',
    '### Final verification notes', '',
    '- FR-21 staff authentication remains **Later**; the app and API are not production-ready.',
    '- Two isolated temporary databases (`registrarqueue_benchmark`, `registrarqueue_rebuild`) were left untouched after completing and documenting their tests.',
    '- Seven-minute rehearsal record belongs in [demo-plan.md](demo-plan.md).',
    '',
])
report = DOC / 'report.md'
report.write_text('\n'.join(parts), encoding='utf-8')
print(f'Created {report} ({len(parts)} sections/blocks)')

# 5. Preserve existing demo plan; do not overwrite work.
demo = DOC / 'demo-plan.md'
if not demo.exists():
    demo.write_text('''# RegistrarQueue Week 6 — 7-minute demonstration plan

| Time | Component | Evidence |
| --- | --- | --- |
| 0–1 minute | Problem | Students and alumni requesting registrar documents; Mrs. Reyes staff persona; MVP. |
| 1–3 minutes | User flow | Phone-width Join, My Place, staff Call next and Serve. |
| 3–4 minutes | Data | ERD, PostgreSQL ticket rows, daily/demand/persona Reports. |
| 4–6 minutes | API | Run Postman collection (95 passing assertions), show expected 422 and 409. |
| 6–7 minutes | Code | Explain query ordering, FOR UPDATE SKIP LOCKED and short transactions in call_next_ticket. |

## Failure plan

Start Docker, Postgres and Flask before the presentation. Keep the screenshots and Postman results locally available if the network or live service fails. Use fictional data only.

## Likely questions and prepared explanations

- **Data and deletion:** tickets reference users and academic documents through foreign keys. Referenced document deletion is restricted; completed-ticket history is preserved.
- **JOIN:** the staff query joins tickets to users and services using foreign keys; SELECT count measured as eight to two on the unfiltered dashboard.
- **Index:** the waiting partial composite index was chosen by PostgreSQL after the migration (0.130 ms to 0.107 ms in one measurement).
- **Concurrency:** two-terminal FOR UPDATE blocked the second terminal; SKIP LOCKED returned a distinct ticket. A partial unique index prevents duplicate active tickets for a document.
- **HTTP statuses:** 201 created, 204 deleted, 400 malformed input, 404 missing, 405 wrong method, 409 conflict, 422 invalid fields, 500 unexpected failure.
- **PATCH vs PUT:** PATCH changes a subset of a ticket or service; PUT generally replaces a full resource.
- **Validation:** server-side rules and database constraints reject invalid requests even if the browser is bypassed.
- **Process:** issue #6, branch feature/week6-api, PR #7, review and tagged submission.

## Final demonstration extension (December 16, 2026)

Add two to three minutes for the Flutter client and incorporate feedback from the initial presentation.

## Rehearsal record

**Status:** Not yet completed (update only after actual timed rehearsal).
**Actual time:** Pending.
**Changes after rehearsal:** Pending.
''', encoding='utf-8')
    print('Created demo-plan.md (rehearsal not yet claimed)')
else:
    print('Existing demo-plan.md preserved')

print('Done. REVIEW generated report, fill section/student ID if necessary, run verification, then commit.')
