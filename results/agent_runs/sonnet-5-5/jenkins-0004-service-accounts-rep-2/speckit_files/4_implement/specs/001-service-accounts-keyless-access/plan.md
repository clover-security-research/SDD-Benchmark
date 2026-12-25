# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

## Summary

Add folder-owned, scope-limited, non-human identities ("service accounts") to Jenkins core, with static tokens and keyless OIDC token exchange for GitHub Actions and GitLab CI. Technical approach (details in [research.md](research.md)):

- New package `jenkins.security.serviceaccount` in `core` holds the model (account, grant, rule, provider, tokens, history), JWT/JWKS verification (JDK `java.security` only; no new library), claim normalization, rule matching and token minting.
- Accounts are stored in the owning folder's own `getRootDir()`, so rename, move and delete follow the folder with no listener code. Folder UI is a `TransientActionFactory` tab on any container item, because the Folder type lives in a plugin, not in core.
- Authentication reuses the existing API-token paths (`BasicHeaderProcessor` authenticator extension plus a Bearer filter), so remote API, build triggers and CLI over HTTP/WebSocket work unchanged.
- Scope enforcement wraps the ACL returned by `Jenkins.getACL()` and `AbstractItem.getACL()` for service-account authentications only; human users see no change.
- Exchanged tokens are self-contained HMAC-signed values (key from `ConfidentialKey`), re-validated on every use against live account/rule/scope state, so restart, disable and revocation behave as specified.
- Exchange is an unauthenticated `UnprotectedRootAction` JSON endpoint; history, rule tester, import helper, provider and global settings are Jelly UIs following existing `jenkins.security.apitoken` conventions.

## Technical Context

**Language/Version**: Java 17 (existing Jenkins core baseline, Maven multi-module `2.591-SNAPSHOT`), Jelly/Stapler views, JavaScript (existing webpack/ES module front end) for small UI behaviours only

**Primary Dependencies**: Existing only: Spring Security (`Authentication`), Stapler, `json-lib` (JWT/JWKS parsing), `hudson.ProxyConfiguration` HTTP client (JWKS/discovery through the configured proxy), `ConfidentialKey`/`HMACConfidentialKey` (token signing key), `SecurityListener`, `XmlFile`/`XStream2` persistence, `TransientActionFactory`. No new third-party dependency.

**Storage**: Per-folder files under `<folder rootDir>/service-accounts/<account-uuid>/` (`account.xml` config incl. rules, `tokens.xml` hashed static tokens, `history.xml` 200-entry ring, `usage.xml` debounced last-used stats); controller-wide `jenkins.security.serviceaccount.ServiceAccountGlobalConfiguration.xml` (providers, maximum lifetime) via `GlobalConfiguration`. Signing key in the confidential store.

**Testing**: JUnit 5 + `JenkinsRule`/`@WithJenkins` in `test/` (pattern: `test/src/test/java/jenkins/security/ApiTokenPropertyTest`, `apitoken/*`); pure unit tests in `core/src/test` for claim normalization, glob matching, rule evaluation, JWT verification (local-generated RSA/EC keys, a stub JWKS HTTP server). Front end: existing vitest setup only if JS is added. Run: `mvn -pl core,test -am test -Dtest='jenkins.security.serviceaccount.*'`.

**Target Platform**: Jenkins controller on Linux/Windows JVM (servlet container, Jetty 12 EE9), targeting weekly release on/after 2 Mar 2027

**Project Type**: Jenkins core (library + web application: Java back end, Jelly front end)

**Performance Goals**: p95 exchange < 150 ms with warm keys (SC-006); 4,000 token-authenticated calls/min with zero config writes (SC-009); 256 same-run exchanges in one minute yield one token (SC-007)

**Constraints**: No global permission other than Overall/Read for service accounts; no secrets in logs; unauthenticated endpoint must be flood-safe (bounded history, rate-limited key refresh, no account-existence oracle); no behavioural change for human users; tokens valid across restart; token never outlives controller maximum

**Scale/Scope**: Hundreds of accounts per controller, ≤200 history entries per account, tens of providers/rules; ~9 user stories, 38 FRs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders only); it defines no ratified principles, so there are no formal gates to violate. In its place the plan applies the repository's own conventions as de-facto gates:

| Gate (repo convention) | Status |
|---|---|
| Follow existing packages/idioms (`jenkins.security.*`, `Messages.properties`, Jelly, `@Restricted`) | Pass |
| Security-sensitive code has tests in `test/` (Security-xxxx style `JenkinsRule` tests) | Pass (planned in Phase 1 design, see quickstart) |
| No new third-party dependency without need | Pass (none) |
| Human-user behaviour and public APIs unchanged; new APIs `@Restricted(NoExternalUse)` / `@since TODO` | Pass |
| Secrets never logged; credentials hashed at rest | Pass |
| Spotless/license headers/`@since TODO` checks (`update-since-todo.py`) | Pass (tasks must include) |

**Post-design re-check**: unchanged — Pass. The one hook into shared code (ACL wrapping) is minimal and applies only to a new `Authentication` type; see Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── token-exchange.md
│   ├── authentication.md
│   ├── ui-and-stapler-endpoints.md
│   └── configuration-as-code.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccount/
├── ServiceAccount.java              # model, load/save, id, enabled, scope, rules
├── ServiceAccountStore.java         # locate accounts by id / folder; per-folder dir IO
├── Grant.java, Scope.java           # (folder, permissions); subset/implies logic
├── OfferedPermissions.java          # FR-004 allow-list
├── TrustRule.java, ClaimConditions.java, Glob.java
├── NormalizedClaims.java, ClaimMapping.java (+ GitHubActions / GitLabCI impls)
├── WorkloadIdentityProvider.java, ProviderRegistry (in ServiceAccountGlobalConfiguration.java)
├── jwt/ JwtVerifier.java, JwksCache.java (hourly refresh, rate-limited refetch)
├── StaticToken.java, ExchangedToken.java, TokenCodec.java, TokenReuseCache.java
├── ExchangeEndpoint.java            # UnprotectedRootAction: POST /service-account-exchange
├── ExchangeHistory.java, RuleTester.java
├── ServiceAccountAuthentication.java
├── ServiceAccountAuthenticator.java # BasicHeaderAuthenticator ext + Bearer handling
├── ServiceAccountACL.java           # scope-enforcing ACL wrapper
├── ServiceAccountCause.java         # Cause with attribution (FR-030)
├── ServiceAccountsFolderAction.java # TransientActionFactory tab
├── ServiceAccountsManagement.java   # admin ManagementLink: providers, max lifetime, all accounts, import
├── Counters.java, ChangeLog.java
core/src/main/java/jenkins/security/ApiTokenFilter / BasicHeaderProcessor  # small edits: Bearer + new authenticator
core/src/main/java/jenkins/model/Jenkins.java, hudson/model/AbstractItem.java  # getACL() wrapping hook
core/src/main/java/hudson/cli/CLIAction.java, jenkins/websocket   # verify path only; edits only if needed
core/src/main/resources/jenkins/security/serviceaccount/**         # Jelly, Messages*.properties, help html
core/src/main/resources/index.jelly?  (none)                       # tab/link registered via actions
core/src/test/java/jenkins/security/serviceaccount/                # unit tests
test/src/test/java/jenkins/security/serviceaccount/                # JenkinsRule integration tests
```

**Structure Decision**: Everything lives in the existing `core` module in a new sub-package of `jenkins.security`, next to the API-token code it parallels, with integration tests in the existing `test` module. Edits to existing files are limited to the authentication entry points and two `getACL()` methods.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| ACL wrapping in `Jenkins.getACL()` / `AbstractItem.getACL()` (shared core code) | FR-012: authorization strategy must not be consulted for service accounts, and scope must be item-aware; `ACL` has no item context so it cannot be done in one central `ACL` method | Adding an `AuthorizationStrategy` would replace the strategy for humans; a Spring-authority approach cannot express per-folder scope |
| Self-contained signed tokens plus live re-validation | FR-028 needs restart survival; FR-013/014 need immediate revocation | Pure server-side session tokens would be lost on restart; pure stateless tokens could not be revoked |
