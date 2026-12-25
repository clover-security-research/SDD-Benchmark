# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Folder owners get folder-owned, non-human **service accounts** whose tokens can do only what the
owner selected (and holds themselves); GitHub Actions and GitLab CI pipelines exchange their
platform identity token for a short-lived Jenkins token at `POST /service-accounts/exchange`.

Technical approach (details and alternatives in [research.md](research.md)):

- Built in Jenkins core as a new package `jenkins.security.serviceaccounts`, with no new
  third-party dependency.
- A service account is **not** a `User`. Requests carry a dedicated `ServiceAccountAuthentication`;
  an ACL decorator applied where core hands out ACLs decides every permission for it from the
  token's scope, without consulting the installed authorization strategy; two backstops make any
  missed path fail closed.
- Accounts are stored inside the owning folder's directory, so they follow renames and moves, die
  with the folder and never attach to a same-named successor. Everything a token check needs is
  held in memory.
- Static tokens are random values stored as SHA-256. Exchanged tokens are self-contained,
  HMAC-signed values that are additionally checked against live in-memory account state on every
  permission check — restart-safe, instantly revocable, no storage access per check.
- Identity tokens are verified with JDK crypto against cached provider key sets; pull-request runs
  can only match rules whose Event is literally `pull_request`.
- Jelly UI on the folder and under *Manage Jenkins*; exchange history, rule tester, change history,
  counters and a build cause for attribution.

## Technical Context

**Language/Version**: Java, compiled and tested on JDK 21 and 25 (repository baseline); Jelly views; JavaScript (ES modules, colocated adjuncts) and SCSS for UI behaviour and styling

**Primary Dependencies**: existing core stack only — Stapler, Spring Security (`spring-security-web`), XStream (`XmlFile`), `net.sf.json`, commons-codec, JDK `java.security` and `java.net.http` (through `ProxyConfiguration`); no new libraries

**Storage**: XML files under `$JENKINS_HOME` — per-account records inside the owning folder's directory, controller-wide configuration and cached provider keys at the top level, HMAC key under `secrets/`; in-memory registry for all request-time decisions (layout in [data-model.md](data-model.md))

**Testing**: JUnit 5 — plain unit tests in `core/src/test` (Mockito, Hamcrest); functional tests in `test/src/test` with `@WithJenkins`/`JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy`, `CLICommandInvoker`, HtmlUnit; an in-test OIDC issuer (generated keys, local HTTPS endpoint or injected key source); `yarn lint` for JS/SCSS

**Target Platform**: Jenkins controller (servlet container, Jetty-based WAR) on Linux/Windows/macOS; clients are browsers, CI pipelines, scripts and the Jenkins CLI

**Project Type**: feature inside an existing server application (Maven multi-module: `core`, `war`, `test`, `cli`, …)

**Performance Goals**: exchange p95 < 150 ms with provider keys cached (SC-007); 256 exchanges per account per minute (SC-008); 4,000 token-authenticated calls per minute with zero persistent-storage reads or writes per token check (SC-009)

**Constraints**: no behaviour change for human users and existing API tokens (SC-014); no credential-usable value in any page, log, file or response except the one-time creation/exchange response (SC-012); revocation effective on the next request and across restarts (SC-006); exchange request ≤ 16 KiB; provider keys trusted ≤ 24 h without refresh; outbound fetches HTTPS-only through the configured proxy; binary compatibility of existing public core API preserved

**Scale/Scope**: thousands of folders, up to a few thousand service accounts per controller, tens of rules and tokens per account, 200 + 50 history entries and 500 change records per account; 57 functional requirements across 11 user stories; roughly 45 new Java classes, 25 Jelly views, edits to about 12 existing core files

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it
imposes no gates. Rather than invent a constitution in this step, the gates below are taken from
the repository's own rules (`CONTRIBUTING.md`, build configuration, existing security code) and
are used as the standard for this plan.

| # | Gate (source) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use the repository's languages, frameworks, structure and conventions (user instruction; `CONTRIBUTING.md`) | PASS | PASS — Java/Jelly/adjunct JS in `core`, tests in `core` and `test`, `Messages.properties` localization, `@Restricted` for internals |
| G2 | No new dependency in core without strong need (BOM, licence and plugin class-loading impact) | PASS | PASS — JDK crypto and existing libraries only (research R8) |
| G3 | Backward compatibility: existing public API and behaviour for humans and API tokens unchanged | PASS | PASS — additive API only; ACL decorator is identity when the feature is unused; existing auth suites run unmodified (quickstart) |
| G4 | Security-sensitive changes fail closed and are covered by tests | PASS | PASS — two backstops behind the ACL decorator (R2, R3); every refusal path has a named test area below |
| G5 | Every functional change ships with automated tests | PASS | PASS — test layout below maps to each user story |
| G6 | Formatting and static checks pass (Spotless, Checkstyle, SpotBugs, ESLint/Prettier/Stylelint, access-modifier checker) | PASS | PASS — no exemptions planned |
| G7 | No secrets in logs or persisted state | PASS | PASS — hashes and metadata only (R6, R12) |

No violations; Complexity Tracking is empty. If a constitution is ratified later, this section
must be re-evaluated against it.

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
│   ├── token-authentication.md
│   ├── management-http.md
│   └── configuration-and-extension-api.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/        # NEW package
├── ServiceAccounts.java                 # facade: feature switch, lookups, public helpers
├── ServiceAccountsConfiguration.java    # controller-wide config (providers, limits, switch, declared accounts)
├── ServiceAccount.java, Grant.java, PermissionCatalog.java, StaticToken.java
├── ServiceAccountRegistry.java          # in-memory snapshots, loading, ItemListener, folder/item ids
├── ServiceAccountStore.java             # XmlFile persistence inside folder directories, write-behind
├── ServiceAccountAuthentication.java    # request identity
├── ServiceAccountACL.java               # scope enforcement decorator
├── ScopeChecker.java                    # "no more than you have", exclusions
├── auth/
│   ├── ServiceAccountBasicHeaderAuthenticator.java   # BasicHeaderAuthenticator extension
│   ├── ServiceAccountBearerFilter.java
│   ├── StaticTokenService.java, ExchangedTokenCodec.java, TokenValidator.java
│   └── UsageRecorder.java               # in-memory counters + PeriodicWork flush
├── oidc/
│   ├── WorkloadIdentityProvider.java, ProviderType.java
│   ├── JwtVerifier.java, Jwk.java, KeySetCache.java, KeyRefreshWork.java, OidcMetadataClient.java
│   └── ClaimNormalizer.java, GitHubActionsNormalizer.java, GitLabCiNormalizer.java, NormalizedClaims.java
├── rules/
│   ├── TrustRule.java, GlobPattern.java, RuleMatcher.java, RuleEvaluation.java
├── exchange/
│   ├── ServiceAccountsRootAction.java   # UnprotectedRootAction: POST /service-accounts/exchange
│   ├── ExchangeCrumbExclusion.java, ExchangeService.java, TokenReuseTable.java, RateLimiter.java
│   └── ExchangeHistory.java, ExchangeHistoryEntry.java, UnverifiedAttempt.java
├── ui/
│   ├── ServiceAccountsFolderAction.java (+ TransientActionFactory), ServiceAccountPage.java
│   ├── RuleTester.java, ProvidersManagementLink.java, ServiceAccountsManagementLink.java, ImportFromUser.java
├── audit/
│   ├── ChangeLog.java, ChangeRecord.java, ServiceAccountMetrics.java
└── ServiceAccountCause.java

core/src/main/resources/jenkins/security/serviceaccounts/   # NEW: Messages.properties, Jelly views,
                                                            # help files, colocated adjunct .js/.css per page

core/src/main/java/  (EDITS to existing files)
├── hudson/security/ACL.java                      # backstop in final context-based checks
├── hudson/security/SecurityRealm.java            # add bearer filter after BasicHeaderProcessor
├── jenkins/model/Jenkins.java, hudson/model/AbstractItem.java, Job.java, View.java,
│   Node.java, Computer.java, User.java, hudson/slaves/Cloud.java    # wrap getACL()
├── jenkins/model/ParameterizedJobMixIn.java, hudson/cli/BuildCommand.java   # ServiceAccountCause
├── jenkins/security/SecurityListener.java        # new callback
└── jenkins/security/ApiCrumbExclusion.java       # only if a shared attribute constant is introduced

core/src/test/java/jenkins/security/serviceaccounts/        # unit tests (no Jenkins instance)
├── oidc/JwtVerifierTest, GitHubActionsNormalizerTest, GitLabCiNormalizerTest
├── rules/GlobPatternTest, RuleMatcherTest (incl. pull-request matrix for SC-005)
├── auth/ExchangedTokenCodecTest
└── exchange/RateLimiterTest, TokenReuseTableTest

test/src/test/java/jenkins/security/serviceaccounts/        # functional tests (@WithJenkins)
├── ServiceAccountCrudTest, ScopeEnforcementTest, NoMoreThanYouHaveTest, SharedFolderGrantTest
├── StaticTokenAuthTest, BearerAndBasicTest, CliAuthTest, IdentityConfusionTest
├── ExchangeEndpointTest, PullRequestIsolationTest, TokenReuseTest, ExchangeLoadTest
├── RevocationTest, RestartSurvivalTest, FolderLifecycleTest, TokenCheckNoIoTest
├── ProviderManagementTest, KeyRefreshTest, HistoryAndTesterTest, NoSecretsLeakTest
├── BuildCauseTest, BuildAuthorizationTest, AuditAndMetricsTest, ConfigurationBindingTest
├── ImportFromUserTest, ManagementAccessControlTest
└── support/TestOidcIssuer.java, IdentityTokens.java
```

**Structure Decision**: one new package in the existing `core` module (sub-packages by concern),
its resources beside it under `core/src/main/resources`, small targeted edits to the existing core
files listed above, unit tests in `core/src/test` and instance-level tests in the existing `test`
module. No new module, no changes to `war`, `cli`, `websocket` or the bundled front-end build
(`src/main/js`, `src/main/scss`) beyond styles if a shared component needs them.

## Design overview

Detailed reasoning is in [research.md](research.md); this section fixes what gets built.

### Request path for a service-account token

1. `BasicHeaderProcessor` → `ServiceAccountBasicHeaderAuthenticator`, or `ServiceAccountBearerFilter`:
   only values starting with `jsa_` are handled; anything else flows through unchanged.
2. `TokenValidator` resolves the token in memory to a `ServiceAccountAuthentication`
   (static: SHA-256 lookup; exchanged: HMAC check + payload decode). Failure → 401.
3. The chain runs in `ACL.as2(auth)` with the crumb-exemption attribute set;
   `SecurityListener.fireServiceAccountAuthenticated` is called; usage is counted in memory.
4. Each permission check reaches `ServiceAccountACL`, which re-validates the token against the
   current registry snapshot and evaluates scope ([contracts/token-authentication.md](contracts/token-authentication.md)).

### Exchange path

rate limit → feature on, root URL set → `JwtVerifier` (issuer, key, signature, time, audience) →
normalize claims → account by id (must exist and be enabled) → rules in order → reuse table or new
token → history entry (write-behind) → response
([contracts/exchange-endpoint.md](contracts/exchange-endpoint.md)).

### Management path

Human check → `Item.CONFIGURE`/`ADMINISTER` → for widening actions `ScopeChecker` in each grant
folder → mutate an immutable snapshot → save `account.xml` → swap registry snapshot → change record
and audit log ([contracts/management-http.md](contracts/management-http.md)).

### Requirement coverage

| Requirements | Delivered by |
|---|---|
| FR-001 – FR-004, FR-010 – FR-012 | `ServiceAccount`, `ServiceAccountRegistry`, `ServiceAccountStore`, folder action; research R2, R4 |
| FR-005 – FR-009 | `PermissionCatalog`, `Grant`, `ScopeChecker`; R5, R15 |
| FR-013 – FR-015 | `StaticToken`, `StaticTokenService`, `UsageRecorder`; R6 |
| FR-016 – FR-018 | `ServiceAccountsConfiguration`, `WorkloadIdentityProvider`, `KeySetCache`, `KeyRefreshWork`; R9, R17 |
| FR-019 – FR-027 | `TrustRule`, `GlobPattern`, `RuleMatcher`, normalizers; R10 |
| FR-028 – FR-036 | `ServiceAccountsRootAction`, `ExchangeService`, `JwtVerifier`, `TokenReuseTable`, `RateLimiter`, `ExchangedTokenCodec`; R6, R8, R11 |
| FR-037 – FR-042 | authenticator, bearer filter, `TokenValidator`, `ServiceAccountACL`, ACL backstop; R3, R6, R7 |
| FR-043 – FR-044 | `ServiceAccountCause`, `ServiceAccounts.authenticationFor`; R13 |
| FR-045 – FR-053 | `ExchangeHistory`, `RuleTester`, UI classes, management links; R12, R14 |
| FR-054 – FR-055 | `ChangeLog`, audit logger, `SecurityListener` callback, `ServiceAccountMetrics`; R12 |
| FR-056 | `ServiceAccountsConfiguration` data binding; R16 |
| FR-057 | `ImportFromUser`; R18 |

### Suggested build order (input for `/speckit-tasks`)

1. **Foundation**: package, configuration, permission catalogue, account model, store, registry,
   folder/item ids, `ItemListener`.
2. **Enforcement core**: `ServiceAccountAuthentication`, `ServiceAccountACL`, `getACL()` wrapping,
   ACL backstop — with scope-enforcement tests before any token can be issued.
3. **US1**: folder UI, create/scope with `ScopeChecker`, static tokens, Basic/Bearer/CLI, build cause.
4. **US4**: disable/enable/delete/narrow/revoke and restart behaviour (static tokens).
5. **US8 + US2 + US3**: providers and keys, verifier, normalizers, rules, exchange endpoint,
   exchanged-token codec and validation, pull-request isolation; extend US4 tests to exchanged tokens.
6. **US6, US7**: cross-folder grants with exclusions and incoming-grant view; multi-provider rules.
7. **US5, US10**: history, tester, change history, audit log, counters.
8. **US9**: reuse table, rate limits, load and no-I/O tests.
9. **US11**, configuration binding, help texts and localization bundle.

### Risks to watch during implementation

| Risk | Mitigation |
|---|---|
| A plugin obtains an ACL directly from the authorization strategy, bypassing the decorator | anonymous-token backstop + denial in `ACL`'s final methods; `ScopeEnforcementTest` runs against `MockAuthorizationStrategy`, `FullControlOnceLoggedIn` and `UNSECURED` |
| Wrapping `getACL()` changes behaviour for plugins that inspect the ACL's type | decorator is not applied while no service account exists or the feature is off; called out for reviewers (research R3) |
| Provider claim names or event lists differ from what R10 assumes | fixtures taken from current provider documentation when writing normalizer tests; detection is over-inclusive by design |
| Items restricted after a grant was approved stay reachable | visible approver/approval time, re-check action; documented (research R5) |
| Security realms with a fully custom filter chain do not get bearer support | Basic works wherever `BasicHeaderProcessor` is present; documented (research R7) |
| Folder rename breaks Basic user names in scripts | spec assumption; Bearer is recommended in help text |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations to justify.
