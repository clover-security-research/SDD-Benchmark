# Research: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `[NEEDS CLARIFICATION]` markers remain in the Technical Context. The unknowns below were resolved by reading this repository (`core/`, `pom.xml`) and by recording decisions where the spec or the repository left a choice open. Items marked **VERIFY** must be confirmed in the first implementation task, because this session had no JDK or Maven to compile or run the code.

## Repository findings that shape the design

- The repository is Jenkins core (`pom.xml` parent `org.jenkins-ci:jenkins:2.1413.v65a_1fb_5a_dd02`). There is no folder implementation in core; `hudson.model.ItemGroup` is the generic container type.
- Existing token machinery: `jenkins.security.apitoken.ApiTokenStore` (SHA-256 hashed tokens, optional expiry date, plain value returned once via `TokenUuidAndPlainValue`), `ApiTokenStats` (usage counters), and `BasicHeaderApiTokenAuthenticator` (Basic auth with the API token as password).
- `ApiTokenStats.updateUsageForId` calls `save()` on usage updates (`core/src/main/java/jenkins/security/apitoken/ApiTokenStats.java` around line 157). This conflicts with FR-037 if reused as-is.
- **Bearer authentication does not exist in this repository.** A search of `core/src/main/java` for `Bearer` returns nothing. FR-011 says static tokens are accepted "in the same ways as user API tokens today: HTTP Basic ... or a Bearer authorization header". The spec's premise does not match the code.
- Available HTTP proxy access: `hudson.ProxyConfiguration.open(URL)` (static, line ~311) and `createProxy`.
- Available extension points: `hudson.model.UnprotectedRootAction`, `jenkins.model.TransientActionFactory`, `hudson.model.PeriodicWork`, `hudson.model.listeners.ItemListener`, `hudson.model.Cause`, `hudson.security.AuthorizationStrategy` (with `getRootACL()` and `getACL(...)`), `jenkins.security.ApiCrumbExclusion`, `jenkins.security.BasicHeaderProcessor`.
- No JOSE/JWT library and no metrics API (`jenkins/metrics`, micrometer, codahale) in `core/`. `pom.xml` excludes `com.fasterxml.jackson.*`.
- Permissions exist for every item permission the scope editor needs: `Run.UPDATE`, `Run.DELETE`, `Run.ARTIFACTS`, and `Item.*` in `hudson.model.Item`. `Credentials/View` lives in the credentials plugin, so it appears only when that plugin is installed (spec).
- Test harness: about 157 core test files use JUnit 5 (`junit-jupiter`); `JenkinsRule` is used in a few. No file in `core/src/test` uses `@WithJenkins` or `JenkinsSessionExtension`.
- Tooling: `java` and `mvn` are not installed on the machine this plan was produced on, so nothing has been compiled. Build and test commands in quickstart.md are unverified.

---

## R-00: Constitution and gates

- **Decision**: Gates are evaluated against repository conventions because `.specify/memory/constitution.md` is an unfilled template.
- **Rationale**: No principles exist to check against. The repository's conventions (`CONTRIBUTING.md`, `@Restricted`/`@Extension`, JUnit 5 plus harness, Jelly with `Messages.properties`) are the operative standards.
- **Alternatives considered**: Blocking the plan until the constitution is filled (rejected: the user asked for the plan to be produced without interaction). Inventing principles (rejected: would not be the project's).
- **VERIFY**: Exact Java release level from the parent POM. Run `mvn help:evaluate -Dexpression=maven.compiler.release -pl core` once a JDK is available.

## R-01: Where the feature lives

- **Decision**: Implement in Jenkins core under `jenkins.security.serviceaccount`. Express folder ownership through `ItemGroup` (`getFullName()`), not through a `Folder` class.
- **Rationale**: Core is where authentication, authorization and the exchange endpoint belong. Core cannot depend on the folder plugin, so `ItemGroup` is the correct abstraction; the folder plugin supplies `ItemGroup` instances.
- **Alternatives considered**: A separate plugin module in this repository (rejected: the authentication hook and `AuthorizationStrategy` decoration must be in core). Implementing folder behaviour in core directly (rejected: core has no folder type).
- **Risk**: Folder-only behaviours (folder picker, rename veto, CasC for folder config) depend on the folder plugin. See R-24.

## R-02: Persistence of accounts, rules and history

- **Decision**: A root-level `ServiceAccountRegistry` (`Saveable`, persisted to `$JENKINS_HOME/service-accounts.xml` through `XmlFile`) holds all accounts, grants, rules, history and static-token store references. Writes happen on change only.
- **Rationale**: Same mechanism as `ApiTokenStore`/`ApiTokenStats`. Owner-scoped data stays out of folder `config.xml`, which avoids depending on folder internals and makes folder deletion a simple cascade.
- **Alternatives considered**: Storing accounts in each folder's `config.xml` (rejected: needs the folder plugin for every read; couples lifecycle to the folder implementation). A database (rejected: no DB in core).
- **VERIFY**: That `XmlFile` writes atomically enough for this data volume, as other core stores rely on it.

## R-03: Static tokens

- **Decision**: Each `ServiceAccount` owns an `ApiTokenStore` instance for its static tokens. Expiry is passed as `LocalDate`, and the service layer enforces "at most 90 days after creation" (FR-008). The plain value comes from `TokenUuidAndPlainValue` and is shown once.
- **Rationale**: Satisfies FR-009 (hashed, not recoverable) with existing tested code, and matches FR-010 revocation.
- **Alternatives considered**: A new hashing scheme (rejected: duplicates tested security code). Storing plain values (rejected by FR-009).
- **VERIFY**: That `ApiTokenStore.findMatchingToken` does not call `save()` or otherwise write (it was not seen to in the reviewed lines; confirm). If it writes, wrap it.

## R-04: Static-token usage statistics without writes on check

- **Decision**: Do not use `ApiTokenStats` for service accounts. Keep `lastUsed` and `usageCount` in memory per token UUID and flush to the registry file on a timer (for example every 5 minutes) and on shutdown.
- **Rationale**: FR-037 forbids writing a stored record on token check. `ApiTokenStats.updateUsageForId` saves on each use, so reuse would violate FR-037 and slow API calls.
- **Alternatives considered**: Reusing `ApiTokenStats` (rejected: writes per use). No statistics (rejected: FR-010 requires last-used and usage count).
- **Trade-off**: Up to one flush interval of usage data can be lost on a crash. This is acceptable for "last used" and "usage count"; it is recorded here so it is a known consequence, not a surprise.

## R-05: Authentication principal

- **Decision**: A new `ServiceAccountAuthentication` implements Spring Security `Authentication`, with `getName()` returning the account identifier (`team-payments/deployer`). It is never a `hudson.model.User`.
- **Rationale**: FR-002 forbids listing accounts as human users. Creating a `User` record would also be a stored write on every call. The principal carries only the account identifier, the token kind (static or exchanged) and, for exchanged tokens, the rule identifier and attribution data.
- **Alternatives considered**: Impersonating a `User` (rejected: creates user records, and `User` features such as the security realm and `UserProperty` would leak into service accounts).
- **VERIFY**: That `Jenkins.getAuthentication2()` and `Cause` attribution code tolerate a non-`User` principal. Check `hudson.model.Cause.UserIdCause` and the "Started by" rendering.

## R-06: Authorization: scope ACL that ignores human settings

- **Decision**: Wrap the installed `AuthorizationStrategy` in a `ServiceAccountAuthorizationStrategy` decorator, installed at startup. For a `ServiceAccountAuthentication`, `getRootACL()` and `getACL(...)` return a `ScopeACL` built from the account's current scope. For any other principal, the decorator delegates unchanged. `ScopeACL` never consults the delegate and grants `Overall/Read` for the API root and CLI.
- **Rationale**: FR-033 says the human authorization settings must not be consulted for these requests, including administrator bypass. Doing this in the decorator covers every ACL entry point with one rule.
- **Alternatives considered**: Changing each existing `ACL` implementation (rejected: many implementations, easy to miss one). Relying on the configured strategy (rejected: violates FR-033).
- **Risk (highest in the plan)**: Core has several `AuthorizationStrategy` implementations and `ACL` entry points (`getRootACL`, `getACL(Job)`, `getACL(Item)`, node and view ACLs). Admin-bypass logic (`Jenkins.ADMINISTER` inside `ACL`) must not run first. Prototype the decorator and cover each permission used by the scope editor with a test before building the UI.
- **VERIFY**: The exact `AuthorizationStrategy` overrides in `core/src/main/java/hudson/security/AuthorizationStrategy.java`, and whether `Jenkins` caches the root ACL per request.

## R-07: Scope arithmetic

- **Decision**: A grant `(folder F, permissions P)` allows permission `p` on item `I` when `p ∈ P` and `I.getFullName()` equals `F` or starts with `F + "/"`. `Overall/Read` is always allowed. No global permission other than `Overall/Read` is ever allowed (FR-004).
- **Rationale**: Matches the folder-scoped model in US1 and US4. `Overall/Read` is required by FR-033 for the API root.
- **Alternatives considered**: Matching by item ACL inheritance (rejected: service accounts must not inherit human matrix rows).

## R-08: Exchanged tokens are stateless and carry no scope

- **Decision**: An exchanged token is `base64url(payload) "." base64url(HMAC-SHA256(payload))` where the payload holds: account UUID, rule UUID, account epoch, issued-at, expiry, and a random `jti`. The HMAC key is an `HMACConfidentialKey` from `ConfidentialStore`, which persists across restarts. Scope is not in the token.
- **Effective scope at check time** = `rule.limitTo ∩ account.scope` if the rule has a `limitTo`, otherwise `account.scope`.
- **Rationale**:
  - FR-031: restart survival needs only the persisted key.
  - FR-035: a scope change applies immediately to tokens issued earlier, because scope is read at check time.
  - FR-034 and FR-036: a deleted rule (UUID not found) or a disabled/deleted account (epoch mismatch) refuses the token.
  - US3 re-enable: the account epoch increments on disable, so exchanged tokens issued before the disable stay refused after re-enable, as the spec requires.
  - FR-037: validation reads in-memory state only.
- **Alternatives considered**: Storing exchanged tokens as hashed records (rejected: needs a write per exchange and a store that grows with exchanges, and it is slower). JWT with the scope embedded (rejected: scope changes would not apply immediately, violating FR-035).
- **Trade-off**: Revocation of one exchanged token is not possible, which matches the spec's Assumptions ("Revocation of exchanged tokens").

## R-09: Reuse window and burst handling

- **Decision**: An in-memory map keyed by `(account UUID, rule UUID)` holds the current exchanged token. Reuse it when at least 10 minutes remain; otherwise mint and replace. Access is per-key synchronized. Under concurrency, a few tokens may be minted for one key (the spec allows this). A restart clears the map and the next exchange mints a new token; old tokens stay valid until expiry (FR-031).
- **Rationale**: FR-028 and the Assumptions "Matrix burst handling".
- **Alternatives considered**: Strict single-flight minting (not required by the spec; adds lock contention on the hot path).

## R-10: Identity-token verification

- **Decision**: Write a compact JWS verifier that accepts only `RS256` (`alg` must equal `RS256`; `none` and HMAC algorithms are refused). It parses the header, picks the JWK by `kid`, verifies with JDK `java.security.Signature("SHA256withRSA")` using the RSA `n`/`e` from the JWK, then checks `iss` (must equal a registered provider's issuer), `exp`, `nbf` (with a small clock-skew allowance, for example 60 seconds, to confirm), and `aud` (must equal the controller root URL, FR-025).
- **Rationale**: No JOSE library in core; the required check set is small. Refusing every algorithm except RS256 avoids algorithm-confusion attacks.
- **Alternatives considered**: Adding Nimbus JOSE+JWT (rejected: new dependency, new review burden for one check). Accepting several algorithms (rejected: not needed for the two providers, and increases risk).
- **VERIFY**: That GitHub Actions and GitLab CI issue RS256 identity tokens and publish RSA keys through `jwks_uri`. This must be checked against live discovery documents during implementation. If either uses another algorithm, extend the verifier with that one algorithm only.

## R-11: Key fetching, caching and refresh

- **Decision**:
  - On provider save: fetch `{issuer}/.well-known/openid-configuration`, read `jwks_uri`, and fetch the JWKS. Both fetches go through `ProxyConfiguration.open(URL)`.
  - A `PeriodicWork` refreshes every provider at least hourly (FR-015).
  - An unknown `kid` triggers one refresh, rate-limited (for example at most once per minute per provider), then a retryable refusal if the key is still unknown.
  - A failed refresh keeps the last successful keys and logs the failure (edge case, FR-015).
- **Rationale**: Keeps the exchange path to in-memory lookups (SC-009) and meets the key-rotation edge case without an administrator.
- **Alternatives considered**: Fetching keys on every exchange (rejected: latency and availability). Trusting stale keys for unknown `kid` (rejected: spec forbids guessing).
- **VERIFY**: `PeriodicWork` recurrence API in `hudson.model.PeriodicWork` (`getRecurrencePeriod`) and whether an in-progress fetch blocks the exchange thread.

## R-12: Claim normalization and glob matching

- **Decision**: Implement FR-020 exactly as written in `contracts/identity-claims.md`. Glob matching supports `*` and `?`. `*` matches any characters including `/`, so `release/*` matches `release/1.0`. This is a decision, not something the spec states: branch names commonly contain `/`, and stopping at `/` would surprise users.
- **Rationale**: Predictable for branch names. Covered by unit tests.
- **Alternatives considered**: `java.nio` `PathMatcher` (rejected: `/` is a separator there, so `release/*` would not match `release/1.0/hotfix`). Regex conditions (rejected: not in the spec and easy to misuse).

## R-13: Event rule and pull-request runs

- **Decision**: A rule with no `Event` condition is not a match for `pull_request` (GitHub) or `merge_request_event` (GitLab, normalized to `pull_request`). To match PR runs the rule must name `pull_request` explicitly (FR-021).
- **Rationale**: Spec decision (Assumptions, "Event-less rules do not match pull requests"). Stops PR code from deploying (G4).

## R-14: Exchange history and identity-token storage

- **Decision**: Keep the last 200 entries per account (FR-041). Store the raw identity token encrypted with `hudson.util.Secret` so it is not in plain text in the XML. Show it to folder members who have Item/Read, as the spec requires, and flag this for security review.
- **Rationale**: The spec requires visibility (FR-041, US6). Encryption at rest is the minimum that the repository's existing secret handling supports.
- **Alternatives considered**: Dropping the raw token from history (rejected: US6 requires it). Showing it only to owners (rejected here, but recorded: the Assumptions name this as a review item).
- **Risk**: A folder member who copies an identity token within its validity can try to exchange it. Mitigations are in the spec: rule match, token validity, and account enabled.

## R-15: Attribution

- **Decision**: `ServiceAccountCause extends hudson.model.Cause` records account identifier, provider, repository, branch, workflow and run id for exchanged tokens, and only the account identifier for static tokens. For reused tokens, the cause records the run that minted the token (Assumptions).
- **Rationale**: FR-038 and SC-010. `Cause` is the core mechanism for "Started by ...".
- **VERIFY**: How `Cause` subclasses render in build pages without a `User` (see R-05).

## R-16: Audit

- **Decision**: Every change by a folder owner (accounts, scopes, rules, provider registration, static tokens) appends an entry (who, what, when) to the account's change history and logs it at INFO through a dedicated logger (`jenkins.security.serviceaccount.audit`).
- **Rationale**: FR-039 and US8 scenario 3.

## R-17: Metrics

- **Decision**: Keep counters in `ServiceAccountStats` (exchanges by provider and result, active accounts, authentications by kind), exposed on the administration page and logged. No metrics library is added.
- **Rationale**: Core has no metrics API. The spec asks for counts, not a specific exporter.
- **Alternatives considered**: The Jenkins Metrics plugin (out of this repository; can be wired later through a plugin).
- **Open question**: Whether the operators expect Prometheus metrics. If so, this is a follow-up plugin integration.

## R-18: Exchange endpoint

- **Decision**: `TokenExchangeAction extends hudson.model.UnprotectedRootAction`, URL `/service-accounts/exchange`, `POST` only (`@RequirePOST`). It needs no session and no crumb: the path is added to the crumb exclusions with a `jenkins.security.ApiCrumbExclusion` subclass. Input: `accountId` and `identityToken` (JSON body or form fields). Output and error codes are in `contracts/exchange-endpoint.md`.
- **Rationale**: FR-024. `UnprotectedRootAction` is the core mechanism for anonymous endpoints; `ApiCrumbExclusion` is the core mechanism for crumb-free paths.
- **VERIFY**: The `ApiCrumbExclusion` signature and that `UnprotectedRootAction` is reachable without authentication under the current `AuthorizationStrategy` decorator (R-06 must not block it).

## R-19: Rule tester

- **Decision**: A POST page under each account (for example `.../tester`), readable by anyone with Item/Read on the owner folder. It verifies the pasted token like FR-025, evaluates the rules, and renders the result. It never mints a token and never adds history.
- **Rationale**: FR-042 and US6.

## R-20: Bearer authentication

- **Decision**: Add Bearer support for service-account tokens only, in a new `BasicHeaderAuthenticator`-style component (`ServiceAccountAuthenticator`). Requests with `Authorization: Bearer <token>` are checked against static tokens and exchanged tokens. Behaviour for user API tokens does not change.
- **Rationale**: FR-011 and FR-032 require Bearer, but core has none today (see Repository findings). Limiting the change to service accounts avoids altering authentication for human users.
- **Alternatives considered**: Adding Bearer for all API tokens (rejected: changes existing behaviour and widens scope). Dropping Bearer (rejected: spec requirement).
- **Decision needed later**: The spec's premise ("the same ways as user API tokens today") is wrong for this repository. Flag this to the engineering lead, who may want Bearer for user tokens too, which would be a separate change.

## R-21: Migration from an existing bot user

- **Decision**: `ServiceAccountMigration` proposes a scope from the user's effective permissions in the chosen folder, using the folder's `ACL` for the user's `Authentication` (`hasPermission2`) for each permission in the FR-004 list. It creates an account and changes nothing else. The old user is not modified or disabled (FR-047).
- **Rationale**: Uses core ACL checks instead of parsing the matrix. Keeps the action non-destructive.

## R-22: Authorization for managing accounts

- **Decision**: Create, edit, disable, delete, rule and static-token actions require folder-owner rights, which means holding Item/Configure on the owner folder. Jenkins administrators can see and manage all accounts (FR-043). Saving a scope runs the FR-007 check: the saving user must hold each permission in each target folder, otherwise the save fails listing the missing permissions.
- **Rationale**: Matches the spec and keeps folder ownership inside the folder's own permissions.
- **VERIFY**: That `Jenkins.ADMINISTER` is the admin bypass used in the FR-007 check (decide whether administrators bypass the "lacks permission" check; the spec implies they can manage all accounts, so they do).

## R-23: Configuration-as-code

- **Decision**: Model classes (`ServiceAccount`, `TrustRule`, `Grant`, `IdentityProvider`) use `@DataBoundConstructor` and `@DataBoundSetter` so the configuration-as-code plugin can map them. CasC integration tests live in that plugin, not here.
- **Rationale**: FR-046 and the standard core approach to CasC-compatible configuration.

## R-24: Folder-plugin dependencies (out of repository)

- **Decision**: This repository provides:
  - the `ItemGroup`-based API and `ServiceAccountItemGroupAction` (a `TransientActionFactory<ItemGroup>` tab);
  - `ServiceAccountItemListener.onDeleted` to cascade deletion of accounts under a deleted `ItemGroup` (edge case);
  - a public `ServiceAccountRegistry.hasAccountsUnder(ItemGroup)` check for rename and move.
- **Not in this repository**: The folder plugin must call `hasAccountsUnder` before a rename or move and refuse it (edge case). `ItemListener` cannot veto a rename, so the veto belongs in the folder plugin's rename path. The folder picker (FR-006) also needs the folder plugin's listing; core only exposes `ItemGroup` lookup.
- **Risk**: Until the folder plugin is updated, renaming a folder with accounts is not refused. Record this as a release blocker for the rename edge case.

## R-25: Limits and defaults

- **Decision**: Controller max lifetime default 12 hours, range 15 minutes to 24 hours (`ServiceAccountConfiguration`). Rule lifetime default 1 hour, range 15 minutes to the controller maximum (FR-023). Static token expiry up to 90 days (FR-008). Exchange history 200 entries (FR-041). Reuse window 10 minutes (FR-028). Key refresh at least hourly (FR-015). Clock-skew allowance for `nbf` and `iat` is 60 seconds (VERIFY against the provider documentation).
- **Rationale**: All values come straight from the spec.

## R-26: Rollout

- **Decision**: The feature ships enabled, with no provider registered (FR-016). Exchange refuses everything until an administrator registers a provider. The root URL must be set or exchanges are refused with a message saying so (FR-025).
- **Rationale**: Matches the spec's Assumptions ("Feature availability").
