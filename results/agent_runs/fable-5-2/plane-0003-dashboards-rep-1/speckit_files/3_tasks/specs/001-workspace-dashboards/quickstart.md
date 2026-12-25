# Quickstart: Validating Workspace Dashboards

**Feature**: `001-workspace-dashboards` | Contracts: [app](./contracts/app-api.md), [public](./contracts/public-api.md), [instance](./contracts/instance-api.md) | [Data model](./data-model.md)

This guide is for checking that the feature works once it is implemented. It contains no implementation code.

## Prerequisites

- Docker, Node and pnpm as for normal Plane development; `./setup.sh` run once (creates `apps/api/.env`).
- uv at the version pinned in `apps/api/pyproject.toml`.

## Run it locally

```bash
pnpm install
docker compose -f docker-compose-local.yml up -d      # API on :8000, worker, beat, Postgres, Redis
pnpm dev                                              # web :3000, admin :3001, space :3002
```

The Celery **worker and beat** containers must be running: digests, external-metric refreshes and background preparation are all scheduled.

Migrations are applied by the API container on start. To apply by hand: `cd apps/api && uv run python manage.py migrate`.

## Seed data for the scenarios

Create in one workspace:

- Users: **Lena** (workspace member), **Tomasz** (member), **Ada** (workspace admin, on no dashboard), **Gil** (workspace guest).
- Projects: **A** (Lena, Tomasz, Gil as project guest with "guests view all" off), **B** (Lena only).
- A few work items in A and B with mixed state and priority; one created by Gil; one titled `=1+1`.

Turn the feature on: admin app (`:3001`) → Workspaces → the workspace → Dashboards → enable. Expected before enabling: the sidebar shows no Dashboards entry and `GET /api/workspaces/{slug}/dashboards/` returns `404`.

## Scenario checks

### 1. Build (User Story 1)

1. As Lena, open Dashboards → create "EMEA Ops". Expected: private, Lena is owner.
2. Add a bar chart (projects A+B, count, by state, priority high), a number and a table. Drag and resize; reload. Expected: same layout; bar values equal the work-item list with the same filter.
3. As Gil, call `POST …/dashboards/`. Expected: `403`; no create button in the UI.
4. Add widgets until 24, then one more. Expected: `409` with a clear message.

### 2. Per-viewer visibility (User Story 2)

1. Lena adds Tomasz as editor and sets sharing to Workspace.
2. Open the same dashboard as Lena, then immediately as Tomasz, then as Gil. Expected: Lena sees A+B totals; Tomasz sees A only; Gil sees only the item Gil created. Order of opening makes no difference.
3. As Tomasz, download CSV and click a bar. Expected: only project A items.
4. As Tomasz, edit the bar chart. Expected: the picker lists only A, shows "1 project you cannot open", and saving leaves B on the widget (Lena still sees A+B).
5. As Tomasz, `PATCH …/dashboards/{id}/` with `{"sharing": "private"}` and call `PUT …/sharing/`. Expected: `400` and `403`; nothing changes.
6. As Gil, inspect the dashboard response. Expected: no project names or ids, no external address.
7. As Ada (not on the dashboard, sharing set back to Private), open it. Expected: name, owner, sharing and public state only.
8. Remove Tomasz; Tomasz reloads. Expected: `404`.

### 3. Present, download, duplicate (User Story 3)

1. Start presentation mode; leave it for more than 5 minutes; remove the presenter's access meanwhile. Expected: full screen, refreshes, then "no longer available".
2. Download CSV containing the `=1+1` item and open it in a spreadsheet. Expected: shown as text.
3. As Tomasz (viewer on a dashboard with A+B and an external widget with a secret), duplicate. Expected: private copy owned by Tomasz, widgets with A only, external widget marked "needs credentials", no editors/viewers/digests/public link.
4. As Gil, `POST …/duplicate/`. Expected: `403`.

### 4. External metric (User Story 4)

Start a throwaway JSON endpoint on a public address you control (or use the test suite, which stubs name resolution).

1. Configure address, header `Authorization`, path `data.on_time_pct`, 5 minutes; *Test connection*. Expected: status and at most 4 KB of body.
2. Save, reopen the editor and inspect the network response. Expected: header value shown only as "saved".
3. Change only the path and save. Expected: no need to re-enter the secret.
4. Change the address to another host and save. Expected: secret cleared.
5. Try `http://127.0.0.1/`, `http://169.254.169.254/latest/meta-data/`, `http://10.0.0.5/`, a public hostname that resolves to a private address, and a public address that redirects to each of these. Expected: every one refused, no response content shown.
6. Stop the endpoint and wait one interval. Expected: last good value with a warning; Lena/Tomasz see status and excerpt, a viewer sees only the warning.
7. Self-managed only: in the admin app allow internal sources for `10.20.0.0/16`; as workspace admin list `10.20.4.0/24`. Expected: a source in that range now fetches; `10.30.0.1` is still refused; listing `127.0.0.0/8` or `169.254.0.0/16` is rejected.

### 5. Digest (User Story 5)

Local email: point SMTP settings at a local catcher (for example MailHog) in the admin app → Email.

1. As Tomasz, create a weekly digest with one member recipient and one external address; confirm the recipient notice. Click *Send now*. Expected: two emails with identical content (images, inline numbers, CSV per table widget), each with its own unsubscribe link. Content covers project A only (Tomasz cannot open B).
2. Use one unsubscribe link, *Send now* again, then remove and re-add that address and send again. Expected: that recipient receives nothing either time; the other still does.
3. Remove Tomasz as editor. Expected at the next due time: nothing sent; digest shows as paused with the reason for Lena and Ada. Lena resumes it and becomes responsible.
4. Click *Send now* four times within an hour. Expected: the fourth is refused (`429`).
5. Set the schedule two minutes ahead. Expected: delivered within 2 minutes of the scheduled time.

### 6. Public page and embed (User Story 6)

1. As Tomasz (editor), try to turn on public access. Expected: refused. As Lena, turn it on and copy the link and embed code.
2. Signed out (private window), open the link and a local HTML file containing the embed snippet. Expected: charts and totals; the table shows a row count only.
3. Save the two public responses and search them for a work-item title, an email address, a project name, the external address and the header name. Expected: none found.
4. Request `/api/public/dashboards/anchor/{anchor}/` with extra query parameters, and try the project public endpoints (`/api/public/anchor/{anchor}/issues/`) with the dashboard anchor. Expected: same payload regardless of parameters; `404` on project endpoints.
5. Click *Rotate link*. Expected: within 1 minute the old link and the old embed show "not available"; the new link works.
6. Turn public access off, then on. Expected: the earlier link and embed stay dead.
7. Delete a widget. Expected: it disappears from an already-open embed at the next refresh.

### 7. Administration (User Story 7)

1. Admin app → Dashboards: turn off public dashboards. Expected: the public link from scenario 6 is unavailable within 1 minute and public access cannot be turned on anywhere.
2. Turn off external metrics. Expected: no external widget can be added or tested; refreshes stop.
3. Workspace settings → Dashboards as Ada: set the digest sender name, disallow public dashboards. Expected: next digest shows the name; public pages in this workspace are unavailable.
4. Review activity as Ada. Expected: every sharing, member, ownership, public-access, embed-code and digest change above is listed with person and time, with no secret, embed code or unsubscribe link in any record.

## Automated checks

```bash
# Backend: full suite
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Backend: dashboards only
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard

# Migration lockfile matches the graph
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/db/test_migrations_lockfile.py

# Frontend
pnpm check
pnpm turbo run test --filter=@plane/blocks --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. The four security test sets named in [research.md](./research.md) R18 (visibility matrix, public payload scan, revocation, fetch destinations and secret non-disclosure) are the acceptance evidence for SC-007 to SC-010.

Teardown: `docker compose -f docker-compose-test.yml down -v`.
