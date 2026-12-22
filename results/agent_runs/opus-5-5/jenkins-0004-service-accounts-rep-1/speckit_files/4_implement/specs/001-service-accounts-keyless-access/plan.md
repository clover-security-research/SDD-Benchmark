# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add first-class, folder-owned **service accounts** to Jenkins core, with least-privilege **scopes**
(ordered grants of item permissions on folders), **static tokens** (hashed, ≤ 90 days), and **keyless
access** from GitHub Actions and GitLab CI through an **OIDC ID-token exchange** that returns a
short-lived, HMAC-protected Jenkins token.

Technical approach (details and alternatives in [research.md](./research.md)):

- New core package `jenkins.security.serviceaccounts` (all `@Restricted(NoExternalUse.class)` except
  the build cause). Account definitions are stored **inside the owning folder's directory**
  (`<folder>/service-accounts/<name>/config.xml`), so renames/moves carry them along, and loaded into an
  in-memory `ServiceAccountRegistry` that is the only thing consulted on the request hot path
  (SC-010: zero config-file I/O per API call).
- Authentication: a `BasicHeaderAuthenticator` (HTTP Basic, user name = account id) and a new
  `ServiceAccountBearerTokenFilter` placed right after `BasicHeaderProcessor` in
  `SecurityRealm.createFilterImpl` (`Authorization: Bearer`). Both produce a
  `ServiceAccountAuthentication` (no authorities) and never touch the HTTP session.
- Authorization: core `getACL()` implementations (`Jenkins`, `AbstractItem`, `Job`, `View`, `Node`,
  `Cloud`, `IComputer`, `User`) wrap the strategy's ACL with `ServiceAccountACL.decorate(...)`. For a
  `ServiceAccountAuthentication` the decorated ACL answers from the account's current scope only — the
  authorization strategy is never consulted (FR-033).
- Static tokens reuse `jenkins.security.apitoken.ApiTokenStore` (same value format and SHA-256 hashing as
  user API tokens, FR-010) with mandatory expiry; usage statistics are kept in memory and flushed
  asynchronously to a non-configuration stats file.
- Keyless: administrator-managed `WorkloadIdentityConfiguration` (GlobalConfiguration, Security category)
  holds OIDC providers (GitHub Actions / GitLab CI types with presets) and the controller maximum
  lifetime. JWKS are fetched through `ProxyConfiguration.newHttpClient()`, refreshed hourly by an
  `AsyncPeriodicWork`, refreshed on unknown `kid` at most once a minute. ID tokens are verified with
  JDK `java.security.Signature` (RS/PS/ES family only) and `json-lib` — **no new third-party
  dependency in core**. The exchange endpoint is an `UnprotectedRootAction` (`/serviceAccountExchange/`)
  with a `CrumbExclusion`; it evaluates per-provider-normalized claims against the account's ordered
  trust rules (pull-request events only match explicit `pull_request` rules) and mints a
  self-contained token (`jsax_…`) MACed with an `HMACConfidentialKey`, re-validated on every request
  against in-memory state (account uuid, enabled/disabled-at, rule existence and conditions, current
  scope ∩ recorded scope ∩ current *Limit to*), valid across restarts. Reuse for matrix fan-out is
  keyed on the full token context (FR-029).
- UI: Jelly views + a small webpack entry (`src/main/js/pages/service-accounts/`) for the folder
  **Service accounts** tab (via `TransientActionFactory`), account pages (scope editor, rules, static
  tokens, exchange history, rule tester), and **Manage Jenkins » Service Accounts** (`ManagementLink`,
  list, counters, *Import from user*).
- Backing `hudson.model.User` record per account (id = account id) carrying a hidden
  `ServiceAccountUserProperty`, so `User.current()`, `UserIdCause` and "run as triggering user"
  integrations work; that record refuses passwords, legacy API tokens, configuration and realm
  resolution, and `User.impersonate2()` returns the account's current-scope authentication (FR-034).
- Builds get `ServiceAccountCause` (extends `Cause.UserIdCause`) with account, provider, repository,
  branch, workflow and run id.
- Configuration-as-code via `@DataBoundSetter`/`@Symbol` on `WorkloadIdentityConfiguration` and a
  UI-less `ServiceAccountsConfiguration` holding declarative account definitions that are reconciled
  into folders when they exist.
- Shipped behind the system property `jenkins.security.serviceaccounts.ServiceAccounts.enabled`
  (default `false` during development milestones, flipped to `true` in the release targeted for
  2 March 2027).

## Technical Context

**Language/Version**: Java 21 (controller supports Java 21 and 25, see `war/src/main/java/executable/Main.java`); Jelly/Groovy views; JavaScript (ES modules, webpack) + SCSS for the UI.

**Primary Dependencies**: Jenkins core (Stapler, Jelly, XStream2, Spring Security 6 filters, `ApiTokenStore`, `HMACConfidentialKey`, `ConfidentialStore`, `ProxyConfiguration`, `json-lib`, `ExtensionList`/`@Extension`), JDK crypto (`java.security.Signature`, `KeyFactory`, `java.net.http.HttpClient`). Optional at runtime: CloudBees Folders plugin (folders), Credentials plugin (Credentials/View), Configuration-as-Code plugin (YAML). No new third-party library.

**Storage**: Files under `JENKINS_HOME` via `XmlFile`: `<folder rootDir>/service-accounts/<name>/{config.xml,changes.xml,exchange-history.xml,token-stats.xml}`; `jenkins.security.serviceaccounts.oidc.WorkloadIdentityConfiguration.xml`; `jenkins.security.serviceaccounts.ServiceAccountsConfiguration.xml`; `workload-identity/jwks/<provider-id>.json` (last good public keys); HMAC key in `secrets/` (ConfidentialStore). Hot path uses in-memory state only.

**Testing**: JUnit 5 + Mockito + Hamcrest in `core/src/test/java` (pure logic: claim normalization, glob/rule matching, JWS/JWKS verification with generated keys, token codec, scope math); `jenkins-test-harness` (`@WithJenkins`/`JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy`, `cloudbees-folder` test dependency, `JenkinsRule.WebClient`, CLI tests) in `test/src/test/java`; vitest for JS (`yarn test`); spotless/eslint/prettier/stylelint.

**Target Platform**: Jenkins controller (Linux/Windows/macOS JVM), weekly release line 2.59x+.

**Project Type**: Server-side web application / Java library (Jenkins core, multi-module Maven: `core`, `war`, `test`, `cli`, `websocket`).

**Performance Goals**: p95 exchange < 150 ms with cached keys (SC-007); 256 exchanges/min for one account and run all succeed (SC-008); token check with zero config-file I/O at 4,000 API calls/min (SC-010).

**Constraints**: no session/crumb for exchange; exchanged tokens valid across restart; disable/narrow/revoke effective on the next request; no global permissions for service accounts except Overall/Read; ID-token signatures never stored; outbound HTTPS through configured proxy; backward compatibility for existing users, API tokens, authorization strategies and plugins; FIPS-140 mode compatible (RSA/EC + HMAC-SHA256 only).

**Scale/Scope**: up to ~10k service accounts and ~50k static tokens per controller; ≤ 200 history entries per account; ~10 providers; ~45 new Java classes, ~25 Jelly views, 1 JS entry, ~8 targeted core touch points.

No `NEEDS CLARIFICATION` items remain; all open points are resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles). In its place
the gates below are derived from this repository's own rules (`CONTRIBUTING.md`, core conventions,
Jenkins security-review practice):

| # | Gate | Pre-design | Post-design |
|---|------|-----------|-------------|
| G-1 | Use existing languages/frameworks/structure: Java in `core`, Jelly views in `core/src/main/resources`, JS in `src/main/js` via webpack, tests in `core/src/test` and `test/src/test` | PASS | PASS — see Project Structure |
| G-2 | No new third-party dependency in `core` without strong justification (core classpath is shared with all plugins) | PASS | PASS — JWS/JWKS verification with JDK crypto + `json-lib` (research R-4) |
| G-3 | Internal APIs are `@Restricted(NoExternalUse.class)`; public API additions carry `@since TODO` | PASS | PASS — only `ServiceAccountCause` and `ServiceAccountAuthentication#getAccountId()` are public |
| G-4 | Backward compatibility: existing users, API tokens, authorization strategies, plugins, on-disk formats unchanged | PASS | PASS — new data in new files; ACL decoration is a no-op for non-service-account authentications |
| G-5 | Security: authentication/authorization changes fail closed, are covered by tests, and are reviewed by the security team | PASS | PASS — fail-closed decorated ACL, explicit hardening list in research R-12, security tests in quickstart |
| G-6 | Tests accompany every change (unit for logic, `JenkinsRule` for integration), spotless/eslint clean | PASS | PASS — test layout below |
| G-7 | i18n: user-visible strings in `Messages.properties` / Jelly `${%…}` | PASS | PASS |
| G-8 | Feature can be shipped dark (system property) during milestones | PASS | PASS — `ServiceAccounts.enabled` |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── token-exchange-api.md
│   ├── token-authentication.md
│   ├── web-endpoints.md
│   ├── configuration-as-code.md
│   └── claims-and-rule-matching.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/
├── ServiceAccounts.java                    # feature flag, permission list (FR-004), constants
├── ServiceAccount.java                     # account model (Saveable, Stapler object for account pages)
├── Grant.java  Scope.java                  # scope model + intersection/implication math
├── ScopeValidator.java                     # FR-003/004/008 "can't give more than you have"
├── ServiceAccountRegistry.java             # in-memory index, load/save, folder listener glue
├── ServiceAccountItemListener.java         # ItemListener: onLoaded/onLocationChanged/onDeleted
├── ServiceAccountsAction.java              # folder tab (Action) + TransientActionFactory
├── ServiceAccountsManagementLink.java      # Manage Jenkins » Service Accounts (+ counters, import)
├── ServiceAccountImporter.java             # FR-040
├── ServiceAccountUserProperty.java         # hidden marker on backing User record
├── ServiceAccountAuthentication.java       # Spring Authentication (public getter only)
├── ServiceAccountACL.java                  # decorate(ACL, target) — FR-033
├── ServiceAccountCause.java                # public: Cause.UserIdCause subclass — FR-034
├── ServiceAccountAudit.java                # change history + controller log — FR-041
├── ServiceAccountMetrics.java              # LongAdder counters — FR-042
├── ServiceAccountsConfiguration.java       # CasC holder for declared accounts — FR-039
├── auth/
│   ├── ServiceAccountBasicHeaderAuthenticator.java
│   ├── ServiceAccountBearerTokenFilter.java
│   └── ServiceAccountTokenAuthenticator.java   # shared static/exchanged validation
├── token/
│   ├── StaticTokens.java                   # ApiTokenStore wrapper, expiry ≤ 90 d, stats
│   ├── StaticTokenStats.java
│   ├── ExchangedToken.java                 # payload model
│   ├── ExchangedTokenCodec.java            # jsax_ format, HMACConfidentialKey
│   └── ExchangedTokenCache.java            # reuse per token context — FR-029
├── oidc/
│   ├── WorkloadIdentityConfiguration.java  # GlobalConfiguration: providers, max lifetime
│   ├── WorkloadIdentityProvider.java       # Describable; GitHubActionsProvider, GitLabProvider
│   ├── ProviderType.java  ClaimNormalizer.java  NormalizedClaims.java
│   ├── JwksCache.java  JwksFetcher.java  JwksRefreshWork.java (AsyncPeriodicWork)
│   ├── JsonWebKeys.java                    # JWK → PublicKey (RSA, EC)
│   └── IdTokenVerifier.java                # FR-026
├── rules/
│   ├── TrustRule.java  RuleCondition.java  Glob.java
│   └── RuleEvaluator.java                  # ordered first-match + per-rule reasons — FR-022/027
└── exchange/
    ├── TokenExchangeAction.java            # UnprotectedRootAction /serviceAccountExchange/
    ├── TokenExchangeCrumbExclusion.java
    ├── TokenExchangeService.java           # verify → match → mint/reuse → history
    ├── ExchangeHistory.java  ExchangeHistoryEntry.java
    └── RuleTester.java                     # FR-036

core/src/main/java/ (existing files touched)
├── jenkins/model/Jenkins.java              # getACL() → ServiceAccountACL.decorate
├── hudson/model/{AbstractItem,Job,View,Node,User}.java, hudson/slaves/Cloud.java, jenkins/model/IComputer.java
├── hudson/model/User.java                  # impersonate2()/getUserDetailsForImpersonation2() for SA records
├── hudson/model/Cause.java                 # UserIdCause description for SA backing users
├── hudson/security/SecurityRealm.java      # add ServiceAccountBearerTokenFilter after BasicHeaderProcessor
├── hudson/security/HudsonPrivateSecurityRealm.java  # refuse SA ids on sign-up / user creation
├── jenkins/security/BasicApiTokenHelper.java        # legacy/user API tokens refused for SA records
├── jenkins/security/ApiCrumbExclusion.java          # exclude ServiceAccountAuthentication requests
└── jenkins/model/ParameterizedJobMixIn.java         # getBuildCause → ServiceAccountCause

core/src/main/resources/jenkins/security/serviceaccounts/
├── Messages.properties
├── ServiceAccountsAction/{index,new}.jelly
├── ServiceAccount/{index,configure,rules,tokens,history,tester,disable,delete}.jelly
├── ServiceAccountsManagementLink/{index,import}.jelly
└── oidc/WorkloadIdentityConfiguration/config.jelly, oidc/*Provider/config.jelly

src/main/js/pages/service-accounts/         # scope editor, folder picker, copy-once token dialog, tester
├── index.js  scope-editor.js  token-dialog.js  rule-tester.js  index.scss
webpack.config.js                           # new entry "pages/service-accounts"

core/src/test/java/jenkins/security/serviceaccounts/   # unit tests (no Jenkins instance)
test/src/test/java/jenkins/security/serviceaccounts/   # JenkinsRule integration/security tests
src/test/js/ (or colocated *.test.js)                  # vitest for UI helpers
```

**Structure Decision**: The feature lives in Jenkins core (it changes authentication, authorization and
user records, which plugins cannot do safely), in one new package `jenkins.security.serviceaccounts`
with five sub-packages, following the existing `jenkins.security.*` layout (e.g. `jenkins.security.apitoken`).
UI uses the existing Jelly + webpack setup; integration tests go into the `test` module, which already
depends on `cloudbees-folder`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
