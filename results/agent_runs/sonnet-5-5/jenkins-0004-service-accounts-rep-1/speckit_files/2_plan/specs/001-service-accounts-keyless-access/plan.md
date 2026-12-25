# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

## Summary

Add folder-owned **service accounts** with scoped static tokens, and a token **exchange** endpoint that turns a GitHub Actions / GitLab CI OIDC identity token into a short-lived, self-describing, HMAC-signed Jenkins token. Both token kinds authenticate through the existing `BasicHeaderAuthenticator` extension point (the same path API tokens use), and authorization is a dedicated `ACL` that evaluates only the token's scope intersected with the account's *current* in-memory scope. Implemented inside Jenkins core (`core/`, package `jenkins.security.serviceaccount`), following the `ApiTokenProperty` / `ApiTokenStore` / `ApiTokenStats` patterns, with tests in `test/` (JenkinsRule) and `core/` (unit). Details of each decision are in [research.md](research.md).

## Technical Context

**Language/Version**: Java 17 (repo baseline; Jakarta Servlet, Spring Security 6 `Authentication`), Jelly views, vanilla JS/SCSS under `src/main/js` and `src/main/scss` only if needed.

**Primary Dependencies**: Existing core only: Stapler (`@RequirePOST`, `@Restricted`, `Action`), `HMACConfidentialKey`/`ConfidentialStore`, `ApiTokenStore` hashing helpers, `net.sf.json`/Jackson already on core classpath, JDK `java.security.Signature` + `java.net.http`/`ProxyConfiguration` for JWKS and discovery, `SecurityListener`, `ItemListener`, `Cause`, `Jenkins.MANAGE`/`ADMINISTER`, `GlobalConfiguration`. No new third-party dependency (RS*/ES*/PS* verified with JDK; JWT parsing is ~150 lines). JCasC support through `@DataBoundSetter`/`Describable` on `GlobalConfiguration` and a documented `ItemListener`-free per-folder loader hook (see research R9).

**Storage**: XML via `XmlFile` — providers + settings in `$JENKINS_HOME/jenkins.security.serviceaccount.WorkloadIdentityProviders.xml`; per-account `config.xml` + `tokens.xml` + `history.xml` under `$JENKINS_HOME/service-accounts/<folder-fullName-encoded>/<name>/`. Exchanged tokens are stateless (HMAC); the "current token" map is memory only.

**Testing**: JUnit 5 + `JenkinsRule` (`test/src/test/java/jenkins/security/serviceaccount/`), plain unit tests in `core/src/test/java/...` for JWT verification, claim normalization, rule matching, glob, token codec. Local JWKS served by a test `HttpServer`; tokens signed with generated RSA/EC keys. Run: `mvn -pl core,test -Dtest='jenkins.security.serviceaccount.*Test' test`; style `mvn -pl core spotless:check` / `checkstyle` as the repo already configures.

**Target Platform**: Jenkins controller (Linux/any JVM), Jetty/WAR.

**Project Type**: Multi-module Maven web application (core + war + test + cli), Jelly UI.

**Performance Goals**: 95% of exchanges <150 ms with warm keys; 256 exchanges/account/minute; token authentication at 4,000 req/min with zero config writes.

**Constraints**: No per-request disk reads or config writes (HMAC verification + in-memory revocation snapshot); usage statistics are batched/in-memory with debounced save (as `ApiTokenStats`); no ACL consultation of the global `AuthorizationStrategy` for service-account principals; exchange endpoint must be crumb-exempt and session-less; no persistence of the raw identity token anywhere except the capped history.

**Scale/Scope**: Hundreds of folders, thousands of accounts, ≤200 history entries/account, ≤ a few dozen providers.

**Folder dependency (NEEDS CLARIFICATION → resolved)**: Core has no `Folder` class (it ships in `cloudbees-folder`). Resolved in R1: an *owner* is any non-root `ItemGroup` that is an `AbstractItem` (so it works with Folder, Organization Folder, etc.) — no plugin dependency; the UI tab is contributed with a `TransientActionFactory<ItemGroup>`.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles, no gates). Therefore no formal gates can fail. The plan voluntarily applies the repository's own conventions as de-facto gates:

| Gate (repo convention) | Status |
|---|---|
| Follow existing extension points; no core behavior change for users without the feature | Pass (new extension implementations only; ACL swap applies solely to service-account principals) |
| Security-sensitive code: `@Restricted(NoExternalUse)`, `@RequirePOST`, permission checks, crumb exemptions justified | Pass (exchange endpoint is the only crumb-exempt route; see contracts) |
| Tests accompany code (JenkinsRule + unit) | Pass (see quickstart) |
| Localization via `Messages.properties` / Jelly `i18n`; no hard-coded UI strings | Pass |
| Feature-flagged until 2 Mar 2027 (spec assumption) | Pass: system property `jenkins.security.serviceaccount.ServiceAccounts.ENABLED` (default `true` after release; flipped in code) |

Post-design re-check (after Phase 1): still Pass; no Complexity Tracking entries needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── exchange-endpoint.md
│   ├── token-formats.md
│   ├── ui-and-rest-actions.md
│   └── configuration-as-code.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccount/
├── ServiceAccount.java                 # model: id, scope, rules, disabled, tokens
├── ServiceAccountStore.java            # in-memory registry + XML persistence + revocation snapshot
├── Grant.java / Scope.java             # folder + permission set; intersection / implication
├── OfferedPermissions.java             # FR-004 allowed permission list
├── TrustRule.java / RuleMatcher.java   # conditions, glob, first-match, PR-like handling
├── StaticTokenStore.java               # hashed named tokens + usage stats (ApiTokenStore pattern)
├── ExchangedTokenCodec.java            # self-describing HMAC token (HMACConfidentialKey)
├── ExchangedTokenCache.java            # in-memory reuse map (FR-022)
├── ServiceAccountAuthenticator.java    # BasicHeaderAuthenticator (Basic + bearer)
├── ServiceAccountAuthentication.java   # Authentication carrying account + token scope
├── ServiceAccountACL.java              # scope-only ACL (FR-027, FR-007)
├── ServiceAccountOwnerActions.java     # TransientActionFactory<ItemGroup>: tab, pages, history, tester
├── ServiceAccountItemListener.java     # rename/move/delete handling
├── ServiceAccountCause.java            # build cause (FR-028)
├── ExchangeHistory.java                # capped ring (200) per account
├── RateLimiter.java
├── oidc/
│   ├── WorkloadIdentityProvider.java   # issuer, type, JWKS cache
│   ├── WorkloadIdentityProviders.java  # GlobalConfiguration + Manage Jenkins entry + presets
│   ├── JwtVerifier.java                # asymmetric-only, aud/exp/nbf
│   ├── ClaimNormalizer.java            # GitHub / GitLab → Repository, Branch, Environment, Event, Workflow
│   └── ExchangeEndpoint.java           # UnprotectedRootAction at /service-account-exchange
├── ServiceAccountsManagement.java      # Manage Jenkins » Service Accounts (+ import from user)
└── ServiceAccountMetrics.java          # counters (Metrics-free; exposed via JMX-style MXBean-less counters, see R11)
core/src/main/resources/jenkins/security/serviceaccount/**   # Jelly, Messages.properties, help files
core/src/main/resources/index.jelly / manage page entries    # via existing ManagementLink extension
core/src/test/java/jenkins/security/serviceaccount/          # unit tests
test/src/test/java/jenkins/security/serviceaccount/          # JenkinsRule integration tests
war/src/main/webapp/WEB-INF/                                 # unchanged (filters discovered via extensions)
docs/ or CHANGELOG                                           # none; release notes via PR labels
```

**Structure Decision**: Single feature package in `core` (matching where `ApiTokenProperty` and `BasicHeaderAuthenticator` live), a `oidc` sub-package for provider/JWT code, Jelly resources beside it, JenkinsRule tests in `test`. No new Maven module and no plugin dependency.

## Complexity Tracking

No constitution violations. Noted deliberate complexity: custom JWT verification (instead of a library) is justified in R4 by avoiding a new core dependency.
