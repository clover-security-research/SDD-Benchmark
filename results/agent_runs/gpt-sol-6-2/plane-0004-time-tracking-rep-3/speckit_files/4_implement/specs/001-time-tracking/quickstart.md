# Validate time tracking locally

Run these checks after implementing the plan. Use the repository-pinned Node, pnpm and uv versions, and Docker with Compose. Start from the repository root.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open the web app at localhost:3000. Use the existing instance admin to enable rollout. Set up two enabled projects with different leads, one disabled project, closed and archived items, a member, a project guest, a workspace admin and a billing manager. Mark one member as an hourly contractor. Configure distinct cost and bill rates, including a dated project override and a second currency. See the [interfaces](contracts/interfaces.md) and [data model](data-model.md) for fields and expected transitions.

| Scenario | Expected outcome |
|---|---|
| Record time as the guest on a closed item. Open a second browser session with the same account and switch timers across workspaces. Exercise a failed switch and retry. | Both sessions converge on the new timer after a successful switch. The prior entry is saved once. Validation failure preserves elapsed time. Disabled project writes return the same distinct error through UI and token API. |
| Add zero-hour rows by link, identifier and UUID. Edit a cell that already contains manual time. Preview a mixed-validity CSV, then fix it and apply. | Empty rows persist. Manual time remains additive. Invalid preview exposes row positions without disclosing inaccessible work-item data. Apply is atomic. |
| Submit a zero-hour week and a cross-project week. Edit the latter during review and try to approve using the old revision. Reject, resubmit and bulk approve. Attempt an entry move and issue deletion involving approved time. | Fallback and largest-project routing are correct. Stale approval fails. Rejection restores draft. Approval locks all channels and bulk returns individual outcomes. |
| Open a saved report as finance and as a project guest in both orders. Revoke project membership and reopen the link. | Rows and amounts follow current permissions on every request, including with warm cached results. |
| Generate billing and payout CSVs, compare dated rates and currencies, and try to mark a superseded export sent. Generate another export, mark it sent and try to reopen an included week. | Entry sets and amounts reconcile. Missing required rates block generation. Reopening supersedes unsent exports. Sent exports prevent reopening. |
| Connect an operator-authorized test ICS feed with recurring, busy, free and all-day events. Sync and convert one occurrence twice, then disconnect. Simulate failure and recovery. | Only eligible timed busy occurrences show. Conversion creates one entry. Disconnect preserves worklogs. Sync errors preserve last success, expose safe status and pause and recover as specified. |

Run the backend tests and frontend checks.

```sh
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Include PostgreSQL concurrency tests for timer replacement and retry, approval against edits and imports, item deletion, calendar conversion and export generation/mark-sent against reopen. Exercise date normalization across a year boundary and DST, and test calendar limits through controlled fixtures.

Repeat acceptance on equivalent Cloud and self-managed configurations. Record the spec's entry interaction and usability targets, measure submit-to-approve turnaround, and test reports with a representative two-million-entry dataset and up to 60 concurrent authorized viewers. Record warm and cold p95, cache reuse, and row/column authorization assertions. Reconcile sample exports line by line.

## Deployment configuration

The instance admin can enable Time from the workspace management screen. `ENABLE_TIME_TRACKING` supplies the default before an instance setting exists. A deployment can set `TIME_TRACKING_ENTITLED=0` to disable access even when rollout is enabled.

Calendar sync runs in Celery. Set `TIME_CALENDAR_PRIVATE_DESTINATIONS` on the worker to a comma-separated list of approved host and port pairs when a calendar service is reachable over an operator-managed private connection. Set `TIME_CALENDAR_PUBLIC_FETCH=0` to allow only those destinations. The workspace calendar setting controls whether members can connect feeds or request sync.

The Xero CSV uses the US customer-invoice template date format and imports as draft invoice lines. Account and tax fields can be completed in Xero. [Xero customer invoice import](https://central.xero.com/0/article/Import-customer-invoices-US)

Run the reproducible report profile against PostgreSQL and Redis with:

```sh
docker compose -f docker-compose-test.yml run --rm -e TIME_REPORT_PROFILE=1 api-tests \
  pytest -s plane/tests/integration/test_time_report_performance.py
```
