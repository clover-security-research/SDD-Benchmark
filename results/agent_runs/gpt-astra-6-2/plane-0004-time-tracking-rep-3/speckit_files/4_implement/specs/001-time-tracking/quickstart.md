# Time tracking validation guide

Run these checks against an implementation of [the feature](spec.md). Use the [interface contract](contracts/interfaces.md) for request fields, the [CSV contract](contracts/csv.md) for imports and financial files and [data model](data-model.md) for persisted invariants.

## Start a local instance

Use a fresh development checkout with Docker Compose v2, Node 22.22 or later and Corepack. From the repository root, initialize the environment once. The setup script copies the example environment files, generates credentials and installs the pinned pnpm dependencies.

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
docker compose -f docker-compose-local.yml logs migrator
docker compose -f docker-compose-local.yml exec api python manage.py makemigrations --check --dry-run
pnpm dev
```

Confirm the migrator exits successfully, including on a copy of a pre-feature development database. Register the instance admin at `http://localhost:3001/god-mode/` and open `http://localhost:3000`. Configure a test mailbox or use Django's test outbox for email assertions. Keep the worker and beat services running for delivery and calendar checks.

## Set up actors and scope

Create workspace W and projects A and B with different leads. Enable tracking on both. Give A a client and a two-hour time estimate on an item the guest can open. Add a restricted project C and a disabled project D. Give the contributor guest access to the test items in A and B and set their timezone to America/New_York. Add an independent admin, a guest billing manager and an ordinary lead with access only to A. Use distinct browser profiles for these actors. Grant contractor status to the contributor. Start with one-minute rounding.

## Exercise the workflows

| Scenario | Actions and expected observations |
| --- | --- |
| Item logging | Close the estimated item. As the guest, enter `1h 30m`. Verify 90 minutes logged, 30 remaining, actor and billability. Repeat independently with `1.5` and `90m`. Record on an accessible archived item. Check entry creation, edit and deletion in item activity. Using v1, check the same permissions and bounds on duration and description. An authorized write to D returns 400 and `time_tracking_disabled`. |
| Timers and rounding | In two signed-in sessions for the same person, start A, let it accrue time and start B. Refresh both headers. Both show B and A contains one saved timer entry. Repeat across workspaces. Stop and adjust duration and billability before saving. Simulate a failed save and retry once. Verify the recovered session produces one recording. With six-minute rounding, nine minutes saves as twelve. Restore one-minute rounding for the grid. |
| Weekly grid | Open `/{workspace}/time/`. Add the same A item by link, identifier and UUID. Verify one row survives reopening with zero hours. Add a 30-minute timer entry on Tuesday and set the cell to 1.5 hours twice. Inspect entries for 30 timer minutes and 60 timesheet minutes. Set to 29 minutes and confirm refusal. Set to 30 and confirm the grid contribution disappears. Test empty-row removal separately. Search, paste, weekly CSV import and public resolution must withhold C's title and create no row. |
| Review | Prepare a fresh week with three hours on A and two on B. Preview and submit. A's lead receives in-app and email notices and sees the project breakdown. Edit a description after the lead opens the card. The old review revision fails approval, even though the total is unchanged. Batch it with an unchanged week and inspect both outcomes. Refresh, comment, reject with a reason, modify the dominant project and submit again. Verify rerouting, timed activity and successful approval. An empty week routes to the workspace fallback. A self-review with no independent fallback stays pending. |
| Atomic locks | Try editing, deleting, importing, saving a timer and converting a suggestion into an approved week. Attempt a date or person move with one side approved, including Sunday 2027-01-03 to Monday 2027-01-04 across the ISO year. Inspect both sheets and their entries after each failure. Item deletion identifies blocking approved time. Run the contract suite with separate database connections racing edit against approval and sent-export finalization against reopening. Each final state must satisfy the lock and provenance invariants. |
| Calendar | Attach a test published ICS feed with a recurring busy meeting naming A, a modified occurrence, an all-day event and a free event. Include events in the previous, current and next local weeks. Sync twice a minute apart. Only eligible busy occurrences appear once, with updated times. Convert one twice, then disconnect. Verify one worklog survives and outstanding chips disappear. A second user cannot read the address, suggestions or diagnostics. With a controlled feed/clock fixture, verify manual throttling, seven-day activity cutoff, 15-minute scheduling, redirect policy, byte/time limits, inert redacted diagnostics, ten-failure pause and one owner notification. |
| Reports | In a fresh month record two billable hours and one non-billable hour on A. Set dated USD cost 40 and project bill override 100. Finance sees USD 200 value, 120 cost and 80 margin. Add B hours, save and share the report with A's lead. Inspect the response as well as the screen. The lead gets only A hours and no monetary fields. Remove their A membership and repeat the identical warm request. Repeat after revoking a billing grant. Try project, person, client, label and ISO-week groupings, checking that multi-label hours count once in the grand total. |
| Month-end | Approve the three-hour example. Add submitted hours and a contractor paid in another currency. Generate billing, Xero and payout files. Trace each exported amount to its entry, dated rate and approval. A's billing carries two hours and USD 200, and its contractor payout carries three hours and USD 120. Inspect Xero import preview with a test organization and confirm the mapped columns and totals before importing. Verify separate currency payouts and exclusion of submitted work. A missing rate blocks its affected file, while an explicit zero produces a zero amount. Reopen before sending and verify regeneration is required. Reapprove, regenerate and mark sent. Reopening now identifies the blocking export. Follow the emailed download after revoking finance access and confirm denial. |

Repeat actor checks on an entitled Cloud workspace and self-managed with instance availability on. Switch off instance availability and confirm that even an enabled project cannot accept a new entry. Verify Cloud rollout also denies a workspace outside the entitled plan.

## Automated checks and release measurements

Run from the repository root. The test stack uses PostgreSQL, Valkey, RabbitMQ and MinIO. Pytest skips migrations by default, so the migrator check above exercises a separate path.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Use the feature's slow pytest scenarios for the following report acceptance run. Seed two million entries in one workspace across months, projects, people, rates and labels, with 60 lead accounts distributed across overlapping project scopes. Start from an empty report cache, issue concurrent Monday built-in and saved report requests as all 60 users, then repeat the same workload within the snapshot. Include narrow scopes and privilege changes. Record request count, eligible reuse hits, median and p95 latency for the full run and per report. Require p95 below 1.5 seconds and hits divided by **all Monday requests** above 80%. Compare equivalent scopes at the same snapshot, verify an entry edit appears within ten minutes, and confirm scope changes take effect on the next request.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow -k time_tracking
docker compose -f docker-compose-test.yml down -v
```

Name the planned performance scenario with `time_tracking` so the selector collects it. For beta, time each logging surface from first action to confirmed save and require a median below ten seconds per surface. Track submit-to-approve median below 24 hours. Reconcile telemetry for enabled and active logging projects, entries per active user, origin mix, rejections, reopenings, connected feeds, suggestion impressions and conversions, failures by status, and report latency and reuse against the seeded actions. Use only counts, durations and status categories in those measurements.

## Deployment settings used by this implementation

Self-managed installations default to enabled availability. The instance admin can change it in General settings. In this checkout, set `TIME_TRACKING_CLOUD=1` and supply the comma-separated workspace slugs in `TIME_TRACKING_ENTITLED_WORKSPACES` from the Cloud rollout configuration. An empty entitlement list disables new capture on Cloud.

Set `TIME_CALENDAR_NETWORKS` to a JSON object mapping a workspace slug to its permitted internal CIDR ranges. A workspace administrator can trust destinations only inside this deployment boundary. The default is an empty object. Published public calendars use the existing pinned HTTP client.

The weekly telemetry exporter collects counts and duration buckets across API and worker processes. It uses the instance's existing telemetry preference. Its time-tracking measurements contain no feed URLs, user names, item titles, entry descriptions or financial values.

## Release evidence

The local PostgreSQL upgrade started at db migration 0125 with an opted-in project, a guest membership and a point estimate. The migration preserved the opt-in, guest role and point value, and initialized the new finance flags to false. All five feature migrations through 0130 applied. Django's system check and migration drift check passed.

External acceptance remains open for T054. The checkout provides no entitled hosted Cloud environment, Xero demo organization or beta participant measurements. Local deployment-mode tests and manifest reconciliation exercise those code paths. They cannot establish the hosted role trial, Xero's import-preview result, median human save time or actual submission-to-approval turnaround.

The focused release run passed all 57 feature unit and contract cases. The same capture-to-close contract ran in self-managed and locally entitled Cloud configurations. It exercised manual entry, timer stop, weekly editing, matched calendar conversion, review, reporting and all three exports. Disabling availability then rejected capture while the entries remained readable. The concurrency tests also covered review against edits, transfers, import, timer stop and deletion, plus mark-sent against reopen.

All 56 pnpm check tasks and 15 production build tasks passed. All three timer client tests passed and locale parity reported 3,975 matching keys per locale.

The final Docker slow workload passed with 2,000,000 entries, 60 concurrent leads and 120 report opens. Overall median elapsed request time was 0.253 seconds, p95 was 0.662 seconds, and 114 of 120 requests reused an existing result. The saved report's p95 was 0.653 seconds, utilization's was 0.615 seconds and profitability's was 0.739 seconds. Removing a project grant changed the next result. A live entry written after projection appeared when the generation exceeded the ten-minute freshness bound.

The full non-slow Docker suite passed in two groups. Eight workers ran 1,750 cases, and the 18 deploy-board identity cases ran serially because their parameter IDs vary between collecting workers. The feature workload is the suite's separate slow case.
