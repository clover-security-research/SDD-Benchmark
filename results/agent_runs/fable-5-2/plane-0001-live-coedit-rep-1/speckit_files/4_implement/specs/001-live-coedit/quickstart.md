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

### Recorded results (2026-12-25)

- Baseline before any change: `pnpm check` green; live, editor and services vitest suites green; no pre-existing failures.
- Final: `pnpm check` 56/56 tasks; `pnpm --filter=@plane/i18n sync:check` in sync; `pnpm build` green; vitest — live 43 files passed and 1 skipped (807 tests passed, 3 skipped), editor 11 files, services 3 files, all passing; backend suite 2295 passed.
- The backend suite and the editor/services suites were last run before the real-stack run below. The two fixes that run produced touch `apps/live` only; the live suite, `tsc`, oxlint and `pnpm check` were re-run after them.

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

## Recorded scenario results

Run on 2026-12-25 without a browser. "Real stack" means: API, Postgres, Redis, RabbitMQ and MinIO from `docker-compose-local.yml` (API on :8000, no worker or beat container), the built live server (`apps/live/dist`) on :3100 with the version interval lowered to 30 s and idle to 8 s, and Node driver scripts that sign in as Ana, Ben, Gil and Zed and speak HTTP and the Hocuspocus protocol (`@hocuspocus/provider` over `ws`). The web and space apps were not started: every step that needs a browser UI is NOT RUN and names the automated test that covers its logic, if any.

| Scenario / step | How it was run | Result | Deviation |
| --- | --- | --- | --- |
| 0 — flag off | Real stack script | Pass (10 checks): legacy editing converges and saves through the cookie route; no co-edit messages; catch-up, restore, embeds, templates, publish and audit routes return 404 | Absence of the UI controls NOT RUN (web flag hook tests only) |
| 1.1 two editors | Real stack script | Pass: identical content in about 0.1 s | Protocol level; no browser typing |
| 1.2–1.3 guest | Real stack script | Pass: live updates; hand-sent update not applied; `edit-refused` `READ_ONLY`; audit row | — |
| 1.4 non-member | Real stack script | Pass: refused, no content; `access_refused` row | — |
| 1.5 downgrade | Real stack script | Pass: read-only in 0.4 s; later updates not applied; upgrade restores editing | The on-screen message NOT RUN |
| 1.6 removal | Real stack script | Pass: close 4004 in 0.25 s | — |
| 1.7 lock / unlock | Real stack script | Pass: about 0.3 s each way, no reconnect | — |
| 1.8 API stopped | Real stack script | Pass: new connection refused; `ACCESS_UNCONFIRMED` after about 52 s; updates not applied; `ACCESS_RESTORED` when the API returned | 52 s observed against "about 45 s" (grace plus the re-check tick) |
| 1.9 live restart | Real stack script | Pass: 90 typed lines all present in both sessions and in storage after reconnect | One earlier restart logged `Collaboration shutdown timed out`; nothing was lost |
| 1.10 25 editors | Real stack script | Pass: p95 104 ms; no extra live-access requests while typing | Driver script, not the one under `apps/live/tests/integration` |
| 2.1–2.2 rosters | Real stack script | Pass: three participants each; guest roster without `email`, member rosters with it; viewer cursor stripped | Rendering of the presence bar and cursors NOT RUN (`packages/editor` presence tests) |
| 2.3 spoofed identity | Real stack script | Pass: `user` field not relayed | — |
| 2.4 late join | Real stack script | Pass: roster and recent activity at once | — |
| 2.5 leave | Real stack script | Pass: gone in 0.2 s | — |
| 2.6 public page | Real stack script (API body and SSE stream) | Pass: `sync`, `update` and `viewers` events with no identity; members receive a public viewer count of 1 | Space page rendering NOT RUN (space hook tests only) |
| 2.7 unpublish | Real stack script | Pass: stream closed in 0.2 s; public page 404 | — |
| 3.1 offline indicator | Not run | — | Browser only (`packages/editor` sync-status tests) |
| 3.2 offline merge | Real stack script | Pass: both sets of changes, a re-sent update is not duplicated | Offline simulated by disconnecting the provider |
| 3.3 browser restart | Not run | — | Needs IndexedDB (`packages/editor` offline-store tests) |
| 3.4 downgraded while offline | Real stack script | Pass: changes refused with `edit-refused`; local document kept | Copy/download dialog NOT RUN |
| 3.5 archived while offline | Real stack script | Pass: refused with `PAGE_ARCHIVED` | Banner NOT RUN |
| 3.6 account separation, sign-out warning | Not run | — | Browser only (`packages/editor` offline-store tests) |
| 4.1 embed page and issue | Real stack script | Pass: validate and resolve `ok` for both; `ETag` 304; `Cache-Control: private, no-store` | Widget rendering NOT RUN |
| 4.2 source edit | Real stack script | Pass: new content resolved in about 4 s | — |
| 4.3 private source | Real stack script | Pass: exactly `{"status":"no_access"}` | Placeholder rendering NOT RUN |
| 4.4 refused insertion | Real stack script | Pass: validate 403 (identical for a missing source); directly inserted node removed; `embed-refused` | Dialog NOT RUN; identical refusals are merged into one audit row with a repeat count |
| 4.5 circular | Real stack script | Pass: `link` / `circular` | — |
| 4.6 chain of 7 | Real stack script | Pass: five levels `ok`, then `link` / `depth` | — |
| 4.7 deleted source | Real stack script | Pass: `gone` | — |
| 4.8 stored content | Real stack script | Pass for `description_html`: only the empty embed element with ids | A saved version was not inspected on the real stack (API version contract tests only) |
| 5.1 idle version | Real stack script | Pass: `idle` version with both contributors | Shortened intervals |
| 5.2 auto version | Real stack script | Pass | Shortened intervals |
| 5.3 guest | Real stack script | Pass: list and preview 200; restore 403 `PAGE_READ_ONLY`; Zed 404 | Version UI NOT RUN |
| 5.4 restore while typing | Real stack script | Pass: both converge; `restored` message names Ana; `pre_restore` and `restore` rows; pre-restore content recoverable | Lines Ben typed before the restore are removed, later ones kept (research R-12) |
| 5.5 two restores | Real stack script | Pass: both 200 and recorded in order | — |
| 5.6 preview with private embed | Not run | — | API version and embed contract tests only |
| 6.1 export | Real stack script (real worker pool, text extracted from the PDF) | Pass: under 30 s; heading, body and embed text present; client-sent title and author ignored | No table in the test page; visual fidelity against the screen NOT RUN |
| 6.2 private embed | Real stack script | Pass: placeholder text, no private text | — |
| 6.3 hostile images | Real stack script | Pass: export completes; five "Image unavailable"; partial header set; no connection reached a listener on 127.0.0.1; an allowed image was fetched | The allowed origin was a local stand-in for storage |
| 6.4 template | Real stack script | Pass: 403 `EXPORT_TEMPLATES_DISABLED` until enabled; cover, header and footer filled; no `{{` left; non-admin 403 | Template dialog NOT RUN |
| 6.5 invalid templates | Real stack script | Pass: 400 `TEMPLATE_INVALID` with `header.center`, `page.bogus`, `cover.logoAssetId` | — |
| 6.6 non-member | Real stack script | Pass: Zed 404; signed out 401 | — |
| 6.7 public download | Real stack script | Pass: 404 until download is enabled; then placeholder for the unpublished embed, workspace name, no member names | — |
| 6.8 15 exports | Real stack script | Pass: 10 × 200 and 5 × 429 | Editing latency during the burst was not measured |
| 7.1–7.2 | Real stack script | Pass: `full` with token; `incremental` (60 bytes) gives Ana's content | — |
| 7.3 | Real stack script | Pass: 401, 404, 404 | — |
| 7.4 | Real stack script | Pass: tampered or other-account token gives `full` | — |
| 7.5 | Real stack script | Pass: three chunks (262144, 262144, 246074 bytes); token only at the end; a cursor used by another account is refused | — |
| 7.6 | Real stack script | Pass: 429 from request 31 | — |
| Audit review | Real stack script | Pass: all expected event types; no content; non-admin 403; no delete | `catch_up_refused` rows for denied or signed-out callers have no actor (the API's `access_refused` row names the account) |
| Edge cases | Real stack script | Pass: internal routes 401 without a valid signature; sign-out and deactivation close 4005; archive sends `PAGE_ARCHIVED`; delete closes 4006 | — |

Defects found by the run and fixed:

- Every access or page-state event on the Redis admin channel was also decoded as a document message by the base Redis extension and ended as an unhandled rejection in the live server. `apps/live/src/extensions/redis.ts` now keeps admin-channel messages away from that listener; test in `apps/live/tests/extensions/redis.test.ts`. Re-run on the real stack: no unhandled rejection.
- When the first session to open a never-converted page was a viewer, the first conversion from HTML was saved with that viewer's cookie and refused (403), so the page was converted again on the next load. With co-edit on, `apps/live/src/extensions/database.ts` now saves it through the signed state route; tests in `apps/live/tests/extensions/database.test.ts`. Re-run on the real stack: stored on the viewer's first load.

Observed and left as is:

- The live server asks the API for user mentions during export on a route this edition does not have (404, logged); the export completes without them. Not introduced by this feature.
- The space origin must be in the live server's `CORS_ALLOWED_ORIGINS` for the public stream; `apps/live/.env.example` does not mention it.
- `Access-Control-Expose-Headers` is sent only on partial exports.
- Images on a published page are not served to signed-out visitors by the asset routes.
- The proxy configuration (Caddyfiles) was not exercised; the scripts talked to the API and the live server directly.

## Teardown

```bash
docker compose -f docker-compose-local.yml down
```
