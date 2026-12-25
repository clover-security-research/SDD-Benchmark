---

description: "Task list for Service Accounts & Keyless Pipeline Access"
---

# Tasks: Service Accounts & Keyless Pipeline Access

**Input**: Design documents from `/specs/001-service-accounts-keyless-access/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md gates G4 and G5 require every functional change, and every refusal path, to ship with automated tests, and plan.md names the test classes per area. Within each story the test tasks come first and must fail before the implementation tasks start.

**Organization**: Tasks are grouped by user story (spec.md, priority order) so each story can be implemented and tested as its own increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US11)
- Every task names the exact file(s) it creates or edits
- R*n* refers to a decision in research.md; `Entity.field` references resolve to the entity tables in data-model.md, which is the canonical source for field constraints (they are cited, not repeated, here)

## Path Conventions

Existing Maven multi-module repository (plan.md, "Project Structure"); paths are relative to the repository root.

- Production code: `core/src/main/java/jenkins/security/serviceaccounts/` (sub-packages `auth`, `oidc`, `rules`, `exchange`, `ui`, `audit`)
- Views, messages, help, adjunct JS/CSS: `core/src/main/resources/jenkins/security/serviceaccounts/` (Jelly views in a directory named after the owning class, e.g. `ui/ServiceAccountPage/index.jelly`)
- Unit tests (no Jenkins instance): `core/src/test/java/jenkins/security/serviceaccounts/`
- Functional tests (`@WithJenkins`): `test/src/test/java/jenkins/security/serviceaccounts/`
- Conventions for all new code: `@Restricted(NoExternalUse.class)` on everything not listed as public in contracts/configuration-and-extension-api.md, `@since TODO` on new public API, user-visible strings in `Messages.properties`, no inline scripts in Jelly, every mutating web method `@POST`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and a verified baseline

- [X] T001 Run the baseline build and the existing authentication regression suites listed under "Build and automated checks" in specs/001-service-accounts-keyless-access/quickstart.md and record that they pass before any change (reference point for SC-014)
- [X] T002 Create the package `jenkins.security.serviceaccounts` with `core/src/main/java/jenkins/security/serviceaccounts/package-info.java` and an empty message bundle `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` (single bundle for all sub-packages)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Account model, storage, in-memory registry and the scope-enforcement core. No token can be issued by anything in this phase; enforcement is proven first (plan.md build order steps 1–2).

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation (write first, must fail)

- [X] T003 [P] Write `test/src/test/java/jenkins/security/serviceaccounts/ScopeEnforcementTest.java`: with a programmatically built `ServiceAccountAuthentication`, assert the six decision rules of research.md R3 and "What a token can do" in contracts/token-authentication.md (granted item permissions and implied ones allowed; `Overall/Read` only on `Jenkins`; ancestors read/discover only; nodes, computers, clouds, users, root views, other items denied), run against `MockAuthorizationStrategy`, `FullControlOnceLoggedInAuthorizationStrategy` and `AuthorizationStrategy.UNSECURED`, including direct `hasPermission2` calls on an unwrapped ACL and the `ACL` backstop
- [X] T004 [P] Write `test/src/test/java/jenkins/security/serviceaccounts/FolderLifecycleTest.java` (FR-012): accounts follow a `MockFolder` rename and move, are removed with the folder, do not attach to a new folder of the same name, and are reloaded identically after a restart

### Model, storage, registry

- [X] T005 [P] Implement `core/src/main/java/jenkins/security/serviceaccounts/PermissionCatalog.java`: the fixed catalogue with append-only bit indexes defined in data-model.md "Permission catalogue", resolved by permission id, optional entries offered only when registered (research.md R15)
- [X] T006 [P] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` as a persistent controller-wide descriptor holding data-model.md `ServiceAccountsConfiguration.enabled` and `ServiceAccountsConfiguration.maxTokenLifetimeMinutes` with data-bound setters that enforce those definitions (research.md R17)
- [X] T007 [P] Implement `core/src/main/java/jenkins/security/serviceaccounts/audit/ChangeRecord.java` and `core/src/main/java/jenkins/security/serviceaccounts/audit/ChangeLog.java`: records per data-model.md `ChangeRecord.time`, `ChangeRecord.actor`, `ChangeRecord.action`, `ChangeRecord.summary`; bounded per-account history in `changes.xml` (size in research.md R12) plus an INFO line on logger `jenkins.security.serviceaccounts.audit`; no secret values (FR-054)
- [X] T008 [P] Implement `core/src/main/java/jenkins/security/serviceaccounts/audit/ServiceAccountMetrics.java`: in-memory counters and gauge named in "Counters" of contracts/configuration-and-extension-api.md (FR-055)
- [X] T009 Implement `core/src/main/java/jenkins/security/serviceaccounts/Grant.java` per data-model.md `Grant.folderId`, `Grant.folderName`, `Grant.permissions`, `Grant.exclusions`, `Grant.approvedBy`, `Grant.approvedAt`; the data-bound constructor is the single entry point and rejects anything outside `PermissionCatalog` (FR-005; depends on T005)
- [X] T010 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` as an immutable snapshot per data-model.md `ServiceAccount.uid`, `ServiceAccount.name`, `ServiceAccount.id`, `ServiceAccount.enabled`, `ServiceAccount.exchangeGeneration`, `ServiceAccount.scope`, `ServiceAccount.createdBy`, `ServiceAccount.createdAt` and the derived owning folder, with the state transitions of the data-model.md "States" table as copy-on-write methods (depends on T009)
- [X] T011 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java`: `XmlFile` persistence of the data-model.md "On-disk layout" (`home.xml` folder id, `<account name>/account.xml`, item id file `service-accounts-ref.xml`), a coalescing write-behind helper for non-critical files, and synchronous saves for `account.xml` (research.md R4; depends on T010)
- [X] T012 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java`: the `ServiceAccountRegistry` maps of data-model.md "In-memory structures" as atomically swapped immutable snapshots; load after `JOB_LOADED`; an `ItemListener` for created, updated, location-changed, deleted and loaded items; the folder definition of research.md R4; lapsed-grant resolution; one mutation entry point that saves `account.xml`, swaps the snapshot and appends a `ChangeRecord` (depends on T007, T011)
- [X] T013 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java` facade: feature switch (configuration and system property `jenkins.security.serviceaccounts.ServiceAccounts.DISABLED`), account lookups by id and uid, public `isServiceAccount(Authentication)`, and a "signed-in human" guard that rejects anonymous and service-account authentications for use by every management endpoint (FR-011, FR-050; depends on T006, T012)

### Enforcement core

- [X] T014 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java` as decided in research.md R2 (immutable, anonymous-token subclass, name = current account id, carries account uid, token kind, token id; depends on T013)
- [X] T015 Implement `core/src/main/java/jenkins/security/serviceaccounts/auth/TokenValidator.java` with the checks common to all token kinds, evaluated from the registry snapshot only: feature on, account exists by uid, account enabled (FR-039; depends on T014)
- [X] T016 Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java`: `wrap(ACL, Object subject)` returning the delegate itself while the feature is off or no account exists, never consulting the delegate for a `ServiceAccountAuthentication`, re-validating the token through `TokenValidator` on every check, and deciding by rules 1–6 of research.md R3 including `hasCreatePermission2` and exclusion handling of `Grant.exclusions` (FR-038, FR-008; depends on T015)
- [X] T017 Apply `ServiceAccountACL.wrap` in the `getACL()` implementations of `core/src/main/java/jenkins/model/Jenkins.java`, `core/src/main/java/hudson/model/AbstractItem.java`, `core/src/main/java/hudson/model/Job.java`, `core/src/main/java/hudson/model/View.java`, `core/src/main/java/hudson/model/Node.java`, `core/src/main/java/hudson/model/Computer.java`, `core/src/main/java/hudson/model/User.java` and `core/src/main/java/hudson/slaves/Cloud.java` without changing any public signature (depends on T016)
- [X] T018 Add the fail-closed backstop to the final context-based methods of `core/src/main/java/hudson/security/ACL.java` (`checkPermission`, `hasPermission`, `hasAnyPermission`, `checkAnyPermission`): deny a `ServiceAccountAuthentication` when the ACL is not the decorator (research.md R3 backstop i; depends on T016)
- [X] T019 Make T003 and T004 pass and run the regression command from specs/001-service-accounts-keyless-access/quickstart.md to confirm no existing test changed behaviour (SC-014)

**Checkpoint**: Accounts can exist on disk and in memory, follow their folder, and a service-account identity is confined to its scope under every authorization strategy. User stories can start.

---

## Phase 3: User Story 1 - Create a least-privilege service account with a static token (Priority: P1) 🎯 MVP

**Goal**: A folder owner creates `team-payments/deployer` with a chosen scope and a static token that works over Basic, Bearer and the CLI, confined to that scope, with no administrator and no realm user involved.

**Independent Test**: Quickstart Scenario A — create an account and token as a folder owner, call the remote API and CLI: in-scope actions succeed, everything else is refused; a read-only member can look but not change.

### Tests for User Story 1 (write first, must fail)

- [X] T020 [P] [US1] Write `test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCrudTest.java`: creation by a holder of Item/Configure, listing on the folder tab, no security-realm user or `User` record created, duplicate and invalid names and user-id collisions refused with a message, every mutation refused for a holder of Item/Read only and for anonymous (US1 scenarios 1, 4, 7)
- [X] T021 [P] [US1] Write `test/src/test/java/jenkins/security/serviceaccounts/NoMoreThanYouHaveTest.java`: saving a scope or creating a static token fails with the list of `folder → missing permissions` when the person lacks one (US1 scenario 3, FR-006); global permissions rejected through form and direct request (FR-005)
- [X] T022 [P] [US1] Write `test/src/test/java/jenkins/security/serviceaccounts/StaticTokenAuthTest.java`: the call table of quickstart Scenario A step 2, value never shown again after creation, expired token refused, revoked token refused, expiry bounds, usage statistics updated (US1 scenarios 2, 5, 6; FR-013 – FR-015)
- [X] T023 [P] [US1] Write `test/src/test/java/jenkins/security/serviceaccounts/BearerAndBasicTest.java`: "Presenting a token" rules of contracts/token-authentication.md — Bearer and Basic accepted, Basic user-name mismatch is 401, non-`jsa_` values untouched by the feature, no crumb needed, no HTTP session created, generic 401 with `WWW-Authenticate`
- [X] T024 [P] [US1] Write `test/src/test/java/jenkins/security/serviceaccounts/CliAuthTest.java`: CLI over HTTP and over WebSocket with `-auth '<account id>:<token>'` builds an in-scope job and is refused out of scope (FR-037)
- [X] T025 [P] [US1] Write `test/src/test/java/jenkins/security/serviceaccounts/IdentityConfusionTest.java`: a realm user whose id equals an account id gets none of the account's identity or permissions; a service-account token cannot create or change any account, rule or token, including its own, even with Item/Configure in scope; `User.current()` is null for a token request (FR-002, FR-003, FR-011)

### Implementation for User Story 1

- [X] T026 [P] [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/StaticToken.java` per data-model.md `StaticToken.uuid`, `StaticToken.name`, `StaticToken.hash`, `StaticToken.createdAt`, `StaticToken.expiresAt`, `StaticToken.createdBy`
- [X] T027 [US1] Add data-model.md `ServiceAccount.staticTokens` to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` and index token hashes in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java` (static-token hash map of data-model.md "In-memory structures"; depends on T026)
- [X] T028 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/auth/StaticTokenService.java`: generate the value in the "Static" shape of contracts/token-authentication.md, store only `StaticToken.hash`, constant-time comparison, create and revoke through the registry mutation entry point (research.md R6; depends on T027)
- [X] T029 [US1] Extend `core/src/main/java/jenkins/security/serviceaccounts/auth/TokenValidator.java` to resolve a static token (by hash for Bearer, by account id then hash for Basic) and refuse expired or revoked ones, in memory only (depends on T028)
- [X] T030 [P] [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/auth/UsageRecorder.java`: in-memory last-use and use counters per token and account, flushed to `usage.xml` by periodic work and at shutdown, never on the request path (research.md R6, SC-009)
- [X] T031 [P] [US1] Add the no-op callback `serviceAccountAuthenticated(String accountId, String tokenKind)` and static `fireServiceAccountAuthenticated` to `core/src/main/java/jenkins/security/SecurityListener.java` as specified in contracts/configuration-and-extension-api.md; `authenticated2` must not be fired for service accounts (research.md R12)
- [X] T032 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/auth/ServiceAccountBasicHeaderAuthenticator.java` as decided in research.md R7 (acts only on `jsa_` passwords, then authoritative; sets the crumb-exemption attribute; fires the listener of T031; records usage and metrics; depends on T029, T030, T031)
- [X] T033 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/auth/ServiceAccountBearerFilter.java` and register it directly after `BasicHeaderProcessor` in `createFilterImpl` of `core/src/main/java/hudson/security/SecurityRealm.java` (research.md R7: only `Authorization: Bearer jsa_…`, chain run in `ACL.as2`, no session; depends on T029, T030, T031)
- [X] T034 [P] [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ScopeChecker.java`: the "no more than you have" check of research.md R5 for one human `Authentication` against a list of grants, returning the missing `folder → permissions` list; in this story a scope may contain only the owning folder's grant (FR-006)
- [X] T035 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction.java` with its `TransientActionFactory` for folders (research.md R4 folder definition, R14): `GET service-accounts/`, `GET new`, `POST create` with the View / Manage / Widen classes and status codes of contracts/management-http.md; creation validates `ServiceAccount.name` per data-model.md and the user-id collision rule of research.md R2 (depends on T013, T034)
- [X] T036 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`: `GET .` (scope, static tokens with created, expires, last use, count), `POST tokens/create` (Widen against the full scope; the only response containing the value, `Cache-Control: no-store`) and `POST tokens/<uuid>/revoke` (Manage), per contracts/management-http.md (depends on T028, T035)
- [X] T037 [P] [US1] Create the folder-tab views `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction/index.jelly` (per account: state, scope summary, number of rules and tokens, last use — FR-051) and `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction/new.jelly` (name and permission checkboxes from `PermissionCatalog`)
- [X] T038 [P] [US1] Create the account views `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/index.jelly` and `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/tokenCreated.jelly` with a colocated adjunct `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/service-account.js` for copy-once behaviour (precedent: `ApiTokenProperty`)
- [X] T039 [US1] Implement `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java` (not a `UserIdCause`, research.md R13) with data-model.md `ServiceAccountCause.accountId`, `ServiceAccountCause.accountUid`, `ServiceAccountCause.tokenKind`, exported getters, and create it in `getBuildCause` of `core/src/main/java/jenkins/model/ParameterizedJobMixIn.java` and in `core/src/main/java/hudson/cli/BuildCommand.java` when the current authentication is a `ServiceAccountAuthentication` (FR-043)
- [X] T040 [US1] Add all user-visible strings of this story (validation errors, missing-permission list, cause description "Started by service account …") to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` and make T020 – T025 pass

**Checkpoint**: User Story 1 is fully functional — the MVP. Quickstart Scenario A passes.

---

## Phase 4: User Story 2 - Keyless access from a CI pipeline (Priority: P1)

**Goal**: A registered provider's identity token, matching a trust rule, is exchanged at `POST /service-accounts/exchange` for a short-lived Jenkins token that works like a static one and carries provenance.

**Independent Test**: Quickstart Scenario B steps 1–3 and 5 — with a registered provider (registered through `ServiceAccountsConfiguration` until US8 adds the administrator page) and one rule, a correctly signed token is exchanged and starts a job; wrong signature, issuer, audience, expiry, repository or branch is refused.

**Safety note**: in this story a run detected as pull-request-like matches **no** rule (fail closed). Explicit pull-request rules arrive with US3.

### Tests for User Story 2 (write first, must fail)

- [X] T041 [P] [US2] Create the in-test issuer `test/src/test/java/jenkins/security/serviceaccounts/support/TestOidcIssuer.java` (generated RSA and EC keys, serves metadata and JWKS over a local HTTPS endpoint or as an injected key source, key rotation) and the token builder `test/src/test/java/jenkins/security/serviceaccounts/support/IdentityTokens.java` (GitHub Actions and GitLab CI claim sets for push, tag, pull-request and merge-request runs; tampered, unsigned and `HS256` variants)
- [X] T042 [P] [US2] Write `core/src/test/java/jenkins/security/serviceaccounts/oidc/JwtVerifierTest.java`: every acceptance and refusal condition of research.md R8 and "Identity token acceptance" in contracts/exchange-endpoint.md (algorithm allow-list, key-type mismatch, `none`, `HS*`, missing `exp`, `nbf`/`iat`, 60 s tolerance, audience forms, size limit)
- [X] T043 [P] [US2] Write `core/src/test/java/jenkins/security/serviceaccounts/oidc/GitHubActionsNormalizerTest.java` and `core/src/test/java/jenkins/security/serviceaccounts/oidc/GitLabCiNormalizerTest.java` with fixtures taken from the providers' current documentation (research.md R10 "Needs review"): mapping table, tag runs have no Branch, every pull-request-family event and ref form is detected
- [X] T044 [P] [US2] Write `core/src/test/java/jenkins/security/serviceaccounts/rules/GlobPatternTest.java` (FR-021: `*` within a segment, `**` across, anchored, case rules, literal first Repository segment) and `core/src/test/java/jenkins/security/serviceaccounts/rules/RuleMatcherTest.java` (order and first match, provider must be listed, set condition versus absent claim, repository pin, pull-request run matches nothing yet)
- [X] T045 [P] [US2] Write `core/src/test/java/jenkins/security/serviceaccounts/auth/ExchangedTokenCodecTest.java`: round trip, any modified byte refused, deterministic output for an identical payload, value shape of contracts/token-authentication.md
- [X] T046 [P] [US2] Write `core/src/test/java/jenkins/security/serviceaccounts/exchange/RateLimiterTest.java`: the limits of contracts/exchange-endpoint.md "Limits", bucket expiry and bounded map size, 256 requests for one account in a minute always pass
- [X] T047 [P] [US2] Write `test/src/test/java/jenkins/security/serviceaccounts/ExchangeEndpointTest.java`: the success body and every row of the "Refusals" table in contracts/exchange-endpoint.md, the Scenario B step 3 table of quickstart.md, repeated exchange of the same identity token, unknown account indistinguishable for verified and unverified callers, no provider registered, root URL not configured, no crumb or session needed, exchanged token starts an in-scope job and is refused out of scope, build cause carries provenance (US2 scenarios 1–6)

### Implementation for User Story 2

- [X] T048 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/oidc/ProviderType.java` and `core/src/main/java/jenkins/security/serviceaccounts/oidc/WorkloadIdentityProvider.java` per data-model.md `WorkloadIdentityProvider.id`, `WorkloadIdentityProvider.displayName`, `WorkloadIdentityProvider.issuer`, `WorkloadIdentityProvider.type`
- [X] T049 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/oidc/OidcMetadataClient.java`: metadata and JWKS fetch with the transport limits of research.md R9 through `ProxyConfiguration`, rejecting a metadata issuer that differs from the entered one (FR-017)
- [X] T050 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/oidc/Jwk.java` and `core/src/main/java/jenkins/security/serviceaccounts/oidc/KeySetCache.java`: the key set of data-model.md `WorkloadIdentityProvider` ("key set" row) in memory and in `service-accounts/keys/<provider id>.json`, its maximum age, replacement on successful refresh, the single-flight unknown-`kid` refresh of research.md R9, and an injectable key source for tests (depends on T048, T049)
- [X] T051 [US2] Add data-model.md `ServiceAccountsConfiguration.providers` to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` with add and remove operations that validate `WorkloadIdentityProvider.issuer` and `WorkloadIdentityProvider.displayName` per data-model.md, fetch metadata and keys before saving, assign a new `WorkloadIdentityProvider.id` on every add, and append a provider `ChangeRecord` (FR-016, FR-017; depends on T050)
- [X] T052 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/oidc/JwtVerifier.java` on JDK crypto and `net.sf.json` exactly as decided in research.md R8, returning either the verified claim set with its provider or a failure category from data-model.md `UnverifiedAttempt.category` (FR-029; depends on T050)
- [X] T053 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/oidc/NormalizedClaims.java` (data-model.md `NormalizedClaims.repository`, `NormalizedClaims.repositoryId`, `NormalizedClaims.branch`, `NormalizedClaims.environment`, `NormalizedClaims.event`, `NormalizedClaims.workflow`, `NormalizedClaims.pullRequest`, `NormalizedClaims.ref`, `NormalizedClaims.runId`, `NormalizedClaims.runAttempt`), `core/src/main/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizer.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/GitHubActionsNormalizer.java` and `core/src/main/java/jenkins/security/serviceaccounts/oidc/GitLabCiNormalizer.java` with the mapping and the over-inclusive pull-request detection of research.md R10 (FR-022)
- [X] T054 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/rules/GlobPattern.java`: compiled segment matcher per FR-021 and research.md R10 "Globs"
- [X] T055 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/rules/TrustRule.java` per data-model.md `TrustRule.id`, `TrustRule.name`, `TrustRule.providerIds`, `TrustRule.repository`, `TrustRule.branch`, `TrustRule.environment`, `TrustRule.event`, `TrustRule.workflow`, `TrustRule.repositoryPin`, `TrustRule.lifetimeMinutes`, `TrustRule.revision`, and add data-model.md `ServiceAccount.rules` to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccount.java` (FR-019, FR-024, FR-026; depends on T054)
- [X] T056 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/rules/RuleMatcher.java` and `core/src/main/java/jenkins/security/serviceaccounts/rules/RuleEvaluation.java`: the matching sequence under data-model.md "TrustRule" (provider listed → pull-request gate → pin → conditions), first match wins, and per rule the first failed condition with the compared values; task-specific narrowing for this story: a run with `NormalizedClaims.pullRequest` set matches no rule until US3 (FR-020, FR-023, FR-030; depends on T053, T055)
- [X] T057 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/auth/ExchangedTokenCodec.java`: encode, sign with a new `HMACConfidentialKey` and decode the payload of data-model.md `ExchangedToken.jti`, `ExchangedToken.acc`, `ExchangedToken.gen`, `ExchangedToken.rule`, `ExchangedToken.rev`, `ExchangedToken.prov`, `ExchangedToken.iat`, `ExchangedToken.exp`, `ExchangedToken.scope`, `ExchangedToken.repo`, `ExchangedToken.repoId`, `ExchangedToken.ref`, `ExchangedToken.branch`, `ExchangedToken.event`, `ExchangedToken.wf`, `ExchangedToken.run`, `ExchangedToken.attempt` in the "Exchanged" shape of contracts/token-authentication.md (FR-035)
- [X] T058 [US2] Extend `core/src/main/java/jenkins/security/serviceaccounts/auth/TokenValidator.java`, `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountAuthentication.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` for exchanged tokens: the full "Validity" expression of data-model.md "ExchangedToken" on every permission check, and effective permissions = token scope ∩ current account scope (FR-039, FR-041; depends on T057)
- [X] T059 [P] [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/exchange/RateLimiter.java`: bounded, expiring in-memory buckets with the limits of contracts/exchange-endpoint.md "Limits" (FR-036)
- [X] T060 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java` in the order fixed by plan.md "Exchange path" and research.md R11 (verify before any account lookup; lifetime clamped to the controller maximum; audience from configuration only; metrics by provider × result; a new token on every success in this story) (FR-029 – FR-033; depends on T052, T056, T058, T059)
- [X] T061 [US2] Implement `core/src/main/java/jenkins/security/serviceaccounts/exchange/ServiceAccountsRootAction.java` (`UnprotectedRootAction` at `/service-accounts`, `@POST doExchange`, JSON and form bodies, size bound checked before parsing) and `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeCrumbExclusion.java` for exactly that path, producing the statuses, bodies and headers of contracts/exchange-endpoint.md (FR-028, FR-031; depends on T060)
- [X] T062 [US2] Add rule management to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`: `POST rules/add` and `POST rules/<ruleId>/update` (Widen against the rule's effective scope), `POST rules/<ruleId>/delete` and `POST rules/reorder` (Manage), with the "Validation summary" of contracts/management-http.md (FR-006, FR-019; depends on T055)
- [X] T063 [P] [US2] Create the rule editor `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/rule.jelly` (providers as a multi-select of registered providers, conditions, pin, lifetime, order controls) and show rules in order on `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/index.jelly`
- [X] T064 [US2] Add data-model.md `ServiceAccountCause.providerName`, `ServiceAccountCause.repository`, `ServiceAccountCause.branch`, `ServiceAccountCause.workflow`, `ServiceAccountCause.runId` to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java`, filled only from the decoded token held by `ServiceAccountAuthentication` (FR-043)
- [X] T065 [US2] Add this story's strings (rule validation, exchange error messages as fixed texts) to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` and make T042 – T047 pass

**Checkpoint**: Keyless exchange works for branch and tag runs; pull-request runs are always refused.

---

## Phase 5: User Story 3 - Pull requests cannot use rules written for branches (Priority: P1)

**Goal**: Pull-request and merge-request runs obtain tokens only through rules whose Event is literally `pull_request`, with Branch meaning the target branch, and rules can narrow their tokens with *Limit to*.

**Independent Test**: Quickstart Scenario B step 4 — a pull-request run targeting `main` is refused with only a branch rule, and with a PR rule added it receives a different token limited to the PR rule's scope and lifetime.

### Tests for User Story 3 (write first, must fail)

- [X] T066 [P] [US3] Extend `core/src/test/java/jenkins/security/serviceaccounts/rules/RuleMatcherTest.java` with the SC-005 matrix: every pull-request-family event and ref form of both provider types × rules with empty, glob (`*`, `pull_*`) and literal `pull_request` Event; target-branch comparison; a literal-`pull_request` rule never matches a non-PR run; GitLab merge requests with a Branch condition never match (research.md R10)
- [X] T067 [P] [US3] Write `test/src/test/java/jenkins/security/serviceaccounts/PullRequestIsolationTest.java`: US3 scenarios 1–5 end to end, including a *Limit to* token refused on every other item of the account's scope and a PR run never receiving the token just issued through the `main` rule

### Implementation for User Story 3

- [X] T068 [US3] Complete the pull-request gate in `core/src/main/java/jenkins/security/serviceaccounts/rules/RuleMatcher.java`: a PR run considers only rules whose `TrustRule.event` is the literal `pull_request`, such rules require a PR run and compare `TrustRule.branch` with the target branch; the flag is tested before any condition (FR-023)
- [X] T069 [US3] Add data-model.md `TrustRule.limitTo` to `core/src/main/java/jenkins/security/serviceaccounts/rules/TrustRule.java` (included in `TrustRule.revision`) and validate it on `rules/add` and `rules/<ruleId>/update` in `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`, where the Widen check uses the rule's effective scope (FR-025, FR-006)
- [X] T070 [US3] Carry the effective scope (account scope or `TrustRule.limitTo`) into `ExchangedToken.scope` in `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java` and intersect with the current rule's *Limit to* on every check in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountACL.java` (research.md R6 "Effective permissions"; depends on T069)
- [X] T071 [US3] Add the *Limit to* editor (folders and permissions restricted to the account's scope) and an explanation next to Event that pull requests need the exact value `pull_request` to `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/rule.jelly`, with strings in `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`; make T066 and T067 pass

**Checkpoint**: Keyless access is safe to turn on for repositories that accept pull requests.

---

## Phase 6: User Story 4 - Turn a bot off or narrow it with immediate effect (Priority: P1)

**Goal**: Disable, re-enable, delete, narrow a scope, change or delete a rule, revoke a static token or all exchanged tokens — each effective on the very next request and across restarts.

**Independent Test**: Quickstart Scenario C steps 1–5 — hold a static and an exchanged token, disable the account, both are refused on the next request; repeat for scope reduction, rule change, deletion and recreation, and a restart.

### Tests for User Story 4 (write first, must fail)

- [X] T072 [P] [US4] Write `test/src/test/java/jenkins/security/serviceaccounts/RevocationTest.java`: US4 scenarios 1–5 for static and exchanged tokens, "revoke all exchanged tokens", an already-open CLI connection losing access, a rule rename or lifetime change not invalidating tokens, and the edge case that an editor holding less than the account can narrow, disable, delete and revoke but cannot add rules, create tokens, re-enable or widen
- [X] T073 [P] [US4] Write `test/src/test/java/jenkins/security/serviceaccounts/RestartSurvivalTest.java`: an account disabled, narrowed or deleted before a restart is still refused afterwards (US4 scenario 6, SC-006), and an unexpired exchanged token of an untouched account still works after the restart (FR-041)

### Implementation for User Story 4

- [X] T074 [US4] Add `POST disable` (Manage), `POST enable` (Widen against the full scope) and `POST delete` (Manage) to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`, applying the transitions of the data-model.md "States" table including `ServiceAccount.exchangeGeneration` and removal of the account directory and `ServiceAccount.uid` (FR-010, FR-042)
- [X] T075 [US4] Add `POST scope` to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`: Widen when anything is added, Manage when only narrowing; narrowing is always allowed whatever the editor holds (FR-006, FR-010)
- [X] T076 [US4] Add `POST revokeExchangedTokens` (Manage) to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` (FR-040)
- [X] T077 [US4] Ensure in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java` that every revoking mutation is saved synchronously before the request is acknowledged and that the registry rebuilt at start-up yields the same refusals (FR-040)
- [X] T078 [US4] Add disable, enable, delete, edit-scope and revoke-all controls with confirmation to `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/index.jelly` and a scope form `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/scope.jelly`, hiding widening controls from editors who would fail the Widen check; strings in `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`; make T072 and T073 pass

**Checkpoint**: All four P1 stories work together; a leaked token can be stopped with one click.

---

## Phase 7: User Story 5 - Debug a failing exchange without an administrator (Priority: P2)

**Goal**: A folder member with Item/Read sees each verified exchange attempt with its claims and per-rule reasons, re-tests it, or pastes an identity token into the rule tester — and no credential-usable value is stored or shown anywhere.

**Independent Test**: Quickstart Scenario D — cause a `no matching rule`, read the entry as a read-only member, test again before and after a rule fix; nothing is issued and `jsa_` or a signature segment appears nowhere on disk or in the log.

### Tests for User Story 5 (write first, must fail)

- [X] T079 [P] [US5] Write `test/src/test/java/jenkins/security/serviceaccounts/HistoryAndTesterTest.java`: US5 scenarios 1–3, ring bounds and independence of the verified and unverified lists under a flood of bogus attempts (FR-045, FR-047), re-test from an entry, tester reports expiry or wrong audience and still shows the evaluation, tester issues nothing and retains nothing, hostile markup and control characters in claims rendered inert (FR-053)
- [X] T080 [P] [US5] Write `test/src/test/java/jenkins/security/serviceaccounts/NoSecretsLeakTest.java`: after creating tokens, exchanging, failing exchanges and using the tester, no file under `$JENKINS_HOME`, no log record and no page other than the one-time responses contains a `jsa_` value or an identity token's signature segment (SC-012, FR-046)
- [X] T081 [P] [US5] Write `test/src/test/java/jenkins/security/serviceaccounts/ManagementAccessControlTest.java`: every `GET` and `POST` row of the "Folder" and "Account" tables of contracts/management-http.md against anonymous, a service-account token, a person without Item/Read, a reader and an owner (US5 scenario 5, FR-050)

### Implementation for User Story 5

- [X] T082 [P] [US5] Implement `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistoryEntry.java` (data-model.md `ExchangeHistoryEntry.id`, `ExchangeHistoryEntry.time`, `ExchangeHistoryEntry.providerId`, `ExchangeHistoryEntry.providerName`, `ExchangeHistoryEntry.outcome`, `ExchangeHistoryEntry.matchedRule`, `ExchangeHistoryEntry.ruleResults`, `ExchangeHistoryEntry.normalized`, `ExchangeHistoryEntry.claims`, `ExchangeHistoryEntry.tokenId`) and `core/src/main/java/jenkins/security/serviceaccounts/exchange/UnverifiedAttempt.java` (data-model.md `UnverifiedAttempt.time`, `UnverifiedAttempt.remoteAddress`, `UnverifiedAttempt.category`)
- [X] T083 [US5] Implement `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeHistory.java`: the two bounded rings per account persisted to `exchange-history.xml` through the write-behind helper, with the sizes and cadence of research.md R12 (FR-045, FR-047; depends on T082)
- [X] T084 [US5] Record every attempt from `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java` into `ExchangeHistory` (verified attempts with `RuleEvaluation` results; unverified ones only for existing accounts and without content) and log failed exchanges at FINE on `jenkins.security.serviceaccounts.exchange` with claim values passed through a control-character filter (FR-053, FR-055; depends on T083)
- [X] T085 [US5] Implement `core/src/main/java/jenkins/security/serviceaccounts/ui/RuleTester.java`: evaluate a pasted identity token (verified as an exchange would be, validity problems reported and evaluation still returned, token neither retained nor logged) or a stored history entry against the current rules; never calls the token-issuing path (FR-048, FR-049)
- [X] T086 [US5] Add `GET history/`, `GET history/<entryId>/`, `POST history/<entryId>/test`, `GET tester/` and `POST tester/test` (all View class) to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` per contracts/management-http.md (depends on T083, T085)
- [X] T087 [P] [US5] Create `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/history.jelly`, `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/historyEntry.jelly` (claims as received, normalized values, per-rule failed condition, repository id for pinning, *Test again*) and `core/src/main/resources/jenkins/security/serviceaccounts/ui/RuleTester/index.jelly`, all with default Jelly escaping
- [X] T088 [US5] Add this story's strings to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` and make T079 – T081 pass

**Checkpoint**: Teams can diagnose failed exchanges themselves.

---

## Phase 8: User Story 6 - Reach a shared folder (Priority: P2)

**Goal**: A scope can contain grants on other folders, limited to what the approver holds there, excluding nested items the approver cannot access, visible to and removable by the target folder's owners.

**Independent Test**: Quickstart Scenario E — with Read and Build (not Configure) on a second folder, add a grant; the token builds there, cannot configure there or reach a restricted sub-folder; a grant for a missing permission or an invisible folder is refused.

### Tests for User Story 6 (write first, must fail)

- [X] T089 [P] [US6] Write `test/src/test/java/jenkins/security/serviceaccounts/SharedFolderGrantTest.java`: US6 scenarios 1–5, traversal through ancestor containers without rights on them, exclusion of a restricted sub-folder and of an item later moved into the granted subtree, lapsed grant after the target folder is deleted and not revived by a same-named folder, grants following a renamed target folder
- [X] T090 [P] [US6] Extend `test/src/test/java/jenkins/security/serviceaccounts/NoMoreThanYouHaveTest.java` for SC-003: per-grant-folder checks on scope save, rule add or change, static token creation and re-enable; an invisible folder answered exactly like a non-existent one, through the picker and by direct request (FR-006, FR-007)

### Implementation for User Story 6

- [X] T091 [US6] Extend `core/src/main/java/jenkins/security/serviceaccounts/ScopeChecker.java` to grants on any folder: check each grant in its own folder, report an unreadable folder as non-existent, and on approval walk the subtree to compute `Grant.exclusions` and set `Grant.approvedBy` and `Grant.approvedAt` (research.md R5; FR-006 – FR-008)
- [X] T092 [US6] Extend `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountStore.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java` with item reference ids for excluded items (`service-accounts-ref.xml`), the "item ref id → live item" map of data-model.md "In-memory structures", refresh of `Grant.folderName` on location change, and exclusion for all permissions of an item moved into a granted subtree until re-approval (research.md R5; depends on T091)
- [X] T093 [US6] Add to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction.java`: `GET folders?q=` (only folders the person can read), the list of accounts from other folders holding grants on this folder, and `POST removeIncomingGrant`, per contracts/management-http.md (FR-007, FR-009)
- [X] T094 [US6] Allow additional grants in `POST create` of `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction.java` and `POST scope` of `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java`, recomputing exclusions for added or re-approved grants, and add a re-check action that re-approves a grant for the current person (depends on T091, T092)
- [X] T095 [US6] Add *Add folder* with the picker to `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/scope.jelly` and `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction/new.jelly`, show approver, approval time, exclusions and lapsed grants on `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/index.jelly`, and the incoming-grants section on `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsFolderAction/index.jelly`; strings in `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`; make T089 and T090 pass

**Checkpoint**: Shared deploy and tools folders are reachable without widening anyone's access.

---

## Phase 9: User Story 7 - One rule for a mirrored repository (Priority: P2)

**Goal**: One rule lists several providers and serves the same repository on each; a same-named repository on an unlisted provider gets nothing; the editor shows how the repository is written per provider.

**Independent Test**: Quickstart Scenario F step 3 — two providers selected in one rule and a third registered but not selected: the first two exchange, the third gets `no matching rule`.

### Tests for User Story 7 (write first, must fail)

- [X] T096 [P] [US7] Add mirrored-repository cases to `test/src/test/java/jenkins/security/serviceaccounts/ExchangeEndpointTest.java` using three `TestOidcIssuer` instances of both provider types (US7 scenarios 1–2), a rule whose last listed provider is removed, and the `describeRepository` response (US7 scenario 3)

### Implementation for User Story 7

- [X] T097 [US7] Add a per-provider repository description to `core/src/main/java/jenkins/security/serviceaccounts/oidc/ClaimNormalizer.java`, `core/src/main/java/jenkins/security/serviceaccounts/oidc/GitHubActionsNormalizer.java` and `core/src/main/java/jenkins/security/serviceaccounts/oidc/GitLabCiNormalizer.java` (how a repository name is written and which claim carries it on that provider)
- [X] T098 [US7] Add `GET rules/describeRepository?value=` (View) to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` per contracts/management-http.md (FR-027; depends on T097)
- [X] T099 [US7] Show the per-provider rendering next to Repository in `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/rule.jelly` through a colocated adjunct `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/rule.js`, mark providers of a rule that are no longer registered, and make T096 pass

**Checkpoint**: Mirrored repositories need one rule and stay bound to the listed platforms.

---

## Phase 10: User Story 8 - Administrator registers identity providers and sets limits (Priority: P2)

**Goal**: Administrator pages for providers (presets and custom issuers), the maximum token lifetime, the feature switch and the controller-wide account list; hourly key refresh.

**Independent Test**: Quickstart Scenario F steps 1, 2, 4, 5 — add a preset and see keys fetched; invalid issuers rejected with the reason; a rule lifetime outside the range refused; provider removal and the off switch refuse tokens.

### Tests for User Story 8 (write first, must fail)

- [X] T100 [P] [US8] Write `test/src/test/java/jenkins/security/serviceaccounts/ProviderManagementTest.java`: US8 scenarios 1–5, the lowered-maximum edge case (rules above it issue at the maximum, older tokens refused), the feature switch and the `DISABLED` system property refusing every token and exchange while human logins and user API tokens are unaffected, re-adding a removed issuer not reviving earlier tokens
- [X] T101 [P] [US8] Write `test/src/test/java/jenkins/security/serviceaccounts/KeyRefreshTest.java`: hourly refresh replaces the key set and drops removed keys, keys unusable past their maximum age with refusal category `STALE_KEYS`, unknown-`kid` refresh limited to one per provider per interval under repeated requests, proxy configuration honoured (FR-017)
- [X] T102 [P] [US8] Extend `test/src/test/java/jenkins/security/serviceaccounts/ManagementAccessControlTest.java` with every row of the "Administrator" table of contracts/management-http.md for non-administrators, anonymous and service-account tokens (US8 scenario 4)

### Implementation for User Story 8

- [X] T103 [P] [US8] Implement `core/src/main/java/jenkins/security/serviceaccounts/oidc/KeyRefreshWork.java`: asynchronous periodic refresh of every provider's key set with a WARNING on logger `jenkins.security.serviceaccounts` on failure or stale keys (research.md R9)
- [X] T104 [US8] Implement `core/src/main/java/jenkins/security/serviceaccounts/ui/ProvidersManagementLink.java` (category SECURITY, URL `workload-identity-providers`): list, `addPreset`, `add`, `<id>/remove`, `<id>/refreshKeys`, `configure` per contracts/management-http.md, with the presets of research.md R9 and the limits of data-model.md `ServiceAccountsConfiguration.maxTokenLifetimeMinutes` and `ServiceAccountsConfiguration.enabled` (FR-016, FR-018)
- [X] T105 [P] [US8] Create `core/src/main/resources/jenkins/security/serviceaccounts/ui/ProvidersManagementLink/index.jelly` (providers with key status and fetch time, one-click presets, add form, limits, feature switch, provider change history from `service-accounts/provider-changes.xml`)
- [X] T106 [US8] Implement `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java` (category SECURITY, URL `service-accounts-admin`): all accounts with folder, creator, creation date, state and last use, `disable` and `delete` by `accountUid`, counters from `ServiceAccountMetrics`, and an exported `api/json` without secrets (FR-052, FR-055)
- [X] T107 [P] [US8] Create `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink/index.jelly` (account table, counters)
- [X] T108 [US8] Add this story's strings (rejection reasons for issuers, range messages) to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` and make T100 – T102 pass

**Checkpoint**: Keyless access can be set up and governed entirely from the UI.

---

## Phase 11: User Story 9 - Long release and matrix fan-out (Priority: P3)

**Goal**: Jobs of one pipeline run share one token, 256 exchanges a minute succeed, a 12-hour token survives a restart, and token checks touch no storage.

**Independent Test**: Quickstart Scenario G — 256 exchanges for one run within a minute all succeed and yield one token, another run gets its own; a 12-hour token works after a restart.

### Tests for User Story 9 (write first, must fail)

- [X] T109 [P] [US9] Write `core/src/test/java/jenkins/security/serviceaccounts/exchange/TokenReuseTableTest.java`: key composition of research.md R6 "Reuse", the 10-minute threshold, eviction of expired records, no token value held
- [X] T110 [P] [US9] Write `test/src/test/java/jenkins/security/serviceaccounts/TokenReuseTest.java`: US9 scenarios 3–4 and FR-034 — the same token for the same run and rule, a new one for a different run, attempt, repository, provider, rule or effective scope, after any rule or scope change, after disable and re-enable, and with under 10 minutes left; a PR run never receives the `main` rule's token
- [X] T111 [P] [US9] Write `test/src/test/java/jenkins/security/serviceaccounts/ExchangeLoadTest.java`: 256 concurrent exchanges for one run within a minute all succeed with one distinct token, and exchange p95 under 150 ms with warm keys (SC-007, SC-008)
- [X] T112 [P] [US9] Write `test/src/test/java/jenkins/security/serviceaccounts/TokenCheckNoIoTest.java`: a loop of token-authenticated permission checks performs no `XmlFile` read or write and works with a read-only `$JENKINS_HOME/jobs` (SC-009)
- [X] T113 [P] [US9] Extend `test/src/test/java/jenkins/security/serviceaccounts/RestartSurvivalTest.java`: a 12-hour exchanged token keeps working after a restart and is still reused for the same run when the reuse table was persisted (US9 scenario 1, SC-010)

### Implementation for User Story 9

- [X] T114 [US9] Implement `core/src/main/java/jenkins/security/serviceaccounts/exchange/TokenReuseTable.java` with its `ActiveTokenRecord` (metadata only, data-model.md "ExchangedToken"), keyed as in research.md R6, persisted lazily through the write-behind helper; loss of the table affects reuse and display only
- [X] T115 [US9] Use `TokenReuseTable` in `core/src/main/java/jenkins/security/serviceaccounts/exchange/ExchangeService.java`: on an eligible hit re-sign the identical payload (outcome `REUSED` of data-model.md `ExchangeHistoryEntry.outcome`), otherwise issue and register a new one (FR-034; depends on T114)
- [X] T116 [US9] Show the active exchanged tokens as metadata (rule, provider, repository, run, issued, expires) on `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/index.jelly` from data exposed by `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` (FR-050); make T109 – T113 pass

**Checkpoint**: The design-partner rollout shapes (long release, matrix fan-out) work.

---

## Phase 12: User Story 10 - See what a bot did (Priority: P3)

**Goal**: Build pages and the remote API name the account and, for keyless access, provider, repository, branch, workflow and run; the change history of accounts and providers is readable.

**Independent Test**: Start builds with a static and an exchanged token and read each cause on the build page and in `api/json`; change an account and read its change history and the audit log.

### Tests for User Story 10 (write first, must fail)

- [X] T117 [P] [US10] Write `test/src/test/java/jenkins/security/serviceaccounts/BuildCauseTest.java`: US10 scenarios 1–2 for remote API, build-trigger and CLI starts; `causes[]` in `api/json` per "Attribution" in contracts/token-authentication.md; provenance cannot be influenced by request parameters; hostile claim text rendered inert; the cause is never a `UserIdCause` (SC-013)
- [X] T118 [P] [US10] Write `test/src/test/java/jenkins/security/serviceaccounts/AuditAndMetricsTest.java`: every change to accounts, scopes, rules, tokens and providers produces a `ChangeRecord` and an audit log line with who, what and when and no token value (US10 scenario 3, FR-054); `SecurityListener.serviceAccountAuthenticated` is fired and `authenticated2` is not; the counters of contracts/configuration-and-extension-api.md move as specified (FR-055)

### Implementation for User Story 10

- [X] T119 [P] [US10] Create `core/src/main/resources/jenkins/security/serviceaccounts/ServiceAccountCause/description.jelly` rendering account, provider, repository, branch, workflow and run id as escaped text, and complete the exported bean of `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountCause.java`
- [X] T120 [US10] Add `GET changes/` (View) to `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountPage.java` with `core/src/main/resources/jenkins/security/serviceaccounts/ui/ServiceAccountPage/changes.jelly`
- [X] T121 [US10] Close every gap found by T118 in the mutation paths of `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountRegistry.java` and `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java` (record and log each action exactly once) and make T117 and T118 pass

**Checkpoint**: Every build started by a service account is attributable; every change is traceable.

---

## Phase 13: User Story 11 - Migrate an existing bot user (Priority: P3)

**Goal**: An administrator imports an existing user as a new service account in a chosen folder with a proposed, reviewable scope; the user and its tokens stay untouched.

**Independent Test**: Quickstart Scenario H — a user with Build and Read in a folder and Overall/Administer yields a proposal with only the item permissions; nothing exists until confirmed.

### Tests for User Story 11 (write first, must fail)

- [X] T122 [P] [US11] Write `test/src/test/java/jenkins/security/serviceaccounts/ImportFromUserTest.java`: US11 scenarios 1–2, proposal limited to catalogue permissions, nothing created before confirmation, user record and API tokens byte-identical afterwards, reminder shown, non-administrators refused

### Implementation for User Story 11

- [X] T123 [US11] Implement `core/src/main/java/jenkins/security/serviceaccounts/ui/ImportFromUser.java` reachable at `manage/service-accounts-admin/import` from `core/src/main/java/jenkins/security/serviceaccounts/ui/ServiceAccountsManagementLink.java`: derive the proposal as decided in research.md R18 and create the account only on `POST` of the reviewed form (FR-057)
- [X] T124 [US11] Create `core/src/main/resources/jenkins/security/serviceaccounts/ui/ImportFromUser/index.jelly` (user and folder selection, proposed scope pre-filled in the normal creation form, reminder to revoke the old user's tokens), add strings to `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties`, and make T122 pass

**Checkpoint**: All user stories are functional.

---

## Phase 14: Polish & Cross-Cutting Concerns

**Purpose**: Requirements that belong to no single story, and release gates

- [X] T125 [P] Write `test/src/test/java/jenkins/security/serviceaccounts/ConfigurationBindingTest.java` against the model shape in contracts/configuration-and-extension-api.md: providers, limits and declared accounts applied through the data-bound setters, out-of-catalogue permissions rejected, token values neither accepted nor exported, missing folder skipped and applied later, provider ids stable across an unchanged reload (FR-056)
- [X] T126 Add data-model.md `ServiceAccountsConfiguration.declaredAccounts` with `@Symbol`s and data-bound setters to `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccountsConfiguration.java`, applied after items are loaded with actor `configuration-as-code` (research.md R16); make T125 pass
- [X] T127 [P] Write `test/src/test/java/jenkins/security/serviceaccounts/BuildAuthorizationTest.java`: with a `QueueItemAuthenticator` that honours the triggering identity, a build started by a service-account token has no more access than that token and never impersonates a user of the same id (FR-044)
- [X] T128 Implement public `ServiceAccounts.authenticationFor(Queue.Item)` in `core/src/main/java/jenkins/security/serviceaccounts/ServiceAccounts.java` as decided in research.md R13 (scope-limited, re-validated on every check, `null` when the item was not started by a service account); make T127 pass
- [X] T129 [P] Add help files next to their views under `core/src/main/resources/jenkins/security/serviceaccounts/ui/` (scope and "no more than you have", rule conditions and globs, pull-request rules and the GitLab Branch note of research.md R10, Bearer recommended over Basic because ids change on folder rename, bearer support limits for custom security realms of research.md R7)
- [X] T130 [P] Review `core/src/main/resources/jenkins/security/serviceaccounts/Messages.properties` for unused or missing keys and check that every Jelly view under `core/src/main/resources/jenkins/security/serviceaccounts/` uses localized strings and no inline script or style
- [X] T131 Review every class under `core/src/main/java/jenkins/security/serviceaccounts/` for `@Restricted(NoExternalUse.class)` on non-API types and `@since TODO` on the public elements listed in contracts/configuration-and-extension-api.md, and confirm no existing public signature changed in the edited core files
- [X] T132 Re-run `test/src/test/java/jenkins/security/serviceaccounts/NoSecretsLeakTest.java` and `test/src/test/java/jenkins/security/serviceaccounts/ScopeEnforcementTest.java` extended to cover the pages and endpoints added after they were written (history, tester, admin pages, import, exchanged tokens under all three authorization strategies)
- [X] T133 Run the full gates from specs/001-service-accounts-keyless-access/quickstart.md "Build and automated checks": feature unit and functional tests, the existing authentication suites with no existing test file modified (SC-014), `mvn spotless:apply`, `yarn lint`
- [X] T134 Walk through Scenarios A–H of specs/001-service-accounts-keyless-access/quickstart.md on a development instance and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — blocks every user story
- **User stories (Phases 3–13)**: all depend on Foundational; further dependencies below
- **Polish (Phase 14)**: T125–T128 need only Phases 2–4; T129–T134 need every story that is to be released

### User Story Dependencies

```text
Foundational ──► US1 ──► US2 ──► US3
                  │       │  ├──► US5
                  │       │  ├──► US7
                  │       │  ├──► US8 ──► US11
                  │       │  └──► US9
                  │       └─(exchanged-token cases)─► US4
                  ├──────────────────────────────────► US4 (static-token cases)
                  ├──► US6
                  └──► US10 (static cause; exchanged cause needs US2)
```

- **US1 (P1)**: Foundational only. The MVP.
- **US2 (P1)**: needs US1 (account page, authenticators, cause). Does not need US8: providers are registered through `ServiceAccountsConfiguration` and `TestOidcIssuer` until the administrator page exists.
- **US3 (P1)**: needs US2. Until it is done, pull-request runs match no rule.
- **US4 (P1)**: static-token part needs US1; exchanged-token part needs US2 (and US3 for *Limit to* changes).
- **US5 (P2)**: needs US2.
- **US6 (P2)**: needs US1 and the `POST scope` endpoint of US4.
- **US7 (P2)**: needs US2.
- **US8 (P2)**: needs US2 (provider model and key cache).
- **US9 (P3)**: needs US2; its history outcome needs US5.
- **US10 (P3)**: needs US1; exchanged-token cases need US2; provider records need US8.
- **US11 (P3)**: needs US8 (administrator page) and US1 (creation form).

### Within Each User Story

- Test tasks first; they must fail before implementation starts
- Model classes → services → endpoints → views → strings; the last implementation task of each story makes that story's tests pass
- Tasks editing the same file (`ServiceAccountPage.java`, `ExchangeService.java`, `ServiceAccountACL.java`, `Messages.properties`, shared Jelly views) are sequential and never marked [P]

### Parallel Opportunities

- Foundational: T003–T004 together; T005–T008 together
- Every story's test tasks are [P] among themselves
- US1: T026, T030, T031, T034 in parallel; T037 and T038 in parallel once T035/T036 define the data
- US2: T048, T049, T053, T054, T059 in parallel; T063 alongside T062
- After US2: US3, US5, US7 and US8 can be staffed in parallel provided edits to `ServiceAccountPage.java`, `rule.jelly` and `Messages.properties` are merged in order
- US6 can proceed in parallel with US2/US3 once US4's `POST scope` exists
- Polish: T125, T127, T129, T130 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write test/src/test/java/jenkins/security/serviceaccounts/ServiceAccountCrudTest.java"
Task: "Write test/src/test/java/jenkins/security/serviceaccounts/NoMoreThanYouHaveTest.java"
Task: "Write test/src/test/java/jenkins/security/serviceaccounts/StaticTokenAuthTest.java"
Task: "Write test/src/test/java/jenkins/security/serviceaccounts/BearerAndBasicTest.java"
Task: "Write test/src/test/java/jenkins/security/serviceaccounts/CliAuthTest.java"
Task: "Write test/src/test/java/jenkins/security/serviceaccounts/IdentityConfusionTest.java"

# Launch the independent implementation pieces together:
Task: "Implement core/src/main/java/jenkins/security/serviceaccounts/StaticToken.java"
Task: "Implement core/src/main/java/jenkins/security/serviceaccounts/auth/UsageRecorder.java"
Task: "Add serviceAccountAuthenticated to core/src/main/java/jenkins/security/SecurityListener.java"
Task: "Implement core/src/main/java/jenkins/security/serviceaccounts/ScopeChecker.java"
```

## Parallel Example: User Story 2

```bash
# Unit tests and test support together:
Task: "Create support/TestOidcIssuer.java and support/IdentityTokens.java"
Task: "Write oidc/JwtVerifierTest.java"
Task: "Write oidc/GitHubActionsNormalizerTest.java and oidc/GitLabCiNormalizerTest.java"
Task: "Write rules/GlobPatternTest.java and rules/RuleMatcherTest.java"
Task: "Write auth/ExchangedTokenCodecTest.java"
Task: "Write exchange/RateLimiterTest.java"

# Independent building blocks together:
Task: "Implement oidc/ProviderType.java and oidc/WorkloadIdentityProvider.java"
Task: "Implement oidc/OidcMetadataClient.java"
Task: "Implement oidc/NormalizedClaims.java and the two normalizers"
Task: "Implement rules/GlobPattern.java"
Task: "Implement exchange/RateLimiter.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational — enforcement proven by `ScopeEnforcementTest` before any token exists
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart Scenario A; existing authentication suites unmodified and green
5. Not recommended to release the MVP without US4 (no disable or delete in the UI yet); US1 + US4 static-token cases is the smallest releasable set

### Incremental Delivery

1. Setup + Foundational → enforcement core ready
2. US1 → static tokens (MVP)
3. US2 → keyless exchange for branch and tag runs, pull requests refused
4. US3 → pull-request rules and *Limit to* — keyless access safe to enable
5. US4 → one-click shut-off across static and exchanged tokens — all P1 complete
6. US5, US6, US7, US8 → debugging, shared folders, mirrored repositories, administrator pages
7. US9, US10, US11 → fan-out and long releases, attribution views, migration
8. Polish → configuration as code, build authorization helper, help, release gates

### Parallel Team Strategy

1. Whole team: Setup and Foundational
2. Developer A: US1 → US4 (static part) → US6
3. Developer B (after US1's authenticators exist): US2 → US3 → US4 (exchanged part)
4. After US2: Developer A takes US8 → US11, Developer B takes US5 → US9, Developer C takes US7 → US10
5. One owner for `ServiceAccountPage.java` and `Messages.properties` merges

---

## Notes

- [P] tasks touch different files and depend on no incomplete task
- Commit after each task or logical group; no existing test file may be modified (SC-014)
- research.md items marked "Needs review" (R2 anonymous-token subclass, R3 ancestor read, R5 later-restricted items, R7 custom realms, R10 claim names, R13 run-as plugins) are implemented as decided; T043 re-checks R10's claim names against current provider documentation before fixtures are written

### Decisions taken while generating these tasks (nobody was available to confirm)

- **Tests are included**, written first per story: plan.md gates G4/G5 require them and plan.md already names the test classes.
- **Phases follow spec.md priority order** (US1, US2, US3, US4, then P2, then P3) rather than plan.md's suggested build order (US1, US4, US8+US2+US3, …). To keep that order workable: the provider model, validation and key cache are built in US2 and US8 adds only the administrator pages, hourly refresh and controller-wide list; US4 comes after US2/US3 so one phase covers static and exchanged tokens.
- **Pull-request safety is fail-closed from US2 on** (T056): pull-request detection ships with the normalizers in US2 and such runs match nothing until US3 adds explicit `pull_request` rules, so no intermediate increment can breach SC-005.
- **Rate limiting is built with the endpoint in US2** (T059), not with US9 as plan.md's build order suggests, because the endpoint is unauthenticated and its contract includes `429`; US9 keeps the reuse table and the load and no-I/O tests.
- **Change recording and counters are foundational** (T007, T008) so every mutation written in later stories records itself from the start; US10 delivers the views and the tests that prove completeness.
- **The build cause is created in US1 and gains provenance in US2** (T039, T064), as in plan.md's build order and quickstart Scenario A; US10 adds the build-page rendering and its tests.
- **Static-token revocation is in US1** (T036, FR-013); disable, enable, delete, scope editing and "revoke all" are in US4. Cross-folder grants are rejected until US6.
- **Configuration as code (FR-056) and build authorization (FR-044)** belong to no user story and are placed in Polish (T125–T128).
- `.specify/memory/constitution.md` is the unfilled template and imposes no constraints; the repository gates listed in plan.md "Constitution Check" were used instead.
- No `.specify/extensions.yml` exists, so no before/after hooks were run.

### Decisions taken while implementing these tasks (nobody was available to confirm)

- **Checklists**: `checklists/requirements.md` was complete (16/16), so implementation proceeded without a prompt. No `.specify/extensions.yml` exists, so no before/after hooks were run.
- **Extra files beyond those named in the tasks**: `Json.java` (a small strict JSON reader/writer used for tokens, key sets and the exchange endpoint, chosen over json-lib so that duplicate keys, trailing data and lenient syntax are rejected), `auth/ExchangedToken.java` (decoded form of an exchanged token), `test/.../support/ServiceAccountsFixture.java` (shared functional-test fixture), and the fragment views `tokenCreated.jelly`, `historyEntry.jelly`, `normalized.jelly`, `evaluations.jelly`.
- **View and script names**: the scope form is `editScope.jelly` and the rule form script is `rule-form.js`, because Stapler resolves a view and an adjunct with the same base name (`rule`) to the same resource. Help texts (T129) are `help-scope.jelly`, `help-tokens.jelly`, `help-rule.jelly` next to the page.
- **T056**: the temporary "pull-request runs match nothing" narrowing was superseded in the same working tree by the US3 gate (T072); only rules whose Event condition is literally `pull_request` can match such runs.
- **Rate limiting (T059)**: the per-address limit is applied before verification and the per-account limit after verification, so an unverified caller cannot exhaust a named account's budget.
- **Exchange endpoint**: non-POST requests get `405`; other `@POST` web methods fall through to Stapler's usual `404` on GET.
- **`BasicHeaderProcessor`**: a refused `jsa_` credential in a Basic header ends the request with `401` instead of falling through to anonymous (FR-016); other credentials behave as before.
- **Reuse table (T109)** is persisted at `$JENKINS_HOME/service-accounts/active-tokens.xml`; its key length-prefixes every component so no separator can collide.
- **Test seams**: `ServiceAccounts.clock` and `KeySetCache.source` are replaceable (restricted, not API) so tests can move time and serve keys without a network. Outbound proxy use (FR-036) goes through `ProxyConfiguration.newHttpClientBuilder` and is not covered by an automated test.
- **Reordering rules is treated as a widening change** (same check as adding a rule), because first-match-wins makes order decide which account a token maps to.
- **Agent/Build on the controller and agents** is granted to service-account identities so a build queued under such an identity (FR-044, T127) can get an executor; no other node permission is granted.
- **Objects that core exposes to anyone with Overall/Read** (for example the computer and user API listings) stay readable; everything guarded by a permission is refused. Tests assert on permission-guarded endpoints.
- **Inert rendering**: token-derived text (claims, repository, branch, workflow, run id) passes through `ServiceAccounts.inert`, which replaces control and Unicode format characters, both in pages and in the build cause.
- **Static tokens** are limited to 90 days (default 30); excluded items in a grant are de-duplicated.
- **Import from a user (T123)** proposes the user's effective permissions minus those implied by another proposed permission, and refuses an id that collides with an existing user.
- **T043 / research R10**: provider claim names were taken from the design documents and existing knowledge; current provider documentation was not re-fetched in this environment.
- **`@since TODO`** is used on the new public API (`SecurityListener#serviceAccountAuthenticated`), per the repository's convention; everything else is `@Restricted(NoExternalUse.class)`. No licence headers were added to new files (the repository is mixed).
- **T133**: `yarn` is not installed here, so `eslint` and `prettier` were run directly from `node_modules/.bin` on the two new scripts. No existing test file was modified.
- **T134**: Scenarios A–H were exercised through the HTTP-level functional tests (real pages, forms, endpoint and CLI against a running test instance); no interactive browser walk-through on a development instance was possible in this environment.
- **Static checks**: a provider's id is now assigned in its constructor (never `null`), which removed most SpotBugs null findings at the source; two `PATH_TRAVERSAL_IN` findings and the non-final `ServiceAccounts.DISABLED` switch are suppressed with a justification, as elsewhere in core (account names are pattern-validated, provider ids are generated).
- **Final gate results (T133)**: core builds with Checkstyle, SpotBugs and the access-modifier check clean; `spotless:check` clean for `core` and `test`; 56 feature unit tests and 81 feature functional tests pass; the existing authentication and CLI suites (`ApiTokenPropertyTest`, `BasicHeaderProcessorTest`, `BasicHeaderApiTokenAuthenticatorTest`, `ApiCrumbExclusionTest`, `jenkins.security.apitoken.**`, `hudson.cli.**`) give 392 tests, 0 failures, 1 error, 6 skipped, identical to the run made before any change (the error is `ComputerStateTest.testUiForConnected`, an HtmlUnit limitation unrelated to this feature).
