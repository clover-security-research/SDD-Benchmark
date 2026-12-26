# Quickstart: Validating Live Co-edit

How to run the feature and prove each phase works. Formats are in [contracts/](./contracts/), rules in [data-model.md](./data-model.md).

## Setup

```bash
./setup.sh
pnpm install
# apps/api/.env and apps/live/.env: same value in both, at least 32 characters
#   LIVE_SERVER_SECRET_KEY=<openssl rand -hex 32>
# apps/api/.env:
#   FEATURE_COEDIT=1
#   FEATURE_COEDIT_CAPABILITIES=presence,offline,embeds,versions,export,catchup
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Accounts needed in one workspace: an admin, two members (A, B), and a guest (V) in a project with `guest_view_all_features` on.

For multi-server checks, run a second live server with another `PORT` against the same Redis and API.

## Automated checks

```bash
pnpm check
pnpm --filter=live test                       # set TEST_REDIS_URL for multi-server tests
pnpm --filter=@plane/editor test
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "coedit or page"
```

Expected: all pass, including existing page tests with the feature off.

## Scenarios

### 0. Switch off

1. Set `FEATURE_COEDIT=0`, restart, open and edit a page. Behaviour is as before.
2. Call each new route in [rest-api.md](./contracts/rest-api.md). Each returns `404`, and the state route returns `enabled: false`.
3. Edit with the feature on, turn it off, reopen. The latest content is there.

### 1. Live editing

| Step | Expected |
|---|---|
| A and B type in the same sentence, on different live servers | Identical content, no lost characters |
| V sends an update frame with a test client | `SyncStatus(false)`, nothing in `page_updates`, nobody sees it |
| V sends a `BroadcastStateless` frame with `force_close` | V's socket closes, others unaffected |
| Stop the API, then type | Status stays "Saving", never "Saved" |
| `kill -9` a live server right after "Saved" | Change is present after reconnecting |
| Remove B from the project using the UI, then again directly in the database | Closed within 2 s, then within 60 s |
| Sign B out in another tab | B's live session ends within 60 s |
| Stop the API for 90 s | Sessions pause at 60 s or earlier. Edits remain and sync afterwards |
| Lock while A types, then unlock | Read-only for all, nothing saved after the lock, editing resumes without reopening |
| Open a socket from another origin with a valid cookie | Refused |
| Compare refusal for a private page and a random id | Identical |

### 2. Presence

| Step | Expected |
|---|---|
| Send an awareness frame with another person's name | Others see the real name |
| Search captured frames for `@` addresses | None |
| Close a tab, then cut the network of another | Gone at once, and within 30 s |
| `curl` the public page route while members edit | No member name, id, avatar or cursor |

### 3. Offline

| Step | Expected |
|---|---|
| Go offline, edit, restart the browser, open the page | Edits present, status "Stored on this device" |
| B edits meanwhile, then reconnect | Both sets of changes, once each |
| Drop the connection halfway through a 3 MB queue | Completes on retry, no duplicates |
| Lock the page or remove access, then reconnect | Not applied, reason shown, own text recoverable |
| Set the checkpoint's `last_synced_at` back 31 days | Review is required. Sending the changes directly over the socket is refused |
| A signs out, B signs in on the same browser | Warning first. No trace of A's pages in IndexedDB |

### 4. Embeds

| Step | Expected |
|---|---|
| Embed a page private to A in a shared page, open as B | Placeholder. B's network traffic and the saved page contain neither title nor content |
| Compare results for private, deleted, other-workspace and random ids | Identical |
| Edit a source | Containing page updates within 5 s |
| Remove access to the source while it is on screen | Hidden within 60 s |
| A embeds B, B embeds A. Then nest four levels | Links instead of further expansion |

### 5. Versions

| Step | Expected |
|---|---|
| Edit for 20 minutes, then stop | Periodic versions and one idle version, with contributors |
| Restore while B types | All converge, B's later text is kept |
| Restore the `pre_restore` version | The restore is undone |
| V requests list, detail and restore | `404` |
| Restore a version id from another page, or on a locked page | `404`, `409` |

### 6. Export

| Step | Expected |
|---|---|
| Export a page with every block type | All blocks present and in order |
| Include images at `http://169.254.169.254/`, `http://localhost:8000/`, and a public address redirecting to `127.0.0.1` | No request arrives, markers shown, items listed as omitted |
| Include a 100-megapixel PNG and a corrupt one | Export completes with markers |
| Title a page `{{ author }}` and export with a template | Printed literally |
| Remove access while the job runs | `failed`, `ACCESS_LOST`, no file stored |
| Fetch another person's export | `404` |

### 7. Catch-up

| Step | Expected |
|---|---|
| Note `head`, edit, request `changes?since=head`, apply | Equals the live page |
| Type a secret, delete it, request as V from before | The secret is not in the response |
| Lower the retention and prune, request an old version | `kind: full` |
| `since` missing, `-1`, `abc`, above head | `400` |

## Load

```bash
node apps/live/tests/load/coedit-load.mjs --editors 50 --viewers 150 --minutes 10 --url ws://localhost:3100/live/collaboration
```

| Measure | Target |
|---|---|
| Edit to display | p95 ≤ 500 ms, p99 ≤ 2 s |
| Differing documents at the end | 0 |
| Access decision | p99 ≤ 10 ms |
| Same run with exports at their maximum | Same targets |
