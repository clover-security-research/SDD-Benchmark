---
description: "Implementation tasks for Support Center"
---

# Tasks: Support Center

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [HTTP contract](contracts/api.md), [recipe contract](contracts/recipes.md) and [validation guide](quickstart.md).

Paths are repository-relative. Model citations use the entity and descriptive field names from the data-model table. Write the listed acceptance tests before their implementation and verify they fail for the missing behavior.

## Phase 1: Setup

- [ ] T001 [P] Register supportCenter off for 13.4 nightly in `pkg/services/featuremgmt/registry.go` and regenerate with make gen-feature-toggles.
- [ ] T002 [P] Add the plan's support_bundles defaults to `conf/defaults.ini` and parse and validate limits, durations, flags and publisher configuration at startup in `pkg/services/supportbundles/supportbundlesimpl/service.go`, preserving enabled, server_admin_only and public_keys.

## Phase 2: Foundational prerequisites

- [ ] T003 Register additive portable tables, uniqueness constraints and lookup indexes for the persisted entities (connectivity evidence lives in archive members) in `pkg/services/sqlstore/migrations/support_center.go` and `pkg/services/sqlstore/migrations/migrations.go`. Implement transactional owner-scoped metadata and generation/chunk access in `pkg/services/supportbundles/supportbundlesimpl/store.go`. Implement data-model.md § Ownership and persistence fields: `Bundle.Existing UID`, `Bundle.owner tuple`, `Bundle.creator ID`, `Bundle.login snapshot`, `Bundle.creation time`, `Bundle.base and effective expiry`, `Bundle.state`, `Bundle.byte length`, `Bundle.encrypted flag`, `Bundle.requested and effective collector IDs`, `Bundle.connectivity selection`, `Bundle.optional run and step ID`, `Bundle.failure category`; `Archive.Bundle UID`, `Archive.assembly generation`, `Archive.ordered binary chunks`, `Archive.total bytes`.
- [ ] T004 Implement route-derived owner and action policy in `pkg/services/supportbundles/supportbundlesimpl/models.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go` per contracts/api.md. Preserve instance policy under both server_admin_only settings, register the share and publisher actions and fixed grants, support delegated readers, and gate new handlers and workers on effective settings. Reject client scope overrides.
- [ ] T005 Extend `pkg/services/supportbundles/interface.go` and `pkg/services/supportbundles/bundleregistry/service.go` with scope, mandatory/default selection, safe multi-member descriptors and an instance-only adapter for legacy callbacks. Classify every collector per FR-03.

## Phase 3: US1 — Collect evidence for one organization (P1, MVP)

**Independent test** — As A's admin collect two sources and two endpoints within 60 seconds. Inspect a seeded failure, logs, summary, HAR and copied request. Check all evidence for credentials and B's markers. B cannot access A's bundle by ID.

- [ ] T006 [P] [US1] Cover organization API scope, roles, pre-enqueue validation, omitted versus empty selections, failure states, download and file denial in `pkg/services/supportbundles/supportbundlesimpl/api_org_test.go` against contracts/api.md.
- [ ] T007 [P] [US1] Exercise disclosure, mandatory files, healthy, failing and non-HTTP targets, redirect limits, timeout, encryption and generation fencing in `pkg/services/supportbundles/supportbundlesimpl/service_bundle_test.go` with synthetic tenant and credential markers.
- [ ] T008 [P] [US1] Cover scope switches, permission-dependent controls, source selection, status and inert HAR details with React Testing Library in `public/app/features/support-bundles/SupportBundles.test.tsx`.
- [ ] T009 [US1] Implement scoped folder and plugin queries in `pkg/services/folder/folderimpl/folder.go` and `pkg/services/supportbundles/supportbundlesimpl/collectors.go`. Include replica identity in basic.json and snapshot the bounded local ring of attributed formatted events admitted at effective levels in `pkg/infra/log/log.go`.
- [ ] T010 [US1] Share the normal scoped plugin health path with `pkg/api/datasources.go`, extend `pkg/services/pluginsintegration/clientmiddleware/http_capture_middleware.go` and `pkg/infra/httpclient/harcapture/support.go` for bounded, sanitized transport capture. Preserve body consumption, instrument opted-in external plugin health results through SDK/IPC, and report unavailable measurements for uninstrumented checks.
- [ ] T011 [US1] Implement bounded concurrent source checks and additional endpoint GETs in `pkg/services/supportbundles/supportbundlesimpl/connectivity.go` using the configured provider and validating outbound policy at initial, resolved and redirected destinations. Enforce FR-07–09 bounds, retain every target outcome and qualify colliding instance UIDs. Implement data-model.md fields: `Connectivity evidence.Bundle`, `Connectivity evidence.target kind`, `Connectivity evidence.source organization and UID or endpoint ordinal`, `Connectivity evidence.sanitized display name`, `Connectivity evidence.result`, `Connectivity evidence.optional HTTP status`, `Connectivity evidence.DNS result`, `Connectivity evidence.IP`, `Connectivity evidence.latency`, `Connectivity evidence.TLS expiry`, `Connectivity evidence.HAR member and entry indexes`.
- [ ] T012 [US1] Build mandatory and selected files in `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go`. Apply per-collector safe schemas, tenant attribution and nine-asterisk setting masking before compression or age encryption. Omit unsafe free text/binary data and sanitize URLs, headers, errors and bodies. Generate verified regular-member manifests and opaque file IDs.
- [ ] T013 [US1] Implement durable pending jobs, fenced claims, safe terminal failures, atomic generation publication and continuous expiry/orphan cleanup in `pkg/services/supportbundles/supportbundlesimpl/service.go` and `pkg/services/supportbundles/supportbundlesimpl/store.go`. Recheck lease, owner and authority at execution. Stream authorized downloads from committed chunks.
- [ ] T014 [US1] Implement organization collector/create/list/download/delete and authenticated manifest/file routes in `pkg/services/supportbundles/supportbundlesimpl/api.go` per contracts/api.md, including stable newest-first metadata, pending-delete conflict, file eligibility and per-action checks.
- [ ] T015 [US1] Extend `public/app/types/supportBundles.ts`, `public/app/features/support-bundles/state/actions.ts` and `public/app/features/support-bundles/state/reducers.ts` with scoped requests, metadata and polling. Invalidate stale results when switching organization.
- [ ] T016 [US1] Wire Administration → Support via `pkg/services/navtree/navtreeimpl/admin.go` and `public/app/routes/routes.tsx`. Implement authorized list, creation, failure and download controls in `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx`.
- [ ] T017 [US1] Build the reusable accessible manifest/text/summary/HAR viewer in `public/app/features/support-bundles/BundlePreview.tsx` and open it from `public/app/features/support-bundles/SupportBundles.tsx`. Render captured strings as text, show unavailable measurements and generate shell-quoted Copy as cURL only from sanitized requests with missing-credential markers.

## Phase 4: US2 — Keep instance-wide support working (P1)

**Independent test** — Seed a pre-upgrade bundle. Verify its original URL returns identical bytes, its owner is instance/0, and an unchanged collector-only POST returns 201 pending. Exercise both flag states and both server-admin policies.

- [ ] T018 [P] [US2] Add SQL-matrix upgrade, repeated import, late legacy writes and deletion-fencing cases in `pkg/services/supportbundles/supportbundlesimpl/store_migration_test.go`.
- [ ] T019 [P] [US2] Cover legacy response states, redirect, attachment names, collector-only requests, full picker/list and denial to organization-only roles in `pkg/services/supportbundles/supportbundlesimpl/api_instance_test.go`.
- [ ] T020 [US2] Implement idempotent org-0 KV import, format-based encryption detection, historical count preservation and UID reconciliation in `pkg/services/supportbundles/supportbundlesimpl/store.go`. Preserve old writers during mixed rollout, cut over after drain, prevent deleted-row resurrection and restrict unverified imports to authorized download.
- [ ] T021 [US2] Adapt existing instance handlers in `pkg/services/supportbundles/supportbundlesimpl/api.go` to preserve flag-off behavior and serve all-scope metadata, full collector descriptors and scoped source references on the upgraded path. Keep legacy archive bytes and redirects.
- [ ] T022 [US2] Wire Server admin → Support and preserve both legacy UI deep links in `pkg/services/navtree/navtreeimpl/admin.go` and `public/app/routes/routes.tsx`. Bind `public/app/features/support-bundles/SupportBundles.tsx` and `public/app/features/support-bundles/SupportBundlesCreate.tsx` to instance capabilities, defaults and source organization IDs.

## Phase 5: US3 — Hand a case to support (P2)

**Independent test** — From two links to a prepared archive over 25 MB, view a HAR signed out and download once. Check count and timestamp, revoke one link across replicas and delete the parent. Retry every saved URL after invalidation.

- [ ] T023 [P] [US3] Test quota races, fixed expiry, retention recomputation, deletion and revocation across connections, disabled sharing and streaming download accounting in `pkg/services/supportbundles/supportbundlesimpl/shares_test.go` against contracts/api.md.
- [ ] T024 [P] [US3] Test one-time URL display, link metadata, capability controls and signed-out file browsing in `public/app/features/support-bundles/SharedBundle.test.tsx`.
- [ ] T025 [US3] Implement transactional issue, independent revoke, parent deletion and cleanup in `pkg/services/supportbundles/supportbundlesimpl/shares.go`. Generate opaque tokens per FR-14, persist only digests, serialize quota checks, recompute effective retention and preserve revoke/cleanup while sharing is disabled. Implement data-model.md fields: `Share grant.ID`, `Share grant.bundle UID`, `Share grant.unique digest`, `Share grant.actor`, `Share grant.optional label`, `Share grant.created`, `Share grant.expires`, `Share grant.revoked`, `Share grant.archive downloads`, `Share grant.last download`.
- [ ] T026 [US3] Implement authenticated share mutations and signed-out file/list/download routes in `pkg/services/supportbundles/supportbundlesimpl/api.go`. Recheck digest, current grant, parent eligibility and settings on every request, enforce uniform public 404s and contract headers, redact bearer paths from request telemetry and update counters only for successful archive downloads.
- [ ] T027 [US3] Add labeled share creation, subpath-aware one-time URL and per-link metadata/revoke controls in `public/app/features/support-bundles/SupportBundles.tsx`. Register the signed-out page in `public/app/routes/routes.tsx` and reuse the preview and streaming download in `public/app/features/support-bundles/SharedBundle.tsx`.

## Phase 6: US4 — Run a signed diagnostic recipe (P2)

**Independent test** — Trust Kestrel L2 in A, preview and apply its four-hour fixture. Check both replicas, one scheduled bundle/link and baseline restoration. Repeat with Stop, overlaps and restart. Invalid, expired, altered or B-only signatures produce zero effects.

- [ ] T028 [P] [US4] Test contracts/recipes.md canonicalization vectors, strict parsing, scope, invalid signatures, trust removal, incompatible steps and zero-effect refusal in `pkg/services/supportbundles/supportbundlesimpl/recipes_test.go`.
- [ ] T029 [P] [US4] Test atomic apply, replica cohorts, restart, overlapping levels, Stop acknowledgement, lost leases, actor permission changes and exactly-once scheduled outputs in `pkg/services/supportbundles/supportbundlesimpl/recipe_worker_test.go` using controlled clocks and SQL-matrix fixtures.
- [ ] T030 [P] [US4] Test paste/upload, verified preview, refusal, countdowns, Stop and one-time pending link handling in `public/app/features/support-bundles/Recipes.test.tsx`.
- [ ] T031 [US4] Implement trust resolution and org-only key management routes in `pkg/services/supportbundles/supportbundlesimpl/publishers.go` and `pkg/services/supportbundles/supportbundlesimpl/api.go`. Use the release-verified Grafana Labs Support key, instance configuration and scoped SQL keys. Validate effective-set conflicts at load, registration and verification. Implement data-model.md fields: `Trusted publisher.Key ID`, `Trusted publisher.full SHA-256 fingerprint`, `Trusted publisher.raw public key`, `Trusted publisher.display name`, `Trusted publisher.trust source`, `Trusted publisher.positive organization ID for tenant keys`.
- [ ] T032 [US4] Implement strict envelope parsing, RFC 8785 canonicalization with a reviewed implementation and standard Go Ed25519 verification in `pkg/services/supportbundles/supportbundlesimpl/recipes.go`. Validate every step per contracts/recipes.md, including actor, scope, logger attribution, expiry, combined endpoint limits, schedule overflow and sharing. Return a side-effect-free plain-language preview.
- [ ] T033 [US4] Add scoped preview, apply, list and idempotent Stop routes in `pkg/services/supportbundles/supportbundlesimpl/api.go`. Revalidate the original document on apply and atomically persist run, cohort, overrides, jobs and reserved digests in `pkg/services/supportbundles/supportbundlesimpl/recipe_store.go`. Return requested URLs once and derive run status from step outcomes. Implement data-model.md fields: `Recipe run.Run UID`, `Recipe run.signed recipe ID`, `Recipe run.content digest`, `Recipe run.verified publisher fingerprint/name/type snapshot`, `Recipe run.actor`, `Recipe run.owner tuple`, `Recipe run.accepted time`, `Recipe run.normalized validated steps`, `Recipe run.status`, `Recipe run.due times`, `Recipe run.output IDs`, `Recipe run.safe failure reasons`; `Scheduled bundle step.Run UID`, `Scheduled bundle step.step ordinal`, `Scheduled bundle step.due time`, `Scheduled bundle step.state`, `Scheduled bundle step.lease owner/generation/deadline`, `Scheduled bundle step.output bundle UID`, `Scheduled bundle step.optional reserved token digest`; `Log override.Run/step ID`, `Log override.scope`, `Log override.named logger`, `Log override.requested level`, `Log override.start/end instants`, `Log override.stop time`, `Log override.deterministic activation sequence`, `Log override.acknowledged replica boot IDs`.
- [ ] T034 [US4] Reconcile intents in `pkg/services/supportbundles/supportbundlesimpl/recipe_worker.go` and resolve effective levels for new and existing loggers in `pkg/infra/log/log.go`. Enforce boot cohort, tenant context, partition-safe local expiry and deterministic overlaps. Await live acknowledgements on Stop, expose partial rollout and restore baseline on restart.
- [ ] T035 [US4] Execute due jobs in `pkg/services/supportbundles/supportbundlesimpl/recipe_worker.go` with renewed scope/action/policy checks, unique outputs and fenced retries. Preserve accepted schedules after Stop or recipe expiry. Activate reserved shares at successful publication in the same transaction and surface permanent failures.
- [ ] T036 [US4] Add Recipes tabs to both workspaces in `public/app/features/support-bundles/SupportBundles.tsx` and implement paste/upload, verified effects, explicit Apply, run countdowns, Stop, pending URLs and scoped publisher management in `public/app/features/support-bundles/Recipes.tsx`. Keep one-time secrets only in transient component state.

## Phase 7: Polish and cross-cutting validation

- [ ] T037 [P] Register FR-25 metrics once in `pkg/services/supportbundles/supportbundlesimpl/metrics.go` following `contribute/backend/instrumentation.md`. Instrument committed operations in `pkg/services/supportbundles/supportbundlesimpl/service.go`, `pkg/services/supportbundles/supportbundlesimpl/shares.go` and `pkg/services/supportbundles/supportbundlesimpl/recipe_worker.go`, including scope duration, bounded collector/publisher labels, anonymous shared downloads and sanitized supportbundle.service info events.
- [ ] T038 [P] Check named controls, focus restoration, keyboard navigation and localized strings in `public/app/features/support-bundles/BundlePreview.tsx`, `public/app/features/support-bundles/Recipes.tsx` and `public/app/features/support-bundles/SharedBundle.tsx`. Run make i18n-extract.
- [ ] T039 Execute `specs/001-support-center/quickstart.md` on SQLite and a two-replica deployment, including SQL matrix suites, Jest and browser flows. Verify SC-01–05, flag-off compatibility, telemetry hygiene and age recipient interoperability. Regenerate Wire if service initialization changed.
- [ ] T040 Stage FR-26 in release order in `pkg/services/featuremgmt/registry.go`: retain the nightly default through compatibility validation, enable 13.5 preview including Cloud on 2027-02-23 and remove the toggle and its call sites for 13.6 GA on 2027-04-20. Regenerate artifacts at each milestone and retain deployment settings.

## Dependencies and parallel execution

Setup → foundation → US1 → {US2, US3} → US4 → polish. US2 and US3 can use prepared fixtures independently after US1. Serialize their edits to shared route and page files. US4 reuses both workspaces and the reservation/activation lifecycle from US3.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T006, T007 and T008 exercise distinct API, archive and UI surfaces. |
| US2 | T018 and T019 cover storage compatibility and the instance HTTP contract independently. |
| US3 | T023 and T024 cover durable grants and viewer behavior in separate suites. |
| US4 | T028, T029 and T030 cover verification, execution and interaction independently. |

## Implementation strategy

Deliver phases 1–3 behind the disabled toggle as the organization collection MVP. Validate the US1 checkpoint before adding instance cutover, public handoff and recipe execution. Keep backend and frontend changes in separate PRs using contracts/api.md as the integration boundary. Exercise each story's checkpoint before release and complete mixed-version and isolation validation before enabling preview.
