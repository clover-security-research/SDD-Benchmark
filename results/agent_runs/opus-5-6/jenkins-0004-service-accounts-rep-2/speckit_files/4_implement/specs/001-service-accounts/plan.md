# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add folder-owned service accounts to Jenkins core. An account has an explicit scope and is used with an expiring static token, or with a short-lived token obtained by exchanging a GitHub Actions or GitLab CI identity token.

The approach rests on four points:

1. **Service accounts bypass the authorization strategy.** Core's `getACL()` methods return a wrapper that decides alone for service accounts. Strategy ACLs refuse them as a second barrier ([R2](./research.md#r2-enforcing-scope-fr-040-fr-042-fr-046)).
2. **Exchanged tokens are signed and self-contained, and also checked against live state.** Every request compares the token with the current account, rule and provider held in memory, so revocation is immediate without disk access ([R7](./research.md#r7-exchanged-tokens-fr-036-fr-037-fr-042-to-fr-045)).
3. **Folders are referenced by permanent random ids**, so renames keep working and recreated folders inherit nothing ([R5](./research.md#r5-storage-and-identity)).
4. **One manager class makes every change and every authorization decision**, whether called from the UI, import or configuration as code ([R16](./research.md#r16-who-may-grant-fr-011-to-fr-015)).

## Technical Context

**Language/Version**: Java 21 (JDK 21 or 25); JavaScript and SCSS built with webpack; Jelly views

**Primary Dependencies**: Existing only: Spring Security, Stapler, XStream, `groovy-all` (JSON), JCA (signatures), `java.net.http` through `ProxyConfiguration`. No new dependency in core. Folders, Credentials, Replay and Configuration as Code remain optional plugins

**Storage**: XML files under `$JENKINS_HOME/serviceAccounts/`, plus one global configuration file and a public-key cache; signing key in `ConfidentialStore` ([data model](./data-model.md))

**Testing**: JUnit 5 and Mockito in `core`; `JenkinsRule`/`JenkinsSessionExtension` in `test`, where `cloudbees-folder`, `matrix-auth` and `credentials` are already dependencies; Vitest for JavaScript

**Target Platform**: Jenkins controller on Linux, Windows and macOS, including FIPS mode

**Project Type**: Existing multi-module Maven web application (`core`, `war`, `test`, `cli`)

**Performance Goals**: 95% of exchanges under 150 ms with keys loaded; 256 exchanges per account per minute; 4,000 authenticated calls per minute without account or user file access

**Constraints**: Tokens fit in an 8 KiB request header; no inline JavaScript (CSP); core works without the Folders plugin; behaviour for human users unchanged; code freeze 23 February 2027

**Scale/Scope**: Hundreds of accounts per controller; up to 50 grants per account; about 45 new Java classes, 2 administration pages and 5 folder pages

No item remains NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template with no principles to evaluate. These gates come from `CONTRIBUTING.md` and the pull request template instead.

| Gate | Before research | After design |
|---|---|---|
| Automated tests for all changed behaviour | Pass | Pass: test per success criterion in [quickstart](./quickstart.md) |
| New public API is `@Restricted` or has `@since TODO` | Pass | Pass: all new types are `@Restricted(NoExternalUse.class)`, except `ServiceAccountCause`, which is `@since TODO` |
| No inline JavaScript or `eval` | Pass | Pass: one webpack entry |
| New dependencies justified | Pass | Pass: none |
| New extension points have a consumer | Pass | Pass: none added |
| Existing APIs and data stay compatible | Pass | Pass: hooks delegate unchanged for other identities; one exception to watch, below |
| Checkstyle, Spotless, SpotBugs, ESLint, Prettier, Stylelint | Pass | Pass: run in the build |
| Text is localizable | Pass | Pass: `Messages.properties` and view properties |

**Compatibility to watch**: `item.getACL()` will return a wrapper, not the strategy's own object. A plugin that casts it to `SidACL` would fail. Search plugin usage before the flag is turned on.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── spec.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── exchange-api.md
│   ├── token-authentication.md
│   ├── web-ui.md
│   └── configuration-as-code.md
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/
├── ServiceAccounts.java                  # Feature flag, folder recognition
├── model/        ServiceAccount, Grant, ScopePermission, StaticToken, TrustRule,
│                 ServiceAccountUserProperty, ChangeRecord
├── store/        ServiceAccountRegistry, FolderRefs, ServiceAccountUsage,
│                 ServiceAccountItemListener
├── access/       ServiceAccountAuthentication, ServiceAccountAccess, ServiceAccountACL,
│                 ServiceAccountAddressing
├── token/        ExchangedTokenCodec, ServiceAccountTokenAuthenticator, ActiveTokens
├── oidc/         WorkloadIdentityProviderConfiguration, IdentityProvider, ProviderKeys,
│                 ProviderKeysRefresh, JwtVerifier, ClaimNormalizer (GitHub, GitLab),
│                 NormalizedClaims, ClaimPattern
├── exchange/     TokenExchangeAction, TokenExchangeCrumbExclusion, TokenExchanger,
│                 RuleEvaluator, ExchangeHistory
├── manage/       ServiceAccountManager, GrantChecker, ServiceAccountsAction,
│                 ServiceAccountsActionFactory, ServiceAccountPage, RuleTester,
│                 ServiceAccountsLink, WorkloadIdentityProvidersLink, UserImport,
│                 ServiceAccountsConfiguration, ServiceAccountsConfigurationVisibilityFilter
└── audit/        ServiceAccountCause, ServiceAccountCauseHandler, ServiceAccountMetrics,
                  ServiceAccountItemChangeLogger
core/src/main/resources/jenkins/security/serviceaccounts/    # Jelly, help, Messages.properties
core/src/test/java/jenkins/security/serviceaccounts/         # Unit tests
test/src/test/java/jenkins/security/serviceaccounts/         # Functional tests, TestIdentityProvider
src/main/js/pages/service-accounts/                          # Scope and rule editors, tester
src/main/scss/pages/_service-accounts.scss
src/test/js/service-accounts.test.js
webpack.config.js                                            # New entry
```

**Structure Decision**: One new package in `core`, divided by responsibility, following the existing `jenkins.security.*` layout. Functional tests go in the `test` module, as elsewhere in the repository. Dependencies between subpackages point towards `model` and `store`.

### Changes to existing classes

These are the security-critical part of the review. Each is a small call into the new package.

| Class | Change | Research |
|---|---|---|
| `AbstractItem`, `Job`, `View`, `Node`, `Cloud`, `IComputer`, `User`, `Jenkins` | `getACL()` returns the wrapped ACL | R2 |
| `SidACL`, `SparseACL`, `AuthorizationStrategy.Unsecured` | Refuse service accounts | R2 |
| `org.acegisecurity.Authentication` | `fromSpring`/`toSpring` keep a service-account authentication | R2 |
| `Jenkins` | Addressing scope in `getItemByFullName` and `getItem(path, context)`; reload the registry in `reload()` | R4, R5 |
| `Api`, `StaplerDispatchValidator`, `ResourceDomainRootAction` | Parent-folder barrier; pass the real path | R4 |
| `BasicHeaderProcessor` | Accept both token types; stop logging the header value | R8 |
| `BasicHeaderRealPasswordAuthenticator`, `AuthenticationProcessingFilter2`, `HttpSessionContextIntegrationFilter2` | Refuse sign-in as a service account's id | R9 |
| `User` | Impersonation, `get2`, `getUrl`, `rekey`; refuse configuration changes | R9 |
| `ApiTokenProperty` | Refuse service-account records and callers | R9 |
| `Queue.Item` | Narrow `authenticate2()` to the issued access | R10 |

## Delivery Order

Each step can be merged separately with the flag off.

1. **Foundation**: flag, model, registry, folder references, authentication, ACL hooks and parent addressing. `ScopeEnforcementTest` and `ParentFolderTest` come first, since everything else depends on them.
2. **Stories 1 and 2 (P1)**: manager and grant checks, identity separation, static tokens, disable and delete, cause, change history, folder pages.
3. **Story 3 (P1)**: providers, keys, JWT verification, normalization, rules, exchange, exchanged tokens and their revocation, provenance.
4. **Story 4 (P1)**: pull-request isolation and the build-identity narrowing. Steps 3 and 4 must be enabled together: keyless access without step 4 is unsafe.
5. **Stories 5 and 6 (P2)**: folder picker, hidden folders, multi-provider editor. The enforcement is already present from steps 1 and 3.
6. **Story 7 (P2)**: exchange history and tester.
7. **Story 8 (P2)**: load and restart tests, active tokens, metrics.
8. **Story 9 (P3)**: global list, import, configuration as code.
9. **Release**: secret-leak scan, plugin compatibility check, security review, documentation for jenkins.io, then turn the flag on.

## Decisions to Confirm at Design Review

These go beyond or interpret the specification. Implementation can proceed with them.

| # | Decision | Effect | Research |
|---|---|---|---|
| P1 | Every GitLab child pipeline counts as a pull-request run, because GitLab's token does not reveal that its parent was a merge request | Child pipelines of `main` need a `pull_request` rule, or must exchange in the parent | R14 |
| P2 | Granting also checks existing subfolders | An owner without access to a restricted subfolder cannot grant on the parent folder | R16 |
| P3 | Builds that run as the triggering identity are limited to the triggering token's access | Narrower than FR-046 requires | R10 |
| P4 | Exchanged tokens are never reused | FR-037's optional reuse is not built | R7 |
| P5 | Accounts are configured under `unclassified.serviceAccounts.folders[]` | Exact YAML shape was not specified | R17 |
| P6 | Configuration as code accepts a provider that is unreachable; the UI does not | Exception to "same validation" in FR-059, so a controller can start during an outage | [Contract](./contracts/configuration-as-code.md) |

## Main Risks

| Risk | Mitigation |
|---|---|
| A code path decides permissions without the wrapper | Two further barriers in R2; matrix test over strategies and access paths |
| A route exposes a parent folder | Barrier in R4; tests for `/parent/`, `/owner/`, views and `tree=` queries |
| A plugin caches or casts ACLs | Usage search before release; the flag is an escape hatch |
| A realm replaces the filter chain | Same limit as user API tokens; documented |
| Usage and history lost in a crash | Accepted: at most 5 minutes and 10 seconds. Revocations are never deferred |

## Complexity Tracking

No gate is violated.
