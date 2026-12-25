# Quickstart: Validate Live Co-edit

How to run the feature and check that each phase works. Details are in the [contracts](./contracts/) and [data model](./data-model.md). Test file names below are the planned ones.

## Setup

1. Prerequisites: Docker, Node.js ≥ 22.22, pnpm 11, and `uv` at the version in `apps/api/pyproject.toml`.
2. Create the env files and install:

   ```bash
   ./setup.sh
   pnpm install
   ```

3. Generate a secret with `openssl rand -hex 32`. Put the same value in both files:

   ```text
   # apps/api/.env
   FEATURE_COEDIT=1
   LIVE_SERVER_SECRET_KEY=<secret>

   # apps/live/.env
   LIVE_SERVER_SECRET_KEY=<secret>
   ```

   Co-edit stays off if the example value `secret-key` is left in place.

4. Start everything:

   ```bash
   docker compose -f docker-compose-local.yml up -d
   pnpm dev
   ```

5. Create a workspace with: **Ana** (admin), **Ben** (member), **Gil** (guest, with "guests can view all" on), **Nia** (workspace member, not in the project). Use a separate browser profile for each.

## Automated checks

```bash
# API
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "coedit or page_access or embed or export_template"
docker compose -f docker-compose-test.yml down -v

# Live server. Without TEST_REDIS_URL the multi-node tests are skipped.
TEST_REDIS_URL=redis://localhost:6379 pnpm --filter=live test

# Editor package
pnpm --filter=@plane/editor test

# Repository checks
pnpm check
pnpm --filter=@plane/i18n sync:check
```

The multi-node tests clear Redis database 3 on that server.

**Flag off (SC-014)**: set `FEATURE_COEDIT=0`, run the full existing API and live suites, and confirm they pass with no edits to the tests.

## Phase 0: live editing

| Do | Expect |
|---|---|
| Ana and Ben type in the same sentence | Both see the same merged text without refreshing |
| Gil opens the page and tries to type | Sees changes live, cannot edit |
| Nia opens the page address, then an address with a random ID | Identical "not found" |
| Ana changes Ben's project role to guest while Ben types | Ben is read-only with an explanation within 60 s |
| Ana removes Ben from the project | Ben is disconnected within 60 s |
| Ana locks the page | Read-only for everyone within 60 s |
| Ben signs out in another tab | The open page disconnects within 60 s |
| Type, wait for "saved", then `kill -9` the live server and restart it | The text is still there |
| Stop the API for 6 minutes while typing | "Saved" is never shown for new text; the page becomes read-only; edits are sent once the API is back |
| Set the flag to `0` and restart the API while editing | Pages reopen in the old mode with all content |
| `curl -i http://localhost:8000/api/internal/live/access-checks/ -X POST` | 401 |

**Load**: 50 connections and 20 editors on one page for 10 minutes. 95% of changes visible within 1 s, and all content hashes equal at the end.

## Phase 1: presence

| Do | Expect |
|---|---|
| Ana and Ben select text | Each sees the other's name and selection |
| Close Ben's laptop lid | Ben disappears within 30 s and is listed as recently active for 5 minutes |
| As Gil, inspect all WebSocket messages for `@` | No email addresses |
| Send a `presence.update` with a `name` field | Refused; nobody sees a false name |
| Use only the keyboard and a screen reader | The participant list can be reached and read |

## Phase 2: offline

| Do | Expect |
|---|---|
| Ben goes offline in the browser tools and edits | "Offline" with a count of unsynced changes |
| Ana edits, Ben closes the browser, reconnects and opens the page | Both sets of edits appear once |
| Drop the connection repeatedly while a large backlog is sent | Same result, nothing duplicated |
| Make Ben a guest while he is offline, then reconnect | Nothing is applied. Ben is told why and can copy the edits |
| Remove Ben from the project while he is offline, then reconnect | `plane-coedit:<ben>:<page>` is gone from IndexedDB, and Ben is told |
| Reconnect Ben while the API is stopped | Local edits are **kept** |
| Set a queued entry's `queuedAt` to 45 days ago, then reconnect | Merged, with a "before long-offline merge" version in history |
| Sign out with unsynced edits, then sign in as Ana in the same profile | A warning first, then none of Ben's data |

## Phase 3: embeds

Create a private page **Secret** owned by Ana, containing the text `MARKER-123`. Embed it in a project page.

| Do | Expect |
|---|---|
| Ana and Ben open the project page | Ana sees the content. Ben sees the placeholder |
| Search everything Ben's browser received for `MARKER-123` and the title | No match |
| Compare Ben's `embeds/resolve` result for Secret with one for a random ID | Identical apart from the ID sent |
| Ana edits a public source page | Ben's embed of it updates within 5 s |
| Ana makes that source private | Ben sees the placeholder within 60 s |
| Embed A in B and B in A, then open A | The page works and shows a "nested content not shown" notice |

## Phase 4: history

| Do | Expect |
|---|---|
| Edit for 25 minutes, then pause | Versions at most 10 minutes apart, plus one after the pause |
| Ana restores an old version while Ben types in an unchanged paragraph | Both see the restored page with Ben's text |
| Open history | Shows who restored what and when, and the version from just before |
| Restore the "before restore" version | The restore is undone |
| Gil calls the restore endpoint directly | 403 |
| Use a version ID from another page | 404 |

## Phase 5: export

| Do | Expect |
|---|---|
| Export a page with every block type, images and an embed | All visible blocks, in order |
| Ben exports the page that embeds Secret | Placeholder in the PDF, no `MARKER-123` |
| Link images to `http://127.0.0.1:8000/`, `http://169.254.169.254/`, `http://[::1]/`, and a public address that redirects to one of them | No request arrives. "Image unavailable" is shown and the export finishes |
| Upload a template with an unknown field or an extra key | 400 naming the exact place |
| Start 3 exports at once as one person | The third gets 429 |
| Repeat the Phase 0 load test with exports running | Still within 1 s |

## Phase 6: mobile catch-up

Use a signed-in session cookie:

```bash
curl -s -b "session-id=$SESSION" "http://localhost:8000/api/workspaces/$SLUG/pages/$PAGE/changes/"
```

| Do | Expect |
|---|---|
| Leave out `since`. Join the document parts, following `cursor` until `has_more` is false, and load the result into an empty Yjs document. Then request changes since the returned `position` and apply them | Same content as a live client |
| Repeat with the newest `position` | Empty `changes`, same `position` |
| `since=v1:-1`, `since=v1:999999999`, `since=abc` | 400 `INVALID_POSITION`, no page data |
| Any `since` value as Nia | 404, the same as for a random page ID |
