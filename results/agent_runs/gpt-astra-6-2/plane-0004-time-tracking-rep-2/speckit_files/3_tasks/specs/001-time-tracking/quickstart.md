# Validate time tracking after implementation

## Start Plane

From the repository root, use the project's Node/pnpm versions, Docker Compose, local object storage, an email capture inbox and the configured Django encryption secret. Start the local stack, including database, cache, API, worker and Beat, then start the web client.

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
pnpm install --frozen-lockfile
pnpm dev
```

Open the web app on localhost:3000. Enable the instance feature and two projects A and B. Create an independent lead for A, workspace admin, billing manager, hourly contractor, client guest and member with access only to A. Give the contractor access to both. Give the guest access to a closed item with a time estimate of 120 minutes. Configure a private test calendar through an authorized deployment route. Use separate browser profiles for author and reviewer.

## Acceptance runs

| Run | Steps and expected observations |
|---|---|
| Work item and timer | As guest enter 1h 30m on the closed item. See 90 logged, 30 remaining. Check 1.5 and 90m separately. Switch timers across browsers and replay a stop. Exactly one completed interval and one consistent header state result. Disable project and check HTTP 400 time_tracking_disabled on write. |
| Weekly grid | Paste the same item link, identifier and UUID. Reopen week and see one empty row. Add a 30-minute timer entry and set the cell to 90 twice. Inspect entries for one 60-minute adjustment. Try 20 and check the explanation. Import the same inaccessible reference by CSV and v1 resolution and confirm neither returns metadata. |
| Review | Prepare eight hours in A and two in B. Confirm A's lead, submit and inspect both notification channels. Open review, correct Tuesday, approve from stale view and expect 409. Refresh and approve. Race approval with a cross-week move, calendar conversion, import and admin write using separate DB connections. Verify final reviewed revision, minutes and audit agree. Check zero-hour fallback, self-review exclusion, tie routing and 15 mixed bulk selections. Try deleting the underlying item via individual and bulk paths. |
| Calendar | Publish a fixture with recurring busy, changed, cancelled, free and all-day occurrences across a timezone transition. Sync twice respecting cooldown, verify local days and convert one busy instance twice. Disconnect and check retained time. Exercise capped reads, disallowed redirects, sanitized errors, pause after ten failures and recovery with a corrected address. Repeat with deployment-authorized Exchange on self-managed. |
| Reports | Open the same saved report as finance and A-only member in both orders. Inspect HTTP payloads and shared sidebar, revoke project access, repeat with a warm cache. Verify scope and monetary fields on work item, report and download. Compare presets, label groups, zero-hour utilization and multicurrency totals against source minutes. |
| Month end | Use approved contractor entries of 60 billable minutes and 30 non-billable minutes at cost 40 per hour. Billing at 100 per hour yields 100; payout yields 60. Add submitted time, a client guest, a second currency and a mid-month rate change. Verify selection and amounts per the file contract. Test missing-rate refusal, expired download and revoked finance role. Reopen after generation, reapprove and verify the old file cannot be sent. Generate anew, mark sent and verify reopen identifies the blocking export. Trial-import Xero CSV in a test organisation. |
| Performance and rollout | Seed two million dated entries across projects and run 60 concurrent leads against equivalent Monday definitions with cold then warm cache. Record navigation-to-render p50/p95, reuse ratio and aggregate equality; require p95 under 1.5 seconds and over 80% Monday reuse. Time guest/item, grid and matched-meeting beta trials separately (median under ten seconds each). Measure median approval turnaround under 24 hours. Run log-to-approval trials on Cloud beta and self-managed RC. |

## Automated checks

Run unit and contract tests in the isolated backend stack. Use repository checks for the client and translation keys. For race cases use transaction-enabled pytest tests, independent connections and synchronization barriers. Include DST/ISO-year boundaries, archival visibility, admin impersonation rules, retries, and role changes between export request and download.

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit plane/tests/contract
docker compose -f docker-compose-test.yml down -v
pnpm --filter=@plane/i18n sync:check
pnpm check
```

Compare responses with the [interface contracts](contracts/time-tracking.md) and reconcile approved and exported minutes against the [data model](data-model.md).
