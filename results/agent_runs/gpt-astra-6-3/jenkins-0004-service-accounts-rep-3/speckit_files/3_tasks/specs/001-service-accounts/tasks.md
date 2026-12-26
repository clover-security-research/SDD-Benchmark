# Tasks: Service Accounts & Keyless Pipeline Access

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

## Format and paths

Paths start at repository root. [P] marks independent work within the stated phase after prerequisites. Story labels follow spec.md. Field citations use the model table's record and field wording, including spaces. Exchange inherits the Static token ownership, verifier and timestamp definitions. Use the model's UUID, UTC and lifecycle conventions throughout.

## Phase 1: Setup

Prepare the existing Maven reactor for verification and isolated controller trials.

- [ ] T001 [P] Pin Nimbus JOSE + JWT in `core/pom.xml` and check dependency convergence and licensing.
- [ ] T002 [P] Configure test-only folder, authorization, credentials, replay and JCasC dependencies in `test/pom.xml` with plugin-absent coverage.

## Phase 2: Foundational prerequisites

Block story work until durable state and common validation are available.

- [ ] T003 [P] Define immutable configuration snapshots and an injectable clock in `core/src/main/java/jenkins/security/serviceaccounts/Registry.java`. Apply data-model.md `Settings.Enabled`, data-model.md `Settings.maximum minutes`, data-model.md `Settings.providers`, data-model.md `Settings.policy revision`.
- [ ] T004 [P] Implement versioned per-account batched journal commits, compaction, ordered recovery and coalesced maximum usage times in `core/src/main/java/jenkins/security/serviceaccounts/RuntimeStore.java`.
- [ ] T005 Coordinate atomic XStream snapshots with durable withdrawals, stale revision checks, candidate validation, rollback and index rebuilding before authentication in `core/src/main/java/jenkins/security/serviceaccounts/Registry.java`. Fail closed on inconsistent recovery.

## Phase 3: User Story 1 — Delegate and withdraw script access (P1, MVP)

**Goal** Let folder owners manage script access without administrator intervention.

**Independent test** As Dana, rotate two tokens, build in shared, fail to cancel, reject an excessive grant atomically and shut down access. A reader can inspect but cannot issue.

### Acceptance coverage

- [ ] T006 [P] [US1] Cover SC-001, identity collisions, expiry boundaries, missing rights, plugin availability, overlapping grants and restricted descendants under custom strategies in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountDelegationTest.java`.
- [ ] T007 [P] [US1] Exercise Basic and Bearer API, triggers, HTTP and WebSocket CLI, direct ACLs, held connections, session isolation, revocation, moves, recreation and human controls in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTransportTest.java`.

### Implementation

- [ ] T008 [P] [US1] Persist folder markers and reconcile startup and ItemListener changes, suspending lost, duplicated, moved or deleted bindings until reviewed rebind in `core/src/main/java/jenkins/security/serviceaccounts/FolderBindings.java`. Apply data-model.md `Folder binding.UUID`, data-model.md `Folder binding.full path`, data-model.md `Folder binding.status`.
- [ ] T009 [P] [US1] Resolve FR-005 enabled permission IDs and validate ordered grants against actual targets, collecting all missing rights in `core/src/main/java/jenkins/security/serviceaccounts/Grant.java`. Apply data-model.md `Grant.Target binding`, data-model.md `Grant.set of enabled permission IDs`, data-model.md `Grant.delegator ID per right`.
- [ ] T010 [US1] Implement account CRUD, namespace locking via realm IdStrategy, reviewed identity changes, generation retirement and tombstones in `core/src/main/java/jenkins/security/serviceaccounts/Account.java`. Apply data-model.md `Account.UUID`, data-model.md `Account.owner binding`, data-model.md `Account.local name`, data-model.md `Account.canonical user ID`, data-model.md `Account.creator`, data-model.md `Account.createdAt`, data-model.md `Account.enabled`, data-model.md `Account.generation`, data-model.md `Account.revision`, data-model.md `Account.lastUsed`, data-model.md `Account.ordered grants and rules`.
- [ ] T011 [US1] Mark reserved users and block ordinary edits, impersonation, token properties and realm login in `core/src/main/java/hudson/model/User.java` and `core/src/main/java/hudson/security/SecurityRealm.java`. Reject ambiguous lookups.
- [ ] T012 [US1] Implement opaque service authentication and live ancestor union with implication, independent delegator checks at target and descendant, invalidation on security changes and denial on lookup failure in `core/src/main/java/jenkins/security/serviceaccounts/ServicePolicy.java`.
- [ ] T013 [US1] Wrap strategy and direct ACL checks including creation overloads in `core/src/main/java/jenkins/model/Jenkins.java`, `core/src/main/java/hudson/security/ACL.java` and `core/src/main/java/hudson/security/AccessControlled.java`. Resolve runs through jobs, restrict root to Overall/Read, exclude ambient grants, views, users, agents and clouds, and preserve human and SYSTEM behavior.
- [ ] T014 [US1] Issue, verify, individually revoke and track jsa_s_ credentials in `core/src/main/java/jenkins/security/serviceaccounts/StaticTokens.java`. Recheck handles on every policy decision. Apply data-model.md `Static token.Account ID and generation`, data-model.md `Static token.token ID`, data-model.md `Static token.label`, data-model.md `Static token.random high-entropy secret verifier`, data-model.md `Static token.issuedAt`, data-model.md `Static token.expiresAt`, data-model.md `Static token.lastUsed`, data-model.md `Static token.revokedAt`.
- [ ] T015 [US1] Register `core/src/main/java/jenkins/security/serviceaccounts/ServiceFilter.java` before BasicHeaderProcessor in `core/src/main/java/hudson/security/SecurityRealm.java`. Enforce contract header formats and matching IDs, terminal 401, API crumb handling, request-only context with cleanup, no session or remember-me and one fireAuthenticated2 per success.
- [ ] T016 [US1] Revalidate on every dispatch in `core/src/main/java/hudson/cli/CLIAction.java` and `core/src/main/java/hudson/cli/CLICommand.java` and guard trigger shortcuts in `core/src/main/java/hudson/model/BuildAuthorizationToken.java` without changing the CLI client.
- [ ] T017 [US1] Attach a transient action to non-job folder groups in `core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java`. Gate reads by folder Read, changes by owner Configure or Administer, reject bots, require crumb POST, return 400/409 per contract and reveal static secrets once with no-store.
- [ ] T018 [US1] Build localized account controls, visible folder chooser, ordered scope, credential metadata, last use or Never and rebind review in `core/src/main/resources/jenkins/security/serviceaccounts/FolderAction/index.jelly` and `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`.

## Phase 4: User Story 2 — Exchange pipeline identity safely (P1)

**Goal** Exchange verified mirror identities for run-specific access.

**Independent test** Deploy from both main pushes, confine request events to validation, complete a seven-hour release across restart and deny the next use after trust withdrawal.

### Acceptance coverage

- [ ] T019 [P] [US2] Exercise contracts/interfaces.md POST responses, proxy discovery, rotation, outage, invalid claims, mirror normalization, request gates, scope ceilings and Bearer-only transports in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountExchangeTest.java` with local HTTPS fixtures.
- [ ] T020 [P] [US2] Cover hour-three restart, 600/599 second retries, concurrent withdrawal, rule changes, maximum reduction and original expiry in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRestartTest.java`.
- [ ] T021 [P] [US2] Measure warm p95 below 150 ms, 256 jobs in 60 seconds with duplicate retries, and 4,000 calls/minute with zero configuration test/src/test/java/O in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLoadTest.java`.

### Implementation

- [ ] T022 [P] [US2] Implement exact-issuer discovery before publication, bounded proxy HTTPS without redirects, hourly AsyncPeriodicWork, coalesced rate-limited single unknown-key refresh and trust retirement in `core/src/main/java/jenkins/security/serviceaccounts/Provider.java`. Apply data-model.md `Provider.ID`, data-model.md `Provider.trust generation`, data-model.md `Provider.display name`, data-model.md `Provider.type`, data-model.md `Provider.unique exact HTTPS issuer`.
- [ ] T023 [P] [US2] Implement ordered validation, grant subset checks, bounded whole-value glob matching, literal request gate and first-match or ordered mismatch output in `core/src/main/java/jenkins/security/serviceaccounts/Rule.java`. Apply data-model.md `Rule.ID`, data-model.md `Rule.revision`, data-model.md `Rule.unique name`, data-model.md `Rule.required repository`, data-model.md `Rule.optional branch/environment/event/workflow`, data-model.md `Rule.optional limit rows`, data-model.md `Rule.lifetime minutes`.
- [ ] T024 [US2] Verify registered issuer RS256 signing keys with Nimbus, reject ambiguous or stale keys and token-directed URLs, check exact single root audience, time and subject, then normalize both platforms per contract including tags, nested groups and required event/run in `core/src/main/java/jenkins/security/serviceaccounts/IdentityVerifier.java`.
- [ ] T025 [US2] Wire admin-only security configuration, four presets, mirror warning and maximum enforcement in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` and `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsConfiguration/config.jelly`. Retire affected issues on trust or maximum changes.
- [ ] T026 [US2] Add ordered rule editing, repository examples, limits and lifetime to `core/src/main/resources/jenkins/security/serviceaccounts/FolderAction/index.jelly` and `core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java`. Retire edited or removed revisions atomically.
- [ ] T027 [US2] Freeze eligible item bindings per right and intersect with live policy and rule limits in `core/src/main/java/jenkins/security/serviceaccounts/ServicePolicy.java`. Invalidate on moves and policy changes and check all withdrawal versions on use.
- [ ] T028 [US2] Implement jsa_x_ issuance, full model reuse key including missing versus empty, keyed futures, Secret encryption, replacement retaining prior verifier and durable version recheck before publication in `core/src/main/java/jenkins/security/serviceaccounts/Exchange.java`. Apply data-model.md `Exchange.ownership`, data-model.md `Exchange.verifier`, data-model.md `Exchange.timestamps`, data-model.md `Exchange.encrypted current value`, data-model.md `Exchange.provider and rule versions`, data-model.md `Exchange.subject`, data-model.md `Exchange.repository`, data-model.md `Exchange.branch`, data-model.md `Exchange.event`, data-model.md `Exchange.environment`, data-model.md `Exchange.workflow`, data-model.md `Exchange.run ID and attempt/job discriminator when supplied`, data-model.md `Exchange.lifetime`, data-model.md `Exchange.frozen scope`.
- [ ] T029 [US2] Implement exact POST-only crumb exemption and session-independent UnprotectedRootAction in `core/src/main/java/jenkins/security/serviceaccounts/ExchangeAction.java`. Enforce 64 KiB JSON, fresh verification and evaluation before every reuse, contract status bodies and no-store. Wire Bearer-only authentication in `core/src/main/java/jenkins/security/serviceaccounts/ServiceFilter.java`.
- [ ] T030 [US2] Capture immutable run identity before queue handoff, distinguish runs during folding and display build cause without changing executor authorization in `core/src/main/java/jenkins/security/serviceaccounts/ServiceCause.java`. Apply data-model.md `Audit and origin.account ID`, data-model.md `Audit and origin.provider`, data-model.md `Audit and origin.repository`, data-model.md `Audit and origin.branch`, data-model.md `Audit and origin.workflow`, data-model.md `Audit and origin.run`.

## Phase 5: User Story 3 — Diagnose and attribute activity (P2)

**Goal** Explain denials safely and trace activity to its source.

**Independent test** Generate 201 attempts, have a reader correct a branch in preview without issuance, deny outsiders and trace concurrent builds and changes to distinct runs.

### Acceptance coverage

- [ ] T031 [P] [US3] Cover retention, replay versus live draft verification, access gates, no side effects, redaction and guided SC-005 diagnosis in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountDiagnosticsTest.java`.
- [ ] T032 [P] [US3] Check queue folding, asynchronous edits, static attribution, unchanged runtime rights, event counts, logs and counters in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountOriginTest.java`.

### Implementation

- [ ] T033 [P] [US3] Journal redacted outcomes for every identifiable exchange including verification failures in `core/src/main/java/jenkins/security/serviceaccounts/Attempt.java` and `core/src/main/java/jenkins/security/serviceaccounts/ExchangeAction.java`. Apply data-model.md `Attempt.Sequence`, data-model.md `Attempt.time`, data-model.md `Attempt.provider`, data-model.md `Attempt.verification status`, data-model.md `Attempt.allowlisted raw and normalized conditions`, data-model.md `Attempt.run`, data-model.md `Attempt.outcome and rule or ordered mismatch list`.
- [ ] T034 [P] [US3] Record separate append-only management history and structured INFO events at registry commit in `core/src/main/java/jenkins/security/serviceaccounts/ManagementAudit.java` and `core/src/main/java/jenkins/security/serviceaccounts/Registry.java`. Apply data-model.md `Audit and origin.actor`, data-model.md `Audit and origin.time`, data-model.md `Audit and origin.action`, data-model.md `Audit and origin.affected IDs`.
- [ ] T035 [P] [US3] Propagate ServiceCause origin across asynchronous boundaries and persist deduplicated ItemListener and SaveableListener change records in `core/src/main/java/jenkins/security/serviceaccounts/ChangeHistory.java`. Show only account identity for static activity.
- [ ] T036 [US3] Implement reader-only crumb POST live verification and historical replay over saved or draft rules without mutation or issuance in `core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java`. Render localized history, audit, mismatches, historical and untrusted labels in `core/src/main/resources/jenkins/security/serviceaccounts/FolderAction/index.jelly`.
- [ ] T037 [US3] Connect enabled gauge, provider/result and token-type counters and sanitized FINE failure codes to registry, exchange and filter events in `core/src/main/java/jenkins/security/serviceaccounts/ServiceMetrics.java`.

## Phase 6: User Story 4 — Adopt and govern accounts (P3)

**Goal** Provide central inventory, safe migration and repeatable configuration.

**Independent test** Compare fresh defaults and manual versus YAML decisions. Import mixed rights and verify only proven folder rights transfer while source tokens keep working.

### Acceptance coverage

- [ ] T038 [P] [US4] Verify inventory and import gates, absent provenance, changed permissions before confirmation and source preservation in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAdoptionTest.java`.
- [ ] T039 [P] [US4] Verify actual JCasC schema, defaults, invalid proposal rollback, export/reload parity and plugin absence in `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountConfigurationTest.java` using `test/src/test/resources/jenkins/security/serviceaccounts/accounts.yaml`.

### Implementation

- [ ] T040 [P] [US4] Implement strategy provenance adapter and conservative local effective-rights intersection with FR-005 in `core/src/main/java/jenkins/security/serviceaccounts/UserImport.java`. Omit global and uncertain rights.
- [ ] T041 [P] [US4] Bind security.serviceAccounts via Symbol and nested data-bound lists in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java`. Reconcile after item load, keep unresolved references inactive, validate atomically with recorded actor, preserve unchanged versions, require explicit deletions and omit runtime data and secrets from export.
- [ ] T042 [US4] Expose Administer-only inventory and user/folder import preview with crumb POST confirmation and fresh validation in `core/src/main/java/jenkins/security/serviceaccounts/AccountsManagementLink.java` and `core/src/main/resources/jenkins/security/serviceaccounts/AccountsManagementLink/index.jelly`. Leave source untouched.

## Phase 7: Polish & cross-cutting concerns

- [ ] T043 Complete localization and review escaping, secret handling and accessible labels across management and diagnostic views against `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`.
- [ ] T044 Run the Maven sequence in `specs/001-service-accounts/quickstart.md` on JDK 21 and 25, check Surefire counts, plugin combinations, SC-001–005 and human regressions on Linux and Windows. Record measured results in the implementation report.

## Dependencies & execution order

Setup → Foundation → US1 → US2 → (US3 and US4) → Polish.

T005 joins T003 and T004. US2 uses US1 identity, grants and transport enforcement. US3 needs the exchange evaluator and run cause. US4 needs the stable account and provider configuration interfaces. US3 and US4 can proceed independently after US2. Finish T043 before the final validation run.

Within each story, write acceptance coverage first, implement the models and services, connect the interfaces, then run the story's tests using quickstart.md. Resolve failures before advancing. Use isolated homes, test-only keys, a controlled clock and local proxy fixtures.

## Parallel examples

- **US1** Write T006 and T007 together, then build folder reconciliation and grant validation in T008 and T009 concurrently.
- **US2** Split T019–T021 across separate harness classes, then implement T022 and T023 independently before wiring verification and configuration.
- **US3** Pair T031 with T032, then distribute T033–T035 across attempt storage, audit and item history.
- **US4** Pair T038 with T039, then run T040 and T041 together before integrating import in T042.

## Implementation strategy

Deliver T001–T018 as the script-access MVP. Demonstrate delegated rotation and immediate withdrawal before enabling exchange. Complete both P1 stories through T030 for keyless delivery. Add diagnostics and governance in separate increments, then verify the combined controller against all five success criteria.
