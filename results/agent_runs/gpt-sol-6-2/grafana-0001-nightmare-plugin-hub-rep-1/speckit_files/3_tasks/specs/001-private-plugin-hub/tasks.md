---
description: "Implementation tasks for Private Plugin Catalog & In-App Provisioning"
---

# Tasks — Private Plugin Catalog & In-App Provisioning

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/plugin-hub.md) and [validation quickstart](quickstart.md).

Tasks marked [P] can run concurrently with the other indicated work once their prerequisites are complete. Story labels identify independently verifiable increments. Write each story's tests against the agreed interfaces before implementing the behavior and confirm they fail for the expected reason.

## Phase 1 — Setup

- [ ] T001 Register the default-off `pluginHub` toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [ ] T002 Define eligible-product integration interfaces for account membership, license and eligibility, stack ownership and execution routing, and audit delivery in `pkg/services/pluginhub/providers.go`, including an unavailable default provider and test doubles in `pkg/services/pluginhub/providers_test.go`.

## Phase 2 — Foundational prerequisites

- [ ] T003 Create account-scoped SQL tables, keys and indexes for policy, trust, releases, templates, stack policies, deployments, operations and audit delivery in `pkg/services/sqlstore/migrations/pluginhub_mig.go` and register them in `pkg/services/sqlstore/migrations/migrations.go`.
- [ ] T004 [P] Implement feature and product eligibility checks, account and stack scoping, and separate read, submit, curate, install and admin checks in `pkg/services/pluginhub/authz.go`. Define service-actor authority for workers and deny by default.
- [ ] T005 [P] Define the route prefix, JSON errors, pagination and common authentication adapter in `pkg/api/pluginhub.go`. Apply the visibility and permission rules in `contracts/plugin-hub.md` before returning resource data.
- [ ] T006 Implement policy and stack-policy storage and eligibility resolution in `pkg/services/pluginhub/policy.go`. Apply the definitions in `data-model.md` for Account policy.Account ID, Account policy.enabled state, Account policy.offline mode, Account policy.concurrency limit, Account policy.policy revision, Stack policy.Account and stack ID (Stack policy.Account and Stack policy.stack ID) and Stack policy.automatic first-install preference. Use two active installs per account as the configurable preview default.
- [ ] T007 [P] Implement transactional audit outbox writes and retryable product delivery in `pkg/services/pluginhub/audit.go`. Apply the definitions in `data-model.md` for Audit event.Event ID, Audit event.timestamp, Audit event.actor, Audit event.action, Audit event.account, Audit event.plugin/version, Audit event.stack when applicable and Audit event.sanitized result.
- [ ] T008 Wire the service and common handler through `pkg/server/wire.go` and `pkg/api/api.go` and run `make gen-go`. Gate worker scheduling and execution and keep existing local-plugin admission on its existing path.

## Phase 3 — US1 Submit and approve a private plugin (P1)

**Goal** — Authors submit signed releases and curators review and approve or revoke each version for the account.

**Independent test** — Use separate author and curator identities to submit and approve a signed build, compare a second build with the previous approval and verify duplicate rejection, author-only denial and isolation from another account.

- [ ] T009 [P] [US1] Add submission and curation route contract tests in `pkg/api/pluginhub_review_test.go` for visibility, roles, create and transition results and errors.
- [ ] T010 [P] [US1] Add SQL and review tests in `pkg/services/pluginhub/review_test.go` for concurrent duplicates and transitions, first submission, latest prior approval baseline and signed first-party submissions.
- [ ] T011 [US1] Implement registered-source and account trust persistence and read-side admission in `pkg/services/pluginhub/trust.go` and `pkg/services/pluginhub/fetch.go`. Apply the definitions in `data-model.md` for Source.Account and source ID, Source.registered location, Source.restrictions, Source.state, Signing key.Trust domain and verified fingerprint, Signing key.key material, Signing key.status and Signing key.timestamps. Enforce deployment destination policy throughout archive and declared asset fetches, including redirects and subsequent requests.
- [ ] T012 [US1] Verify submitted archive signatures, signer fingerprint, signed origin and declared file and asset integrity using `pkg/plugins/manager/signature/manifest.go` and `pkg/services/pluginhub/verify.go`. Reject metadata mismatches and require account signing trust for first-party builds.
- [ ] T013 [US1] Implement private release persistence and review in `pkg/services/pluginhub/review.go`, including immutable approval identity, file and permission deltas, conditional transitions, rollout scheduling seam and transactionally recorded audit. Apply the definitions in `data-model.md` for Private release.Account, Private release.canonical plugin ID and version, Private release.provenance, Private release.source, Private release.immutable digest, Private release.manifest and file inventory, Private release.signer fingerprint, Private release.signed origins, Private release.permission summary, Private release.template revision, Private release.status and Private release.review actor/time.
- [ ] T014 [US1] Register submission, inspection, approval and revocation handlers in `pkg/api/pluginhub_review.go` and `pkg/api/api.go`. Return reviewed metadata and the rollout ID when scheduled.
- [ ] T015 [US1] Add author and curator flows in `public/app/features/plugins/admin/HubReviewPage.tsx` and query endpoints in `public/app/features/plugins/admin/hubApi.ts`. Show manifest, files, permissions and the comparison when available, and gate actions by role.

## Phase 4 — US2 Install from the unified catalog (P1)

**Goal** — Stack admins install private and public releases through the existing runtime, with first installs dispatched to opted-in stacks.

**Independent test** — Seed an approved private release and an eligible public listing, install each on a test stack, and verify opt-in targeting and rejection of unverifiable candidates before loading.

- [ ] T016 [P] [US2] Add catalog, install and stack read contract tests in `pkg/api/pluginhub_install_test.go` for provenance, pagination, target ownership, idempotent responses and sanitized status.
- [ ] T017 [P] [US2] Add worker and SQL recovery tests in `pkg/services/pluginhub/operations_test.go` and `pkg/services/pluginhub/verify_test.go` for opt-in snapshots, stale workers, retry and rollback, dependency admission, destination policy and failed verification.
- [ ] T018 [P] [US2] Federate Marketplace reads through `pkg/plugins/repo/service.go` in `pkg/services/pluginhub/catalog.go` and support an optional local public listing offline. Apply the definitions in `data-model.md` for Public release.Plugin/version, Public release.Marketplace metadata and eligibility and Public release.public provenance. Snapshot the selected version and verified artifact identity in the operation.
- [ ] T019 [P] [US2] Implement SQL-backed operation queue, atomic account reservations, per-deployment serialization, renewable leases and fencing, checkpoint resume, bounded backoff and sanitized outcomes in `pkg/services/pluginhub/operations.go`. Apply the definitions in `data-model.md` for Operation.Account, Operation.stack, Operation.release identity, Operation.operation type, Operation.initiating and execution actors, Operation.rollout ID, Operation.idempotency key, Operation.lease/fencing token, Operation.checkpoint, Operation.timestamps and Operation.sanitized outcome.
- [ ] T020 [US2] Persist deployment state and capture eligible opted-in targets durably at approval in `pkg/services/pluginhub/deployments.go` and `pkg/services/pluginhub/review.go`. Revalidate eligibility on dispatch and deliver intent only to the authenticated target worker. Apply the definitions in `data-model.md` for Deployment.Account, Deployment.stack, Deployment.plugin ID, Deployment.active provenance and version, Deployment.optional pin, Deployment.managed data-source identity, Deployment.latest operation and Deployment.remediation status. Require authorized resolution of provenance collisions.
- [ ] T021 [US2] Adapt staging, verification and reload in `pkg/plugins/manager/installer.go`, `pkg/services/pluginhub/verify.go` and `pkg/services/pluginhub/worker.go`. Verify exact reviewed content or eligible public identity under the appropriate trust domain, check each dependency before fetch and activation, use verified copies of declared assets, and recheck current policy, approval, origin and signer trust at activation and subsequent Hub-managed loads. Compensate interrupted or failed activation and restore the last working deployment when still trusted. Audit installation and record terminal outcomes.
- [ ] T022 [US2] Wire catalog, install, deployment list and operation status endpoints in `pkg/api/pluginhub_install.go` and `pkg/api/api.go`. Resolve version selectors with explicit provenance and return the same operation on an idempotent replay.
- [ ] T023 [US2] Merge private and public entries with provenance and version controls in `public/app/features/plugins/admin/HubCatalog.tsx` and integrate into Plugins administration with `public/app/features/plugins/admin/api.ts` and `public/app/features/plugins/admin/hubApi.ts`. Expose eligible install actions and asynchronous outcomes. Integrate the review UI and gate Hub navigation.

## Phase 5 — US3 Preview and provision a data source (P2)

**Goal** — Stack admins preview approved settings and provision a working data source with protected account credentials.

**Independent test** — Install a seeded approved data-source release with an account credential, verify connection and safe preview, then retry an interrupted install and confirm exactly one managed data source and no secret leakage.

- [ ] T024 [P] [US3] Test template preview and response redaction on submission, review, catalog and installation in `pkg/api/pluginhub_template_test.go`.
- [ ] T025 [P] [US3] Test denied credential access, retry, stable data-source identity and compensation in `pkg/services/pluginhub/template_test.go`.
- [ ] T026 [US3] Implement optional version-bound templates in `pkg/services/pluginhub/template.go` and link them to submission, approval and catalog reads in `pkg/services/pluginhub/review.go` and `pkg/services/pluginhub/catalog.go`. Apply the definitions in `data-model.md` for Template.Private release identity, Template.immutable revision, Template.typed safe settings and secure-field-to-secret references (Template.typed safe settings and Template.secure-field-to-secret references). Use the existing envelope-encrypting secrets service for protected values and sanitize previews and output.
- [ ] T027 [US3] Resolve references as the authorized stack service actor after validating account and template access in `pkg/services/pluginhub/worker.go` and `pkg/services/pluginhub/provision.go`. Use the existing data-source service with write-only credentials and a stable managed identity. Checkpoint and compensate plugin and data-source changes without recording credential values or exposing protected reference identifiers.
- [ ] T028 [US3] Add template authoring and safe previews before and after installation in `public/app/features/plugins/admin/HubTemplatePreview.tsx`, `public/app/features/plugins/admin/HubReviewPage.tsx` and `public/app/features/plugins/admin/HubCatalog.tsx`. Show only permitted settings and secure-field presence.

## Phase 6 — US4 Keep installations current with stack pins (P2)

**Goal** — Pin individual stacks or reconcile unpinned deployments to approved, eligible same-major updates.

**Independent test** — Seed two installations, pin one, approve a newer same-major version and confirm only the unpinned stack updates. Clear the pin and verify catch-up, skipped candidates and explicit approved major selection.

- [ ] T029 [P] [US4] Add pin set and clear route contract tests in `pkg/api/pluginhub_pins_test.go` for scope, eligibility, rejected versions and result state.
- [ ] T030 [P] [US4] Test semantic version selection, clearing pins, major changes, revocation, verification failure and reconciliation racing a pin in `pkg/services/pluginhub/reconcile_test.go`.
- [ ] T031 [US4] Implement conditional pin writes, approval-triggered and periodic reconciliation, and remediation state in `pkg/services/pluginhub/reconcile.go` and `pkg/services/pluginhub/deployments.go`. Preserve provenance, report skipped candidates, reject revoked new pins, audit pin and update transitions, and require resolution of conflicting pins before explicit approved major changes. Revalidate candidacy at execution and reuse the install worker.
- [ ] T032 [US4] Wire pin set and clear actions in `pkg/api/pluginhub_pins.go` and `pkg/api/api.go` with target install permission and current deployment state.
- [ ] T033 [US4] Show active version, pin, update outcome and remediation in `public/app/features/plugins/admin/HubDeployments.tsx` and integrate the actions in `public/app/features/plugins/admin/HubCatalog.tsx` and `public/app/features/plugins/admin/hubApi.ts`.

## Phase 7 — US5 Manage account trust and inspect deployment activity (P2)

**Goal** — Account admins manage sources, trust and provisioning policies and track individual stack outcomes and audit history.

**Independent test** — Register a source, rotate keys with overlap, roll out to stacks above the concurrency limit, confirm queued and terminal target statuses, then verify offline operation and the disabled and ineligible paths.

- [ ] T034 [P] [US5] Add account and stack policy, source, key, rollout and audit contract tests in `pkg/api/pluginhub_admin_test.go` for scopes, pagination, stable reasons and sanitized responses.
- [ ] T035 [P] [US5] Test rotation overlap, retired and revoked signer rejection on reload, verified offline import, source invalidation, queued visibility, per-stack failure and offline telemetry suppression in `pkg/services/pluginhub/admin_test.go`.
- [ ] T036 [US5] Implement authorized policy and source changes, source disablement with historical references, revision advances and revalidation in `pkg/services/pluginhub/policy.go` and `pkg/services/pluginhub/trust.go`. Implement verified Grafana key refresh and deployment-admin offline import using `pkg/services/pluginsintegration/keyretriever/retriever.go` and `pkg/services/pluginhub/publickeys.go`. Manage overlapping account keys and retire or revoke signers without granting private trust through public keys.
- [ ] T037 [US5] Implement rollout counts and paginated target results, audit reads, and admin policy, source and key routes in `pkg/services/pluginhub/rollouts.go`, `pkg/api/pluginhub_admin.go` and `pkg/api/api.go`. Show queued and failed targets and retain successful installations.
- [ ] T038 [US5] Add account admin controls for policy, sources, trust, stack opt-in, rollout and audit in `public/app/features/plugins/admin/HubAdminPage.tsx` and `public/app/features/plugins/admin/hubApi.ts`. Display scoped actor, release and target context and sanitized operation reasons.

## Phase 8 — Polish and release acceptance

- [ ] T039 [P] Add React Testing Library coverage in `public/app/features/plugins/admin/HubPages.test.tsx` for role-based review, unified catalog installs, template redaction, pinning, fleet outcomes and disabled navigation. Follow the repository frontend testing guidance.
- [ ] T040 [P] Integrate eligible usage reporting in `pkg/services/pluginhub/telemetry.go` and `pkg/infra/usagestats/service/usage_stats.go`. Measure publications, approvals, successful installs, update lag, pin coverage, adoption and unsigned-loading cohort baselines. Exclude secrets and suppress outbound Hub telemetry offline.
- [ ] T041 [P] Add eligible-product Playwright coverage in `e2e-playwright/plugin-catalog-suite/plugin-hub.spec.ts` for the six workflows in `specs/001-private-plugin-hub/quickstart.md`, including cross-account isolation, rejected artifacts and credential redaction. Exercise product adapter boundaries with eligible fixtures.
- [ ] T042 Validate rollout and update dashboards against SC-001 through SC-004 and run the partner preview and first-attempt provisioning measurement in SC-005. Record evidence, incomplete rollout rates and release-gate results in `specs/001-private-plugin-hub/release-validation.md`.
- [ ] T043 Complete cross-stack and offline validation, record SC-006 results and obtain the pre-GA security review in `specs/001-private-plugin-hub/release-validation.md`. Publish operational guidance in `docs/sources/administration/plugin-management/private-plugin-hub.md` and record product enablement decisions for Enterprise GA followed by Cloud in `specs/001-private-plugin-hub/release-validation.md`.

## Dependencies and execution order

- Setup → Foundation → US1 → US2. US2 catalog and operation work can begin after Foundation with fixtures, while live private-release integration requires the US1 review and approval interfaces.
- US3 and US4 require US2's worker and deployment interfaces. US5 trust and policy administration can start once US1 trust storage and Foundation policy storage are available. US5 rollout and audit views require US2 operations and the foundational audit outbox.
- Keep edits to shared route registration, API slices and worker/review integration files sequential. Run the full quickstart and release gates after all stories and telemetry are integrated.

## Parallel examples

- **US1** — T009 and T010 can run concurrently against the review contract.
- **US2** — T016–T019 can proceed independently against the contract and foundation.
- **US3** — T024 and T025 can run concurrently against the template and worker contracts.
- **US4** — T029 and T030 can run concurrently against the pin and reconciliation contracts.
- **US5** — T034 and T035 can run concurrently against the admin contract and state model.

## Implementation strategy

1. Complete Setup, Foundation and US1 as the first reviewable MVP increment. Validate private submission and account-level approval independently.
2. Deliver US2 next as the first installable increment. Both US1 and US2 are P1.
3. Add previews and data-source provisioning, pin reconciliation, then finish trust and deployment administration. Verify each story with its own fixture and rerun previous acceptance scenarios.
4. Review backend and frontend changes separately with the API contract established first. Complete partner preview, acceptance and security gates before Enterprise GA, then proceed to Cloud rollout.
