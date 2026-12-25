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

### Implementation validation on 2026-12-24

The local scope and concurrency test ran on SQLite, PostgreSQL 17.4 and MySQL 8.0.32. It checks direct cross-organization access, denied instance access, three successful grants from four simultaneous requests, stale revision rejection and deletion. Database setup and teardown time are included in the test runner duration, so those numbers cannot be used for SQL latency.

The shared archive test uses a 26 MiB payload and checks an interrupted write followed by a successful download, fixed expiry, revocation and the same response for an unknown token. Chromium exercised the isolated signed-out page with intercepted API responses. The browser test covers fragment removal, header delivery, inert rendering and denial after revocation. It does not measure live handoff performance.

| Criterion | Evidence still needed before rollout |
|---|---|
| SC-001 | Twenty live collections with the specified network fixtures, queue timing, memory and SQL latency |
| SC-002 | Support review of ten actual incident bundles |
| SC-003 | Ten end-to-end large transfers with independent signed-out browsers |
| SC-004 | Four-hour trials on distinct server processes with shared storage |
| SC-005 | Ten unaided administrator observations |
| SC-006 | Ninety days of participating GA case timestamps |

The operator publisher setting accepts a JSON object mapping names to standard base64 public keys. The built-in Grafana Labs Support identity is reserved. No authenticated production key or signed Labs fixture was supplied. Keep the switch off until publisher interoperability and health telemetry for each supported plugin transport have been confirmed. Future Cloud changes require deployment of compatible replicas and release-owner coordination.

The signed-recipe integration test used two service objects with separate boot IDs over the same SQLite database. It checked removal between verification and approval, reapproval after adding the key again, single bundle creation, recovery from an expired lease, manifest access, automatic sharing and one-time claim. The logging test separately used a synthetic clock and checked sink filtering, organization attribution and expiry. Additional tests checked ordered overlapping overrides, boot isolation, stopping without cancelling a scheduled collection, permission loss and successful collection despite a denied share. Live long-running trials remain open.

The implementation uses versioned SQL parent records with embedded link metadata and separate digest indexes. The signed-out page is isolated HTML served directly by the Go service to keep bearer data out of the normal application boot and analytics. It uses streaming where the browser supports a writable file handle and a Blob fallback elsewhere. Health metadata from remote plugins is optional. The test fixtures cover locally captured exchanges and a sanitized plugin response shape, with live transport interoperability still required.
