# Support Center validation guide

Run after implementation from the repository root. Use the pinned Go and Node versions, pnpm, GCC and a disposable Grafana database. See the [contract](contracts/support-center.md) and [state rules](data-model.md).

## Setup

```bash
pnpm install --frozen-lockfile
make gen-feature-toggles
make gen-go
go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/harcapture
(cd pkg/infra/log && go test ./...)
pnpm exec jest --no-watch public/app/features/support-bundles
GF_FEATURE_TOGGLES_ENABLE=supportCenter GF_SUPPORT_BUNDLES_ENABLED=true make run
```

In another shell run `pnpm start`. Open Grafana at localhost port 3000. Use two organizations with distinct admin accounts, an Editor, Viewer, team reader and a Grafana admin. Seed distinct log markers, folders and healthy and failing test sources, including repeated UIDs across orgs. Provide controlled HTTP fixtures for redirects, TLS, timeouts and large safe responses. Use test-only signed recipes and keys from implementation fixtures. Repeat against two processes on separate ports with the same PostgreSQL or MySQL database, shared Grafana secret configuration and identical feature settings. Run `make test-go-integration-postgres` and `make test-go-integration-mysql` with the corresponding test databases.

## Validation scenarios

1. Start with the flag off. Create an instance bundle using an authenticated legacy POST to /api/support-bundles with body `{"collectors":["basic"]}`. Save the download URL. Enable the flag and verify the original bytes, instance ID zero and collector-only submission. Repeat with configured public_keys and verify encrypted download only. Disable the master switch and confirm both workflows close.
2. Create an org bundle, leave the page and return. Inspect defaults, newest-first progress, builder, logs, folder counts, plugin evidence, summary and every HAR exchange. Compare a multi-request health fixture with its recorded sequence. Check missing fields, failed targets, empty sources and short logs. Test blocked redirects, timeout and excess addresses. Invalid submissions create no row. Confirm cross-org direct requests and forbidden roles fail, reader can inspect only and instance results distinguish duplicate UIDs.
3. Seed synthetic secret markers in settings, headers, cookies, URLs, bodies and logs. Inspect decompressed files, copied commands and operational logs for absence. Verify inert rendering and replacement hints. Check failure reasons and denial of incomplete downloads.
4. Race four link creations across replicas. Expect three active. In separate signed-out browsers inspect files and download over 25 MB through two links. Verify independent counts, unchanged expiry and no token redisplay. Revoke on the other replica and retry saved file and download requests. Repeat with sharing disabled, expiry and deletion. Use a fake clock in Go tests to verify retention beyond 72 hours and cleanup after last revocation.
5. Register a test publisher in one org. Verify trust isolation, conflicting names, altered documents, unsupported steps, expiry and removal between preview and Apply. Verify the Labs fixture separately. No rejected approval changes logging or schedules work.
6. Approve two four-hour logger changes and a bundle delayed 240 minutes with sharing. Observe both processes and the run card. Verify one resulting bundle and one claim across replicas. Repeat with overlapping changes, Stop now, worker loss, restart, permission loss and sharing disabled after approval. Check baseline restoration, surviving schedule and separate action failures. Compare metrics and info event counts with operations.
7. Roll back the flag and verify legacy access without exposing new org records. Run the planned browser suite with `pnpm e2e:playwright` against the configured test stack.

## Acceptance record

Record submission-to-downloadable times for 20 runs with five responsive sources and two endpoints each responding within two seconds. Require 19 under one minute. Have support resolve environment, logs and connectivity from the first bundle in 9/10 incidents. Require 10/10 large signed-out handoffs with zero access after invalidation. Require one scheduled result per authorized four-hour trial and correct restoration in every single-node and HA case. Observe 9/10 admins completing handoff unaided and explaining access and expiry. Compare participating case timestamps over the first 90 GA days against the 2.6-day baseline, targeting a median below one day.
