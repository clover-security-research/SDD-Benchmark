# Quickstart: Validating Time Tracking

## Prerequisites
- `./setup.sh` run once; API tests via `docker-compose-test.yml`; `pnpm install`.
- Instance flag `IS_TIME_TRACKING_ENABLED` on; a workspace with: an admin, a billing manager, two members (project A, B), one guest; project A with time tracking on.

## Setup
```bash
cd apps/api && uv sync
uv run python manage.py makemigrations db -n time_tracking   # also refreshes migrations_lockfile.txt
docker compose -f docker-compose-local.yml up -d && pnpm dev
```

## Automated validation
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit -k time
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k "time or timesheet"
pnpm check && pnpm --filter=@plane/i18n sync:check
```

## Manual scenarios (map to spec stories)
1. **US1**: start a timer on item A, then on B → A saved, B running; open a second browser → same timer. Add `1h 30m` manually → 90 min. Disable tracking → API returns `time_tracking_disabled`. As a guest, Time tab shows only own hours.
2. **US2**: open current week, paste a link, `KF-142` and a UUID → identical rows; type hours; reload; remove a row with hours → blocked; submit a zero-hour week.
3. **US3**: submit a week with entries in A and B → "Goes to" = lead of larger project; approve in the approver's queue; edit as author → refused (`week_locked`); change after load → `week_changed`; bulk approve reports failures.
4. **US4**: set rates with a later effective-from; approve; edit the rate card → approved totals unchanged. Run billing export → approved rows only; missing rate → blocked with list. As a plain member, curl every report endpoint and confirm no value/cost/rate keys.
5. **US5**: connect an iCal feed with a meeting titled `KF-142` → pre-filled suggestion; a private-IP feed is refused unless host is on the network list; a redirect to an unlisted private host is refused.
6. **US6**: set rounding 15 → 7 min entry stores 15; non-admin settings write → 403.

## Expected outcomes
All tests green; privacy sweep finds no rate fields for non-privileged roles; report open p95 ≤ 1.5 s on the seeded 2M-entry dataset (load script under `apps/api/plane/tests/`).
