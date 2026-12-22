# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add folder-owned **service accounts** to Jenkins core: non-human identities (`<folder>/<name>`) that are not
security-realm users, carry a scope of per-folder item-permission grants, and authenticate with either **static
tokens** (≤ 90 days, hashed like user API tokens) or **exchanged tokens** obtained keylessly by GitHub Actions /
GitLab CI pipelines that present their platform-issued OIDC ID token at `POST /service-accounts/exchange`.

Technical approach (details and alternatives in [research.md](./research.md)):

- New core package `jenkins.security.serviceaccounts` (+ `.oidc` for ID-token verification, `.ui` for Stapler
  objects). Accounts are persisted as XML in the owning folder's directory so they follow rename/move/delete; an
  immutable in-memory `ServiceAccountRegistry` snapshot serves every per-request check without I/O (FR-031).
- Requests authenticated by a service-account token get a `ServiceAccountAuthentication` (no authorities). Core's
  `getACL()` funnels (`AbstractItem`, `Job`, `View`, `Node`, `IComputer`, `Cloud`, `User`, `Jenkins`) are
  decorated by `ScopedACL`, which answers from the token's effective scope and never consults the authorization
  strategy (FR-029).
- Exchanged tokens are self-contained HMAC-SHA256 tokens (`jenkins_xt_…`) bound to account generation, rule
  revision and run, re-validated against in-memory state on each use so disabling, narrowing, rule edits,
  invalidation and folder moves take effect on the next request (FR-030); no per-issue writes (Story 9) and valid
  across restarts (Story 8).
- ID tokens are verified with a minimal strict JWS/JWKS implementation on top of JDK crypto and the JSON library
  already in core (no new third-party dependency); provider keys are fetched through `ProxyConfiguration`.
- UI: Jelly views + webpack JS (`src/main/js/pages/service-accounts`), folder tab via `TransientActionFactory`,
  admin pages via `ManagementLink` and a Security-category `GlobalConfiguration`; JCasC support through
  `@DataBoundSetter`/`@Symbol`.

## Technical Context

**Language/Version**: Java 21 (CI also builds on 25, per `Jenkinsfile`); Jelly/Groovy views; JavaScript (ES2022)
and SCSS for the front end, built with webpack/Yarn.

**Primary Dependencies**: Existing core stack only — Stapler (web binding, `@POST`, `UnprotectedRootAction`),
Spring Security 6 (`Authentication`, filter chain), XStream (`XmlFile`), json-lib (`net.sf.json`), Guava, JDK
`java.security`/`javax.crypto` (RSA, RSASSA-PSS, ECDSA, HmacSHA256), JDK `java.net.http` via
`hudson.ProxyConfiguration`, `jenkins.security.HMACConfidentialKey`. Test: JUnit 5, `jenkins-test-harness`
(`@WithJenkins`, `JenkinsSessionExtension`, `MockAuthorizationStrategy`, `MockFolder`), `cloudbees-folder` (already
a `test` dependency), HtmlUnit, Vitest. **No new runtime dependency** (research R8).

**Storage**: Files in `$JENKINS_HOME` — `jobs/<folder…>/service-accounts/<name>/{config,usage,history}.xml`,
`jenkins.security.serviceaccounts.WorkloadIdentityConfiguration.xml`, HMAC key in `secrets/` (ConfidentialStore).
In-memory registry snapshot, key cache and metrics.

**Testing**: `mvn -pl core test` (unit), `mvn -pl test verify` (functional, `JenkinsRule`), `yarn test`
(Vitest), spotless/SpotBugs/ESLint/Stylelint as in CI.

**Target Platform**: Jenkins controller (Linux/Windows/macOS JVM), weekly release line `2.59x`; browsers supported by
Jenkins core UI.

**Project Type**: Web application server (monolithic Maven multi-module: `core`, `war`, `test`, `cli`,
`websocket`, front end in `src/main/js`).

**Performance Goals**: Exchange p95 < 150 ms with cached keys (SC-006); 256 exchanges/min for one account, all
succeed (SC-007); 4,000 token-authenticated calls/min with zero config reads/writes (SC-009); token check
O(grants) with no locks on the read path.

**Constraints**: No config I/O on the request path (FR-031); last-use flush ≤ 1/min (FR-012); history writes
asynchronous (FR-038); only HTTPS issuers via configured proxy (FR-014); unknown-`kid` refresh ≤ 1/min/provider;
CSP-compliant UI (no inline JS); FIPS-140 mode compatible algorithms (HmacSHA256, SHA-256, RSA/EC from JDK);
binary compatibility for plugins (no signature changes to existing public API, only behavioural changes listed in
[contracts/java-api.md](./contracts/java-api.md)).

**Scale/Scope**: Bounds per account: 20 grants, 50 rules, 20 static tokens, history 200 + 50 entries; expected
hundreds to low thousands of accounts per controller; ~60 new Java classes in core, ~25 Jelly views, ~4 JS
modules, ~20 functional test classes.

All items above are resolved; there are no remaining NEEDS CLARIFICATION markers (see [research.md](./research.md),
R1–R23).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no
project-specific principles. Per the instruction to proceed without clarification, the gates below are derived
from this repository's own binding conventions (`CONTRIBUTING.md`, the Jenkins core review practices visible in the
code base, and the spec's security decisions). Each is evaluated before and after design.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | **Use existing stack and structure** — Java/Stapler/Jelly in `core`, tests in `core` + `test`, JS in `src/main/js` (user input, CONTRIBUTING) | PASS | PASS — all code lands in existing modules; no new module. |
| G2 | **No new third-party runtime dependency in core** without strong justification (core classpath is shared by all plugins) | PASS (to verify in R8) | PASS — JWS verification built on JDK crypto + json-lib (R8). |
| G3 | **Backward compatibility** — no breaking changes to public API; new API minimal, `@since TODO`; internals `@Restricted(NoExternalUse.class)` | PASS | PASS — only additive types + documented behavioural changes for service-account authentications ([java-api.md](./contracts/java-api.md)). Behaviour for human users unchanged. |
| G4 | **Security by default** — CSRF (`@POST` + crumbs), permission checks on every endpoint, escaping of untrusted data, no secrets at rest in clear, CSP-compliant UI | PASS | PASS — exchange endpoint is the only crumb-exempt route and is unauthenticated by design; tokens hashed (static) or never stored (exchanged); claims escaped; signature never stored. |
| G5 | **Tests accompany changes** — unit tests in `core`, `JenkinsRule` functional tests in `test` for each behaviour; frontend tests where logic exists | PASS | PASS — test map in [quickstart.md](./quickstart.md#1-automated-validation) covers every story and the FR-002/FR-031 invariants. |
| G6 | **Performance of hot paths** — no I/O or global locks per request | PASS | PASS — copy-on-write registry, LongAdder metrics, async flushers (R4, R16). |
| G7 | **Localization & accessibility** — strings in `Messages.properties`/view `.properties`, design-library components | PASS | PASS — R18. |
| G8 | **Formatting/linting** — spotless, SpotBugs, ESLint, Stylelint must pass | PASS | PASS — no generated code exempted. |
| G9 | **Feature flag / safe rollout** (spec assumption) | PASS | PASS — R21 system property kill-switch. |

No violations; Complexity Tracking lists the deliberate complexity that a reviewer is likely to question.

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
│   ├── token-formats.md
│   ├── http-ui-routes.md
│   ├── casc-schema.md
│   └── java-api.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/
├── ServiceAccounts.java                     # public static API + feature flag (R21)
├── ServiceAccount.java                      # persisted account (config.xml)
├── Grant.java, TrustRule.java, StaticToken.java, ChangeLogEntry.java
├── PermissionCatalog.java                   # offered permissions (FR-005)
├── ServiceAccountStore.java                 # XmlFile I/O under <folder>/service-accounts/
├── ServiceAccountRegistry.java              # @Extension, in-memory snapshot + indexes (R4)
├── ServiceAccountItemListener.java          # rename/move/delete of folders (FR-009)
├── ServiceAccountUsage.java, ServiceAccountUsageFlusher.java     # FR-012
├── ScopeCheck.java, ScopeCheckResult.java   # "can't give more than you have" (FR-006)
├── ScopedACL.java                           # ACL decorator (R5, FR-029)
├── ScopeInheritanceBlocker.java             # public ExtensionPoint
├── ServiceAccountAuthentication.java        # public
├── ServiceAccountUserDetails.java           # for SecurityListener (FR-033)
├── ServiceAccountTokenFilter.java           # Bearer (R12)
├── ServiceAccountBasicHeaderAuthenticator.java
├── ServiceAccountLoginGuard.java            # FR-002 realm-login refusal (R13)
├── StaticTokens.java                        # generate/hash/verify (R6)
├── ExchangedTokenCodec.java                 # HMAC token encode/decode/validate (R6, R7)
├── ServiceAccountCause.java                 # public (R14)
├── ServiceAccountMetrics.java               # public read-only (R20)
├── ServiceAccountsConfiguration.java        # CasC facade (R19)
├── ImportFromUser.java                      # FR-041
├── exchange/
│   ├── ServiceAccountsRootAction.java       # UnprotectedRootAction "service-accounts" (R11)
│   ├── ExchangeCrumbExclusion.java
│   ├── TokenExchangeService.java            # processing order per contract
│   ├── RuleMatcher.java, RuleEvaluation.java, GlobPattern.java
│   └── ExchangeHistory.java, ExchangeHistoryEntry.java, ExchangeHistoryWriter.java, ClaimMasking.java
├── oidc/
│   ├── WorkloadIdentityConfiguration.java   # GlobalConfiguration (Security category)
│   ├── WorkloadIdentityProvider.java, ProviderType.java, NormalizedClaims.java
│   ├── ProviderKeyCache.java, ProviderKeyRefresher.java (AsyncPeriodicWork), ProviderKeyRefreshMonitor.java
│   ├── Jwks.java, JwsVerifier.java, IdTokenVerifier.java, StrictJson.java
└── ui/
    ├── ServiceAccountsAction.java, ServiceAccountsActionFactory.java   # folder tab
    ├── AccountPage.java, RulesPage.java, TokensPage.java, HistoryPage.java, RuleTesterPage.java, FolderPicker.java
    └── ServiceAccountsManagementLink.java   # Manage Jenkins » Service Accounts (+ import)

core/src/main/resources/jenkins/security/serviceaccounts/**   # Jelly views, *.properties, Messages.properties
core/src/main/java/{hudson/model/AbstractItem,Job,View,Node,User}.java,
core/src/main/java/{hudson/slaves/Cloud,jenkins/model/IComputer,jenkins/model/Jenkins}.java   # ScopedACL.decorate(...)
core/src/main/java/hudson/model/User.java                     # no records / null current() for service accounts
core/src/main/java/hudson/security/SecurityRealm.java         # add ServiceAccountTokenFilter
core/src/main/java/hudson/security/AuthenticationProcessingFilter2.java,
core/src/main/java/jenkins/security/BasicHeaderRealPasswordAuthenticator.java,
core/src/main/java/jenkins/security/BasicHeaderProcessor.java # login guard, exchange-path skip
core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java # extract shared hashing helper
core/src/main/java/jenkins/model/ParameterizedJobMixIn.java   # ServiceAccountCause
core/src/test/java/jenkins/security/serviceaccounts/**        # unit tests (R23)

src/main/js/pages/service-accounts/
├── scope-editor.js        # grant rows, folder picker, permission warnings
├── rule-editor.js         # provider-specific repository hints (FR-017), PR guard warning
├── token-dialog.js        # show-once token value + copy button
└── rule-tester.js         # history entry / ID token test calls
webpack.config.js          # new entries for the above

test/src/test/java/jenkins/security/serviceaccounts/**        # functional tests (see quickstart.md)
test/src/test/java/jenkins/security/serviceaccounts/FakeOidcIssuer.java   # test issuer with RSA/EC keys
```

**Structure Decision**: Single existing Maven multi-module project. Production Java goes into the `core` module
under a new `jenkins.security.serviceaccounts` package (next to `jenkins.security.apitoken`, which it mirrors), with
small, targeted edits to existing core classes listed above. Views follow core's convention of resources mirroring
the Java package; front-end behaviour goes into `src/main/js/pages/service-accounts` and is registered in
`webpack.config.js`. Unit tests live in `core/src/test`, `JenkinsRule` tests in `test/src/test`.

## Implementation phases (input for `/speckit-tasks`)

1. **Foundation** — model, store, registry, permission catalog, feature flag, folder listener (FR-001–FR-005, FR-009).
2. **Authentication & authorization** — `ServiceAccountAuthentication`, `ScopedACL` + core `getACL()` decoration,
   login guard and `User` changes, static tokens, Basic/Bearer authentication, security events, crumb semantics,
   build cause (FR-002, FR-003, FR-010–FR-012, FR-028–FR-033). *Delivers Stories 1, 2 and static-token part of 5.*
3. **Folder-owner UI** — tab, account pages, scope editor, privilege check, concurrency, change log
   (FR-006–FR-008, FR-037, FR-043).
4. **Providers** — configuration, presets, discovery/JWKS fetch, key cache, refresh monitor, invalidate-all
   (FR-013–FR-015). *Story 10.*
5. **Keyless exchange** — JWS verifier, normalization, rules + PR guard, exchange endpoint, exchanged tokens and
   revocation checks (FR-016–FR-027, FR-030). *Stories 3, 4, 5, 6, 8, 9.*
6. **Debuggability** — exchange history, masking, rule tester (FR-034–FR-038). *Story 7.*
7. **Administration** — Manage Jenkins list, import from user, metrics/logging, CasC facade (FR-039–FR-042). *Story 11.*
8. **Hardening** — performance tests (SC-006, SC-007, SC-009), security negative tests, documentation of token
   prefixes for secret scanners, flip feature flag default.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| A plugin's `AccessControlled` bypasses core `getACL()` and asks the strategy directly, leaking anonymous/everyone grants to a service account. | Service-account authentications carry no authorities and a non-colliding name; root ACL also decorated; document in java-api; add a test with `MockAuthorizationStrategy` granting `authenticated` everything to prove no leakage through core paths. |
| Security realms that override `createFilter` without `super` lose Bearer support. | Basic remains via `BasicHeaderProcessor`; documented limitation; admin page shows a warning when the filter is not installed (detected at first request). |
| Custom JWS code has a verification bug. | Strict allow-list of algorithms, key/alg binding, negative test corpus (alg confusion, `none`, `crit`, duplicate claims, wrong curve), independent security review before enabling by default. |
| Ancestor folders of a grant become readable (Item/Read) to the bot for URL traversal. | Recorded deviation (R5); only Item/Read, children still filtered; called out in the scope editor help. |
| `User.current()` returning `null` for bot requests surprises plugins. | Same as anonymous/`SYSTEM` behaviour they already handle; covered by tests on core call sites (build, CLI, API). |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. Deliberate complexity recorded for reviewers:

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| In-house JWS/JWKS verification (R8) | Verify GitHub/GitLab ID tokens in core | Adding a JOSE library to core would leak onto every plugin classpath and clash with bundled versions. |
| `ScopedACL` decoration of core `getACL()` funnels (R5) | FR-029: scope instead of authorization strategy | Wrapping the strategy object breaks `instanceof` checks; strategy-specific integration would need every authorization plugin changed. |
| Self-contained tokens re-validated against in-memory state (R7) | FR-026/FR-030/FR-031 together | Stored tokens need writes per exchange; pure self-contained tokens cannot be revoked. |
| Two-tier exchange history (R16) | FR-034 flood protection | A single buffer can be flushed out by anyone on a public CI platform. |
