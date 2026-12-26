---
description: "Implementation tasks for Grafana Support Center"
---

# Tasks: Support Center

**Input** — [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/support-center.md) and [acceptance scenarios](quickstart.md).

Paths are repository-relative. Each story starts with regression coverage. Write the new-behavior assertions first and verify they expose the missing behavior. Use synctest for time and concurrency, TestIntegration suites for the SQL matrix, and the repository frontend testing conventions for RTL/Jest. A [P] pair can run together once its stated prerequisites are ready.

## Phase 1: Setup

- [X] T001 Register supportCenter off for 13.4 nightly in `pkg/services/featuremgmt/registry.go` and regenerate with `make gen-feature-toggles`. Add the FR-006/008/012/014/018 support settings and defaults in `conf/defaults.ini` and load them alongside existing bundle configuration in `pkg/services/supportbundles/supportbundlesimpl/service.go`.

## Phase 2: Foundation

- [X] T002 [P] Define scoped service inputs, metadata and collector interfaces in `pkg/services/supportbundles/interface.go` and `pkg/services/supportbundles/supportbundlesimpl/models.go`. Derive org from the authenticated route, carry immutable scope and requester to collection, and adapt existing single-file collectors alongside multi-member output.
- [X] T003 [P] Add and register additive dialect-compatible migrations in `pkg/services/sqlstore/migrations/support_center.go` and `pkg/services/sqlstore/migrations/migrations.go` for all seven records in data-model.md, including indexes, uniqueness, staging generations and version guards. Leave legacy KV rows readable in place.
- [X] T004 Implement SQL metadata, staged chunks, leases, fenced publication, deletion and legacy read-through in `pkg/services/supportbundles/supportbundlesimpl/store.go`. Follow [data-model.md](data-model.md) fields `Bundle.UID`, `Bundle.scope`, `Bundle.creator ID/login`, `Bundle.created/finished/normal expiry`, `Bundle.collector IDs`, `Bundle.selected targets`, `Bundle.state`, `Bundle.size`, `Bundle.encryption and manifest versions`, `Bundle.optional originating run ID`, `Bundle.worker lease/version` and [data-model.md](data-model.md) fields `Archive chunk and member.Bundle UID`, `Archive chunk and member.build generation and ordinal`, `Archive chunk and member.bytes`, `Archive chunk and member.normalized member path`, `Archive chunk and member.size`, `Archive chunk and member.media type`. List metadata without loading new archive bytes, preserve combined usage counts and stream committed content from any replica.
- [X] T005 Implement scoped fixed reader, writer and publisher-writer provisioning and authorization in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go` per FR-017–018. Gate expanded grants on all serving replicas supporting scoped handlers, distinguish existing instance delegation, and honor master, org, server-admin and rollout switches before dispatch. Preserve off-flag legacy handlers.
- [X] T006 Implement one collector catalog and selection validator in `pkg/services/supportbundles/bundleregistry/service.go` per FR-003 and the contract. Follow [data-model.md](data-model.md) fields `Collector and result.Stable collector UID`, `Collector and result.authorization scope`, `Collector and result.mandatory/default/available`. Distinguish missing from empty selections, enforce scope on direct input and include mandatory outputs for both scopes.

## Phase 3: US1 — Collect evidence for one organization (P1, MVP)

**Goal and independent test** — In org A, create a bundle with healthy and failing targets. Inspect its summary, traces and eligible logs, download and delete it, and verify org B cannot access its UID. Repeat with all optional collectors deselected.

- [X] T007 [P] [US1] Cover the scoped collection and manifest contract in `pkg/services/supportbundles/supportbundlesimpl/org_api_test.go`, including denied cross-org direct access, selection limits before dispatch, defaults versus empty arrays, encrypted archives and failed builds.
- [X] T008 [P] [US1] Cover picker, lifecycle, summary, file inspection, inert rendering and sanitized copy behavior in `public/app/features/support-bundles/SupportBundles.test.tsx` using RTL.
- [X] T009 [US1] Implement org-filtered basic information, folder and plugin queries and replica-attributed server logs in `pkg/services/supportbundles/supportbundlesimpl/collectors.go` and `pkg/infra/log/support_buffer.go`, adapting existing collector registrations at source. Bound eligible formatted lines after effective-level filtering and before sink fan-out. Preserve existing optional file shapes.
- [X] T010 [US1] Instrument normal CheckHealth calls from `pkg/api/datasources.go` via `pkg/services/pluginsintegration/clientmiddleware/support_capture.go` and `pkg/infra/httpclient/support_capture.go`. Capture actual exchanges without consuming response streams. Propagate opt-in diagnostics via a compatible participating external-plugin interface, exercise a participating transport, and indicate unavailable evidence for opaque checks.
- [X] T011 [US1] Implement bounded source and endpoint probes in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go` following [data-model.md](data-model.md) fields `Collector and result.target kind`, `Collector and result.org`, `Collector and result.datasource UID or endpoint position`, `Collector and result.outcome`, `Collector and result.optional DNS/IP/HTTP/TLS/timing`, `Collector and result.sanitized exchanges`. Validate source eligibility, URL scheme, destination policy and count before dispatch. Apply proxy and destination checks on dial and each redirect, enforce FR-006 deadlines and redirect cap, and emit FR-005–007 HAR files and a summary row even on failure. Bound text capture during reads and distinguish colliding source UIDs.
- [X] T012 [US1] Apply file-specific redaction to every member before tar/gzip and optional age encryption in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Mask matching settings with nine asterisks, omit opaque or credential-bearing material across logs and exchanges, fail closed on unsafe members or mandatory collector failure, and publish only validated members under the existing archive prefix.
- [X] T013 [US1] Expose scoped org list, catalog, create, delete, archive, manifest and exact-member routes in `pkg/services/supportbundles/supportbundlesimpl/api.go` per contract including status codes, persisted encryption suffix and nosniff. Validate before queuing. Deny inspection of encrypted or unmanifested content and serialize deletion with workers.
- [X] T014 [US1] Add org navigation and gated routes in `pkg/services/navtree/navtreeimpl/admin.go`, `public/app/core/navtree/sections/help.navEntry.ts` and `public/app/routes/routes.tsx`. Add scoped DTOs and RTK Query operations in `public/app/types/supportBundles.ts` and `public/app/features/support-bundles/state/supportCenterApi.ts`; isolate and clear caches on org switch.
- [X] T015 [US1] Implement org listing, state polling, creator, size, expiry, share status, download/delete and scoped New bundle picker in `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`. Accept source subsets and additional endpoints and surface failed builds.
- [X] T016 [US1] Build the reusable manifest viewer in `public/app/features/support-bundles/BundleViewer.tsx`: render archived JSON/logs as text, summary rows with explicit unavailable values, and HAR list/details with shell-quoted Copy as cURL per sanitized entry. Read only the selected archive's members.

## Phase 4: US2 — Send a support engineer the evidence (P1)

**Goal and independent test** — Start with a finished fixture. Open two labeled links signed out, inspect and download, revoke one and retry both, then delete the parent and retry direct file and archive URLs.

- [X] T017 [P] [US2] Cover issuance, retention, concurrent cap, successful-download accounting and anonymous route denial across replicas in `pkg/services/supportbundles/supportbundlesimpl/shares_test.go` using the contract, controlled time and SQL fixtures.
- [X] T018 [P] [US2] Cover one-time display, revocation, unavailable links and anonymous inspection without signed-in boot data in `public/app/features/support-bundles/SharedBundle.test.tsx`.
- [X] T019 [US2] Implement transactional creation, listing, revocation and cleanup in `pkg/services/supportbundles/supportbundlesimpl/shares.go` and wire retention into `pkg/services/supportbundles/supportbundlesimpl/store.go` following [data-model.md](data-model.md) fields `Share.ID`, `Share.bundle UID`, `Share.creator`, `Share.sanitized label`, `Share.unique SHA-256 digest`, `Share.created/expires/revoked`, `Share.download count`, `Share.last download`, `Share.optional pending reveal/run owner`. Issue a random 32-byte base64url bearer once, persist only its digest, and serialize cap checks, retention and deletion under the bundle guard.
- [X] T020 [US2] Implement authorized share routes and anonymous shell/manifest/member/download handlers in `pkg/services/supportbundles/supportbundlesimpl/api.go` and `pkg/services/supportbundles/supportbundlesimpl/shared_api.go`. Recheck parent, state, encryption, switches and grant on every request. Enforce uniform unavailable responses, no-store/no-referrer, token masking in access logs/traces, and count only completed archive streams.
- [X] T021 [US2] Add link management and anonymous routing in `public/app/features/support-bundles/BundleShares.tsx`, `public/app/features/support-bundles/SharedBundle.tsx` and `public/app/routes/routes.tsx`. Integrate management into the scoped bundle list, display labels, expiry, creation and download history, and reuse the sanitized viewer in a standalone shell without third-party assets.

## Phase 5: US4 — Diagnose the instance (P1)

**Goal and independent test** — Upgrade with a legacy archive, retrieve its existing URL as server admin and replay a collectors-only creation request. Verify org-only authority cannot use instance operations.

- [X] T022 [P] [US4] Exercise legacy KV archives, old request/response shapes, persisted download suffix, combined listing, role delegation and flag-off fallback in `pkg/services/supportbundles/supportbundlesimpl/legacy_api_test.go`.
- [X] T023 [P] [US4] Cover server navigation, all-scope metadata, instance defaults and off-flag legacy UI in `public/app/features/support-bundles/InstanceBundles.test.tsx`.
- [X] T024 [US4] Wire the existing instance routes to the scoped pipeline in `pkg/services/supportbundles/supportbundlesimpl/api.go`: list all scopes, classify legacy archives, create at org 0, retain ticket URLs, timestamp units and delete responses, and enforce server_admin_only and explicit instance rights.
- [X] T025 [US4] Connect Server admin → Support to instance catalog, picker, viewer and eligible share controls in `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`. Preserve legacy navigation and page behavior when gated off.

## Phase 6: US3 — Gather timed diagnostics (P2)

**Goal and independent test** — Preview and apply a signed four-hour recipe, observe countdown and restored levels, and retrieve exactly one scheduled bundle and share. Repeat with Stop, overlapping overrides, restart, a modified recipe and a publisher trusted only in a different org.

- [X] T026 [P] [US3] Test publisher, verify/apply, status/stop/reveal contracts in `pkg/services/supportbundles/supportbundlesimpl/recipes_test.go` with canonicalization vectors and fixture keys. Cover exact expiry, ambiguous keys, scoped trust, unauthorized effects, all-or-nothing rejection, and concurrent due/stop/reveal across replicas.
- [X] T027 [P] [US3] Cover upload/paste preview, explicit Apply, countdowns, Stop, result, one-time reveal and org trust controls in `public/app/features/support-bundles/Recipes.test.tsx`.
- [ ] T028 [US3] Implement scoped publisher resolution and org publisher CRUD in `pkg/services/supportbundles/supportbundlesimpl/publishers.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go` following [data-model.md](data-model.md) fields `Publisher.Scope`, `Publisher.key ID`, `Publisher.raw Ed25519 public key`, `Publisher.display name`, `Publisher.type`. Load configured instance keys and a release-provisioned authentic Grafana Labs public key; use distinct fixtures for tests.
- [X] T029 [US3] Implement side-effect-free envelope verification and repeated Apply admission checks in `pkg/services/supportbundles/supportbundlesimpl/recipes.go` following [data-model.md](data-model.md) fields `Recipe payload.ID`, `Recipe payload.title`, `Recipe payload.keyId`, `Recipe payload.expiresAt`, `Recipe payload.ordered typed steps` and the signed envelope contract. Use tested RFC 8785 canonicalization and standard Go Ed25519; reject duplicate/unknown fields, invalid deadlines and disallowed steps. Validate the entire union with manual collection and sharing policy.
- [X] T030 [US3] Persist run intent atomically and implement fenced due-worker, Stop and one-time result reveal in `pkg/services/supportbundles/supportbundlesimpl/runs.go` following [data-model.md](data-model.md) fields `Run and step.Run UID`, `Run and step.recipe ID and signed snapshot`, `Run and step.publisher identity/type`, `Run and step.requester`, `Run and step.scope`, `Run and step.applied time/order`, `Run and step.status`, `Run and step.per-step parameters/deadlines`, `Run and step.target replica generations`, `Run and step.due time`, `Run and step.lease/version`, `Run and step.bundle UID`, `Run and step.optional share ID`, `Run and step.stop time/error`. Recheck current authority, trust, targets and sharing at dispatch. Serialize Stop with due claims, publish a single bundle/share across retries and use the owner-bound digest replacement described in research.md.
- [X] T031 [US3] Implement per-replica logging overlays in `pkg/infra/log/support_overrides.go` and reconcile from `pkg/services/supportbundles/supportbundlesimpl/runs.go`. Filter org-aware logging before threshold evaluation, preserve apply ordering, restore on expiry/Stop/restart, and handle logging deadlines independently of collection.
- [X] T032 [US3] Wire scoped recipe verify/apply and run status/stop/reveal in `pkg/services/supportbundles/supportbundlesimpl/api.go` and start reconciliation with service lifecycle in `pkg/services/supportbundles/supportbundlesimpl/service.go`. Return publisher and reviewable steps before Apply, server deadlines, status and result identifiers afterwards.
- [X] T033 [US3] Implement Recipes on both Support pages and org Trusted publishers in `public/app/features/support-bundles/Recipes.tsx`, `public/app/features/support-bundles/TrustedPublishers.tsx` and `public/app/features/support-bundles/state/supportCenterApi.ts`. Support upload/paste, verified publisher, proposed scope and effects, explicit Apply, per-step countdowns, Stop and applying-user link reveal.

## Phase 7: Polish and cross-cutting verification

- [X] T034 [P] Instrument lifecycle operations from `pkg/services/supportbundles/supportbundlesimpl/service.go` with `pkg/services/supportbundles/supportbundlesimpl/metrics.go` per FR-019 and `contribute/backend/instrumentation.md`. Register once, use the specified histogram and unlabeled download counter, bounded collector/scope/publisher dimensions and exactly one sanitized supportbundle.service info event per creation, download, share, deletion and Apply.
- [X] T035 [P] Automate browser journeys in `e2e-playwright/various-suite/support-center.spec.ts` using the two-org fixtures in `specs/001-support-center/quickstart.md`, including signed-out large download, cross-org denial and recipe preview/stop.
- [X] T036 Verify wiring in `pkg/server/wire.go` and regenerate with `make gen-go` if DI changed. Run Go, focused Jest, Playwright and SQLite/PostgreSQL/MySQL acceptance from `specs/001-support-center/quickstart.md`. Check SC-001 timing, >25 MB streaming, four-hour soak, replica contention, telemetry and mixed-version rollback (remove expanded grants before legacy routing, stop overrides and anonymous access).
- [ ] T037 Stage rollout in `pkg/services/featuremgmt/registry.go` with generated toggle artifacts at each release. After acceptance enable 13.5 preview on 2027-02-23 including all Cloud stacks. Remove the flag at 13.6 GA on 2027-04-20 and retain operational switches.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 and US4 → US3 → polish. US4's server compatibility tests and adapter can start once the foundation is ready. Its full UI checkpoint uses US1 collection and US2 sharing. US3 uses the shared collection and share services on both surfaces. Serialize edits to shared API, service and page files.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | Write org API tests alongside picker and viewer tests. |
| US2 | Run SQL share contract test development alongside anonymous UI test development. |
| US4 | Develop legacy handler fixtures alongside server page regression cases. |
| US3 | Develop signature and scheduler cases alongside recipe page tests. |

## Implementation strategy

Deliver the gated backend and frontend in separate PRs. Use US1 as the MVP and demonstrate collection and isolation with the phase 3 fixture. Validate the P1 sharing and instance upgrade checkpoints before the P2 recipe increment. Keep expanded grants disabled through mixed-version rollout until every serving replica enforces scope. The production publisher key is a release input. Complete the cross-replica acceptance runs before preview activation.

## Implementation and acceptance record

- The 13.4 feature defaults to off. Persisting the expanded org grants requires the operator to set `scoped_handlers_ready` after every serving replica supports scoped authorization.
- The scoped pages use `SupportCenterPage.tsx`. The established instance page and create component continue to serve the flag-off route.
- PostgreSQL and MySQL browser acceptance each ran against two independent Grafana processes sharing the same database. The four successful Playwright checks included authentication, org isolation and revocation, a signed-out archive download over 25 MiB from the second replica, and signed recipe preview, Apply and Stop. Each database also passed a due-worker run which produced one archive and one share, with matching run results on both replicas.
- The Go support bundle suite passed with SQLite, PostgreSQL and MySQL. Focused Jest tests covered the picker, instance list, viewer, sharing, publisher management and recipe workflow.
- SC-001 and SC-002 passed with an org admin, a healthy Graphite data source, simulated proxy and identity-provider endpoints, and a deliberately failing endpoint. Collection completed in 0.24 seconds and reported HTTP 200, 200, 200 and 503.
- A local SQLite instance served the same legacy archive across flag-off, flag-on and rollback restarts. On PostgreSQL the anonymous replica recorded exactly two successful share downloads across the two browser handoff cases.
- T028 requires release engineering to supply the authentic Grafana Labs Support Ed25519 public key in the release build variable `GRAFANA_LABS_SUPPORT_RECIPE_PUBLIC_KEY` (base64-encoded raw public key). A test key is trusted only when explicitly registered in a test organization.
- T036 passed its real four-hour soak on 2026-12-26. The PostgreSQL run completed at its 14,400-second deadline, produced one bundle and one share, and had zero remaining active step deadlines. The applying user revealed the link and the other replica served the signed-out download.
- T037 depends on the approved 13.5 preview and 13.6 GA releases on 2027-02-23 and 2027-04-20. The current nightly retains its off-by-default toggle.
