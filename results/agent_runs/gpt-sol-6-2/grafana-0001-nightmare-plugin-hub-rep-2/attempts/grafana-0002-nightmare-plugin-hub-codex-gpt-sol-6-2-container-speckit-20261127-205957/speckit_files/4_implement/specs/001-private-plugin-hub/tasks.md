---
description: "Implementation tasks for Private Plugin Catalog & In-App Provisioning"
---

# Tasks: Private Plugin Catalog & In-App Provisioning

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/hub.md), and [quickstart](quickstart.md).

**Format** — Sequential IDs identify checklist tasks. [P] marks work that can overlap in separate files once its prerequisites are complete. [US1] through [US4] map to the specification.

**Implementation conventions** — Paths are relative to the repository root. New filenames identify proposed implementation units. Use the pinned toolchains and repository upstream integration rules before implementation or tests. Keep backend and frontend changes separately reviewable. Write the story tests first and confirm the missing behavior before implementing it. Use deterministic Go concurrency tests, Grafana SQL test classification, React Testing Library and the repository Playwright runner.

## Phase 1 — Setup

- [ ] T001 Register the gated Hub feature toggle in `pkg/services/featuremgmt/registry.go` and regenerate the feature toggle artifacts.
- [ ] T002 [P] Prepare deterministic fixture adapters and signed test artifacts for two accounts, two stack origins, separate author, curator and installer identities, a local store and a Grafana-signed public fixture in `pkg/services/pluginhub/testfixtures/fixtures.go`.

## Phase 2 — Foundational prerequisites

- [ ] T003 Implement server-resolved account membership, stack ownership and distinct action permissions with feature toggle, Enterprise license or Cloud entitlement and account enablement checks in `pkg/services/pluginhub/policy.go`; use a fail-closed OSS adapter and enforce exclusive or provably isolated runtime namespaces. Implement the definitions in `data-model.md` for Account policy.Account ID, Account policy.enabled, Account policy.connectivity mode, Account policy.install capacity, Account policy.policy revision, Stack enrollment.Account, Stack enrollment.stack ID, Stack enrollment.runtime installation namespace, Stack enrollment.canonical origin and Stack enrollment.opt-in state.
- [ ] T004 [P] Register durable Hub SQL tables, unique identity keys, revisions, job and capacity leases, indexes and audit outbox in `pkg/services/sqlstore/migrations/plugin_hub.go` and `pkg/services/sqlstore/migrations/migrations.go`.
- [ ] T005 [P] Implement typed transactional audit or durable outbox delivery, outcome sanitization and local-only offline audit in `pkg/services/pluginhub/audit.go` using `data-model.md` definitions for Audit event.Event ID, Audit event.actor/process, Audit event.account, Audit event.stack, Audit event.source, Audit event.plugin, Audit event.version, Audit event.action, Audit event.outcome, Audit event.timestamp and Audit event.safe failure category.
- [ ] T006 Implement account-scoped SQL transactions for policy, trust mutations, immutable catalog revisions, deployments and queue state in `pkg/services/pluginhub/store.go`, with consistent generation checks and T005 audit integration.
- [ ] T007 Wire the Hub service and OSS defaults in `pkg/server/wire.go` and `pkg/server/wireext/oss.go` and run `make gen-go`. Mount the gated account route group in `pkg/api/api.go` and shared scope, cursor and safe error handling in `pkg/api/plugin_hub.go` according to `contracts/hub.md`.

## Phase 3 — User Story 1 · Publish and approve a private plugin (P1, MVP)

**Goal** — Authors submit immutable signed builds and curators review, approve and revoke account versions.

**Independent test** — Submit two signed versions, approve the first and inspect the second against it. Verify the empty initial baseline, curator attribution, duplicate conflicts, role separation and unavailable Hub behavior with local plugins still usable.

- [ ] T008 [P] [US1] Add HTTP contract and SQL integration coverage for gating, account isolation, settings permissions, signing trust, duplicate submissions, review comparisons and expected-revision conflicts in `pkg/api/plugin_hub_review_test.go`.
- [ ] T009 [P] [US1] Add review and settings component coverage for empty baseline, manifest and permission changes and role-scoped actions in `public/app/features/plugins/admin/pages/HubReviewPage.test.tsx`.
- [ ] T010 [US1] Implement account enablement policy administration, registered sources, signing through external custody, key rotation and internal designation in `pkg/services/pluginhub/trust.go` and settings endpoints in `pkg/api/plugin_hub_settings.go`. Apply `data-model.md` definitions for Artifact source.Account ID, Artifact source.source ID, Artifact source.kind, Artifact source.allowed locations, Artifact source.enabled status, Signing trust.Account, Signing trust.key ID, Signing trust.verification material, Signing trust.signing-key reference and Signing trust.lifecycle state.
- [ ] T011 [US1] Implement source-qualified artifact fetching shared by submission, prefetch and activation in `pkg/services/pluginhub/source.go`. Enforce the registered source policy for the archive, every redirect and listed asset, and restrict offline mode to local adapters.
- [ ] T012 [US1] Implement signed submission inspection, immutable digest and manifest capture, review diffs against the latest approved baseline, and revision-checked approval and revocation with audit in `pkg/services/pluginhub/review.go`. Apply `data-model.md` definitions for Catalog version.Account, Catalog version.source, Catalog version.plugin ID, Catalog version.normalized version, Catalog version.archive reference, Catalog version.digest, Catalog version.signed manifest metadata, Catalog version.classification, Catalog version.review state, Catalog version.approver, Catalog version.timestamps, Review.Catalog version, Review.ordered review revision, Review.reviewer, Review.outcome and Review.compared version.
- [ ] T013 [US1] Expose private catalog listing, submissions and review actions in `pkg/api/plugin_hub_review.go` and `pkg/api/plugin_hub_catalog.go`. Support account-bound pagination, source/plugin/version filters and contract status codes.
- [ ] T014 [US1] Add permission-aware Hub routing, catalog, review and settings pages and RTK Query endpoints in `public/app/features/plugins/admin/routes.tsx`, `public/app/features/plugins/admin/api.ts` and `public/app/features/plugins/admin/pages/HubReviewPage.tsx`, `public/app/features/plugins/admin/pages/HubSettingsPage.tsx` and `public/app/features/plugins/admin/pages/HubCatalogPage.tsx`.

## Phase 4 — User Story 2 · Install a verified plugin across stacks (P1)

**Goal** — Install qualifying private and public plugins manually, and provision eligible private versions automatically on enrolled stacks.

**Independent test** — Seed an approved private version and verify automatic installation on one opted-in stack and idempotent manual installation on the other. Verify public installation, private offline installation, policy-checked prefetch and admission failures before activation.

- [ ] T015 [P] [US2] Test install, enrollment, deployments, job and prefetch contracts with scoped permissions, idempotency conflicts and sanitized status in `pkg/api/plugin_hub_deployment_test.go`.
- [ ] T016 [P] [US2] Test staging, real loader outcomes for frontend and backend plugin fixtures, interrupted recovery, capacity, lease races, signature and origin rejection, guarded redirects/assets and offline traffic in `pkg/services/pluginhub/install_test.go`.
- [ ] T017 [P] [US2] Test duplicate plugin IDs across sources, exact install selection, enrollment and progress or failure rendering in `public/app/features/plugins/admin/pages/HubDeploymentsPage.test.tsx`.
- [ ] T018 [US2] Merge signed public metadata from the existing repository into connected catalog results and resolve exact source and version for install and prefetch in `pkg/services/pluginhub/catalog.go` and `pkg/api/plugin_hub_catalog.go`. Use Grafana public trust refresh in connected mode and retain registered local sources and locally managed trust offline.
- [ ] T019 [US2] Implement durable idempotent request handling, per-account capacity leases, queued overflow, per-stack/plugin serialization and retry in `pkg/services/pluginhub/jobs.go`. Apply `data-model.md` definitions for Job.Account, Job.stack, Job.plugin, Job.operation ID, Job.requested target, Job.expected generation, Job.state, Job.lease, Job.fence and Job.attempt count.
- [ ] T020 [US2] Stage archives through a Hub coordinator using existing plugin verification and lifecycle primitives in `pkg/services/pluginhub/install.go` and `pkg/plugins/manager/hub_activation.go`. Check reviewed digest, signer authority, private origin and extracted signed-manifest contents. Prefetch uses the same admission checks and ends before activation. Confirm the expected initialized plugin and owned bundle.
- [ ] T021 [US2] Implement deployment state, authoritative activation grants, stack-enforced fencing, durable acknowledgments and crash compensation in `pkg/services/pluginhub/activation.go`. Recheck generation, source, eligibility, review and trust at grant time and restore the last working plugin on failure. Apply `data-model.md` definitions for Deployment.Account, Deployment.stack, Deployment.plugin ID, Deployment.selected source, Deployment.active version, Deployment.generation, Deployment.operation status and Deployment.failure category. Audit install outcomes and surface existing revoked deployments.
- [ ] T022 [US2] Reconcile initial fleet enrollment and approval triggers in `pkg/services/pluginhub/reconcile.go`. Queue the latest eligible version for opted-in stacks with one approved source and expose ambiguous source selection for manual resolution.
- [ ] T023 [US2] Implement enrollment, exact install, prefetch, deployment list and job status endpoints in `pkg/api/plugin_hub_deployment.go` with safe remediation hints and contract permissions.
- [ ] T024 [US2] Integrate source-qualified catalog selection, manual install, enrollment and deployment status into `public/app/features/plugins/admin/pages/HubCatalogPage.tsx`, `public/app/features/plugins/admin/pages/HubDeploymentsPage.tsx`, `public/app/features/plugins/admin/routes.tsx` and `public/app/features/plugins/admin/api.ts`.

## Phase 5 — User Story 3 · Install a preconfigured data source (P2)

**Goal** — Preview safe version-specific configuration and provision a usable data source with protected credentials.

**Independent test** — Seed an approved template-backed version, inspect the preview, install and query the data source. Check catalog, data-source responses and audit output for secret-value omission, and retry to confirm one managed data source.

- [ ] T025 [P] [US3] Test submission and catalog template contracts, account-scoped protected references, authorized provisioning, stable identity, rollback and audit redaction in `pkg/api/plugin_hub_template_test.go`.
- [ ] T026 [P] [US3] Test catalog and install previews of defaults and configured secure field names in `public/app/features/plugins/admin/components/HubTemplatePreview.test.tsx`.
- [ ] T027 [US3] Implement immutable optional template attachment on submission, GSM integration and safe preview projection in `pkg/services/pluginhub/templates.go`, `pkg/services/pluginhub/review.go` and `pkg/api/plugin_hub_catalog.go`. Apply `data-model.md` definitions for Template.Catalog version, Template.data-source defaults and Template.protected references.
- [ ] T028 [US3] Apply templates within authorized activation in `pkg/services/pluginhub/activation.go` and `pkg/services/provisioning/datasources/plugin_hub.go`. Resolve secrets in the provisioning context, use secure settings and a stable managed identity, and recover or restore prior data-source state with the plugin on interruption or failure. Keep client and audit output limited to safe metadata.
- [ ] T029 [US3] Add template attachment and preview to the submission, catalog and install flows in `public/app/features/plugins/admin/components/HubTemplatePreview.tsx`, `public/app/features/plugins/admin/pages/HubReviewPage.tsx`, `public/app/features/plugins/admin/pages/HubCatalogPage.tsx` and `public/app/features/plugins/admin/api.ts`.

## Phase 6 — User Story 4 · Update or pin an installed version (P2)

**Goal** — Preserve pinned and last working versions while automatically applying eligible same-major updates.

**Independent test** — Seed two installed stacks, pin one, and approve newer same-major and major versions. Verify unpinned update, explicit major selection, revocation visibility, rejection of stale grants and preservation of the active version after forced failure.

- [ ] T030 [P] [US4] Test pin and deployment contract permissions, stale generations, revoked pins and explicit major/source selection in `pkg/api/plugin_hub_pin_test.go`.
- [ ] T031 [P] [US4] Test SemVer selection, concurrent pin and revocation against activation grants, update failure recovery and audit outcomes in `pkg/services/pluginhub/reconcile_test.go`.
- [ ] T032 [P] [US4] Test pin controls and preservation of the last working version alongside a visible update failure in `public/app/features/plugins/admin/components/HubPinControl.test.tsx`.
- [ ] T033 [US4] Implement same-source, same-major reconciliation and explicit authorized major/source replacements in `pkg/services/pluginhub/reconcile.go` and `pkg/services/pluginhub/install.go`. Apply `data-model.md` definitions for Deployment.selected source and Deployment.active version and audit update attempts and outcomes.
- [ ] T034 [US4] Implement generation-checked pin set/remove and activation-time pin enforcement under the account authority in `pkg/services/pluginhub/pin.go` and `pkg/services/pluginhub/activation.go`. Apply `data-model.md` definitions for Deployment.optional pinned version and Deployment.generation. Reject revoked targets including pinned ones, and audit pin changes.
- [ ] T035 [US4] Expose pin mutations and eligible update, active version and revocation status in `pkg/api/plugin_hub_pin.go` and `pkg/api/plugin_hub_deployment.go`.
- [ ] T036 [US4] Add authorized pin controls and explicit upgrade/source selection with active-version and failure display in `public/app/features/plugins/admin/components/HubPinControl.tsx`, `public/app/features/plugins/admin/pages/HubDeploymentsPage.tsx` and `public/app/features/plugins/admin/api.ts`.

## Phase 7 — Polish and cross-cutting validation

- [ ] T037 [P] Register connected-only aggregate usage reporting for adoption, approvals, installations, update lag and pin coverage in `pkg/services/pluginhub/usagestats.go`. Include cohort measurement inputs for SC-001 through SC-005, including unsigned-setting baseline and first-attempt template installs. Follow `contribute/backend/instrumentation.md`, omit identifiers from metric labels and verify that offline mode emits no external telemetry in `pkg/services/pluginhub/usagestats_test.go`.
- [ ] T038 [P] Add browser acceptance coverage across all four stories in `e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts`, using the scenario and fixture definitions in `specs/001-private-plugin-hub/quickstart.md`.
- [ ] T039 [P] Prepare GA enablement, trust rotation, offline configuration, fleet capacity and failure remediation documentation in `docs/sources/administration/plugin-management/private-plugin-hub.md`.
- [ ] T040 Run backend, frontend and browser validation and verify all quickstart scenarios in `specs/001-private-plugin-hub/quickstart.md`. Record rollout gates and SC-001–SC-005 cohort measurement in `specs/001-private-plugin-hub/rollout-validation.md` for design-partner preview, Enterprise and Cloud. Verify the PLUG-2200 security review before GA and publish enablement documentation at GA.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3
                            └──→ US4
US1 + US2 + US3 + US4 → Polish and rollout validation
```

- T003, T004 and T005 converge at T006, then T007 completes the foundation. T001 and T002 can proceed together.
- US2 reuses US1 catalog, trust and approval services. Its standalone validation can seed approved versions. US3 and US4 use the US2 installation transaction and can validate with seeded approved versions or deployments.
- US3 and US4 can begin their test suites and work on separate domain files after US2. Sequence shared edits to activation, deployment UI and RTK Query, then verify updates of template-backed deployments with both increments integrated.
- T040 follows the story checkpoints and T037–T039.

## Parallel examples by story

| Story | Work that can run together at the story's entry point |
|---|---|
| US1 | T008 HTTP/SQL review tests and T009 review/settings component tests |
| US2 | T015 HTTP contract tests, T016 coordinator tests and T017 deployment component tests |
| US3 | T025 template contract/provisioning tests and T026 preview component tests |
| US4 | T030 pin contract tests, T031 reconciliation tests and T032 pin component tests |

## Implementation strategy

1. Complete setup, foundation and US1. Demonstrate gated private publication and review as the MVP checkpoint.
2. Add US2 to deliver usable verified installs from the selected catalog source, then validate connected and offline paths.
3. Add US3 for credential-backed configuration and US4 for fleet updates and pins. Validate each increment with its own fixtures before running the combined recovery and rollout scenarios.
