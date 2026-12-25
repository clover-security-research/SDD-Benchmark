# Quickstart: validating Time Tracking

Checks that the feature works end to end. Endpoints are in [contracts/web-api.md](./contracts/web-api.md), entities in [data-model.md](./data-model.md).

## Setup

```bash
./setup.sh                                          # once: creates .env files
docker compose -f docker-compose-local.yml up -d    # API on :8000, worker, beat
pnpm install && pnpm dev                            # web on :3000, admin on :3001
```

Create one workspace with these people:

| Person | Workspace role | Notes |
|---|---|---|
| Ada | Admin | |
| Ben | Admin | Needed so that Ada's weeks have another approver |
| Lee | Member | Lead of project KF |
| Mia | Member | In KF; hourly contractor |
| Gus | Guest | In KF, with guest visibility restricted |
| Fin | Member | Billing manager; in no project |

Create projects KF (time tracking on, client "Acme") and SEC (without Lee).

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm turbo run test --filter=@plane/utils --filter=@plane/services --filter=@plane/blocks
pnpm check
pnpm --filter=@plane/i18n sync:check --ci
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check
```

All must pass.

## Scenarios

### 1. Log time (US1)
1. As Mia, start a timer on KF-1, then on KF-2. **Expect** one saved entry on KF-1 and a timer on KF-2, also in a second browser.
2. Enter `1h 30m`, `1.5` and `90m` on the Time tab. **Expect** three 90-minute entries.
3. As Gus, open the Time tab of an item he did not create. **Expect** the same refusal as opening the item.
4. As Lee, inspect the worklogs response. **Expect** no `value` key. As Ada, added to KF, **expect** `value` on billable entries.
5. Turn time tracking off and post an entry. **Expect** 400 `time_tracking_disabled`.

### 2. Fill in the week (US2)
1. Paste a link, an identifier and an ID for KF-1. **Expect** one row each time, no duplicates.
2. As Mia, paste `SEC-1`, `SEC-9999` and a random UUID. **Expect** three byte-identical 404 bodies.
3. With 30 timer minutes in a cell, type `2`. **Expect** a 90-minute `timesheet` entry beside it. Type `0.25`. **Expect** `cell_below_other_entries`.
4. Import a CSV with one bad line, twice. **Expect** the good lines created once; the second run reports `cell_already_filled`.

### 3. Approve (US3)
1. Submit Mia's week before Lee is confirmed. **Expect** all admins as approver, with the reason. Confirm Lee, reject and resubmit. **Expect** Lee.
2. Open the week as Lee, edit an entry as Mia, then approve as Lee. **Expect** `week_changed` listing the edit; approving the new version succeeds.
3. Try to add, edit, move or delete time in the approved week from the web, the timer, an import and the public API. **Expect** `week_locked` each time.
4. Delete KF-1, its parent, KF itself, and KF-1 by bulk delete and public API. **Expect** `approved_time_exists` each time.
5. Log Mia's time on a SEC item and submit. **Expect** it does not go to Lee.
6. As Ada, try to approve Ada's week. **Expect** `self_approval_not_allowed`.

### 4. Rates (US4)
1. Set a bill rate of 100 EUR, 120 EUR from 1 March, and a KF override of 150 EUR. **Expect** each to apply by date and project.
2. As Mia and Lee, request rates. **Expect** 404. As Fin, change Fin's rate. **Expect** 403.
3. Remove Fin's flag and repeat a request in Fin's open session. **Expect** 404.

### 5. Reports (US5)
1. Open a saved report as Ada, then the same link as Mia. **Expect** fewer projects, no `money`, `is_limited: true`.
2. Remove Mia from KF and reload within 10 minutes. **Expect** KF is gone.

### 6. Exports (US6)
1. Run both exports for a month with approved, submitted and draft weeks. **Expect** approved time only, with the left-out time stated, and one file per currency.
2. Change a rate, then mark as sent. **Expect** `export_outdated`. Regenerate and mark as sent. **Expect** success.
3. Reopen an included week. **Expect** `week_in_sent_export`. Run the export again. **Expect** the time reported as already sent.
4. Give an entry the description `=1+1`. **Expect** plain text in a spreadsheet.

### 7. Calendar (US7)
1. Connect a public feed with matched, unmatched, all-day and free events. **Expect** only timed, busy events.
2. Convert a match twice, quickly. **Expect** one entry with no title in its description.
3. Try `http://127.0.0.1/`, `http://169.254.169.254/`, a public URL redirecting to each, and a name that resolves differently on each lookup. **Expect** no connection, and `address_not_allowed`.
4. Disconnect. **Expect** no feed or unconverted suggestion rows in the database, including soft-deleted ones.
5. Search all container logs for the feed's secret path. **Expect** no match.

### 8. Public API (US8)
Repeat scenarios 1.3, 1.5 and 3.3 with an API key. **Expect** the same codes and no money fields.

## Concurrency

Automated with `@pytest.mark.django_db(transaction=True)` and threads: approve vs. edit; approve vs. item delete; two starts and two stops of a timer; first open vs. first entry of a week; daily limit; double conversion; two exports marked as sent; rate change vs. mark as sent; disconnect during a sync.

## Performance

```bash
cd apps/api && uv run python manage.py seed_time_tracking --entries 2000000
uv run python manage.py benchmark_time_reports --viewers 60 --runs 100
```

**Expect** 95% of report openings under 1.5 s, counting cold ones, with 60 simultaneous viewers of one report included. Record the figures in the pull request. If it fails, apply the rollup fallback in [research.md](./research.md#r10-reports).

## Accessibility and translation

Use the timer, grid and approval queue by keyboard only, then switch to German and Japanese. **Expect** every action reachable with visible focus and no English text or raw keys.
