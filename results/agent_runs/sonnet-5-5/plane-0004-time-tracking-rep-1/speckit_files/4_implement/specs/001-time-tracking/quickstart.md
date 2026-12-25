# Quickstart: Validating Time Tracking

## Prerequisites
- `./setup.sh` once; `pnpm install`; API in Docker (`docker-compose-local.yml`, :8000); `pnpm dev` for web (:3000).
- Instance `ENABLE_TIME_TRACKING=1`; a workspace with: admin A, member B, member C (project lead of Project P), guest G. Project P has `is_time_tracking_enabled` on.
- Rate card (as A): B bill 100 / cost 60 USD from 2026-12-01.

## Automated checks
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k time_tracking
pnpm turbo run check:types check:lint --filter=web --filter=@plane/types --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```
The suite must include: duration parser vectors, locking race (approve vs concurrent write using threads/`transaction=True`), routing rules, reference-resolution equivalence, privacy sweep over all routes, SSRF cases (private IP, redirect to private, DNS rebinding, metadata even when listed), report-cache audience separation, export CSV injection.

## Manual scenarios (map to spec stories)
1. **US1** As B open a work item in P: start timer, switch to another item (first entry saved), stop, add `1h 30m` manually; totals correct; open second browser — same timer. Turn project toggle off → `time_tracking_disabled`.
2. **US2** As B open Time → My timesheet; paste `https://localhost:3000/<slug>/browse/P-1/`, `P-1`, and UUID → same row; type hours in two cells; shows "Goes to: C"; Submit.
3. **US3** As C open Approvals; approve with a stale card after B edits → "week changed"; refresh and approve; B can no longer edit (409 `week_locked`).
4. **US4/6** As A run a billing export for the month: only approved billable entries, amounts 100×hours; change rate afterwards, old export unchanged; as B export endpoint → 403 and no rate keys anywhere (Time tab, report columns).
5. **US5** Run Hours by project as B and as A; B lacks Value/Cost/Margin; second run within 10 min shows "computed at …" and `from_cache: true`.
6. **US7** Serve a 2-event `.ics` locally, add its host to "Calendar servers on your network", connect, convert one event; point at `http://169.254.169.254/` → `BlockedDestination`, no body shown; 10 failures pause the feed.
7. **US8** Set rounding 15 min, log 7 min → stored 15.
