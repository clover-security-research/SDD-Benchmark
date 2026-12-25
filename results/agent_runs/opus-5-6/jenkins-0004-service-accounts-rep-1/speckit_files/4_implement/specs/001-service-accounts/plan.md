# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Folder owners create service accounts whose tokens can do only what the owner selected and could do themselves. GitHub Actions and GitLab CI jobs exchange their own ID token for a short-lived Jenkins token.

The feature is built in Jenkins core, in a new package `jenkins.security.serviceaccounts`, with small hooks in existing security classes:

- **Accounts** are stored beside each folder, not in its `config.xml` or among users, and refer to folders by permanent id.
- **Permissions** are decided by one function from in-memory state at every check. The controller's authorization strategy is never asked.
- **Exchanged tokens** are signed and self-contained, but account, rule and provider state is checked on every use, so revocation is immediate.
- **All changes** go through one service that enforces the delegation check.

## Technical Context

**Language/Version**: Java 21 (also built with 25); Jelly views; JavaScript and SCSS built with Yarn and webpack

**Primary Dependencies**: Existing only: Stapler, Spring Security Web, XStream, `java.net.http`, `java.security`, `groovy-all` 2.4.21 (JSON parsing). No new library ([R8](research.md#r8-verifying-id-tokens))

**Storage**: XML files under each folder and `$JENKINS_HOME` ([data model](data-model.md#files))

**Testing**: JUnit Jupiter, Hamcrest and Mockito in `core`; `JenkinsRule`, `JenkinsSessionExtension` and `RealJenkinsExtension` in `test`, with the `cloudbees-folder`, `matrix-auth` and `credentials` plugins already used there; Vitest for JavaScript

**Target Platform**: Jenkins controllers on Linux and Windows

**Project Type**: Web application (Maven multi-module, server-rendered)

**Performance Goals**: 256 exchanges a minute for one account, p95 under 150 ms; 4,000 authenticated calls a minute

**Constraints**: No storage write or user-configuration read per call; no change for human users; tokens fit an 8 KB header; no inline scripts

**Scale/Scope**: Thousands of accounts per controller; per account 32 grants, 50 rules, 5,000 listed live runs. The limits are planning decisions

No item is left as NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template, so there are no ratified principles to check. The gates below come from `CONTRIBUTING.md`, the pull request template and the spec.

| Gate | Before research | After design |
|---|---|---|
| Uses existing languages, frameworks and structure; no new dependency | Pass | Pass |
| Compatible: no public API removed or changed; human users unaffected (FR-062) | Pass | Pass: ACLs are not wrapped until an account exists ([R3](research.md#r3-making-permission-decisions)) |
| Secure by default: unknown state refuses | Pass | Pass: see [access decisions](contracts/access-control.md) |
| Every behaviour has an automated test; security rules also have negative tests | Pass | Pass: see *Testing* |
| New API is `@Restricted` or carries `@since TODO`; text is localizable; Checkstyle, Spotless, SpotBugs, ESLint and Stylelint pass | Pass | Pass |

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions and findings
├── data-model.md
├── quickstart.md        # Validation guide
├── contracts/
│   ├── http-api.md      # Exchange, token use, management endpoints
│   ├── access-control.md
│   ├── claims.md        # Normalization, pull-request detection, patterns
│   ├── configuration.md # Configuration as Code, properties, logs, plugin API
│   └── ui.md
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/security/serviceaccounts/
│   ├── ServiceAccounts.java                  # Feature flag, public entry point
│   ├── model/      ServiceAccount, Scope, Grant, OfferedPermission, TrustRule,
│   │               StaticToken, IdentityProvider
│   ├── store/      ServiceAccountRegistry, FolderIdentity, ServiceAccountManager,
│   │               DelegationCheck, ServiceAccountItemListener
│   ├── access/     ServiceAccountAuthentication, AccessTicket, ServiceAccountAccess,
│   │               ServiceAccountAcl, ServiceAccountPathResolver
│   ├── token/      ExchangedTokenCodec, ServiceAccountTokenFilter
│   ├── oidc/       IdTokenVerifier, ProviderKeys, ClaimNormalizer, ClaimPattern,
│   │               RuleMatcher
│   ├── exchange/   ServiceAccountExchange (root action), ExchangeCrumbExclusion,
│   │               FailureLimiter
│   ├── activity/   ExchangeHistory, IssuedRuns, TokenUsage, ChangeLog, AuditLog,
│   │               ServiceAccountMetrics
│   ├── build/      ServiceAccountCause, ServiceAccountCauseInjector, BuildAccess
│   ├── config/     ServiceAccountsConfiguration, DeclaredAccounts, monitors
│   └── ui/         FolderServiceAccountsAction, its factory, RuleTester,
│                   ServiceAccountsLink, UserImport
├── hudson/model/, hudson/security/, jenkins/model/, jenkins/security/
│                                             # Hooks listed in contracts/access-control.md
core/src/main/resources/jenkins/security/serviceaccounts/    # Views, help, messages
core/src/test/java/jenkins/security/serviceaccounts/         # Unit tests
test/src/test/java/jenkins/security/serviceaccounts/         # Integration tests
src/main/js/pages/service-accounts/                          # Editors; webpack entry
src/main/scss/pages/_service-accounts.scss
```

**Structure Decision**: Use the existing `core`, `test` and root front-end layout. One new package keeps the feature together. No module or plugin is added ([R1](research.md#r1-where-the-code-lives)).

## Design Decisions That Need Reviewer Attention

These follow from the spec but have visible effects or fill a gap. They were decided without the product owner.

1. **GitLab child and downstream pipelines cannot exchange.** GitLab describes a merge request's source branch as an ordinary branch, so a child pipeline of a merge request cannot be told from one of a push. The parent pipeline must exchange ([R11](research.md#r11-pull-request-detection)).
2. **Pipelines run as the triggering user get no item access** when started by a service account, because Pipeline remembers only a user name. Other job types get the token's access. The default (builds run as SYSTEM) is unaffected ([R9](research.md#r9-builds-started-by-service-accounts-fr-022-fr-048)).
3. **Agent/Build** for such builds is decided by the strategy as for any signed-in user, in the scheduler only. Otherwise they would never start.
4. **A bot with Item/Delete cannot delete a folder containing service accounts**, since that would delete accounts (FR-006).
5. **A folder move that makes an account's id equal to an existing user's** suspends the account until resolved.
6. **The exchange may also answer 413, 429 and 503**, which FR-041 does not mention.
7. **Static tokens start with `12`** rather than `11`, so that a revoked one is recognised and refused.

## Delivery Order

Each phase can be merged on its own behind the feature flag, which stays off until the end. Code freeze is 23 February 2027 for the weekly of 2 March 2027.

| Phase | Content | Stories |
|---|---|---|
| A. Foundations | Model, storage, folder identity, registry, access decisions, guarded ACLs, path resolver, `User` changes. Starts with the [early proofs](research.md#early-proofs) | Base for all |
| B. Static tokens and revocation | Manager, delegation check, token filter, usage, causes, build access, list, scope editor, disable, audit log | 1, 2, 5 |
| C. Keyless access | Providers and their admin page, verifier, claims, rules, exchange, limiter, history recording | 3, 4, 7, 8 |
| D. Diagnosis | History pages, rule tester, live runs | 6 |
| E. Administration | All-accounts page, Configuration as Code, metrics, monitors | 9 |
| F. Adoption | Import from user | 10 |
| G. Release | Security review, load test, documentation, flag on | All |

Static and exchanged tokens must not be released without revocation (User Story 2), so the flag must not be turned on after phase B alone unless revocation tests pass. If time runs short, F and then the overview part of E can move to a later weekly; C must not ship without its history recording.

## Testing

| Criterion | Test |
|---|---|
| SC-002 | Matrix of every offered permission × access path (remote API, build trigger, CLI over HTTP and WebSocket) × in and out of scope, under unsecured, logged-in, matrix and project-matrix strategies, with anonymous read on |
| SC-003 | Owners lacking a permission at the folder, a nested item or another folder attempt every change in [access control](contracts/access-control.md#who-may-change-what), through form, direct POST and configuration |
| SC-004, SC-008 | Each revocation with a live token and an open CLI connection, repeated after a restart |
| SC-005 | All cases in [claims](contracts/claims.md#required-test-cases), and every pull-request event on both providers |
| SC-006, SC-007 | `ServiceAccountLoadTest`; excluded from the normal run |
| SC-010 | Unique marker tokens are used throughout, then searched for in `$JENKINS_HOME`, logs and exports |
| SC-011 | Causes for remote API, CLI, folded and upstream-triggered builds |
| FR-062 | Existing authentication, ACL, user and queue suites, also with an account present so that ACLs are wrapped |

The test issuer signs with generated keys. Because issuers must use HTTPS, tests replace the package-private document fetcher; there is no property to allow HTTP. SC-001, SC-009 and SC-012 are measured with design partners, not by automated tests.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-007 | [Data model](data-model.md#serviceaccount), [R2](research.md#r2-storage-and-folder-identity), [R5](research.md#r5-the-user-record-of-a-service-account), [R13](research.md#r13-delegation-check-fr-011-to-fr-013) |
| FR-008 to FR-013 | [Scope](data-model.md#scope-and-grant), [R13](research.md#r13-delegation-check-fr-011-to-fr-013), [UI](contracts/ui.md#editors) |
| FR-014 to FR-022 | [Access control](contracts/access-control.md), [R3](research.md#r3-making-permission-decisions), [R4](research.md#r4-reaching-items-below-hidden-parents-fr-015), [R9](research.md#r9-builds-started-by-service-accounts-fr-022-fr-048) |
| FR-023 to FR-025 | [Static token](data-model.md#statictoken), [R6](research.md#r6-token-formats), [R14](research.md#r14-history-usage-and-flood-control) |
| FR-026 to FR-029 | [Provider](data-model.md#identityprovider), [R8](research.md#r8-verifying-id-tokens) |
| FR-030 to FR-038 | [Claims](contracts/claims.md), [Trust rule](data-model.md#trustrule), [UI](contracts/ui.md#editors) |
| FR-039 to FR-047 | [HTTP API](contracts/http-api.md), [R6](research.md#r6-token-formats), [R7](research.md#r7-checking-a-token), [R14](research.md#r14-history-usage-and-flood-control) |
| FR-048, FR-049 | [Cause](data-model.md#serviceaccountcause), [Log](contracts/configuration.md#log-and-events) |
| FR-050 to FR-056 | [History](data-model.md#exchangehistoryentry), [UI](contracts/ui.md), [HTTP API](contracts/http-api.md#management-endpoints) |
| FR-057 to FR-062 | [Configuration](contracts/configuration.md), [UI](contracts/ui.md#elsewhere), [R15](research.md#r15-configuration-as-code), [R16](research.md#r16-metrics-and-audit-log) |

## Complexity Tracking

There are no constitution violations. The costliest choice is listed for reviewers.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Hooks in about 20 core classes | Limits must hold on every path, and existing code assumes that a name identifies a user's full access | A plugin or a custom authorization strategy cannot limit strategy-granted access, hide parent folders or stop self-administration |
