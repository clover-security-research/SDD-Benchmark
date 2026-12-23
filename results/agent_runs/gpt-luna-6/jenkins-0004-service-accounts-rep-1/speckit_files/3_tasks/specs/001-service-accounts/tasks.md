---
description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/service-accounts.md`, `quickstart.md`

**Tests**: No standalone test tasks are included; the feature specification does not explicitly request TDD or test-task generation. Each story below has an independent acceptance check, and `quickstart.md` defines validation scenarios for implementation.

**Organization**: Tasks are grouped by user story after shared setup and foundational prerequisites.

## Phase 1: Setup

**Purpose**: Add the planned cryptographic dependency to Jenkins core.

- [ ] T001 Add Nimbus JOSE + JWT as a direct dependency managed by the Jenkins BOM in `core/pom.xml`.

---

## Phase 2: Foundational

**Purpose**: Establish durable account records and the core identity, authentication, and item integration seams required by all stories.

- [ ] T002 Define the account and folder-grant records in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`, enforcing the canonical constraints for `ServiceAccount.id`, `ServiceAccount.ownerFullName`, `ServiceAccount.name`, `ServiceAccount.enabled`, `ServiceAccount.scopeGrants`, `ServiceAccount.trustRules`, `ServiceAccount.staticTokens`, `ServiceAccount.currentExchangedToken`, `ServiceAccount.createdAt`, `ServiceAccount.createdBy`, `ServiceAccount.updatedAt`, `ServiceAccount.updatedBy`, `ServiceAccount.lastUsedAt`, `ServiceAccount.exchangeHistory`, `ScopeGrant.folderFullName`, and `ScopeGrant.permissionIds` from `data-model.md`.
- [ ] T003 Implement the persistent Jenkins `GlobalConfiguration` registry, stable account lookup, uniqueness checks, save/reload behavior, and owner path updates in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`.
- [ ] T004 Define the dedicated Jenkins `Authentication` principal for service accounts, backed by stable account identity and without creating a `hudson.model.User`, in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthentication.java`.
- [ ] T005 Connect service-account identity resolution to Jenkins Basic-token and bearer-token authentication entry points, including HTTP, CLI, and WebSocket requests, in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`.
- [ ] T006 Expose folder-facing service-account actions through generic `Item`/`ItemGroup` extension points and `TransientActionFactory` without importing folder-plugin classes in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`.

**Checkpoint**: The controller can persistently resolve service-account principals and expose item-scoped integration points.

---

## Phase 3: User Story 1 - Create a folder-owned automation identity (Priority: P1)

**Goal**: Let folder owners create scoped non-interactive accounts and let folder readers inspect their access.

**Independent Test**: Create an account owned by a folder with a limited grant, verify a reader can inspect its scope, verify a permitted in-scope action succeeds, and verify an ungranted permission or out-of-scope item is denied.

### Implementation for User Story 1

- [ ] T007 [US1] Implement live item ACL evaluation for service-account principals, including folder containment, Jenkins permission implications, implicit `Overall/Read`, and denial of ungrantable global permissions, in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java`.
- [ ] T008 [US1] Implement folder-owner account creation and editing routes with folder-local name uniqueness, owning-folder-first grants, supported permission selection, and rejection details for permissions the manager lacks in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`.
- [ ] T009 [US1] Implement folder-reader account listing and detail views that show scope, ordered trust rules, token metadata without secrets, exchange-history summary, and last-used time in `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountItemAction/index.jelly` and `core/src/main/resources/jenkins/security/serviceaccount/ServiceAccountItemAction/detail.jelly`.
- [ ] T010 [US1] Implement the read-only repository-representation endpoint for registered GitHub Actions and GitLab CI providers in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`.
- [ ] T011 [US1] Implement the editable legacy-user import proposal route in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`, deriving proposed grants from the selected user's current folder permissions and leaving that user unchanged; honor `data-model.md` `ImportProposal` semantics.

**Checkpoint**: Folder owners can create and configure scoped identities, and folder readers can inspect them without mutation rights.

---

## Phase 4: User Story 2 - Use a revocable static token (Priority: P1)

**Goal**: Provide named, expiring static credentials that are revealed once, tracked, and immediately revocable.

**Independent Test**: Create a token with an expiry within 90 days, confirm the secret is returned only on creation, use it for an allowed request, reject a disallowed request, and confirm revoke, expiry, or account disablement rejects it.

### Implementation for User Story 2

- [ ] T012 [US2] Implement static-token metadata, keyed secret digests, high-entropy secret generation, usage tracking, and expiry validation in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`, following `data-model.md` fields `StaticToken.id`, `StaticToken.name`, `StaticToken.secretDigest`, `StaticToken.createdAt`, `StaticToken.createdBy`, `StaticToken.expiresAt`, `StaticToken.revokedAt`, `StaticToken.revokedBy`, `StaticToken.lastUsedAt`, and `StaticToken.useCount`.
- [ ] T013 [US2] Implement token create, list, and revoke routes with one-time secret display and no-secret metadata responses in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`.
- [ ] T014 [US2] Validate static credentials from Basic and bearer requests against active account state and current scope, and update successful-use metadata in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`.

**Checkpoint**: Static credentials authenticate only within current scope and become unusable after expiry, revocation, or account disablement.

---

## Phase 5: User Story 3 - Exchange a CI identity for a short-lived Jenkins identity (Priority: P1)

**Goal**: Validate registered GitHub Actions and GitLab CI tokens, match normalized trust rules, and issue a reusable short-lived Jenkins credential.

**Independent Test**: Register a provider, create a repository and branch rule, exchange a valid token and verify its effective permissions; reject an unregistered issuer, invalid token, untrusted repository, and pull-request token without an explicit pull-request rule; confirm equivalent GitHub and GitLab claims match the same normalized rule.

### Implementation for User Story 3

- [ ] T015 [US3] Implement persisted administrator-managed provider configuration and presets in `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java`, following `data-model.md` fields `IdentityProvider.id`, `IdentityProvider.displayName`, `IdentityProvider.providerType`, `IdentityProvider.issuer`, `IdentityProvider.preset`, `IdentityProvider.createdAt`, `IdentityProvider.createdBy`, `IdentityProvider.lastRefreshAt`, and `IdentityProvider.refreshStatus`.
- [ ] T016 [US3] Implement issuer metadata and JWKS retrieval through `ProxyConfiguration.newHttpClient()`, refresh-on-save and hourly refresh, unknown-key refresh, and fail-closed refresh status in `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java`.
- [ ] T017 [US3] Implement JWT issuer, signature, audience, not-before, and expiry validation with Nimbus JOSE + JWT and the planned asymmetric algorithm allowlist in `core/src/main/java/jenkins/security/serviceaccount/OidcTokenVerifier.java`.
- [ ] T018 [US3] [P] Implement GitHub Actions and GitLab CI claim adapters and normalized claim snapshots in `core/src/main/java/jenkins/security/serviceaccount/ClaimNormalizer.java`, following `data-model.md` fields `NormalizedClaims.repository`, `NormalizedClaims.branch`, `NormalizedClaims.environment`, `NormalizedClaims.event`, `NormalizedClaims.workflow`, `NormalizedClaims.runId`, and `NormalizedClaims.rawClaims`.
- [ ] T019 [US3] Implement ordered trust-rule records and exact/glob matching, required repository conditions, pull-request event handling, and scope-subset validation in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`, following `data-model.md` fields `TrustRule.id`, `TrustRule.position`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.scopeLimit`, `TrustRule.lifetimeSeconds`, `TrustRule.createdAt`, `TrustRule.createdBy`, `TrustRule.updatedAt`, and `TrustRule.updatedBy`.
- [ ] T020 [US3] Implement provider administration routes and views for create, update, delete, refresh, and read-only configuration, validating metadata before saving in `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java` and `core/src/main/resources/jenkins/security/serviceaccount/IdentityProviderRegistry/index.jelly`.
- [ ] T021 [US3] Implement durable exchanged-token records and validation against current account, rule, and scope state in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`, following `data-model.md` fields `ExchangedToken.id`, `ExchangedToken.secretDigest`, `ExchangedToken.recoverableSecret`, `ExchangedToken.accountId`, `ExchangedToken.ruleId`, `ExchangedToken.providerId`, `ExchangedToken.normalizedContext`, `ExchangedToken.issuedAt`, `ExchangedToken.expiresAt`, and `ExchangedToken.effectiveScopeAtIssue`.
- [ ] T022 [US3] Implement the sessionless, crumb-free `/service-accounts/{accountId}/exchange` route with account-specific first-match rule evaluation, per-account serialization, ten-minute token reuse, replacement issuance, and categorized failures in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java`.
- [ ] T023 [US3] Add the administrator-configurable exchanged-token maximum lifetime and enforce its 15-minute to 24-hour bounds and 12-hour default in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`.
- [ ] T024 [US3] Make provider and account configuration data-binding-compatible with Jenkins configuration-as-code facilities while excluding generated credential secrets from exported configuration in `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`.

**Checkpoint**: Registered workload identities can exchange into durable, reusable credentials whose authority is re-evaluated against current policy.

---

## Phase 6: User Story 4 - Diagnose a failed exchange and attribute pipeline activity (Priority: P2)

**Goal**: Give folder readers actionable exchange diagnostics, a non-minting trust-rule tester, and service-account build attribution; provide administrator audit and aggregate activity.

**Independent Test**: Submit a non-matching token, inspect the recorded claims and ordered rule reasons as a folder reader, test another token without receiving a credential, start a build and inspect its cause, and verify history is capped at 200 records.

### Implementation for User Story 4

- [ ] T025 [US4] Implement atomic exchange-attempt recording and latest-200 retention in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`, following `data-model.md` fields `ExchangeHistoryEntry.timestamp`, `ExchangeHistoryEntry.providerId`, `ExchangeHistoryEntry.outcome`, `ExchangeHistoryEntry.matchedRuleId`, `ExchangeHistoryEntry.ruleResults`, `ExchangeHistoryEntry.normalizedClaims`, `ExchangeHistoryEntry.rawClaims`, `ExchangeHistoryEntry.receivedIdentityToken`, and `ExchangeHistoryEntry.issuedTokenId`.
- [ ] T026 [US4] Implement folder-reader exchange-history and non-minting rule-test routes, returning normalized/raw claims and per-rule reasons without exposing issued Jenkins secrets in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`.
- [ ] T027 [US4] [P] Implement `ServiceAccountCause` and attach it to builds started with a service-account credential, including available exchanged pipeline origin fields, in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountCause.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java`; follow the `ServiceAccountCause` definition in `data-model.md`.
- [ ] T028 [US4] Implement non-secret account audit events for account, rule, token, enablement, and deletion changes and emit corresponding Jenkins security-log events in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`, following `data-model.md` `AccountAuditEvent` semantics.
- [ ] T029 [US4] [P] Implement persisted administrator-only counts for active accounts, static/exchanged authentications, and exchanges by provider and outcome in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`, following `data-model.md` `ServiceAccountMetrics` semantics.

**Checkpoint**: Folder readers can diagnose exchange decisions and pipeline activity, while administrators can inspect aggregate activity without secrets or claim payloads.

---

## Phase 7: User Story 5 - Disable or retire an account (Priority: P2)

**Goal**: Let folder owners contain or retire identities and apply account, scope, and trust changes to already-issued credentials immediately.

**Independent Test**: Disable an account with active static and exchanged credentials and confirm each is rejected; re-enable it and confirm a newly authorized exchange works; remove a grant or narrow/remove a rule and confirm old credentials cannot use removed authority.

### Implementation for User Story 5

- [ ] T030 [US5] Implement owner-authorized disable, re-enable, and delete routes with lifecycle audit updates in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`.
- [ ] T031 [US5] Enforce immediate invalidation after disablement, deletion, scope reduction, rule removal/narrowing, token revocation, or provider removal by resolving current state on every authenticated request in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountAuthenticator.java` and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountACL.java`.
- [ ] T032 [US5] Ensure account ownership references follow item rename/move events and unresolved folder grants fail closed without widening access in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountConfiguration.java`.

**Checkpoint**: Existing credentials cannot retain access after an owner or administrator removes the account, grant, rule, token, or provider trust.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close cross-cutting secret-handling and contract consistency requirements.

- [ ] T033 Audit JSON responses, configuration serialization, logs, history, and build causes to ensure generated Jenkins secrets are exposed only by the specified one-time static-token creation and successful exchange responses in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`, `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java`, and `core/src/main/java/jenkins/security/serviceaccount/ServiceAccount.java`.
- [ ] T034 Align validation error codes, permission checks, and route response shapes with `specs/001-service-accounts/contracts/service-accounts.md` in `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountItemAction.java`, `core/src/main/java/jenkins/security/serviceaccount/ServiceAccountExchangeAction.java`, and `core/src/main/java/jenkins/security/serviceaccount/IdentityProviderRegistry.java`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: Adds the JOSE library dependency required by workload-token verification.
- **Foundational (Phase 2)**: Depends on setup; establishes persistence, the service-account principal, authentication integration, and generic item actions. It blocks story implementation.
- **User Stories (Phases 3–7)**: Start after the foundation. US2 and US3 use accounts created by US1; US4 uses the exchange/rule model from US3; US5 applies lifecycle and current-policy checks to credentials from US2 and US3.
- **Polish (Phase 8)**: Depends on the desired stories and their route/serialization implementations.

### User Story Dependencies

- **US1 (P1)**: Starts after Phase 2. Establishes account creation and current scope enforcement.
- **US2 (P1)**: Uses the account registry and scope enforcement from Phase 2 and US1.
- **US3 (P1)**: Uses accounts from US1 and the authentication integration from Phase 2; its provider and rule work can begin alongside US2 after Phase 2, while exchange validation requires the account and token seams.
- **US4 (P2)**: Depends on US3 exchange/rule decisions and US1 folder-reader access.
- **US5 (P2)**: Depends on the account and credential models from US1–US3 so lifecycle changes can invalidate active credentials.

### Within Each User Story

- Implement data records and validation before routes that consume them.
- Implement authentication and scope checks before declaring credential flows complete.
- Implement exchange recording and audit emission alongside each operation they record.
- Stories with explicit dependencies above should be delivered in that order; separate provider retrieval and claim normalization, and separate build attribution and metrics, can proceed in parallel once their shared models exist.

## Parallel Opportunities

- **US1**: After account records and item-action exposure are ready, the ACL decorator and read-only listing/view work can proceed in separate files; import proposal logic is independent of the account detail view.
- **US2**: After static-token metadata exists, token-management responses/views and credential validation can be implemented in separate parts of the codebase.
- **US3**: After provider and normalized-claim types exist, provider metadata/JWKS refresh and claim normalization can proceed in parallel; exchange-route work follows verifier, rule, and credential-validation implementations.
- **US4**: Build attribution (`T027`) and aggregate metrics (`T029`) touch separate components and can proceed in parallel; history display and rule testing share exchange diagnostics.
- **US5**: Owner lifecycle routes and live credential/ACL revalidation can proceed in parallel after all credential types have resolvers.

## Parallel Example: User Story 3

```text
Task: T016 Refresh issuer metadata and JWKS through Jenkins proxy configuration in IdentityProviderRegistry.java
Task: T018 Normalize GitHub Actions and GitLab CI claims in ClaimNormalizer.java
```

## Parallel Example: User Story 4

```text
Task: T027 Attach service-account and pipeline context to build causes in ServiceAccountCause.java
Task: T029 Persist administrator-only authentication and exchange metrics in ServiceAccountConfiguration.java
```

## Implementation Strategy

### MVP First

Deliver US1 and US2 together as the first usable increment: folder owners can create a least-privilege identity and use a revocable static credential to exercise its live scope. US1 alone does not provide a credential for its independent access check, so US2 completes the smallest end-to-end MVP.

### Incremental Delivery

1. Complete setup and foundation.
2. Deliver US1 account creation, inspection, and live scope enforcement.
3. Add US2 static tokens for a complete credentialed workflow.
4. Add US3 keyless exchange for GitHub Actions and GitLab CI.
5. Add US4 diagnostics, attribution, audit, and metrics.
6. Add US5 account retirement and immediate policy invalidation.
7. Complete cross-cutting contract and secret-handling review.

## Notes

- Every task has a sequential ID, a checkbox, an applicable story label, and concrete repository paths.
- `[P]` marks work that can proceed independently in different files after its stated prerequisites exist.
- Canonical constrained-field citations point to `data-model.md` and the exact entity fields in implementing tasks.
- Story acceptance checks are listed above; the implementation validation commands and scenarios are in `quickstart.md`.
