---
description: "Implementation tasks for Private Plugin Hub"
---

# Tasks for Private Plugin Hub

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contract](contracts/hub.md), and [validation quickstart](quickstart.md).

Tasks marked [P] can run alongside the cited companion tasks once their prerequisites are complete. Story labels follow the specification. P1 stories retain specification order, followed by P2. Test tasks cover the mandatory acceptance scenarios and repository testing requirements.

## Phase 1 — Setup

- [ ] T001 Register the default-disabled `pluginHub` flag in `pkg/services/featuremgmt/registry.go` and regenerate toggle artifacts with `make gen-feature-toggles`.
- [ ] T002 [P] Define product adapter interfaces for authenticated account and stack resolution, Enterprise license and Cloud entitlement, protected signing, and stack execution in `pkg/services/pluginhub/adapters.go`. Provide disabled behavior when adapters are absent and bind licensed Enterprise and entitled Cloud through their product integrations.

## Phase 2 — Foundation

- [ ] T003 Register account-scoped SQL tables and indexes for policy, trust, catalog, templates, stack state, durable operations and rollout targets, activation journals, and audit in `pkg/services/sqlstore/migrations/pluginhub.go` and `pkg/services/sqlstore/migrations/migrations.go`. Use the identities, relationships and uniqueness rules in `data-model.md`.
- [ ] T004 [P] Implement shared route and worker guards in `pkg/services/pluginhub/access.go`. Resolve membership and stack ownership server-side, distinguish submit, curate, stack install and account admin authority, and allow only the contract's settings exception to account enablement.
- [ ] T005 [P] Implement audit recording and sanitization in `pkg/services/pluginhub/audit.go` against `data-model.md` fields `Audit event.Account ID`, `Audit event.event ID`, `Audit event.Actor or system actor`, `Audit event.operation`, `Audit event.plugin/version`, `Audit event.timestamp`, `Audit event.outcome`, `Audit event.target stack` and `Audit event.correlation ID`. Support recording successful state transitions in their transaction and recording rejected operations separately.
- [ ] T006 [P] Implement durable asynchronous request deduplication and safe status/error mapping in `pkg/services/pluginhub/operations.go`. Apply account/caller/action scoping, replay and conflict semantics from the contract and cite `data-model.md` field `Deployment.idempotency key` for deployment requests.
- [ ] T007 Wire the guarded Hub service in `pkg/server/wire.go` and regenerate with `make gen-go`. Add the separate authenticated route group and common contract response mapping in `pkg/api/api.go` and `pkg/api/pluginhub.go`.
- [ ] T008 Verify entitlement, license, account scoping, permission separation, disabled adapters, and instance-local compatibility in `pkg/api/pluginhub_test.go` and `pkg/services/pluginhub/access_test.go`.

## Phase 3 — US1 Publish and approve a private version (P1)

**Goal** Authors submit immutable signed versions that delegated curators can review and approve or revoke.

**Independent test** With seeded account trust and a registered fixture source, submit two signed versions. Verify pending visibility and deployment ineligibility, duplicate conflict, author-only approval denial, curator attribution, and review with and without a previous approved baseline.

- [ ] T009 [P] [US1] Add signing, operation status, submission and review contract cases in `pkg/api/pluginhub_review_test.go`, including replay, visibility, approvals and revocation.
- [ ] T010 [P] [US1] Cover immutable submissions, approval atomicity, signed identity, SemVer review baseline, and safe template previews in `pkg/services/pluginhub/catalog_test.go`.
- [ ] T011 [US1] Implement strict signed-manifest and per-file verification in `pkg/plugins/manager/signature/hub.go`. Bind identity, normalized version, key, classification and digest to the selected artifact. Accept explicit trust inputs and enforce target URL authorization at activation.
- [ ] T012 [P] [US1] Implement source-bound fetching in `pkg/services/pluginhub/fetch.go` for archives, listed assets, dependencies and prefetches. Enforce source policy on every request and redirect. Implement `data-model.md` fields `Artifact source.Kind`, `Artifact source.approved scheme/host/port/path boundary`, `Artifact source.credential reference` and `Artifact source.enabled state`.
- [ ] T013 [P] [US1] Implement version-scoped template writes and sanitized previews using Grafana Secrets Manager in `pkg/services/pluginhub/templates.go`. Enforce `data-model.md` fields `Shared template.Data-source defaults`, `Shared template.allowlisted nonsecret settings`, `Shared template.set of credential field names` and `Shared template.account-scoped encrypted secret reference`, including the optional data-source-only relationship and write-only values.
- [ ] T014 [US1] Implement protected active-key signing, scoped signing status and immutable signed artifact references in `pkg/services/pluginhub/signing.go`, using account keys and source policy. Verify the active key and persist pending submissions and sanitized snapshots in `pkg/services/pluginhub/catalog.go`, applying `data-model.md` fields `Catalog version.Provenance`, `Catalog version.owner scope`, `Catalog version.plugin ID`, `Catalog version.normalized SemVer`, `Catalog version.Artifact reference and digest`, `Catalog version.manifest summary`, `Catalog version.signed file inventory`, `Catalog version.requested permissions`, `Catalog version.signature classification and key ID` and `Catalog version.submitter`.
- [ ] T015 [US1] Implement curator queue, snapshot review and comparison against the latest earlier approved SemVer in `pkg/services/pluginhub/review.go`. Apply `data-model.md` fields `Catalog version.lifecycle`, `Catalog version.review attribution` and `Catalog version.audit timestamps`. Commit approval, audit and rollout intent atomically and make revocation terminal.
- [ ] T016 [US1] Register signing, operation status, submission and review handlers in `pkg/api/pluginhub_review.go` and `pkg/api/pluginhub.go` with contract status codes, pagination, scoped access and sanitized responses.
- [ ] T017 [US1] Add author and curator screens and RTK Query bindings in `public/app/features/plugins/hub/ReviewPage.tsx` and `public/app/features/plugins/hub/reviewApi.ts`, using the gated route in `public/app/features/plugins/routes.tsx`. Include submission, signing status, review diff, no-baseline state and approve/revoke actions. Test in `public/app/features/plugins/hub/ReviewPage.test.tsx`.

## Phase 4 — US2 Install an approved plugin across stacks (P1)

**Goal** Members browse a provenance-aware catalog and authorized operators deploy verified versions manually or through opt-in provisioning.

**Independent test** Seed public and approved private catalog fixtures, including an ID collision and a private template. Verify explicit provenance selection, manual installation, automatic opt-in provisioning, usable data-source and app runtime, safe previews, bounded queueing, independent stack outcomes and duplicate-free retries.

- [ ] T018 [P] [US2] Add catalog, stack policy, installations, deployment and retry contract tests in `pkg/api/pluginhub_install_test.go`, covering visibility, authorization, selected entry identity, safe reasons and idempotency.
- [ ] T019 [P] [US2] Add database matrix coverage for claims, lowered limits, lease fencing, partial rollout, retry and stable identities in `pkg/services/pluginhub/queue_integration_test.go`. Use deterministic concurrency checks.
- [ ] T020 [P] [US2] Test recovery after runtime and template failures in `pkg/services/pluginhub/activation_test.go`, including mismatch rejection and preservation of the working installation.
- [ ] T021 [P] [US2] Implement public distribution and account-private projection, pagination, filtering, privileged visibility and sanitized detail in `pkg/services/pluginhub/browse.go`. Keep colliding IDs distinguishable by provenance and return selected entry IDs.
- [ ] T022 [P] [US2] Implement opt-in policy and approval rollout fan-out in `pkg/services/pluginhub/rollouts.go`. Snapshot eligible stacks for completion accounting and reconcile ongoing eligibility separately. Apply `data-model.md` fields `Stack Hub policy.Account ID`, `Stack Hub policy.stack ID`, `Stack Hub policy.Opt-in flag`, `Stack Hub policy.revision` and `Stack Hub policy.attribution`, resolving ownership and URL from the product directory.
- [ ] T023 [US2] Implement claims, per-account concurrency, leases, renewals, recovery and scoped retry in `pkg/services/pluginhub/queue.go`, serializing logical stack/plugin operations and honoring limit reductions. Apply `data-model.md` fields `Deployment.Account ID`, `Deployment.rollout or operation ID`, `Deployment.stack/plugin target`, `Deployment.Requested version/provenance`, `Deployment.initiator`, `Deployment.trigger`, `Deployment.generation`, `Deployment.lease/fence`, `Deployment.attempts`, `Deployment.queued/started/finished timestamps` and `Deployment.sanitized reason`, including the deployment lifecycle.
- [ ] T024 [P] [US2] Implement recoverable managed file staging, promotion and runtime registration for apps and data sources in `pkg/plugins/manager/hub_activation.go`. Reject provenance conflicts, including unmanaged runtime IDs, and preserve the previous installation through failure or interruption.
- [ ] T025 [P] [US2] Implement protected, idempotent provisioning for Hub-owned data sources in `pkg/services/datasources/service/hub_provisioning.go` using stable UID, secure fields and restoration of prior configuration.
- [ ] T026 [US2] Orchestrate target verification, fresh eligibility and generation fencing at activation, recovery journal, protected template application and safe outcome audit in `pkg/services/pluginhub/activation.go`. Apply `data-model.md` fields `Stack installation.Account ID`, `Stack installation.stack ID`, `Stack installation.runtime plugin ID`, `Stack installation.Explicit provenance`, `Stack installation.running version`, `Stack installation.target org`, `Stack installation.generation`, `Stack installation.stable Hub-owned data-source UID` and `Stack installation.last deployment reference`.
- [ ] T027 [US2] Expose browse, stack opt-in, manual install, installation status, rollout status and authorized per-stack retry in `pkg/api/pluginhub_install.go` and `pkg/api/pluginhub.go`.
- [ ] T028 [US2] Add gated catalog, preview, stack status and retry controls in `public/app/features/plugins/hub/CatalogPage.tsx`, `public/app/features/plugins/hub/StackPage.tsx`, `public/app/features/plugins/hub/installApi.ts` and `public/app/features/plugins/routes.tsx`. Verify selected provenance, credential presence and authorized controls in `public/app/features/plugins/hub/CatalogPage.test.tsx` and `public/app/features/plugins/hub/StackPage.test.tsx`.

## Phase 5 — US4 Manage signing trust and artifact sources (P1)

**Goal** Account admins configure source policy and signing trust and can run isolated deployments with signed legacy builds.

**Independent test** Configure an internal source with external egress denied. Rotate and retire a key, verify overlap and retirement behavior, import offline trust, prefetch and install from the internal source, and verify the unsigned legacy fixture is rejected while its signed build enters review.

- [ ] T029 [P] [US4] Test settings, key, source and offline trust import contracts in `pkg/api/pluginhub_settings_test.go`, including admin authority, revision conflicts and masked credential material.
- [ ] T030 [P] [US4] Test active-key overlap, retirement, unsigned legacy rejection, source and redirect policy, offline trust freshness and isolated egress with signed fixtures in `pkg/services/pluginhub/trust_test.go` and `pkg/services/pluginhub/fetch_test.go`.
- [ ] T031 [US4] Implement revisioned settings and scoped source administration in `pkg/services/pluginhub/settings.go`. Apply `data-model.md` fields `Account Hub policy.Product account ID`, `Account Hub policy.Enabled state`, `Account Hub policy.connectivity mode`, `Account Hub policy.positive concurrency limit`, `Account Hub policy.active signing key ID`, `Account Hub policy.monotonic policy revision`, `Artifact source.Account ID`, `Artifact source.source ID` and `Artifact source.Grafana-managed identity`. Keep account credentials in protected references.
- [ ] T032 [P] [US4] Implement protected signer binding, atomic key activation and independent retirement in `pkg/services/pluginhub/trust.go`. Enforce `data-model.md` fields `Signing key.Account ID`, `Signing key.key ID`, `Signing key.Verification material`, `Signing key.protected signer reference` and `Signing key.added/activated/retired timestamps`, including active-key uniqueness and verification overlap.
- [ ] T033 [P] [US4] Add connected public trust refresh and authenticated offline imports with provisioned trust anchors, freshness checks and monotonic rollback protection in `pkg/services/pluginsintegration/keyretriever/hub.go`.
- [ ] T034 [US4] Wire current trust and connectivity into signing, submission and target activation in `pkg/services/pluginhub/signing.go`, `pkg/services/pluginhub/catalog.go` and `pkg/services/pluginhub/activation.go`. Apply isolated connectivity to catalog and trust refresh in `pkg/services/pluginhub/browse.go` and `pkg/services/pluginsintegration/keyretriever/hub.go`, including public availability only through an authorized local integration and suppression of external calls.
- [ ] T035 [US4] Expose settings, sources, keys and offline trust import handlers in `pkg/api/pluginhub_settings.go` and `pkg/api/pluginhub.go`.
- [ ] T036 [US4] Add gated account settings for enablement, connectivity, concurrency, source registration, key lifecycle and offline import in `public/app/features/plugins/hub/SettingsPage.tsx`, `public/app/features/plugins/hub/settingsApi.ts` and `public/app/features/plugins/routes.tsx`. Cover permission and revision conflict states in `public/app/features/plugins/hub/SettingsPage.test.tsx`.

## Phase 6 — US3 Control updates and pins (P2)

**Goal** Stack admins can control version selection while eligible unpinned stacks receive verified same-major updates.

**Independent test** Seed two installations at the same version and pin one. Approve a newer release in the same major, then a higher major. Verify only the unpinned stack advances automatically and that a failed eligible update preserves runtime and configuration with a visible reason.

- [ ] T037 [P] [US3] Test pin selection and removal contracts, stale generations, target authority and ineligible versions in `pkg/api/pluginhub_pin_test.go`.
- [ ] T038 [P] [US3] Test same-major selection, new-major exclusion, revocation/trust precedence, pin and rollout races, and failed-update continuity in `pkg/services/pluginhub/reconcile_test.go`.
- [ ] T039 [US3] Implement same-major reconciliation, explicit major selection, update audit and eligible pin mutations in `pkg/services/pluginhub/reconcile.go`. Enforce `data-model.md` field `Stack installation.optional pin`; commit pin changes requiring activation only on success, enqueue reconciliation on removal, and report degraded eligibility and safe skip/failure reasons.
- [ ] T040 [US3] Integrate reconciliation with approval and eligibility changes, prioritize current eligibility over pins, and fence stale requests across pin, manual and automatic operations in `pkg/services/pluginhub/rollouts.go`, `pkg/services/pluginhub/queue.go` and `pkg/services/pluginhub/activation.go`.
- [ ] T041 [US3] Register pin handlers with generation preconditions in `pkg/api/pluginhub_pin.go` and `pkg/api/pluginhub.go`. Render running version, pin, attempted version and reasons with authorized pin controls in `public/app/features/plugins/hub/StackPage.tsx` and `public/app/features/plugins/hub/installApi.ts`, with component coverage in `public/app/features/plugins/hub/StackPage.test.tsx`.

## Phase 7 — Polish and cross-cutting concerns

- [ ] T042 [P] Integrate sanitized connected usage reporting for publications, approvals, installs, update lag and pin coverage in `pkg/services/pluginhub/reporting.go` and `pkg/infra/usagestats/service/usage_stats.go`. Count incomplete rollouts and suppress Hub collection and export in isolated deployments. Review instrumentation against `contribute/backend/instrumentation.md` and test connected and isolated behavior in `pkg/services/pluginhub/reporting_test.go`.
- [ ] T043 [P] Write enablement and operator guidance in `docs/sources/administration/plugin-management/private-plugin-hub.md` covering roles, trust, signing legacy builds, isolated setup, templates, retries and pins. Document private preview, security review before Enterprise GA, then Cloud rollout.
- [ ] T044 [P] Implement the gated browser journey from review through a working data source in `e2e/plugin-hub.spec.ts`. Exercise credential-presence-only previews and first-attempt completion.
- [ ] T045 Execute the validation in `specs/001-private-plugin-hub/quickstart.md` after incorporating upstream main per AGENTS.md. Cover the database matrix, isolated fixtures, runtime compatibility and product parity. Record preview acceptance evidence and GA baselines in `specs/001-private-plugin-hub/validation-results.md`, including complete-rollout latency and incompletes, p90 update lag, first-attempt completion, and the planned 90-day publication and unsigned-setting comparisons.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 ──────────┐
                  └→ US4 core ──────────┴→ US4 integration → US3 → final validation
```

- US1 can use seeded trust and source adapters before US4 ships. US2 consumes the US1 approval intent and can validate independently with seeded catalog entries and trust.
- US4 policy and trust work can begin after the foundation. Complete T034 after the US1 and US2 integration files exist. US3 needs the US2 rollout and activation path and US4 trust lifecycle for its full acceptance criteria.
- Start story test cases before implementing the corresponding behavior. Land shared route and UI routing edits serially. Complete all stories before final validation.

### Parallel examples

- **US1** Run T009 and T010 together. After those cases are defined, T011, T012 and T013 can proceed on separate files.
- **US2** Run T018 through T020 together using contract fixtures. T021 and T022 can proceed independently, as can T024 and T025 before T026.
- **US4** Run T029 and T030 together. T031, T032 and T033 can proceed independently against foundation interfaces.
- **US3** Run T037 and T038 together before wiring reconciliation.

## Implementation strategy

Start with the US1 MVP using a preconfigured entitled account, registered source and protected signer. Validate publication, exact-version review and approval before adding installation. Add US2 to demonstrate deployment, US4 to support operator-managed trust and isolation, and US3 to complete version management. Keep backend and frontend changes in separate PRs behind the shared gate. Use the preview and GA validation sequence in the plan.
