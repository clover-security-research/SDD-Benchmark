# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add first-class, **folder-owned service accounts** to Jenkins core. Each account has an explicit **scope** (ordered grants of offered item permissions on folders), **static tokens** (the user API-token format, 1–90 days) and **trust rules**. Rules let GitHub Actions and GitLab CI jobs exchange their platform-issued OIDC ID token at `POST /service-accounts/exchange` for a short-lived, self-contained, HMAC-signed `jsa_…` token.

The technical approach (details in [research.md](research.md)):
- An in-memory `ServiceAccountStore`, persisted with `XmlFile` under `$JENKINS_HOME/service-accounts/<uuid>/`.
- A service-account branch in the existing `Authorization` header processing (Basic + new Bearer).
- An ACL decorator at core's ACL-resolution sites, which makes the scope the **only** source of permissions for service-account principals (with a fail-closed guard in `ACL`).
- A small strict JWS verifier on JDK crypto plus json-lib, so no new dependency.
- Provider configuration as a Security-category `GlobalConfiguration` with hourly, proxy-aware key refresh.
- Jelly/JS UI as a folder tab and *Manage Jenkins* pages.
- A JCasC-compatible data-bound model.

The nine PRD corrections in the spec (D1–D9) are carried into the design: per-run token reuse, cross-folder saver check, no replayable history, PR-only rules, providers per rule, per-request state re-check, no self-management, reserved ids, and abuse limits.

## Technical Context

**Language/Version**: Java 21 (core targets Java 21; builds on JDK 21/25), Jelly + Stapler views, JavaScript (webpack bundle in `war/src/main/js`, linted with ESLint/Prettier), SCSS for any styling

**Primary Dependencies**:
- Existing core libraries only: Stapler, Spring Security 6 (`spring-security-web`), XStream (`Jenkins.XSTREAM2`), json-lib (`net.sf.json`), Guava, JDK `java.net.http.HttpClient` via `hudson.ProxyConfiguration`, JDK `java.security` (RSA/RSASSA-PSS/ECDSA, HMAC).
- **No new third-party dependency** (research R9).

**Storage**:
- Files under `$JENKINS_HOME`, via `XmlFile`/`AtomicFileWriter`:
  - `service-accounts/<uuid>/{config.xml, token-stats.xml, exchange-history.xml, changes.xml}`
  - `jenkins.security.serviceaccounts.oidc.WorkloadIdentityConfiguration.xml`
  - the HMAC signing key in `secrets/` via `HMACConfidentialKey`.
- A marker `UserProperty` on a `users/` record per account.

**Testing**:
- JUnit 5 + Hamcrest + Mockito in `core/src/test/java` (pure logic).
- `jenkins-test-harness` (`@WithJenkins`/`JenkinsRule`, `JenkinsSessionExtension` for restart, `MockFolder`, `MockAuthorizationStrategy`, `@TestExtension` OIDC issuer) in `test/src/test/java`.
- CLI via `jenkins-cli.jar` `-http`/`-webSocket` with `-auth`/`-bearer`.
- Vitest/ESLint for JS.

**Target Platform**: Jenkins controller (servlet container via Winstone/Jetty 12, Linux/Windows/macOS), shipped in `jenkins.war`

**Project Type**: Web application, packaged as a server-side Java library (`core`) and a WAR (`war`) in the existing Maven multi-module build

**Performance Goals**:
- p95 exchange < 150 ms with cached keys (SC-006).
- 256 exchanges per run per minute all succeed with one minted token (SC-007).
- 4,000 token-authenticated calls/min with zero config-file I/O from token checks (SC-008).

**Constraints**:
- **Authentication and permission checks**:
  - No disk I/O on the authentication or permission hot path, and no disk write per exchange.
  - Constant-time MAC and hash comparisons.
  - Root URL taken only from configuration.
- **Request limits**:
  - Request body ≤ 64 KB; ID token ≤ 16 KB; Jenkins token ≤ 8 KB.
  - Clock skew 60 s.
  - Unknown-`kid` refresh ≤ 1/min per provider.
- **Content Security Policy**: CSP-compatible UI (no inline scripts).
- **Existing behavior unchanged**: human users, API tokens and authorization strategies behave exactly as before (FR-051).

**Scale/Scope**:
- Hundreds of folders and accounts per controller, ≤ 200 history entries per account, and a few registered providers.
- 51 functional requirements and 11 user stories.
- About 45 new Java classes, around 25 Jelly views with `Messages.properties`, about 8 modified core classes, and 14 functional and roughly 10 unit test classes.

No *NEEDS CLARIFICATION* remains. All unknowns (folder abstraction, persistence, authorization hook, Bearer handling, JWT library, CasC without a plugin dependency, metrics without a metrics library) are resolved in [research.md](research.md) R1–R19.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: no principles have been ratified. With nobody available to ratify one, there are no constitutional gates that could fail. Rather than check nothing, this plan uses the repository's own binding conventions (`CONTRIBUTING.md`, core review practice and the spec's security decisions) as the gates.

| Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|
| G-1 Fits existing modules, languages and conventions (user input; `CONTRIBUTING.md`) | PASS | PASS | Only `core`, `war` (JS) and `test` change; standard `@Extension`, `GlobalConfiguration`, `TransientActionFactory`, `ManagementLink`, `UnprotectedRootAction` and `CrumbExclusion` patterns are used. |
| G-2 No new third-party dependency in core without strong justification (core/BOM practice) | PASS | PASS | R9 chooses an in-house JWS verifier on JDK crypto. |
| G-3 Backward compatibility, with new API restricted (`access-modifier-checker`) | PASS | PASS | New types are `@Restricted(NoExternalUse.class)`. The only public-surface additions are `ServiceAccountCause` (it extends `UserIdCause`) and `BasicHeaderProcessor` Bearer handling, which passes through non-service-account Bearer values (R6). Human authentication is unchanged (FR-051). |
| G-4 Security review items from the spec (D1–D9) are reflected in design | PASS | PASS | D1→R12, D2→data model §1 rule 5, D3→R14/data model §8, D4→R11, D5→data model §3, D6→data model §6, D7→R5(4), D8→R4, D9→R10/R13/R14. |
| G-5 Tests accompany changes: unit tests in `core`, functional tests in `test` (`CONTRIBUTING.md` "Testing changes") | PASS | PASS | [quickstart.md](quickstart.md) maps every user story to a test class, plus regression tests for existing auth. |
| G-6 Formatting and static analysis (`spotless`, SpotBugs, ESLint/Prettier) | PASS | PASS | Commands are in the quickstart. |
| G-7 Localization (`Messages.properties`, Jelly `.properties`) and accessible UI using the core design library | PASS | PASS | R19. |
| G-8 No secrets at rest in plain text, and no credential leakage via UI or API (Jenkins security practice) | PASS | PASS | Only hashes for static tokens; HMAC key in `ConfidentialStore`; history without signatures; exported APIs exclude values and hashes. |

**Result**: PASS. No violations, so Complexity Tracking stays empty. A ratified constitution later should re-run this check.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── exchange-api.md
│   ├── token-formats.md
│   ├── web-ui-routes.md
│   └── configuration-as-code.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/
├── ServiceAccount.java                     # entity (data-model §1)
├── Grant.java, TrustRule.java              # §2, §3
├── OfferedPermissions.java                 # FR-006 allowlist
├── ServiceAccountStore.java                # in-memory registry, load/save, indexes (R3)
├── ServiceAccountFolders.java              # folder predicate & lookup (R2)
├── ServiceAccountItemListener.java         # rename/move/delete (R16)
├── ServiceAccountUserProperty.java         # marker on User record (R4)
├── ServiceAccountIdentityGuardFilter.java  # reserved-id enforcement (R4)
├── ServiceAccountAuthentication.java       # principal (§7)
├── ServiceAccountBasicHeaderAuthenticator.java  # Basic + shared token resolution (R6)
├── ServiceAccountTokenAuthenticator.java   # static/exchanged resolution, per-request checks
├── ServiceAccountACL.java                  # ACL decorator (R5)
├── ServiceAccountPermissions.java          # saver check, management guard (FR-010, FR-015)
├── ServiceAccountTokenCodec.java           # jsa_ format, HMACConfidentialKey (R8)
├── IssuedToken.java, ReuseKey.java         # reuse cache/active tokens (R12)
├── StaticTokenStats.java, StaticTokenStatsFlusher.java  # FR-019
├── ExchangeHistory.java, ExchangeHistoryEntry.java, RuleReason.java  # R14
├── RuleEvaluator.java, TrustGlob.java      # R11
├── ServiceAccountCause.java                # R15
├── ServiceAccountMetrics.java              # R18
├── ChangeRecord.java, ServiceAccountChangeLog.java  # FR-050
├── ServiceAccountsFolderAction.java, ServiceAccountsFolderActionFactory.java  # folder tab
├── ServiceAccountPage.java                 # account sub-pages (rules, tokens, history, tester)
├── ServiceAccountsManagementLink.java      # admin list + import (FR-046, FR-047)
├── ServiceAccountsRootAction.java          # /service-accounts/exchange (R13)
├── ServiceAccountExchangeCrumbExclusion.java
├── ServiceAccountsConfiguration.java, ServiceAccountDefinition.java,
│   GrantDefinition.java, TrustRuleDefinition.java  # CasC model (R17)
└── oidc/
    ├── WorkloadIdentityConfiguration.java  # GlobalConfiguration (Security)
    ├── WorkloadIdentityProvider.java       # + presets, testConnection
    ├── ProviderType.java                   # GitHub/GitLab claim mapping (FR-026)
    ├── NormalizedClaims.java
    ├── IdTokenVerifier.java, JwkSet.java, Jwk.java, Jose.java  # R9
    ├── WorkloadIdentityKeyRefresher.java   # AsyncPeriodicWork hourly
    └── WorkloadIdentityKeyRefreshMonitor.java  # AdministrativeMonitor

core/src/main/java/ (modified)
├── hudson/security/ACL.java                       # fail-closed guard in final check methods (R5)
├── hudson/security/SecurityRealm.java             # commonFilters(): add guard filter (R4)
├── hudson/security/HudsonPrivateSecurityRealm.java # refuse reserved ids on sign-up (R4)
├── jenkins/security/BasicHeaderProcessor.java     # Bearer branch (R6)
├── jenkins/model/Jenkins.java, hudson/model/{AbstractItem,Job,View,Node,User}.java,
│   hudson/slaves/Cloud.java, jenkins/model/IComputer.java   # ServiceAccountACL.wrap(...) (R5)
├── jenkins/model/ParameterizedJobMixIn.java, hudson/model/ParametersDefinitionProperty.java  # cause (R15)
└── hudson/model/User.java                         # refuse rename/creation onto reserved ids (R4)

core/src/main/resources/jenkins/security/serviceaccounts/
├── Messages.properties                     # all user-visible strings
├── ServiceAccountsFolderAction/{index,new,externalAccess}.jelly (+ .properties)
├── ServiceAccountPage/{index,scope,rules,ruleEditor,tokens,activeTokens,history,tester,changes}.jelly
├── ServiceAccountsManagementLink/{index,import}.jelly
├── ServiceAccountCause/description.jelly
├── ServiceAccountsConfiguration/          # (no config.jelly → no UI page)
└── oidc/WorkloadIdentityConfiguration/config.jelly, oidc/WorkloadIdentityProvider/config.jelly,
    oidc/WorkloadIdentityKeyRefreshMonitor/message.jelly

war/src/main/js/pages/service-accounts/      # scope editor, folder picker, copy-once token, rule reorder, tester
├── index.js
└── (registered in webpack.config.js entry list)

core/src/test/java/jenkins/security/serviceaccounts/
├── TrustGlobTest, RuleEvaluatorTest, ServiceAccountTokenCodecTest, EffectiveScopeTest, OfferedPermissionsTest
└── oidc/IdTokenVerifierTest, ProviderTypeTest, JwkSetTest

test/src/test/java/jenkins/security/serviceaccounts/
├── ServiceAccountStaticTokenTest, ServiceAccountSharedFolderTest, TokenExchangeTest, PullRequestRuleTest,
│   ServiceAccountRevocationTest, ExchangeHistoryAndTesterTest, MirroredProvidersTest, MatrixFanOutTest,
│   WorkloadIdentityConfigurationTest, ServiceAccountImportTest, ServiceAccountsCascModelTest,
│   ServiceAccountReservedIdTest, ServiceAccountFolderLifecycleTest, ServiceAccountHotPathTest,
│   ServiceAccountRestartTest
└── TestOidcIssuer.java                      # @TestExtension issuer (discovery + JWKS + signer)
```

**Structure Decision**: Use the existing Maven multi-module layout. The production code goes in `core` (`jenkins.security.serviceaccounts` and `.oidc`), following the `jenkins.security.*` package conventions next to `ApiTokenProperty`/`apitoken`. Views go under the mirrored `core/src/main/resources` path, page JavaScript in the `war` webpack bundle, unit tests in `core/src/test/java`, and `JenkinsRule` functional tests in `test/src/test/java`. No new module is created.

## Phase 0: Outline & Research — complete

See [research.md](research.md). There are 19 decisions (R1–R19), each with a rationale and alternatives. Key ones:
- R1: implement in core.
- R2: what counts as a folder in core.
- R3: persistence and in-memory hot path.
- R4: user record plus reserved ids.
- R5: ACL decoration with a fail-closed guard.
- R6: Bearer in `BasicHeaderProcessor`.
- R8: `jsa_` HMAC token.
- R9: in-house strict JWS verification.
- R11: claim mapping and globs.
- R12: reuse key and revocation.
- R17: CasC via data binding.

## Phase 1: Design & Contracts — complete

- [data-model.md](data-model.md): entities, fields, validation rules, state transitions, and the per-request validation algorithm.
- [contracts/exchange-api.md](contracts/exchange-api.md): the exchange endpoint request and response, with error codes.
- [contracts/token-formats.md](contracts/token-formats.md): token formats, accepted headers, and permission semantics.
- [contracts/web-ui-routes.md](contracts/web-ui-routes.md): folder tab, account pages, admin pages and their access rules.
- [contracts/configuration-as-code.md](contracts/configuration-as-code.md): the YAML-facing model and apply semantics.
- [quickstart.md](quickstart.md): automated and manual validation mapped to the user stories.

**Agent context update**: this repository has no Spec Kit agent-context file or update script (`.specify/scripts/bash/` contains no `update-agent-context.sh`), and there's no `CLAUDE.md`/`AGENTS.md` to update. That step was skipped.

## Implementation notes for /speckit-tasks

The suggested ordering follows story priority and dependencies:
1. **Foundations**: entities, store, ACL decorator plus guard, authenticators, offered permissions, folder listener.
2. **US1 and US2**: UI, static tokens, saver check, external access.
3. **Exchange path**: providers, verifier, claim mapping, rules, codec, exchange endpoint (US3, US4).
4. **Revocation**: US5.
5. **P2 stories**: US6–US9.
6. **P3 stories**: US10 and US11.
7. **Cross-cutting**: metrics, change log, people badge, regression suite.

The ACL wrapping sites (R5) and the `BasicHeaderProcessor` Bearer branch (R6) are the riskiest core changes and should land with their regression tests first.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. This section is intentionally empty.
