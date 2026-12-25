# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless` (feature directory name; no git branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **service accounts** to the Jenkins controller: non-human identities owned by an `ItemGroup` (a folder), with a scope of item permissions, a set of static API tokens, and an ordered list of **trust rules**. A GitHub Actions or GitLab CI job presents its platform-issued identity token (an RS256-signed JWT) to a new unauthenticated exchange endpoint together with the account identifier. The controller verifies the token against the provider's cached JWKS, matches the claims against the account's rules, and returns a short-lived **exchanged token**. Both token kinds authenticate through HTTP Basic (and, new for service accounts, Bearer) and are authorized by the account's scope, never by the controller's human-user authorization settings.

Technical approach (details in [research.md](./research.md)):

- Implement the domain, storage, token exchange, verification and authorization in **Jenkins core** (`core/`), in a new package `jenkins.security.serviceaccount`. Folder-specific UI, folder rename/delete wiring and the folder picker are expressed against core's `ItemGroup` abstraction; the folder plugin itself is not in this repository.
- Reuse existing core security building blocks: `ApiTokenStore` for hashed, once-displayed static tokens; `ConfidentialStore`/`HMACConfidentialKey` for signing exchanged tokens; `BasicHeaderAuthenticator`/`BasicHeaderProcessor` for Basic auth; `ProxyConfiguration` for outbound fetches; `PeriodicWork` for hourly key refresh; `ItemListener` for folder deletion; `Cause` for build attribution; `UnprotectedRootAction` plus `ApiCrumbExclusion` for the crumb-free exchange endpoint.
- Keep token checks free of stored-record writes (FR-037): exchanged tokens are stateless, carry no scope, and are validated against in-memory account state; static-token usage counters are kept in memory and flushed periodically rather than saved per request.

## Technical Context

**Language/Version**: Java, at the level set by the Jenkins parent POM (`org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02`, `pom.xml` line 28). The exact release level must be confirmed before implementation (see R-00 in research.md). Jelly for views, `Messages.properties` for strings.

**Primary Dependencies**: Jenkins core in-repo APIs (Stapler, Jakarta Servlet, Spring Security `Authentication`, XStream-backed `XmlFile`/`Saveable`, `net.sf.json.JSONObject`), JDK `java.security` for RSA verification, and the existing Jenkins Test Harness. No new third-party library is planned; the repository has no JOSE/JWT library and `pom.xml` excludes Jackson.

**Storage**: Controller-local XML under `$JENKINS_HOME` via `XmlFile`/`Saveable`, the same mechanism as `ApiTokenStore`/`ApiTokenStats`. Identity-provider keys are an in-memory cache with the last successful fetch kept. No database.

**Testing**: JUnit 5 (`junit-jupiter`, used by about 157 test files under `core/src/test/java`) with the Jenkins Test Harness (`JenkinsRule`). Unit tests for pure logic (claim normalization, glob matching, JWS verification, HMAC codec, scope arithmetic) and harness tests for HTTP, authentication, authorization and UI.

**Target Platform**: Jenkins controller (Linux and Windows JVMs), reached over HTTP, WebSocket and CLI.

**Project Type**: Library/web-service feature inside Jenkins core (controller-side security subsystem with a web endpoint and admin/folder UI).

**Performance Goals**: 95% of exchanges complete within 150 ms once provider keys are cached (SC-009); a 256-job matrix exchanging within one minute all succeed (SC-006); at most one new token per account and rule per 10-minute window in the normal case (FR-028).

**Constraints**: No JWKS fetch on the exchange hot path except for an unknown `kid`, which triggers at most one rate-limited refresh. Outbound fetches go through the configured HTTP proxy (`ProxyConfiguration`). No stored-record writes on token validation (FR-037). The controller root URL must be set or every exchange is refused (FR-025). Exchanged tokens survive restart (FR-031), so the signing key must be persisted. Identity tokens are stored in exchange history and must be protected at rest (see R-14).

**Scale/Scope**: Hundreds of service accounts per controller expected (assumption, not stated in the spec). Up to 200 exchange-history entries per account (FR-041). Up to 24 trust rules per account is assumed for UI paging (assumption, to confirm). Nine user stories, 47 functional requirements, 11 success criteria.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: every principle, section and governance rule is a `[PLACEHOLDER]`. No project principle can be evaluated, so no gate can be failed or passed against it. Recorded decision (R-00): gates are evaluated against the repository's own conventions instead (`CONTRIBUTING.md`, the existing `jenkins.security.*` package layout, JUnit 5 plus Jenkins Test Harness tests, Jelly views with `Messages.properties`, and the `@Restricted`/`@Extension` annotation conventions used by `BasicHeaderApiTokenAuthenticator`). The constitution should be filled in separately; this is not a blocker for planning.

Re-check after Phase 1 design (data-model.md and contracts/ written): the design still uses the existing security subsystem, adds one justified complexity (R-06, below) and one custom verifier (R-10), and introduces no new dependency. Gate results remain PASS against repository conventions. Open risks carried forward (not gate failures): Bearer support is new for service accounts only (R-20), identity-token visibility needs security review (R-14), and folder rename refusal depends on the folder plugin (R-24).

Gate results against repository conventions:

- Uses the existing security subsystem and does not fork it: PASS (reuses `ApiTokenStore`, `BasicHeaderProcessor`, `ConfidentialStore`, `ProxyConfiguration`, `PeriodicWork`, `ItemListener`).
- Keeps new public surface small and annotated: PASS if new internal classes are `@Restricted(NoExternalUse.class)`; the exchange endpoint and data-bound model classes are the deliberate public surface.
- Test-first, integration-tested security behaviour: PASS as planned (contracts in `contracts/` become the acceptance tests; see quickstart.md).
- Unjustified complexity: one item needs justification, the custom authorization decorator (R-06), recorded in Complexity Tracking below.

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
│   ├── token-use.md
│   ├── identity-claims.md
│   └── admin-ui-and-casc.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccount/
├── ServiceAccount.java                  # account: id, owner ItemGroup, scope, rules, disabled flag, epoch, static tokens, history
├── ServiceAccountRegistry.java          # Saveable root store (XmlFile in $JENKINS_HOME), lookup by id, change audit
├── ServiceAccountConfiguration.java     # GlobalConfiguration: controller max lifetime (15 min..24 h, default 12 h)
├── Grant.java                           # folder full name + Set<Permission-id>; first grant = owner folder
├── TrustRule.java                       # UUID, name, conditions, optional limitTo subset, lifetime, order
├── IdentityProvider.java                # Describable: display name, issuer, type (GITHUB_ACTIONS, GITLAB_CI)
├── IdentityProviderRegistry.java        # GlobalConfiguration: list of providers, presets
├── claims/
│   ├── NormalizedClaims.java            # Repository, Branch, Environment, Event, Workflow
│   ├── ClaimNormalizer.java             # FR-020 mapping per provider type
│   └── GlobMatcher.java                 # exact or glob (* and ?) for conditions
├── verify/
│   ├── IdentityTokenVerifier.java       # JWS compact parse, RS256 verify, exp/nbf/aud/iss checks
│   └── JwksCache.java                   # discovery + JWKS cache, hourly PeriodicWork, rate-limited refresh on unknown kid
├── ExchangedTokenCodec.java             # HMAC-signed stateless token: account UUID, rule UUID, epoch, iat, exp, jti
├── TokenExchanger.java                  # FR-024..FR-030: verify -> match rules -> reuse-or-mint per (account, rule)
├── TokenExchangeAction.java             # UnprotectedRootAction POST /service-accounts/exchange (no crumb, no session)
├── ServiceAccountAuthenticator.java     # BasicHeaderAuthenticator for static tokens + Bearer for both kinds
├── ServiceAccountAuthentication.java    # Spring Authentication principal (NOT a hudson.model.User)
├── ScopeAuthorization.java              # scope arithmetic: folder prefix + permission; Overall/Read always
├── ServiceAccountAuthorizationStrategy.java # AuthorizationStrategy decorator: scope ACL for service accounts, delegates otherwise
├── ServiceAccountCause.java             # hudson.model.Cause: account, provider, repo, branch, workflow, run
├── ExchangeHistory.java / ExchangeHistoryEntry.java  # bounded (200) per-account history
├── ServiceAccountStats.java             # in-memory counters (FR-040), flushed periodically
├── ServiceAccountItemListener.java      # ItemListener: delete accounts with their folder; refuse-rename support hook
├── ServiceAccountItemGroupAction.java   # TransientActionFactory<ItemGroup>: "Service accounts" tab
├── ServiceAccountPage.java              # account pages: scope, rules, history, rule tester, token actions
└── ServiceAccountMigration.java         # FR-047: propose scope from an existing user's ACL in the folder

core/src/main/resources/jenkins/security/serviceaccount/
├── Messages.properties                  # all user-visible strings (English)
├── ServiceAccountItemGroupAction/       # index.jelly, etc.
├── ServiceAccount/                      # index.jelly, config.jelly, history.jelly, tester.jelly
└── IdentityProviderRegistry/            # config.jelly with presets

core/src/test/java/jenkins/security/serviceaccount/
├── claims/                              # ClaimNormalizerTest, GlobMatcherTest
├── verify/                              # IdentityTokenVerifierTest (fixed RSA keys), JwksCacheTest
├── ExchangedTokenCodecTest.java
├── TokenExchangerTest.java              # rule order, reuse window, limitTo, lifetime, 256-burst
├── ScopeAuthorizationTest.java
├── ServiceAccountAuthenticatorTest.java # JenkinsRule: Basic/Bearer, wrong case, human-user refusal
├── ServiceAccountLifecycleTest.java     # disable/enable/rule-delete/scope-change/folder-delete immediate effect
├── TokenExchangeActionTest.java         # JenkinsRule: no crumb, no session, refusal reasons
└── ServiceAccountPageTest.java          # permission gating of tabs and actions (FR-043)
```

**Structure Decision**: The feature is a controller-side security subsystem and belongs in `core/` next to the existing `jenkins.security.apitoken` and `jenkins.security` code, not in a separate module. It is grouped in one package so the authorization decorator, the authenticator and the store can be reviewed together. Folder-specific behaviour is expressed against `ItemGroup`, because the folder implementation is a plugin that core cannot depend on. Folder-plugin changes (the rename veto call site, the folder picker wiring, and CasC coverage for folder-owned data) are a dependency outside this repository and are listed in research.md R-24.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Custom `AuthorizationStrategy` decorator (R-06) | FR-033 requires that service-account requests ignore the human authorization settings, including admin bypass, for every ACL check | Relying on the configured strategy's ACL would let matrix or admin grants apply to service accounts, violating FR-033 and US4 scenario 4 |
| Hand-written RS256 JWS verifier (R-10) | Core has no JOSE library, and adding one is a new dependency for a single RS256 check | A new library would need its own security review and dependency policy; JDK `Signature` plus a small parser is enough for the two providers in scope (both RS256, to be confirmed) |
