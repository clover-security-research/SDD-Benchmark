---
description: "Implementation tasks for the private plugin catalog and in-app provisioning"
---

# Tasks: Private Plugin Catalog & In-App Provisioning

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and worker contracts](contracts/hub.md) and [quickstart](quickstart.md).

Paths are relative to the repository root. Each [P] marks work that can run alongside the named peer once its prerequisites are ready. Field citations use the entity and field wording of the data-model table, which defines fields in prose. Write the acceptance tests against the contracts first and verify each story through its normal entry points.

## Phase 1 — Setup

- [X] T001 Register the disabled-by-default pluginHub toggle in `pkg/services/featuremgmt/registry.go`, run `make gen-feature-toggles`, and expose deployment configuration for allowed hosts and disconnected operation in `conf/defaults.ini` and `pkg/setting/setting.go`.
- [X] T002 Define deployment interfaces in `pkg/services/pluginhub/adapters.go` and test-only directory, licensing, signer, artifact store, stack identity, clock and audit fixtures in `pkg/services/pluginhub/hubtest/fixtures.go` for the two accounts and four stacks in quickstart.md.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Register additive account-scoped tables, composite foreign keys, uniqueness constraints, UTC timestamps, outboxes and optimistic generations in `pkg/services/sqlstore/migrations/plugin_hub.go` and the migration registry. Exercise tenant joins, uniqueness and transactional recovery in `pkg/services/pluginhub/store_integration_test.go` across SQLite, PostgreSQL and MySQL.
- [ ] T004 [P] Implement authoritative account membership, live entitlement, account enablement, action registration and independent target authorization in `pkg/services/pluginhub/access.go`. Bind Enterprise licensing, Cloud directory and self-managed scoped enrollment through deployment adapters. Deny access if required bindings are absent and allow entitled admins to enable a disabled account.
- [ ] T005 Register the coordinator through `pkg/server/wire.go`, regenerate Wire, and mount the versioned contract in `pkg/api/plugin_hub.go` with per-handler gates, scoped lookups, stable safe error codes, HTTP statuses and correlation IDs. Verify disabled and OSS paths preserve ordinary local plugin behavior.
- [ ] T006 Implement transactional audit/outbox writes, sanitized denial and failure events, idempotent delivery and operator-only reads in `pkg/services/pluginhub/audit.go`. Use this writer for all subsequent mutations and automated attempts. [data-model.md](data-model.md) — `Audit and adoption facts.actor or worker`, `Audit and adoption facts.account`, `Audit and adoption facts.action`, `Audit and adoption facts.release version/revision`, `Audit and adoption facts.stack`, `Audit and adoption facts.outcome`, `Audit and adoption facts.correlation`, `Audit and adoption facts.time`.

## Phase 3 — US1 · Publish a private build for review (P1, MVP)

**Goal and independent test.** Submit two private panel versions under an author identity. A separate curator sees first-release evidence and then a diff. Only the exact approved revisions become eligible. Exercise direct requests with each identity.

- [ ] T007 [P] [US1] Cover settings, key management, submissions, entry reads and idempotent decisions from contracts/hub.md, including stale digests, changed evidence, tenant isolation and direct unauthorized approval in `pkg/services/pluginhub/review_test.go`.
- [ ] T008 [P] [US1] Cover first-release and successor evidence, member visibility and restricted actions in `public/app/features/plugins/admin/pages/HubReview.test.tsx`.
- [ ] T009 [US1] Implement admin settings with If-Match and idempotent key bootstrap, rotation, terminal withdrawal, authenticated public ring refresh and rollback-protected local import in `pkg/services/pluginhub/trust.go` and expose the settings/key/trust routes in `pkg/api/plugin_hub.go`. [data-model.md](data-model.md) — `Account policy.account`, `Account policy.Enabled`, `Account policy.allowed HTTPS origins`, `Account policy.artifact-store origin`, `Account policy.internal_plugin_ids`, `Account policy.concurrency limit`, `Account policy.policy generation`. [data-model.md](data-model.md) — `Trust key.account`, `Trust key.fingerprint`, `Trust key.Public key`, `Trust key.signing-service handle`, `Trust key.creation and withdrawal times`, `Trust key.preferred-for-signing flag`.
- [ ] T010 [US1] Implement the shared source-policy transport in `pkg/services/pluginhub/fetch.go` for submissions and later stack acquisition. Enforce provenance-specific HTTPS origins, validated resolved addresses with checked-address dialing, per-hop redirect checks, origin-scoped credentials, request size limits and local-only operation.
- [ ] T011 [US1] Implement account signing via non-exportable handles and submission of new or pre-signed private builds in `pkg/services/pluginhub/submission.go`. Validate plugin.json against the signed inventory, capture immutable evidence including template revision, and require legacy internal IDs to pass signing and review. [data-model.md](data-model.md) — `Entry.account`, `Entry.plugin ID`, `Entry.canonical semver`, `Entry.immutable release revision`, `Entry.Provenance`, `Entry.signature level`, `Entry.source`, `Entry.archive digest`, `Entry.signed manifest bytes/digest`, `Entry.signer`, `Entry.signed account and roots`, `Entry.normalized unique file paths/checksums`, `Entry.asset locations`, `Entry.requested permissions`, `Entry.optional template revision`.
- [ ] T012 [US1] Implement first-release summaries, diffs, digest/generation checks, atomic supersession, historical decisions and revocation in `pkg/services/pluginhub/review.go`. Commit approval with durable fan-out intent and the opt-in snapshot in one transaction. [data-model.md](data-model.md) — `Review decision.revision`, `Review decision.sequence`, `Review decision.Submitted → approved → revoked`, `Review decision.authenticated reviewer`, `Review decision.time`, `Review decision.digest of complete evidence`.
- [ ] T013 [US1] Implement paginated member list/detail, submission and curator decision handlers in `pkg/api/plugin_hub_catalog.go`. Merge local private and upstream public metadata with explicit provenance, protect private assets, and represent uncached public content as unavailable offline.
- [ ] T014 [US1] Add same-origin Hub queries in `public/app/features/plugins/admin/hubApi.ts` and a member-readable catalog/review route in `public/app/features/plugins/admin/pages/HubReview.tsx`. Integrate browse, submission, evidence, authorized decisions and admin trust/source controls with the existing catalog routes. Keep private and offline details, media and tracking local and preserve the existing admin experience when disabled.

## Phase 4 — US2 · Install an approved release across stacks (P1)

**Goal and independent test.** Seed approved private and public panels. Verify automatic deployment only to enrolled targets, manual deployment to the other authorized stack, normal panel use, and zero private reads or state changes from another account.

- [ ] T015 [P] [US2] Exercise provisioning, install idempotency, rollout reads/retry, claims, renewals, results, concurrency and loss of authority against contracts/hub.md in `pkg/services/pluginhub/fleet_integration_test.go`. Use separate identities and interrupt a partially successful rollout.
- [ ] T016 [P] [US2] Cover cold, cached and startup loads, source restrictions before each connection, completeness, archive limits, signer separation, signed roots and key withdrawal in `pkg/services/pluginsintegration/pipeline/hub_test.go` with local fixtures from quickstart.md.
- [ ] T017 [P] [US2] Cover public/private install eligibility, opt-in controls and per-target status in `public/app/features/plugins/admin/pages/HubInstall.test.tsx`.
- [ ] T018 [US2] Implement authenticated stack enrollment, target-org binding, opt-in delegation and opt-out cancellation in `pkg/services/pluginhub/enrollment.go`. [data-model.md](data-model.md) — `Stack registration.account`, `Stack registration.stack`, `Stack registration.Authenticated worker identity`, `Stack registration.installation root URL`, `Stack registration.target org/namespace`, `Stack registration.provisioning opt-in`, `Stack registration.generation`.
- [ ] T019 [US2] Implement snapshot fan-out, exact manual install idempotency, concurrency-capped claims, renewal, attempt history and retries in `pkg/services/pluginhub/queue.go`. Recheck current delegation at claim and serialize short-lived activation grants with policy changes. [data-model.md](data-model.md) — `Rollout, target and attempt.Approval time`, `Rollout, target and attempt.frozen eligible target set`, `Rollout, target and attempt.desired generation`, `Rollout, target and attempt.status`, `Rollout, target and attempt.lease/fencing token`, `Rollout, target and attempt.safe error code`, `Rollout, target and attempt.attempt count`, `Rollout, target and attempt.timestamps`.
- [ ] T020 [US2] Implement target provisioning, install, operation reads, curator rollout reads/retry and authenticated worker routes in `pkg/api/plugin_hub_deployment.go` per contracts/hub.md. Bind responses and activation authority to the assigned target, org, digest, fence and generation.
- [ ] T021 [US2] Stage archives and manifest-listed assets outside discovery via the shared transport in `pkg/plugins/manager/hub_staging.go`. Enforce file-count/expansion limits and confined unique regular paths, verify cached and fresh content, and publish only a complete read-only generation.
- [ ] T022 [US2] Verify reviewed digest, signed inventory, identity, account, root URL and current provenance-specific key ring via the established signature pipeline in `pkg/services/pluginsintegration/pipeline/hub.go`. Gate discovery, static assets and backend startup on this verification for every Hub load, including restart and disconnected mode.
- [ ] T023 [US2] Implement fenced, journaled activation and restart recovery in `pkg/services/pluginhub/activation.go`. Reject unrelated ID collisions, serialize target visibility changes, restore only an eligible prior generation after failure, and record success after runtime observation. [data-model.md](data-model.md) — `Desired installation.account`, `Desired installation.stack`, `Desired installation.plugin`, `Desired installation.Selected revision`, `Desired installation.generation`, `Desired installation.active and prior generation/digests`, `Desired installation.observed version`, `Desired installation.last outcome`.
- [ ] T024 [US2] Connect stack worker lifecycle, renewal, recovery and observed result reporting to `pkg/services/pluginsintegration/hub_worker.go` and `pkg/server/wire.go`; regenerate Wire. Verify backend contracts and offline operation before frontend rollout.
- [ ] T025 [US2] Connect target selection, one-action install, fleet opt-in, active version, outstanding/failed targets and authorized retry to same-origin endpoints in `public/app/features/plugins/admin/pages/HubInstall.tsx` and `public/app/features/plugins/admin/hubApi.ts`.

## Phase 5 — US3 · Install a preconfigured data source (P2)

**Goal and independent test.** Preview a reviewed template, install once and query its fixture through a dashboard. Verify one managed UID, ordinary query permissions, zero manual credential entries and zero sentinel values across the quickstart read and telemetry surfaces.

- [ ] T026 [P] [US3] Test typed template submission, approval digest changes on secret-only edits, redacted list/detail and scoped credential delivery against the HTTP and worker contracts in `pkg/services/pluginhub/template_test.go`.
- [ ] T027 [P] [US3] Exercise one-action provisioning, destination binding, UID collisions, failure recovery and idempotent retry through the data-source service in `pkg/services/pluginhub/template_integration_test.go`.
- [ ] T028 [P] [US3] Cover authorized write-only submission and member preview before and after install in `public/app/features/plugins/admin/pages/HubTemplate.test.tsx`.
- [ ] T029 [US3] Add typed template capture, immutable namespaced secret versions using Grafana Secrets Manager envelope encryption, redacted previews and evidence diffs to submission/review in `pkg/services/pluginhub/template.go`. Reject secrets in public settings and resolve credentials only for authenticated, encrypted delivery to the assigned provisioning identity and approved destination. [data-model.md](data-model.md) — `Template.account`, `Template.immutable revision`, `Template.Plugin type`, `Template.approved destination`, `Template.auth mode`, `Template.permitted nonsecret settings`, `Template.write-only field names`, `Template.opaque versioned secret references`.
- [ ] T030 [US3] Extend the activation journal and visibility gate in `pkg/services/pluginhub/activation.go` to stage and atomically apply the managed org-scoped data source through `pkg/services/datasources/hub.go`. Preserve UID and permissions on retry/update, reject ownership conflicts, and recover plugin and settings together. Enforce the reviewed destination/credential pairing in ordinary edit, proxy and redirect paths. [data-model.md](data-model.md) — `Desired installation.template-owned data-source UID`.
- [ ] T031 [US3] Integrate typed write-only inputs and destination, auth mode and secret-presence preview in `public/app/features/plugins/admin/pages/HubTemplate.tsx` with review and install screens. Apply settings through the existing install action.

## Phase 6 — US4 · Keep routine updates flowing around a pin (P2)

**Goal and independent test.** Start with two installed panels and pin one. Approve a minor update, verify only the unpinned target advances, then unpin and reconcile. Inject a failed update and verify the prior eligible version still serves.

- [ ] T032 [P] [US4] Test pin PUT/DELETE authorization and generation conflicts, compatible/prerelease selection, revocation races, failed verification and restart using synctest and fixture time in `pkg/services/pluginhub/reconcile_test.go`.
- [ ] T033 [P] [US4] Test version selection, pin removal, observed state and safe failure reasons in `public/app/features/plugins/admin/pages/HubPin.test.tsx`.
- [ ] T034 [US4] Implement authorized pin selection/removal, generation changes and immediate eligibility recheck via `pkg/api/plugin_hub_deployment.go` and `pkg/services/pluginhub/pins.go`. Revalidate approval and trust independently of the pin. [data-model.md](data-model.md) — `Desired installation.optional pin`.
- [ ] T035 [US4] Schedule durable recurring reconciliation in `pkg/services/pluginhub/reconcile.go`. Select the highest eligible approved semver within the installed major and selected prerelease line, allow explicit approved major moves, and use the existing fenced worker for deployment. Audit outcomes and persist lag intervals through activation or observation.
- [ ] T036 [US4] Integrate authorized pin/unpin controls, desired and active versions and update status in `public/app/features/plugins/admin/pages/HubPin.tsx` and the target install view.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T037 [P] Implement local operator aggregates and bounded, once-registered metrics in `pkg/services/pluginhub/metrics.go` per `contribute/backend/instrumentation.md`. Capture GA denominator and first publication, same-cohort baseline/day-90 unsigned allowance, approval-to-last-success with pending ages, unpinned p90 lag including outstanding work, install counts and pinned/installed coverage. Keep private identifiers local. [data-model.md](data-model.md) — `Audit and adoption facts.first publication`, `Audit and adoption facts.GA cohort`, `Audit and adoption facts.unsigned-setting baseline/follow-up`, `Audit and adoption facts.eligibility intervals`, `Audit and adoption facts.successful activation times`.
- [ ] T038 [P] Write the enablement and operations guide in `docs/sources/administration/plugin-management/plugin-hub.md` following docs/AGENTS.md. Cover onboarding a legacy build, role delegation, trusted sources, rotation/withdrawal, local trust imports, opt-in and concurrency, preview, pins and recovery after partial rollout.
- [ ] T039 Build and register the adoption dashboard in `grafana-mixin/dashboards/dashboards.libsonnet` using the operator aggregates. Check SC-001 through SC-004 denominators, thresholds, incomplete targets and elapsed ages against a controlled clock in `pkg/services/pluginhub/metrics_test.go`.
- [ ] T040 Run backend, database-matrix and frontend checks in `specs/001-plugin-hub/quickstart.md` and automate its end-to-end journeys in `e2e-playwright/plugin-hub.spec.ts`. Exercise dashboard query access, redaction and disconnected use with zero external requests. Verify production bindings and AppSec readiness against plan.md before GA.

## Dependencies and execution order

Setup → foundation → US1 → US2 → {US3, US4} → final validation. US2 can test from seeded approvals. US3 and US4 can test from seeded installations and integrate independently after US2. Deliver backend contracts before each separate frontend change. Serialize shared API, route and activation edits.

## Parallel execution examples

| Story | Work that can proceed together after prerequisites |
|---|---|
| US1 | Review service contract tests and React review tests |
| US2 | Coordinator contract tests, loader fixture tests and install UI tests |
| US3 | Template contract tests, data-source integration tests and preview UI tests |
| US4 | Reconciliation contract tests and pin UI tests |

## Implementation strategy

Deliver setup, foundation and US1 as the review MVP. Demonstrate independent decisions for two private releases before enabling deployments. Add US2 for the first runnable panel installation, then validate US3 and US4 separately. Close with disconnected acceptance, adoption measurements and the rollout gates in plan.md.

## Implementation checkpoint

T001–T003 passed, including the tenant persistence tests on SQLite, PostgreSQL and MySQL. T004 has working fixture-backed authorization and an Enterprise licensing adapter. The production account directory and scoped enrollment bindings belong to the deployment integration. This checkout has only the OSS injector. The Enterprise server build cannot resolve the edition-provided initialization functions, including Initialize and InitializeRoutesLoader. Keep production access denied when these bindings are absent. T004 and dependent tasks remain open.
