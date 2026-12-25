# Quickstart: Validating Workspace Dashboards

How to check the feature end to end. Details are in the [data model](./data-model.md) and [contracts](./contracts/).

## Setup

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm install && pnpm dev
```

- In `apps/api/.env`, set `WEB_URL`, `SPACE_BASE_URL`, `DASHBOARD_RENDERER_URL` (an address of the live server that the worker container can reach) and the same `LIVE_SERVER_SECRET_KEY` as `apps/live/.env`.
- Set `NUM_PROXIES` to the number of proxies in front of the API. Without it, anonymous limits can be avoided with a forged header.
- Configure SMTP in the admin app, using a local mail catcher.
- Create a workspace with projects A and B and these people: Owner (member, both projects), Viewer (member, A only), Guest (guest in A, with "guests can view everything" off, creator of one item), Outsider (member, no projects), Admin (workspace admin, no projects).

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard
pnpm turbo run test --filter=@plane/utils --filter=live
pnpm check
pnpm --filter=@plane/i18n sync:check
```

All must pass. The migration check must report no differences.

## Scenarios

| # | Do this | Expect |
|---|---|---|
| 1 | Owner creates a dashboard, adds one widget of each type over A and B, moves one and reloads | Layout kept; every number equals the filtered work-item list |
| 2 | Add widgets up to 25 | The 25th is refused with the limit in the message |
| 3 | Share with Workspace. Owner opens it, then immediately Viewer, Guest and Outsider | Viewer: A only, with a "partial" note. Guest: one item. Outsider: "no data you can access" |
| 4 | Repeat 3 in the opposite order, and for the CSV and a clicked bar | Same results |
| 5 | Remove Viewer from A, reload as Viewer | A's numbers are gone at once |
| 6 | Set to Specific people and open as Outsider | The same 404 as a random ID |
| 7 | Edit one widget in two windows | The second save reports a conflict |
| 8 | Send a digest preview, then Send now to a member and an external address | Preview reaches only the sender. Two separate emails with identical content |
| 9 | Request the unsubscribe address with `curl`, then use the button, then add the address again | Nothing changes; opted out; still opted out |
| 10 | Stop the worker over a scheduled time, then start it | Exactly one email |
| 11 | Publish; open the public page signed out and inspect all responses | Nothing from the "never present" list in the [public contract](./contracts/public-api.md) |
| 12 | Embed on a page from another origin; try to frame the public page and the app | Only the embed loads |
| 13 | With the pages open, turn public access off; turn it on again | "Unavailable" within a minute; old link and code still fail |
| 14 | Point an external metric at a test server that needs a token; read the widget through every endpoint | Value shown; token never returned |
| 15 | Change the path, then the host | Path works without re-entry; host requires the token again |
| 16 | Use `http://127.0.0.1`, `http://169.254.169.254`, a name that resolves privately, and a public address redirecting to each | All refused; the target receives no request |
| 17 | Permit `10.20.0.0/16` in the admin app and add an internal source | Works for that workspace only |
| 18 | Make the test server fail | Last value stays. Editors see details, Viewer sees only "out of date since" |
| 19 | Viewer duplicates the dashboard | Private copy without project B, the external address or the token |
| 20 | Transfer ownership | Public access off, digests paused, only the new owner can resume |
| 21 | Admin opens the administration list and an unshared dashboard | Name, owner and status listed; contents 404 |
| 22 | Turn the feature off for the workspace | App, public page, embed, digests and fetches all stop |

## Load checks (before general availability)

| Target | Check |
|---|---|
| SC-002, SC-003 | 300 people with mixed project access open a 12-widget dashboard within a minute: p95 under 800 ms, at least 90% reused |
| SC-005 | 10,000 embed loads spread like a working day: p95 under 300 ms, no 429 for ordinary readers |
| SC-010 | Refresh 20,000 dashboards within 5 minutes; record the time per dashboard and the worker count needed |
| SC-009 | 1,000 digests due in the same minute: 99% sent within 2 minutes |

### Results on 2026-12-25

Measured on a shared development machine with a load average of about 500, one PostgreSQL and one Redis container, 40,000 work items, 300 people and one 12-widget dashboard. Other work on the machine makes the times worse than on a normal server, and the data is smaller than the full targets, so **repeat all of these on production-like hardware before general availability**.

| Target | Result | Met? |
|---|---|---|
| SC-002 (p95 under 800 ms) | 45 ms with one request at a time, 423 ms with 5 at once | Yes, at this size |
| SC-003 (90% reused) | 98.7% | Yes |
| SC-005 (embed p95 under 300 ms) | 42 ms with one request at a time, 388 ms with 5 at once | Not under parallel load on this machine. The 10,000-load day was not simulated |
| SC-010 (20,000 dashboards in 5 minutes) | About 1.1 s per dashboard, slowest widget query 146 ms. This gives about 75 worker processes on the `dashboards` queue | Estimate only |
| SC-009 (1,000 digests in 2 minutes) | All sent in 12.2 s with 16 worker processes: 200 dashboards with 3 widgets, 1 recipient per digest, images on, a local mail catcher. A real mail server is slower | Yes, at this size |

No query missed its target, so no extra indexes were added. The data comes from `python manage.py seed_dashboard_load_test`.

The scenarios were run in a real browser and with the API. All 22 gave the expected result. The time a first-time user needs (SC-001) was not measured, because that needs a person.
