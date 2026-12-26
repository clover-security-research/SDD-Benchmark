---
description: "Implementation tasks for the account-scoped Plugin Hub"
---

# Tasks: Private Plugin Catalog & In-App Provisioning

Use [the plan](plan.md), [the specification](spec.md), [the API and worker contract](contracts/hub.md), [the research decisions](research.md) and [the acceptance run](quickstart.md). Paths are repository-relative. A field citation uses the record and field labels from [the data model](data-model.md).

## Phase 1 — Setup

- [X] T001 Register the disabled-by-default pluginHub flag in `pkg/services/featuremgmt/registry.go` and regenerate its outputs with `make gen-feature-toggles`.
- [X] T002 Establish the two-account, two-independent-stack test fixture in `pkg/services/pluginhub/testfixture/fixture.go` with separate databases, canonical origins, identities, synthetic signer, secrets, source and query endpoint as specified in quickstart.md.

## Phase 2 — Foundation

- [X] T003 [P] Register independent submit and curate grants alongside target-scoped install in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`.
- [X] T004 [P] Implement additive account-qualified tables, composite foreign keys, slot/operation uniqueness, rollout snapshots, leases and activation journals in `pkg/services/sqlstore/migrations/plugin_hub.go`. Register them in `pkg/services/sqlstore/migrations/migrations.go`, update migration expectations and verify the SQLite/MySQL/PostgreSQL matrix.
- [X] T005 Implement policy CAS, deployment-backed account membership, stack resolution, licensing, scoped grants and capability checks in `pkg/services/pluginhub/authority.go`. Deny missing bindings, keep enablement admin-only and require compatible workers/loaders across serving replicas before enrollment. Implement the definitions in [data-model.md](data-model.md) for `Account policy.Account ID`, `Account policy.enabled flag`, `Account policy.connected/local mode`, `Account policy.selected private signer`, `Account policy.allowed source origins`, `Account policy.first-party inventory`, `Account policy.positive concurrency limit (default 5)`, `Account policy.policy revision`.
- [X] T006 Implement transaction-bound decision and outcome audit writes in `pkg/services/pluginhub/audit.go` including safe failed-attempt records and automation identities. Implement the definitions in [data-model.md](data-model.md) for `Audit event.Account`, `Audit event.optional stack`, `Audit event.plugin`, `Audit event.version/revision`, `Audit event.actor or automation identity`, `Audit event.action`, `Audit event.outcome`, `Audit event.timestamp`, `Audit event.operation ID`.
- [ ] T007 Wire Enterprise co-located and Cloud deployment-provided authority, signer, licensing and stack identity adapters in `pkg/server/wire.go` and regenerate Wire. Register gated routes in `pkg/api/api.go` with common allowlisted responses and the visibility, conflict and validation errors from contracts/hub.md in `pkg/api/plugin_hub.go`.

## Phase 3 — US1 · Submit an internal build (P1, MVP)

**Goal.** A member can inspect an author's signed submission before it becomes installable.

**Independent test.** Submit to enabled account A, inspect identity/version/signer/status as a member, deny installation, and return 404 for B's direct release and template reads.

- [ ] T008 [P] [US1] Write signing, settings, key lifecycle, submit and member-read contract tests in `pkg/api/plugin_hub_catalog_test.go`, covering disabled/unentitled access, independent grants, redaction and the independent test.
- [ ] T009 [P] [US1] Write catalog, trust-settings and submission interaction tests in `public/app/features/plugins/admin/hub/HubCatalog.test.tsx`, including colliding publisher IDs and member capabilities.
- [ ] T010 [US1] Implement admin settings, host registration, private signer selection/rotation, dependent release and stack lookup, retirement and immediate revocation in `pkg/services/pluginhub/trust.go`. Refresh Grafana keys only in connected mode via keyretriever and support offline admin import. Implement the definitions in [data-model.md](data-model.md) for `Publisher and key.Account`, `Publisher and key.publisher`, `Publisher and key.source class`, `Publisher and key.stable authority ID`, `Publisher and key.key fingerprint`, `Publisher and key.verification material`, `Publisher and key.protected signing handle`, `Publisher and key.activation and retirement timestamps`, `Publisher and key.trust state`.
- [ ] T011 [US1] Implement pre-contact origin, scheme, resolved-address and network checks with address-bound connections, per-origin credentials, redirect revalidation and local-only source policy in `pkg/services/pluginhub/source.go` for archives and external assets.
- [ ] T012 [US1] Implement bounded staging and signed inventory verification in `pkg/services/pluginhub/stage.go` using `pkg/plugins/manager/signature/hub.go` for explicit source trust, identity/version and target-origin checks. Reject unsafe/duplicate/link paths, unsupported types, expansion over limits, missing/extra files and unsigned or mismatched assets. Derive evidence from verified bytes and retain signed roots for target checks. Implement the definitions in [data-model.md](data-model.md) for `Manifest evidence.Release`, `Manifest evidence.signed identity/version`, `Manifest evidence.signature class`, `Manifest evidence.signer`, `Manifest evidence.signed root URLs`, `Manifest evidence.normalized file and external asset inventory with hashes`, `Manifest evidence.parsed plugin type`, `Manifest evidence.permission declarations`.
- [ ] T013 [US1] Implement immutable reviewed defaults and versioned account-scoped GSM SecureValues in `pkg/services/pluginhub/template.go`. Expose only approved ordinary fields and credential presence, and clean up failed submissions safely. Implement the definitions in [data-model.md](data-model.md) for `Template.Release revision`, `Template.target data-source type`, `Template.URL/authentication mode`, `Template.validated ordinary fields`, `Template.protected credential references`, `Template.field-presence map`.
- [ ] T014 [US1] Implement signing of validated account-owned evidence, immutable private submission and paginated public federation via the existing repository client in `pkg/services/pluginhub/catalog.go`. Preserve provenance and sanitized original locator through local mirroring, distinguish lineages and create new submitted revisions for any evidence/template change. Implement the definitions in [data-model.md](data-model.md) for `Catalog release.Opaque ID`, `Catalog release.source class`, `Catalog release.authority`, `Catalog release.publisher`, `Catalog release.plugin ID`, `Catalog release.exact semver`, `Catalog release.original locator`, `Catalog release.immutable submission revision`, `Catalog release.manifest digest`, `Catalog release.template revision`, `Catalog release.submitter/time`.
- [ ] T015 [US1] Implement settings, key management, signatures and release submit/list/detail handlers in `pkg/api/plugin_hub_catalog.go` per contracts/hub.md, with safe template previews, capabilities and transactional submission audit.
- [ ] T016 [US1] Deliver the member route before the dynamic plugin ID route in `public/app/features/plugins/admin/routes.tsx`, Hub RTK Query endpoints in `public/app/features/plugins/admin/hub/api.ts` and gated catalog, submit and account-admin settings views in `public/app/features/plugins/admin/hub/HubCatalog.tsx`. Use opaque IDs, display publisher/source, signer, original location and review state, and expose key dependencies before retirement.

## Phase 4 — US2 · Review once for the account (P1)

**Goal.** Curators can decide on one immutable revision using its verified contents.

**Independent test.** Seed a prior approval and a submitted successor. Check first-release and successor views, approve as curator, and verify a submitter cannot change the decision.

- [ ] T017 [P] [US2] Cover approve/revoke and review-detail contracts in `pkg/api/plugin_hub_review_test.go`, including stale digest, duplicate approval, terminal revocation and enrolled-target snapshot.
- [ ] T018 [P] [US2] Cover first-release, successor diff and curator-only controls in `public/app/features/plugins/admin/hub/HubReview.test.tsx`.
- [ ] T019 [US2] Implement lineage-scoped last-approved diffs of verified manifest, files/assets, permissions (including unknowns) and template changes in `pkg/services/pluginhub/diff.go`.
- [ ] T020 [US2] Implement digest/revision-checked review transitions in `pkg/services/pluginhub/review.go`. Atomically persist decision, actor, audit and bounded rollout intent for the approval-time enrollment snapshot. Invalidate queued eligibility and mark affected installations on release or signer revocation. Implement the definitions in [data-model.md](data-model.md) for `Review and rollout.Release revision`, `Review and rollout.decision`, `Review and rollout.actor/time`, `Review and rollout.approved evidence digest`, `Review and rollout.prior approval for diff`, `Review and rollout.rollout ID`, `Review and rollout.eligible enrolled targets`, `Review and rollout.approval time`.
- [ ] T021 [US2] Implement review-detail and decision handlers in `pkg/api/plugin_hub_review.go` and integrate the decision, approver and evidence diff into the release view via `public/app/features/plugins/admin/hub/HubReview.tsx` after the backend contract lands.

## Phase 5 — US3 · Install a configured plugin (P1)

**Goal.** An authorized stack can use a verified release and its reviewed defaults in one install action.

**Independent test.** Seed an approved data source, enroll only one stack, manually install on the other and query from a dashboard. Invalid deliveries leave the last eligible generation usable and expose no candidate or credential.

- [ ] T022 [P] [US3] Cover enrollment, install, list/status and authenticated worker claim/heartbeat/complete contracts in `pkg/api/plugin_hub_install_test.go`, including foreign stacks, stale intents, unenrollment and target-bound secret access.
- [ ] T023 [P] [US3] Exercise two-stack deployment, quota, stale leases, restart, replica fencing, key/release revocation, archive and asset rejection, zero disallowed destination contacts, rollback and redaction via `pkg/services/pluginhub/deployment_test.go` using the quickstart fixtures, SQL matrix and synctest.
- [ ] T024 [P] [US3] Cover one-action preview/install and a working dashboard query without secret re-entry in `e2e-playwright/plugin-hub-install.spec.ts` (SC-005).
- [ ] T025 [US3] Implement enrollment and manual exact-revision intent CAS in `pkg/services/pluginhub/installation.go`. Resolve account/stack/org, preserve selected authority and managed UID, invalidate disabled delegations and reject ambiguous or unmanaged collisions. Implement the definitions in [data-model.md](data-model.md) for `Stack policy and installation.Account`, `Stack policy and installation.stack`, `Stack policy and installation.plugin ID (unique slot)`, `Stack policy and installation.organization/config binding`, `Stack policy and installation.selected source and authority`, `Stack policy and installation.enrollment`, `Stack policy and installation.desired revision`, `Stack policy and installation.optional exact pin`, `Stack policy and installation.active and previous generation`, `Stack policy and installation.status`, `Stack policy and installation.monotonically increasing intent revision`.
- [ ] T026 [US3] Implement durable idempotent operations and bounded approval fan-out in `pkg/services/pluginhub/queue.go`. Claim transactionally under account quota, heartbeat, expire/reclaim with backoff and fence superseded completions. Expose pending and terminal outcomes independently per target. Implement the definitions in [data-model.md](data-model.md) for `Deployment operation.Account`, `Deployment operation.stack slot`, `Deployment operation.desired revision and intent revision (unique)`, `Deployment operation.actor`, `Deployment operation.origin`, `Deployment operation.queued/claimed/final state`, `Deployment operation.attempt count`, `Deployment operation.lease/deadline`, `Deployment operation.fencing token`, `Deployment operation.timestamps`, `Deployment operation.safe failure code`.
- [ ] T027 [US3] Implement mutually authenticated claim, heartbeat, completion and apply-time secret delivery in `pkg/services/pluginhub/worker.go`. Recheck target delegation, verify all staged bytes and signed private origin for this runtime, prefetch verified assets outside discovery and disallow recursive unreviewed dependencies.
- [ ] T028 [US3] Prepare and restore encrypted stack configuration through the data-source service in `pkg/services/pluginhub/provision.go`. Bind secret resolution to the authorized target, template revision, org and managed UID, replay idempotently and redact reads/errors.
- [ ] T029 [US3] Coordinate private preparation, exact-candidate initialization, replica readiness, stale replica fencing and journaled publication in `pkg/services/pluginhub/activation.go`. Recheck trust, approval, binding, pin and lease at commit. Recover before serving and restore only eligible previous files/configuration on failure.
- [ ] T030 [US3] Integrate published-generation checks at registry lookup, plugin load/backend start, asset serving and data-source access through `pkg/plugins/manager/loader/loader.go`, `pkg/api/plugins.go` and `pkg/services/datasources/service/datasource.go`. Serve verified local bytes only, fail closed on unavailable authority, disabled Hub or revoked managed loads (including cached/restarted replicas), and preserve the legacy unmanaged lifecycle.
- [ ] T031 [US3] Implement target-scoped enrollment, install and installation/operation status endpoints in `pkg/api/plugin_hub_install.go`. Wire scheduling and worker startup through `pkg/server/wire.go`, regenerate Wire and report success only after published generation acknowledgement.
- [ ] T032 [US3] Deliver safe defaults preview, install action, enrollment control and per-stack active/desired version, affected status and outcomes in `public/app/features/plugins/admin/hub/HubInstallation.tsx`, connected to the catalog via `public/app/features/plugins/admin/hub/api.ts`.

## Phase 6 — US4 · Control fleet updates (P2)

**Goal.** Stack owners control exact pins and major upgrades while eligible stacks advance independently.

**Independent test.** Seed two stacks at 1.0.0, pin one and approve 1.1.0. Only the unpinned stack advances. Reject a foreign installer, unpin as owner and converge. Moving to 2.0.0 requires explicit selection.

- [ ] T033 [P] [US4] Test pin/unpin CAS and target permissions in `pkg/api/plugin_hub_pin_test.go` including revoked pins and explicit major selection.
- [ ] T034 [P] [US4] Test concurrent pin changes, missed approvals, offline retries, prerelease exclusion, conflicting revisions and stable lineage through authorized key rotation in `pkg/services/pluginhub/reconcile_test.go` using synctest.
- [ ] T035 [US4] Implement hourly reconciliation and event-driven selection in `pkg/services/pluginhub/reconcile.go`. Choose the newest eligible stable approval in the active major, apply the research.md first-install rule, require explicit selection on ties and reuse fenced installation operations, audit and retry.
- [ ] T036 [US4] Implement exact eligible pin selection, immediate reconciliation and unpin CAS in `pkg/api/plugin_hub_pin.go` through the installation service. Preserve explicit authorized major/prerelease install by revision. Register the sweep via `pkg/server/wire.go` and regenerate Wire.
- [ ] T037 [US4] Add pin, unpin and explicit major selection controls with capability-aware feedback to `public/app/features/plugins/admin/hub/HubInstallation.tsx` and verify the story's two-stack transitions in `public/app/features/plugins/admin/hub/HubInstallation.test.tsx`.

## Phase 7 — Polish and rollout

- [ ] T038 Implement bounded publication, approval, install, rollout completion/pending/failure, pin coverage and eligible update lag metrics in `pkg/services/pluginhub/metrics.go` following `contribute/backend/instrumentation.md`. Persist GA/adoption cohort denominators and day-90 unsigned-setting prevalence, export only permitted aggregates and disable all external reporting at the exporter in local mode.
- [ ] T039 [P] Ship a provisionable dashboard in `grafana-mixin/dashboards/plugin-hub.json` with SC-001–004 cohorts, coverage exclusions, completed median rollout latency, outstanding/failed rollouts, p90 update lag and pin coverage. Validate with seeded 90-day data and a local-only datasource.
- [ ] T040 [P] Write the admin enablement, trust, enrollment, revocation, offline setup and recovery guide in `docs/sources/administration/plugin-management/plugin-hub.md` following `docs/AGENTS.md`. Explain replica prerequisites, disable/rollback behavior and restoration of compatible binaries.
- [ ] T041 Execute `specs/001-plugin-hub/quickstart.md` including SQL matrix, browser, multi-stack restart and zero-egress checks. Record preview evidence and scheduled AppSec decision before GA; distinguish historical 11.5 preview, 11.6 Enterprise GA and phased Cloud rollout targets from actual readiness.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → rollout. This is the delivery order. Seed earlier story outputs for independent acceptance. US2 produces rollout intent that US3 consumes; US4 reuses US3's fenced worker. Within a phase, write the listed tests first, confirm the expected failure and run them again after integration.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | Catalog API and React interaction tests use separate fixtures and files. |
| US2 | Review handler tests and review component tests can proceed together. |
| US3 | Install contract, worker integration and browser suites can be authored independently. |
| US4 | Pin API tests and scheduler tests can proceed together. |

## Implementation strategy

Deliver phases 1–3 as the submission MVP. Validate member visibility, account isolation and submitted status before adding review. Deliver review, configured installation and fleet updates as successive increments, each with its independent test. Within each increment land additive backend changes behind the disabled flag first, then deliver frontend changes in a separate PR. Complete the rollout checks before enabling GA.

## Implementation checkpoint

T001–T006 passed focused checks for feature generation, stack isolation, plugin grants, policy updates and transactional audit. The Hub schema was applied to SQLite, PostgreSQL 17.4 and MySQL 8.0.32. The migration ID golden test passed.

T007 is partially implemented. The shared HTTP server accepts a deployment adapter and gates account settings on the deployment flag, entitlement and account-admin authority. Missing bindings leave the routes unavailable. OSS Wire generation passed. Enterprise Wire generation failed because this checkout lacks the edition provider sets from the Enterprise overlay. The Enterprise-tagged server build also failed on missing injector functions. The catalog, deployment worker and acceptance scenarios remain pending.
