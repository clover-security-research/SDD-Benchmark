# Quickstart: Validating Workspace Dashboards

**Feature**: `001-workspace-dashboards` | [spec.md](./spec.md) | [plan.md](./plan.md) | [data-model.md](./data-model.md) | [contracts/](./contracts/)

A run guide for proving the feature works end to end. It contains no implementation; endpoint and field details are in the contracts.

## Prerequisites

- Docker, Node with pnpm, and `uv` at the version required by `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates `apps/api/.env`).
- For email checks: point the instance's email settings at a local mail catcher (for example MailHog on `localhost:1025`).
- For external-metric checks: a small JSON endpoint on a **public** address that requires a header token, plus one address inside a private range (for example a container on `10.20.0.0/16`).

## Setup

```bash
pnpm install
docker compose -f docker-compose-local.yml up -d      # API on :8000, worker, beat, DB, Redis
pnpm dev                                              # web :3000, admin :3001, space :3002
```

1. In the admin app (`:3001`) open **Dashboards** and enable dashboards for the test workspace. Leave *public dashboards* and *external metric widgets* on and *internal sources* off.
2. Seed one workspace with: projects **A** and **B**; users **Olga** (workspace admin, in A and B), **Eryk** (member, in A only), **Mona** (member, in A and B), **Gus** (workspace guest, project guest in A where "guests view all work items" is off), **Ada** (workspace admin who is not on the dashboard and in neither project). Give A and B work items in several states, priorities and assignees, including one whose title starts with `=1+1`.

## Automated checks

```bash
# Backend: unit, then contract tests for the feature
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k dashboard
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k dashboard

# Migration and lockfile are consistent
cd apps/api && uv run python manage.py makemigrations --check --dry-run && cd -

# Frontend
pnpm turbo run test --filter=@plane/blocks --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
pnpm check
```

Expected: all pass; the contract suite contains one test per cell of the permission table in the spec (SC-012).

## Scenario 1 — Build and view (US1)

1. As Olga: **Dashboards → New dashboard**, add one Number, Bar (group by state, priority ≥ high, projects A and B), Line, Pie and Table widget; drag and resize; reload.
2. Expected: layout is unchanged after reload; bar counts match the filtered work-item lists of A and B; the table shows at most 50 rows.
3. Add widgets until 24, then one more → refused with the 24-widget message.
4. As Gus: no *New dashboard* control; `POST /api/workspaces/<slug>/dashboards/` → `403`.

## Scenario 2 — Sharing and per-person figures (US2)

1. Olga shares the dashboard with the **Workspace** and adds Eryk as editor.
2. Open it as Eryk and, seconds later, as Mona. Expected: Eryk's figures exclude B and nothing names B (inspect the network responses too); Mona's include B; reloading as Eryk still excludes B.
3. As Gus: counts, table rows and *Download CSV* contain only work items Gus created in A.
4. As Eryk: the project picker offers only A; a crafted request adding B is refused; saving the widget keeps B for Olga.
5. Set sharing to **Private**; as Mona request the dashboard, its data and a widget export by direct URL → all `404`, and it is gone from her list.
6. As Eryk try sharing, people, transfer, public access, delete → `403` each.
7. As Mona (viewer, sharing back on) change a filter → only her view changes; duplicate → she owns a private copy without people, digests or public access.
8. As Ada: **Dashboard administration** lists the private dashboard with its owner; she can manage people, transfer and delete, but opening it shows "not found".

## Scenario 3 — External metric (US3)

1. As Eryk add an External metric widget pointing at the public test endpoint with header `Authorization`, a value path, unit and 5-minute interval. *Test connection* shows status and body text (≤ 4 KB).
2. Save, reload, reopen the editor as Olga and as Eryk: the header field shows only "value set". Search every network response for the token → not found.
3. Change only the value path and save → still works without re-entering the token. Change the host → the editor requires the token again.
4. Try, in turn, `http://127.0.0.1:8000/`, `http://169.254.169.254/latest/meta-data/`, the private-range address, a public host name that resolves to a private address, and a public URL that redirects to a private address → each shows "destination not allowed" with no response content, on save and on test.
5. Make the endpoint fail → the widget shows the last value with a warning; Olga/Eryk see status and excerpt in the tooltip, Mona sees only "may be out of date".
6. In the admin app turn *internal sources* on; as Olga add `10.20.0.0/16` in workspace dashboard settings → the private-range address now works in this workspace only; adding `127.0.0.0/8` or `169.254.0.0/16` is refused. Turn *external metric widgets* off → widgets show "disabled" and the test endpoint's access log shows no further requests.

## Scenario 4 — Digests (US4)

1. As Olga create a weekly digest to Mona and one outside address; **Send now**. Expected: two emails in the mail catcher with identical subject, body, images and attachment; different unsubscribe links; the `=1+1` title opens as text in a spreadsheet.
2. As Eryk edit and save the digest → settings state that project B is left out; **Send now** → report covers A only for all recipients.
3. Follow the outside address's unsubscribe link and confirm → next send goes only to Mona. Re-adding the address leaves it unsubscribed. Opening the link with a plain `GET` (no confirm) changes nothing.
4. Press **Send now** six times within an hour → the sixth is refused.
5. Set a digest's time two minutes ahead in `Europe/Warsaw` → it arrives within 2 minutes of that time. (Schedule arithmetic across DST and month ends is covered by unit tests.)
6. Remove Mona from the workspace → she receives no further digests. Demote Olga to guest → the next due digest is not sent and workspace admins are prompted to transfer ownership.

## Scenario 5 — Public page and embed (US5)

1. As Olga turn on **Public access**; open the link in a signed-out browser → widgets appear read-only.
2. Save the page's network responses and search them for a work-item title, an email address, a project identifier, the external URL and the token → none found; the table widget shows a row count only; the widget menu has only *View as table* and *Download PNG*.
3. Append `?priority=urgent&widget_id=<id from another dashboard>` → output unchanged. Request the public payload while signed in as Olga → identical to signed-out.
4. As Eryk copy an embed code and place the iframe in a local HTML file → it renders. Alter one character of the code → "no longer available". The public page URL placed in an iframe is refused by the browser.
5. As Eryk try to turn public access off → `403`.
6. As Olga choose **Rotate link** → within 1 minute the old link and the embed show "no longer available"; a newly copied code works.
7. Turn public access off → link and embed stop within 1 minute; Eryk can no longer copy a link or code. Turn it on again → a new link; the codes from step 4/6 stay dead.
8. Turn *Allow public dashboards* off in workspace settings, then (separately) the instance switch → same result as step 7, and public access cannot be turned on.

## Scenario 6 — Present, download, drill in (US6)

1. As Mona open presentation mode → full screen, no navigation; data refreshes every 5 minutes (shorten the interval in dev tools or wait).
2. While it runs, set the dashboard to Private → the next refresh shows no data.
3. *Download PNG* and *Download CSV* on a chart → the CSV has ID, title, state, assignee name, due date for work items Mona can open only.
4. Click a bar → the work-item list opens filtered to that segment.

## Scenario 7 — Administration (US7)

1. In the admin app disable dashboards for the workspace → the sidebar entry disappears, every dashboard URL (app, public, embed) answers "not found", and no digest is sent at the next due time. Re-enable → everything returns.
2. As Mona request workspace dashboard settings → `403`.
3. As Olga open **Workspace settings → Dashboards → Activity** → entries exist for creation, sharing and people changes, public on/off, rotation, embed code issued, digest changes and internal-source changes, each with actor and time and without any token.

## Performance spot checks

- Load a 12-widget dashboard repeatedly with a load tool as 300 sessions in a minute → p95 of the batch data request and render under 800 ms; cache hit share reported in instance metrics ≥ 90% after the first preparation cycle.
- Embed payload p95 under 300 ms.

## Teardown

```bash
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```
