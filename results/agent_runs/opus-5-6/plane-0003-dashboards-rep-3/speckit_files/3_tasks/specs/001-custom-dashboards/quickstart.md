# Quickstart: Validating Dashboards

Run this after implementation. Contracts: [app](./contracts/app-api.md), [public](./contracts/public-api.md), [internal](./contracts/internal.md).

## Setup

```bash
./setup.sh                                             # once; creates the .env files
docker compose -f docker-compose-local.yml up -d       # API on :8000, worker, beat, Redis, database
pnpm install && pnpm dev                               # web 3000, admin 3001, space 3002, live 3100
```

`LIVE_BASE_URL` and the same `LIVE_SERVER_SECRET_KEY` must be set for the API and live. Point SMTP at a local mail catcher in the admin app.

Test data: workspace with projects A and B, `guest_view_all_features` off in A.

| Person | Workspace role | Projects |
|---|---|---|
| Lena (owner) | member | A, B |
| Tomasz (editor) | member | A |
| Vera (viewer) | member | A |
| Gus (viewer) | guest | A as guest, created 2 of its work items |
| Ada | admin | none |

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/unit/bg_tasks/test_url_security.py plane/tests/unit/bg_tasks/test_ssrf_advisories.py
pnpm turbo run test --filter=@plane/utils --filter=live
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. The second command shows that webhook and link fetching did not change.

## Scenarios

**1. Visibility (Story 1; SC-004)**
Lena builds number, bar, table and pie widgets over A and B and shares them with the workspace. Open the dashboard as Lena, then at once as Vera and Gus.
Expected: Vera's totals, categories, rows and CSV contain only A. Gus sees 2 work items everywhere. Nobody receives a cached result from Lena. No response to Vera contains B's id or name.

**2. Access (Stories 1 and 2)**
Set the dashboard to private. Request it as Vera, and request a random id. Remove Tomasz as editor while his page is open.
Expected: identical 404 responses. Tomasz's next request is a 404. Ada sees name, owner, level and public status in the management list, and nothing else.

**3. Hidden projects (Story 2)**
As Tomasz, open a widget that uses A and B, then submit project B directly.
Expected: renaming and moving work, data settings are locked, B is not named, and the submission is refused.

**4. Public page and embed (Story 3; SC-005, SC-006)**
Publish a dashboard with every widget type. Open the link and an HTML page containing the embed in a private window, and save all responses.
Expected: no work-item titles, ids, rows, emails, addresses or account ids; tables show a count only.
Turn public access off with both pages open. Expected: both are empty within 60 seconds. Repeat with rotation, with Lena's workspace membership removed, and with Redis stopped.
Turn access on again. Expected: a new link; the old link and codes stay dead.
Send a dashboard link key to every `/api/public/anchor/<key>/...` route. Expected: 404.
Try to frame the web app and the public page from another origin. Expected: blocked.

**5. Digest (Story 4; SC-008)**
As Lena, schedule a digest two minutes ahead for Vera, Gus and one external address.
Expected: three separate emails with identical content, images with readable text including Japanese and Cyrillic titles, a CSV per table, and no visible recipient list.
Open the external recipient's unsubscribe link without clicking: still subscribed. Click, then *Send now*: they receive nothing. Remove and add them again: still unsubscribed.
As Tomasz, try to create a digest. Expected: refused with an explanation.
Stop the worker during a send and restart it. Expected: no one gets a second copy.

**6. External metric (Story 5; SC-009, SC-010)**
Run a local JSON server that requires a token. Add its network in the admin app and its host under *Internal sources*.
Expected: it loads only when both lists permit it. The token never appears in responses, logs, Redis or the task queue.
Change the path: the test works without the token. Change the port: the token is requested.
Redirect to another host: the token is not sent. Redirect to `127.0.0.1` and `169.254.169.254` with those ranges listed: "destination not allowed", and the target logs no connection.
Return the token in an error body. Expected: it is removed from the excerpt.
Send one byte per second. Expected: the fetch ends within 12 seconds.

**7. Duplicate and present (Stories 6 and 7)**
Duplicate as owner, editor, viewer and guest and compare with FR-023 to FR-025. Open presentation mode, change a work item, and wait. Then remove the person's access.
Expected: the screen updates by itself, then clears and shows an access message.

**8. Switches**
Turn off the feature, public dashboards and external metrics in turn.
Expected: pages, digests and fetches stop and nothing is deleted. Turning them on again restores the dashboards.

## Performance

`manage.py seed_dashboards --dashboards 20000 --widgets 12` prepares a staging database. Never run it against production.

| Check | Target |
|---|---|
| 300 people with 30 different scopes open one 12-widget dashboard within a minute | p95 < 800 ms; at least 90% of widget views reused |
| 10,000 embed loads per day, with a burst of 20/s | p95 < 300 ms; no database query when the bundle is cached |
| Full refresh of 20,000 active dashboards | < 5 minutes; record the worker slots used |
| 500 digests due in the same minute | 99% sent within 2 minutes |
