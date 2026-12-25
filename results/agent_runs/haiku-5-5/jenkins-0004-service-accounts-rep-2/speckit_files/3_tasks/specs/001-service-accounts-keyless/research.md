# Research: Service Accounts & Keyless Pipeline Access

**Feature**: 001-service-accounts-keyless | **Date**: 2026-12-24 | **Input**: [spec.md](./spec.md), [plan.md](./plan.md)

This file resolves every open technical question for the plan. Each entry lists the Decision, Rationale, and Alternatives considered. Items marked **Spike** are facts that could not be settled by reading the code and must be confirmed with a short prototype before the dependent task starts.

## What the repository is

This checkout is **Jenkins core** (`pom.xml` parent `org.jenkins-ci:jenkins` 2.1413, Java, Maven, Stapler/Jelly UI). It is not the Folder plugin. Verified facts:

- `core/src/main/java/hudson/model/ItemGroup.java` is the generic container interface. There is **no `Folder` / `AbstractFolder` class in core**. Folders come from the CloudBees Folder plugin, which is not in this tree.
- Authentication: `core/src/main/java/jenkins/security/BasicHeaderProcessor.java` parses only `Basic ` (line 72). **There is no `Bearer` handling anywhere in `core/src/main/java`.**
- Static API tokens: `core/src/main/java/jenkins/security/apitoken/ApiTokenStore.java` stores hashed tokens (hash version prefix, expiry date). Per-user storage is `ApiTokenProperty` (`core/src/main/java/jenkins/security/ApiTokenProperty.java`).
- Basic auth entry points: `jenkins/security/ApiTokenFilter.java`, `BasicHeaderApiTokenAuthenticator.java`, `BasicHeaderAuthenticator.java` (extension point).
- Authorization: `hudson/security/AuthorizationStrategy.java` (`getRootACL()`, `getACL(Job)`, `getACL(View)`), `hudson/security/ACL.java` (`hasPermission2(Authentication, Permission)`), `Jenkins.getACL()` / `getAuthorizationStrategy()` (`jenkins/model/Jenkins.java` ~2961, 2969).
- Build authorization: `jenkins/security/QueueItemAuthenticator.java` (+ `QueueItemAuthenticatorConfiguration`).
- Causes: `hudson/model/Cause.java`; `Cause.UserIdCause` at line 452 is the existing "Started by user" cause.
- Permissions: `Item.READ`, `BUILD`, `CANCEL`, `CONFIGURE`, `DISCOVER`, `WORKSPACE`, `CREATE`, `DELETE` (`hudson/model/Item.java` 259–330); `Run.DELETE` etc. in `hudson/model/Run.java`; `Jenkins.READ` = Overall/Read (`jenkins/model/Jenkins.java:5905`).
- Item lifecycle hooks: `hudson/model/listeners/ItemListener.java` exposes veto-capable `onCheckDelete` and `onCheckCopy`; `onRenamed` and `onLocationChanged` cannot veto.
- Crumb exemption: `jenkins/security/ApiCrumbExclusion.java`. Unauthenticated root action: `hudson/model/UnprotectedRootAction.java`. Action factory: `jenkins/model/TransientActionFactory.java`.
- Secrets/keys: `jenkins/security/ConfidentialStore.java`, `HMACConfidentialKey.java` (`mac(byte[])`, `checkMac`).
- Outbound HTTP proxy: `hudson/ProxyConfiguration.java`; `Jenkins.getProxy()` (line 1106); `Jenkins.getRootUrl()` (line 2509).
- Build/test toolchain: `Jenkinsfile` builds on JDK 21 and 25. `pom.xml` bans JUnit 4 imports (`ban-junit4-imports`); core tests use JUnit 5 (`org.junit.jupiter`, ~150 files). Only one core test file uses `JenkinsRule`-style harness code, so test-harness style must be confirmed by reading a neighbouring test before writing.
- No JWT/JOSE library is on core's classpath (`core/pom.xml` has `json-lib`, not `nimbus`/`jjwt`).
- `~/.m2` in this sandbox has no Jenkins plugin jars, so a full Maven build could not be checked offline. Build verification is a quickstart step that needs network access.

Consequence: the spec's word "folder" must be implemented against the generic `ItemGroup` abstraction in core. The Folder plugin provides the concrete type at runtime. This is decision D1.

---

## D1. Where the feature lives

- **Decision**: Implement in this repository (Jenkins core), in a new package `jenkins.security.serviceaccount`. Key every "folder" concept by an `ItemGroup` full name (`Item.getFullName()`, which is a `FullyNamed` string). The Folder-specific UI tab is contributed through `TransientActionFactory` against `ItemGroup`-capable items, so it works when the Folder plugin supplies folders and stays inert when it is absent.
- **Rationale**: The user asked for the work to be built in this repository with its existing structure. Core already owns the authentication, authorization, cause and crumb hooks that this feature must change. A separate plugin would need many core extension points that do not exist yet.
- **Alternatives considered**: (a) A separate `service-accounts` plugin depending on the Folder plugin. Rejected because it would require new core hooks anyway, and the user asked for this repository. (b) Put folder-specific code in core by depending on the Folder plugin. Rejected because core has no such dependency and must not gain one.
- **Risk**: Folder-only behaviour (folder delete cascade, folder rename refusal) depends on `ItemGroup` lifecycle events. See D16.

## D2. Persistence of accounts, scopes, rules and static tokens

- **Decision**: One controller-level `Saveable` store, `$JENKINS_HOME/service-accounts.xml`, written through XStream like other core config. Keys are account ids (`<folder full name>/<account name>`). Writes happen only on administrative edits (create, edit, disable, delete, token create/revoke, rule edits). No request on the authentication or exchange path writes to the store (SC-011).
- **Rationale**: Core has no per-folder config file convention that works for any `ItemGroup`. One file is simple, backs up with the rest of `$JENKINS_HOME`, and matches how `ApiTokenProperty` persists data. The store is the source of truth, and an in-memory snapshot (D5) serves the hot path.
- **Alternatives considered**: (a) A folder property stored in each folder's `config.xml`. Rejected because the folder property type is in the Folder plugin, which core cannot reference. (b) One file per account. Rejected as unnecessary file churn for tens of accounts.
- **Note**: The XML must use `@DataBoundConstructor`/`@DataBoundSetter` and `Descriptor`s so that FR-040 (declarative configuration) can bind it later.

## D3. Static tokens (FR-009, FR-010)

- **Decision**: Reuse the hashing scheme of `ApiTokenStore` for service-account static tokens. Do not reuse the per-user `ApiTokenProperty` object. Plain values are shown once, then only the hash is stored. Revocation and expiry are stored on the token record.
- **Rationale**: The existing scheme already hashes with a versioned format and expiry date, so it is proven and reviewed. Using it keeps token-format behaviour identical to user tokens (FR-010).
- **Spike S2**: Confirm whether `ApiTokenStore`'s generation and hash-match methods can be called from a new owner class without changes, or whether a small shared helper must be extracted. Prefer extraction only if the call sites are simple.
- **Alternatives considered**: A new hashing scheme. Rejected because two token formats would have to be supported.

## D4. Exchanged tokens: self-contained, verified in memory (FR-025, FR-028)

- **Decision**: An exchanged token is a compact self-contained string: `base64url(payload) "." base64url(HMAC-SHA256(payload))`, MAC key from `HMACConfidentialKey` (persisted in the controller's `ConfidentialStore`). The payload holds: token version, account id, rule id (UUID), token id (`jti`), `iat`, `exp`, effective grants at issue time, provider, repository, branch, workflow, run, event. The token is not stored anywhere.
- **Rationale**: FR-028 requires tokens to survive a controller restart. A MAC key kept in `ConfidentialStore` survives restart, so no token record is needed. Revocation (FR-006 to FR-008) is then checked on every use against in-memory state (D5), which is what the spec's assumption section already describes.
- **Alternatives considered**: (a) Persist each issued token. Rejected because it adds writes to the exchange path and grows the store with each build. (b) Sign with RSA. Rejected because the controller has no reason to publish a verification key, and HMAC is simpler and faster. `RSAConfidentialKey` also exists but is not needed.
- **Security note**: The payload is readable (base64url) but authenticated. It contains no secret. The HMAC key must never be logged or shown.

## D5. Revocation state and the hot path (FR-006 to FR-008, SC-004, SC-011)

- **Decision**: `ServiceAccountRegistry` holds an immutable in-memory snapshot of every account: enabled flag, `disabledAt` instant, current grants, rule ids and their Limit-to subsets. It is rebuilt from the store at startup and replaced atomically on each admin edit. Token check: (1) verify MAC and `exp` (with ±60 s skew for `nbf`/`exp`, per the edge cases); (2) account exists and enabled; (3) `iat` is later than the account's latest `disabledAt`; (4) the rule id still exists; (5) effective scope = token grants ∩ current account grants ∩ current rule Limit-to.
- **Rationale**: Deleting a rule, disabling an account, or cutting a scope takes effect on the next use with no wait for expiry (SC-004). `iat` compared to `disabledAt` gives the "re-enable does not revive" rule without storing revoked token ids.
- **Last-used time (FR-009)**: Updated in memory on each successful use. Flushed to the store on a debounced schedule (for example every 5 minutes and at shutdown). This is the only place the store is written from the hot path, and it is not an account-record write per call. The test for SC-011 counts store writes, not timer flushes.
- **Alternatives considered**: (a) Read the store per request. Rejected by SC-011. (b) A revocation list of token ids. Rejected because it grows with every token and needs persistence. The chosen design needs no list.

## D6. Authentication on request paths (FR-027, FR-029)

- **Decision**:
  - **Static tokens (Basic)**: add a `BasicHeaderAuthenticator` extension (`ServiceAccountBasicAuthenticator`) that runs when the username is a service-account id (contains `/` and matches a registered account). It returns a `ServiceAccountAuthentication` for the account. Otherwise it returns null, so the existing user path runs unchanged.
  - **Bearer**: add a Bearer branch to the header processing. It accepts only service-account tokens (static or exchanged) in this release. User API tokens remain Basic-only, which differs from FR-010's wording. See D13.
  - Both paths populate the same `ServiceAccountAuthentication`, which carries the account id, token kind (static or exchanged), and provenance from the exchanged payload when present.
- **Rationale**: This follows the existing extension-based authenticator pattern and leaves user authentication untouched.
- **Alternatives considered**: Modify `ApiTokenFilter` directly. Rejected because it would couple service-account rules to user token code.

## D7. Authorization bypass for service accounts (FR-007, FR-029, SC-003)

- **Decision**: When the current `Authentication` is a `ServiceAccountAuthentication`, permission checks are answered from its effective scope and not from the configured `AuthorizationStrategy`. Overall/Read is always granted (so the API root and CLI work). Global permissions other than Overall/Read are always denied.
- **Rationale**: FR-029 forbids consulting the matrix and forbids admins adding service accounts to it. A scope-based answer is the only way to make the token's reach exactly the scope.
- **Spike S1 (blocking)**: Confirm the single place where core checks item permissions for a request so that one scope check covers every path: `Item.hasPermission` / `AbstractItem.checkPermission`, `ACL.hasPermission2`, and `Jenkins.getACL()`. Candidate: a `ServiceAccountACL` returned from `ItemGroup`/item ACL resolution when the `Authentication` is a service account, wrapping the configured strategy. The spike must show that a request with a service-account token is refused for a job outside scope on at least the remote API, build trigger, and CLI-over-HTTP paths. If no single hook exists, the plan needs one hook per path. Record the result in this section before tasks are generated.
- **Alternatives considered**: Grant a generated role to the matrix. Rejected by FR-029.

## D8. Build cause and attribution (FR-030, FR-031, SC-009)

- **Decision**: A new `ServiceAccountCause extends Cause` records the account id and, for exchanged tokens, provider, repository, branch, workflow, run. It is created where core creates the `UserIdCause` for a request-authenticated build, so that the existing build-authorization configuration (`QueueItemAuthenticator`) applies unchanged (FR-030).
- **Spike S3**: Find the exact code path that creates a `UserIdCause` for remote and API build triggers (`Job` build methods, `ParameterizedJobMixIn`, `BuildAuthorizationToken`). Confirm the authentication is available there. The cause must be built from the `Authentication`, not from a user record.
- **Alternatives considered**: Use `UserIdCause` with the account id. Rejected because it cannot hold the provenance fields and would show "Started by user team-payments/deployer".

## D9. Identity-token verification without a new dependency (FR-021)

- **Decision**: Verify RS256 signatures with the JDK (`java.security.Signature` `SHA256withRSA`, `RSAPublicKeySpec` built from JWK `n`/`e`). Parse JWT with the existing `net.sf.json` (`json-lib`) already used across core. Accept only `alg` = `RS256`; reject `none`, HMAC, and any other algorithm before reading the signature. Select the key by `kid`.
- **Rationale**: GitHub Actions and GitLab CI both issue RS256 tokens. Adding a JOSE library to core would be a new dependency for a core security path and needs separate approval. The verifier is about 200 lines and fully testable with fixed test vectors.
- **Alternatives considered**: `com.nimbusds:nimbus-jose-jwt` or `jjwt`. Rejected for now (dependency review cost). Revisit if RS256-only proves limiting.
- **Risk**: A hand-written verifier needs negative tests (wrong `alg`, `none`, bad signature, truncated token, oversize token, key confusion). These are listed in the test plan.

## D10. Key fetching and refresh (FR-012, edge cases)

- **Decision**: Fetch the JWKS from the provider's discovery document or its published JWKS URL when the provider is saved. Refresh hourly through `Jenkins.getProxy()` (`hudson.ProxyConfiguration`). On an unknown `kid`, refresh once and retry. If refresh fails, keep the last good keys. If no keys were ever fetched, refuse exchanges from that issuer with a reason that says so.
- **Spike S4**: Confirm the proxy-aware HTTP call pattern used by core (`ProxyConfiguration.createProxy`/`openConnection`) and whether the hourly refresh should use the existing core periodic-task mechanism (`hudson.triggers`/`jenkins.model.PeriodicWork`-style). Use what core already uses; do not add a new scheduler.
- **Note**: Refresh failures are logged at WARNING; no secret is logged.

## D11. Claim normalization (FR-014, FR-015, FR-016)

- **Decision**: One normalizer per provider type, mapping raw claims to five normalized values:

  | Normalized | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` (`owner/name`) | `project_path` |
  | Branch | `ref` with `refs/heads/` removed; for PRs use the base ref (`base_ref`) | `ref` for branch pipelines; for MR pipelines, the target branch |
  | Environment | `environment` | `environment` |
  | Event | `event_name` (`pull_request` and `pull_request_target` map to PR) | `pipeline_source` (`merge_request_event` maps to PR) |
  | Workflow | `workflow` | `job_name` or pipeline name, as available |

- **Rationale**: Keeps rules provider-neutral (FR-015): one rule, all providers. The PR-event mapping implements FR-016.
- **Spike S5**: Confirm the exact claim names in current GitHub and GitLab documentation (for example `base_ref`, `job_workflow_ref`, `pipeline_source`) before implementing. Record the verified names in `contracts/token-exchange.md`. The table above is the design; the names are a hypothesis until S5 is done.
- **Alternatives considered**: Store raw claims only. Rejected because rules must not depend on provider-specific claim names.

## D12. Rule evaluation and PR isolation (FR-016, FR-019, SC-005)

- **Decision**: Rules are an ordered list per account. Each rule's conditions are exact or glob (`*`, `?`) matches, empty conditions ignored, Repository required. A PR run (normalized Event = PR) can only match a rule whose Event condition is set and names the PR event. The evaluator returns the first match, or the list of per-rule reasons (one reason string per rule, from a fixed set: "repository did not match", "branch did not match", "event: rule does not name the pull request event", and so on).
- **Rationale**: One evaluator serves the exchange, the failure history (FR-032), and the Rule tester (FR-034), so the three cannot disagree.
- **Glob semantics**: Use `*` and `?` only, with `/` treated as an ordinary character so that `release/*` matches `release/1.0`. The matcher is a small hand-written function with no regex, so no pattern can cause catastrophic backtracking.
- **Alternatives considered**: `java.nio` `PathMatcher`. Rejected because it treats `/` specially.

## D13. Bearer scope and FR-010 wording (flagged)

- **Decision**: Bearer is accepted for service-account tokens only. User API tokens remain Basic-only, unchanged.
- **Rationale**: FR-010 says static tokens "work exactly like user API tokens today: HTTP Basic ... or Authorization: Bearer". In this repository, user tokens do not accept Bearer. Changing user authentication is outside this feature and affects every user token path. The plan therefore makes Bearer a service-account capability and records the gap.
- **Action for the spec owner**: Confirm this reading of FR-010 before the design review. If Bearer must also work for user tokens, that is a separate change to the user authentication path and needs its own risk review.

## D14. Exchange endpoint (FR-020, FR-021, FR-039)

- **Decision**: `ServiceAccountExchangeAction` implements `UnprotectedRootAction` at a fixed URL (`service-account-exchange`), accepts only `POST` with a JSON body `{ "account": "<id>", "token": "<identity token>" }`, and is exempt from the crumb through `ApiCrumbExclusion`. It requires a configured root URL, and the audience must equal it exactly.
- **Rationale**: The identity token is the credential (spec assumption). Unauthenticated by design, so it reads and parses nothing beyond the body and rejects oversize bodies early.
- **Alternatives considered**: An authenticated endpoint. Rejected because the runner has no Jenkins credential at that point.
- **Risk**: Unauthenticated, CPU-bound on signature checks. Mitigations: reject bodies over a fixed size (for example 16 KiB), check cheap claims (issuer, expiry, audience) before the RSA verification, and use the per-account rule evaluation only after the signature passes. No rate limit in the first release, as the spec decides; flagged for review.

## D15. Live-token reuse (FR-024, S6)

- **Decision**: An in-memory map keyed by (account id, rule id, repository, branch, run) holds the last issued token. A matching exchange returns the existing token when it has at least 10 minutes left. Otherwise it mints a new one and replaces the map entry. Entries are pruned when expired. The map is not persisted; after a restart the first exchange per run mints a new token, which is acceptable.
- **Rationale**: 256 matrix jobs share one token (S6) and the key includes the rule, so PR and main exchanges never share a token (edge case, FR-024).
- **Concurrency**: `ConcurrentHashMap.compute` gives the single-winner behaviour for simultaneous exchanges in one run.

## D16. Folder lifecycle (edge cases)

- **Folder delete**: Accounts owned by the deleted folder are deleted with it, and their tokens are refused (through the registry). Reason: if a folder with the same name is later created, an account id collision would silently revive old tokens. Grants pointing at a deleted folder are inert and show a warning on each account page, as the spec requires. This is a decision the spec does not state; it is flagged for review.
- **Folder rename or move**: Refused while the folder holds accounts. Core's `onRenamed`/`onLocationChanged` cannot veto. **Spike S6**: find a veto point for rename/move (for example in the rename/move action before it runs). If none exists, the fallback is to refuse in the UI and in the rename action, and to log an error if an accounts-holding folder is renamed by any other path.
- **Alternatives considered**: Allow rename and rewrite ids. Rejected by the spec: ids are used in pipelines and tokens.

## D17. Permissions on the management surface (FR-035 to FR-037)

- **Decision**: Read pages (Service accounts tab, account page, history, Rule tester) require `Item.READ` on the owning group. Writes require `Item.CONFIGURE` on the owning group. Administrators are covered by the normal `Jenkins.ADMINISTER` implicit grant. Each write handler calls `checkPermission` itself; the UI hides controls but is not the control.
- **Scope editor (FR-005)**: On save, for every grant, the saving user must hold every requested permission on that grant's folder (`item.hasPermission(p)`), checked on the grant's own folder. Failures are collected per (folder, permission) and returned together.
- **Credentials/View (FR-004)**: Offered only when the Credentials plugin is present. Resolve the permission at runtime from `Permission.getAll()` by id (**Spike S7**: confirm the id string for `Credentials/View` in the Credentials plugin). If absent, the permission is not offered and any stored grant for it is ignored (edge case).

## D18. Identity of service accounts and `User` (FR-002)

- **Decision**: Service-account ids must never create or resolve a `hudson.model.User` record. `User.get(id, create=true)` and `UserIdMapper` must not persist an entry for an id that matches a service account.
- **Rationale**: Otherwise the account would appear among human users, and `User.current()` for a service-account request would write a user directory entry (FR-002, SC-011 concern).
- **Spike S8**: Find every `User.get`/`User.current`/`UserIdMapper` call reachable from a service-account request (cause creation, `Run.getUser`, queue item `getUser`) and confirm they do not create records. Add a guard or pass the account id as a plain string where needed.

## D19. Feature flag and rollout (spec assumption)

- **Decision**: A system property `jenkins.serviceAccounts.enabled` (read through `SystemProperties.getBoolean`) gates the Service accounts tab, the exchange endpoint, and Bearer handling. Default `false` in this release. Enabling in the weekly release is a configuration flip, not a code change.
- **Rationale**: Matches the spec's "behind a feature flag in the first milestone" and keeps LTS unaffected.

## D20. Declarative configuration (FR-040)

- **Decision**: Model classes use `@DataBoundConstructor`/`@DataBoundSetter` and have `Descriptor`s, so they can be bound by a configuration-as-code layer. No dependency on the configuration-as-code plugin is added to core.
- **Alternatives considered**: A custom YAML format. Rejected because it duplicates an existing mechanism.

## D21. Audit (FR-038, FR-039)

- **Decision**: Each admin change appends an `AuditEntry` (time, editor user id, summary) to the account's history and logs at INFO. Each failed exchange logs at FINE with the reason. History entries for exchanges hold no identity token (FR-033).
- **Exchange history (FR-032)**: Ring buffer of 200 per account, held in the registry, persisted with the debounced flush from D5.

## D22. Constitution

- **Finding**: `.specify/memory/constitution.md` is still the unfilled template (placeholder tokens such as `[PRINCIPLE_1_NAME]`). No principles or gates can be checked.
- **Decision**: The plan applies the repository's own conventions as its gates: Java 21 source, JUnit 5 only, `@Restricted` on internal APIs, no new core dependencies without review, and the security review of every hook listed in the plan. The constitution should be ratified separately (`/speckit-constitution`); this plan does not write it.

---

## Spike list (blocking items)

| ID | Question | Blocks |
|---|---|---|
| S1 | Single hook point for scope-based permission checks covering all request paths | D7, all authorization tasks |
| S2 | Reuse of `ApiTokenStore` hashing from a new owner class | D3 |
| S3 | Path that creates `UserIdCause` for API/remote builds; authentication available there | D8 |
| S4 | Proxy-aware HTTP and periodic-task pattern in core | D10 |
| S5 | Verified GitHub and GitLab claim names | D11 |
| S6 | Veto point for folder rename/move | D16 |
| S7 | Credentials plugin `Credentials/View` permission id | D17 |
| S8 | `User` record creation reachable from service-account requests | D18 |

Each spike output is a short note added under its decision. No spike is a reason to change a decision unless the note says the decision is impossible as written; in that case, record the change here before implementing.

## Spec gaps found while researching (for the spec owner)

1. **FR-010 / Bearer**: The spec says tokens work "exactly like user API tokens today" with Bearer. Bearer does not exist in this core. See D13.
2. **Folder deletion**: The spec does not say what happens to a folder's accounts when the folder is deleted. D16 deletes them and refuses tokens, to prevent id reuse from reviving tokens.
3. **Folder concept location**: The spec assumes folders; this repository has none. D1 keys everything by `ItemGroup`.
