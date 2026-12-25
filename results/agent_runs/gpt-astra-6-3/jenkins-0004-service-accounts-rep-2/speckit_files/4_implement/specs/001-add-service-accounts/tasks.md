---
description: "Implementation tasks for Jenkins service accounts"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [state model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths start at repository root. [P] indicates independent work within the batches below. The model uses prose, so each data-model.md citation pairs the entity with its descriptive field name. Use the specification's acceptance scenarios as test cases. Write the listed checks first and verify each story before moving on.

## Phase 1: Setup

Prepare the Java 21 controller build and optional integration fixtures.

- [X] T001 [P] Check parent management, licensing and convergence, pin Nimbus JOSE + JWT in core/pom.xml and verify the quick build in specs/001-add-service-accounts/quickstart.md
- [X] T002 [P] Configure Jupiter harness dependencies and isolated Folder, Pipeline, Credentials and JCasC fixtures in test/pom.xml without introducing core plugin dependencies

## Phase 2: Foundational prerequisites

Complete the shared persistence and authorization boundaries before story work.

- [X] T003 [P] Implement immutable snapshots, revision checks, staged validation and atomic XmlFile publication in core/src/main/java/jenkins/security/serviceaccounts/Registry.java with default-enabled empty state
- [X] T004 [P] Implement the ordered runtime journal, commit markers, replay, batching and atomic compaction in core/src/main/java/jenkins/security/serviceaccounts/RuntimeStore.java per data-model.md § Commit and recovery
- [X] T005 [P] Define a separate Spring authentication type with preloaded User details and operation-time credential lookup in core/src/main/java/jenkins/security/serviceaccounts/ServicePrincipal.java
- [X] T006 Coordinate restrictive journal commits before configuration publication in core/src/main/java/jenkins/security/serviceaccounts/Registry.java, restore indexes and confidential keys before traffic and deny unresolved, corrupt or missing state

## Phase 3: User Story 1 — Delegate a script's access (P1, MVP)

**Goal** — Let a folder owner grant and withdraw script access independently.
**Independent test** — Follow SC-001 with no providers. Check team build and cancel, shared build only, sibling denial, atomic rejection, selective revocation and permanent invalidation after disable.

### Tests

- [X] T007 [P] [US1] Cover permission implications, dual-folder checks, failed saves, lifecycle conflicts and expiry boundaries in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountPolicyTest.java
- [X] T008 [P] [US1] Exercise the management and credential contracts, Basic and Bearer API, triggers, both CLI transports, session isolation, direct ACLs and human strategies in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountDelegationTest.java

### Implementation

- [X] T009 [P] [US1] Enroll ModifiableItemGroup items and reconcile load, copy, rename, move and deletion via listeners in core/src/main/java/jenkins/security/serviceaccounts/FolderIdentity.java per data-model.md (Folder reference.UUID, Folder reference.current canonical full name)
- [X] T010 [P] [US1] Define identity, lifecycle and ordered state in core/src/main/java/jenkins/security/serviceaccounts/Account.java per data-model.md (Account.UUID, Account.owner UUID, Account.local name, Account.creator, Account.creation instant, Account.enabled flag, Account.credential epoch, Account.revision, Account.ordered grants, Account.ordered rules, Account.static metadata, Account.Public ID)
- [X] T011 [P] [US1] Resolve the contract allowlist dynamically and compute subtree unions, implications and all owner/target validation errors in core/src/main/java/jenkins/security/serviceaccounts/GrantPolicy.java per data-model.md (Grant.folder UUID, Grant.permission IDs)
- [X] T012 [US1] Implement collision checks, marked User binding, tombstones, stale-edit rejection, scope pruning and lifecycle transitions in core/src/main/java/jenkins/security/serviceaccounts/AccountService.java with centralized reader, owner and administrator checks excluding service actors
- [X] T013 [US1] Guard marked records against realm login, impersonation, profile credentials and session restoration in core/src/main/java/hudson/model/User.java and core/src/main/java/hudson/security/HudsonFilter.java
- [X] T014 [US1] Implement issuance, constant-time verification, revocation and asynchronous usage checkpoints including shutdown in core/src/main/java/jenkins/security/serviceaccounts/StaticTokens.java per data-model.md (Static entry.random selector, Static entry.name, Static entry.verifier, Static entry.epoch, Static entry.issued, Static entry.expiry, Static entry.revocation status, Static entry.use count, Static entry.last-used instant, Account.last use)
- [X] T015 [P] [US1] Record changes and deletion before discard in core/src/main/java/jenkins/security/serviceaccounts/Audit.java with sanitized INFO output per data-model.md (Audit entries.actor, Audit entries.instant, Audit entries.operation, Audit entries.affected IDs, Audit entries.safe field changes)
- [X] T016 [P] [US1] Decorate root, item, view, node, computer and remaining strategy ACLs in core/src/main/java/hudson/security/AuthorizationStrategy.java and core/src/main/java/hudson/security/ACL.java including direct and create checks, nested traversal, implicit Overall/Read and default denial while preserving human and SYSTEM behavior
- [X] T017 [US1] Intercept reserved prefixes before realm filters in core/src/main/java/hudson/security/HudsonFilter.java, enforce matching Basic ID or Bearer, reject invalid credentials without fallback, restore context in finally and fireAuthenticated2 once without session or configuration I/O
- [X] T018 [US1] Recheck live credentials and permissions on each protected operation and dispatch in core/src/main/java/hudson/cli/CLIAction.java and core/src/main/java/hudson/cli/CLICommand.java for HTTP and WebSocket
- [X] T019 [US1] Bind folder TransientActionFactory and administrator ManagementLink to audited lifecycle and token operations in core/src/main/java/jenkins/security/serviceaccounts/AccountActions.java with guarded direct methods, validation, exports, crumb-protected POSTs and one-time no-store output
- [X] T020 [US1] Render localized folder and global management views in core/src/main/resources/jenkins/security/serviceaccounts/AccountActions/index.jelly with owner-first scope, visible folder picker, grouped errors, active metadata, usage and audit history
- [X] T021 [US1] Capture immutable static build and change evidence through CauseAction, queue actions, Run persistence, item/save listeners and non-save hooks in core/src/main/java/jenkins/security/serviceaccounts/Attribution.java per data-model.md (Build/change attribution snapshots.account ID), preserving queue execution policy

## Phase 4: User Story 2 — Deploy from mirrors and isolate reviews (P1)

**Goal** — Exchange trusted workload identities for scoped, attributable access.
**Independent test** — Under SC-002 both mirrors deploy main. Reviews can only build checks with an explicit rule. Remove Build or the rule and retry immediately.

### Tests

- [X] T022 [P] [US2] Exercise local HTTPS discovery, rotation, stale keys, verification and the exchange request, response, error and crumb contracts in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountExchangeTest.java
- [X] T023 [P] [US2] Cover both claim mappings, tags, subgroups, missing values, ordered globs, target reviews, limit subsets and lifetime boundaries in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRulesTest.java
- [X] T024 [P] [US2] Verify mirrored builds and changes, distinct queue runs, exchanged CLI access and immediate restrictions after edits and subtree moves in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountMirrorsTest.java

### Implementation

- [X] T025 [P] [US2] Implement trust retirement and maximum changes in core/src/main/java/jenkins/security/serviceaccounts/Provider.java per data-model.md (Provider.UUID, Provider.name, Provider.unique exact issuer, Provider.type, Provider.trust revision, Controller.maximum)
- [X] T026 [P] [US2] Implement ordered editing, revision retirement and scope validation in core/src/main/java/jenkins/security/serviceaccounts/Rule.java per data-model.md (Rule.UUID, Rule.revision, Rule.name, Rule.position, Rule.repository glob, Rule.branch, Rule.environment, Rule.event, Rule.workflow, Rule.limits, Rule.lifetime in minutes)
- [X] T027 [P] [US2] Define bounded, redacted attempt records in core/src/main/java/jenkins/security/serviceaccounts/Attempt.java per data-model.md (Attempt.account sequence, Attempt.time, Attempt.known provider, Attempt.verification status, Attempt.outcome, Attempt.rule result, Attempt.ordered reasons, Attempt.raw and normalized source fields)
- [X] T028 [US2] Implement save-time proxied HTTPS discovery and JWKS validation, bounded requests without redirects, hourly refresh, stale rejection and coalesced unknown-key retry in core/src/main/java/jenkins/security/serviceaccounts/IssuerKeys.java
- [X] T029 [US2] Verify registered-issuer RS256 signatures, times and sole root audience, then normalize required and optional claims per contracts/interfaces.md in core/src/main/java/jenkins/security/serviceaccounts/IdentityVerifier.java
- [X] T030 [US2] Implement pure bounded whole-value matching, literal review gates, first eligible selection and ordered diagnostics in core/src/main/java/jenkins/security/serviceaccounts/RuleMatcher.java
- [X] T031 [US2] Implement MAC-backed issuance and equivalent-context reuse and replacement in core/src/main/java/jenkins/security/serviceaccounts/Lease.java per data-model.md (Exchange lease.random ID, Exchange lease.account UUID, Exchange lease.epoch, Exchange lease.provider and rule identities and revisions, Exchange lease.frozen effective grants, Exchange lease.lifetime, Exchange lease.issue, Exchange lease.absolute expiry, Exchange lease.normalized source, Exchange lease.run, Exchange lease.job, Exchange lease.attempt)
- [X] T032 [US2] Persist irreversible reductions and movement exclusions in core/src/main/java/jenkins/security/serviceaccounts/Registry.java and enforce frozen/current intersection, trust, rule and epoch checks on each exchanged Bearer operation in core/src/main/java/jenkins/security/serviceaccounts/ServicePrincipal.java
- [X] T033 [US2] Verify every retry outside locks, re-evaluate changed revisions, serialize equivalent issuance and durably commit pointer, lease and bounded attempt history together in core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java including failure records and safe FINE reasons
- [X] T034 [US2] Restrict anonymous routing and CrumbExclusion to the exact HTTPS exchange POST in core/src/main/java/jenkins/model/Jenkins.java and core/src/main/java/jenkins/security/serviceaccounts/ExchangeAction.java enforcing contract JSON limits, statuses and no-store responses
- [X] T035 [US2] Bind administrator Security configuration, verified provider presets and limits in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java and core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountsConfiguration/config.jelly
- [X] T036 [US2] Add audited rule management, ordering, provider spelling examples and limit controls to core/src/main/java/jenkins/security/serviceaccounts/AccountActions.java and core/src/main/resources/jenkins/security/serviceaccounts/AccountActions/index.jelly
- [X] T037 [US2] Distinguish queued runs and preserve provider, repository, branch, workflow and run beyond lease expiry in core/src/main/java/jenkins/security/serviceaccounts/Attribution.java per data-model.md (Build/change attribution snapshots.source)
- [X] T038 [US2] Expose administrator-only bounded provider/result, active account and authentication-kind metrics in core/src/main/java/jenkins/security/serviceaccounts/Metrics.java and instrument core/src/main/java/jenkins/security/serviceaccounts/ExchangeService.java and core/src/main/java/hudson/security/HudsonFilter.java

## Phase 5: User Story 3 — Diagnose an exchange (P2)

**Goal** — Give readers safe live and historical comparisons.
**Independent test** — Under SC-006 diagnose a branch mismatch, preview a correction and distinguish expired input without issuance or saved edits.

### Tests

- [X] T039 [P] [US3] Check reader POST authorization, CSRF, historical eligibility and absence of side effects in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountTesterTest.java
- [X] T040 [P] [US3] Check escaped untrusted values, skipped rules and secret exclusion from diagnostics and exports in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountDiagnosticsTest.java

### Implementation

- [X] T041 [US3] Implement safe history projections and verified-only sequence lookup in core/src/main/java/jenkins/security/serviceaccounts/Diagnostics.java
- [X] T042 [US3] Bind reader-only or higher human access to protected tester POSTs in core/src/main/java/jenkins/security/serviceaccounts/TesterAction.java using shared live verification, historical simulation and pure draft evaluation without issuance
- [X] T043 [US3] Link history and tester from core/src/main/resources/jenkins/security/serviceaccounts/AccountActions/index.jelly and display escaped claims, verification status, per-rule reasons and labeled simulations in core/src/main/resources/jenkins/security/serviceaccounts/TesterAction/index.jelly

## Phase 6: User Story 4 — Operate long and parallel releases (P2)

**Goal** — Maintain throughput, attribution and expiry across retries and recovery.
**Independent test** — Run SC-003–005 in quickstart.md including the 256-job burst, ten-minute traffic run and simulated seven-hour release.

### Tests

- [X] T044 [P] [US4] Measure durable p95, success counts, attribution, configuration I/O and User saves during mixed traffic and live restrictions in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLoadTest.java
- [X] T045 [P] [US4] Exercise hour-three restart, original expiry, ordered history overflow, interrupted commits, corrupt snapshots and missing keys in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRestartTest.java
- [X] T046 [P] [US4] Race identical and distinct contexts, ten-minute boundary replacement, old lease validity and concurrent policy edits with an injected clock in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountConcurrencyTest.java

### Implementation

- [X] T047 [US4] Optimize per-account batch flushing and compaction in core/src/main/java/jenkins/security/serviceaccounts/RuntimeStore.java against measured latency while retaining live leases, counters, ordered attempts and current pointers across recovery
- [X] T048 [US4] Verify memory-only authentication and concurrent revision visibility in core/src/main/java/jenkins/security/serviceaccounts/Registry.java against all three fixtures and resolve any stale decisions or missed SC-003–005 thresholds

## Phase 7: User Story 5 — Migrate a legacy bot (P3)

**Goal** — Review eligible bot rights and manage declarative accounts safely.
**Independent test** — Import selected rights, confirm source login and tokens remain valid, reload identical YAML twice and reject an invalid grant atomically.

### Tests

- [X] T049 [P] [US5] Check administrator-only preview, selection, revalidation and source preservation in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountImportTest.java
- [X] T050 [P] [US5] Exercise contract YAML, ownership conflicts, managed removal, stable reload, rollback and secret-free export in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountConfigurationTest.java

### Implementation

- [X] T051 [P] [US5] Implement effective folder-right preview and reviewed subset creation through shared validators in core/src/main/java/jenkins/security/serviceaccounts/ImportAction.java and core/src/main/resources/jenkins/security/serviceaccounts/ImportAction/index.jelly
- [X] T052 [P] [US5] Bind security.serviceAccounts via Symbol and data-bound configuration in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java with ordered grants and rules, stable reconciliation, unrelated UI preservation, managed retirement and exclusion of runtime data
- [X] T053 [US5] Connect import to the administrator listing in core/src/main/resources/jenkins/security/serviceaccounts/AccountActions/index.jelly and verify both paths with optional permissions present and absent

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T054 [P] Complete localized messages and field help in core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties and core/src/main/resources/jenkins/security/serviceaccounts/AccountActions/help-scope.html
- [X] T055 [P] Audit logs, exceptions, forms, metrics and exports for reusable values and sensitive claims in core/src/main/java/jenkins/security/serviceaccounts/Audit.java and core/src/main/java/jenkins/security/serviceaccounts/Diagnostics.java
- [X] T056 Execute specs/001-add-service-accounts/quickstart.md on JDK 21 and 25, confirm both Surefire reports contain executed tests and block release on any acceptance, attribution, secrecy or compatibility failure

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → {US3, US4, US5} → polish. US5 uses US2 provider and rule bindings. Its import portion can start after US1. US3 and US5 share the account view, so merge those edits sequentially. Within each story start with tests, complete models before consumers, then integrate and check the independent scenario.

### Parallel examples by story

- US1 — Run T007 and T008 together before implementation.
- US2 — Run T022 and T023 together before implementation.
- US3 — Run T039 and T040 together before implementation.
- US4 — Run T044 and T045 together before implementation.
- US5 — Run T049 and T050 together before implementation.

## Implementation Strategy

Deliver US1 first as the static-access MVP. Validate mirrored exchange before adding reader diagnostics, load qualification and migration. Keep each increment independently demonstrable with disposable fixtures. Run the final matrix after all branches converge.

## Implementation validation

WAR and BOM quick builds passed on JDK 21 and 25. Surefire executed eight core tests and eight Jenkins harness tests on each JDK with no failures, errors or skips. The final 256-exchange runs measured durable p95 of 45.1 ms on JDK 21 and 12.1 ms on JDK 25. Earlier runs exceeded the threshold before journal preallocation.

The JDK 25 run enabled the optional JCasC and Pipeline fixtures and the ten-minute test with 40,000 API and CLI operations. Run this extended check separately from other controller builds to avoid competing for the same output files.

```sh
mvn -pl core,test -am -Pservice-account-fixtures -Dtest='ServiceAccount*Test' -Dsurefire.failIfNoSpecifiedTests=false -DforkCount=1 -DserviceAccounts.soak=true -Djenkins.test.timeout=900 -Djunit.jupiter.execution.timeout.default=900s test
```

The harness used disposable folders, signed local HTTPS issuers, a controller restart, and both CLI transports. The packaged WAR was also started directly on loopback without optional plugins to verify the management and Security pages, default limits, metrics, and permission availability. These checks automated the quickstart scenarios in place of a manual production deployment.
