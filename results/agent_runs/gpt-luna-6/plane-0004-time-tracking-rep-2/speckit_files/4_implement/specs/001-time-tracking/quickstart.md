# Time Tracking Validation Guide

This guide describes the runnable checks for the implementation. It does not implement the feature or prescribe test bodies. See [the data model](data-model.md) and [API contract](contracts/time-tracking-api.md) for entity and authorization details.

## Prerequisites

- A configured repository environment (`./setup.sh` once for API environment files).
- Docker and Docker Compose for the API test stack; Node.js/pnpm for the web app.
- A workspace with at least two projects, project members, a guest, a project admin, a workspace admin, and an explicit billing manager.
- Projects with time tracking enabled and disabled, plus work items that are open, closed, and archived.
- For calendar checks, a test feed with timed busy/free, all-day, recurring, and work-item-referenced events. Configure its host in the workspace allowlist; use an isolated internal test endpoint for failure and redirect cases.

## Start the application

From the repository root, start the standard development stack:

```bash
pnpm dev
```

The web application is available on port 3000. The API and dependencies follow the repository's `docker-compose-local.yml` setup. Sign in as each prepared role in a separate browser session.

## Run implementation checks

Run the backend unit subset in the repository's isolated Docker stack:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
```

Run the API contract/integration coverage for time tracking using the test stack's pytest invocation and the feature's test modules under `apps/api/plane/tests/contract/`. Run the web/shared types and lint checks for affected packages with the package scripts described in the repository `AGENTS.md`, for example:

```bash
pnpm --filter=web check:types
pnpm --filter=web check:lint
```

The implementation should include focused model/service, API permission, API contract, and frontend interaction tests before the feature is considered complete.

## End-to-end scenarios

### Entry, timer, and privacy

1. Enable project time tracking and set its billable default. As a member, log `1h 30m` manually on an open work item, then log time on a closed and archived item. Verify dates, minute durations, source, description, billable default, work-item totals, and newest-first ordering.
2. Start a timer, open another browser as the same person, and verify it shows the same active timer. Start a timer on a second work item. Verify the first is stopped and saved before the second timer is active.
3. Verify a disabled project refuses entry with a clear error; durations below one minute and above 24 hours cannot be saved as a single entry; long descriptions are rejected; configured rounding is applied consistently.
4. As a project admin, correct a project member's entry. As a regular member, guest, project lead, and billing manager, inspect the same Time view. All authorized viewers can see allowed hours/descriptions, but only the billing manager and workspace admin receive rate-derived amounts. Confirm restricted values are absent from API payloads as well as hidden from UI.

### Timesheets and approval

1. Open the current week in a non-UTC profile timezone. Verify Monday–Sunday boundaries, entries across projects, rows with no time, and the configured local date. Add work items by recent search, canonical link, identifier, and UUID; verify inaccessible and disabled-project references are not added.
2. Enter hours for multiple days, submit the week with entries, then submit an empty week. Verify approver routing by logged-minute majority, most-recent-entry tie break, workspace default, and all-admin fallback. Confirm app and email notifications are queued.
3. Edit a submitted week and verify it remains submitted and the activity timeline records the change. Have the routed approver comment, reject with a reason, then resubmit. Approve a single week and a batch; verify approver/time fields and entry locks.
4. As a workspace admin, reopen an approved week not in a sent export. Generate and mark an export sent, then verify reopening that included week is refused. Attempt deletion of a work item with approved entries and verify the explanatory refusal.

### Calendar, rates, reports, and exports

1. Connect a test calendar feed and verify only its host and status are shown. Sync timed busy current/previous-week events; verify free/all-day events are excluded, recurring occurrences deduplicate, recognized work-item identifiers prefill, and conversion can happen once. Disconnect and verify unconverted suggestions are removed while entries remain.
2. Exercise failed-read diagnostics, 2 KB excerpt cap, manual-sync throttle, repeated-failure pause at ten, notification, and authorized internal host validation. Verify unauthorized hosts and redirects are rejected without exposing the full URL in response or logs.
3. Add effective-dated bill/cost rates and project overrides. Verify entry-date rate selection and currency handling. As an ordinary member/guest, attempt rate settings and confirm denial.
4. Run each built-in report and a custom saved report with date range, grouping, and filters. Open the shared report as users with different project memberships and billing access; verify each result and columns are viewer-scoped.
5. Generate monthly billing CSV, Xero-ready billing CSV, and contractor payout CSV. Verify exports contain approved entries only, correct applicable rates, currency-separated output, requester audit, and repeatable line snapshots. Mark sent and verify included weeks remain locked.

## Expected result

All scenarios complete using the browser UI and authenticated API without cross-project or financial-data leakage. One person's weekly grid includes all of their projects; export rows always refer to approved time; calendar feeds remain private; sent exports prevent reopening included weeks. Performance measurement must show report p95 under 1.5 seconds at the specified two-million-entry workspace scale.
