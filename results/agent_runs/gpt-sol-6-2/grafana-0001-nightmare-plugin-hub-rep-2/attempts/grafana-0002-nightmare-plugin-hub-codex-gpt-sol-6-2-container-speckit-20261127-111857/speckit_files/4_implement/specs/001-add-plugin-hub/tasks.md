---
description: "Implementation tasks for Private Plugin Catalog and In-App Provisioning"
---

# Tasks: Private Plugin Catalog and In-App Provisioning

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP and UI contract](contracts/hub.md), and [validation guide](quickstart.md).

**Conventions** `[P]` marks independent work on separate files once its prerequisites are complete. Paths are repository-relative. Field citations refer to the data-model table. Where the table groups fields in a phrase, the citations name those fields separately.

## Phase 1 — Setup

- [X] T001 Register the preview-default-off `pluginHub` toggle in `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`.
- [X] T002 [P] Define the Hub service boundary and edition adapter interfaces for entitlement, identity, stack registry, artifact storage, fleet delivery, audit and telemetry in `pkg/services/pluginhub/service.go`. Provide an unavailable OSS implementation.

## Phase 2 — Foundational prerequisites

- [X] T003 [P] Implement shared SQL tables, account-scoped keys and transactional outbox primitives in `pkg/services/sqlstore/migrations/pluginhub/migrations.go`, register them in `pkg/services/sqlstore/migrations/migrations.go`, and implement the repository transaction boundary in `pkg/services/pluginhub/store.go`. Story tasks implement domain-specific constraints.
- [X] T004 [P] Implement availability and action checks in `pkg/services/pluginhub/access.go`, resolving membership, stack and organization through edition authority. Gate authenticated requests, background jobs and stack execution. Allow entitled account admins to bootstrap account enablement through the policy route. Apply 404 for unavailable or foreign resources and 403 for missing in-scope grants.
- [X] T005 [P] Implement redacted audit projections and durable edition delivery in `pkg/services/pluginhub/audit.go`. Implement `Audit event.Event ID`, `Audit event.timestamp`, `Audit event.actor or automation identity`, `Audit event.action`, `Audit event.account`, `Audit event.origin`, `Audit event.plugin`, `Audit event.version`, `Audit event.optional stack`, `Audit event.optional organization`, `Audit event.outcome` from [data-model.md](data-model.md).
- [X] T006 [P] Implement source registration normalization and bounded server-side acquisition in `pkg/services/pluginhub/acquisition.go`. Apply transport, resolved destination, port and path policy to archives, each redirect, declared assets and dependencies. Support public CDN, account stores and registered hosts, with local-only enforcement in isolated mode. Implement `Source registration.account`, `Source registration.source ID`, `Source registration.allowed URL scope`, `Source registration.deployment locality` from [data-model.md](data-model.md).
- [X] T007 [P] Implement Hub-scoped package verification in `pkg/plugins/manager/signature/hub.go` using trusted Grafana public or account keys, signed origin, plugin ID, version and covered digests. Require complete file and asset coverage, reject unsafe extraction paths and links, and keep verified assets in staged local storage until promotion.
- [X] T008 [P] Implement shared account policy and key lookup in `pkg/services/pluginhub/trust.go`. Provide registry-backed canonical origins, account-scoped trust, revision checks and fail-closed air-gap behavior. Implement `Account policy.Account ID`, `Account policy.enabled`, `Account policy.air-gap mode`, `Account policy.concurrency limit`, `Account policy.policy revision`, `Account policy.active signing key ID`, `Signing key.account`, `Signing key.key ID`, `Signing key.public key`, `Signing key.fingerprint`, `Signing key.state`, `Signing key.activation time`, `Signing key.retirement time`, and `Stack policy.Account`, `Stack policy.stack`, `Stack policy.organization`, `Stack policy.initial opt-in`, `Stack policy.eligible plugin selections`, `Stack policy.canonical installation origin` from [data-model.md](data-model.md).
- [X] T009 Wire Hub into `pkg/server/wire.go` and `pkg/server/wireext/oss.go`, run `make gen-go`, and register the authenticated namespace and safe error mapping in `pkg/api/plugin_hub.go` and `pkg/api/api.go` per `specs/001-add-plugin-hub/contracts/hub.md`. Keep existing instance-local entry points available.

## Phase 3 — US1 · Submit and approve an internal plugin (P1, MVP)

**Goal** Authors submit immutable account-signed versions and curators review, approve or revoke them.

**Independent test** Submit a first signed build, inspect the review, confirm submit-only approval is denied, approve as curator, and verify eligibility through the service using two same-account stack identities and isolation from a second account. Verify identical retry, different-content conflict, comparison on a subsequent version and terminal revocation.

- [X] T010 [P] [US1] Implement immutable private version persistence and state transitions in `pkg/services/pluginhub/versions.go`. Use transactional actor, audit and reconciliation outbox writes for approval and revocation. Implement `Private version.Account`, `Private version.plugin ID`, `Private version.semantic version`, `Private version.manifest`, `Private version.manifest digest`, `Private version.package digest`, `Private version.source locator`, `Private version.key ID`, `Private version.signed scope`, `Private version.signature classification`, `Private version.status`, `Private version.author`, `Private version.approver`, `Private version.timestamps`, `Private version.optional template reference` from [data-model.md](data-model.md).
- [X] T011 [P] [US1] Implement account signing instructions and trusted signing identity projection in `pkg/services/pluginhub/signing.go`, using operator signing tooling and keeping private key material operator-owned.
- [X] T012 [US1] Implement submission verification, sanitized manifest and file inventory, requested permissions, and comparison against the highest currently approved prior semantic version in `pkg/services/pluginhub/review.go`. Return a first-submission marker when appropriate and emit submission audit events.
- [X] T013 [US1] Implement submission, review, approve and revoke handlers in `pkg/api/plugin_hub_submissions.go` and register them in `pkg/api/plugin_hub.go` per `specs/001-add-plugin-hub/contracts/hub.md`.
- [X] T014 [P] [US1] Build the author submission and curator review experience against the agreed contract in `public/app/features/plugins/admin/hub/reviewApi.ts` and `public/app/features/plugins/admin/hub/ReviewPage.tsx`.
- [X] T015 [US1] Mount gated Hub navigation and review routes in `public/app/routes/routes.tsx` using `public/app/features/plugins/admin/hub/HubRoutes.tsx`.

## Phase 4 — US2 · Install from one catalog (P1)

**Goal** Stack admins discover both origins and install verified versions with optional secure data-source provisioning.

**Independent test** Seed an approved private data-source version with a template and a public listing. Install both through the normal runtime, verify the configured connection and credential-safe preview, and check denial for unauthorized callers or invalid candidates.

- [X] T016 [P] [US2] Implement merged cursor pagination, explicit origin and trust, collision handling and local catalog fallback in `pkg/services/pluginhub/catalog.go`. Implement `Public listing.Public origin`, `Public listing.plugin ID`, `Public listing.version`, `Public listing.catalog metadata`, `Public listing.artifact reference` from [data-model.md](data-model.md). Keep public artifacts at their catalog source.
- [X] T017 [P] [US2] Implement submission template intake and credential-presence preview in `pkg/services/pluginhub/templates.go` and connect intake through `pkg/api/plugin_hub_submissions.go`. Validate data-source settings, store write-only values through Grafana Secrets Manager, and exclude values and secret references from client and observability projections. Implement `Configuration template.Private version reference`, `Configuration template.non-secret connection fields`, `Configuration template.credential field names mapped to opaque account secret references` from [data-model.md](data-model.md).
- [X] T018 [P] [US2] Implement installation identity, explicit origin and major switch intent, idempotent deployment creation, operation projection and generation fencing in `pkg/services/pluginhub/installations.go`. Implement `Installation.Account`, `Installation.stack`, `Installation.organization and plugin ID`, `Installation.origin`, `Installation.active version`, `Installation.active digest`, `Installation.optional pin`, `Installation.generation`, `Installation.managed data-source UID`, `Installation.latest outcome` and the manual intent and journal portions of `Deployment.Installation identity`, `Deployment.intent`, `Deployment.candidate digest`, `Deployment.candidate version`, `Deployment.expected generation`, `Deployment.deduplication key`, `Deployment.state`, `Deployment.attempts`, `Deployment.lease`, `Deployment.next attempt`, `Deployment.failure category`, `Deployment.activation journal` from [data-model.md](data-model.md).
- [X] T019 [P] [US2] Connect secure data-source provisioning by stable resource UID and scoped credential references in `pkg/services/provisioning/datasources/plugin_hub.go`. Preserve unrelated resources and support restoring the prior Hub-managed configuration.
- [X] T020 [US2] Implement stage, promote and restore operations in `pkg/plugins/manager/hub_installer.go`. Preflight plugin IDs and aliases against the stack registry, apply scoped policy to dependencies, and use the existing loader and registration checks for app and data-source capabilities.
- [X] T021 [US2] Integrate execution in `pkg/services/pluginsintegration/plugin_hub_executor.go`. Serialize by stack, organization and plugin, recheck authorization, eligibility and trust before activation, journal deployment and provisioning, and recover or reverse partial activation while preserving the working generation. Audit install outcomes.
- [X] T022 [US2] Implement catalog, stack preview, deployment submission and status routes in `pkg/api/plugin_hub_catalog.go`, `pkg/api/plugin_hub_deployments.go` and `pkg/api/plugin_hub.go` per `specs/001-add-plugin-hub/contracts/hub.md`. Return stable safe failure categories and the asynchronous operation ID.
- [X] T023 [P] [US2] Implement origin-aware catalog browsing, credential-presence preview, explicit change confirmation and safe deployment status in `public/app/features/plugins/admin/hub/installApi.ts` and `public/app/features/plugins/admin/hub/CatalogPage.tsx` against the agreed contract.
- [X] T024 [US2] Mount the catalog and installation routes in `public/app/features/plugins/admin/hub/HubRoutes.tsx`.

## Phase 5 — US3 · Provision, update, and pin across the fleet (P2)

**Goal** Reconcile eligible releases across stacks while honoring opt-in, pins and working versions.

**Independent test** Use a pinned stack, an unpinned opted-in stack and an empty opted-out stack. Approve a compatible version, check each outcome, then inject a transient and a terminal failure. Verify concurrency bounds, deduplicated recovery and the revoked-version operator notice.

- [X] T025 [P] [US3] Implement stack selections, initial opt-in, per-account concurrency configuration and eligible same-origin pin changes in `pkg/services/pluginhub/fleet_policy.go`. Audit pin changes and apply account-admin or target install grant checks. Implement `Stack policy.Account`, `Stack policy.stack`, `Stack policy.organization`, `Stack policy.initial opt-in`, `Stack policy.eligible plugin selections`, `Stack policy.canonical installation origin`, `Account policy.Account ID`, `Account policy.enabled`, `Account policy.air-gap mode`, `Account policy.concurrency limit`, `Account policy.policy revision`, `Account policy.active signing key ID`, and `Installation.Account`, `Installation.stack`, `Installation.organization and plugin ID`, `Installation.origin`, `Installation.active version`, `Installation.active digest`, `Installation.optional pin`, `Installation.generation`, `Installation.managed data-source UID`, `Installation.latest outcome` from [data-model.md](data-model.md) for fleet policy and pins.
- [X] T026 [P] [US3] Implement durable queue deduplication, renewable per-account leases, bounded retries and fenced writes in `pkg/services/pluginhub/queue.go`. Implement `Deployment.Installation identity`, `Deployment.intent`, `Deployment.candidate digest`, `Deployment.candidate version`, `Deployment.expected generation`, `Deployment.deduplication key`, `Deployment.state`, `Deployment.attempts`, `Deployment.lease`, `Deployment.next attempt`, `Deployment.failure category`, `Deployment.activation journal` from [data-model.md](data-model.md).
- [X] T027 [US3] Consume approval and revocation outbox events and reconcile candidates in `pkg/services/pluginhub/reconcile.go`. Provision selected opted-in stacks, update eligible unpinned installations within the active major, and respect pins. Reuse the stack executor and recheck current trust and eligibility on execution. Report per-stack outcomes, flag revoked active versions for operator action and audit automated updates.
- [X] T028 [US3] Implement stack policy and pin routes in `pkg/api/plugin_hub_fleet.go` and register them in `pkg/api/plugin_hub.go` per `specs/001-add-plugin-hub/contracts/hub.md`.
- [X] T029 [P] [US3] Implement opt-in, selections, pins and per-stack rollout status including revoked-version notices in `public/app/features/plugins/admin/hub/fleetApi.ts` and `public/app/features/plugins/admin/hub/FleetPage.tsx` against the agreed contract.
- [X] T030 [US3] Mount fleet routes in `public/app/features/plugins/admin/hub/HubRoutes.tsx`.

## Phase 6 — US4 · Manage trust in connected and air-gapped deployments (P2)

**Goal** Account admins manage sources and signing trust and onboard signed legacy first-party plugins locally or in connected deployments.

**Independent test** With outbound connectivity blocked, install a signed designated first-party plugin from a local registered source, reject the unsigned equivalent and observe zero upstream catalog, key or telemetry attempts. Demonstrate signing-key overlap and rejection after retirement.

- [X] T031 [P] [US4] Implement revisioned account enablement, source registration, first-party designation and signing key activation, overlap and retirement in `pkg/services/pluginhub/policy.go`. Implement `Account policy.Account ID`, `Account policy.enabled`, `Account policy.air-gap mode`, `Account policy.concurrency limit`, `Account policy.policy revision`, `Account policy.active signing key ID`, `Signing key.account`, `Signing key.key ID`, `Signing key.public key`, `Signing key.fingerprint`, `Signing key.state`, `Signing key.activation time`, `Signing key.retirement time`, `Source registration.account`, `Source registration.source ID`, `Source registration.allowed URL scope`, `Source registration.deployment locality`, and `First-party designation.account`, `First-party designation.plugin ID` from [data-model.md](data-model.md). Apply private signed-only rules for designated plugins.
- [X] T032 [P] [US4] Integrate connected Grafana public trust refresh and isolated local-bundle loading in `pkg/services/pluginsintegration/keyretriever/hub.go`. Enforce the air-gap boundary before upstream catalog, key and telemetry calls in `pkg/services/pluginhub/airgap.go`, and use configured local artifacts and cached catalog metadata when available.
- [X] T033 [US4] Implement account admin policy GET and PATCH and stale revision handling in `pkg/api/plugin_hub_policy.go` and register them in `pkg/api/plugin_hub.go` per `specs/001-add-plugin-hub/contracts/hub.md`.
- [X] T034 [P] [US4] Implement account enablement, concurrency settings, sources, first-party IDs and the public-key lifecycle UI in `public/app/features/plugins/admin/hub/policyApi.ts` and `public/app/features/plugins/admin/hub/PolicyPage.tsx` against the agreed contract.
- [X] T035 [US4] Mount trust policy routes in `public/app/features/plugins/admin/hub/HubRoutes.tsx`.

## Phase 7 — Cross-cutting validation and release

- [X] T036 [P] Instrument publication, approval, install and update latency, complete and incomplete rollouts, pin coverage and unsigned-setting adoption in `pkg/services/pluginhub/telemetry.go`. Use the enabled edition pipeline, apply the air-gap gate, omit credential information and avoid account or plugin IDs as metric labels. Review against `contribute/backend/instrumentation.md`.
- [X] T037 [P] Prepare the GA enablement and operator guide in `docs/sources/administration/plugin-hub/index.md` covering scope, signing and rotation, data-source provisioning, revocation and recovery, and local-only operation.
- [ ] T038 Execute and record the acceptance scenarios in `specs/001-add-plugin-hub/quickstart.md` using entitled edition fixtures. Cover authorization, rollback, retry, offline traffic, and toggle or entitlement removal with instance-local management still available. Follow repository main-sync and test guidance for the focused suites. Include repository-required regression coverage for the new behavior in those suites.
- [ ] T039 Record private preview, AppSec sign-off, GA documentation availability, confirmed release dates and Cloud cohorts in `specs/001-add-plugin-hub/release-readiness.md`. Capture first-attempt usability in preview and define the observation windows and reporting for SC-001 through SC-005.

## Dependencies and parallel execution

```text
Setup → Foundation → US1 → US2 → US3
                            └─→ US4 administration
US2 install + US4 administration → US4 isolated installation validation
US1 + US2 + US3 + US4 → Cross-cutting validation → Release readiness
```

- **US1** After foundation, T010 and T011 can run together, and T014 can proceed against the contract. Use seeded trust and source policy through the edition fixture.
- **US2** T016–T019 and T023 touch distinct files and can proceed together after US1. T021 requires T018–T020. Validate with seeded approved versions.
- **US3** T025 and T026 can proceed together after US2, with T029 developed against the contract in parallel. T027 integrates policy, queue and the US2 executor. Validate with seeded stack and installation states.
- **US4** T031, T032 and T034 can proceed on separate files once shared policy exists and the catalog outbound integration from T016 is available. The isolated installation checkpoint uses US2 and can run independently of fleet automation.
- Serialize shared route registration and navigation edits. Stage backend and frontend changes in focused PRs per repository guidance. T036 and T037 can proceed in parallel after the relevant service behavior has landed.

## Implementation strategy

1. Deliver setup, foundation and US1 as the MVP. Validate a signed submission through account-wide eligibility with the edition fixture.
2. Add US2 for manual installation and secure provisioning, then add US3 for fleet policy and reconciliation. Implement US4 administration alongside fleet work where dependencies permit.
3. Complete the entitled and isolated validation gates. Use private preview feedback and AppSec sign-off before Enterprise GA, then phase Cloud enablement by cohort.

The specification supplies acceptance criteria and the quickstart supplies execution scenarios. This checklist schedules those checks and omits a separate test-first phase.

## Implementation validation

- The implementation uses Grafana's existing plugin admin HTTP client. The Hub checks account capabilities before showing navigation and privileged controls.
- Provision non-core dependencies as separate approved deployments through the Hub. The stack loader checks their verified registration before activating a dependent plugin.
- T038 remains open for the entitled Enterprise or Grafana Cloud acceptance run. The quickstart records the local suites and the scenarios that still need the edition fixture.
- T039 remains open for preview observations, AppSec approval, documentation publication, and release management confirmation. The release-readiness record lists the evidence required for each gate.
