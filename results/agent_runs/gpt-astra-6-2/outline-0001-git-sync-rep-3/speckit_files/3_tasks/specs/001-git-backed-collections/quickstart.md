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
