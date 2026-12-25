# Quickstart: validating Live Co-edit

**Feature**: `001-live-coedit` | Contracts: [contracts/](./contracts/) | Data: [data-model.md](./data-model.md)

A run guide for proving each user story works. It assumes the feature has been implemented
according to [plan.md](./plan.md).

## Prerequisites

- Node ≥ 22.22 and pnpm 11 (`pnpm install`), Docker, and `./setup.sh` run once (creates the
  `.env` files).
- A real secret in **both** `apps/api/.env` and `apps/live/.env` (same value); the shipped
  placeholder is refused when the flag is on:

  ```bash
  openssl rand -hex 32   # use the output as LIVE_SERVER_SECRET_KEY in both files
  ```

- In `apps/api/.env`:

  ```bash
  FEATURE_COEDIT=1
  FEATURE_COEDIT_PHASE=7            # lower it to validate one phase at a time
  # FEATURE_COEDIT_WORKSPACES=acme  # optional: limit to listed workspace slugs
  ```

## Start

```bash
docker compose -f docker-compose-local.yml up -d    # API on :8000, Postgres, Redis, storage
pnpm dev                                            # web :3000, live :3100
```

Create a workspace `acme` with one project, and four accounts: **Ed1** and **Ed2** (project
members), **Vera** (project guest, with "guests can view all features" enabled on the project),
**Nora** (workspace member, not in the project). Create a public page **A** and page **B** in the
project.

## Automated checks

```bash
# realtime server (unit + integration, needs Redis)
pnpm turbo run test --filter=live

# editor (offline store, presence, embed nodes)
pnpm turbo run test --filter=@plane/editor

# API (contract + unit)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k coedit

# everything else the repo requires
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. The suites named in plan.md → "Test strategy" cover the cases that cannot be
shown by hand (wire-level writes from a read-only session, blocked image addresses, forged
presence, replayed internal requests).

## Scenario 1 — edit together (US1)

1. Open page A as Ed1 and Ed2 in two browsers, and as Vera in a third.
2. Type at once in different paragraphs, then in the same sentence.
   **Expect**: text appears for all three within about a second; all end identical. Vera cannot
   type.
3. Open A as Nora (paste the URL). **Expect**: no content; the same "not found" as a made-up id.
4. As a project admin, change Ed2 to guest while Ed2 has the page open.
   **Expect**: within 60 s (normally a few seconds) Ed2's editor turns view-only with a notice;
   anything typed after that does not reach Ed1.
5. Remove Ed2 from the project. **Expect**: within 60 s Ed2's session closes and content stops
   updating.
6. Sign Ed1 out in another tab. **Expect**: Ed1's open session ends within 60 s.
7. Lock page A. **Expect**: every session becomes view-only; unlock restores editing.
8. Set `FEATURE_COEDIT=0`, restart the API. **Expect**: editing behaves as before the feature;
   `GET /api/workspaces/acme/coedit/config/` → `{"enabled": false}`; the new routes return 404.

## Scenario 2 — presence (US2)

1. Ed1, Ed2 and Vera on page A. **Expect**: each sees the other two (name, avatar, cursor,
   section) within a second; no email anywhere in the WebSocket frames (inspect in dev tools).
2. Close Ed2's tab. **Expect**: gone for the others within 30 s.
3. Join as Ed2 again. **Expect**: current participants plus a short "recently here" list, none
   older than 5 minutes.
4. `pnpm turbo run test --filter=live -- presence` — **expect** the forged-identity test passes
   (others see the signed-in account, not the claimed one) and an unauthenticated socket receives
   nothing.

## Scenario 3 — offline and resync (US3)

1. Ed1 opens A, then goes offline (dev tools → Network → Offline). Edit; reload the tab.
   **Expect**: edits are still there, marked unsynced.
2. Meanwhile Ed2 edits A online. Bring Ed1 back online.
   **Expect**: both sets of edits on both screens, each once.
3. Repeat step 1, and before reconnecting remove Ed1's edit access (make Ed1 a guest).
   Reconnect. **Expect**: Ed1's offline edits are not in the page; Ed1 sees why and can copy or
   download the unsynced content; an audit event `resync_rejected` exists.
4. Repeat with the page locked, then archived, instead of the access change. **Expect**: same.
5. With unsynced edits present, sign out. **Expect**: a warning listing the page. Sign in as Ed2
   on the same browser and open A. **Expect**: none of Ed1's unsynced content.

## Scenario 4 — live embeds (US4)

1. Ed1 inserts an embed of page B and of a work item into A.
   **Expect**: both render. Stored content has only references:

   ```bash
   # no text of B may appear in A's stored HTML
   docker compose -f docker-compose-local.yml exec plane-db \
     psql -U plane -d plane -c "select description_html from pages where name = 'A';"
   ```

2. Ed2 edits B. **Expect**: A's embed updates for Ed1 within 5 s.
3. Make B private (owner Ed1). **Expect**: Ed2 and Vera see "unavailable to you" in A within
   60 s; their network responses for the resolver contain `{"status": "unavailable"}` and nothing
   else about B.
4. Embed A inside B. **Expect**: the repeat is shown as a link; both pages load and export.
5. Build a chain A → B → C → D → E. **Expect**: three levels render, the fourth is a link.
6. Archive B. **Expect**: placeholder in A; the rest of A unaffected.

## Scenario 5 — version history and restore (US5)

1. Edit A for a while. **Expect**: versions appear in history (at least every 10 minutes of
   editing and after going idle), each with time and contributors.
2. As Vera, open history. **Expect**: refused.
3. As Ed1, preview an older version (page unchanged), then restore it while Ed2 is typing.
   **Expect**: within 5 s both show the restored content; what Ed2 types afterwards stays; history
   shows a "before restore" version and a "restored" entry; the audit list
   (`GET /api/workspaces/acme/coedit/audit-events/` as a workspace admin) shows who restored what.
4. Call restore with a version id belonging to page B on page A's URL. **Expect**: 404.

## Scenario 6 — PDF export (US6)

1. Export A (with an image, a table and the embed of B) as Ed1. **Expect**: PDF matches the page.
2. Export A as Vera after step 4.3. **Expect**: B's embed is a placeholder.
3. Add an image block whose address is `http://169.254.169.254/latest/meta-data/` and another
   pointing at `http://localhost:8000/`. Export. **Expect**: export completes with "image
   unavailable"; the live log shows no outbound request to those hosts; audit has
   `image_fetch_blocked`.
4. As a workspace admin create a template (see
   [contracts/export-template.schema.json](./contracts/export-template.schema.json)) with a cover
   using `{{page_title}}` and a footer with `{{page_number}}`. Export with it.
   **Expect**: cover and footer filled in.
5. Rename the page to `{{workspace_name}}` and export. **Expect**: the title is printed literally.
6. Try to save a template with an unknown element type or `{{user.email}}`.
   **Expect**: 400 naming the offending path.
7. Start more exports than the per-user limit. **Expect**: 429 for the excess; other users'
   exports still succeed.
8. Request an export as Nora. **Expect**: 404.

## Scenario 7 — catch-up (US7)

With a session cookie for Ed1 in `$COOKIE`:

```bash
# empty state vector = "I have nothing": expect mode "full" or a complete incremental
curl -s -X POST http://localhost:3100/live/pages/$PAGE_A/catch-up \
  -H "Cookie: $COOKIE" -H "Content-Type: application/json" \
  -d '{"workspaceSlug":"acme","stateVector":"AA=="}'
```

**Expect**: `200` with `mode`, a `chunk` no larger than the portion size, and `next_cursor` until
complete. Then:

| Request | Expect |
|---------|--------|
| no cookie | `401` |
| Nora's cookie, or a random page id | identical `404` |
| Ed1 after losing access | `404` |
| garbage `stateVector` | `200`, `mode: "full"` |
| another user's `next_cursor` | `410` |
| 31 requests in a minute | `429` |

The automated catch-up test applies the returned chunks to a Yjs document seeded from the state
vector and asserts it equals the server's document, and that no embed source text is present.

## Teardown

```bash
docker compose -f docker-compose-local.yml down
docker compose -f docker-compose-test.yml down -v
```
