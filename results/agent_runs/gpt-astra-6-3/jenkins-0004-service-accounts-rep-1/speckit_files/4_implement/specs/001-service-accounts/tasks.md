# Tasks: Service Accounts & Keyless Pipeline Access

**Inputs** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths start at the repository root. [P] identifies work that can run concurrently within the indicated group. Model citations use the prose entity and field names in data-model.md. Use immutable snapshots, UTC and exclusive expiry throughout.

## Phase 1: Setup

- [X] T001 Confirm Java 21 and Maven 3.9.6+ against pom.xml and establish a baseline reactor build using specs/001-service-accounts/quickstart.md.
- [X] T002 [P] Manage Nimbus JOSE + JWT in bom/pom.xml and consume in core/pom.xml after license and dependency convergence checks.
- [X] T003 [P] Verify or add test-only folder and JCasC plugins in test/pom.xml and prepare isolated realm, scoped authorization, clock and root URL fixtures in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountFixture.java.

## Phase 2: Foundational prerequisites

Complete before starting any story.

- [X] T004 Implement restricted immutable indexes, writer serialization and durable XML revision publication in core/src/main/java/jenkins/security/serviceaccounts/Registry.java per data-model.md Account.UUID, Account.owner UUID, Account.revision, Account.exchange generation, Account.enabled flag, Account.ordered grants and Account.rules. Start enabled with empty trust.
- [X] T005 Implement checksummed batched transactions, flush before acknowledgment, atomic snapshots, revision reconciliation, replay and index recovery before access in core/src/main/java/jenkins/security/serviceaccounts/Journal.java. Ignore incomplete tails and fail closed on inconsistent state.
- [X] T006 [P] Implement folder-like non-job ItemGroup discovery, sidecars and ItemListener handling for load, copy, move, deletion and ambiguous bindings in core/src/main/java/jenkins/security/serviceaccounts/FolderBindings.java per data-model.md Folder binding.UUID and Folder binding.expected full name. Suspend access before path reuse.
- [X] T007 [P] Implement shared human management guards, reader checks, POST and crumb enforcement for changes, and stale revision 409 handling in core/src/main/java/jenkins/security/serviceaccounts/ManagementAccess.java per contracts/interfaces.md.

## Phase 3: User Story 1 - Delegate and retire a bot (P1, MVP)

**Goal** Let folder owners delegate static access and retire identities independently.

**Independent test** Run quickstart scenario 1. Confirm atomic rejection, attributed shared build, denied cancellation, hidden third folder and immediate revocation on open CLI connections.

### Tests

- [X] T008 [P] [US1] Cover FR-004–005 grant validation, implication, nested unions, optional permissions and parent creation checks in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountScopeTest.java.
- [X] T009 [P] [US1] Exercise folder and direct-route permissions, grouped errors, collisions, login exclusion, interrupted provisioning, moves and name reuse in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLifecycleTest.java.
- [X] T010 [P] [US1] Exercise scenario 1 across REST, HTTP CLI and WebSocket CLI including one-time display, expiry, invalid headers, session isolation, scope changes, build cause and unchanged human and queue behavior in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAccessTest.java.

### Implementation

- [X] T011 [US1] Implement transactional reservation, local and realm collision checks under User.idStrategy, marked UserProperty provisioning, recovery, owner reconciliation and permanent retirement in core/src/main/java/jenkins/security/serviceaccounts/AccountService.java per data-model.md Account.validated local item name, Account.canonical owner/name User ID, Account.creator, Account.createdAt and User marker.UUID.
- [X] T012 [US1] Exclude marked identities from realm authorities, password, ordinary API tokens, remember-me, impersonation, self-configuration and session restoration in core/src/main/java/hudson/model/User.java and core/src/main/java/hudson/security/HudsonFilter.java.
- [X] T013 [US1] Implement atomic owner-first delegation, grouped missing rights, FR-005 allowlist, implication and subtree union in core/src/main/java/jenkins/security/serviceaccounts/Scope.java per data-model.md Grant.folder binding and Grant.Permission IDs.
- [X] T014 [US1] Implement named one-time generation, indexed constant-time verification and individual revocation in core/src/main/java/jenkins/security/serviceaccounts/StaticTokens.java per data-model.md Static credential.ID, Static credential.account UUID, Static credential.name, Static credential.random secret digest, Static credential.creation, Static credential.expiry, Static credential.revocation and Static credential.last use.
- [X] T015 [US1] Maintain asynchronous usage checkpoints in core/src/main/java/jenkins/security/serviceaccounts/Usage.java per data-model.md Usage.atomic last-use maxima by credential and account. Keep routine checks in memory.
- [X] T016 [US1] Implement dedicated authentication and reserved Basic/Bearer dispatch before realm handling in core/src/main/java/hudson/security/HudsonFilter.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAuthentication.java per remote contract. Reject invalid attempts without fallback, restore ACL.as2 in finally and prevent session saves.
- [X] T017 [US1] Enforce live status, credential and scope checks in core/src/main/java/jenkins/security/serviceaccounts/ServiceACL.java, core/src/main/java/jenkins/model/Jenkins.java and core/src/main/java/hudson/security/AccessControlled.java. Cover explicit principals, direct strategy calls, item creation/configuration, inherited Run checks, listings and lookup. Deny other resources by default and preserve ordinary ACL behavior.
- [X] T018 [US1] Revalidate at both transport handshakes and subsequent command dispatch in core/src/main/java/hudson/cli/CLIAction.java. Reject retired credentials on existing channels.
- [X] T019 [US1] Snapshot build causes at scheduling including folded queue entries in core/src/main/java/jenkins/security/serviceaccounts/ServiceCause.java and core/src/main/java/hudson/model/Queue.java per data-model.md Origin.account ID and Origin.account name. Preserve execution authentication.
- [X] T020 [US1] Persist independent management history and change attribution via management services and SaveableListener in core/src/main/java/jenkins/security/serviceaccounts/AuditTrail.java per data-model.md Audit.actor, Audit.action, Audit.target and Audit.time. Emit sanitized INFO mutation records.
- [X] T021 [US1] Wire TransientActionFactory and localized folder views in core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java and core/src/main/resources/jenkins/security/serviceaccounts/FolderAction/index.jelly for reader details, usage, audit, visible folder selection, grants, reconciliation, disable/re-enable, deletion and token management. Return secrets once with no-store and restore only live static access on enable.

## Phase 4: User Story 2 - Run trusted pipelines without stored secrets (P1)

**Goal** Exchange verified identities for bounded, reusable access.

**Independent test** Run quickstart scenarios 2 and 3 with synthetic mirrors. Confirm isolated release and review rights, correct origin, reuse boundaries and survival from hour three to seven with denial at hour twelve.

### Tests

- [X] T022 [P] [US2] Exercise all four provider mappings, tags, contradictions, missing claims, bounded globs, explicit review opt-in, ordering and scope intersections in core/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRulesTest.java.
- [X] T023 [P] [US2] Build local HTTPS discovery and signed JWKS fixtures in test/src/test/java/jenkins/security/serviceaccounts/IssuerFixture.java and test proxy use, rotation, refresh failures, signature, audience, time, exchange status/body, crumb boundary and bearer-only access in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountExchangeTest.java.
- [X] T024 [P] [US2] Cover concurrent mirror and review isolation, FR-016 equivalence, renewal boundaries, old token survival and SC-003 warm latency in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountMatrixTest.java.
- [X] T025 [P] [US2] Cover timed restart, journal interruption, durable reductions after expansion, provider/rule invalidation and disable/re-enable in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountRestartTest.java.

### Implementation

- [X] T026 [US2] Implement administrator Security settings and localized forms in core/src/main/java/jenkins/security/serviceaccounts/Providers.java and core/src/main/resources/jenkins/security/serviceaccounts/Providers/config.jelly per data-model.md Provider.UUID, Provider.revision, Provider.unique exact HTTPS issuer, Provider.display name, Provider.type and Controller policy.maximum duration in minutes. Fix hosted URLs and validate discovery before publication.
- [X] T027 [US2] Implement proxy-aware bounded HTTPS discovery without redirects, issuer checks, hourly AsyncPeriodicWork and coalesced unknown-key retry outside locks in core/src/main/java/jenkins/security/serviceaccounts/IssuerKeys.java per data-model.md Provider.signing key cache.
- [X] T028 [US2] Verify every presentation using Nimbus with issuer-bound asymmetric signing keys, time and exact single root audience checks in core/src/main/java/jenkins/security/serviceaccounts/Verifier.java. Normalize both provider families per contracts/interfaces.md and reject incomplete or contradictory evidence.
- [X] T029 [US2] Implement ordered rule editing, mirror spelling hints and validation in core/src/main/java/jenkins/security/serviceaccounts/Rules.java and core/src/main/resources/jenkins/security/serviceaccounts/FolderAction/rules.jelly per data-model.md Rule.stable ID, Rule.revision, Rule.unique account-local name, Rule.ordered position, Rule.selected provider IDs, Rule.repository patterns, Rule.branch/environment/event/workflow patterns, Rule.restriction and Rule.duration.
- [X] T030 [US2] Prove descendant coverage and intersect effective unions in core/src/main/java/jenkins/security/serviceaccounts/Scope.java per data-model.md Restriction.folder binding and Restriction.Permission IDs. Implement pure bounded first-match evaluation with exact review opt-in and skipped results in core/src/main/java/jenkins/security/serviceaccounts/Evaluator.java.
- [X] T031 [US2] Implement deterministic FR-016 indexing, concurrent reuse, renewal, independent pruning and versioned HMACConfidentialKey bearer reconstruction in core/src/main/java/jenkins/security/serviceaccounts/Issuances.java per data-model.md Issuance.random ID, Issuance.account UUID, Issuance.generation, Issuance.provider and rule IDs and revisions, Issuance.canonical normalized evidence, Issuance.original effective grant snapshot, Issuance.remaining ceiling, Issuance.lifetime policy, Issuance.issue and Issuance.expiry times.
- [X] T032 [US2] Integrate generation and revision invalidation, durable ceiling reductions and per-operation live policy intersection in core/src/main/java/jenkins/security/serviceaccounts/Registry.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceACL.java. Accept exchanged bearer only in core/src/main/java/jenkins/security/serviceaccounts/ServiceAuthentication.java.
- [X] T033 [US2] Commit decisions and issuance together after locked validity, revision, cap and first-match rechecks in core/src/main/java/jenkins/security/serviceaccounts/Exchange.java. Trim and redact per data-model.md Attempt.sequence, Attempt.time, Attempt.provider, Attempt.outcome, Attempt.first match, Attempt.ordered condition reasons, Attempt.skipped markers, Attempt.verification status and Attempt.allowlisted original and normalized evidence. Log safe failures at FINE.
- [X] T034 [US2] Implement UnprotectedRootAction and exact POST crumb exclusion in core/src/main/java/jenkins/security/serviceaccounts/ExchangeAction.java per contracts/interfaces.md including bounded JSON, query rejection, browser isolation, no-store, no cookies and 200/400/401/403/503 responses.
- [X] T035 [US2] Extend core/src/main/java/jenkins/security/serviceaccounts/ServiceCause.java and core/src/main/java/jenkins/security/serviceaccounts/AuditTrail.java with durable build and change attribution per data-model.md Origin.provider name, Origin.issuer, Origin.repository, Origin.branch, Origin.workflow and Origin.run.

## Phase 5: User Story 3 - Diagnose a denied exchange (P2)

**Goal** Let readers diagnose mismatches without changing access.

**Independent test** Run quickstart scenario 4 as reader, owner and outsider. Verify entries 2–201 after restart, historical correction, expired live denial and unchanged state.

### Tests

- [X] T036 [P] [US3] Verify retention, restart ordering, skipped reasons, escaped claims and credential absence from logs and views in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountHistoryTest.java.
- [X] T037 [P] [US3] Verify tester POST, crumb and reader boundaries, draft comparison, historical labeling, live expiry and zero issuance, usage or edits in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountPreviewTest.java.

### Implementation

- [X] T038 [P] [US3] Render reader-protected history and safe original and normalized fields with distinct failure categories in core/src/main/java/jenkins/security/serviceaccounts/HistoryAction.java and core/src/main/resources/jenkins/security/serviceaccounts/HistoryAction/index.jelly.
- [X] T039 [P] [US3] Implement protected side-effect-free live and verified historical previews with optional drafts via Verifier and Evaluator in core/src/main/java/jenkins/security/serviceaccounts/PreviewAction.java and core/src/main/resources/jenkins/security/serviceaccounts/PreviewAction/index.jelly. Warn that history cannot establish current validity.
- [X] T040 [US3] Link both views from core/src/main/resources/jenkins/security/serviceaccounts/FolderAction/index.jelly and enforce identical direct access in core/src/main/java/jenkins/security/serviceaccounts/FolderAction.java.

## Phase 6: User Story 4 - Introduce and monitor service accounts (P2)

**Goal** Support controlled migration, declarative configuration and monitoring.

**Independent test** Run quickstart scenario 5 and check empty trust, mixed-rights import, unchanged source, stable repeat apply, rollback, inventory and event/counter deltas.

### Tests

- [X] T041 [P] [US4] Exercise administrator boundaries, empty trust, import provenance, confirmation revalidation, inventory, audit and monitoring in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountAdminTest.java.
- [X] T042 [P] [US4] Apply the contract YAML twice through JCasC and verify stable revisions, omission semantics, invalid reference rollback and safe export in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountConfigurationTest.java.

### Implementation

- [X] T043 [P] [US4] Implement administrator inventory, cross-folder management and reviewed import in core/src/main/java/jenkins/security/serviceaccounts/AdminAction.java and core/src/main/resources/jenkins/security/serviceaccounts/AdminAction/index.jelly. Require proven eligible folder rights, revalidate on confirmation and leave source and credentials untouched.
- [X] T044 [P] [US4] Bind unclassified.serviceAccounts via symbolic GlobalConfiguration in core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java. Resolve after item load, map permission IDs, validate atomically and implement contract upsert, ordered replacement, omitted account preservation and runtime-free export.
- [X] T045 [P] [US4] Publish protected low-cardinality metrics in core/src/main/java/jenkins/security/serviceaccounts/Metrics.java per data-model.md Usage.exchanges by provider and outcome, Usage.authentications by token kind and Usage.active account gauge.
- [X] T046 [US4] Wire metrics into core/src/main/java/jenkins/security/serviceaccounts/Exchange.java and core/src/main/java/jenkins/security/serviceaccounts/ServiceAuthentication.java, fire SecurityListener.fireAuthenticated2 for every success and exclude service identities from authority caching and user-touch listeners.

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T047 [P] Localize labels, help and errors in core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties and audit all linked Jelly views for escaped output and secret redaction.
- [X] T048 [P] Instrument 4,000 routine calls in one minute in test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountLoadTest.java and assert zero controller/user configuration I/O and User updates, plus expected event and metric counts.
- [X] T049 Run both reactor commands in specs/001-service-accounts/quickstart.md, verify nonzero intended suites in core/target/surefire-reports and test/target/surefire-reports and confirm SC-001–005 including 256 warm exchanges under 60 seconds with p95 below 150 ms.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → (US3 and US4 in parallel) → Polish.

US2 uses US1's account, ACL and credential lifecycle. US3 needs the exchange evaluator and committed attempts. US4 needs provider and rule services. Neither P2 story requires the other. Within each phase complete tests before implementation, follow ID order except for the parallel groups below, then run the independent test before advancing.

## Parallel examples

- Setup and foundation can pair T002 with T003, then T006 with T007 after T005.
- US1 can launch T008–T010 together against the shared fixture.
- US2 can author T022–T025 concurrently. Use T023's fixture for integrated runs.
- US3 can pair T036 with T037, then T038 with T039.
- US4 can pair T041 with T042, then split T043–T045 across separate files.
- Polish can pair T047 with T048 before T049.

## Implementation Strategy

Deliver US1 as the static-access MVP and validate retirement before enabling keyless workflows. Add US2 and verify isolation and restart behavior. Deliver diagnostics and administration independently against that baseline, then run the combined release checks.
