# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add folder-owned, non-human **service accounts** to Jenkins core, with static tokens and short-lived **exchanged tokens** obtained by presenting a GitHub Actions or GitLab CI identity token to `POST /service-accounts/exchange`, governed by per-account **trust rules**.

Technical approach (details and alternatives in [research.md](./research.md)):

- A new core package `jenkins.security.serviceaccounts` holds the model, an in-memory registry, the token formats, the identity-token verifier, the exchange endpoint, and the Jelly UI. Account data is stored inside the owning folder's directory; controller settings are a `GlobalConfiguration`.
- A service account authenticates as its own `Authentication` type with no authorities. **What it may do is decided by core, not by the authorization strategy**: the eight places where core hands out an ACL wrap it, the wrapper answers for service accounts from the registry (scope, grant exclusions, token scope), and everything the wrapper cannot see fails closed (`ACL` final methods, `SidACL`, a top-level path allow-list in `Jenkins.getTarget()`).
- Tokens are checked against the account's current state on every permission check, entirely in memory. Exchanged tokens are self-contained and HMAC-signed, so they survive restarts; revocation is by persisted epochs and rule revisions.
- "A grant never reaches items the granting user could not act on" (FR-011) is implemented as exclusions computed when the grant is saved.
- Identity tokens are verified with JDK cryptography only (no new dependency), against provider keys fetched through the controller's proxy configuration and refreshed hourly.

## Technical Context

**Language/Version**: Java at the level already configured by this repository's parent POM (no change); Jelly for views; a small amount of plain JavaScript as view adjuncts

**Primary Dependencies**: Existing core dependencies only — Stapler (web methods, exported beans, Jelly), Spring Security (authentication objects, filter chain), XStream via `XmlFile`, `net.sf.json`, `java.net.http` via `ProxyConfiguration`, JDK `java.security` for signature verification, `HMACConfidentialKey`. **No new third-party dependency.**

**Storage**: XML files through `XmlFile` — per account under `<folder root dir>/service-accounts/<name>/`; controller settings and provider key cache under `$JENKINS_HOME`; signing key in the confidential store (see [data-model.md](./data-model.md))

**Testing**: JUnit 5; unit tests in `core/src/test/java`; integration tests in `test/src/test/java` with the Jenkins test harness (`@WithJenkins`, `MockFolder`, `MockAuthorizationStrategy`, `JenkinsSessionExtension`, CLI and web clients); JMH benchmark alongside the existing ones in the `test` module

**Target Platform**: Jenkins controller (`war`), any supported servlet container/OS; pipelines on GitHub Actions and GitLab CI as clients

**Project Type**: Feature inside an existing multi-module Maven web application (Jenkins core)

**Performance Goals**: exchange p95 < 150 ms with keys held (FR-060); 256 exchanges for one account within a minute all succeed (FR-062); ≥ 4,000 service-account calls per minute with no persistent-storage access for token checking (FR-061)

**Constraints**: behaviour for human users unchanged (FR-059); enforcement independent of the installed authorization strategy and security realm; no token or identity token in any log or file in usable form; revocation effective on the next request; core has no folder type, no metrics API and no configuration-as-code code — integrate only through existing extension points

**Scale/Scope**: thousands of accounts per controller, tens of rules and grants per account, 200 history entries per account, token lifetimes 15 min – 24 h; about 35 new classes, 8 small edits to existing core classes, ~10 Jelly views, 62 functional requirements across 10 user stories

No item remains marked NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so **no ratified principle exists and there is no constitutional gate to fail**. It was left untouched (filling it is the job of `/speckit-constitution`). In its place, the repository's own conventions (CONTRIBUTING.md and existing code) were used as gates:

| Gate (from repository conventions) | Initial | After design |
|---|---|---|
| Use the existing languages, modules and frameworks; no new module | PASS | PASS — everything in `core` and `test` |
| No new dependencies in core without need | PASS | PASS — R9 chose a JDK-only verifier |
| Backward compatibility for users and plugins (no signature changes to public API; internals `@Restricted`) | PASS | PASS — edits to existing classes add behaviour only for the new authentication type; new public surface is limited to `ServiceAccountCause`, `ServiceAccount#authentication()`, metrics getters (marked Beta) |
| Security-sensitive changes come with tests | PASS | PASS — R18 and the suite list in quickstart.md |
| Formatting and lint (`mvn spotless:apply`, `yarn lint`), localisable strings in `Messages.properties`, no inline scripts | PASS | PASS — R19 |
| Web methods that change state are POST and crumb-protected, except a documented exclusion | PASS | PASS — only `/service-accounts/exchange` is excluded (FR-028) |

No violations; the Complexity Tracking table is empty. Three decisions extend the specification slightly and are flagged for review in research.md (R3 ×2, R17).

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── exchange-endpoint.md
│   ├── token-authentication.md
│   ├── management-api.md
│   └── configuration-as-code.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/        # NEW package
├── ServiceAccount.java, Grant.java, GrantEntry.java, ScopeEntry.java, Scope.java
├── StaticToken.java, TrustRule.java, ChangeRecord.java
├── ServiceAccounts.java                 # helpers: isFolder, offered permissions, id handling
├── ServiceAccountRegistry.java          # in-memory snapshots, indexes, load/reload
├── ServiceAccountStore.java             # XmlFile persistence per account, write-behind savers
├── ServiceAccountManager.java           # the single validated mutation path (R14)
├── ServiceAccountItemListener.java      # rename / move / delete / deferred declarations
├── ServiceAccountAuthentication.java    # Authentication type
├── ServiceAccountACL.java               # ACL wrapper + decisions (R3)
├── ServiceAccountBasicHeaderAuthenticator.java, ServiceAccountTokenAuthenticator.java
├── StaticTokenCodec.java, ExchangedTokenCodec.java, ExchangedTokenClaims.java
├── TokenUsageStats.java                 # periodic flush
├── IdentityProvider.java, ProviderType.java, WorkloadIdentityConfiguration.java
├── ProviderKeyCache.java, ProviderMetadataFetcher.java, ProviderKeyRefreshWork.java
├── IdentityTokenVerifier.java, JsonWebKeys.java, VerifiedIdentityToken.java
├── ClaimNormalizer.java, GitHubActionsNormalizer.java, GitLabCiNormalizer.java, NormalizedClaims.java
├── ValuePattern.java, RuleMatcher.java, RuleMatchResult.java
├── TokenExchangeService.java            # verify → match → mint/reuse → history
├── ExchangeRootAction.java, ExchangeCrumbExclusion.java, FailureThrottle.java
├── ExchangeHistory.java, ExchangeHistoryEntry.java
├── ServiceAccountCause.java, ServiceAccountQueueDecisionHandler.java
├── ServiceAccountMetrics.java
├── ServiceAccountsFolderAction.java, ServiceAccountsFolderActionFactory.java   # folder tab
├── ServiceAccountPage.java              # account/{name}/ model object
├── WorkloadIdentityProvidersLink.java, ServiceAccountsOverviewLink.java        # Manage Jenkins
└── UserImportHelper.java

core/src/main/resources/jenkins/security/serviceaccounts/   # NEW
├── Messages.properties
├── ServiceAccountsFolderAction/{index,newAccount}.jelly (+ .properties, help-*.html)
├── ServiceAccountPage/{index,configure,history,tester}.jelly, resources.js
├── WorkloadIdentityProvidersLink/index.jelly, IdentityProvider/config.jelly
├── ServiceAccountsOverviewLink/{index,import}.jelly
└── ServiceAccountCause/description.jelly

Existing core files edited (small, behaviour only for service accounts):
core/src/main/java/hudson/security/ACL.java                      # final methods fail closed
core/src/main/java/hudson/security/SidACL.java                   # deny service-account authentications
core/src/main/java/jenkins/model/Jenkins.java                    # wrap getACL(); path allow-list in getTarget()
core/src/main/java/hudson/model/{AbstractItem,Job,View,Node,User}.java, hudson/slaves/Cloud.java,
core/src/main/java/jenkins/model/IComputer.java                  # wrap getACL()
core/src/main/java/hudson/model/User.java                        # not-a-user guards (R5)
core/src/main/java/jenkins/security/{BasicHeaderProcessor,BasicApiTokenHelper}.java   # Bearer + id guards
core/src/main/java/hudson/security/HttpSessionContextIntegrationFilter2.java           # no session under an account id
core/src/main/java/hudson/model/Cause.java, jenkins/model/ParameterizedJobMixIn.java,
core/src/main/java/hudson/cli/BuildCommand.java                  # attribution (R15)

core/src/test/java/jenkins/security/serviceaccounts/         # NEW unit tests
test/src/test/java/jenkins/security/serviceaccounts/         # NEW integration tests (list in quickstart.md)
test/src/test/resources/jenkins/security/serviceaccounts/    # NEW fixture claims for both providers
```

**Structure Decision**: The feature is added to the existing `core` module in one new package, following how core security features are organised today (`jenkins.security.apitoken`, `jenkins.security.csrf`, …), with views and messages in the mirrored resources directory and tests split between `core` (pure unit) and `test` (harness-based), as the repository already does. No new Maven module, no front-end bundle changes.

## Design Overview

### Request path for a token-authenticated call

1. `BasicHeaderProcessor` sees `Authorization: Bearer jsas_…|jsat_…` or Basic with an account id and asks `ServiceAccountTokenAuthenticator`.
2. The authenticator decodes the token, checks it against `ServiceAccountRegistry` (in memory), fires `SecurityListener`, bumps in-memory usage counters and returns a `ServiceAccountAuthentication`; the request continues under `ACL.as2(auth)`; no session.
3. `Jenkins.getTarget()` applies the top-level path allow-list.
4. Every permission check reaches `ServiceAccountACL` (through a wrapped ACL or the fail-closed guard), which re-validates the credential and evaluates scope ∩ token scope minus exclusions.

### Exchange path

`ExchangeRootAction.doExchange` → size/shape checks → `IdentityTokenVerifier` (issuer, signature with cached keys, validity, audience) → `ClaimNormalizer` → account lookup and `RuleMatcher` (first match; pull-request rule) → reuse cache or `ExchangedTokenCodec.mint` + synchronous metadata write → history (write-behind) → JSON response. Failures go through `FailureThrottle`; unknown account, disabled account and no match return the same response.

### Management path

Jelly forms and remote-API POSTs → `ServiceAccountsFolderAction` / `ServiceAccountPage` / management links → `ServiceAccountManager` (actor must be human; permission, validation, grant diff, exclusions, *Limit to* subset) → `ServiceAccountStore` → registry snapshot swap → change history + `INFO` log.

### Requirement coverage

| Requirements | Where |
|---|---|
| FR-001 – FR-006, FR-012, FR-013 | `ServiceAccountManager`, `ServiceAccounts`, `User`/`BasicApiTokenHelper`/session-filter guards (R5, R14) |
| FR-007 – FR-011 | `Scope`, `Grant`, `GrantEntry`, exclusion walk in the manager, folder tab (R3, R14) |
| FR-014, FR-057 | one manager for UI, remote API, import, declarations (R14, R17) |
| FR-015 | folder-local storage + `ServiceAccountItemListener` (R13) |
| FR-016 – FR-018 | `StaticToken`, `StaticTokenCodec`, `TokenUsageStats` (R7) |
| FR-019, FR-020 | `WorkloadIdentityConfiguration`, `ProviderKeyCache`, `ProviderMetadataFetcher`, refresh work (R9, R17) |
| FR-021 – FR-027 | `TrustRule`, `ValuePattern`, `RuleMatcher`, normalisers, rule editor view (R10) |
| FR-028 – FR-035, FR-060, FR-062 | `ExchangeRootAction`, `TokenExchangeService`, `FailureThrottle`, reuse cache (R8, R11) |
| FR-036 – FR-041 | `ExchangeHistory`, re-test and tester endpoints, read-only views (R12) |
| FR-042 – FR-049, FR-061 | authenticators, `ServiceAccountACL`, `ExchangedTokenCodec`, epochs, registry (R3, R4, R6, R8) |
| FR-050 – FR-054 | `ServiceAccountCause`, queue decision handler, `ChangeRecord`, `ServiceAccountMetrics` (R15, R16) |
| FR-055, FR-056, FR-058 | management links, `UserImportHelper`; nothing registered by default (R17) |
| FR-059 | wrapper delegates unchanged for all other authentications; `HumanRegressionTest` |

### Suggested delivery order (input for `/speckit-tasks`)

1. Foundation: model, store, registry, manager, authentication type, ACL wrapper and fail-closed guards, not-a-user guards — with the strategy-independence and human-regression tests.
2. Story 1 (accounts, scope, static tokens, folder tab) and Story 4 for static tokens.
3. Providers and verifier (Story 10 part), exchange endpoint, rules, exchanged tokens (Stories 2, 3), remaining Story 4.
4. Cross-folder grants and lifecycle (Story 5), multi-provider rules (Story 6).
5. History, re-test, tester (Story 7); attribution and audit (Story 8).
6. Restart/scale hardening (Story 9); overview, import, configuration-as-code model, metrics (Story 10).

## Post-Design Constitution Re-check

Re-evaluated after Phase 1: unchanged — no ratified principles; all repository-convention gates still pass; no new dependency, module or public-API break was introduced by the design.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
