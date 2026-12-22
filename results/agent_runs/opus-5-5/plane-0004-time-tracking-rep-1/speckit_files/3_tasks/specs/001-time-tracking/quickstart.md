# Quickstart: Validating Time Tracking

**Feature**: `001-time-tracking` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works end to end. Endpoint shapes are in [contracts/app-api.md](./contracts/app-api.md) and [contracts/public-api.md](./contracts/public-api.md). Entities are in [data-model.md](./data-model.md).

## Prerequisites

- Docker and Docker Compose, Node (per `.nvmrc`), pnpm, and uv at the version in `apps/api/pyproject.toml`.
- Run `./setup.sh` once (it generates `apps/api/.env`).
- Backend dependencies, including the new `icalendar` and `recurring-ical-events`: `cd apps/api && uv sync`.

## 1. Automated checks

```bash
# Migrations: lockfile must match the graph
cd apps/api && uv run python manage.py makemigrations --check --dry-run && cd ../..

# Backend unit + contract suites for the feature
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit/time_tracking plane/tests/contract/app -k "time_" plane/tests/contract/api/test_time_entries_api.py

# Performance check (2M entries, slow)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow -k time_report_perf

# Frontend
pnpm --filter=@plane/utils test        # duration + week helpers
pnpm --filter=@plane/services test
pnpm check                              # format, lint, types
pnpm --filter=@plane/i18n sync:check

docker compose -f docker-compose-test.yml down -v
```

**Expected**: everything passes. The role-matrix contract tests (`test_time_privacy_matrix_app.py`) are what prove SC-005 and SC-006. The approval race test (`test_time_approval_race_app.py`) proves SC-011.

## 2. Local run

```bash
docker compose -f docker-compose-local.yml up -d     # API :8000, worker, beat, redis, minio, postgres
pnpm dev                                             # web :3000, admin :3001
```

Seed a workspace `acme` with these users:

| User | Role |
|------|------|
| **admin** | workspace admin |
| **bill** | member + billing manager |
| **ana** | member, lead of project **KF** |
| **ben** | member, lead of project **QA** |
| **cara** | member of KF and QA |
| **gus** | guest on KF, `guest_view_all_features` off |
| **olga** | member of another workspace |

Turn on **Time tracking** for KF and QA (Project settings › Features), and set KF's client name to "Kestrel".

## 3. End-to-end scenarios

| # | Steps | Expected |
|---|-------|----------|
| S1 Log time (US1) | As cara, open KF-1 › start the timer, wait 2 min, stop | Stop form proposes 2 min (rounding 1). Saving shows the entry in the Time tab with source "timer" |
| S2 Timer switch | Start a timer on KF-1, then on QA-1 in another browser | KF-1 gets a saved entry; the header pill shows QA-1 in both browsers after focus or within 60 s |
| S3 Disabled project | Turn time tracking off on QA; `POST` an entry on QA-1 (app and public API) | `422 time_tracking_disabled` |
| S4 Money privacy | GET KF-1 time entries as cara, gus (on own item), bill, admin | `value`/`currency` keys appear **only** for bill and admin |
| S5 Timesheet rows (US2) | As cara, add rows by `KF-1`, by its browse URL, and by its UUID; type `2` then `1.5` then clear Tuesday | Rows show identifier/title/state/priority/project; one `timesheet` entry goes 120 → 90 → deleted; the timer entry is untouched |
| S6 Invisible ref | As gus, add a KF item created by cara; as olga, add `KF-1` | Both get `404 work_item_not_found` with a body identical to a random `ZZ-999` |
| S7 Routing + submit (US3) | cara logs 10 h on KF and 4 h on QA, then opens the timesheet | "Goes to: ana". Submit → ana has an in-app notification and an email (check the local mail catcher) |
| S8 Self-approval | ana logs mostly on KF and submits | Routed to the default approver, or to the admin pool if none; ana cannot approve it |
| S9 Stale approval | ana loads cara's card; cara edits an entry; ana approves | `409 timesheet_changed`; the card refreshes; approving again succeeds |
| S10 Lock | After approval, cara edits, deletes, stops a timer into the week, converts a suggestion, imports CSV, and uses the public API | All get `409 week_locked`. Deleting KF-1 gets `409 approved_time_exists` |
| S11 Reject/reopen | Reject without a reason, then with one; admin reopens an approved week; mark an export covering the week as sent, then reopen again | `400`, then draft + notification; reopen succeeds; after mark-sent, `409 week_in_sent_export` |
| S12 Rates (US4) | As bill, set cara at 100 EUR from the 1st and 120 from the 15th; KF override 150 | Report values: entries before the 15th at 100, after at 120, KF at 150. cara gets `403` on `/rates/` |
| S13 Reports (US5) | Open "Hours by project" as cara (KF+QA), ben (QA only), bill | ben sees only QA rows; money columns only for bill; two members with the same projects see the same `as_of` |
| S14 Exports (US6) | As bill, run a November billing export for "Kestrel" (plain and Xero), and a payout export; add an entry whose description is `=HYPERLINK(...)` | Only approved billable entries; the formula cell starts with `'`; payout is split by currency; cara gets `403` on list/download |
| S15 Calendar (US7) | Serve a fixture ICS (timed busy "KF-1 review", an all-day event, a "free" event, an old event) from a public test host; connect it; Sync now twice | One suggestion pre-filled with KF-1; the second Sync now returns `429` with `retry_after`; the panel shows the host only |
| S16 SSRF | Connect `http://127.0.0.1/`, `http://169.254.169.254/latest/meta-data`, a public host that 302-redirects to `http://10.0.0.5/`, and a listed private host | The first three show `blocked` and nothing is fetched (check the mock or the server logs). The listed host works only on self-managed with the instance flag on |
| S17 Feed error | Connect a URL returning `401` with an HTML login page | Status 401, and the first 2 KB shown as literal text (tags visible, not rendered) |
| S18 Settings (US8) | Rounding 15, then stop a 7-min timer; calendar off; instance flag off | Proposes 15; the calendar panel is hidden and no sync runs; `/time` and all endpoints return 404 |

## 4. Public API smoke

```bash
curl -H "X-API-Key: $KEY" \
  "http://localhost:8000/api/v1/workspaces/acme/projects/$KF/work-items/$ISSUE/time-entries/"
curl -X POST -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"date":"2026-12-08","minutes":45,"description":"api"}' \
  "http://localhost:8000/api/v1/workspaces/acme/projects/$KF/work-items/$ISSUE/time-entries/"
```

**Expected**: `201` with `"source": "api"`. The money keys are present only for an admin's or billing manager's key.
