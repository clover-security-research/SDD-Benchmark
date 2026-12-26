# Quickstart: Checking Time Tracking End to End

Contracts: [app-api](./contracts/app-api.md) · [access and locking](./contracts/access-and-locking.md) · [calendar](./contracts/calendar-fetch.md) · [files](./contracts/export-files.md) · [data model](./data-model.md)

## Setup

```bash
./setup.sh                                          # once; writes the .env files
docker compose -f docker-compose-local.yml up -d    # API on :8000, worker, beat, database
pnpm install && pnpm dev                            # web :3000, admin :3001
```

New libraries, if not yet in the image: `cd apps/api && uv sync` (inside containers `uv sync --inexact`).

**People**: Ada (workspace admin), Ben (billing manager, member), Lea (lead of project KF), Mia (member of KF and OPS), Cleo (contractor; admin and lead of project CL), Gus (guest in KF, "guests can view everything" off).

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v

pnpm --filter=@plane/utils test
pnpm check
pnpm --filter=@plane/i18n check:sync
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run
```

Expected: everything passes, and the full suite shows no change in existing deletion, member and project tests.

## Scenarios

**1. Log time (Story 1)** — As Lea turn on tracking for KF. As Mia run a timer on KF-1, stop, save; then log `1h 30m`, `1.5` and `90m`. *Expect* three 90-minute entries and one timer entry. Start a timer on KF-2 while one runs on KF-1: KF-1 is saved. As Gus open KF-1's Time tab by URL: not available, exactly as for a made-up ID. In the network panel Mia's response has no `value` key; Ben's does, if he is a member of KF.

**2. Timesheet (Story 2)** — As Mia add rows by link, identifier and UUID. Paste a reference to an item in CL and a random UUID: same answer. With a 30-minute timer entry in a cell, type `2`: total 2 h, timer entry unchanged. Type `0.25`: refused, with a link to the entry.

**3. Approve (Story 3)** — As Mia submit; "Goes to: Lea". Open the week as Lea; as Mia change an entry; as Lea click Approve: refused, and the change is shown. Approve again: locked. Then try to edit through the Time tab, grid, timer save, CSV import and public API: `week_locked` each time. As Ada try to approve Ada's own week: refused. As Cleo submit a week mostly in CL: it does not go to Cleo.

**4. Protect approved time** — Delete KF-1 singly, in bulk, by public API, by deleting its parent, and by deleting KF. *Expect* `approved_time_exists` each time, with nothing deleted. An item with unapproved time only: a warning, then deletion.

**5. Rates (Story 4)** — As Ada make Ben a billing manager. As Ben set 80 from 1 January and 90 from 1 March, and an override for KF. *Expect* February entries at 80 and March at 90, with the override in KF. As Lea call `GET /rates/`: 403. Remove Ben from the workspace and invite him again: he is no longer a billing manager.

**6. Reports (Story 5)** — As Ada open a saved report on all projects, then straight away as Lea. *Expect* only KF, no money keys, and the "limited" note. Remove Mia from OPS and open it as Mia: OPS is gone at once.

**7. Exports (Story 6)** — Preview and create a billing export. *Expect* totals equal to the approved billable entries, and a list instead of a file when a rate is missing. Use a description of `=1+1`: it opens as text. Open the download link signed out, and as Lea: refused. Reopen a covered week, then mark as sent: refused. Make two exports of the same month and mark both: the second is refused.

**8. Calendar (Story 7)** — Connect a test calendar with "KF-142 workshop". *Expect* a pre-filled suggestion; convert it. Then try `http://127.0.0.1/`, `http://169.254.169.254/`, a public name that resolves to `10.0.0.5`, and a public address redirecting to an internal one. *Expect* only "This address can't be used", and no connection in the test server's log. Add the internal host in the admin app: the calendar works, and after a failure only status and cause are shown. Search the API and worker logs for the calendar's secret token: no matches.

**9. Performance (SC-005)** — Load 2 million entries, 200 projects and 60 people with different access (`plane/tests/performance/seed_time_entries.py`, development only). Open the same 90-day report as all 60 within five minutes. *Expect* 95% under 1.5 s. If not, follow research D14.

**10. Switch off** — Turn time tracking off in the admin app. *Expect* `feature_disabled` on every time route including the public API, no **Time** in the sidebar, no calendar reads, and approved time still protected from deletion. Turn it on: all data is there.

**11. Keyboard and screen reader (FR-076)** — Fill in, submit and approve a week without a mouse; check with VoiceOver or NVDA that cell names and timer state are announced.
