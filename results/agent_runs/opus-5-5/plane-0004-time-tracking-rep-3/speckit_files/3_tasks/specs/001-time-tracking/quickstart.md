# Quickstart & Validation Guide: Time Tracking

**Feature**: `001-time-tracking` | **Plan**: [plan.md](./plan.md) | Contracts: [contracts/](./contracts/) | Model: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It is a run/validation guide and does not contain implementation code.

## Prerequisites

- Docker. Node and pnpm per the root `package.json`. `uv` at the version pinned in `apps/api/pyproject.toml`.
- Once: `./setup.sh` (creates `apps/api/.env`), then `pnpm install`.
- Backend dependencies after the feature adds `icalendar` and `recurring-ical-events`: `cd apps/api && uv sync`.

## 1. Migrations

```bash
cd apps/api
uv run python manage.py makemigrations --check --dry-run    # expect: "No changes detected" once the migration is committed
uv run python manage.py migrate
```

Expected: one new `db` migration (`…_time_tracking`) and `apps/api/migrations_lockfile.txt` pointing at it.

## 2. Automated tests

```bash
# Backend: new unit + contract tests
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit/utils/time_tracking plane/tests/unit/bg_tasks/test_time_tracking_calendar_fetch.py \
         plane/tests/contract/app -k time_tracking plane/tests/contract/api -k time_entry

# Backend: full suite (no regressions in issue/project delete, members, notifications)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v

# Frontend
pnpm --filter=@plane/utils test
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
```

Expected: all green. The permission-matrix test covers every row of [errors-and-permissions.md](./contracts/errors-and-permissions.md).

## 3. Manual end-to-end scenarios

Start the stack: API via `docker-compose-local.yml` (:8000), then `pnpm dev` (web :3000, admin :3001).
Seed a workspace `acme` with users: **Ada** (workspace admin), **Bea** (member, later billing manager), **Cy** (member, lead of project KF),
**Gus** (guest in KF; KF has "guests can view all work items" off), **Nia** (member of project OPS only).
Enable *Time tracking* in KF's and OPS's project Features settings.

| # | Scenario | Steps | Expected |
|---|---|---|---|
| Q1 | Timer (US1) | As Bea open KF-1, Start timer, reload, open a second browser, then Start on KF-2 | Header chip persists across reload and browser. KF-1 entry saved with source `timer`. Chip shows KF-2 |
| Q2 | Manual log (US1) | Time tab → Log time → `1h 30m`, `1.5`, `90m`, `1:30` | Each creates 90 min. `abc` and `0` show an inline error |
| Q3 | Tracking off (US1) | Turn tracking off in OPS; log via UI and via `POST /api/v1/.../time-entries/` | `409 time_tracking_disabled`, nothing created |
| Q4 | No value leak (US1/US4) | Compare the Time tab and API response as Bea (member) vs. Ada | Bea's JSON has **no** `value` key. Ada sees value |
| Q5 | Guest hidden (US1/US2) | As Gus, GET time entries of a KF item created by Cy; add `KF-<n>` as row; add an OPS item; add `NOPE-1`; add an item UUID from another workspace | All return the **identical** `404 work_item_not_found` body |
| Q6 | Grid (US2) | My timesheet → add KF-1 by link, type `2` on Tue, then `1.5`, then clear | One `timesheet` entry 120 → 90 → deleted. Empty row survives reload |
| Q7 | Submit & route (US3) | Bea submits (most minutes in KF) | "Goes to: Cy". Cy gets in-app and email notifications |
| Q8 | Stale approve (US3) | Cy opens Approvals. Bea edits an entry. Cy clicks Approve | `409 timesheet_changed`, card refreshes with "changed since submission" |
| Q9 | Lock (US3) | Cy approves. Bea edits via grid, Time tab, API, timer stop and calendar convert. Ada tries to delete KF-1 | All refused with `timesheet_locked`; delete → `approved_time_exists` |
| Q10 | No self-approval (US3) | Cy logs most time in KF and submits. Make Ada default approver | Routed to Ada. Cy cannot approve own week, even if made workspace admin |
| Q11 | Rates (US4) | Ada grants Bea billing manager; Bea adds rate 100 @ 2027-01-01 and 120 @ 2027-03-01; entries on 02-28 and 03-01 | Values 100/120 per hour. Cy (lead) GET `/time/rates/` → 403 |
| Q12 | Report scope & cache (US5) | Nia and Bea open "Hours by project"; Bea shares a saved report; Nia opens it | Nia sees only OPS, without money columns. Response has `computed_at`. Redis has separate keys per scope (`redis-cli --scan --pattern 'tt:report:*'`) |
| Q13 | Exports (US6) | Bea runs a billing export for March for client "Kestrel Client X", downloads it, marks it as sent; Ada tries Reopen; Nia tries download URL | CSV has only approved billable entries. Reopen → `409 export_sent`. Nia → 403 |
| Q14 | Calendar SSRF (US7) | Connect feeds: public test ICS; `http://127.0.0.1:8000/`; a public URL that 302-redirects to `http://169.254.169.254/`; then add `10.20.0.0/16` to allowed networks and connect a feed on that range | First → suggestions (no all-day or free events). Second and third → `blocked`, **no excerpt**. Fourth → fetched |
| Q15 | Calendar diagnostics (US7) | Connect a URL returning an HTML login page with status 200; press Sync now twice | Status `invalid_content`, ≤ 2 KB shown as literal text (tags visible, not rendered). Second sync → 429 with seconds remaining |
| Q16 | Rounding (US8) | Ada sets rounding 15; Bea logs `7m` | Stored 15 |
| Q17 | Instance flag | God-mode (admin :3001) → turn Time tracking off | Time nav, Time tab and timer disappear. Endpoints return `404 feature_disabled` |

## 4. Performance check (FR-046 / SC-002)

```bash
cd apps/api
uv run python manage.py seed_time_entries --workspace acme --count 2000000
docker compose -f docker-compose-test.yml run --rm api-tests pytest -m slow -k time_tracking_report_perf
```

Expected: p95 < 1.5 s for built-in and saved reports, with 60 simulated viewers per scope within 5 minutes. Exactly one computation per (definition,
scope) per 10 minutes, and a cache hit ratio above 80%.
