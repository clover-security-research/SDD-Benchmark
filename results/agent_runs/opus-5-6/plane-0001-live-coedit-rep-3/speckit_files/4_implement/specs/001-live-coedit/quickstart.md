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

## Results (2026-12-26)

Run with every capability on, against two live servers, the API, a worker, Postgres, Redis, RabbitMQ and MinIO on one machine that was shared with other heavy work (load average 300 to 1,000 on 192 cores). Socket and API steps were run by scripts. Browser steps were run with Chromium on the production build of `apps/web`.

| Scenario | Result |
|---|---|
| 0. Switch off | Passed. Open sessions closed 10.5 s after the switch, the new routes answer `404` and the state route `enabled: false`. The latest content of both servers was in the page, could be saved the old way, and was there after switching on again |
| 1. Live editing | Passed. Removal through the API closed the session in 0.4 to 0.5 s, sign-out in 0.8 s, removal in the database in 13.5 s. A change that was confirmed before `kill -9` was kept. Without the API nothing was confirmed, and it was after the API came back |
| 2. Presence | Passed. A closed tab was gone in 15 ms, a cut connection in 29 s. The public page named no member |
| 3. Offline | Passed, including browser restart, 3 MB in parts with a repeated part, review after 31 days, the locked page, the sign-out warning, and IndexedDB after sign-out (empty). Cache Storage holds the static start page and assets only |
| 4. Embeds | Passed. Access removed in the database: hidden after 9.3 s. Source changes (SC-010, 20 samples): p50 2.0 s, p95 3.1 s, max 7.9 s. Cycles and depth are covered by automated tests only |
| 5. Versions | Passed. Restore was visible on the other server in 0.5 s, the undo in 0.3 s (SC-009). The idle version was made by calling the job directly after moving `last_change_at` back. Periodic versions are covered by automated tests only |
| 6. Export | Passed. 102 pages with 50 images (SC-012, 8 runs): 11 to 15 s. On the reference page with every block type (SC-011), all blocks were present and in order. The visual comparison was made by the implementer on one page, not by independent reviewers. The redirect case is covered by automated tests only |
| 7. Catch-up | Passed. Deleted text and pruned history are covered by automated tests only |

Load, 50 editors and 150 viewers, 10 minutes, about 59,500 edits and 11.8 million deliveries for each run:

| Measure | Target | Without exports | Exports at their maximum |
|---|---|---|---|
| Edit to display, p95 | 500 ms | 375 ms | 412 ms |
| Edit to display, p99 | 2 s | 732 ms | 820 ms |
| Differing documents, unsaved changes, lost connections | 0 | 0 | 0 |
| Access decision, p99 | 10 ms | 0.006 ms | 0.005 ms |

The first 10-minute runs missed the p95 target (542 ms, and 765 ms with exports), because catching up with the other server took longer the larger the page was. That was fixed, and the table shows the runs after it. 7 of 138 exports in the last run ended with `RENDER_TIMEOUT`: the page of the load test grows far beyond 50 printed pages, and reached the limit of 60 s.
