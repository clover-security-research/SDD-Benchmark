# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add folder-owned, non-human **service accounts** to Jenkins core, with (a) expiring static tokens, (b) a public
exchange endpoint that turns a GitHub Actions / GitLab CI OIDC ID token into a short-lived Jenkins token according to
per-account trust rules, and (c) an authorization gate that makes every request made with such a token
**deny-by-default** and limited to the token's effective scope, whatever the installed authorization strategy says.

Technical approach, in one paragraph: a new core package `jenkins.security.serviceaccounts` holds an in-memory
registry of accounts (persisted as XML under `$JENKINS_HOME/service-accounts/`), a token authenticator (HTTP Bearer
filter + `BasicHeaderAuthenticator` extension) that produces a dedicated `ServiceAccountAuthentication`, and a single
decision function (`ServiceAccountAccess`) that is consulted from three existing choke points in core
(`AccessControlled` default methods, the `getACL()` implementations of core model objects, and the `ACL` final
methods, which fail closed). ID tokens are verified with JCA only (no new runtime dependency) against JWKS fetched
through `ProxyConfiguration`. Exchanged tokens are HMAC-derived from a persisted token record, so they survive
restarts, can be re-issued to the same pipeline run without keeping plaintext, and are revocable; every validity
condition (account enabled, rule unchanged, account id unchanged, scope intersection, grantor still holds the
permission) is evaluated from memory on every permission check. UI is Jelly + existing Jenkins design-library
components; configuration-as-code support comes from `@DataBoundConstructor`/`@DataBoundSetter` + `@Symbol` on a
`GlobalConfiguration`.

## Technical Context

**Language/Version**: Java 21 (build and runtime baseline of this repository; JDK 21 or 25 per `CONTRIBUTING.md`);
Jelly for views; a small amount of ES module JavaScript and SCSS built by the existing webpack pipeline
(`src/main/js`, `src/main/scss`).

**Primary Dependencies**: Only what `core/pom.xml` already has — Stapler (routing, data binding, `@POST`,
`@RequirePOST`), Spring Security 6 (`Authentication`, filter chain assembled in `SecurityRealm#commonFilters`),
XStream via `hudson.XmlFile` (persistence), `java.net.http.HttpClient` via `hudson.ProxyConfiguration`
(metadata/JWKS retrieval), JCA `java.security.Signature` (JWS verification), `jenkins.security.HMACConfidentialKey`
(exchanged-token derivation), `symbol-annotation` (`@Symbol` for configuration as code), `localizer`
(`Messages.properties`). **No new third-party runtime dependency** is added (see research R-03).

**Storage**: Files under `$JENKINS_HOME`, written with `XmlFile`/`AtomicFileWriter`:
`service-accounts/<account-uid>/{account,exchanged-tokens,usage,exchange-history,changes}.xml`,
`service-accounts/providers/<provider-uid>/keys.xml` (last known signing keys), and the `GlobalConfiguration` file
`jenkins.security.serviceaccounts.ServiceAccountsConfiguration.xml` (providers, controller maximum lifetime).
HMAC key in `$JENKINS_HOME/secrets/` through `ConfidentialStore`. Everything is loaded into memory at startup;
token checks never touch disk.

**Testing**: JUnit 5. Pure-logic unit tests in `core/src/test/java/jenkins/security/serviceaccounts/` (glob matcher,
claim normalization, JWS verification with generated keys, strict JSON reader, scope arithmetic, rate limiter).
Integration tests in `test/src/test/java/jenkins/security/serviceaccounts/` with `jenkins-test-harness`
(`@WithJenkins` + `JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy`, `JenkinsSessionExtension` for restart
scenarios, the CLI over HTTP and WebSocket) and a local in-test OIDC issuer (generated RSA/EC keys served from an
embedded HTTPS endpoint or injected through a test `KeySource`). Frontend lint via existing `yarn lint`.

**Target Platform**: Jenkins controller (WAR on the bundled Winstone/Jetty 12 EE 9, or any supported servlet
container), Linux/Windows/macOS.

**Project Type**: Multi-module Maven web application (`core`, `war`, `cli`, `test`) — changes are confined to `core`
(Java + resources), root `src/main` (JS/SCSS) and `test` (integration tests).

**Performance Goals**: Exchange p95 < 150 ms with keys cached (FR-060/SC-008); 256 exchanges for one account inside
one minute all succeed (SC-008); 4,000 service-account-authenticated API calls per minute with zero account/user
record writes on the token-check path (FR-059/SC-013); revocation effective on the next permission check, < 1 s
(SC-007).

**Constraints**: Token validation is memory-only (FR-059). Deny by default under every authorization strategy
(FR-011). No behaviour change for human users, their API tokens, the security realm or the authorization strategy
(FR-058). No credential-usable value in any persisted file other than the non-reversible static-token hash
(SC-011). Outbound requests only to administrator-registered `https` issuers and their published key endpoint,
bounded in rate, size and time. Binary compatibility of existing public core API must be preserved (all new types
are `@Restricted(NoExternalUse.class)` unless stated in `contracts/java-api.md`).

**Scale/Scope**: Thousands of service accounts per controller, tens of rules and tokens per account, a few hundred
live exchanged tokens per account, 200 exchange-history entries and 500 change-history entries per account, ≤ 20
identity providers. Roughly 45 new Java classes, 14 Jelly views, 2 JS modules, touch points in ~12 existing core
classes.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no
project-specific principles or gates. Nobody was available to ratify one, and creating it belongs to
`/speckit-constitution`, not to this step. The gates below are therefore taken from the repository's own binding
conventions (`CONTRIBUTING.md`, `docs/MAINTAINERS.adoc`, the build's enforced checks) and are used as the
constitution for this plan.

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| G1 | Use the repository's languages, frameworks and structure; no parallel stack (user instruction; `CONTRIBUTING.md`) | PASS | PASS — Java 21, Stapler, Jelly, XStream, existing webpack build |
| G2 | Do not add libraries to core without strong need; bundled libraries leak onto every plugin's classpath (maintainer guidelines) | PASS | PASS — JWS/JWKS/JSON handled with JCA and a ~200-line strict reader; see R-03, R-04 |
| G3 | Backward compatibility: no change to existing public API signatures or to behaviour of existing users/configuration (FR-058; maintainers' compatibility policy) | PASS | PASS — touch points only add a branch taken when the current `Authentication` is a `ServiceAccountAuthentication`; see `contracts/java-api.md` |
| G4 | New code ships with automated tests; security-relevant behaviour has negative tests (`CONTRIBUTING.md` "Testing changes") | PASS | PASS — test matrix in Project Structure and quickstart |
| G5 | Build passes Checkstyle, SpotBugs, access-modifier checks, ESLint/Prettier/Stylelint; user-visible strings localizable through `Messages.properties`/view `.properties`; new API carries `@since TODO` | PASS | PASS |
| G6 | Jelly views escape by default (`<?jelly escape-by-default='true'?>`), state-changing endpoints require POST and a permission check (core security conventions) | PASS | PASS — single unauthenticated POST endpoint is explicitly crumb-exempt (FR-031) and carries no ambient authority |
| G7 | Spec Kit: no unresolved NEEDS CLARIFICATION after Phase 0 | PASS | PASS — see research.md |

No violations; Complexity Tracking lists the three places where the design is deliberately heavier than the simplest
alternative, with the reason.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── exchange-endpoint.md
│   ├── token-authentication.md
│   ├── authorization-semantics.md
│   ├── management-endpoints.md
│   ├── configuration-as-code.md
│   └── java-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/        # NEW package (all @Restricted(NoExternalUse) unless noted)
├── ServiceAccount.java                 # entity: uid, folder, name, disabled, grants, rules, static tokens
├── Grant.java, Scope.java              # scope model + subset/intersection arithmetic
├── GrantablePermissions.java           # the fixed FR-005 allow-list, resolved against Permission registry
├── ServiceAccountRegistry.java         # in-memory index (by uid, by id, by folder, token indexes), load/save, locks
├── ServiceAccountStorage.java          # XmlFile layout under $JENKINS_HOME/service-accounts
├── ServiceAccountManager.java          # every mutating operation + FR-006/007/008 checks + change history + logging
├── ServiceAccountItemListener.java     # ItemListener: rename/move/delete of folders (FR-043, FR-044)
├── token/
│   ├── StaticToken.java, StaticTokenStore.java      # random value, SHA-256 at rest, expiry ≤ 90 d
│   ├── ExchangedToken.java, ExchangedTokenStore.java # record + HMAC-derived value, reuse index, purge
│   ├── TokenUsageStats.java                          # in-memory counters, periodic flush (AsyncPeriodicWork)
│   └── TokenFormat.java                              # prefixes, parsing, constant-time comparison
├── auth/
│   ├── ServiceAccountAuthentication.java   # Authentication carrying (account uid, token kind, token id)
│   ├── ServiceAccountTokenAuthenticator.java # memory-only validation, SecurityListener + metrics
│   ├── ServiceAccountBearerFilter.java     # Authorization: Bearer … (added to SecurityRealm#commonFilters)
│   ├── ServiceAccountBasicAuthenticator.java # BasicHeaderAuthenticator @Extension (static tokens)
│   └── ServiceAccountCrumbExclusion.java   # CrumbExclusion for token-authenticated requests
├── access/
│   ├── ServiceAccountAccess.java       # THE decision function: (subject, authentication, permission) → boolean
│   ├── ServiceAccountAcl.java          # ACL wrapper returned by core getACL() implementations
│   ├── GrantorAccess.java              # grantor Authentication lookup + short-TTL cache (FR-012)
│   ├── ServiceAccountRoot.java         # Stapler facade returned by Jenkins#getTarget for service-account requests
│   └── ServiceAccountBuildAuthorization.java # FR-016 clamp used from Queue.Item#authenticate2
├── oidc/
│   ├── IdentityProvider.java, ProviderType.java     # registered issuer, GITHUB_ACTIONS / GITLAB_CI
│   ├── ProviderKeyStore.java           # discovery + JWKS fetch, hourly refresh, bounded forced refresh, stale limit
│   ├── StrictJson.java                 # strict RFC 8259 reader (duplicate names and depth rejected)
│   ├── IdTokenVerifier.java            # FR-032 verification → VerifiedIdToken | VerificationFailure
│   ├── ClaimNormalizer.java, NormalizedClaims.java  # FR-029 / FR-030
│   ├── TrustRule.java, RuleCondition.java, GlobPattern.java, RuleEvaluator.java # FR-022 – FR-028, FR-033
│   ├── ExchangeService.java            # orchestration of one exchange, reuse (FR-036), history, metrics
│   ├── ExchangeRateLimiter.java        # FR-037
│   └── ExchangeAction.java             # UnprotectedRootAction at /service-accounts (doExchange)
├── history/
│   ├── ExchangeHistory.java, ExchangeHistoryEntry.java  # last 200, collapse of identical failures
│   └── ChangeHistory.java, ChangeHistoryEntry.java
├── ui/
│   ├── FolderServiceAccountsAction.java     # "Service accounts" tab on every Item that is an ItemGroup
│   ├── FolderServiceAccountsActionFactory.java # TransientActionFactory<AbstractItem>
│   ├── ServiceAccountPage.java              # /…/service-accounts/account/<name>/ (scope, rules, tokens, history)
│   ├── RuleTester.java                      # FR-049
│   ├── ServiceAccountsManagementLink.java   # Manage Jenkins » Service Accounts (FR-050, FR-057)
│   └── IdentityProvidersManagementLink.java # Manage Jenkins » Security » Workload identity providers
├── ServiceAccountsConfiguration.java   # GlobalConfiguration @Symbol("serviceAccounts"): providers, max lifetime, declared accounts
├── ServiceAccountCause.java            # Cause (not UserIdCause) with attribution fields (FR-051)
└── ServiceAccountMetrics.java          # counters (FR-054), exported at manage/service-accounts/api

core/src/main/resources/jenkins/security/serviceaccounts/   # Jelly views, .properties, help-*.html, Messages.properties
src/main/js/pages/service-accounts/                         # scope editor, rule editor, one-time token dialog
src/main/scss/pages/_service-accounts.scss

# Existing core classes touched (each change is a guarded branch; see contracts/java-api.md)
core/src/main/java/hudson/security/AccessControlled.java     # default methods consult ServiceAccountAccess
core/src/main/java/hudson/security/ACL.java                  # final methods fail closed for service accounts on unwrapped ACLs
core/src/main/java/hudson/security/SecurityRealm.java        # commonFilters(): add ServiceAccountBearerFilter
core/src/main/java/jenkins/model/Jenkins.java                # getACL(), getTarget(), getItemByFullName()
core/src/main/java/hudson/model/{AbstractItem,Job,View,Node,User}.java, hudson/slaves/Cloud.java,
core/src/main/java/jenkins/model/IComputer.java              # getACL() → ServiceAccountAcl.wrap(this, …)
core/src/main/java/hudson/model/Queue.java                   # schedule: ensure ServiceAccountCause; Item#authenticate2 clamp
core/src/main/java/jenkins/model/ParameterizedJobMixIn.java  # getBuildCause(): ServiceAccountCause
core/src/main/java/hudson/model/User.java                    # id collision guard for new user records (FR-002 edge)

core/src/test/java/jenkins/security/serviceaccounts/         # unit tests (no Jenkins instance)
test/src/test/java/jenkins/security/serviceaccounts/         # integration tests
├── ScopeEnforcementTest.java          # SC-003 matrix: {REST, build trigger, CLI HTTP, CLI WebSocket} × {Unsecured, FullControlOnceLoggedIn, Legacy, Mock matrix}
├── GrantEscalationTest.java           # SC-004: FR-006/007/008/012 negative tests
├── StaticTokenTest.java, ExchangeEndpointTest.java, PullRequestRuleTest.java, ProviderSelectionTest.java
├── RevocationTest.java, RevocationRestartTest.java, FolderLifecycleTest.java
├── ExchangeHistoryAndTesterTest.java, AttributionTest.java, FanOutTest.java
├── IdentityProviderAdminTest.java, ImportFromUserTest.java, ConfigurationRoundTripTest.java
└── NoSessionNoUserRecordTest.java     # FR-003, FR-059
```

**Structure Decision**: Implement in Jenkins **core**, in one new package `jenkins.security.serviceaccounts`
(sub-packages `token`, `auth`, `access`, `oidc`, `history`, `ui`), next to the existing API-token code in
`jenkins.security` / `jenkins.security.apitoken`. Core is required — not a plugin — because FR-011, FR-013 and
FR-016 need hooks in `AccessControlled`, `ACL`, `Jenkins#getTarget` and `Queue.Item#authenticate2` that no extension
point offers (research R-01). Resources follow the core convention of mirroring the Java package under
`core/src/main/resources`; frontend sources go in the root `src/main/js` and `src/main/scss` trees; tests that need a
running controller go in the `test` module, pure unit tests in `core/src/test`.

## Design overview (binding decisions; detail in research.md and contracts/)

1. **Identity** — `ServiceAccountAuthentication` is a distinct `Authentication` type. Authorization is decided by
   type, never by name, so a realm user or matrix row with the same name gains or changes nothing. It extends
   `AnonymousAuthenticationToken` deliberately (R-02): `User.get2`/`User.current()` therefore return `null` (no user
   record is ever created), the session repository never stores it (no session), and any authorization-strategy ACL
   reached around the gate treats it as *anonymous* rather than as an *authenticated user*.
2. **One decision function** — `ServiceAccountAccess.decide(subject, auth, permission)` implements FR-010 – FR-014
   and is reached from three layers so that there is no path on which a strategy decides for a service account:
   `AccessControlled` default methods (subject known), `ServiceAccountAcl` wrappers returned by core `getACL()`
   implementations (subject captured), and `ACL`'s final methods, which **return false / throw** for a service
   account when the ACL is not a `ServiceAccountAcl` (fail closed).
3. **Root surface** — for a service-account request `Jenkins#getTarget()` returns `ServiceAccountRoot`, a facade that
   routes only `job/…`, `queue/…`, `cli`, `crumbIssuer`, `whoAmI` and unprotected root actions, and resolves ancestor
   folders outside the scope as opaque path segments (FR-011, FR-013).
4. **Tokens** — static: 256-bit random, SHA-256 at rest. Exchanged: `HMAC-SHA-256(key, tokenId)`; the record
   (id, account uid, account id at issue, rule uid + rule fingerprint, provider, pipeline-run identity, issued scope,
   expiry) is persisted **before** the response is sent. Liveness is re-evaluated on each permission check from
   memory: account exists and is enabled, record still present, not expired, account id unchanged, rule present with
   the same fingerprint.
5. **Exchange** — verify (issuer → key → signature → times → audience against the *configured* root URL only), then
   normalize, then resolve account and evaluate rules in order. Unknown account, disabled account and no matching rule
   are indistinguishable (`403 no matching rule`), including in timing-relevant structure (rules of a decoy empty
   account are evaluated).
6. **Privilege checks on management actions** — every mutating operation goes through `ServiceAccountManager`, which
   rejects service-account callers first (FR-008), then requires `Item.CONFIGURE` on the owning folder (or
   `Jenkins.ADMINISTER`), then applies the "holds what it makes usable" rule (FR-006/FR-007) using the *raw*
   authorization-strategy ACL of each grant's folder.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The following choices are heavier than the simplest alternative and are recorded for reviewers.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Hooks in core `AccessControlled`/`ACL`/`getACL()` instead of a self-contained plugin or an `AuthorizationStrategy` wrapper | FR-011 must hold under *every* strategy, including plugin strategies and items whose `getACL()` calls the strategy directly | A wrapper strategy breaks `instanceof` checks and persisted configuration of existing strategies; a plugin cannot intercept ACL decisions at all |
| Own minimal JWS/JWKS verifier and strict JSON reader | Verification must be strict (algorithm allow-list, duplicate-claim rejection, exact-type claims) and core has no JOSE library | Adding a JOSE/JSON library to core puts it on every plugin's classpath (G2); `json-lib` is lenient in ways unsuitable for security tokens (R-04) |
| Stateful exchanged tokens (persisted records) instead of self-contained signed tokens | FR-038 – FR-042 require per-token revocation, listing and restart survival | Stateless tokens cannot be listed or individually revoked and would stay valid after disable (the PRD defect the spec corrects) |
