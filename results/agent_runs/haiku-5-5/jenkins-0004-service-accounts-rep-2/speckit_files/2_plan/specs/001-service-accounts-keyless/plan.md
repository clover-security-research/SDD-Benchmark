# Implementation Plan: Service Accounts & Keyless Pipeline Access

**Branch**: `001-service-accounts-keyless` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts-keyless/spec.md` (PRD v1.3)

**Companion artifacts**: [research.md](./research.md) (decisions D1–D22 and spikes S1–S8), [data-model.md](./data-model.md), [contracts/](./contracts/) (`token-exchange.md`, `token-authentication.md`, `management-ui.md`), [quickstart.md](./quickstart.md)

## Summary

Folder owners create **service accounts** inside a folder, give each a scope (a list of folders and item permissions), and issue **static tokens** (hashed, shown once, up to 90 days). Pipelines on GitHub Actions and GitLab CI can instead **exchange their platform's identity token** at a new unauthenticated endpoint for a short-lived **exchanged token**, using trust rules on Repository, Branch, Environment, Event and Workflow. Pull request runs match only rules that name the PR event (FR-016). Disabling an account, deleting a rule, or cutting a scope takes effect on the next request, with no wait for expiry.

Technical approach (from research.md):

- The work lives in **this repository, Jenkins core**, in a new package `jenkins.security.serviceaccount`. Core has no folder type; every "folder" is an `ItemGroup` (D1).
- Accounts, scopes, rules and static tokens persist in one controller-level file. The request hot path reads only an **in-memory snapshot** and never writes (D2, D5, SC-011).
- Exchanged tokens are **self-contained and HMAC-signed** with a key from `ConfidentialStore`, so they survive a restart (FR-028). Their validity is re-checked against current state on each use (D4, D5).
- Identity tokens are verified with **RS256 using only the JDK**, with no new dependency (D9). Keys come from each provider's JWKS through the controller proxy (D10).
- Authorization for service-account requests is answered from the **token's effective scope**, not the authorization matrix (D7). Hook points are confirmed by spike S1 before tasks begin.
- Bearer is added **for service-account tokens only**; user tokens are unchanged, which differs from FR-010's wording and is flagged (D13).

## Technical Context

**Language/Version**: Java 21 source level (`Jenkinsfile` builds on JDK 21 and 25); Jelly views for UI; no new frontend toolchain.

**Primary Dependencies**: Jenkins core 2.1413 as in this repository: Stapler and Jelly (UI, actions), XStream2 (persistence), Acegi / `org.acegisecurity` (authentication objects, as used across core), `net.sf.json` (`json-lib`, used throughout core), `HMACConfidentialKey` and `ConfidentialStore` (MAC key), `ApiTokenStore` hashing (static tokens, D3), `ProxyConfiguration` (JWKS fetch). **No new dependencies.** No JWT library (D9).

**Storage**: XML in `$JENKINS_HOME/service-accounts.xml` (accounts, scopes, rules, static token hashes, audit entries, identity providers, maximum lifetime). Memory only: account snapshot, token-hash index, live-token map, exchange history ring buffers, JWKS cache. Exchanged tokens are stored nowhere (D4).

**Testing**: JUnit 5 only (`org.junit.jupiter`; the build bans JUnit 4 imports). Unit tests for JWT verification, claim normalization, glob matching, rule evaluation, token codec, and scope intersection. Integration tests with the Jenkins test harness for authentication, authorization, build causes, exchange endpoint, restart survival, and write counting. The exact harness style must be copied from a neighbouring core test before writing the first integration test (the core tree has only one `JenkinsRule`-style file, so this is a real check, not a formality).

**Target Platform**: Linux controller (and other platforms Jenkins core supports). Behind feature flag `jenkins.serviceAccounts.enabled` (default off in this release; D19).

**Project Type**: Jenkins core subsystem: security extension with HTTP endpoint, management UI, and changes to authentication, authorization, cause creation and item lifecycle.

**Performance Goals**: SC-006: 256 exchanges for one account within one minute all succeed; p95 exchange under 150 ms with warm provider keys. SC-011: no account-record writes on the token-check path; 4,000 API calls per minute of automation traffic in the write-count test.

**Constraints**: Unauthenticated exchange endpoint (no crumb; 16 KiB body limit; cheap checks before signature). Clock skew ±60 s. Tokens survive restart for their full lifetime (FR-028). No global permissions for service accounts (FR-004, FR-029). Feature off by default; not in LTS until rollout succeeds (spec assumption). No new core dependency without review.

**Scale/Scope**: Design partners: 11 (nine with shared deploy folders). Tens of accounts per controller and up to a few hundred matrix exchanges per run. Exchange history capped at 200 per account. Static tokens up to 90 days. Account count expected per controller is small, so the in-memory snapshot is sized for it.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status: PASS with a finding.** `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`), so no constitutional principle or gate can be checked. No gate failure is raised.

Repository conventions are applied as the gates for this plan:

| Convention | How this plan meets it |
|---|---|
| Java 21 source level; JDK 21 and 25 CI | Design uses no preview features; verified in the build. |
| JUnit 5 only | All tests planned under JUnit 5. |
| Internal APIs marked `@Restricted(NoExternalUse.class)` | All new classes outside the public contract are restricted. |
| No new core dependencies without review | None added (D9). |
| Security-sensitive hooks reviewed | Eight spikes (S1–S8) must be confirmed before the related tasks start, and the hooks are listed in Structure Decision. |
| Secrets never logged or shown after creation | Plain static token shown once; identity token never stored or logged; MAC key only in `ConfidentialStore`. |

Post-design re-check: the design introduces no unjustified complexity (see Complexity Tracking). The finding (empty constitution) is raised to the user for a separate `/speckit-constitution` run.

## Open items gating tasks (not clarifications)

Decisions for every open question are recorded in research.md. These **spikes** must be confirmed by reading or prototyping code before the tasks that depend on them:

| Spike | Gates |
|---|---|
| S1 — single hook for scope-based permission checks on all paths | Authorization tasks (D7) |
| S2 — reuse of `ApiTokenStore` hashing | Static token tasks (D3) |
| S3 — build-cause creation path for API and remote builds | Cause and attribution tasks (D8) |
| S4 — proxy-aware HTTP and periodic refresh pattern in core | JWKS tasks (D10) |
| S5 — verified GitHub and GitLab claim names | Normalizer tasks (D11) |
| S6 — veto point for folder rename or move | Folder lifecycle tasks (D16) |
| S7 — Credentials plugin `Credentials/View` permission id | Scope editor tasks (D17) |
| S8 — no `User` record created for service-account ids | Authentication tasks (D18) |

## Delivery phases (input to tasks)

1. **Spikes S1–S8**: short notes added to research.md under each decision.
2. **Model and store**: entities in data-model.md, persistence in `service-accounts.xml`, snapshot registry, feature flag, audit entries.
3. **Static tokens and Basic auth**: `ApiTokenStore`-compatible hashing, `ServiceAccountBasicAuthenticator`, last-used flush.
4. **Authorization**: scope-based answers on the path chosen in S1, Overall/Read, Bearer header branch for service-account tokens, build cause (`ServiceAccountCause`).
5. **Exchange path**: JWT verifier (RS256 only), JWKS cache and refresh, claim normalizers, rule evaluator (globs, PR isolation, ordering), exchanged-token codec, live-token map, history, exchange endpoint and crumb exemption.
6. **Management UI**: Service accounts tab, account page, scope editor (per-folder checks), static token create and revoke, trust rules with provider preview, history, Rule tester, Import from user, provider configuration in global settings.
7. **Lifecycle and hardening**: folder delete cascade (D16), rename veto (S6), Credentials/View gating (D17), declarative bindings (D20), audit logging (D21), write-count and scale tests (SC-006, SC-011), restart test (SC-007).

Each phase ends with its contract tests passing (see quickstart.md coverage map).

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts-keyless/
├── spec.md                 # Feature specification (input)
├── plan.md                 # This file (/speckit-plan output)
├── research.md             # Phase 0: decisions D1–D22, spikes S1–S8
├── data-model.md           # Phase 1: entities, validation, state transitions
├── quickstart.md           # Phase 1: validation scenarios and coverage map
├── contracts/
│   ├── token-exchange.md       # Exchange endpoint, refusal codes, issued token
│   ├── token-authentication.md # Basic and Bearer use, decision order, revocation timing
│   └── management-ui.md        # Permission matrix, pages, Rule tester, providers
├── checklists/
│   └── requirements.md     # Existing (from /speckit-specify)
└── tasks.md                # NOT created by /speckit-plan (/speckit-tasks output)
```

### Source Code (repository root)

This is Jenkins core. Paths are repository-relative.

```text
core/src/main/java/jenkins/security/serviceaccount/        # NEW package
├── ServiceAccount.java                 # persisted account (D2)
├── ServiceAccountGrant.java            # folder + permission set
├── ScopePermission.java                # allowed permission list (FR-004), Credentials/View gate (D17)
├── StaticToken.java                    # hashed token record (D3)
├── TrustRule.java                      # rule: conditions, Limit to, lifetime
├── ServiceAccountStore.java            # Saveable: $JENKINS_HOME/service-accounts.xml
├── ServiceAccountRegistry.java         # immutable snapshot, revocation checks, token-hash index (D5)
├── ServiceAccountAuthentication.java   # per-request Authentication (never a User)
├── ServiceAccountBasicAuthenticator.java  # BasicHeaderAuthenticator extension (D6)
├── ServiceAccountACL.java              # scope-based permission answers (D7)
├── ServiceAccountCause.java            # build cause with provenance (D8)
├── ServiceAccountFolderListener.java   # ItemListener: delete cascade, rename veto (D16)
├── ServiceAccountFeature.java          # system property flag (D19)
├── ServiceAccountConfiguration.java    # GlobalConfiguration: providers, maximum lifetime (FR-011–013)
├── exchange/
│   ├── IdentityProvider.java           # issuer, type, presets
│   ├── JwksCache.java                  # per-provider keys, hourly refresh, unknown-kid retry (D10)
│   ├── JwtVerifier.java                # RS256 only, JDK Signature, skew (D9)
│   ├── ClaimNormalizer.java            # GitHub and GitLab mappings (D11)
│   ├── TrustRuleEvaluator.java         # ordering, globs, PR isolation, reasons (D12)
│   ├── ExchangedTokenCodec.java        # payload + HMAC (D4)
│   ├── LiveTokenMap.java               # reuse keyed by account, rule, repo, branch, run (D15)
│   ├── ExchangeAttempt.java            # history entry, no token field (D21)
│   └── ServiceAccountExchangeAction.java  # UnprotectedRootAction POST endpoint (D14)
├── ui/
│   ├── ServiceAccountsTabAction.java   # TransientActionFactory contribution (D1)
│   ├── ServiceAccountPage.java         # account page and forms (permission checks on writes)
│   └── RuleTesterAction.java           # verifies or re-evaluates, never issues (FR-034)
└── ServiceAccountCrumbExclusion.java   # ApiCrumbExclusion for the exchange path (D14)

core/src/main/resources/jenkins/security/serviceaccount/    # NEW Jelly views and Messages.properties
core/src/test/java/jenkins/security/serviceaccount/         # NEW tests (quickstart coverage map)
```

**Existing files changed (hook points, each confirmed by a spike before editing)**:

- `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` (S8, D6): add the Bearer branch for service-account tokens behind the feature flag; the existing `Basic` branch is unchanged.
- `core/src/main/java/jenkins/security/ApiTokenFilter.java`: no change expected; the new authenticator joins the existing list through `BasicHeaderAuthenticator`.
- Authorization resolution in `core/src/main/java/hudson/security/ACL.java` / `AuthorizationStrategy.java` / `jenkins/model/Jenkins.java` (S1, D7): one hook that returns `ServiceAccountACL` for service-account authentications. No change to the matrix itself.
- Cause creation for API and remote builds (S3, D8): the path that creates `UserIdCause` gains a branch for `ServiceAccountAuthentication`.
- `core/src/main/java/hudson/model/User.java` / `UserIdMapper` (S8, D18): guard so that service-account ids never create user records.
- `core/src/main/java/hudson/model/listeners/ItemListener.java` (S6, D16): delete cascade via `onCheckDelete` and `onDeleted`; rename veto point to be confirmed.
- `core/src/main/java/jenkins/model/TransientActionFactory.java` consumers (D1): register the Service accounts tab.
- Tests and fixtures for `BasicHeaderProcessor` and `ACL` need extension, not rewrite.

**Structure Decision**: Core-only implementation in one new package, `jenkins.security.serviceaccount`, with its exchange sub-package `exchange` and UI sub-package `ui`. The package follows the existing `jenkins.security.apitoken` layout. Folder-specific behaviour is reached only through `ItemGroup` and `Item` abstractions, so core does not depend on the Folder plugin (D1). Changes to existing core code are limited to the hook points listed above, each reviewed by a security-focused reviewer before merge.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitutional violation (the constitution is unfilled). The table records design choices that add complexity and why simpler options were rejected.

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Self-contained HMAC-signed exchanged tokens (D4) | FR-028: tokens survive restart; SC-004: revocation without expiry | Persisting every issued token adds writes to the exchange path and grows the store per build |
| In-memory revocation snapshot with `disabledAt` and rule ids (D5) | SC-004, SC-011, re-enable must not revive | Reading the store per request violates SC-011; a revocation id list needs persistence and growth |
| Hand-written RS256 verifier on the JDK (D9) | FR-021; no new core dependency | Adding a JOSE library to core is a dependency review cost; deferred unless RS256-only proves limiting |
| Scope-based ACL bypass for service accounts (D7) | FR-029: matrix must not be consulted, admins must not edit it | A generated matrix role would need admin edits and would not express per-folder scope |
| Separate Bearer branch limited to service accounts (D13) | FR-010 cannot be met for user tokens without changing user authentication | Changing user token authentication affects every user token path and is outside this feature |
| Live-token map keyed by rule, repository, branch and run (D15) | FR-024, S6 (matrix shares one token), attribution (G6) | Keying by account only lets a PR rule return a `main` rule token |
| Core-level `ItemGroup` abstraction instead of Folder-plugin types (D1) | Repository is Jenkins core; Folder type is not available | A folder-plugin module would need new core hooks anyway and conflicts with building in this repository |

## Next step

Run `/speckit-tasks` (not part of this plan). Before tasks are generated, spikes S1–S8 should be recorded in research.md, because the task list depends on them.
