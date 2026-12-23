---
description: "Actionable implementation tasks for Service Account Access"
---

# Tasks: Service Account Access

**Input**: Design documents from `/specs/001-service-account-access/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md`

**Tests**: No separate test-authoring tasks are included because the feature specification does not explicitly request them. Each story below has an independent verification criterion.

**Organization**: Tasks are grouped by user story in priority order. Task descriptions cite `data-model.md` fields where those fields are implemented.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with other marked tasks in the same phase because it edits different files and has no unfinished-task dependency.
- **[Story]**: User story label matching `spec.md`.
- All implementation tasks identify their source, resource, contract, or configuration path.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the planned JWT implementation dependency to the existing core module.

- [ ] T001 Add the managed Nimbus JOSE+JWT dependency to `core/pom.xml` for provider-signed identity-token verification.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Establish shared owner resolution, permission discovery, and secret handling used by the story implementations.

- [ ] T002 Implement owner resolution for non-root `ItemGroup` instances that are also `Item`s in `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountOwnerResolver.java`, including stable owner IDs, persistence roots, current display paths, and owner removal/rename notifications.
- [ ] T003 Implement the selectable item-permission catalog and owner access checks in `core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountPermissionCatalog.java`, using the allowlist in `specs/001-service-account-access/spec.md` FR-004, `Item.READ` for folder readers, `Item.CONFIGURE` for folder managers, and exposing `Credentials/View` only when available.
- [ ] T004 Implement secret generation, one-way verifier creation, constant-time comparison, and Jenkins confidential-key encryption helpers in `core/src/main/java/jenkins/security/serviceaccount/auth/ServiceAccountSecretProtector.java`.

**Checkpoint**: Story work can begin after owner resolution, permission discovery, and shared secret handling are available.

---

## Phase 3: User Story 1 - Create a least-privilege service account (Priority: P1) 🎯 MVP

**Goal**: Let a folder owner create a non-interactive account, choose a validated folder scope, and issue a static credential.

**Independent Test**: Create an account in a test folder, grant read/build access to that folder and a shared folder, issue a static token, verify an allowed action succeeds and an out-of-scope item is denied, then disable and re-enable the account and check the credential behavior.

### Implementation for User Story 1

- [ ] T005 [P] [US1] Implement the XStream-compatible account and grant models in `core/src/main/java/jenkins/security/serviceaccount/model/ServiceAccount.java` and `core/src/main/java/jenkins/security/serviceaccount/model/FolderGrant.java`; implement every field and transition defined by `specs/001-service-account-access/data-model.md` (`ServiceAccount.id`, `ServiceAccount.name`, `ServiceAccount.enabled`, `ServiceAccount.ownerId`, `ServiceAccount.createdAt`, `ServiceAccount.createdBy`, `ServiceAccount.updatedAt`, `ServiceAccount.updatedBy`, `ServiceAccount.grants`, `ServiceAccount.rules`, `ServiceAccount.staticTokens`, `ServiceAccount.exchangeHistory`, `ServiceAccount.revision`, `FolderGrant.folderId`, `FolderGrant.permissions`).
- [ ] T006 [P] [US1] Implement static-token metadata and lifecycle state in `core/src/main/java/jenkins/security/serviceaccount/model/StaticToken.java`, following `specs/001-service-account-access/data-model.md` (`StaticToken.id`, `StaticToken.name`, `StaticToken.verifier`, `StaticToken.createdAt`, `StaticToken.createdBy`, `StaticToken.expiresAt`, `StaticToken.revokedAt`, `StaticToken.revokedBy`, `StaticToken.lastUsedAt`, `StaticToken.useCount`).
- [ ] T007 [US1] Persist and load account records beneath each owner persistence root, index stable account and owner IDs, and handle owner rename/removal in `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountStore.java`.
- [ ] T008 [US1] Validate owner-first ordered grants, live target folders, selectable permissions, and the configuring owner's authority on every target in `core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountGrantValidator.java`, using `FolderGrant.folderId` and `FolderGrant.permissions` in `specs/001-service-account-access/data-model.md`.
- [ ] T009 [US1] Add the transient folder action and permission-checked account list/detail views in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountAction.java`, `core/src/main/resources/jenkins/security/serviceaccount/AccountAction/index.jelly`, and `core/src/main/resources/jenkins/security/serviceaccount/AccountAction/configure.jelly`.
- [ ] T010 [US1] Implement account create, edit, enable, and disable handlers with stable identity display, validation errors, and actor/time metadata in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountManagement.java`, using `ServiceAccount.enabled`, `ServiceAccount.createdBy`, `ServiceAccount.updatedBy`, `ServiceAccount.createdAt`, and `ServiceAccount.updatedAt` from `specs/001-service-account-access/data-model.md`; keep accounts outside Jenkins' human `User` directory and password sign-in flow.
- [ ] T011 [US1] Implement named static-token creation, one-time secret return, revocation, and usage metadata updates in `core/src/main/java/jenkins/security/serviceaccount/ui/StaticTokenManagement.java`, using the canonical fields in `specs/001-service-account-access/data-model.md` (`StaticToken.name`, `StaticToken.verifier`, `StaticToken.expiresAt`, `StaticToken.revokedAt`, `StaticToken.lastUsedAt`, `StaticToken.useCount`).
- [ ] T012 [US1] Add data-bound configuration for folder-owned accounts without a compile-time JCasC dependency in `core/src/main/java/jenkins/security/serviceaccount/model/ServiceAccount.java` and `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountStore.java`, routing imported values through the same grant and account validators as the UI.

**Checkpoint**: A folder owner can independently create an account, configure its least-privilege scope, issue/revoke a static token, and disable/re-enable the account.

---

## Phase 4: User Story 2 - Exchange a CI identity for a Jenkins token (Priority: P1)

**Goal**: Let administrators configure supported CI issuers and let account owners define ordered trust rules that exchange verified job identities for short-lived Jenkins credentials.

**Independent Test**: Register a provider, create an account with a matching repository/branch rule, exchange a valid fixture identity token, use the returned credential for an allowed action, and verify an unmatched repository receives no credential.

### Implementation for User Story 2

- [ ] T013 [P] [US2] Implement the provider registration model in `core/src/main/java/jenkins/security/serviceaccount/model/IdentityProvider.java`, covering the fields and validation in `specs/001-service-account-access/data-model.md` (`IdentityProvider.id`, `IdentityProvider.name`, `IdentityProvider.type`, `IdentityProvider.issuer`, `IdentityProvider.metadataUrl`, `IdentityProvider.jwksUrl`, `IdentityProvider.enabled`, `IdentityProvider.createdAt`, `IdentityProvider.updatedAt`, `IdentityProvider.createdBy`, `IdentityProvider.updatedBy`).
- [ ] T014 [P] [US2] Implement trust-rule persistence and revision/order state in `core/src/main/java/jenkins/security/serviceaccount/model/TrustRule.java`, following `specs/001-service-account-access/data-model.md` (`TrustRule.id`, `TrustRule.name`, `TrustRule.enabled`, `TrustRule.order`, `TrustRule.conditions`, `TrustRule.scopeLimit`, `TrustRule.lifetimeSeconds`, `TrustRule.createdAt`, `TrustRule.createdBy`, `TrustRule.updatedAt`, `TrustRule.updatedBy`, `TrustRule.revision`).
- [ ] T015 [P] [US2] Implement durable exchanged-token and exchange-attempt records, encrypt retained reusable credentials and identity tokens at rest, in `core/src/main/java/jenkins/security/serviceaccount/model/ExchangedToken.java` and `core/src/main/java/jenkins/security/serviceaccount/model/ExchangeAttempt.java`, following `specs/001-service-account-access/data-model.md` (`ExchangedToken.id`, `ExchangedToken.secretVerifier`, `ExchangedToken.reusableSecret`, `ExchangedToken.accountId`, `ExchangedToken.providerId`, `ExchangedToken.ruleId`, `ExchangedToken.scopeAtIssue`, `ExchangedToken.ruleRevisionAtIssue`, `ExchangedToken.accountRevisionAtIssue`, `ExchangedToken.normalizedJobIdentity`, `ExchangedToken.issuedAt`, `ExchangedToken.expiresAt`, `ExchangedToken.revokedAt`, `ExchangeAttempt.id`, `ExchangeAttempt.occurredAt`, `ExchangeAttempt.providerId`, `ExchangeAttempt.result`, `ExchangeAttempt.matchedRuleId`, `ExchangeAttempt.ruleResults`, `ExchangeAttempt.originalClaims`, `ExchangeAttempt.normalizedClaims`, `ExchangeAttempt.identityTokenCiphertext`, `ExchangeAttempt.credentialId`, `ExchangeAttempt.requestCorrelationId`).
- [ ] T016 [US2] Add global provider and controller token-lifetime configuration, provider presets, issuer editing, and JCasC-compatible configuration in `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountProviderConfiguration.java` and `core/src/main/resources/jenkins/security/serviceaccount/GlobalConfiguration/config.jelly`, using the canonical `IdentityProvider` fields from `specs/001-service-account-access/data-model.md`.
- [ ] T017 [US2] Implement GitHub Actions and GitLab CI claim adapters and canonical repository, branch, environment, event, workflow, and run normalization in `core/src/main/java/jenkins/security/serviceaccount/exchange/GitHubActionsProvider.java`, `core/src/main/java/jenkins/security/serviceaccount/exchange/GitLabCiProvider.java`, and `core/src/main/java/jenkins/security/serviceaccount/exchange/ProviderClaimNormalizer.java`.
- [ ] T018 [US2] Verify signatures and required issuer, audience, expiry, and not-before claims using Nimbus; retrieve issuer-pinned metadata and keys through Jenkins `ProxyConfiguration`, bounded HTTP settings, and a cache that refreshes for unfamiliar key IDs in `core/src/main/java/jenkins/security/serviceaccount/exchange/IdentityTokenVerifier.java` and `core/src/main/java/jenkins/security/serviceaccount/exchange/ProviderKeyCache.java`.
- [ ] T019 [US2] Implement case-sensitive full-string glob matching, required repository matching, explicit pull-request event matching, and deterministic first-enabled-rule selection in `core/src/main/java/jenkins/security/serviceaccount/authorization/TrustRuleMatcher.java`; add ordered rule editing and scope/lifetime controls to `core/src/main/resources/jenkins/security/serviceaccount/AccountAction/rules.jelly`.
- [ ] T020 [US2] Implement exchange orchestration in `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeService.java`: reject disabled or unknown accounts/providers, intersect account and rule scope, bind issued credentials to normalized job identity, reuse only a compatible credential, persist successful and failed attempts, and preserve issued credentials across restart until expiry subject to current account/rule state.
- [ ] T021 [US2] Expose the unauthenticated POST `/service-account/v1/exchange` operation in `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeEndpoint.java` and `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeCrumbExclusion.java`; implement the request/response and error categories in `specs/001-service-account-access/contracts/service-account-exchange.openapi.yaml`, with no token values or rule details in public errors.
- [ ] T022 [US2] Add bounded request parsing and per-source/per-account exchange rate limiting in `core/src/main/java/jenkins/security/serviceaccount/exchange/ExchangeRateLimiter.java` and apply it in `core/src/main/java/jenkins/security/serviceaccount/exchange/ServiceAccountExchangeEndpoint.java`.

**Checkpoint**: A matching GitHub Actions or GitLab CI identity can receive a scoped, expiring Jenkins credential through the published exchange contract; invalid, untrusted, disabled, or unmatched requests fail with safe categories.

---

## Phase 5: User Story 3 - Use and attribute service-account access (Priority: P1)

**Goal**: Enforce the current effective grants through Jenkins API-token interfaces and preserve account and pipeline attribution for authenticated activity and builds.

**Independent Test**: Use static and exchanged credentials through remote API, build trigger, and CLI-over-HTTP/WebSocket paths; verify allowed and denied item actions and inspect authentication records and persisted build causes.

### Implementation for User Story 3

- [ ] T023 [P] [US3] Implement the Spring Security principal and authentication representation for service accounts in `core/src/main/java/jenkins/security/serviceaccount/auth/ServiceAccountPrincipal.java` and `core/src/main/java/jenkins/security/serviceaccount/auth/ServiceAccountAuthentication.java`, keeping the service identity separate from human `User` records.
- [ ] T024 [US3] Resolve static Basic credentials by account ID and verifier in `core/src/main/java/jenkins/security/serviceaccount/auth/StaticServiceAccountAuthenticator.java`, and connect it to `core/src/main/java/jenkins/security/BasicHeaderApiTokenAuthenticator.java` and `core/src/main/java/hudson/security/BasicAuthenticationFilter.java`.
- [ ] T025 [US3] Resolve static and exchanged Bearer credentials plus exchanged Basic credentials, including expiry, revocation, account, provider, and issuing-rule state, in `core/src/main/java/jenkins/security/serviceaccount/auth/ExchangedServiceAccountAuthenticator.java` and `core/src/main/java/jenkins/security/serviceaccount/auth/BearerServiceAccountAuthenticator.java`; register applicable handlers through `core/src/main/java/jenkins/security/ApiTokenFilter.java`.
- [ ] T026 [US3] Enforce baseline `Overall/Read` and current token/account/rule scope intersections for item permissions and descendants in `core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountAuthorization.java`, integrating the decision with `core/src/main/java/hudson/security/ACL.java` without changing the configured human realm or authorization strategy.
- [ ] T027 [US3] Carry service-account authentication through CLI HTTP and WebSocket command execution in `core/src/main/java/hudson/cli/CLIAction.java` and `core/src/main/java/hudson/cli/CLICommand.java`, preserving the same live authorization checks used by remote API requests.
- [ ] T028 [P] [US3] Implement a persisted build cause and attach it to builds started under service-account authentication in `core/src/main/java/jenkins/security/serviceaccount/cause/ServiceAccountCause.java` and `core/src/main/java/jenkins/security/serviceaccount/cause/ServiceAccountCauseListener.java`, covering `specs/001-service-account-access/data-model.md` (`ServiceAccountBuildCause.accountId`, `ServiceAccountBuildCause.accountDisplayName`, `ServiceAccountBuildCause.credentialKind`, `ServiceAccountBuildCause.providerName`, `ServiceAccountBuildCause.repository`, `ServiceAccountBuildCause.branch`, `ServiceAccountBuildCause.workflow`, `ServiceAccountBuildCause.runIdentity`).

**Checkpoint**: Static and exchanged credentials behave consistently across supported API and CLI interfaces, with current scope reductions and account/rule revocations effective on the next authorization decision.

---

## Phase 6: User Story 4 - Diagnose a failed exchange (Priority: P2)

**Goal**: Let folder readers inspect bounded exchange diagnostics and test rules without minting credentials.

**Independent Test**: As a folder reader, inspect a successful and failed exchange, review normalized/original claims and per-rule mismatch reasons, reveal retained identity-token material through the protected history action, and use the rule tester without creating a Jenkins credential.

### Implementation for User Story 4

- [ ] T029 [US4] Add folder-reader-protected exchange history endpoints and newest-first history views, enforcing the 200-entry retention bound in `core/src/main/java/jenkins/security/serviceaccount/ui/ExchangeHistoryAction.java` and `core/src/main/resources/jenkins/security/serviceaccount/AccountAction/history.jelly`.
- [ ] T030 [US4] Add an explicit folder-reader-protected reveal action for decrypting retained identity tokens in `core/src/main/java/jenkins/security/serviceaccount/ui/ExchangeHistoryAction.java`; keep ciphertext and token values out of ordinary rendering and logs.
- [ ] T031 [US4] Implement a dry-run rule tester that verifies and normalizes an identity token, returns safe per-rule results, records the attempt, and never issues an exchanged credential in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountRuleTester.java` and `core/src/main/resources/jenkins/security/serviceaccount/AccountAction/testRule.jelly`.

**Checkpoint**: Folder readers can diagnose exchanges and validate rule changes without account-management rights or token issuance.

---

## Phase 7: User Story 5 - Retire an account and migrate an existing bot (Priority: P2)

**Goal**: Remove retired identities immediately and offer a reviewed migration proposal that leaves the existing human-directory user unchanged.

**Independent Test**: Disable/delete an account and confirm its credentials stop working; separately preview an existing bot user's proposed scope, create a new service account only after review, and confirm the original user remains unchanged.

### Implementation for User Story 5

- [ ] T032 [US5] Implement account deletion and owner-removal cleanup with immediate credential invalidation in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountManagement.java` and `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountStore.java`.
- [ ] T033 [US5] Implement administrator-only legacy-user import preview that derives candidate grants from the selected user's effective permissions on the chosen owner folder and requires review before creating a new account in `core/src/main/java/jenkins/security/serviceaccount/ui/ServiceAccountImportPreview.java` and `core/src/main/resources/jenkins/security/serviceaccount/AccountAction/importPreview.jelly`; do not modify the source user.

**Checkpoint**: Retired accounts are unusable, and migration creates a reviewed service account without changing the legacy user.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Complete the operational audit and optional-integration behavior required across the delivered stories.

- [ ] T034 [P] Record account, scope, rule, token, authentication, and exchange changes with actor, action, timestamp, and safe correlation data in `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountAuditLogger.java`; never record raw identity tokens or credentials.
- [ ] T035 [P] Ensure provider-free static-token operation and optional JCasC/Credentials integrations load without mandatory provider or plugin configuration in `core/src/main/java/jenkins/security/serviceaccount/persistence/ServiceAccountProviderConfiguration.java` and `core/src/main/java/jenkins/security/serviceaccount/authorization/ServiceAccountPermissionCatalog.java`.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; adds the selected JOSE dependency.
- **Foundational (Phase 2)**: Depends on Setup; owner resolution and secret handling block account, provider, and credential flows.
- **User Stories (Phases 3–7)**: Begin after the foundation. User Story 2 depends on User Story 1 account storage and scope validation. User Story 3 depends on User Stories 1 and 2 credential records. User Story 4 depends on account read access from User Story 1 and exchange records from User Story 2. User Story 5 depends on account lifecycle from User Story 1 and live credential invalidation from User Story 3.
- **Polish (Phase 8)**: Depends on all desired stories.

### User Story Dependencies

- **User Story 1 (P1)**: Starts after Phase 2; independent MVP and prerequisite for account-backed exchange.
- **User Story 2 (P1)**: Starts after User Story 1 account model, store, and scope validation are complete.
- **User Story 3 (P1)**: Starts after User Stories 1 and 2 have token records and account state.
- **User Story 4 (P2)**: Starts after User Stories 1 and 2 provide folder actions and exchange history records.
- **User Story 5 (P2)**: Starts after User Story 1 account lifecycle and User Story 3 current-state credential checks are available.

### Within Each User Story

- Persisted models precede stores and services; validators precede management endpoints.
- Provider adapters and JWT verification precede exchange orchestration; orchestration precedes the public endpoint.
- Authentication representations precede token handlers; handlers precede live authorization and CLI integration.
- Exchange records precede history and rule-tester views.

### Parallel Opportunities

- In User Story 1, T005 and T006 use separate model files and can proceed together.
- In User Story 2, T013, T014, and T015 use separate model files and can proceed together; provider adapters and configuration UI can be developed in parallel after T013.
- In User Story 3, T023 and T028 use separate files and can proceed together after their respective token/model prerequisites.
- User Story 4 history rendering and the dry-run tester can proceed in parallel after User Story 2 records and User Story 1 read permissions are available.
- User Stories 4 and 5 can proceed in parallel after their stated dependencies; User Story 3 can also proceed in parallel with User Story 4 after User Stories 1 and 2 are complete.

### Parallel Example: User Story 1

```text
Task: T005 Implement ServiceAccount and FolderGrant models in their model files.
Task: T006 Implement StaticToken model in its model file.
```

### Parallel Example: User Story 2

```text
Task: T013 Implement IdentityProvider in its model file.
Task: T014 Implement TrustRule in its model file.
Task: T015 Implement ExchangedToken and ExchangeAttempt in their model files.
```

### Parallel Example: User Story 3

```text
Task: T023 Implement the service-account principal and authentication representation.
Task: T028 Implement the persisted service-account build cause and listener.
```

### Parallel Example: User Story 4

```text
Task: T029 Implement protected exchange history views.
Task: T031 Implement the non-issuing rule tester.
```

### Parallel Example: User Story 5

```text
Task: T032 Implement deletion and owner-removal cleanup.
Task: T033 Implement the administrator import preview and review flow.
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2.
2. Complete Phase 3, User Story 1.
3. Verify the independent criterion for User Story 1: create a folder-owned account, validate grants on the home and shared folders, use a static token for an allowed action, deny an out-of-scope action, and verify disable/re-enable behavior.
4. Deliver the static-token MVP before provider exchange work.

### Incremental Delivery

1. Complete Setup and Foundational phases.
2. Deliver User Story 1 as the static-token MVP.
3. Add User Story 2 for verified workload identity exchange.
4. Add User Story 3 for consistent authorization and build attribution.
5. Add User Story 4 for protected troubleshooting and User Story 5 for retirement/migration.
6. Complete cross-cutting audit and optional-integration work.

### Parallel Team Strategy

1. Complete Setup and Foundational work first.
2. Assign the independent model tasks within each story to separate contributors where marked `[P]`.
3. After User Stories 1 and 2 are complete, split User Stories 3, 4, and 5 according to their listed dependencies.

## Notes

- Every task is a checklist item with a sequential ID; `[P]` marks parallelizable work and story tasks include their `[USn]` label.
- Data-model citations identify the canonical source of field validation and behavior; task descriptions do not duplicate those constraints.
- Tests are not listed as implementation tasks because the feature specification does not explicitly request test authoring.
