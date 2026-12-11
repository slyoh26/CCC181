# Week 6 progress

## Repository and environment

- [x] Week 4 is merged and tagged `week4`. Local and GitHub `main` both resolved to `3482a8e` during the audit.
- [x] Local branch `feature/week6-api` was created from `main`. The supplied `hw6_queue_app_api.md` was already untracked and has been preserved.
- [x] Docker reported `registrarqueue-db` healthy. Flask returned HTTP 200 for `/staff` on port 5066. `flask db current` reported `6e17ca5a586c (head)`.
- [x] [Issue #6](https://github.com/slyoh26/CCC181/issues/6) was created with `feature` and `Must`.
- [x] Issue #6 has milestone #1 (MVP).
- [x] The user confirmed Postman returned HTTP 200 from Postman Echo.
- [x] Restored the canonical requirements page from Week 3 and carried over FR-22 from the Week 4 schema.

## Checkpoint and evidence checklist

| Part | Verification and evidence required | Status |
| --- | --- | --- |
| 0 | Issue, milestone, branch, healthy database, current migration, live Flask, API client and test request | Verified |
| 1 | `plan.md` with questions and endpoints, actual requirement IDs, Mrs. Reyes's report, document-service resource, issue and requirements updates, commit | Verified in `d2bc27e` |
| 2 | Baseline SQL trace, one bound three-table queue query plus service filter/count query, stable IDs and matching rows, filter/action checks, dashboard screenshot, `queries.md`, commit | Verified in `0c0f341` with [dashboard screenshot](screenshots/dashboard-join.png) |
| 3 | Window position with service partitions and ID tiebreaker, waiting-only membership, live 3 of 3 to 2 of 2 within 10 seconds, both screenshots, SQL results, commit | HTML and JSON tested against PostgreSQL. Verified screenshots show ticket #21 at [3 of 3](screenshots/place-before.png) and [2 of 2](screenshots/place-after.png). Timing and automatic refresh confirmation and the commit are pending. |
| 4 | Manila daily summary, zero-ticket services and average wait, waiting-long badge, registrar report, screenshots, isolated five-ticket expected versus actual including 40.0%, SQL, commit | Pending |
| 5 | Shared per-service call-next with short transactions and `SKIP LOCKED`, two-session blocking and distinct IDs, actual terminal evidence, registrar race explanation, commit | Pending |
| 6 | 50 valid users and 200,000 tickets, ANALYZE, full before/after plans and times, three migrated indexes, after plan uses waiting index, approved reset and rebuild, commit | Pending |
| 7 | `/api/v1` Blueprint, explicit serializers, ISO timestamps, filters and bounded stable pagination, consistent JSON 400/404/405/500 and ordinary HTML errors, commit | Pending |
| 8 | Ticket POST/PATCH/DELETE, shared call-next, document-service list and write, server-side validation, verify 200/201 with Location/204/400/404/409/422, commit | Pending |
| 9 | Per-endpoint request/response docs from real runs, README link, repeatable Postman v2.1 success/error tests for every endpoint, recorded output and runner screenshot, commit | Pending |
| 10 | Timed demo plan and rehearsal, ten-section report with real evidence and declaration, requirements statuses, reviewed PR with screenshots, approved push/merge/tag, incognito link and MOLE confirmation | Pending |

## Rubric coverage

| Criterion | Points | Evidence source when verified |
| --- | ---: | --- |
| Queries and reports | 20 | Parts 2–4, query checks and screenshots |
| Transaction safety | 10 | Part 5, concurrency output |
| Indexes and performance | 10 | Part 6, migration and full plans |
| API endpoints | 20 | Parts 7–8, endpoint tests |
| Validation and error handling | 10 | Parts 7–9, status and error assertions |
| API documentation | 10 | Part 9, `docs/api.md` and README |
| Tests | 10 | Part 9, collection, test output, runner screenshot |
| GitHub workflow, report and demo plan | 10 | Parts 0–10, commits, merged PR, `week6` tag, rehearsal and submission |

## Decisions and open items

- Proposed staff report groups ticket outcomes by Manila join date, academic document service, and Student or Alumni. The current schema stores current status and has no timestamp for when served, left, or no-show was recorded. Requester type comes from the current user record.
- Proposed setting resource is academic document services from the existing `services` table. `active` controls availability for new tickets and is already migrated.
- Benchmark fixtures must provide Student or Alumni and valid call timestamps. Waiting and called rows must respect the unique active `(user_id, service_id)` index. Use a disposable development database and obtain approval before destructive cleanup.
- Implementation order follows the assignment checkpoints. Issue milestone and API-client verification are open. Student details, reflection, rehearsal, publication approval and submission confirmation belong to Part 10.
