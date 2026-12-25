# Quickstart: Validating Custom Dashboards

Proves the feature works end to end. Details are in the [data model](./data-model.md) and [contracts](./contracts/).

## Prerequisites

```bash
./setup.sh                                    # once; creates the .env files
docker compose -f docker-compose-local.yml up -d
pnpm install && pnpm dev                      # web:3000, admin:3001, space:3002, live:3100
```

- In `apps/api/.env`: `LIVE_BASE_URL` reachable **from the containers** (not `localhost`), and `LIVE_SERVER_SECRET_KEY` equal to the one in `apps/live/.env`.
- Worker and beat containers running, and SMTP pointed at a local mail catcher in the admin app.
- One workspace with:

| Person | Workspace role | Project A | Project B |
|---|---|---|---|
| Olga (owner) | Member | Member | Member |
| Ed (editor) | Member | Member | None |
| Vic (viewer) | Member | Member | None |
| Gus | Guest | Guest, "view all features" off | None |
| Ada | Admin | None | None |

Put work items in both projects, including some created by Gus, one titled `=HYPERLINK("http://x")`, and one with two labels and two assignees.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/unit/bg_tasks/test_url_security.py
pnpm turbo run test --filter=@plane/utils --filter=@plane/blocks --filter=live
pnpm check
pnpm --filter=@plane/i18n sync:check --ci
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run
```

Expected: all pass. The existing outbound-request tests must pass unmodified.

## Scenarios

### 1. Build and view safely (US1)

1. As Olga, create a dashboard with one widget of each Plane-data type over A and B. Share it with *Workspace*.
2. Open it as Olga, then **immediately** as Vic and Gus. Vic sees only A; Gus only their own items. Check figures, rows, drill-in and CSV.
3. As Vic, change the date range. Olga's view is unchanged after reload.
4. Remove Vic from A and reload: "No data you can view", with no project name.
5. Add widgets up to 24. The 25th is refused.
6. Give two viewers different profile timezones. Date charts match.

### 2. Share and co-edit (US2)

1. Set the dashboard to private. For Vic, its address and a random id return the same response.
2. As Ed: B is not in the project picker, and a direct request naming B is refused. The widget over B can be moved and retitled, but its settings are not in the response.
3. As Ed, send `owner`, `access` and `filters` in `PATCH`. All are refused.
4. As Ada: the dashboard is listed for administration without widgets.
5. Edit one widget in two tabs. The second save reports a conflict.

### 3. Digests (US3)

1. As Olga, add Vic and an external address, confirm, and choose *Send now*. Two separate emails arrive with images, figures and CSV, identical apart from the unsubscribe link.
2. Fetch the unsubscribe link with `curl`: still subscribed. Press the button, re-add the address, send again: not delivered.
3. As Ed, try to change or send it: refused, naming the owner as the person to ask.
4. Stop the mail catcher during a send, then restart it. No address receives two copies.
5. Remove Olga from the workspace. Nothing is sent at the next run, and Ada gets one email.

### 4. Publish and embed (US4)

1. Turn on public access. Open the link and an HTML page with the embed in a private window.
2. Inspect all network responses: only the [listed fields](./contracts/public-api.md#bundle-complete-list-of-fields), and no request for the current user or instance.
3. The public page refuses to load in an iframe; the embed loads.
4. Turn public access off: both fail on the next load. Turn it on: old link and embed still fail. Rotate: the same.
5. Search the API logs for the token: not found.

### 5. External metrics (US5)

Run a small test server that echoes headers, redirects and serves JSON. Permit its range in the admin app and add it under workspace dashboard settings.

1. Test with a token: the echoed token is masked. Save and reopen: only "value stored" is shown.
2. Change the path: works without re-entry. Change the port: the token is required again.
3. Redirect to another port: the second server receives no token, also when it redirects back.
4. Try `127.0.0.1`, `169.254.169.254`, `[::ffff:127.0.0.1]` and a name resolving to loopback, directly and by redirect. The target receives no connection. The admin app refuses `127.0.0.0/8` as a permitted range; setting it directly in the database changes nothing.
5. Make the source fail. Viewers see the last value with a warning; only Olga and Ed can read the error.
6. Serve one byte per second: the attempt ends after 10 seconds.

### 6. Present, duplicate, export (US6)

1. Leave presentation mode open for 6 minutes: figures refresh.
2. Duplicate as Vic: private copy, A only, external widget asks for address and token. As Ed: only the token. As Olga: nothing missing.
3. Open the CSV in a spreadsheet: the `=HYPERLINK` title is text.

### 7. Switches

Turn off, in turn, the workspace feature, public dashboards (workspace and instance) and external metrics. Each stops at once and nothing is deleted.

## Load checks

Run against a production-like stack with a read replica. These are release gates.

| Check | Target |
|---|---|
| 300 people open one 12-widget dashboard within a minute, 5 different access scopes | p95 under 800 ms (SC-002) |
| Share of results served from storage in that run, refresher on | At least 90% (SC-003) |
| Embed bundle, warm | p95 under 100 ms at the API, figures shown under 300 ms (SC-004) |
| 20,000 active dashboards, one refresh | Under 5 minutes (SC-005) |
| 1,000 digests due in the same minute | 99% sent within 2 minutes, no duplicates (SC-006) |

Record hardware, worker count and number of scopes with the results.

How to run them: `apps/api/plane/db/management/commands/seed_dashboard_load.py` creates the data, and `apps/api/tests/load/dashboards.py` runs one check at a time. The commands are at the top of the script.

### Trial run, 2026-12-25 (does not count as the release gate)

Development machine shared with other work: 192 cores with a load average of 300 to 1,000 during the run, one PostgreSQL without a replica, 6 API processes, 6 worker processes, 5 access scopes, 5,000 work items per project.

| Check | Result | Target met |
|---|---|---|
| 300 people in one minute | Median 203 ms, p95 916 ms | No |
| Served from storage | 100% | Yes |
| Embed bundle, 300 requests in one minute | Median 101 ms, p95 461 ms | No |
| 20,000 active dashboards | About 9,200 refreshed after 4 min 20 s, then stopped | No |
| 1,000 digests in the same minute | 100% within 2 minutes, 1,000 messages in the mail catcher | Yes |

- The database needed under 1 ms to run the embed's largest query, so its time was mostly waiting for the processor. Whether the two response times meet their targets has to be measured on a stack that is not overloaded.
- A refresh took about 140 ms per dashboard and process, mostly in the database. At that speed 20,000 dashboards need at least 10 worker processes for this work alone; plan more, and use `DASHBOARD_TASK_QUEUE` to keep them apart from other tasks. Batches that wait longer than 280 seconds are dropped, as the next refresh takes over.
- The time until an embed's figures are painted (300 ms) was not measured.
