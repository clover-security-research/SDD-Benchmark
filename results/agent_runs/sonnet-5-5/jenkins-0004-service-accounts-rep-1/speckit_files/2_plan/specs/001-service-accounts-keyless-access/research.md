# Research: Service Accounts & Keyless Pipeline Access

All items were NEEDS CLARIFICATION or technology choices; none remain open.

## R1 — Where do "folders" come from?
**Decision**: Owner = any non-root `ItemGroup` that is also an `AbstractItem` (identity = `getFullName()`); contributed through `TransientActionFactory<ItemGroup>` (tab "Service accounts") and persisted outside the item's `config.xml` under `$JENKINS_HOME/service-accounts/`.
**Rationale**: Core has no Folder class; depending on `cloudbees-folder` from core is impossible. Out-of-band storage also keeps FR-030 trivial and survives folder plugin versions. Root (`Jenkins`) is excluded (spec: folder-less unsupported).
**Alternatives**: a Folder property (needs plugin, wrong layer); a global list keyed by folder (chosen storage is per-folder files to avoid a giant single XML).

## R2 — Authentication hook
**Decision**: Implement `BasicHeaderAuthenticator` (Basic: user = account id, password = token) and a bearer handling in a `BasicHeaderProcessor`-style filter registered like `ApiTokenFilter`/`jenkins.security.BasicHeaderProcessor`; bearer tokens carry a fixed prefix (`jsa_s_` static, `jsa_x_` exchanged) so unrelated bearer headers are ignored.
**Rationale**: Same path as API tokens → remote API, triggers, CLI over HTTP/WebSocket (FR-026) work without extra wiring. Prefixes make dispatch O(1) with no store lookup for foreign tokens.
**Alternatives**: servlet filter in web.xml (more invasive); `SecurityRealm` user (would make accounts appear as users, violating FR-002).

## R3 — Authorization
**Decision**: `ServiceAccountAuthentication` carries account id + effective scope. `Jenkins.getACL()`/`AbstractItem.getACL()` consult `AuthorizationStrategy`; to bypass it for these principals we add a core hook in `ACL.hasPermission2`/`ACLContext` handling: if the `Authentication` is a `ServiceAccountAuthentication`, delegate to `ServiceAccountACL`. Implemented as a small, guarded check in `hudson.security.ACL#hasPermission2(Authentication, Permission)` default path (and `SidACL`/`AuthorizationStrategy.getACL` wrappers via `Jenkins#getAuthorizationStrategy` proxy — final spot chosen in implementation after reading `ACL`). `ServiceAccountACL` grants Overall/Read, Item permission only if item full name is at/below a grant folder and the permission is implied by the grant; always evaluated against `token.scope ∩ account.currentScope` read from an immutable in-memory snapshot.
**Rationale**: Satisfies FR-027 ("authorization strategy is not consulted") and FR-007: account-management actions check `Jenkins.getAuthentication2()` and refuse `ServiceAccountAuthentication` explicitly in addition to ACL denial (Item/Configure is in scope but management is denied by type).
**Alternatives**: Put a synthetic SID into the matrix (fails FR-002/FR-027); a `QueueItemAuthenticator` only (doesn't cover API requests).

## R4 — JWT verification without a library
**Decision**: Hand-written `JwtVerifier`: split/base64url, parse header+payload with Jackson/json-lib, accept only `RS256/384/512`, `PS256/384/512`, `ES256/384/512` using `java.security.Signature`; reject `none`/`HS*`; check `iss` (lookup provider), `aud` equals root URL (string or array), `exp`/`nbf` with 60 s skew; keys by `kid` from cached JWKS; one forced refresh on unknown `kid`.
**Rationale**: Avoids new dependency/CVE surface in core; algorithms are small and testable with generated keys.
**Alternatives**: nimbus-jose-jwt (new dependency in core, license/CLA review); delegating to the `oic-auth` plugin (not available in core).

## R5 — Provider registration and JWKS
**Decision**: `WorkloadIdentityProviders` is a `GlobalConfiguration` (category Security) with an "Add GitHub Actions / GitLab.com" preset buttons. Save-time validation fetches `<issuer>/.well-known/openid-configuration` and `jwks_uri` through `ProxyConfiguration.open`, requires `https`, equal issuer, and ≥1 usable key; refresh hourly with `PeriodicWork`; no provider trusted until registered. Max lifetime setting (15 min–24 h, default 12 h) lives here.
**Alternatives**: static key upload (breaks key rotation).

## R6 — Claim normalization and pull-request-like detection
**Decision**: Per spec Assumptions. GitHub PR-like = `event_name` ∈ {`pull_request`, `pull_request_target`, `pull_request_review`, `pull_request_review_comment`} **or** claims contain `base_ref` non-empty. GitLab PR-like = `pipeline_source` ∈ {`merge_request_event`} **or** claims contain `ci_merge_request_*`/target-branch claim; normalized Event becomes `pull_request`. `RuleMatcher` treats a PR-like pipeline as eligible only for rules whose Event condition is non-empty, not a wildcard (`*`, `**`, patterns matching everything), and literally names `pull_request`.
**Rationale**: FR-017/SC-004; deciding PR-likeness from claims independent of rule text keeps the invariant out of rule authors' hands. Tag (no branch) never matches a Branch condition.

## R7 — Exchanged token format and revocation
**Decision**: Self-describing `jsa_x_<base64url(payload)>.<base64url(HMAC-SHA256)>` with `HMACConfidentialKey("serviceAccountExchangedToken")` (per-controller secret, persisted, so restart-safe, FR-024). Payload: version, account id, rule name + rule revision id, effective scope, provider id + provider revision, repository, branch, run id, iat, exp. Verification is HMAC + lookup in an in-memory **revocation snapshot** (`ServiceAccountStore`: account enabled flag, current scope, rule revision ids, provider revisions, folder generation). Rule rename/edit/delete bumps its revision; folder rename/move bumps account generation; provider removal bumps provider revision. The snapshot is loaded fully at startup before tokens are accepted (`InitMilestone.JOB_CONFIG_ADAPTED` + extension init), so no per-request storage reads (FR-024) and live revocation (SC-005).
**Alternatives**: stored token table (per-request reads/writes, SC-008); JWT issuance by Jenkins (needs key distribution, no benefit).

## R8 — Token reuse and fan-out
**Decision**: `ExchangedTokenCache` (`ConcurrentHashMap` keyed by account|rule|provider|repository|branch|runId → token+exp) using `compute` so concurrent exchanges for the same key issue exactly one token. Reuse when ≥10 min left. Per spec, a different rule/repo/branch/run never shares. Cache is memory-only; lost on restart (new exchange mints a fresh token; old ones still valid).
**Rate limit**: token-bucket per (source IP, account), applied before history write; sized so 256/min per account passes (limit default 600/min/source+account, system-property tunable); unverifiable/unknown-issuer attempts only logged.

## R9 — Configuration as code
**Decision**: `WorkloadIdentityProviders` (a `GlobalConfiguration` with `@DataBoundSetter`s) is JCasC-compatible out of the box (`unclassified.workloadIdentityProviders`). Per-folder accounts: `ServiceAccountsJcasCConfigurator` is **optional** (only when the `configuration-as-code` plugin is present, via `@OptionalExtension`-style reflection-free `Extension(optional = true)` in a separate class) and exposes `jenkins.serviceAccounts:` list `{folder, name, scope, rules, disabled}`; creation reuses `ServiceAccountStore.create` including the FR-006 check run as SYSTEM-exempt (administrator semantics). Schema in [contracts/configuration-as-code.md](contracts/configuration-as-code.md). JCasC itself is not a core dependency, so the configurator is compiled against reflection-free interfaces only if available; otherwise the contract is delivered via a core `ServiceAccountsConfiguration` bean that the JCasC plugin can attach to.

## R10 — Audit trail
**Decision**: `SecurityListener.fireAuthenticated2` for each token authentication (debounced per request only; no store writes); config changes append `AuditEntry` into the account's `history.xml` (same ring as exchange attempts but separate type, not counted in the 200) and log at INFO via `java.util.logging`. Build cause `ServiceAccountCause extends Cause` shown in build page; attached through a `Cause` added in `ParameterizedJobMixIn`/`SCMTrigger`-independent manner: `CauseAction` created in an existing `Queue`-time hook — a `hudson.model.listeners.RunListener` is too late; use a `Queue.QueueDecisionHandler`-free approach: `ServiceAccountAuthentication` is detected in `Cause.UserIdCause` creation (`Cause.UserIdCause` already reads current authentication) → subclass/branch there with minimal core change.

## R11 — Metrics
**Decision**: Core has no metrics API; expose counters via a small `ServiceAccountMetrics` (AtomicLong maps) rendered on the Manage Jenkins page and published through a `jenkins.metrics`-agnostic `ExtensionPoint`-free getter, so the Metrics plugin can scrape. Counters: exchanges by provider × result, active accounts, token authentications by type.

## R12 — Build authorization (FR-029)
**Decision**: No change: queue items started by a service account carry its `Authentication`; `QueueItemAuthenticatorConfiguration` and default SYSTEM behavior apply exactly as for users (service-account SID is never special-cased).

## R13 — Folder lifecycle
**Decision**: `ItemListener.onRenamed/onLocationChanged/onDeleted` update store keys and bump generation (invalidates exchanged tokens); grants pointing at a renamed shared folder are rewritten; deleted shared folder → grant inert and flagged. User-id collision check on create via `User.getById(id, false)`.

## R14 — UI
**Decision**: Jelly pages under the folder action (`/service-accounts/`, `/service-accounts/<name>/` with tabs Scope, Rules, Tokens, Active tokens, History, Rule tester), Manage Jenkins entries as `ManagementLink` (Security category), scope editor using existing Jelly `f:` form controls with a folder picker (`f:select` backed by `doFillFolderItems` listing visible `ItemGroup`s). Follows existing core-UI conventions and `i18n` bundles; no new frontend framework.
