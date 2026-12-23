---
description: "Task list for service accounts and keyless pipeline access"
---

# Tasks: Service Accounts and Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [data-model.md](data-model.md), [research.md](research.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included because the implementation plan and quickstart specify core unit and Jenkins integration validation targets.

**Organization**: Tasks are grouped by user story. User Story 1 establishes folder-owned accounts and scopes; later stories build on that capability where required.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks because it touches different files and has no dependency on incomplete work.
- **[Story]**: User story label from [spec.md](spec.md).
- Every task description names the target file path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the maintained JOSE implementation required by the provider-token design.

- [x] T001 Manage Nimbus JOSE + JWT in `bom/pom.xml` and add it as a dependency in `core/pom.xml`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish persisted configuration, shared auditing, and scope-aware Jenkins authorization before story implementation.

- [x] T002 Create the persisted `GlobalConfiguration` registry and atomic update boundary in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`; model provider issuer and account identity/state fields according to `data-model.md` → `Identity Provider.stable provider ID`, `Identity Provider.issuer`, `Service Account.stable internal account ID`, `Service Account.owning folder full name`, `Service Account.account-local name`, and `Service Account.state`.
- [x] T003 [P] Implement the service-account authentication context in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java` so it carries only the credential's effective grants and never inherits human groups or global grants.
- [x] T004 [P] Implement scope-limited ACL checks and supported-permission filtering in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthorization.java`; enforce the `data-model.md` → `Folder Grant.folder full name` and `Folder Grant.permissions` boundaries, supported-only permissions, no global administrative grants, permission implications, and controller-read baseline.
- [x] T005 Add a shared mutation-audit record and redaction-safe audit writer in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java` for actor, changed values, and timestamp.
- [x] T006 [P] Add foundational principal and ACL integration coverage in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuthenticationTest.java` for non-inheritance and denial outside effective scope.

**Checkpoint**: Persistent shared state, the scoped principal, ACL enforcement, and audit support are ready for story work.

---

## Phase 3: User Story 1 - Create and scope a folder service account (Priority: P1) 🎯 MVP

**Goal**: Let a folder owner create a noninteractive account, assign only permissions they hold, and grant access to its own and visible shared folders.

**Independent Test**: Create same-named accounts in separate folders, grant one account access to its own and a visible shared folder, verify allowed actions work, and verify ungranted items/actions and permissions the owner lacks are denied.

### Tests for User Story 1

- [x] T007 [P] [US1] Add account and folder-grant validation tests in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java` for folder-local uniqueness, required owner-folder-first grant, supported permissions, and owner-held permission checks.
- [x] T008 [P] [US1] Add folder action permission and scope integration tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountFolderActionTest.java` for folder readers, owners, shared-folder grants, denied escalation, and bot-user import without source-user mutation.

### Implementation for User Story 1

- [x] T009 [US1] Implement the account and folder-grant records plus validation in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`; resolve `data-model.md` → `Service Account.account-local name`, `Service Account.owning folder full name`, `Service Account.derived external identifier`, `Service Account.state`, `Service Account.ordered folder grants`, and `Folder Grant.folder full name`, enforcing folder-local name uniqueness, a resolvable owner folder, a first required owner grant, and no password or interactive sign-in.
- [x] T010 [US1] Implement account creation, editing, enable/disable, deletion, folder visibility checks, and grant-owner permission validation in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderAction.java`; enforce `data-model.md` → `Folder Grant.permissions` and `Service Account.creator`, `Service Account.creation time`, `Service Account.last updater`, and `Service Account.last update time`.
- [x] T011 [US1] Add the folder account list, scope editor, and owner-only mutation forms in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountFolderAction/`.
- [x] T012 [P] [US1] Implement the scope-editor interactions and permission selection UI in `src/main/js/pages/service-account/` and `src/main/scss/pages/_service-account.scss`, showing only supported permissions and conditionally available credential-view permission.
- [x] T013 [US1] Implement folder rename/delete handling for account ownership and stable credential references in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemListener.java`; apply `data-model.md` → `Service Account.owning folder full name` and the folder lifecycle invariants.
- [x] T014 [US1] Bind account definitions to declarative configuration and implement the bot-user permission import proposal without modifying the source user in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`; apply `data-model.md` → `Service Account.ordered folder grants` and `Folder Grant.permissions`.

**Checkpoint**: Folder owners can create and scope accounts independently, and folder readers can inspect them without mutation rights.

---

## Phase 4: User Story 2 - Issue, use, and revoke a static service-account token (Priority: P1)

**Goal**: Provide named, expiring static API tokens that authenticate as the service account and can be revoked by the account owner.

**Independent Test**: Create a token with an expiry within 90 days, use it on an in-scope Jenkins API operation, verify an out-of-scope request is denied, then revoke the token or disable/delete the account and verify subsequent authentication fails.

### Tests for User Story 2

- [x] T015 [P] [US2] Add static-token creation, expiry, verifier, and revocation unit tests in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java`.
- [x] T016 [P] [US2] Add Basic-auth lifecycle, API/trigger/CLI use, and build-attribution integration tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuthenticationTest.java` and `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountBuildAttributionTest.java` for one-time display, usage tracking, expiry, revocation, disablement, and deletion.

### Implementation for User Story 2

- [x] T017 [US2] Add static credential metadata and secure token creation/verification to `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`; implement `data-model.md` → `Static Credential.stable credential ID`, `Static Credential.name`, `Static Credential.one-way token verifier`, `Static Credential.creation time`, `Static Credential.expiration timestamp`, `Static Credential.last-used time`, `Static Credential.usage count`, and `Static Credential.revocation state`, enforcing a unique account-local name and future expiry no more than 90 days after creation.
- [x] T018 [US2] Implement Jenkins Basic-header authentication for static service-account credentials in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`, checking enabled state, token expiry/revocation, and current account scope on each request.
- [x] T019 [US2] Add owner-only create, one-time reveal, list, and revoke actions for static credentials in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderAction.java` and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountFolderAction/`.
- [x] T020 [US2] Attach static service-account identity to started builds in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java` and persist the attribution cause across restarts in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountBuildCause.java`, using `data-model.md` → `Service-Account Build Attribution.service-account ID`, `Service-Account Build Attribution.credential type`, and `Service-Account Build Attribution.display identifier at build start`; omit token plaintext.

**Checkpoint**: Static tokens work through Jenkins' existing API-token authentication path and are immediately rejected after revocation, disablement, or deletion.

---

## Phase 5: User Story 3 - Exchange CI identity for a short-lived Jenkins credential (Priority: P1)

**Goal**: Register GitHub Actions and GitLab CI issuers, evaluate ordered trust rules, and exchange valid provider identities for scoped Jenkins credentials.

**Independent Test**: Register a local fixture provider, configure a matching account rule, exchange a correctly signed token with the controller root URL audience, and confirm invalid issuer/signature/time/audience and nonmatching claims receive no credential.

### Tests for User Story 3

- [x] T021 [P] [US3] Add provider registration, JWT validation, lifetime, and failure-category unit tests in `core/src/test/java/jenkins/security/serviceaccount/IdentityTokenVerifierTest.java`.
- [x] T022 [US3] Add exchange endpoint contract and successful/denied flow integration tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountExchangeTest.java` using local discovery/JWKS fixtures.

### Implementation for User Story 3

- [x] T023 [US3] Implement administrator-managed GitHub Actions/GitLab CI provider records, presets, issuer validation, and controller maximum lifetime in `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderConfiguration.java`; implement `data-model.md` → `Identity Provider.provider type`, `Identity Provider.display name`, `Identity Provider.exact issuer URL`, `Identity Provider.creation timestamp`, `Identity Provider.last-update timestamp`, and `Identity Provider.actor`, plus the 15–1440 minute controller maximum default, rejecting duplicate normalized issuers and non-HTTPS/user-info/fragment issuers.
- [x] T024 [US3] Implement proxy-aware, bounded OpenID discovery/JWKS retrieval and cached key refresh in `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderConfiguration.java`; implement `data-model.md` → `Identity Provider.discovery document URL`, `Identity Provider.JWKS URL`, `Identity Provider.supported signing key metadata`, `Identity Provider.cache state`, and `Identity Provider.last successful refresh time`, refreshing unknown key IDs once and failing closed.
- [x] T025 [US3] Implement signed-token verification for exact registered issuer, allowed signature, valid `nbf`/`exp`, and exact root-URL audience in `core/src/main/java/jenkins/security/serviceaccount/IdentityTokenVerifier.java`.
- [x] T026 [P] [US3] Normalize GitHub Actions and GitLab CI repository, branch, environment, event, workflow, and run claims in `core/src/main/java/jenkins/security/serviceaccount/IdentityClaimNormalizer.java`, retaining both normalized and raw claims for diagnostics.
- [x] T027 [US3] Implement ordered exact/glob trust-rule matching and subset-scope/lifetime validation in `core/src/main/java/jenkins/security/serviceaccount/TrustRuleMatcher.java`; implement `data-model.md` → `Trust Rule.stable rule ID`, `Trust Rule.display name`, `Trust Rule.position`, `Trust Rule.required normalized repository condition`, `Trust Rule.optional exact or glob conditions`, `Trust Rule.optional narrower ordered folder grants`, `Trust Rule.credential lifetime`, `Trust Rule.creator`, `Trust Rule.creation time`, `Trust Rule.last updater`, and `Trust Rule.last update time`; require a nonblank repository, ignore empty optional conditions, use case-sensitive `*` matching, select the first match, enforce a 15-minute minimum and configured maximum lifetime, and reject grants outside account scope.
- [x] T028 [US3] Add owner rule editing and administrator provider/maximum-lifetime configuration forms in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderAction.java`, `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountFolderAction/`, and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountConfiguration/`; audit rule/provider changes with actor, changed values, and time.
- [x] T029 [US3] Implement the unauthenticated JSON exchange endpoint, response contract, no-store behavior, safe errors, and no-credential-on-failure handling in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java`; follow `contracts/exchange-api.yaml` and exclude tokens/credentials from logs and URLs.
- [x] T030 [US3] Issue short-lived credentials with the matched rule, provider, effective scope, and pipeline provenance in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java`; implement `data-model.md` → `Exchanged Credential.service-account ID`, `Exchanged Credential.matched trust-rule ID and rule version/snapshot`, `Exchanged Credential.provider ID`, `Exchanged Credential.effective folder/permission grants at issue time`, `Exchanged Credential.issue and expiry timestamps`, and `Service-Account Build Attribution.provider`, `Service-Account Build Attribution.normalized repository`, `Service-Account Build Attribution.branch`, `Service-Account Build Attribution.workflow`, `Service-Account Build Attribution.run identifier`, and `Service-Account Build Attribution.matched rule name`.

**Checkpoint**: Valid registered-provider identities can receive credentials limited by the first matching trust rule; invalid or unmatched identities cannot.

---

## Phase 6: User Story 4 - Keep pull-request access narrower than branch access (Priority: P1)

**Goal**: Require explicit pull-request or merge-request rules and keep their resulting credentials within a designated validation scope.

**Independent Test**: Configure a branch-only deployment rule and an explicit pull-request rule for a validation folder; confirm pull-request identities cannot use the branch-only rule or access deployment jobs.

### Tests for User Story 4

- [x] T031 [P] [US4] Add provider-specific pull-request/merge-request normalization tests in `core/src/test/java/jenkins/security/serviceaccount/IdentityClaimNormalizerTest.java` for target-branch selection and event normalization.
- [x] T032 [US4] Add explicit-event and narrowed-scope rule tests in `core/src/test/java/jenkins/security/serviceaccount/TrustRuleMatcherTest.java` proving a branch-only rule cannot match a pull-request event.

### Implementation for User Story 4

- [x] T033 [US4] Enforce explicit pull-request event conditions, normalized target-branch matching, and validation-folder-only rule scope in `core/src/main/java/jenkins/security/serviceaccount/IdentityClaimNormalizer.java` and `core/src/main/java/jenkins/security/serviceaccount/TrustRuleMatcher.java`; apply `data-model.md` → `Trust Rule.optional exact or glob conditions` and `Trust Rule.optional narrower ordered folder grants`.

**Checkpoint**: A pull-request or merge-request exchange succeeds only through an explicitly matching rule and cannot gain deployment scope from a branch rule.

---

## Phase 7: User Story 5 - Diagnose exchanges and account activity (Priority: P2)

**Goal**: Let folder readers inspect account policy and bounded exchange diagnostics, and test rules without issuing credentials.

**Independent Test**: Generate matching and failing exchanges, inspect history as a folder reader, confirm the newest 200 attempts are retained, and use the rule tester without receiving a credential; confirm readers cannot mutate accounts.

### Tests for User Story 5

- [x] T034 [P] [US5] Add exchange-history retention, encrypted token handling, and test-only evaluation unit tests in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java`.
- [x] T035 [US5] Add read-only history visibility, per-rule failure reasons, and no-credential rule-tester integration tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountFolderActionTest.java`.

### Implementation for User Story 5

- [x] T036 [US5] Persist each exchange and rule-test outcome with encrypted source token, raw and normalized claims, provider, result, matched rule or mismatch reasons, safe validation category, issued credential reference, and newest-200 retention in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`; implement `data-model.md` → `Exchange Attempt.attempt ID`, `Exchange Attempt.timestamp`, `Exchange Attempt.account identifier`, `Exchange Attempt.provider ID/type`, `Exchange Attempt.outcome`, `Exchange Attempt.encrypted received identity token`, `Exchange Attempt.raw verified/unverified claims`, `Exchange Attempt.normalized repository/branch/environment/event/workflow/run identifier`, `Exchange Attempt.matched rule ID/name`, `Exchange Attempt.per-rule mismatch reasons`, `Exchange Attempt.nonsecret validation failure category`, and `Exchange Attempt.issued credential reference`.
- [x] T037 [US5] Add folder-readable account, scope, trust-rule, last-used, and exchange-history views plus owner/admin mutation guards in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderAction.java` and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountFolderAction/`; display `data-model.md` → `Service Account.last-used time` and the `Exchange Attempt` diagnostic fields.
- [x] T038 [US5] Implement a read-authorized rule tester that validates and evaluates a supplied identity without creating an exchanged credential in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderAction.java`.
- [x] T039 [US5] Add history, claim, mismatch-reason, and test-result rendering in `src/main/js/pages/service-account/` and `src/main/scss/pages/_service-account.scss`, redacting secrets from ordinary error and log views.

**Checkpoint**: Folder readers can diagnose attempts and proposed rules without gaining mutation or credential-issuance capability.

---

## Phase 8: User Story 6 - Sustain retries, fan-out, and long-running releases (Priority: P2)

**Goal**: Reuse issuance for valid retries, handle the specified exchange burst, and preserve valid exchanged credentials across controller restart.

**Independent Test**: Re-exchange the same still-valid source token, submit 256 exchanges for an account within one minute, and verify a 12-hour credential survives restart but fails immediately after account disablement.

### Tests for User Story 6

- [x] T040 [P] [US6] Add concurrent retry and 256-exchange burst coverage in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountExchangeTest.java`.
- [x] T041 [P] [US6] Add persisted-issuance restart, expiry, and immediate-disablement coverage in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountRestartTest.java`.

### Implementation for User Story 6

- [x] T042 [US6] Implement atomic active-issuance reuse keyed by account and protected source-token fingerprint in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`; implement `data-model.md` → `Exchanged Credential.stable issuance ID`, `Exchanged Credential.source-token identifier or keyed token fingerprint`, `Exchanged Credential.encrypted reusable credential material`, and `Exchanged Credential.issue and expiry timestamps`, bounding expiration by both rule lifetime and controller maximum.
- [x] T043 [US6] Persist encrypted issued-credential verification state and enforce current-account-scope intersection after restart in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`; implement `data-model.md` → `Exchanged Credential.effective folder/permission grants at issue time`, `Exchanged Credential.revocation state`, and the current-scope and account-disablement authentication invariants.

**Checkpoint**: Retries reuse active issuance, bursts complete within the stated capacity, and credentials remain valid across restart only until expiry or disablement.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Complete declarative integration, audit/redaction coverage, and acceptance documentation across stories.

- [x] T044 [P] Add atomic declarative configuration validation and path-specific error coverage for providers, accounts, grants, rules, and controller lifetime in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java`, following `contracts/declarative-configuration.md`.
- [x] T045 Ensure all account, provider, rule, and credential mutation paths write actor/change/time audit records and redact token material in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`, `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountFolderAction.java`, and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java`.
- [x] T046 Validate the focused core and integration scenarios documented in `specs/001-service-accounts-keyless/quickstart.md`, including the 256-exchange one-minute burst and warm-key 95th-percentile latency below 150 ms, and correct any implementation gaps in the referenced source and test files.
- [x] T047 Document operator-facing provider setup, account scope, static-token lifecycle, exchange requests, and credential handling in `docs/doc/book/security/service-accounts.adoc` and add inline controller/provider help in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountConfiguration/help-maximumCredentialLifetimeMinutes.html`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; adds the JOSE library required by token verification.
- **Foundational (Phase 2)**: Depends on Setup; provides persistent state, scoped authentication/authorization, audit support, and foundational security coverage. It blocks all user stories.
- **User Stories**: All depend on Phase 2. Complete in priority order for incremental delivery; only stories without the listed dependencies can proceed independently.
- **Polish (Phase 9)**: Depends on the stories being delivered and focuses on cross-cutting validation and documentation.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; establishes account records, folder ownership, and grant management. This is the MVP base.
- **User Story 2 (P1)**: Depends on User Story 1's account and scope records, plus Phase 2 authentication/authorization.
- **User Story 3 (P1)**: Depends on User Story 1's account and trust-rule ownership model, plus Phase 2 authentication/authorization. It may proceed alongside User Story 2 after User Story 1 is complete.
- **User Story 4 (P1)**: Depends on User Story 3's provider normalization, trust-rule matching, and exchange flow.
- **User Story 5 (P2)**: Depends on User Story 1's folder actions and User Story 3's exchange/rule evaluation records.
- **User Story 6 (P2)**: Depends on User Story 3's exchange issuance and credential authentication path.

```mermaid
flowchart TD
    Setup[Phase 1: Setup] --> Foundation[Phase 2: Foundational]
    Foundation --> US1[US1: Folder account and scope]
    US1 --> US2[US2: Static token]
    US1 --> US3[US3: CI token exchange]
    US1 --> US5[US5: Diagnostics]
    US3 --> US4[US4: Pull-request isolation]
    US3 --> US5
    US3 --> US6[US6: Retry and restart]
    US2 --> Polish[Phase 9: Polish]
    US4 --> Polish
    US5 --> Polish
    US6 --> Polish
```

### Parallel Opportunities

- T003, T004, and T006 can proceed in parallel after T002 where their files remain separate.
- In User Story 1, T007 and initial UI work T012 can proceed in parallel after the scope behavior is agreed; T008 depends on the action behavior being available for integration.
- In User Story 2, T015 and T016 can be authored in parallel; credential metadata/authentication/UI implementation tasks have dependencies on the account model and each other as described by their target files.
- In User Story 3, T021 and T026 can proceed in parallel; provider verification, normalization, matching, and endpoint wiring then integrate in sequence.
- In User Story 4, T031 and T032 can proceed in parallel; T033 integrates both test dimensions.
- In User Story 5, T034 can proceed independently from the view/tester implementation once the attempt model is defined.
- In User Story 6, T040 and T041 can proceed in parallel against the exchange/restart harness after User Story 3 is complete.
- Different user stories can run in parallel only after their explicit dependencies above are satisfied; US2 and US3 are the first such pair after US1.

### Parallel Examples by User Story

**User Story 1**: Author the unit checks in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java` and folder-action integration checks in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountFolderActionTest.java` in parallel; implement scope UI only after the grant model is agreed.

**User Story 2**: Author static-token unit checks in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java` alongside authentication integration checks in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountAuthenticationTest.java`; they use separate test files.

**User Story 3**: Add verifier tests in `core/src/test/java/jenkins/security/serviceaccount/IdentityTokenVerifierTest.java` while implementing provider claim normalization in `core/src/main/java/jenkins/security/serviceaccount/IdentityClaimNormalizer.java`; integrate verification, matching, and endpoint work after their prerequisites.

**User Story 4**: Implement pull-request claim tests in `core/src/test/java/jenkins/security/serviceaccount/IdentityClaimNormalizerTest.java` and explicit-event matcher tests in `core/src/test/java/jenkins/security/serviceaccount/TrustRuleMatcherTest.java` in parallel; then update the normalizer and matcher.

**User Story 5**: Build core attempt-retention tests in `core/src/test/java/jenkins/security/serviceaccount/ServiceAccountConfigurationTest.java` in parallel with read-only history and rule-tester integration tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountFolderActionTest.java`.

**User Story 6**: Build retry/burst tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountExchangeTest.java` alongside restart tests in `test/src/test/java/jenkins/security/serviceaccount/ServiceAccountRestartTest.java` after User Story 3's exchange harness is available.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3: User Story 1.
3. Validate account creation, owner-held permission checks, folder-local names, shared-folder grants, and denial outside scope independently.
4. Deliver the folder-owned account and scope-management increment.

### Incremental Delivery

1. Complete Setup and Foundational work.
2. Add User Story 1 and validate account/scope behavior.
3. Add User Story 2 for static-token migration.
4. Add User Story 3 for CI identity exchange.
5. Add User Story 4 for explicit pull-request isolation.
6. Add User Story 5 diagnostics, then User Story 6 retry and restart resilience.
7. Complete cross-cutting validation and operator documentation.

### Parallel Team Strategy

1. Complete Setup and Foundational work together.
2. Complete User Story 1 to establish account and scope APIs.
3. After User Story 1, assign User Story 2 and User Story 3 to separate contributors.
4. After User Story 3, work on User Story 4, User Story 5, and User Story 6 according to their dependencies.

## Notes

- `[P]` is used only where tasks can work in separate files without waiting on incomplete dependencies.
- Every story phase includes an independent test criterion and test tasks derived from the plan and quickstart.
- Constrained model fields are cited in implementing tasks using `data-model.md` and their entity/field names.
- Run implementation validation using the commands and local fixtures in `quickstart.md`; no live provider credentials are needed.
