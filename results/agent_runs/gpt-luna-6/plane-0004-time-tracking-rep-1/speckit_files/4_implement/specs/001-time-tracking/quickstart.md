# Quickstart: Time Tracking Validation

This guide describes manual end-to-end validation after implementation. It uses the proposed API shapes in [contracts/openapi.yaml](contracts/openapi.yaml); it is not an implementation or test suite.

## Prerequisites

- A local Plane checkout with dependencies installed.
- Docker and a configured local API environment. If this is a fresh checkout, run `./setup.sh` once.
- A workspace with a workspace administrator, a project administrator, one member/guest, one reviewer, and at least two accessible work items.
- A valid Plane session or API token for each role used below.
- For calendar checks, a reachable read-only ICS fixture. Use a public test feed or an administrator-approved calendar host.

Start the API dependencies and product clients using the repository's local development setup:

```bash
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

The API is available at `http://localhost:8000`; the web app is available at `http://localhost:3000`. Set local shell variables for requests:

```bash
export PLANE_API=http://localhost:8000/api
export WORKSPACE_SLUG=your-workspace
export PROJECT_ID=your-project-uuid
export WORK_ITEM_ID=your-work-item-uuid
export PLANE_TOKEN=your-plane-token
```

The web workflows are available at `/{workspace}/timesheets`, `/{workspace}/timesheets/approvals`, `/{workspace}/time-reports`, and `/{workspace}/time-exports`. Workspace administrators configure the workspace gate and rounding under `/{workspace}/settings/time-tracking`; project admins configure the project gate, client, and default billable flag under `/{workspace}/settings/projects/{projectId}/time-tracking`. Calendar connection is under `/{workspace}/settings/time-tracking/calendar`.

Use `Authorization: Bearer "$PLANE_TOKEN"` and `Content-Type: application/json` for the API examples. Substitute identifiers returned by your local workspace. Confirm the workspace feature gate and project gate are both enabled in their settings before recording time.

## 1. Record a timer and manual entry

Start and stop a timer from the same work item, then inspect the response and work item Time view:

```bash
curl -i -X POST "$PLANE_API/workspaces/$WORKSPACE_SLUG/time-tracking/timer/" \
  -H "Authorization: Bearer $PLANE_TOKEN" -H 'Content-Type: application/json' \
  -d '{"work_item_id":"'"$WORK_ITEM_ID"'","description":"Implementation review"}'

curl -i -X DELETE "$PLANE_API/workspaces/$WORKSPACE_SLUG/time-tracking/timer/" \
  -H "Authorization: Bearer $PLANE_TOKEN"
```

Create a manual entry, then read it back in the work item Time view:

```bash
curl -i -X POST "$PLANE_API/workspaces/$WORKSPACE_SLUG/time-entries/" \
  -H "Authorization: Bearer $PLANE_TOKEN" -H 'Content-Type: application/json' \
  -d '{"work_item":"'"$WORK_ITEM_ID"'","date":"2026-12-21","minutes":90,"description":"Pairing","billable":true}'
```

**Expected**: Timer start/stop persists one entry; the manual entry is visible newest-first with the correct duration, source, and billable flag. A second timer start saves the first timer before replacing it. Durations outside 1–1,440 minutes fail validation. A non-member cannot create time for another person. If either feature gate is disabled, creation fails with a clear explanation.

## 2. Save and submit a weekly timesheet

Open a week, add a work item by identifier or URL, enter minutes on at least two dates, reload the week, and submit it:

```bash
curl -i "$PLANE_API/workspaces/$WORKSPACE_SLUG/timesheets/2026-12-21/" \
  -H "Authorization: Bearer $PLANE_TOKEN"

curl -i -X POST "$PLANE_API/workspaces/$WORKSPACE_SLUG/timesheets/2026-12-21/rows/" \
  -H "Authorization: Bearer $PLANE_TOKEN" -H 'Content-Type: application/json' \
  -d '{"work_item":"'"$WORK_ITEM_ID"'"}'

curl -i -X PUT "$PLANE_API/workspaces/$WORKSPACE_SLUG/timesheets/2026-12-21/cells/" \
  -H "Authorization: Bearer $PLANE_TOKEN" -H 'Content-Type: application/json' \
  -d '{"work_item_id":"'"$WORK_ITEM_ID"'","date":"2026-12-21","minutes":60}'
```

Submit using the web app or `POST /workspaces/{slug}/timesheets/2026-12-21/`.

**Expected**: First access creates an empty week with Monday–Sunday columns. Rows remain after reload even with zero hours. Logged rows include all sources. The cell has one timesheet-source entry per work item/date. Submission routes to the highest-minutes project lead, breaks ties by latest entry, and falls back to the workspace default approver or administrator queue. The owner and approver can see the submitted state and notification.

## 3. Verify approval, rejection, and locking

As the assigned reviewer, reject the submitted week with a reason, then have the owner correct and resubmit it. Approve the resubmitted week. Attempt to edit/delete an entry as its owner and as a project administrator. As workspace administrator, reopen it before any sent export includes it.

**Expected**: Rejection requires a reason and returns the week to draft; the owner can edit while submitted and activity records the change. Approval stores reviewer/time and locks entries. Reopen returns the week to submitted. Once an export containing the week is marked sent, reopening is refused. Work item deletion with approved time is refused and identifies the associated time.

## 4. Check calendar suggestions

Connect a feed in calendar settings or with `PUT /workspaces/{slug}/time-tracking/calendar-feed/`. Include timed, all-day, free, recurring, and identifier-bearing events in the fixture. Refresh and review the week, convert one suggestion, then disconnect the feed.

**Expected**: Only timed busy events in the current/previous week appear; identifiers preselect accessible work items. Conversion produces a calendar-source entry and removes that suggestion from the unconverted list. Settings show only the host, last check, and bounded failure detail. Repeated failures pause after ten consecutive attempts and notify the owner. Disconnect clears the secret address and remaining unconverted suggestions. Validate redirects and private-address handling with a controlled local fixture; an internal host is accepted only when specifically approved by the workspace administrator.

## 5. Verify rates, reports, and exports

As a billing manager, configure member rates and an effective-dated project bill-rate override in two currencies. Create both approved and unapproved time across the effective-date boundary. Open the same report as a member and as a billing manager. Generate standard and Xero billing CSVs and a payout CSV; mark one export sent.

**Expected**: Member responses contain hours, billable hours, and approved hours without rate-derived values. Financial roles see values calculated from rates effective on each entry date. Viewer project permissions apply to report results. Different currencies remain separate. All exports exclude unapproved entries; billing excludes non-billable entries; payout uses contractor cost rates. The sent export records actor/time and blocks reopening of included weeks. The saved report link shares only its definition, with output recalculated for each viewer.

Workspace administrators designate billing managers and contractors in the workspace time-tracking settings. A member marked as a contractor is eligible for payout exports; billing manager permissions grant rate, financial report, and export access.

## 6. Validate integration access and report performance

Create and retrieve an integration entry through the same `/time-entries/` API using an authorized Plane credential and an idempotency identity (`external_source`, `external_id`). Repeat the request and confirm it does not duplicate the entry. Try an inaccessible work item and a non-enabled project as negative cases.

With a representative two-million-entry workspace dataset, exercise the built-in and saved-report filters/groupings and record p95 response time. Confirm query plans use the planned indexes, pagination bounds returned rows, and no query loads all matching entries into application memory. If p95 exceeds 1.5 seconds, evaluate the report-rollup fallback documented in [research.md](research.md).

The API repository includes `python manage.py benchmark_time_tracking_report --workspace <uuid> --from YYYY-MM-DD --to YYYY-MM-DD --group-by project` to measure p95 against a workspace containing at least two million entries. It reports whether the 1.5-second target was met and whether a rollup should be evaluated.

