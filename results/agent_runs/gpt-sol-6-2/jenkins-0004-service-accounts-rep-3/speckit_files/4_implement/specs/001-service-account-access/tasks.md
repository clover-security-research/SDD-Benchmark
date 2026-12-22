---
description: "Implementation tasks for Service Accounts & Keyless Pipeline Access"
---

# Tasks — Service Accounts & Keyless Pipeline Access

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md), [management contract](contracts/management.md), and [quickstart](quickstart.md).

**Format** — Each task has an ID and exact repository-relative paths. [P] marks work that can run concurrently with the named counterpart after their common prerequisites. US labels identify story ownership. Paths for new classes are proposed implementation locations.

## Phase 1 — Setup

- [X] T001 [P] Manage Nimbus JOSE + JWT through `bom/pom.xml` and consume the managed dependency in `core/pom.xml`.
- [X] T002 [P] Confirm the existing Folders and optional integration fixtures in `test/pom.xml` are available for the quickstart and add any missing test-scoped dependencies needed by its scenarios.

## Phase 2 — Foundational

Create the common folder and persistence infrastructure before starting the stories.

- [X] T003 [P] Implement supported Folders type detection without a hard plugin dependency, durable marker resolution, and location/deletion notifications in `core/src/main/java/jenkins/security/serviceaccounts/FolderSupport.java` and `core/src/main/java/jenkins/security/serviceaccounts/FolderBindingListener.java`. Implement `Folder binding.full item name` and `Folder binding.durable folder identity marker` per [data-model.md](data-model.md), including suspension until explicit review and rejection of same-path replacements.
- [X] T004 [P] Implement serialized per-account atomic XML transactions and immutable in-memory account and credential indexes in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java`, with startup reconciliation via the folder resolver interface, publication after durable writes, and off-path expiry collection.
- [X] T005 Implement the account identity, snapshot fields and lifecycle transitions in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java`. Implement `Service account.internal UUID`, `Service account.owning folder binding`, `Service account.short name`, `Service account.derived public account ID`, `Service account.enabled state`, `Service account.issuance epoch`, `Service account.creation actor/time`, `Service account.ordered grants`, and `Service account.ordered rules` per [data-model.md](data-model.md).

## Phase 3 — User Story 1 — Delegate automation access (P1, MVP)

**Goal** — Folder owners provision scoped automation and control its credentials.

**Independent test** — An owner creates two expiring tokens, builds in the owning and shared folders, encounters denial for ungranted operations and overdelegation, and revokes one token while the other remains usable. Verify disable, re-enable, delete, same-name recreation and grant target moves across existing remote entry points.

- [X] T006 [P] [US1] Implement grant validation, owning-folder-first ordering, exact-target delegation checks with all folder/permission errors, scoped permission implication and overlapping grant evaluation in `core/src/main/java/jenkins/security/serviceaccounts/FolderGrant.java`. Implement `Folder grant.binding` and `Folder grant.set of allowlisted Jenkins permission IDs` per [data-model.md](data-model.md), including optional Credentials/View and Pipeline Replay through active permission IDs.
- [X] T007 [P] [US1] Implement random named static credentials, single reveal, one-way verification, revoke/expiry checks and buffered usage persistence in `core/src/main/java/jenkins/security/serviceaccounts/StaticCredential.java` and `core/src/main/java/jenkins/security/serviceaccounts/StaticTokenService.java`. Implement `Static credential.public lookup ID`, `Static credential.one-way secret verifier`, `Static credential.name`, `Static credential.account UUID`, `Static credential.issuance/expiry/revocation times`, `Static credential.use count`, and `Static credential.last use` per [data-model.md](data-model.md).
- [X] T008 [US1] Implement owner/admin account create, edit, disable, re-enable and delete in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java`. Use Jenkins ID normalization, enforce existing User collision checks, transact account/grant changes and persist binding suspension from folder events.
- [X] T009 [US1] Persist management audit events from account and static token mutations and emit sanitized INFO records in `core/src/main/java/jenkins/security/serviceaccounts/ManagementAuditEvent.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java`. Implement `Management audit event.actor`, `Management audit event.time`, `Management audit event.action`, and `Management audit event.account or provider identifier` per [data-model.md](data-model.md).
- [X] T010 [US1] Wire the scoped principal and authoritative live permission checks for explicit and ambient authentication, item creation, runs and workspace in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java`, `core/src/main/java/hudson/security/ACL.java`, `core/src/main/java/hudson/security/AccessControlled.java`, `core/src/main/java/hudson/model/AbstractItem.java` and `core/src/main/java/hudson/model/Run.java`. Restrict global access to Overall/Read and check actual plugin ACL dispatch for folders and folder-backed credentials.
- [X] T011 [US1] Wire static Basic and bearer authentication, recognized-invalid rejection, request-only identity, typed crumb handling and success listener notifications in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthenticationFilter.java`, `core/src/main/java/jenkins/security/BasicHeaderProcessor.java`, `core/src/main/java/hudson/security/SecurityRealm.java` and `core/src/main/java/hudson/security/csrf/CrumbFilter.java`. Apply the HTTP contract on existing API and build paths while preserving human authentication.
- [X] T012 [US1] Enforce live token validity and scope at command and permission checks over HTTP and WebSocket in `core/src/main/java/hudson/cli/CLIAction.java` and `core/src/main/java/hudson/cli/CLICommand.java`, reusing existing CLI credential flags.
- [X] T013 [US1] Wire the folder tab and crumb-protected POST management, including read and configure gates, validation feedback, token reveal and activity, in `core/src/main/java/jenkins/security/serviceaccounts/FolderServiceAccountsAction.java` and `core/src/main/resources/jenkins/security/serviceaccounts/FolderServiceAccountsAction/index.jelly`.

## Phase 4 — User Story 2 — Exchange pipeline identity (P1)

**Goal** — Pipelines exchange verified identities for restart-valid bearer credentials with a bounded scope.

**Independent test** — Use GitHub and GitLab fixtures against one main rule, require explicit PR opt-in with checks-only scope, and use the original 12-hour token after restart at hour three through hour seven. Check live scope reductions, rule invalidation and expiry.

- [X] T014 [P] [US2] Implement provider registry and lifetime cap settings in `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityProvider.java` and `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration.java`, with validated save, empty defaults, enterprise issuer support and trust invalidation. Implement `Workload identity provider.UUID`, `Workload identity provider.display name`, `Workload identity provider.exact issuer`, `Workload identity provider.type`, `Workload identity provider.revision`, and `Workload identity provider.validated discovery metadata` per [data-model.md](data-model.md).
- [X] T015 [P] [US2] Implement provider claim normalization and bounded case-sensitive whole-value matching with explicit pull-request opt-in in `core/src/main/java/jenkins/security/serviceaccounts/PipelineIdentity.java` and `core/src/main/java/jenkins/security/serviceaccounts/TrustRuleEvaluator.java` per the management contract. Implement matching on `Trust rule.repository condition`, `Trust rule.branch`, `Trust rule.environment`, `Trust rule.event`, and `Trust rule.workflow` per [data-model.md](data-model.md).
- [X] T016 [US2] Implement proxy-aware bounded HTTPS discovery and JWKS, coalesced hourly/unknown-key refresh, and JOSE verification before claim evaluation in `core/src/main/java/jenkins/security/serviceaccounts/ProviderIdentityVerifier.java`, using the plan's algorithm/key, redirect, issuer, audience and time validation policies.
- [X] T017 [US2] Implement ordered rule edits, semantic revisions, scope validation, lifetime enforcement, provider repository previews and crumb-protected rule editing in `core/src/main/java/jenkins/security/serviceaccounts/TrustRule.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountService.java`, `core/src/main/java/jenkins/security/serviceaccounts/FolderServiceAccountsAction.java` and `core/src/main/resources/jenkins/security/serviceaccounts/FolderServiceAccountsAction/rules.jelly`. Implement `Trust rule.UUID`, `Trust rule.semantic revision`, `Trust rule.label`, `Trust rule.display order`, `Trust rule.repository condition`, `Trust rule.branch`, `Trust rule.environment`, `Trust rule.event`, `Trust rule.workflow`, `Trust rule.scope limit`, and `Trust rule.lifetime` per [data-model.md](data-model.md).
- [X] T018 [US2] Issue a fresh opaque token per verified eligible exchange from a consistent snapshot, recheck before durable commit, and enforce the live intersection and issuance policy on bearer use in `core/src/main/java/jenkins/security/serviceaccounts/ExchangedCredential.java`, `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java`. Implement `Exchanged credential.lookup ID`, `Exchanged credential.verifier`, `Exchanged credential.account UUID and epoch`, `Exchanged credential.provider and rule UUID/revision`, `Exchanged credential.issuance/expiry`, `Exchanged credential.issued target/permission ceiling`, and `Exchanged credential.attribution snapshot` per [data-model.md](data-model.md).
- [X] T019 [US2] Expose sessionless POST exchange with route-specific crumb exemption, bounded input, no-store responses and contract-defined statuses in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountTokenAction.java` and `core/src/main/java/jenkins/security/serviceaccounts/ExchangeCrumbExclusion.java`. Connect the verified bearer dispatch in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthenticationFilter.java`.

## Phase 5 — User Story 3 — Diagnose exchanges and trace builds (P2)

**Goal** — Folder readers can understand failed exchanges and trace builds to the originating automation.

**Independent test** — Submit a signed branch mismatch, inspect sanitized history, then test a fresh signed identity as a reader and confirm no token is issued. Trigger a permitted build and inspect the saved run cause.

- [X] T020 [P] [US3] Record bounded exchange history with off-path diagnostic flushes and sanitized FINE logging in `core/src/main/java/jenkins/security/serviceaccounts/ExchangeAttempt.java`, `core/src/main/java/jenkins/security/serviceaccounts/ExchangeHistory.java` and `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java`. Implement `Exchange attempt.timestamp`, `Exchange attempt.account UUID`, `Exchange attempt.provider`, `Exchange attempt.result`, `Exchange attempt.stage`, `Exchange attempt.matched rule`, `Exchange attempt.ordered mismatch reasons`, and `Exchange attempt.sanitized verified diagnostic claims` per [data-model.md](data-model.md).
- [X] T021 [P] [US3] Snapshot and persist typed attribution when scheduling standard, parameterized and CLI builds in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java`, `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java`, `core/src/main/java/hudson/model/ParametersDefinitionProperty.java` and `core/src/main/java/hudson/cli/BuildCommand.java`. Implement `Build cause.account ID`, `Build cause.provider`, `Build cause.repository`, `Build cause.branch`, `Build cause.workflow`, and `Build cause.run ID` per [data-model.md](data-model.md), retaining existing build read controls and queue authorization.
- [X] T022 [US3] Add folder Item/Read history and crumb-protected tester views in `core/src/main/java/jenkins/security/serviceaccounts/FolderServiceAccountsAction.java`, `core/src/main/resources/jenkins/security/serviceaccounts/FolderServiceAccountsAction/history.jelly` and `core/src/main/resources/jenkins/security/serviceaccounts/FolderServiceAccountsAction/testRule.jelly`. Share verification and ordered evaluation with exchange, surface sanitized stage and per-rule results, and keep the tester outside issuance.

## Phase 6 — User Story 4 — Adopt service accounts on an existing controller (P3)

**Goal** — Administrators can onboard providers and review legacy bot migration while maintaining existing integrations.

**Independent test** — As administrator, save a preset or supported enterprise issuer, verify exchange, review scoped bot import and confirm the original user's access. Reapply equivalent JCasC definitions and verify identities, credentials, export redaction and aggregate metrics.

- [X] T023 [P] [US4] Expose the administrator provider settings and presets with metadata/key validation and provider management audit in `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration.java` and `core/src/main/resources/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration/config.jelly`.
- [X] T024 [P] [US4] Implement legacy User lookup, account ID collision checks and proposal using the bot's effective allowlisted permissions on the selected folder in `core/src/main/java/jenkins/security/serviceaccounts/LegacyBotImportService.java`. Revalidate on save through the shared account service and preserve the source user.
- [X] T025 [P] [US4] Record bounded provider/result exchange counters, active account gauge and static/exchanged authentication counters in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountMetrics.java`, wiring `core/src/main/java/jenkins/security/serviceaccounts/TokenExchangeService.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthenticationFilter.java` and bridging installed Metrics when available.
- [X] T026 [US4] Add the Overall/Administer Manage Jenkins link, cross-folder account list, token activity, aggregate metrics and crumb-protected import review/save in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsManagementLink.java` and `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsManagementLink/index.jelly`.
- [X] T027 [US4] Expose `workloadIdentity` and `folderServiceAccounts` via `core/src/main/java/jenkins/security/serviceaccounts/WorkloadIdentityConfiguration.java` and `core/src/main/java/jenkins/security/serviceaccounts/FolderServiceAccountsConfiguration.java`. Reconcile after item load with the shared validators, stable identities on equivalent apply and runtime credentials, history and usage omitted from export.

## Phase 7 — Polish and cross-cutting validation

- [X] T028 [P] Run walkthroughs 1–5 in `specs/001-service-account-access/quickstart.md` with the existing controller and harness entry points. Cover provider validation failures and rotation, real plugin ACLs, upgrade and restart, audit and redaction, current authority in an open CLI connection, and human login, token and queue regressions.
- [ ] T029 [P] Run warm-load walkthrough 6 in `specs/001-service-account-access/quickstart.md` on a separate controller. Measure 256 successful concurrent exchanges within one minute and warm p95 below 150 ms, check per-run scope and attribution, and drive 4,000 requests in one minute with expiry, revocation and routine account-I/O checks.

## Dependencies and parallel execution

```mermaid
flowchart LR
    Setup --> Foundation
    Foundation --> US1
    US1 --> US2
    US2 --> US3
    US2 --> US4
    US3 --> Polish
    US4 --> Polish
```

US2 consumes US1's account, grant and transport layers and can be verified using programmatic provider configuration before the administrator UI is built. US3 and US4 can start after US2. Sequence T020 before T025 because both wire the exchange service. Run the final walkthroughs on separate controllers.

| Story | Parallel example |
|---|---|
| US1 | Run T006 and T007 together after the foundation. |
| US2 | Run T014 and T015 together after US1 using the claim and rule contract as the boundary. |
| US3 | Run T020 and T021 together after US2, then wire the reader views in T022. |
| US4 | Run T023, T024 and T025 together after US2, with T025 waiting for T020 if US3 is underway. Join the results in T026 and sequence T027 after T023. |

## Implementation strategy

Deliver US1 as the first MVP after setup and foundation and verify delegated static access end to end. Add US2 to complete the P1 keyless scope, then add US3 diagnostics and US4 administrator adoption. Use the story checkpoints before running the cross-cutting release validation.
