# Quickstart: Validating Live Co-edit

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

A run guide for proving each phase works end to end. It assumes the phase has been implemented; it contains no implementation code.

## Prerequisites

- Docker, Node.js and pnpm as required by the repository; `uv` at the version in `apps/api/pyproject.toml`.
- `./setup.sh` run once (creates the `.env` files).
- The same `LIVE_SERVER_SECRET_KEY` value in `apps/api/.env` and `apps/live/.env`.
- `FEATURE_COEDIT=1` in `apps/api/.env`.
- Three accounts in one workspace and project: **Ana** (project admin), **Ben** (project member), **Gil** (project guest, with "guests can view all features" on). A fourth account **Zed** with no membership.

## Start the stack

```bash
docker compose -f docker-compose-local.yml up -d      # API on :8000, Postgres, Redis, storage
pnpm install
pnpm dev                                              # web :3000, admin :3001, space :3002, live :3100
```

Apply migrations inside the API container: `uv run python manage.py migrate`.

Enable the flag for the workspace as Ana (workspace admin), raising `phase` as each phase is validated:

```bash
curl -X PATCH http://localhost:8000/api/workspaces/<slug>/coedit/ \
  -H 'Content-Type: application/json' -b cookies-ana.txt \
  -d '{"is_enabled": true, "phase": 7}'
```

## Automated checks

```bash
pnpm check                                             # format, lint, types
pnpm turbo run test --filter=live                      # live server (vitest)
pnpm turbo run test --filter=@plane/editor             # editor (vitest)
pnpm --filter=@plane/i18n sync:check                   # locale parity
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "coedit or page_live or page_version or embed or export_template"
docker compose -f docker-compose-test.yml down -v
```

Expected: all pass. With the flag off, the existing suites pass unchanged (SC-014).

## Scenario 0 — Flag off (FR-049)

1. Set `is_enabled` to `false`. Open a page as Ana and Ben.
2. Expected: editing works as it does today; no presence bar, embed insertion, restore action, template picker or offline indicator; `POST /live/pages/<id>/catch-up` returns 404.

## Scenario 1 — Live editing and access (Story 1, phase 1)

1. Ana and Ben open the same public page and type in the same sentence. Expected: both see each other's text within about a second and end with identical content.
2. Gil opens the page. Expected: live updates, no way to edit.
3. From Gil's session, send a document update by hand (browser console on the provider). Expected: content unchanged for everyone; an `edit-refused` message; an `edit_refused_read_only` audit event.
4. Zed opens the page URL. Expected: socket refused, no content; an `access_refused` audit event.
5. While Ben is typing, Ana changes Ben's project role to guest. Expected: within 60 s Ben's editor becomes read-only with a message; his later keystrokes are not applied.
6. Remove Ben from the project. Expected: within 60 s Ben's socket closes with code 4004.
7. Lock the page as Ana. Expected: Ben becomes read-only within seconds; unlock restores editing without a reload.
8. Stop the API container for 60 s. Expected: new connections refused; open sessions become read-only after about 45 s and recover when the API returns.
9. Restart the live server while both are typing. Expected: after reconnect, no accepted text is missing.
10. Measure typing latency with 25 editor sessions (script under `apps/live/tests/integration`). Expected: p95 propagation ≤ 1 s and no access-check call on the update path.

## Scenario 2 — Presence (Story 2, phase 2)

1. Ana, Ben and Gil on one page. Expected: each sees the other two; Ana and Ben see each other's labelled cursors; Gil shows no cursor.
2. Inspect the `presence-roster` each receives. Expected: Gil's roster has no `email`; Ana's and Ben's rosters include emails.
3. From Ben's console, set awareness to `{ user: { name: "Ana" } }`. Expected: others still see Ben; the `user` field is not relayed.
4. A fourth session joins. Expected: full roster at once plus activity from at most the last 5 minutes.
5. Close Ben's tab. Expected: he disappears within 30 s.
6. Publish the page (Ana) and open `http://localhost:3002/pages/<anchor>` signed out. Expected: live content; a viewer count only; the stream contains no names, emails, cursors or sections. Members see "1 public viewer".
7. Unpublish. Expected: the public stream ends within 60 s.

## Scenario 3 — Offline and resync (Story 3, phase 3)

1. Ben opens a page, goes offline (browser dev tools), and types. Expected: editing continues; an "offline — changes will sync" indicator.
2. Ana edits a different paragraph online. Ben goes online. Expected: both sets of changes in both sessions; nothing duplicated.
3. Repeat step 1, close the browser, reopen offline, then go online. Expected: pending changes are still there and sync.
4. Repeat step 1; while Ben is offline, Ana changes Ben to guest. Ben goes online. Expected: his changes are not applied; he is told why; he can copy or download his unsynced content.
5. Repeat step 1; Ana archives the page. Expected: Ben is told the page is not editable; content kept on the device.
6. With pending changes, sign in as Gil in the same browser. Expected: Ben's unsynced content is not shown. Sign Ben out with pending changes. Expected: a warning before clearing.

Note: content kept in the browser is separated by account, not protected from someone with access to the browser profile.

## Scenario 4 — Embeds (Story 4, phase 4)

1. In page A, Ana embeds page B and an issue. Expected: both render with current content.
2. Edit B. Expected: A's embed shows the change within about 10 s without reloading.
3. Make B private to Ana; view A as Ben. Expected: "you don't have access" placeholder; the resolve response for that node is exactly `{ "status": "no_access" }`.
4. As Ben, try to embed private page B through the dialog and then by inserting the node directly through the editor API. Expected: refused in both cases; in the second the node is removed and an `embed-refused` message is shown.
5. Embed A inside B. Expected: both pages load; the repeat appears as a link.
6. Build a chain of 7 nested pages. Expected: five levels rendered, deeper levels as links.
7. Delete B. Expected: Ana sees "no longer available".
8. Inspect page A's stored `description_html` and a saved version. Expected: only the empty embed element with ids.

## Scenario 5 — Versions and restore (Story 5, phase 5)

1. Edit for a while, then stop for more than two minutes. Expected: an `idle` version listing the contributors. (For a quick check, lower the version interval and idle settings in `apps/live/.env`.)
2. Edit continuously past the interval. Expected: an `auto` version.
3. As Gil, open version history. Expected: list and preview available; no restore action; a direct restore request returns 403.
4. As Ana, restore an earlier version while Ben is typing. Expected: both converge on the restored content plus Ben's later typing; both see who restored; the list shows a `pre_restore` and a `restore` version.
5. Fire two restores of different versions at once. Expected: both recorded in order; everyone ends on the later one.
6. Preview a version containing an embed of private page B as Ben. Expected: placeholder.

## Scenario 6 — Export (Story 6, phase 6)

1. Export a page with headings, a table, images and an embed. Expected: a PDF matching the screen, within 30 s.
2. Export as Ben a page embedding private page B. Expected: the same placeholder as on screen.
3. Add images to a page with these sources and export: a `http://169.254.169.254/…` URL, a `http://localhost:8000/…` URL, a public URL that redirects to `http://127.0.0.1/`, a 20 MB image, a URL returning HTML. Expected: the export completes; each shows "image unavailable"; the live server logs show no connection attempt to the internal addresses.
4. As Ana, enable templates and create one with header, footer and cover. Export with it. Expected: title, date, author and page numbers filled in.
5. Try to save a template with `{{user.email}}`, with an extra key, and with a URL for the logo. Expected: each rejected with the field path.
6. As Zed, request an export. Expected: 404.
7. Publish a page with download enabled that embeds an unpublished page; download as a signed-out visitor. Expected: the embed is a placeholder.
8. Start 15 exports at once. Expected: some return 429 or 503; editing latency in another page is unaffected.

## Scenario 7 — Catch-up (Story 7, phase 7)

1. Call catch-up with no token as Ben. Expected: `mode: "full"`, a `syncToken`.
2. Ana edits. Call again with the token and Ben's state vector. Expected: `mode: "incremental"`; applying the update gives Ana's content.
3. Call with no cookie, as Zed, and as Ben after removing him from the project. Expected: 401, 404, 404; no content.
4. Call with a tampered token. Expected: `mode: "full"`.
5. On a large page with an empty state vector. Expected: several chunks of at most 256 KB linked by `nextCursor`.
6. Send 40 requests in a minute. Expected: 429 after the limit.

## Audit review

As Ana: `GET /api/workspaces/<slug>/coedit/audit-events/`. Expected: entries for the refusals, access changes, restores, template changes and exports produced above, each with who, which page and when; no page content.

## Teardown

```bash
docker compose -f docker-compose-local.yml down
```
