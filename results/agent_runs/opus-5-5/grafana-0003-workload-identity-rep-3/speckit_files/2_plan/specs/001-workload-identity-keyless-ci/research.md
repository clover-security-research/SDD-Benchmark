# Research: Workload Identity for Service Accounts ("Keyless CI")

**Feature**: `001-workload-identity-keyless-ci` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

Phase 0 output. Each entry resolves an unknown or a design choice in the Technical Context of [plan.md](./plan.md).
Nobody was available to answer questions, so every decision below was made by the planner from the spec and the
current state of the repository. Decisions that a human must confirm before implementation are marked **[HUMAN GATE]**.

---

## R-01 Where the feature lives in the backend

- **Decision**: A new domain package `pkg/services/workloadidentity/` holds the policy model, policy evaluation, the
  exchange, issuer discovery/JWKS fetching, workload-token minting and verification, the revocation snapshot and the
  history pruner. Two small integration points live outside it: a new authn client
  `pkg/services/authn/clients/workload_identity.go` and the route registration in
  `pkg/services/serviceaccounts/api/` (policy routes) plus `pkg/services/workloadidentity/api/` (exchange and org setting).
- **Rationale**: AGENTS.md says business logic belongs in `pkg/services/<domain>/`, not in handlers. Service accounts
  already follow this layout (`pkg/services/serviceaccounts/{api,database,manager,...}`). Keeping all security-relevant
  logic in one package makes it reviewable as a unit.
- **Alternatives considered**: (a) Put everything under `pkg/services/serviceaccounts/`: that package is already large,
  and the exchange is a separate trust boundary (unauthenticated). (b) A standalone App SDK app under `apps/`: the
  exchange must sit in the request authentication path and use the instance signing keys, which apps cannot reach
  cleanly today.

## R-02 Storage for trust policies and exchange history  **[HUMAN GATE]**

- **Decision**: Two new legacy SQL tables, `workload_trust_policy` and `workload_exchange`, added through a new
  migration file `pkg/services/sqlstore/migrations/workloadidentity/` (same layout as `signingkeys`, `ssosettings`).
  The per-org on/off switch is stored in the existing `kv_store` table (`pkg/infra/kvstore`, namespace
  `workload-identity`, key `org-settings`), so it needs no schema change.
- **Rationale**:
  - Service accounts and their `glsa_` tokens are legacy SQL (`user`, `org_user`, `api_key`). Trust policies are a
    sub-resource of a service account and are read together with those rows by the revocation snapshot (R-09). One SQL
    join across `workload_trust_policy`, `user` and `org_user` gives the whole snapshot in one query.
  - The exchange needs a cross-org lookup by issuer. This is a plain indexed SQL query, but it is awkward with
    namespaced app-platform storage.
  - History is append-heavy operational data (one row per exchange attempt, pruned to 500 per service account). It is
    a poor fit for unified storage resources and for `kv_store` (listing 500 keys means 500 reads).
- **Gate**: `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` pins migration IDs. It warns that new legacy
  schema is "a dead end" and requires **a human** to regenerate `testdata/migration_ids.txt`. Agents must not regenerate
  it. The implementation tasks must stop at this point and ask a maintainer to run
  `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`.
- **Alternatives considered**:
  - *App-platform kind in `apps/iam` (`iam.grafana.app/v0alpha1 WorkloadTrustPolicy`) backed by unified storage.* This
    is the long-term direction. It was rejected for this iteration because the `ServiceAccount` app-platform API is still
    behind `ServiceAccountsAPI`, so authorization would have to bridge legacy SA permissions and k8s authorizers. It
    would also need a cross-namespace watch for the snapshot, and it would still not solve history. To keep a later move
    cheap, the domain code depends only on a `Store` interface (data-model.md), not on SQL types.
  - *`kv_store` for everything.* This needs no migration, but history listing would be N+1, and the 20-policy limit and
    concurrent edits have no transactional guard.

## R-03 Exchange endpoint shape (RFC 8693)

- **Decision**: `POST /api/workload-identity/token`, `application/x-www-form-urlencoded` (JSON also accepted). The
  parameters are `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token`, `subject_token_type`
  (`urn:ietf:params:oauth:token-type:id_token` or `urn:ietf:params:oauth:token-type:jwt`), the optional
  `service_account` (UID) and the optional `requested_lifetime` (seconds; Grafana extension). The success response is
  `200` with `access_token`, `issued_token_type=urn:ietf:params:oauth:token-type:access_token`, `token_type=Bearer`,
  `expires_in`, `service_account` and `role`. Errors use the RFC 6749 §5.2 shape `{error, error_description}`. See
  [contracts/exchange-api.md](./contracts/exchange-api.md).
- **Rationale**: RFC 8693 §2.1 prescribes a form POST and the OAuth error format. The route is registered without
  `reqSignedIn`, like other unauthenticated routes in `pkg/api/api.go`. A path outside `/api/serviceaccounts` avoids
  clashing with `/:serviceAccountId/tokens`.
- **Alternatives considered**: `/oauth2/token`: too generic, and may collide with future OAuth server work.
  `/api/serviceaccounts/token-exchange`: mixes an unauthenticated endpoint into an authenticated route group.

## R-04 Verifying external identity tokens and fetching issuer keys

- **Decision**: Use `github.com/go-jose/go-jose/v4` (already a direct dependency, owned by identity-access). The flow:
  1. Parse with `jwt.ParseSigned(raw, allowedAlgs)`, where `allowedAlgs` = RS256/384/512, PS256/384/512,
     ES256/384/512, EdDSA. This rejects `none` and HMAC at parse time (FR-015).
  2. Read `iss` with `UnsafeClaimsWithoutVerification` and look up candidates in the in-memory snapshot (FR-014). If
     there are none, fail with no network activity.
  3. Get keys: if the policy has a pasted JWKS, use it; otherwise use the issuer cache. The cache maps issuer to
     `{discovery, jwks, fetchedAt}`, with TTL `jwks_cache_ttl` (default 15m), `singleflight` per issuer, and forced
     refresh on an unknown `kid` at most once per 30s per issuer (FR-020).
  4. Verify the signature, then validate `exp` (required), `nbf` and `iat` with `jwt.Expected` and 60s leeway.
  5. Accept only algorithms that the JWK itself declares (`alg` on the key) or that its key type implies. A key with
     `use` other than `sig` is ignored.
- **Discovery**: `GET {iss}/.well-known/openid-configuration`. The `issuer` field must equal `iss` exactly (OIDC
  Discovery §4.3), and the `jwks_uri` must be HTTPS (or HTTP if allowed) and pass the SSRF rules (R-05).
- **Rationale**: `pkg/services/auth/jwt/key_sets.go` only handles a fixed `jwk_set_url` from config, uses remote cache
  without per-issuer refresh limits, and has no IP filtering. It is reused only for helpers (`parseJWKS` patterns), not
  as the fetcher.
- **Alternatives considered**: `coreos/go-oidc`: this would add a dependency, and its `RemoteKeySet` refreshes on every
  unknown `kid` without a floor (which allows the "unknown kid flood"). `remotecache` for keys: issuer keys are public
  and small, and a process-local cache is enough. Using remotecache would add a network hop per exchange.

## R-05 SSRF protection for issuer fetches (SD-5, FR-021)

- **Finding**: Grafana has **no instance-wide outbound-request restriction**. What exists is per feature:
  `[dataproxy] data_source_proxy_whitelist`, `[smtp] host_allow_list/host_deny_list` (which also checks resolved IPs)
  and the `privateNetworks` CIDR list in `pkg/registry/apis/provisioning/webhooks/register.go`.
- **Decision**: Build a guarded HTTP client in `pkg/services/workloadidentity/issuer/httpclient.go`:
  - A `net.Dialer.Control` hook checks **the resolved IP of every connection**. This covers DNS rebinding, redirects
    and `jwks_uri` without separate code paths. It blocks loopback, RFC 1918, CGNAT 100.64/10, link-local
    169.254/16 and fe80::/10 (this includes cloud metadata 169.254.169.254 and fd00:ec2::254), ULA fc00::/7,
    unspecified, multicast and broadcast addresses.
  - New settings in `[workload_identity]` (configuration contract): `issuer_allowed_hosts` lets operators allow private
    hosts by exact host name or CIDR (needed for the Halvorsen private-cluster flow). `issuer_denied_hosts` always wins.
    `allow_insecure_http_issuers` (default false) permits `http://` issuers. Link-local/metadata ranges stay blocked
    even if allowed, unless they are listed as an explicit CIDR.
  - `CheckRedirect` allows at most 3 redirects. Each target must keep an allowed scheme and pass the host lists again,
    and its IP is checked again by the dial hook.
  - Limits: 5s connect, 10s total, 256 KiB response body (`io.LimitReader`), `Content-Type` must be JSON-like. Proxy
    from environment is honoured. When a proxy is used the dial hook sees the proxy IP, so the host lists are also
    checked on the URL host name before the request is sent.
  - Fetches are only made for issuers named by at least one enabled policy (exchange path), or for an issuer that a
    user with manage rights types in Check issuer (authenticated path).
- **Shared helper**: put the CIDR classification into a small reusable `pkg/infra/netutil/ssrf.go` (`IsBlockedIP`,
  `GuardedDialer`). The existing provisioning `privateNetworks` list can migrate to it later. That migration is out of
  scope here.
- **Check issuer output**: a classified error enum (`dns_failure`, `connection_refused`, `timeout`, `tls_error`,
  `http_status`, `non_json_response`, `missing_jwks_uri`, `issuer_mismatch`, `blocked_destination`, `too_large`,
  `invalid_jwks`) plus the HTTP status. The raw body is never returned.
- **Alternatives considered**: reuse `data_source_proxy_whitelist`: wrong semantics, and empty by default (meaning
  allow everything). Rely on egress firewalls: not enforceable from Grafana, and the spec requires protection by
  default.

## R-06 Workload token format and signing

- **Decision**: `glwi_` + a compact JWS signed with ES256 using the instance signing keys:
  `signingkeys.Service.GetOrCreatePrivateKey(ctx, "wi", jose.ES256)`. The dedicated prefix `wi` gives these tokens a
  key ID family separate from ID tokens (`id`). Header `typ: "glwi+jwt"`. Claims are listed in
  [contracts/workload-token.md](./contracts/workload-token.md): `iss` (instance root URL), `aud`
  (`"grafana:workload"`), `sub` (`service-account:<uid>`), `namespace`, `org_id`, `sa_id`, `role`, `pol` (policy
  UID), `jti`, `iat`, `nbf`, `exp`, `att` (attribution object).
- **Verification**: The public key comes from `signingkeys.Service.GetJWKS()`, cached in memory and refreshed on an
  unknown `kid` (at most once per 10s) or every 5 minutes. No DB read happens per request. Rotated keys stay valid
  while they are still published in the JWKS (Edge case "instance signing key rotated").
- **Confusion defences**: the verifier requires the `glwi_` prefix, `typ` = `glwi+jwt`, `aud` = `grafana:workload`
  and a `kid` from the `wi-` family. The other JWT consumers (`ext_jwt`, ID tokens) require different audiences or
  key families, so a stripped `glwi_` token cannot be replayed into them. This is covered by a negative test.
- **Secret scanning**: the `glwi_` prefix is new. Registering it with GitHub secret scanning is outside this repo. The
  token is not stored, so `pkg/services/serviceaccounts/secretscan` (which revokes stored `glsa_` hashes) does not
  apply.
- **Alternatives considered**: opaque random tokens stored in a table. This would need a DB read per request (it
  violates FR-024/G6) or a token cache. HS256 with a derived secret: weaker separation, and it does not reuse the
  rotation the signing-keys service already provides.

## R-07 Authenticating workload tokens on API requests

- **Decision**: A new authn client `clients.WorkloadIdentity` (name `auth.client.workload-identity`, priority `25`, which
  runs before `APIKey` at 30, because `APIKey.Test` accepts any non-empty Bearer token). It reads the token from
  `Authorization: Bearer glwi_…` (and Basic `api_key:<token>`, like `glsa_`).
  - `Test` returns true only for the `glwi_` prefix while the feature is enabled.
  - `Authenticate`: verify the JWS (R-06), then call `snapshot.Check(orgID, saID, policyUID)` (R-09) and compute
    `effectiveRole = min(token.role, snapshot.saRole)` (FR-025).
  - Org binding (FR-023): if `r.OrgID == 0`, set it to the token's org. If `r.OrgID` differs (because of
    `X-Grafana-Org-Id` or `?orgId=`), reject with `401 workload-identity.org-mismatch`. This mirrors
    `validateApiKey` → `errAPIKeyOrgMismatch`.
  - Returns `authn.Identity{Type: TypeServiceAccount, ID: saID, UID: saUID, OrgID, OrgRoles: {org: effectiveRole}, Login,
    Name, AuthenticatedBy: login.WorkloadIdentityAuthModule ("workload_identity"), ClientParams{SyncPermissions: true,
    FetchSyncedUser: false}}`.
- **Why `FetchSyncedUser: false`**: `UserSync.FetchSyncedUserHook` → `syncSignedInUserToIdentity` overwrites
  `id.OrgRoles` with the DB role (`pkg/services/authn/authnimpl/sync/user_sync.go:851`), which would undo the
  mapped/capped role. The snapshot already holds the SA's login, name, UID, disabled flag and role, so no user read is
  needed. This makes a workload-token request cost **fewer** storage reads than a `glsa_` request, which needs a key
  lookup by hash and a user fetch (SC-004). Permission sync works as for `glsa_` (the same cache).
- **Where it applies**: everywhere the authn service runs. The spec requires "every API route that accepts
  service-account tokens" (FR-022). It is not accepted for UI sessions, because the client never creates sessions.
- **Alternatives considered**: extending `APIKey` with a prefix branch: it mixes stateless and stateful flows, and the
  last-used hook does not apply. Reusing `ext_jwt`: it has different trust semantics (access-policy tokens) and is
  configured for remote signing keys.

## R-08 Policy evaluation, matching and role mapping

- **Conditions** (FR-005): operators `equals` (string equality of the string form), `glob` (`*` and `?` wildcards, where `*` also matches `/`;
  implemented with `github.com/gobwas/glob` v0.2.3, already a direct dependency, compiled without separators) and `in` (set membership; for list claims, any element). A missing claim gives the result
  `(missing)`. Non-string claims are stringified: numbers without exponent, booleans as `true`/`false`, objects as
  compact JSON.
- **Specificity** (FR-016): sort by `len(conditions)` descending, then by `updated` descending. If the candidates span
  more than one SA and no `service_account` was given, the exchange is ambiguous (SD-7). Policies on a single SA:
  most specific wins.
- **Shared-issuer pinning** (FR-006, SD-1): the issuer string is normalised (lowercase scheme and host, no trailing
  slash) and compared against a built-in table:
  `https://token.actions.githubusercontent.com` → pin claims {`repository`, `repository_id`, `repository_owner`,
  `repository_owner_id`, `sub`} and `https://gitlab.com` → {`project_path`, `project_id`, `namespace_path`,
  `namespace_id`, `sub`}. A pin is valid when it is `equals` or `in` on one of these claims, or a `glob` whose pattern has
  a non-empty literal prefix up to the first `/` (for `sub`: up to and including `repo:<owner>/` or
  `project_path:<group>/`) and no wildcard before that. Saving without a pin returns `400 workload-identity.unpinned-shared-issuer`.
- **Role mapping** (FR-007): evaluated with `util.SearchJSONForStringAttr` (jmespath-community), the same function JWT
  sign-in uses for `role_attribute_path`. The result is case-insensitive among `Viewer|Editor|Admin`. Anything else,
  including `GrafanaAdmin` and `None`, falls back to the SA role.
- **Save-time escalation check** (FR-009, SD-3): parse the expression to an AST (`jmespath.Parse`) and walk it:
  1. Any string or JSON literal that names a role above the SA role → reject (`workload-identity.role-mapping-exceeds-sa-role`).
  2. If the SA role is below Admin and the AST contains a node that can return a claim value directly (a field,
     projection or function result outside a comparison/condition operand), reject with a hint to use literal roles.
     This conservative rule stops `claims.role`-style mappings from escalating.
  3. Runtime cap (FR-008) stays the backstop if the SA role is lowered later.
- **Role ordering**: `None < Viewer < Editor < Admin` via `org.RoleType.Includes`. An SA with role `None` only issues
  `None`.

## R-09 Revocation within 60 s without per-request DB reads (FR-024, FR-025, SD-4)

- **Decision**: An in-memory `Snapshot` refreshed by a background loop every `snapshot_refresh_interval` (default 15s,
  max 30s; enforced at config load). It holds:
  - every **enabled** policy (UID, org, SA ID, issuer, audience, conditions, mapping, max lifetime, pasted JWKS,
    updated) in orgs where the switch is on, joined to its SA (`user` row with `is_service_account`, `is_disabled`
    false) and the SA's current `org_user.role`;
  - the set of orgs with the switch off (from `kv_store`).
  - It is loaded with one SQL query plus one `kv_store` `GetAll(AllOrganizations, "workload-identity")`.
- **Token check**: a token is accepted only if `(org, sa, policyUID)` is present in the snapshot. Deleted or disabled
  policies, deleted or disabled SAs and orgs with the switch off simply disappear from the snapshot. Disabled orgs are
  filtered out of the indexed set. The effective role is `min(token.role, current SA role)`.
- **Freshness bound**: if the last successful refresh is older than `2 × interval` (≤ 60s), the client **fails closed**
  (`401 workload-identity.state-stale`) and logs an error. Exchanges also use the snapshot for candidate selection
  (FR-014), so a refresh failure cannot widen access.
- **Local fast path**: writes on this instance (policy CRUD, org switch, SA delete/disable/role change via the existing
  SA manager) call `snapshot.Invalidate()`, which triggers an immediate async refresh. Other instances converge within
  the interval.
- **Cleanup on SA deletion**: the SA manager's delete path removes the SA's policies and history in the same
  transaction (`DeleteServiceAccount` → `workloadidentity.Store.DeleteBySA`), so rows are not orphaned.
- **Alternatives considered**: per-request DB check (violates G6); a remote-cache revocation list (adds a network hop per
  request, and needs writers for every revocation event); a short fixed token TTL (the spec allows up to 12h).

## R-10 Rate limiting (FR-019)

- **Decision**: In-process token buckets with `golang.org/x/time/rate`, following
  `pkg/registry/apis/provisioning/webhooks/ratelimit.go` (map plus periodic sweep of idle buckets):
  1. **Per client IP** before any parsing (default 60/min, burst 20; `exchange_rate_limit_per_ip`). The IP comes from
     `web.RemoteAddr` (respects the existing trusted-proxy handling).
  2. **Per issuer + subject** (default 600/min; `exchange_rate_limit_per_subject`), applied **after signature
     verification**. If it were keyed on unverified claims, anyone could forge tokens with a victim's `iss`/`sub` to
     exhaust the victim's bucket.
  - Exceeding either limit returns `429` with `error=slow_down` (RFC 8628-style; OAuth has no standard 429 code) and a
    `Retry-After` header. A history row is written only when limit 2 trips (the SA is known by then).
  - Limits are per instance. In HA setups the effective limit is N × the limit. This is documented in the
    configuration contract and is acceptable for abuse protection.
- **Alternatives considered**: DB-backed counters like `loginattempt`: a DB write per attempt on an unauthenticated
  endpoint is itself a DoS vector. Remote cache counters: unnecessary for this precision.

## R-11 Error disclosure (FR-018, SD-2)

- **Decision**: The exchange builds an internal `[]PolicyResult` but renders it through a `Disclosure` function with
  three modes:
  - `verification` (format, signature, exp/nbf, alg): a single check name only. An unknown issuer is rendered with the
    `generic` text, so callers cannot learn which issuers the instance trusts;
  - `detailed`: only when `service_account` was given **and** the token verified against an issuer that equals one of
    that SA's enabled policies' issuers. Lists only that SA's policies with that issuer;
  - `generic`: no `service_account` given. States the token's `iss`, `aud` and `sub` and suggests passing `service_account`.
  - If `service_account` names an SA that does not exist, is disabled, is in a disabled org, or has no policy with this
    issuer, the response is the same generic "no trust policy matched" text, so callers cannot probe whether the SA exists.
  - Ambiguous (SD-7) has its own fixed text, also without names.
- Tests assert byte-for-byte that two orgs with different configurations produce identical generic responses (SC-006).

## R-12 History (FR-028, FR-029)

- **Decision**: Write a row to `workload_exchange` after candidate selection whenever at least one SA is known
  (detailed-mode failures, successes, subject rate-limit trips, ambiguous: one row per candidate SA). Store claims as
  JSON, capped at 16 KiB (oversized string values are truncated with a `…(truncated)` marker), never the raw token.
  Pruning: a background job every 10 minutes (`serverlock.LockAndExecute`, the pattern from
  `loginattemptimpl`) deletes rows beyond the newest `history_max_entries` (default 500) per SA.
- **"Last used"** (Assumption, open question 2): computed when listing policies from
  `MAX(created) WHERE outcome='success' GROUP BY policy_uid`, using index `(org_id, service_account_id, created)`.
- **Check policy** (FR-030) runs the same evaluator in `dryRun` mode. It skips rate limit 2, skips token minting and
  does not write a success row.

## R-13 Authorization for policy management (FR-011, FR-012)

- **Finding**: SA resource permissions have only **Edit** (`serviceaccounts:read`, `serviceaccounts:write`) and **Admin**
  (adds `serviceaccounts:delete` and `serviceaccounts.permissions:read/write`) levels
  (`pkg/services/accesscontrol/ossaccesscontrol/service_account.go:23-27`). There is no "View" level. The spec's "View"
  therefore means "holds `serviceaccounts:read` on the SA".
- **Decision**: No new RBAC actions:
  - Read (list policies, get policy, list history): `serviceaccounts:read` on `serviceaccounts:id:<id>`.
  - Manage (create, update, enable/disable, delete, check policy, check issuer): `serviceaccounts:write` **and**
    `serviceaccounts.permissions:write` on the same scope. Only the Admin set and org admins (fixed
    `serviceaccounts:writer`) have both, which matches the spec ("Admin on that service account, and org admins").
  - Org switch: `GET` needs `orgs:read`, `PUT` needs `orgs:write` (current org scope). Org admins have both by default.
- **Rationale**: FR-011 says the permission must come with the existing sets, with no extra setup. Reusing actions means
  the existing fixed and managed roles cover it. FR-012 holds because every write needs at least `serviceaccounts:write`
  (enough to mint a `glsa_` token carrying the SA's full role), and the role cap means a workload never exceeds that.
- **Alternatives considered**: new actions `serviceaccounts.trustpolicies:*`: they would need fixed-role and managed
  permission-set changes plus a data migration for existing managed roles (FR-011 forbids extra setup). Allowing Edit
  holders: this goes beyond the spec, which names Admin.

## R-14 Configuration and feature gating (FR-032)

- **Decision**: Feature toggle `workloadIdentity` (spec-mandated name, kept for continuity with the PRD, even though
  `registry.go` now recommends `component.featureName`). Stage `FeatureStageExperimental`, Owner `identityAccessTeam`,
  `Generate{LegacyGo: true, LegacyFrontend: true}`, and `Expression: "false"`. A new ini section `[workload_identity]` in
  `conf/defaults.ini` and `conf/sample.ini`, parsed in `pkg/setting/setting_workload_identity.go` (see
  [contracts/configuration.md](./contracts/configuration.md)). The feature is active only when toggle **and**
  `[workload_identity] enabled = true`. When it is inactive, the routes return 404 and the authn client's `Test` returns false.
- **Open question**: the toggle name does not follow the `component.featureName` convention. Reviewers may ask for
  `iam.workloadIdentity`. The plan keeps the spec's name. Renaming is a one-line change before release.

## R-15 Request-log attribution (FR-026) and audit (FR-034)

- **Finding**: `pkg/middleware/loggermw/logger.go:prepareLogParams` has a fixed field list. The only per-request hook is
  `pkg/middleware/requestmeta`. OSS has no general audit interface.
- **Decision**:
  - Add an optional `ExtraLogFields []any` slice to `requestmeta.RequestMetaData`, with a setter
    `requestmeta.AddLogFields(ctx, kv...)`. `prepareLogParams` appends these fields. The workload client sets
    `wi_policy`, `wi_jti`, `wi_sub`, and when present `wi_repository`, `wi_ref`, `wi_run_id`, `wi_project_path`,
    `wi_pipeline_id`. Values are length-capped at 256 chars. These are log fields, not metric labels, so cardinality
    does not matter.
  - Dedicated logger `log.New("workload-identity.exchange")` with one line per exchange (outcome, reason code, SA,
    policy, jti; never the token).
  - Audit: a `workloadidentity.Auditor` interface with OSS no-op `ProvideNoopAuditor`, bound in OSS wire sets and
    overridable in enterprise wire sets. It is called on successful exchanges and policy create/update/delete and org
    switch changes.

## R-16 Metrics (FR-033)

- **Decision**: Register in `pkg/services/workloadidentity/metrics.go` with `promauto.With(reg)`, namespace `grafana`,
  subsystem `workload_identity`, following `contribute/backend/instrumentation.md`:
  - `grafana_workload_identity_exchanges_total{issuer_kind, outcome}`. `issuer_kind` ∈
    {github_actions, gitlab_com, gitlab_self_managed, kubernetes, generic_oidc, unknown}. `outcome` ∈ {success,
    invalid_request, verification_failed, no_match, ambiguous, rate_limited, internal_error}.
  - `grafana_workload_identity_exchange_duration_seconds{issuer_kind, outcome}` (histogram, default buckets).
  - `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind, reason}` (reason = the R-05 enum).
  - `grafana_workload_identity_tokens_issued_total{role}` (None, Viewer, Editor, Admin).
  - `grafana_workload_identity_snapshot_age_seconds` (gauge), for alerting on stale revocation state.
  - All label values come from closed enums (bounded cardinality, no URLs, subjects or orgs).

## R-17 Frontend

- **Finding**: Service-account pages are Redux-thunk based (`state/actionsServiceAccountPage.ts`, `getBackendSrv()`),
  and the detail page is `ServiceAccountPage.tsx` without tabs.
- **Decision**: Add a tab bar (`TabsBar`/`Tab` from `@grafana/ui`) to `ServiceAccountPage.tsx` with **Tokens** (existing
  content), **Trust policies** and **Exchanges**, shown only when `config.featureToggles.workloadIdentity` is on. New
  code under `public/app/features/serviceaccounts/workloadIdentity/` uses **RTK Query** (`createApi` with
  `backendSrvBaseQuery`), as AGENTS.md recommends for new data fetching. Existing thunks are not refactored. Presets
  live in a frontend constant file. Shared-issuer pinning is still enforced server-side (it is based on the issuer, not
  the preset). The Check issuer and Check policy dialogs are modals. Strings go through `t()`/`Trans` and are extracted
  with `make i18n-extract`. E2E selectors are added through `@grafana/e2e-selectors`.
- **Delivery**: AGENTS.md requires separate PRs for backend and frontend. The backend ships first, behind the toggle.

## R-18 Testing approach

- Go unit tests with fakes per component: the condition evaluator, the pin validator, the role-mapping analyser,
  disclosure rendering, the SSRF dialer (with `httptest` servers on loopback, allowed through an explicit allow-list
  entry in tests), the issuer cache (refresh floor, using `testing/synctest` instead of sleeps, as AGENTS.md requires),
  the minter/verifier round trip and the snapshot.
- `TestIntegration*` store tests for the two tables (they run on the SQL matrix).
- API-level tests in `pkg/tests/api/workloadidentity/` using `testinfra`, with an in-test OIDC issuer (an `httptest`
  server serving discovery and JWKS, signing with a generated RSA/EC key) and an explicit
  `issuer_allowed_hosts = 127.0.0.1`.
- Frontend: RTL tests for the policy form (preset filling, the unpinned warning and the save error rendering) and the
  history table, following the `frontend-testing-strategy` skill.
