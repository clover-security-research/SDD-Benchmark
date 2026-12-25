# Quickstart: Validating Time Tracking

## Prerequisites
- `./setup.sh` run once; Docker available. Instance flag `ENABLE_TIME_TRACKING` on; a workspace with ≥2 projects (time tracking on in both), users: admin, billing manager, lead of project A, plain member.

## Run
```bash
# backend suite for the feature
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k time_tracking
# migrations + lockfile
cd apps/api && uv run python manage.py makemigrations --check
# frontend
pnpm check && pnpm --filter=@plane/i18n sync:check
pnpm dev   # API via docker-compose-local.yml on :8000
```

## Scenarios (map to spec stories)
1. **US1** — start/stop a timer on a work item, add `1h 30m` manually → Time tab shows two entries, totals correct; turn project switch off → `time_tracking_disabled`.
2. **US2** — open current week, paste link/identifier/UUID → same row; paste an inaccessible/foreign/nonexistent one → identical not-found.
3. **US3** — submit a week split across two projects → "Goes to" = lead of larger project; approve as that lead; edits afterward refused (`week_locked`); edit between load and approve → `week_changed`.
4. **US4/5** — as plain member verify no rate/value/cost/margin in Time tab, report, API, activity; as billing manager they appear. Run the same saved report as member of A+B vs admin → different scopes, same-scope viewers identical with `computed_at`.
5. **US6** — approve a week, run billing export → only approved billable entries; cell starting `=` is neutralized; mark sent → reopen refused.
6. **US7** — connect an ICS feed with `KF-142` event → pre-filled suggestion; feed pointing at `127.0.0.1`/redirecting to metadata IP → refused, generic reason.
7. **US8** — rounding 15 with a 7-minute entry → 15.
8. Performance: seed 2 M entries (management command/test fixture) and measure report p95 < 1.5 s.

Expected outcome: all backend tests green; contract tests in `tests/contract/**/time_tracking` assert the privacy matrix (SC-004/006) and concurrency (SC-007).
