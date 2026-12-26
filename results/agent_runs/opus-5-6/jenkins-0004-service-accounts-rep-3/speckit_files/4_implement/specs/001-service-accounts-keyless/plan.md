# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless/spec.md`

## Summary

Folder owners get service accounts whose tokens can do only what their grants say, and GitHub Actions and GitLab CI jobs can exchange their ID token for a short-lived Jenkins token.

The feature is built into core as `jenkins.security.serviceaccounts`:

- **Accounts** live in a file inside the owning folder's directory, so they follow the folder. An in-memory registry serves every check.
- **Tokens** are recognised in `HudsonFilter`, before any security realm code, by a reserved prefix. Static tokens are stored as hashes. Exchanged tokens are signed, self-contained, and checked against current account, rule and provider state on every request.
- **Permissions** for service accounts are answered from grants by a wrapper around core's ACLs. The configured authorization strategy is never consulted for them.
- **Builds** started by a service account carry a limit, applied whenever the controller runs builds as the triggering user.

## Technical Context

**Language/Version**: Java 21 (built and tested on 21 and 25); Jelly views; JavaScript and SCSS built with webpack

**Primary Dependencies**: Existing only: Stapler, Spring Security, XStream, Groovy's `JsonSlurper`, JDK `java.net.http` and `java.security`. No new dependency ([R13](./research.md#r13-verifying-id-tokens-without-a-new-library))

**Storage**: XML files through `XmlFile`: `service-accounts.xml` in each folder's directory; operational data under `$JENKINS_HOME/service-accounts/`; signing key through `HMACConfidentialKey`

**Testing**: JUnit 5 in `core/src/test`; Jenkins Test Harness in `test/src/test`; Vitest for JavaScript

**Target Platform**: Jenkins controller on every supported operating system, in the bundled Jetty

**Project Type**: Existing multi-module web application (`core`, `war`, `test`, `cli`)

**Performance Goals**: 95% of exchanges within 150 ms with warm keys; 256 exchanges per account per minute without failure; 4,000 token requests per minute with a median at most 5% above user API tokens

**Constraints**: No configuration file access per request; changes effective for every request that starts after a save; unchanged behaviour for existing users, tokens and strategies; no dependency from core on the folder plugin; works in FIPS mode

**Scale/Scope**: 63 functional requirements. Per account: 50 grants, 100 rules, 50 static tokens, 200 history entries. About 40 new classes and 20 changed ones

No open clarifications remain. Interpretations made without stakeholders are listed at the end of [research.md](./research.md#interpretations-of-the-specification-to-confirm).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's own rules (`CONTRIBUTING.md`, build configuration) and the spec's safety goals are used instead.

| Gate | Before research | After design |
|---|---|---|
| Uses existing stack, no new runtime dependency | Pass | Pass |
| Public API kept minimal and marked (`@Restricted`, `@since TODO`) | Pass | Pass: only `ServiceAccountCause` is exposed, as Beta |
| Compatibility: people, tokens and plugins behave as before | At risk: shared code changes | Pass: listed in [core-hooks.md](./contracts/core-hooks.md), each with a regression test |
| Every failure path denies access | Pass | Pass: unknown folder, limit, name or claim gives no permission |
| Pages respect the content security policy, escape by default, and use message bundles | Pass | Pass |
| Automated tests with each change; `spotless`, `checkstyle`, SpotBugs and `yarn lint` clean | Pass | Pass |

**Result**: no violations to justify. A constitution should be ratified separately with `/speckit-constitution`.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless/
├── spec.md
├── plan.md                      # This file
├── research.md                  # Decisions and findings (R1 to R21)
├── data-model.md                # Entities, storage, limits
├── quickstart.md                # Validation guide
├── contracts/
│   ├── exchange-api.md          # POST /service-accounts/exchange
│   ├── token-authentication.md  # Using tokens
│   ├── claims-and-matching.md   # Normalization and rule evaluation
│   ├── management.md            # Pages and endpoints
│   ├── configuration.md         # Configuration as code
│   └── core-hooks.md            # Changes to existing classes
├── checklists/requirements.md
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/security/serviceaccounts/
├── (package root)     # Extension entry points and shared types
│   ├── ServiceAccountRegistry, FolderRecordStore, ServiceAccountItemListener
│   ├── ServiceAccountAuthentication, ServiceAccountCause
│   ├── ServiceAccountsConfiguration            # Providers, maximum lifetime, declarations
│   └── ServiceAccountManager                   # All changes: permission checks, versioning, change log
├── model/             # ServiceAccount, Grant, GrantSet, TrustRule, StaticToken, OfferedPermissions
├── access/            # ServiceAccountAcl, TraversalWindow, ServiceAccountUsers, BuildLimits, QueueSupport
├── token/             # Credential parsing, ExchangedTokenCodec, ServiceAccountRequestAuthenticator
├── exchange/          # ExchangeAction, ExchangeService, ExchangeThrottle, ExchangeHistory
├── oidc/              # IdTokenVerifier, StrictJson, ProviderKeys, KeyRefreshWork,
│                      #   ClaimNormalizer (GitHub, GitLab), RuleMatcher, GlobPattern
├── ui/                # FolderServiceAccountsAction and factory, ServiceAccountPage,
│                      #   RuleTester, ServiceAccountsManagementLink, ImportWizard
└── monitor/           # Usage, metrics, administrative monitors, configuration-change logger

core/src/main/resources/jenkins/security/serviceaccounts/   # Jelly, help, Messages.properties
core/src/main/java/                                         # Hooks in existing classes (core-hooks.md)
src/main/js/pages/service-accounts/                         # Editor, rule tester, one-time token display
src/main/scss/pages/                                        # Styles, only where existing components do not suffice
webpack.config.js                                           # New page entry

core/src/test/java/jenkins/security/serviceaccounts/        # Unit tests
test/src/test/java/jenkins/security/serviceaccounts/        # Controller, restart and load tests
```

**Structure Decision**: One new package in `core`, split by responsibility, with views and front-end code in the repository's usual places. All changes go through `ServiceAccountManager`, so pages, configuration as code and import share one set of checks (FR-010).

## Key Flows

**Request with a token**: `HudsonFilter` finds `jksa_` → parse and look up, or verify the MAC → check against the snapshot → count usage → run the request as `ServiceAccountAuthentication` → `ServiceAccountAcl` answers each check by walking from the item up to a granted folder.

**Exchange**: size checks → provider by issuer → signature, time and audience → account → normalize → first matching rule → effective scope → mint → record. Details in [exchange-api.md](./contracts/exchange-api.md).

**Change**: signed-in person → take registry lock → compare version → validate → compute what becomes usable → check that the person holds it on each folder → write file → publish snapshot → record.

**Build**: `Queue.schedule2` attaches the cause and limit → the configured authenticator picks an identity → if it picked the bot, `authenticate2` narrows it to the limit → builds that resume by name find the same limit.

## Delivery Order

Each phase can be merged by itself. Until phase 5, everything is behind the system property `jenkins.security.serviceaccounts.enabled` (default `false`). While it is off, no page, endpoint or credential handling exists.

| Phase | Content | Stories |
|---|---|---|
| 1. Foundation | Model, folder records, registry, `GrantSet`, ACL wrapper and denials, Acegi round trip, `User` views, traversal | Enables all |
| 2. Scoped bots | Manager and delegation checks, folder page, static tokens, request authentication, cause and attribution, build limits, disable and revoke, granted-folder owners' controls | 1, 2, 5 |
| 3. Keyless | Providers and keys, verifier, normalizers, matcher, exchange endpoint, exchanged tokens, throttle, minimal provider page, basic history | 3, 4, 7 |
| 4. Operation | History page, rule tester, administrators' view, metrics, monitors, configuration as code | 6, 8 |
| 5. Adoption and release | Import, rename warning, load test, checks with real plugins, documentation, flag removed | 9 |

Phase 1 changes shared security code, so it needs review by the Jenkins security team before phase 2 builds on it.

## Test Strategy

| Area | Approach | Proves |
|---|---|---|
| Permission matrix | Every offered permission × every call path × strategies (unsecured, logged-in full control, matrix, project matrix), including generous anonymous rights | SC-003, FR-013 |
| Delegation | Table of actors and changes through page, direct POST, configuration and import | SC-004, FR-009 to FR-011 |
| Pull-request runs | Table of claim sets for all run types on both platforms against rules with and without Event | SC-005, FR-032 |
| Revocation | Issue, change, request; for each cause of invalidity | SC-006, FR-018 to FR-022 |
| Verifier | Known vectors plus `none`, HMAC with a public key, wrong key type, weak key, `crit`, deep nesting, JSON-like strings | FR-038 |
| Folder life cycle | Rename, move, delete, recreate, copy, duplicate on disk, reload, restart | FR-006, FR-023 |
| Builds | Stand-in authenticators for triggering user, fixed user, anonymous; upstream chains; merged queue items; restart; resume by name | FR-017 |
| Traversal | Ancestors by URL, API, CLI, `..` and `parent` paths | FR-015 |
| Secret leakage | Search home directory, logs, pages and exports after a full scenario | SC-013 |
| Regression | Existing API-token, Basic, crumb, user and queue tests; wrapper transparency for other authentications | FR-060 |

## Main Risks

| Risk | Mitigation |
|---|---|
| An access path that bypasses the wrapper gives a bot too much | Second denial in `SidACL`, `SparseACL` and `Unsecured`; permission matrix; security review |
| Plugins resolve builds by user name | Name-only identities have no rights; build identities carry the limit in their name; checked with real plugins before release |
| Read-only `User` views confuse plugins that save properties | Views have default properties; saving fails with a clear message; try with common plugins in phase 2 |
| Large scopes exceed the request-header limit | Grant limit and 6 KB token limit with a recorded reason |
| Platforms change or omit claims | Missing claims never match; ambiguous events must be named; history shows received claims |
| Own token verifier contains a mistake | Small algorithm list, strict parser, negative tests, security review |

## Complexity Tracking

No constitution violations. The spread of hooks across existing core classes is the one notable cost. It is accepted because FR-013 and FR-017 must hold below every authorization strategy and queue authenticator ([R5](./research.md#r5-enforcing-scope-on-every-permission-check), [R11](./research.md#r11-builds-and-other-deferred-work)).
