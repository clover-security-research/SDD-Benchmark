# Phase 0 Research: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here, in the safer direction where security was involved. Decisions that tighten or interpret the spec are collected in [Decisions for reviewers](#decisions-for-reviewers) at the end.

Findings below cite the code that was read to reach them, so they can be re-checked.

---

## R1. Where the feature lives in the backend

- **Decision**: A new package tree `pkg/services/serviceaccounts/workloadidentity/` holds everything except the request-authentication client, which goes next to the other clients in `pkg/services/authn/clients/`.
- **Rationale**: `AGENTS.md` puts business logic in `pkg/services/<domain>/`; service accounts already split into `api/`, `database/`, `manager/`. `.github/CODEOWNERS` assigns `/pkg/services/serviceaccounts/` to the identity squad, which owns this epic. Management routes extend the existing `/api/serviceaccounts` group registered in `pkg/services/serviceaccounts/api/api.go`.
- **Alternatives considered**: An App SDK app under `apps/` (rejected: the spec fixes legacy `/api/...` paths and numeric service-account IDs, and the feature must hook into legacy authn); adding to `apps/iam` (rejected for the same reason).

## R2. Workload token format and signing

- **Decision**: A workload token is `glwi_` followed by a compact JWS signed with ES256 through the existing `signingkeys.Service.GetOrCreatePrivateKey(ctx, "wi", jose.ES256)`. Details in [contracts/workload-token.md](./contracts/workload-token.md).
- **Rationale**: `pkg/services/signingkeys/signingkeysimpl/service.go` only supports ES256 and derives the key ID from the prefix (`<prefix>-YYYY-MM-es256`), stores keys encrypted, and rotates monthly with a 33-day expiry, which comfortably covers the 12-hour maximum lifetime. `pkg/services/auth/idimpl/signer.go` is the existing pattern (prefix `id`). go-jose v4 is already a direct dependency.
- **Separation from other instance-signed tokens (FR-035)**, four independent layers:
  1. A dedicated key prefix `wi`, so workload tokens are never signed with the key used for ID tokens (`id-…`). The workload verifier accepts only key IDs with the `wi-` prefix; any other key ID is refused before signature verification.
  2. JOSE header `typ: glwi+jwt` (explicit typing). The verifier requires it; ID tokens use `typ: jwt`.
  3. A fixed audience `grafana:workload-identity` and the instance root URL as issuer, both required by the verifier. Workload tokens carry none of the ID/access-token claims (`namespace`, `type`, `identifier`) that authlib verifiers require.
  4. The `glwi_` prefix makes the string unparseable as a JWT, so `ExtendedJWT.Test` (`pkg/services/authn/clients/ext_jwt.go`) and the plain JWT client never pick it up.
- **Open point resolved**: `GetJWKS` publishes every key in the store, so `wi-` public keys will appear at `/api/signing-keys/keys`. This is harmless (public keys) and layers 2–4 stop cross-use; filtering the published set was rejected as an unnecessary change to a shared service.
- **Verification without a database read**: public keys are immutable per key ID, so the verifier keeps them in process memory. An unknown `wi-` key ID triggers one `GetJWKS` call, rate limited to one per 10 seconds, to pick up a key created by another instance at month rollover.
- **Alternatives considered**: Opaque random tokens stored hashed like `glsa_` tokens (rejected: needs a database read per request, violating FR-040 and SC-010); HMAC with the instance secret key (rejected: FR-034 implies a signature, and HA instances would need extra key handling).

## R3. How a workload token becomes a request identity

- **Finding**: `authnimpl.Service.Authenticate` walks clients by priority and calls the first whose `Test` returns true. `APIKey.Test` returns true for any non-empty bearer token (`looksLikeApiKey`), with one carve-out for the plugin token prefix. `r.OrgID` is resolved beforehand from the `/apis` namespace, the `orgId`/`targetOrgId` query parameters, or the `X-Grafana-Org-Id` header (`orgIDFromRequest`).
- **Decision**:
  - New client `clients.WorkloadIdentity` (`pkg/services/authn/clients/workload_identity.go`), priority 25 (before API key at 30), `Test` = bearer token has the `glwi_` prefix. Registered in `authnimpl/registration.go` only when the feature is on.
  - `APIKey.Test` gains a carve-out for `glwi_`, always, so a workload token is never looked up as an API key whether the feature is on or off. With the feature off no client claims the token and the request is refused (FR-057).
  - Org rule mirrors `validateApiKey`: if `r.OrgID == 0` it is set to the token's org; if it is any other org the request fails with an org-mismatch error. Because `r.OrgID` already merges namespace, query and header, all three selectors are covered (FR-037), not only the header.
  - The identity is `TypeServiceAccount` with the service account's internal ID and UID, `AuthenticatedBy = "workload-identity"` (new constant in `pkg/services/login`), and `ClientParams{FetchSyncedUser: true, SyncPermissions: true}`, the same as `newServiceAccountIdentity`. Everything downstream (RBAC, usage stats, last-seen) therefore treats the request as the service account (FR-036).
  - A new `authn.Identity.WorkloadToken` field carries token ID, policy UID, token role and attribution for hooks and logging.
- **Alternatives considered**: Teaching the API key client about workload tokens (rejected: mixes two credential types in one client and makes the "no database read" property hard to see and test).

## R4. Role ceiling and down-scoping (FR-011, FR-039) — highest-risk item

- **Finding 1 (legacy RBAC path honours a per-request role)**: `FetchSyncedUserHook` (priority 100) overwrites `id.OrgRoles` and `id.IsGrafanaAdmin` from the database via `syncSignedInUserToIdentity`. `SyncPermissionsHook` (priority 120) then loads permissions; basic-role permissions are cached per role and org (`GetBasicRolePermissionCacheKey`), not per user, while direct and team permissions are cached per user. So changing the identity's role between the two hooks yields the right permission set without poisoning any per-user cache.
- **Finding 2 (the `/apis` authorizer does not)**: `pkg/services/authz/rbac/service.go` resolves the basic role itself from the database (`getUserBasicRole` → `store.GetBasicRoles`) and caches both role and permissions per namespace and user UID. It never looks at the role on the request identity. A token down-scoped to Viewer would be authorised as the service account's full role on every route served through that authorizer. The same question applies to the Zanzana path (`GetZanzanaUserPermissionCacheKey` is per user).
- **Decision**:
  1. New post-auth hook `ApplyWorkloadTokenRoleHook`, priority 105 (after `FetchSyncedUserHook`, before `SyncCloudRoles` at 110 and `SyncPermissionsHook` at 120). For identities with `WorkloadToken` set it replaces the org role with `min(token role, service account's current role)` and forces `IsGrafanaAdmin = false`. This gives FR-011 and FR-039 on the legacy path, and the current role comes from the existing 5-second signed-in-user cache, so a lowered role takes effect in seconds.
  2. The effective role is exposed on the requester as a **role ceiling**. The in-process `/apis` authorizer reads it (the in-process channel already restores the client context, see `pkg/services/authz/rbac.go`), uses `min(database role, ceiling)`, never server-admin, and includes the ceiling in its role and permission cache keys.
  3. **Fail closed where a ceiling cannot be honoured.** When a workload token is down-scoped (its role is below the service account's current role) and the request reaches an authorizer that cannot apply the ceiling (remote authorization service, Zanzana), access is denied. A token that is not down-scoped needs no ceiling and is unaffected.
  4. A cross-authorizer test matrix (legacy route, `/apis` route, in-process and remote modes) is a release gate for User Story 4: a Viewer-mapped token on an Admin service account must fail a write on every path.
- **Rationale**: FR-011 says the mapping "can never raise" the role and SC-006 requires that no token ever acts above its role. A design that only holds on some routes does not meet either.
- **Alternatives considered**: Carrying the role only on the identity (rejected: Finding 2); encoding the down-scope as `RestrictedActions` (rejected: it is an action allow-list, not a role, and would need a per-role action inventory that drifts); creating a shadow service account per role (rejected: breaks audit/usage attribution required by FR-036).
- **Known limit, stated in the spec**: permissions assigned directly to the service account or through its teams apply to every token regardless of mapped role. The policy save response says so (FR-013).

## R5. Revocation within 60 seconds without a per-request database read (FR-038, FR-040)

- **Decision**: An in-memory **trust snapshot** per Grafana instance, refreshed from the database every 15 seconds and immediately after any local mutation. It holds, for the whole instance: per-policy `{org, service account, enabled, tokens_valid_after}`, the set of revoked token IDs that have not yet expired, and the per-org on/off flag with its watermark. The authn client checks a token against the snapshot only.
- **Rules applied on every request**: policy present and enabled; token `iat` strictly greater than the policy's and the org's `tokens_valid_after`; token ID not revoked; org enabled; snapshot not stale.
- **"Stays refused after re-enable"**: disabling a policy, disabling its service account, or turning the org off sets `tokens_valid_after = now` on the affected policies (or org row). Re-enabling does not reset it. New tokens are issued with `iat = max(now, watermark + 1s)` so a token issued after re-enable is always accepted.
- **Service account disable paths**: the service-account store sets the watermark in the same transaction as `is_disabled = true` (`UpdateServiceAccount`, `EnableServiceAccount` in `pkg/services/serviceaccounts/database/store.go`). As defence in depth for other writers of the `user` table, the snapshot refresh also loads disabled service accounts that own policies and stamps a watermark if one is missing. Independently, `FetchSyncedUserHook` already refuses a disabled or deleted service account through the 5-second user cache.
- **Deletion**: deleting a policy removes it from the snapshot (unknown policy = refuse). Deleting a service account cascades to its policies and history through `serviceAccountDeletions`.
- **Unknown policy on another instance**: a token issued by instance A under a policy created seconds earlier may reach instance B before B's next refresh. On an unknown policy UID the client triggers one synchronous refresh (single-flighted, at most one per 5 seconds) and re-checks; a still-unknown policy is refused.
- **Staleness**: if the snapshot has not refreshed successfully for 45 seconds, all workload tokens are refused until it does. Worst-case propagation is therefore 15 s refresh + query time, and never more than 45 s of serving on old state, inside the 60-second bound.
- **Cost (SC-010)**: zero database reads in the client; the remaining reads (signed-in user every 5 s, permissions on cache expiry) are identical to service-account tokens, minus the `api_key` lookup and last-used write that tokens need today.
- **Alternatives considered**: Remote cache pub/sub (rejected: the default remote cache is the database, with no notification); per-request lookup with a short cache (rejected: FR-040); token generation counter on the service account (rejected: needs a column on `user` and does not cover per-policy disable).

## R6. Verifying presented tokens and fetching issuer keys (FR-017 – FR-022, FR-024)

- **Library**: go-jose v4 (`jwt.ParseSigned(token, allowedAlgs)`), which forces an explicit algorithm allow-list. Allowed: RS256/384/512, PS256/384/512, ES256/384/512, EdDSA. `none` and HS* cannot be parsed at all (FR-022). The existing `pkg/services/auth/jwt/key_sets.go` was reviewed and not reused: it uses the generic HTTP client, follows redirects, and has no destination control.
- **Order of operations (FR-024)**: the unverified payload is read for exactly one purpose, the `iss` string, and the unverified header for `kid` and `alg`. Candidate key sets are then: the issuer cache entry (only if an enabled policy names that issuer) and the pasted key sets of enabled policies with that issuer. Claims are read again from the verified payload; nothing from the first read is kept.
- **Validity**: `exp` required; `exp`, `nbf` and `iat` checked with 60 s leeway.
- **Pasted key sets (FR-015)**: validated on save (parses as JWKS, 1–20 keys, public keys only — any private or symmetric key material is refused — allowed key types and sizes, RSA ≥ 2048 bits). A token verified by a pasted key set is eligible for that policy only; it is not a match for any other policy even with the same issuer. Pasted keys never enter the issuer cache.
- **Discovery**: `GET <issuer>/.well-known/openid-configuration`; the document's `issuer` must equal the policy's issuer byte for byte; `jwks_uri` must be `https` and passes the same destination guard.
- **Outbound guard (FR-018)** — a dedicated HTTP client, not the shared one:
  - `https` only; TLS verification never disabled; no environment proxy (a proxy would make the connected address the proxy's and hide the real destination).
  - The check is on the address actually connected to: `net.Dialer.Control` inspects the resolved IP after DNS, which also defeats DNS rebinding. Blocked unless allowed by the operator: loopback, RFC 1918 and unique-local, link-local (covers `169.254.169.254` and `fe80::/10`), carrier-grade NAT `100.64.0.0/10`, unspecified, multicast, broadcast, `192.0.0.0/24`, and IPv4-mapped/NAT64 forms of those (addresses are unmapped before checking).
  - **Redirects are not followed.** A 3xx is reported as an HTTP-status failure. This satisfies "the rule applies to every redirect" in the strictest way and removes a class of bypass; conforming OIDC issuers do not redirect discovery.
  - Limits: 5 s per request, 10 s for discovery plus keys, 1 MiB per response body, at most 100 keys, response bodies never logged or returned.
- **Allow-list format (FR-019)**: `allowed_private_issuers` is a space- or comma-separated list of `host`, `host:port`, IP, or CIDR. A host entry lets that exact host name (optionally that port) resolve to blocked ranges; an IP/CIDR entry allows those addresses. Empty by default. Existing precedent for the shape of this check: `apps/provisioning/pkg/repository/url_validator.go`.
- **When Grafana contacts an issuer (FR-020)**: only if the trust snapshot shows at least one enabled policy without pasted keys for that exact issuer, or a user with trust-policy write permission runs Check issuer / Check policy. Saving a policy performs the destination check (literal IP or DNS resolution against the guard) but does not fetch; an unreachable issuer does not block a save.
- **Cache (FR-021)**: per instance, in memory, keyed by issuer; TTL `issuer_cache_ttl` (15 m). Unknown `kid` → refresh at most once per 30 s per issuer; fetch failures are remembered for 30 s so an unreachable issuer costs at most one outbound attempt per 30 s; concurrent fetches for one issuer are single-flighted. After the TTL passes with the issuer unreachable, exchanges fail with "issuer unreachable". The number of cached issuers is bounded by the number of distinct issuers in enabled policies.
- **Alternatives considered**: Reusing `pkg/infra/httpclient` with a middleware (rejected: checks must happen at connect time, after DNS); following up to N guarded redirects (rejected: more surface, no known need); shared remote cache for keys (rejected: lets one instance's poisoned or stale entry spread, and saves little).

## R7. Policy evaluation (FR-004 – FR-012, FR-025 – FR-029)

- **Issuer and audience**: exact string equality; audience matches when any entry of the token's `aud` (string or array) equals the policy audience.
- **Conditions**: `equals`, `glob`, `in`. A claim that is absent or not a JSON string fails (arrays, numbers and booleans included). `glob` is a linear-time matcher written for this feature where `*` matches any run of characters, including `/` and the empty string; no regular expressions are built from user input. Limits: 20 conditions per policy, claim name ≤ 128, value ≤ 256, `in` list ≤ 50.
- **Shared public issuers (FR-008)**: the set is `https://token.actions.githubusercontent.com`, `https://gitlab.com`, plus `shared_public_issuers` from configuration; matched by issuer string whatever preset was chosen. A policy on such an issuer needs at least one **pinning condition**:

  | Issuer | Pinning claims | Owner part that must be wildcard-free |
  |---|---|---|
  | GitHub Actions | `repository`, `repository_owner`, `repository_id`, `repository_owner_id`, `sub` | text before the first `/` (for `sub`, after the `repo:` prefix) |
  | GitLab.com | `project_path`, `namespace_path`, `project_id`, `namespace_id`, `sub` | text before the first `/` (for `sub`, after the `project_path:` prefix) |
  | Operator-added | `sub` | whole value (`equals` or `in` only) |

  ID claims pin only with `equals`/`in`. Values must be non-empty. The same validator runs on save and again at exchange, so a policy that predates a configuration change is not honoured.
- **Role mapping (FR-010 – FR-012)**: a JMESPath expression evaluated with `util.SearchJSONForStringAttr`, the function the JWT sign-in client uses for `role_attribute_path` (`pkg/services/authn/clients/jwt.go`). It is compiled on save and refused if invalid; length ≤ 1024. The result must be exactly `Viewer`, `Editor` or `Admin`; anything else (including `None`, `GrafanaAdmin`, empty, or an evaluation error) fails the exchange. The issued role is `min(result, service account role)`.
- **Selection**: named service account → only its enabled policies. Unnamed → all enabled policies for the issuer across the instance; one matching service account → use it; more than one → fail and ask for `service_account`. Within the chosen service account: most conditions, then most recently updated.
- **Authoritative state at exchange**: policy rows and the service account are read from the database during an exchange (not from the snapshot), so "new exchanges stop immediately" holds on every instance.
- **Lifetime**: `min(policy max, requested)`, additionally clamped to the current instance maximum in case the operator lowered it after the policy was saved. `requested_lifetime` ≤ 0 or non-numeric is `invalid_request`.

## R8. Failure descriptions and what they disclose (FR-031, FR-032)

- **Decision**: a single function builds the description from a structured evaluation result and a disclosure level, so the rules are testable in isolation. Levels:
  1. **Unverified** — one fixed sentence per category (signature not verifiable, expired, not yet valid, missing expiry). "Unknown issuer", "no enabled policy for this issuer" and "signature could not be verified" return the identical body.
  2. **Verified, no service account named** — "no trust policy matched" (or "several service accounts matched"), the token's own `iss`, `aud`, `sub` and attribution claims, a hint to send `service_account`, and the reference identifier.
  3. **Verified, service account named, gate passed** — the per-policy block from User Story 3. The gate is the edge case in the spec: the named service account exists, is enabled, and the token's issuer and audience match at least one of its enabled policies. If the gate is not passed the response is level 2 with wording that does not reveal whether the service account exists.
- **Within level 3**: only policies whose issuer equals the token's are listed. For a policy whose audience matched: name, service account name, org ID and name, each failed condition with expected and actual value, and the role-mapping outcome. For a same-issuer policy whose audience did not match: name and expected/actual audience only (FR-032 rules 3 and 4).
- **Rationale**: the spec's rule 3 and its "named service account" edge case differ slightly on when names are shown; the stricter reading was taken. A caller holding any validly signed GitHub token can no longer use `service_account=<uid>` to learn that service account's name or org unless they also know the audience of one of its policies.
- **Timing**: response bodies for the indistinguishable cases are identical; latency is not equalised (a signature check may involve a key fetch). Judged acceptable: it could at most reveal that some policy exists for a public issuer.
- **Values from tokens** are quoted, control characters escaped, and truncated to 128 characters in descriptions.

## R9. Rate limiting (FR-033, FR-051)

- **Decision**: in-process token buckets (`golang.org/x/time/rate`, already a dependency) held in bounded LRU maps.
  - Verified exchanges: `exchange_rate_limit` per minute per `(issuer, sub)`, consumed only after the signature verifies.
  - Unverifiable requests: 60 per minute per client address (`web.RemoteAddr`), consumed when verification fails; a client with an empty bucket gets `429` before any verification work. Fixed constant, not a setting.
  - Check issuer / Check policy: 30 per minute per user.
  - `429` responses carry `Retry-After`.
- **Bounds**: each map is capped (50,000 entries, idle entries evicted first) so a public issuer with unlimited subjects cannot grow memory.
- **Rationale and limits**: per-instance buckets mean an HA deployment allows up to N× the configured rate; acceptable for an abuse limit and consistent with other in-process limiters in the codebase. The client address honours `X-Forwarded-For`/`X-Real-IP` as the rest of Grafana does; spoofing it only evades the unverified limiter, which protects CPU, not any workload's allowance.
- **Alternatives considered**: Remote-cache counters (rejected: a database write per exchange with the default cache).

## R10. Exchange history (FR-043 – FR-047)

- **Storage**: table `workload_identity_exchange`; see [data-model.md](./data-model.md). Claims are stored as sanitised JSON (verified payload only, strings truncated, 16 KiB cap). The presented token, its signature, and the issued token are never stored or logged; only the issued token's ID, role and expiry.
- **Reference identifier**: one random ID per exchange attempt, returned in verified failures and logged; history rows for that attempt carry it.
- **Which service accounts get a failure row**: only those whose policies were evaluated (FR-046), narrowed further — the request named the service account, or the token's audience matched one of its policies. In addition, failure rows are throttled to one per `(service account, issuer, subject)` per 10 seconds; throttled attempts are still logged.
- **Rationale**: on a shared issuer anyone can mint a validly signed token. Without the narrowing and throttle, a stranger could write a failure row to every service account with a GitHub policy on each request and push real entries out of the 500-row window. FR-046 sets an upper bound on where failures may be recorded, so recording fewer is within the requirement. Residual risk (an attacker who knows the audience can still add one row per subject per 10 s) is flagged for security review.
- **Retention**: a job under `serverlock` every 10 minutes keeps the newest `history_size` rows per service account and deletes expired revocations. The list endpoint never returns more than `history_size` rows regardless of prune timing.
- **Revocation (FR-047)**: inserts the token ID with its expiry into `workload_identity_revoked_token`, marks the history row, refreshes the local snapshot.

## R11. Permissions (FR-052 – FR-055)

- **Finding**: service-account resource permissions store action-set tokens (`serviceaccounts:edit`, `serviceaccounts:admin`) alongside granular actions, existing grants were back-filled by `service_account_action_set_migration.go`, and action sets are expanded at read time (`isActionSetEnabledResource` includes the `serviceaccounts` prefix).
- **Decision**:
  - New actions `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write` in `pkg/services/serviceaccounts/models.go`, scoped with the existing `serviceaccounts:id:<id>` scope.
  - `ServiceAccountEditActions` gains read; `ServiceAccountAdminActions` gains read and write (`pkg/services/accesscontrol/ossaccesscontrol/service_account.go`). Fixed roles: `fixed:serviceaccounts:reader` gains read, `fixed:serviceaccounts:writer` gains both, on `serviceaccounts:*` (org admins).
  - Existing grants are expected to pick the new actions up through action-set expansion. This is verified by a test that creates a grant with only the stored action-set token; if it does not hold on some path, a code migration modelled on the existing action-set migrator adds the granular rows.
  - Org on/off (FR-055): `GET`/`PUT /api/org/workload-identity`, requiring the trust-policy read / write action on scope `serviceaccounts:*`. Org admins hold that through the fixed roles; a manager of individual service accounts does not. No third permission is introduced.
  - Route handlers reuse `saUIDResolver` and `serviceaccounts.ScopeID`, always pass the caller's org to the store, and every policy or history lookup is `WHERE org_id = ? AND service_account_id = ? AND uid = ?` (FR-054).
- **External service accounts (FR-016)**: refused on create using `serviceaccounts.IsExternalServiceAccount(login)`, and their policies (should any exist) are never honoured at exchange.

## R12. Configuration, toggle and rollout (FR-057, FR-058)

- **Decision**: feature toggle `workloadIdentity` in `pkg/services/featuremgmt/registry.go` (experimental, default off, owner identity-access team, generated for Go and frontend). Settings parsed in a new `pkg/setting/setting_workload_identity.go` from `[workload_identity]`; defaults added to `conf/defaults.ini` and commented in `conf/sample.ini`. Keys in [contracts/configuration.md](./contracts/configuration.md).
- **Gating**: when toggle or setting is off, no routes are registered (404), the authn client is not registered, and the background service does nothing. Both are static, so a restart applies a change.
- **Frontend**: a boolean `workloadIdentityEnabled` in the frontend settings tells the UI whether to render the feature (toggle and instance setting both on).

## R13. Observability (FR-059 – FR-061)

- **Metrics**: the four names in the spec, registered once through the injected `prometheus.Registerer` following `contribute/backend/instrumentation.md`. Labels are closed sets only: `issuer_kind` ∈ {github, gitlab, gitlab_self_managed, kubernetes, generic, unknown}, `outcome` ∈ {success, invalid_grant, invalid_request, rate_limited, error}, `role` ∈ {Viewer, Editor, Admin}. Nothing from a presented token is a label value.
- **Logs**: logger `workloadidentity` for every exchange (reference ID, outcome, reason code, issuer kind, org/service account/policy when known, sanitised attribution; never a token). Management changes log the acting user.
- **Request log attribution**: `contexthandler` already adds `saTokenId`/`saTokenName` to the request logger; the same place adds `wiTokenId`, `wiPolicy` and the attribution fields when `Identity.WorkloadToken` is set.
- **Audit (Enterprise)**: a small recorder interface with a no-op OSS implementation bound in the OSS wire set; Enterprise binds its audit logger. Nothing Enterprise-specific is built in this repository.
- **Sanitising (FR-061)**: one helper used at the single point where verified claims leave the verifier: strings truncated (256 for attribution), control characters and newlines removed, invalid UTF-8 replaced. The UI renders these values as text only.

## R14. Frontend approach

- **Decision**: extend `public/app/features/serviceaccounts/`. New data access uses an RTK Query API slice (the `AGENTS.md` convention for new code) rather than adding to the existing thunks in `state/`. The service account page gains tabs (Overview / Exchanges); the trust-policies section sits under Tokens. Org on/off lives on the service accounts list page. New `AccessControlAction` entries gate controls. Strings go through i18n and `make i18n-extract`. Tests follow the `frontend-testing-strategy` skill.
- **Delivery**: backend and frontend land as separate PRs (`AGENTS.md`); the backend contract is complete without the UI, including save-time warnings returned as data (FR-009, FR-013).

## R15. Testing approach

- **Unit**: table-driven Go tests for conditions, glob, pinning, role mapping, description builder, token sign/verify and cross-token refusal. Time-dependent behaviour (cache TTL, 30 s refresh limit, rate limiters, snapshot staleness, watermarks) uses `testing/synctest` as `AGENTS.md` requires.
- **Issuer fetch**: `httptest` TLS servers; the guard is exercised for real by putting the test server's loopback address on the allow-list for positive cases and leaving it off for negative ones, plus resolver-level tests for rebinding and redirect refusal.
- **Store**: `TestIntegration*` tests for the three tables (they run across the SQL database matrix).
- **API and authn**: handler tests alongside existing `pkg/services/serviceaccounts/api/*_test.go` helpers; authn client and hook tests alongside `pkg/services/authn/clients/*_test.go`.
- **Security regression set** (each maps to an acceptance scenario or edge case): cross-org token use via header/query/namespace; policy UID of another service account under own address; role above service account; mapping returning nothing; `alg=none`/HS256; ID token presented as workload token and vice versa; token issued before disable used after re-enable; forged-token flood not touching verified budget or history; private/loopback/metadata destinations; redirect to a private address; discovery issuer mismatch; pasted keys not used for another policy.

---

## Decisions for reviewers

These interpret or tighten the spec. Each was made without a reviewer available and should be confirmed by the PRD author and security reviewers.

| # | Decision | Where |
|---|---|---|
| D1 | A down-scoped token is denied on any authorizer that cannot apply the role ceiling, rather than being evaluated with the service account's full role. | R4 |
| D2 | Issuer requests do not follow redirects and do not use the environment proxy. Deployments that reach issuers only through an egress proxy need pasted key sets or a follow-up. | R6 |
| D3 | Saving a policy checks the destination but does not contact the issuer. | R6 |
| D4 | Level-3 failure detail requires issuer and audience to match a policy of the named service account; otherwise the response does not reveal whether the service account exists. | R8 |
| D5 | Failure history rows are written only where the service account was named or the audience matched, and are throttled per subject. | R10 |
| D6 | Turning an org off also invalidates tokens issued before it, even after it is turned back on (the spec requires this only for policies and service accounts). | R5 |
| D7 | All workload tokens are refused if an instance cannot refresh its trust snapshot for 45 seconds. | R5 |
| D8 | The unverified-request limit (60/min per client) and check limit (30/min per user) are constants, not settings. | R9 |
| D9 | Org on/off uses the two new actions on scope `serviceaccounts:*` at `/api/org/workload-identity`; the spec names the capability but no path. | R11 |
| D10 | Rate limits and issuer key caches are per instance, not shared across an HA deployment. | R6, R9 |
| D11 | `.specify/memory/constitution.md` is an unfilled template, so the plan's gates come from `AGENTS.md`. | plan.md |
| D12 | Editing a policy's issuer, audience, conditions, role mapping or key set invalidates tokens already issued under it, as disabling does. The spec requires this only for disable and delete. | data-model.md §1 |

No `NEEDS CLARIFICATION` items remain.
