# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless/spec.md`

**Note**: Filled in by `/speckit-plan`. Phase 0 output: [research.md](./research.md). Phase 1 output: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Summary

Add folder-owned **service accounts** to Jenkins core. A service account is a password-less, non-human identity with an id of `<folder full name>/<name>`, an ordered *scope* of folder grants (item and run permissions only), and *trust rules* on who may exchange for a token. Two credential types authenticate as the account:

1. **Static tokens**: named, hashed, 1–90 day tokens shown once at creation. Accepted as HTTP Basic (account id as user name) or as `Authorization: Bearer`.
2. **Exchanged tokens**: a CI pipeline presents its platform-issued OIDC ID token (GitHub Actions or GitLab CI) to an unauthenticated exchange endpoint. Jenkins verifies the JWT against the provider's cached JWKS, matches the account's first matching rule, and returns a short-lived opaque token. Tokens are reused per (account, rule, identity) while ≥10 minutes remain.

Enforcement happens per request. Effective scope for a service-account request is the account's current scope, intersected with the rule's current *Limit to* for exchanged tokens. Disabling an account, deleting a rule, removing a provider, or narrowing a scope takes effect on the next use. Exchange history, rule tester, and audit views give folder members debugging visibility without raw ID tokens.

Technical approach: a new package `jenkins.security.serviceaccount` in `core`, following the existing `jenkins.security.apitoken` layout. Persistence is one XML file in `$JENKINS_HOME` (XStream via `XmlFile`, like other core config). Verification uses only JDK crypto and the JSON library core already ships. No new dependencies are added. Scope enforcement hooks into core's authorization path, which must be confirmed by a spike (see research.md R-1).

## Technical Context

**Language/Version**: Java, JDK 21 baseline (CONTRIBUTING.md lists JDK 21 or 25). Groovy/Jelly for views, following existing core `*.jelly` pages.

**Primary Dependencies**: None added. Reuses core classes: `hudson.security.ACL`/`AuthorizationStrategy`, `jenkins.security.BasicHeaderProcessor`/`BasicHeaderAuthenticator`, `jenkins.security.apitoken.ApiTokenStore` (hashing pattern), `jenkins.security.ApiCrumbExclusion`, `hudson.ProxyConfiguration`, `hudson.model.AsyncPeriodicWork`, `hudson.model.TransientActionFactory`, `hudson.model.Cause`, `hudson.model.RootAction`, `net.sf.json` (JSON), `java.security` (RS256), `XmlFile`.

**Storage**: One XML file, `$JENKINS_HOME/service-accounts.xml`, holding accounts, rules, static-token hashes, issued exchanged-token hashes, and per-account audit entries. Exchange history is in memory only (see R-7). Signing keys are fetched and kept in memory, not persisted.

**Testing**: JUnit 5 unit tests and Jenkins test-harness integration tests in `core/src/test/java/jenkins/security/serviceaccount/`, next to the existing `jenkins/security` tests. Spotless (`mvn spotless:apply`) and SpotBugs run as part of the build. A functional/UI test for the service-accounts pages goes in the `test` module if the harness supports it. Commands are in quickstart.md.

**Target Platform**: Jenkins controller (any OS that runs the core WAR). Pipelines are GitHub Actions and GitLab CI runners on the public internet or self-hosted instances.

**Project Type**: Library feature inside the Jenkins core web application: REST-style HTTP endpoints, Stapler/Jelly UI, and an authentication filter.

**Performance Goals**: Exchange p95 < 150 ms with keys already loaded (SC-003). Per-request token check is an in-memory lookup, with no I/O and no signature verification except at exchange (SC-005). 256 concurrent exchanges for one account and rule in one minute all succeed and reuse one token (SC-004).

**Constraints**:
- No new third-party dependency (reason: core ships none for JWT, and the exchange path must stay small). Only RS256 is accepted. GitHub and GitLab both sign with RS256.
- JWKS and discovery fetches go through `ProxyConfiguration.open`. They must never block a request thread.
- Scope and permission checks must not add state to the existing human-user path (A17).
- The exchange endpoint is unauthenticated. It must be rate-limited or cheap enough that failures cannot exhaust memory or disk (R-9).

**Scale/Scope**: Hundreds of accounts per controller, tens of rules per account, up to 256 concurrent exchanges per burst. Design partners roll out in April.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: every principle, section and the governance block contain placeholders (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]`, and so on). **No project principles are defined, so there are no gates to evaluate and no violations to justify.** This is recorded as a finding rather than skipped silently. The Complexity Tracking section is therefore empty. Re-check after Phase 1 is also a no-op for the same reason.

The project's real standards come from CONTRIBUTING.md (JDK 21, Spotless, Checkstyle, SpotBugs, `needs-docs` for user-facing changes, Javadoc for public API) and are applied in the tasks.

Gate-like items from the spec that must be honored in design:
- **A6, A7** (token-design and raw-ID-token decisions) need review by the Security & Identity team before the plan is approved (spec Notes for Reviewers). This plan implements them as written, except where noted in Deviations below.
- **FR-032** (no permission beyond scope, including global) is enforced by excluding service-account principals from core's `authenticated` role grants (R-3).

## Deviations from the spec (flagged for review)

| Item | Spec text | Plan | Why |
|---|---|---|---|
| Reuse key | A5: run id is not part of the key | Run id **is** part of the reuse key. Matrix jobs of one run still share one token. | Without it, a token reused across runs would record the wrong run id on every build (SC-009, FR-035). Matrix fan-out (SC-004) still holds. |
| Exchange history | FR-036: 200 entries | Kept in memory only, not persisted. Lost on restart. | Persisting every failed exchange would let unauthenticated callers drive disk writes. Audit of *changes* is persisted (FR-042). |
| FR-046 (JCasC) | Configure through JCasC | Core exposes `@DataBoundConstructor`/`@Symbol` descriptors and a stable XML shape. The JCasC binding lives in the configuration-as-code plugin, outside this repository. | Core has no JCasC. Tracked as a follow-up. |
| Folders | "Folder" | Core has no folder class (the folder model is in the cloudbees-folder plugin). The feature targets any `ItemGroup`, so it works in core and with folders. | Keeps core independent of the plugin. Folder-specific tests use a test `ItemGroup` in core and the real folder in the `test` module. |

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless/
├── spec.md
├── plan.md                  # this file
├── research.md              # Phase 0: decisions R-1..R-12
├── data-model.md            # Phase 1: entities, persistence, state transitions
├── quickstart.md            # Phase 1: runnable validation guide
├── contracts/
│   ├── exchange-http.md     # POST exchange endpoint (unauthenticated, ID token as credential)
│   ├── token-auth.md        # How static and exchanged tokens authenticate on existing paths
│   └── admin-config.md      # Providers, presets, max lifetime, and the XML shape for JCasC
├── checklists/requirements.md
└── tasks.md                 # NOT created here (/speckit-tasks)
```

### Source Code (repository root)

Single Java module in Jenkins core; the existing structure is kept. New code is one package plus views and tests.

```text
core/src/main/java/jenkins/security/serviceaccount/
├── ServiceAccount.java                 # account: id, folder, name, disabled, scope, rules, creator, created
├── ScopeGrant.java                     # folder full name + Set<Permission id>
├── TrustRule.java                      # name, repository/branch/environment/event/workflow, limitTo, lifetime
├── ServiceAccountStore.java            # Saveable root object; loads/saves service-accounts.xml; in-memory indexes
├── ServiceAccountStoreTokens.java      # static & exchanged token hashing, lookup, expiry pruning
├── ServiceAccountAuthentication.java   # Authentication for requests made with a service-account token
├── ServiceAccountTokenAuthenticator.java  # BasicHeaderAuthenticator for Basic + Bearer
├── ServiceAccountTokenFilter.java      # registered ahead of ApiTokenFilter
├── ServiceAccountAuthorizationDecorator.java  # ACL hook: permissions from scope only (R-3, spike T0)
├── IdentityProvider.java               # Descriptor-based provider: GitHub Actions / GitLab CI presets
├── IdentityProviderKeys.java           # discovery + JWKS fetch, per-provider cache, refresh policy
├── IdTokenVerifier.java                # RS256 JWT verification, claim normalization (FR-024..FR-026)
├── TokenExchangeService.java           # rule matching, reuse, mint, history, metrics
├── ExchangeHistory.java                # bounded in-memory list per account (200)
├── ExchangeRequest.java / ExchangeResult.java  # response & failure reasons
├── RuleTester.java                     # verify + match, no mint, no history change (FR-039)
├── ServiceAccountCause.java            # build cause: account id + provider, repo, branch, workflow, run (FR-035)
├── ServiceAccountsRootAction.java      # /service-accounts: admin list (FR-043), exchange endpoint, metrics
├── ServiceAccountsFolderAction.java    # TransientActionFactory<ItemGroup>: "Service accounts" tab (FR-041)
├── ServiceAccountPageAction.java       # per-account page: history, rule tester, edit forms
├── ServiceAccountExchangeCrumbExclusion.java  # the exchange POST is exempt from the crumb check
├── ServiceAccountMetrics.java          # counters (FR-045)
├── ServiceAccountPermissions.java      # item/run permission set for the scope editor (FR-005, A13)
├── ServiceAccountImport.java           # import from user (FR-044)
├── Messages.java + Messages.properties
└── (resources) core/src/main/resources/jenkins/security/serviceaccount/
    ├── ServiceAccountsRootAction/*.jelly          # admin list, providers, exchange docs
    ├── ServiceAccountsFolderAction/*.jelly         # folder tab
    ├── ServiceAccountPageAction/*.jelly            # account page, scope/rule/token forms, history, tester
    └── ServiceAccountStore/config.jelly            # defaults (max lifetime, providers)

core/src/main/java/jenkins/security/ApiTokenFilter.java        # edit: ordering only (new filter before it)
core/src/main/java/jenkins/security/BasicHeaderProcessor.java  # edit: accept "Bearer" scheme (new authenticator)
core/src/main/java/jenkins/security/ClassFilterImpl.java      # edit: allow new XStream types if required (see R-10)

core/src/test/java/jenkins/security/serviceaccount/
├── ServiceAccountStoreTest.java
├── IdTokenVerifierTest.java           # RS256 vectors: valid, bad sig, alg=none, expired, nbf, aud, unknown kid
├── IdentityProviderKeysTest.java      # discovery, jwks_uri host check, refresh, last-good keys, never-fetched
├── TokenExchangeServiceTest.java      # rule order, glob, case rules, PR event, reuse race (256 threads)
├── ScopeEnforcementTest.java          # saver checks, intersection per use, disabled, rule deleted
├── ServiceAccountTokenAuthenticatorTest.java  # Basic + Bearer, fall-through to human tokens
└── ServiceAccountsRootActionTest.java # HTTP: exchange, rule tester, history visibility, crumb exemption

test/src/test/java/jenkins/security/serviceaccount/   # optional: end-to-end with a real folder and CI-like JWTs
```

**Structure Decision**: Keep everything in `jenkins.security.serviceaccount` so that human-user auth (`ApiTokenProperty`, `ApiTokenStore`, `SecurityRealm`) stays untouched (A17). Only three existing core classes change: the filter order, the Bearer scheme in `BasicHeaderProcessor`, and possibly the XStream class filter. The `ServiceAccountAuthorizationDecorator` is the one edit point that affects all requests, so it is isolated and covered by `ScopeEnforcementTest`.

## Phase summary

**Phase 0 (research.md)**: resolves the design unknowns: the ACL hook point, how service-account principals avoid implicit grants, the exchange route without auth, JWT verification without a library, JWKS caching and refresh, the token format and reuse, persistence, build causes, the folder tab, metrics, and JCasC scope. Each decision has rationale and alternatives. No NEEDS CLARIFICATION markers remain.

**Phase 1 (data-model.md, contracts/, quickstart.md)**: entities and validation rules from the spec, state transitions for account, token, and rule lifecycles, the HTTP contract for exchange and token authentication, the configuration shape for administrators, and runnable validation scenarios.

**Post-design Constitution re-check**: no-op (template constitution, see above). The design adds no dependency, no new persistence technology, and no project-wide conventions beyond those already in core.

## Complexity Tracking

> No Constitution violations to justify (the constitution is unfilled; see Constitution Check).

The design adds real complexity that the spec requires: per-request scope enforcement, two credential types, and reuse under concurrency. Simpler options were considered and rejected in research.md (for example, self-contained signed tokens cannot honor FR-033 or FR-034, which need live checks).

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Opaque exchanged tokens with server-side hash records | Revocation on rule delete, account disable, and scope narrowing must apply on next use (FR-033, FR-034, SC-005) | A signed self-contained JWT would keep scope until expiry (A6 is explicitly against that) |
| Per-request ACL decorator | Enforcement must cover every path, including CLI and remote API (FR-031, FR-032) | Checking only in the REST layer leaves the CLI and build triggers open |
| Reuse index with per-key lock | 256 concurrent exchanges must mint at most one token (SC-004) | Minting per exchange would break the token budget and rule audit |
