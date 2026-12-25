# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` (detached HEAD; no branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

## Summary

Add folder-owned **service accounts** to Jenkins core with (a) scoped, expiring static tokens and (b) a **keyless exchange endpoint** that turns a GitHub Actions / GitLab CI OIDC ID token into a short-lived Jenkins bearer token via ordered trust rules over normalized claims.

Technical approach (details in [research.md](research.md)):

- New package `jenkins.security.serviceaccount` in `core`, following the existing `jenkins.security.apitoken` layout. Persistence is XStream/`XmlFile` + `GlobalConfiguration` (as `ApiTokenPropertyConfiguration` does).
- Accounts are attached to a folder through an `ItemGroup`-level extension point (`TransientActionFactory`), because core has no folder type. The `cloudbees-folder` plugin (already a test dependency) is the integration target. Account data is stored in a separate file under the folder's root dir, not in the folder's `config.xml`.
- Authentication: a new `BasicHeaderAuthenticator` (static tokens via Basic) plus a new bearer-header authenticator (exchanged tokens) registered in the existing `BasicHeaderProcessor` chain, so both work on remote API, CLI HTTP and WebSocket. The resulting `Authentication` is a dedicated `ServiceAccountAuthentication` that carries only a reference (account id, token id), never the scope.
- Authorization: an `ACL` wrapper (`ServiceAccountACL`) selected by `ACLContext`/`AuthorizationStrategy` indirection. For a service-account principal it evaluates the account's *current* grants intersected with the rule's *Limit to*, and never consults the configured authorization strategy.
- Exchanged tokens are **stateless HMAC-signed handles** (`HMACConfidentialKey`) with account id, rule id, run key and expiry. Validity is checked on each request against an in-memory, restart-surviving revocation/state snapshot (`ServiceAccountRegistry`), so no per-request file I/O (FR-026).
- JWT verification uses the JDK crypto API (RS256/ES256) with JSON parsing through the already-bundled `json-lib`. No new third-party library is added. JWKS fetch uses `ProxyConfiguration`.
- UI: Jelly views on the folder action, global admin config page, and Stapler `@POST` handlers, following the repository's Jelly conventions. Counters and CasC via `@Symbol`/`Describable`.

## Technical Context

**Language/Version**: Java 17 (as in the repo's `pom.xml`/`core`), Jelly/Stapler views, JavaScript (existing webpack/`src/main/js`) for the scope editor and rule tester only where Jelly isn't enough.

**Primary Dependencies**: Jenkins core (Stapler, Acegi/Spring Security 2 wrappers, `HMACConfidentialKey`, `ProxyConfiguration`, `Cause`, `SecurityListener`), `json-lib`, JDK `java.security`. Test: `jenkins-test-harness`, `cloudbees-folder` (already in `test/pom.xml`). No new runtime dependency.

**Storage**: XStream XML via `XmlFile` — one file per folder (`service-accounts.xml`, accounts, rules, static token hashes) and one global file (`jenkins.security.serviceaccount.ServiceAccountConfiguration.xml`: providers, max lifetime). Exchange history in a separate bounded per-account file (200 entries) and written asynchronously. Exchanged-token revocation set and HMAC key in `ConfidentialStore`/state file. Static token secrets are stored as SHA-256 hashes (same approach as `ApiTokenStore`).

**Testing**: JUnit 5 + `JenkinsRule` in `test/src/test/java/jenkins/security/serviceaccount/`, unit tests in `core/src/test/java/jenkins/security/serviceaccount/` (claim normalization, glob matching, JWT verification, token codec). A local fake OIDC issuer (embedded JWKS served by the test Jetty) is used so no external network is needed. Jest/vitest only for JS if added.

**Target Platform**: Jenkins controller (Linux/Windows JVM, servlet container), any browser supported by the UI.

**Project Type**: Existing multi-module Maven project (`core`, `war`, `test`, `cli`); web service + server-rendered UI.

**Performance Goals**: p95 exchange < 150 ms with warm keys; 256 concurrent same-run exchanges in < 1 min sharing one token; ≥ 4,000 token-authenticated calls/min with zero config-file writes.

**Constraints**: Per-request token check uses in-memory state only. Last-use data is aggregated in memory and flushed lazily (never on the request path). Exchange endpoint needs no session/crumb and must give no oracle for account existence to unverified callers. Must ship enabled with no providers.

**Scale/Scope**: Order of hundreds of folders and thousands of accounts per controller; ≤ 200 history entries/account; hourly JWKS refresh per provider.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template (placeholders only), so it defines no project principles and no gates. Decision: no gate can fail. In its place the plan follows the repository's own conventions, which act as de-facto gates:

| Convention | Status |
|---|---|
| Code in existing modules/packages (`core`, `test`), `@Restricted` for internal APIs, `@since TODO` tags (`update-since-todo.py`) | Planned |
| Messages in `Messages.properties`/Jelly `.properties` (English only; translations left to the translation process) | Planned |
| Security-sensitive code: no secrets in logs, `SecurityListener` events, constant-time compares, `@POST` + permission checks on every handler | Planned |
| Tests with `JenkinsRule`; spotless/checkstyle formatting (`mvn -Pquick-build`/`spotless`) | Planned |

Post-design re-check (after Phase 1): still no violations; no Complexity Tracking entries required.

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
│   ├── service-account-http-api.md
│   └── token-formats.md
├── checklists/
│   └── requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccount/
├── ServiceAccount.java                 # entity + scope/grants
├── ServiceAccountGrant.java
├── TrustRule.java
├── ServiceAccountStore.java            # per-folder XmlFile persistence, in-memory index
├── ServiceAccountRegistry.java         # global id → account index, revocations, last-use
├── StaticToken.java / StaticTokenStore.java
├── ExchangedTokenCodec.java            # HMAC token format
├── ServiceAccountAuthentication.java
├── ServiceAccountACL.java
├── ServiceAccountPermissions.java      # allow-list of offerable permissions
├── ServiceAccountTokenAuthenticator.java   # BasicHeaderAuthenticator (static + bearer)
├── ServiceAccountCause.java            # Cause for builds
├── ChangeRecord.java / ChangeLog.java
├── ServiceAccountConfiguration.java    # GlobalConfiguration: providers, max lifetime
├── oidc/
│   ├── WorkloadIdentityProvider.java   # + GitHub/GitLab types, presets
│   ├── JwksCache.java                  # fetch via ProxyConfiguration, hourly refresh
│   ├── JwtVerifier.java                # RS256/ES256, iss/aud/exp/nbf
│   ├── ClaimNormalizer.java            # per provider type
│   ├── RuleMatcher.java                # ordered matching, PR rule, globs
│   └── ExchangeEndpoint.java           # UnprotectedRootAction /service-accounts/
├── ui/
│   ├── FolderServiceAccountsAction.java    # TransientActionFactory<ItemGroup>
│   ├── ServiceAccountsManagement.java      # admin overview + Import from user
│   └── RuleTester.java
└── ServiceAccountMetrics.java

core/src/main/resources/jenkins/security/serviceaccount/   # Jelly views, Messages.properties, help
core/src/main/resources/jenkins/security/Messages.properties  # (only if shared strings)
core/src/test/java/jenkins/security/serviceaccount/        # unit tests
test/src/test/java/jenkins/security/serviceaccount/        # JenkinsRule integration tests
```

Touched existing files (minimal): `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` (bearer header support), `hudson/security/ACL` selection point (`Jenkins.getACL`/`AccessControlled` path via a `ACLContext`-aware wrapper in `jenkins.model.Jenkins`/`AuthorizationStrategy`), `hudson/model/Cause.java` not changed (new subclass), `ApiCrumbExclusion` pattern reused for the exchange endpoint.

**Structure Decision**: Single feature package in `core` (matches `jenkins.security.apitoken`), tests in the `test` module because they need `JenkinsRule` and the `cloudbees-folder` plugin. No new Maven module.

## Complexity Tracking

No constitution violations. Noted deliberate complexity (justified in research.md): custom ACL path that bypasses the authorization strategy (FR-025), and stateless-token-plus-live-state validation (FR-026/FR-027).
