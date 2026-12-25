# Quickstart: Validating Time Tracking

Contracts: [app API](./contracts/app-api.md), [public API](./contracts/public-api.openapi.yaml), [access](./contracts/access-matrix.md), [files](./contracts/files.md), [events](./contracts/events.md). Model: [data-model.md](./data-model.md).

## Setup

```bash
./setup.sh                                                      # once; creates .env files
pnpm install
docker compose -f docker-compose-local.yml up -d --build        # API on :8000, worker, beat, database
pnpm dev                                                        # web :3000, admin :3001
```

The migrator applies `0126_time_tracking`. On an instance configured before this feature, also run `python manage.py configure_instance` in the API container so the new instance keys exist.

Create a workspace with: **Ada** (workspace admin), **Bill** (member, billing manager), **Lea** (member, lead of project WEB), **Max** (member of WEB and APP), **Gus** (guest in WEB), **Pia** (project admin of WEB). Turn time tracking on for WEB and APP in Project settings → Features.

## Automated checks

```bash
# API
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k "time_tracking"
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests   # full suite
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run && cd ../..

# Web
pnpm turbo run test --filter=@plane/utils
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. Must be covered by automated tests, not by hand:

| Area | Proof |
|---|---|
| Access (SC-006) | Every cell of the access matrix, through app and public API; recursive search for money keys and sentinel amounts |
| Edit/approve race (SC-008) | Threads with real transactions (`transaction=True`): concurrent edit and approve never leaves an unreviewed change in an approved week |
| Sent once (SC-009) | Two overlapping exports marked sent concurrently: one succeeds |
| Reopen/sent race | Never both |
| Calendar targets (SC-010) | Direct, redirected, IPv6-embedded, and DNS-changing addresses; assert no socket is opened to a blocked address |
| Deletion | All seven routes, with approved time on the item **and on a sub-work-item** |

## Scenarios by hand

**1. Log time (US1).** As Max, open WEB-1 → Time. Log `1h 30m`, `1.5`, `90m`: three 90-minute entries. Log `90` and `1:30`: refused with an explanation. Start a timer on WEB-1, then on WEB-2: the first is saved. Open a second browser: the timer shows there; stop it in both: one entry. As Lea there is no value on screen or in the network response; as Bill there is.

**2. Hidden items (US1, US2).** As Gus, with guest access restricted, paste the link of a WEB item created by Max, then a made-up identifier into Add row. The two responses are identical.

**3. Timesheet (US2).** As Max, with a 1-hour timer entry on Monday, type `3h` in that cell: total 3 h with a 2 h timesheet entry. Type `30m`: refused, pointing to the timer entry. Import the same CSV twice: the second run creates nothing.

**4. Approval (US3).** Max submits; the page says "Goes to: Lea", who gets a notification and an email. Lea opens the week. Max edits an entry. Lea clicks Approve: refused, and the updated week is shown. Approve again: locked. Every edit route now answers `timesheet_approved`.

**5. No self-approval (US3).** Lea submits her own WEB week: it goes to the default approver or admins, and she cannot approve it. Repeat with Ada as author.

**6. Rates (US4).** As Bill, set Max's rates from the 1st and new ones from the 15th: entries use the rate of their date. Bill cannot change his own. Ada removes Bill's role: his next request is refused.

**7. Reports (US5).** Bill opens a saved report, then Lea opens the same link: only her projects, no money, same "as of" time, with a "limited" note. Remove Lea from a project and reload at once: it is gone.

**8. Exports (US6).** Run billing and payout exports for a month with approved and unapproved time, EUR and GBP rates, and one person without a rate. Check against [files.md](./contracts/files.md). Mark one as sent: reopening an included week is refused, and a new export excludes and counts those entries. Follow the email link as Lea: not found.

**9. Calendar (US7).** Connect a public test calendar: this week's and last week's busy events appear. Convert one: one entry, without the event title unless chosen. Connect addresses that point or redirect to `127.0.0.1`, `169.254.169.254` and a private address: "address not allowed", nothing else. Allow an internal host as instance operator: it syncs, and a failure shows no response content. Confirm the address is absent from API and worker logs.

**10. Availability (US8).** Turn time tracking off in the admin app: screens disappear and endpoints answer 404. Turn it on again: data is intact.

## Performance (SC-005)

Seed 2 million entries, 200 projects and 60 people with differing access using the benchmark command added with this feature (`python manage.py seed_time_entries --entries 2000000`, refused unless `DEBUG`). Open one report as all 60 people within five minutes, plus each built-in report. Expected: 95% under 1.5 s, and one snapshot computation per report and period.
