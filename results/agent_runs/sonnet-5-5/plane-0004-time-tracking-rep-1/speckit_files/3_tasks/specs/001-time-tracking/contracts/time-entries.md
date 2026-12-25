# Contract: Time entries, timer, Time tab

| Method & path | Who | Purpose |
|---|---|---|
| `GET  /workspaces/<slug>/projects/<pid>/issues/<iid>/time-entries/` | anyone who can open the work item | Entries newest first + totals `{logged, estimate?, remaining?}` |
| `POST …/time-entries/` | member/guest (self); project admin (any project member via `user`) | Create |
| `PATCH/DELETE …/time-entries/<id>/` | owner or project admin; refused if week approved | Edit / delete |
| `POST /workspaces/<slug>/time-entries/<id>/move/` body `{issue}` | same as edit + access to target | Move to another work item |
| `GET  /workspaces/<slug>/timer/` | self | Running timer `{issue{id,identifier,title}, started_at, elapsed_seconds}` or `null` |
| `POST /workspaces/<slug>/timer/start/` body `{issue}` | self | Stops/saves any running timer, starts new |
| `POST /workspaces/<slug>/timer/stop/` body `{minutes?, description?, is_billable?}` | self | Saves entry (source `timer`); 409 `week_locked` leaves timer running |

**Create/edit body**: `{ "duration": "1h 30m" | 90 | "1.5", "date": "2026-12-21", "description": "", "is_billable": true, "user": "<uuid, admin only>" }`.
Validation: duration 1–1440 min after parsing and rounding; description ≤ 2000; date ≤ today+1; unparseable → `validation_error` with `field: "duration"`.

**Entry response**: `{id, issue, user{id,display_name,avatar_url}, date, minutes, description, is_billable, source, approval_status, created_at}`
**Rates (privileged only)**: `{value, currency, no_rate}`.

Public API adds the same list/create/patch/delete with identical rules, `source: "api"`, cursor pagination as other v1 endpoints, documented in the OpenAPI helpers under `plane/utils/openapi`.
