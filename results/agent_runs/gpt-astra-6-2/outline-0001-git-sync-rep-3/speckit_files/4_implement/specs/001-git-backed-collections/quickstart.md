# Validate Git-backed collections

Run this guide against the implemented feature. Use a disposable workspace with a manager, reader, second manager, matched Git contributor and external contributor. Enable public sharing on the test collection. Provide a worker-reachable HTTPS repository, webhook delivery route, trusted CA chain, native Git, working attachment storage and a writable test branch. Repeat setup with GitHub, GitLab, Gitea and Other, including a private company host.

## Start the checkout

Use the Node engine specified in package.json, Yarn via Corepack, Docker and the development environment configuration. Configure local authentication, TLS and storage for the test workspace.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Run focused regression checks from the repository root with the test environment’s database and Redis available.

```sh
yarn test server/queues/tasks/ExportOKFZipTask.test.ts server/queues/tasks/MarkdownAPIImportTask.test.ts
yarn test server/commands/documentUpdater.test.ts server/commands/documentMover.test.ts
```

## Exercise the round trip

1. In a disposable remote branch commit docs/ops/index.md with a YAML title, docs/ops/pager.md with a relative image, the image itself and an unrelated file outside docs/. Leave an existing local page in the collection. In Settings → Features enable Git sync. In collection settings test a bad credential, a read-only credential in each direction and a valid writable credential embedded in the clone URL. Verify inline status and sanitized detail. Save Two-way, configure the supplied webhook, and watch import progress in both views. Verify parent, title, attachment and untouched local page.
2. Publish a new page, record its document URL and exported path, star it, add a comment and link to it. Move its file in Git retaining resource, edit twice in one push and delete a different mapped file. Verify final content live in a second browser, same document ID, surviving comment/star/link and archived deletion. Remove the source image after import and load its Outline attachment. Push changes from matched and unmatched authors and inspect revision, last editor, activity and notifications.
3. Edit repeatedly in Outline, including a trailing edit within the 60-second window. Check Git history, final text, author and committer. Move the page and check both paths. Hold the outbound worker, independently edit the same file on Git, then resume. Verify both versions and the page notice. Repeat with the conflict name already occupied and verify the first copy survives.
4. Replay a delivery, send a wrong-branch push, send invalid provider authentication, and send a headerless before/after hint. Check that only independently confirmed branch changes are processed and own commits produce no echo. Introduce duplicate and foreign resource claims, a malformed file and a missing image. Inspect path-specific errors and the last successful checkpoint. Fix and retry, checking stable IDs and absence of duplicate revisions.
5. Compare manager, reader and signed-out share views against the [product contract](contracts/product.md). Inspect network responses as well as rendered text for credentials. Restrict a link to From Git only, exercise editor, API, move, delete and active collaboration writes, then verify comments and unrelated local pages still follow their policies.
6. Suspend the owner and check personal sessions, API keys and apps lose access while authorized automation continues. Transfer ownership. Pause work before its final write, rotate credentials or change branch/folder, and resume. Confirm only current settings take effect. Repeat with feature disable and unlink. After each operation returns, check both Git and Outline for late writes. Re-enable a disabled link and check reconciliation. After unlink, open previously imported pages.
7. Record push-to-visible and settled-edit-to-Git timings, excluding initial imports. Check every healthy transfer is within one minute and median push latency below 15 seconds. In 1,000 completed steady-state syncs expect at most one conflict copy. For induced conflicts require both versions every time. Cross-check linked collection totals, daily commits by direction, latency and conflict metrics against run history and gitSync audit events.

## Implementation verification, December 23, 2026

The acceptance fixture used PostgreSQL 16, Redis and a private, CA-trusted smart-HTTPS Git server. GitHub, GitLab, Gitea and Other use the same transport. Provider-specific tests exercise the corresponding webhook protocols locally. Hosted provider installations and an interactive browser session were outside this run.

| Measurement | Observed result |
| --- | --- |
| Successful steady-state transfers | 250 per provider configuration across four workspaces |
| Webhook receipt to persisted Outline update | Median 264 ms, maximum 1,694 ms |
| Settled Outline edit to confirmed Git commit during the throttle window | 58,920 ms |
| Unplanned conflict copies | 0 in 1,000 completed transfers |
| Deliberate conflicts | Both versions retained in both trials, including the numbered sibling |
| Database cross-check | 250 distinct inbound commits per workspace, 1,000 matching run events, 0 conflict records |

The benchmark dispatches the worker directly after delivering each webhook. It measures the application and Git transfer path and excludes production queue contention. Initial imports are excluded. The separate recovery fixture covers an acknowledged remote write whose local finalization was interrupted, a newer queued edit, protected-branch rejection, incomplete path reports, stale deliveries, a broken image, repaired and rewritten history, imported attachment access and a queued write submitted again after unlink. Collaboration tests cover already-connected editors and read-only reconnection.

To repeat the transport tests, set `GIT_FIXTURE_URL` to a disposable private HTTPS clone URL. Set `GIT_FIXTURE_BRANCH` to a fresh writable branch seeded with `docs/ops/index.md` and `docs/ops/runbook.md`. The round-trip test rewrites this branch. Set `GIT_FIXTURE_IMAGE=1` if the runbook references a local image, and `GIT_FIXTURE_TIMING=1` to wait through the real coalescing window. Use `GIT_FIXTURE_PROTECTED_BRANCH` for a branch whose receive hook rejects writes, and `GIT_FIXTURE_MATRIX_BRANCH` for a separate readable seed branch. Supply the private CA with `NODE_EXTRA_CA_CERTS`. Run `yarn test server/queues/tasks/GitSyncFixture.test.ts`.

For the benchmark, set `GIT_SYNC_BENCHMARK_URL` and create four disposable writable branches named `bench-github`, `bench-gitlab`, `bench-gitea` and `bench-other` from the seed. Run `yarn test server/queues/tasks/GitSyncSteadyState.test.ts`.

The Features toggle lives in the existing Security settings scene. Initial import admission and terminal-state handling share the ordered dispatcher with subsequent runs. Internal and design-partner workspaces opt in before 1.14. The release default changes at 1.14 for workspaces without a stored preference, preserving explicit opt-outs.
