# Research: Workload Identity for Service Accounts

**Feature**: `001-workload-identity-federation` | **Date**: 2026-12-12

No stakeholder was available; every open point below was resolved by an informed decision recorded here. The Technical Context in [plan.md](./plan.md) has no remaining `NEEDS CLARIFICATION` items.

---

## R-0: Constitution gates

- **Decision**: Treat `AGENTS.md` (via `CLAUDE.md`) and `contribute/backend/*` as the constitution, because `.specify/memory/constitution.md` is an unfilled template.
- **Rationale**: Those files are the binding rules agents must follow in this repository; using them gives meaningful gates.
- **Alternatives considered**: Skipping the gate (would violate the plan workflow); writing a constitution (out of scope — that is `/speckit-constitution`).

## R-1: Where the backend code lives

- **Decision**: New package `pkg/services/serviceaccounts/workloadidentity/` with sub-packages `policy`, `issuer`, `exchange`, `token`, `revocation`, `database`, `history`, `api`.
- **Rationale**: Trust policies are owned by service accounts, are authorized with service-account scopes, and are deleted with them. The existing `serviceaccounts` domain already has `api/`, `database/`, `manager/` siblings, so the layout matches.
- **Alternatives considered**: `pkg/services/authn/workloadidentity` (authn is the client chain, not a domain with storage); top-level `pkg/services/workloadidentity` (separates it from the SA lifecycle it depends on).

## R-2: API style — legacy REST vs. app-platform (Kubernetes-style) resource

- **Decision**: Legacy REST routes under `/api/serviceaccounts/:serviceAccountId/workload-identity/...`, registered from `ServiceAccountsAPI.RegisterAPIEndpoints`, using `accesscontrol.Middleware` and `MiddlewareServiceAccountUIDResolver`. The exchange is `POST /api/workload-identity/token`. Org switch: `GET/PUT /api/org/workload-identity`.
- **Rationale**: Service accounts and their tokens are served by the legacy API today; history and checks are RPC-like rather than resources; this avoids touching `pkg/storage/unified/` and its two-way compatibility rules for a preview feature.
- **Alternatives considered**: An `iam.grafana.app` `TrustPolicy` kind (good long-term fit for GitOps/Terraform; can be added at GA on top of the same store and validator); a separate `/api/workload-identity/policies?serviceAccount=` collection (breaks scope-based authorization by SA).

## R-3: Authorization (FR-033) without new setup

- **Decision**: Reuse existing actions instead of adding new ones:
  - Read (list policies, view history, view one exchange): `serviceaccounts:read` on `serviceaccounts:id:<id>`.
  - Manage (create/update/delete/enable/disable policies, Check issuer, Check policy): `EvalAll(serviceaccounts:write, serviceaccounts.permissions:write)` on `serviceaccounts:id:<id>`.
  - Org switch: `orgs:write` (current org) for writes; `orgs:read` for reads.
- **Rationale**: SA managed permissions have only **Edit** (`read`, `write`) and **Admin** (adds `delete`, `permissions:read/write`) levels. Requiring `permissions:write` restricts management to SA *Admin* holders and org admins (via `fixed:serviceaccounts:writer`), which is what the spec asks for, and works for all existing grants with no data migration, no change to the Zanzana/RBAC action-set mapper (`pkg/services/authz/rbac/mapper.go`) and no change to `ServiceAccountAdminActions`. A trust policy decides who may act as the SA, which is the same trust level as managing its permissions. Edit holders and org admins get read access through `serviceaccounts:read`.
- **Alternatives considered**: New `serviceaccounts.workloadidentity:read/write` actions (cleaner custom roles, but requires a code migration modelled on `service_account_action_set_migration.go`, updating fixed roles and the authz mapper; deferred to GA if custom-role granularity is requested); gating on `serviceaccounts:write` alone (would let Edit-level holders manage policies, which the spec does not allow).

## R-4: Exchange protocol

- **Decision**: RFC 8693 over `application/x-www-form-urlencoded` `POST /api/workload-identity/token` with `grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token`, `subject_token_type=urn:ietf:params:oauth:token-type:id_token` (also accept `…:jwt`), optional `service_account` (SA UID), optional `requested_lifetime` (seconds, Grafana extension). Success returns `access_token`, `issued_token_type=urn:ietf:params:oauth:token-type:access_token`, `token_type=Bearer`, `expires_in`, plus `service_account_uid`, `role`. Errors are RFC 6749 §5.2 JSON (`error`, `error_description`) plus `exchange_id`. The route is anonymous: it is registered without `reqSignedIn`, and the authn chain does not run on the subject token because it is in the body, not the `Authorization` header. If the toggle or setting is off, the route is not registered (404).
- **Rationale**: Standard grant that existing OAuth/STS client libraries, `google-github-actions/auth`-style actions and Terraform/Alloy clients already understand (FR-041).
- **Alternatives considered**: A custom JSON endpoint (non-standard for client authors); reusing the plugin local token exchange in `pkg/plugins/backendplugin/v3` (different trust model, internal only).

## R-5: Verifying external identity tokens

- **Decision**: Parse with `go-jose/v4` `jwt.ParseSigned` restricted to asymmetric algorithms (`RS256/384/512`, `PS256/384/512`, `ES256/384/512`, `EdDSA`) intersected with the algorithms the issuer's JWKS keys declare; reject `none`/HMAC up front. Validate `exp` (required), `nbf`, `iat` with 60 s leeway. Size check (≤ 16 KB, 3 dot-separated segments) before any parsing. Read the unverified `iss` only to choose the issuer cache entry, and only if the normalized issuer has at least one enabled policy in the revocation snapshot (no outbound call otherwise).
- **Rationale**: `pkg/services/auth/jwt.AuthService` is bound to the single `[auth.jwt]` key set and the remote cache, so it cannot serve many dynamic issuers; `authlib` verifiers are for Grafana-issued tokens. `go-jose/v4` is already a direct dependency used by both.
- **Alternatives considered**: `coreos/go-oidc` (a new dependency, and its built-in fetch would bypass our outbound guard); generalizing `auth/jwt.AuthService` (high blast radius on JWT sign-in).

## R-6: Outbound fetching and SSRF protection (FR-022, FR-034)

- **Decision**: Build the issuer client from `httpclient.Provider` (standard tracing, user agent, metrics middleware) with a custom `net.Dialer.Control` that checks the **resolved** IP of every connection (initial, redirect, `jwks_uri`) against operator rules: link-local (`169.254.0.0/16`, `fe80::/10`) and known metadata addresses (`169.254.169.254`, `fd00:ec2::254`, `100.100.100.200`) always denied by default; loopback, RFC 1918/ULA and `*.svc`/`*.cluster.local` hosts denied unless permitted by `allowed_hosts`/`allowed_cidrs`; `denied_hosts`/`denied_cidrs` always win. HTTPS required except for hosts/CIDRs listed in `allow_insecure_hosts`. At most 3 redirects. Response bodies limited to 256 KB (discovery) / 512 KB (JWKS) with 10 s total timeout. Errors are mapped to categories (`dns_error`, `connection_refused`, `tls_error`, `timeout`, `http_status`, `invalid_document`, `destination_blocked`) with the status code; bodies and headers are never returned to callers.
- **Rationale**: Checking at dial time defeats DNS rebinding and covers redirects and discovery-advertised key URLs uniformly; the existing `RedirectLimitMiddleware`/`DataProxyWhiteList` only validate URL strings.
- **Alternatives considered**: URL-string validation only (bypassable via DNS); reusing the data source proxy allowlist (different trust domain and semantics).

## R-7: Issuer key cache (FR-023)

- **Decision**: Process-local map keyed by normalized issuer URL (or by policy ID for pasted Kubernetes key sets) holding discovery metadata, JWKS and fetch time; TTL `key_cache_ttl` (15 m default). Unknown `kid` triggers a `singleflight` refresh, at most once per 30 s per issuer. If refresh fails while cached keys are within TTL, keep using them; when expired and refresh fails → `issuer_keys_unavailable`. Entries for issuers with no enabled policy are evicted on snapshot refresh.
- **Rationale**: Exchanges are latency-sensitive (SC-005) and keys are public; the remote cache would add DB reads in default installs and its value is small.
- **Alternatives considered**: `remotecache` sharing across replicas (each replica fetching every 15 m is negligible load).

## R-8: Workload token format and signing

- **Decision**: `glwi_` + compact JWS signed with ES256 using `signingkeys.Service.GetOrCreatePrivateKey(ctx, "workload-identity", ES256)` (month-scoped key IDs, shared across replicas through the DB). Header `typ: "glwi+jwt"`. Claims in [contracts/workload-token.md](./contracts/workload-token.md). Verification uses an in-process copy of `signingkeys.GetJWKS` refreshed by the revocation-snapshot loop and on unknown `kid` (singleflight, ≤ 1/s); this avoids the per-request remote-cache read in `GetJWKS`.
- **Rationale**: Self-contained tokens avoid per-request DB reads (FR-029); the prefix is matchable by secret scanners (FR-021) and lets the authn chain route without parsing. Another instance has a different DB key set, so its tokens fail verification.
- **Alternatives considered**: Opaque random tokens stored hashed like `glsa_` (needs a DB lookup per request — violates G6/FR-029); reusing the ID-token signer (`auth/idimpl`) (different audience/semantics; must not be accepted as bearer).

## R-9: Revocation within 60 s without per-request DB reads (FR-016, FR-030)

- **Decision**: Two complementary mechanisms:
  1. **Service-account state** (disabled/deleted, role lowered): the workload authn client sets `ClientParams{FetchSyncedUser: true, SyncPermissions: true}` exactly like the API-key client, so the existing `FetchSyncedUserHook`/`EnableUserHook` load the SA as they do for `glsa_` tokens (same DB cost, satisfying FR-029's "compared to today's SA tokens"). A new post-auth hook at priority **105** (after `FetchSyncedUserHook` 100, before `SyncCloudRoles` 110 / `SyncPermissionsHook` 120) rejects disabled or missing SAs and sets the identity's org role to `min(token role, SA's current role)`. Effect is immediate.
  2. **Policy and org/instance switches**: a per-replica `revocation.Snapshot` refreshed every `revocation_refresh_interval` (default 15 s, validated ≤ 45 s, jittered) with one query over `workload_identity_policy` (id, org_id, sa_id, enabled, issuer) and `workload_identity_org_setting`. A token is rejected if its policy ID is absent/disabled, its org is switched off, or the instance setting/toggle is off. Writes on the local replica update the snapshot immediately. A token whose policy ID is unknown and whose `iat` is newer than the snapshot triggers a singleflight refresh (≤ 1/s per replica) so freshly created policies on another replica do not cause false rejections.
- **Rationale**: Bounded propagation (≤ interval + request time < 60 s) on every replica with a constant number of queries per replica, independent of traffic. No new infrastructure (no Redis pub/sub requirement for self-managed HA).
- **Alternatives considered**: Per-request DB check (violates FR-029); remote cache revocation list (a DB read per request with the default database remote cache); live pub/sub (not available in all deployments; still needs a periodic fallback).

## R-10: Org-level switch storage (FR-002)

- **Decision**: Table `workload_identity_org_setting(org_id PK, enabled, updated, updated_by)`; missing row = enabled (when the instance has the feature on). Deleted with the org via the existing org-deletion cleanup list.
- **Rationale**: Must be loadable in the same snapshot query; explicit table is simpler to join and migrate than `kv_store` JSON.
- **Alternatives considered**: `kv_store` namespace (extra parsing, no FK cleanup pattern); org preferences JSON (preference semantics, mutable by `orgs.preferences:write`, which is weaker than `orgs:write`).

## R-11: Database migrations

- **Decision**: New `workload_identity_mig.go` registered in `migrations.go` creating three tables with indexes in [data-model.md](./data-model.md). The migration-ID golden file (`pkg/services/sqlstore/migrations/testdata/migration_ids.txt`) **must be regenerated by a human** (`go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`); implementation tasks must stop and ask rather than regenerate it.
- **Rationale**: Mandated by the comment in `migration_ids_golden_test.go`.
- **Alternatives considered**: None — required by repository rules.

## R-12: Role mapping (FR-012–FR-017)

- **Decision**: Compile-check expressions at save time with the JMESPath engine used by `util.SearchJSONForStringAttr`; at exchange time evaluate against the verified claims. Empty result → SA role. Result not exactly `Viewer|Editor|Admin` (case-sensitive after trim) or evaluation error → `invalid_role_mapping`. Result > SA role → `mapped_role_exceeds_sa_role`. Save-time warning: extract string literals from the expression; if any is a role above the SA's current role, return a non-blocking `warnings[]` entry.
- **Rationale**: Same syntax users know from `[auth.jwt] role_attribute_path`; no fallback-to-higher-role path.
- **Alternatives considered**: CEL (new dependency, different syntax from JWT sign-in).

## R-13: Metrics (FR-040)

- **Decision**: Namespace `grafana`, subsystem `workload_identity`:
  - `grafana_workload_identity_exchanges_total{issuer_kind, outcome, reason}` (counter; `reason` from the fixed category enum)
  - `grafana_workload_identity_exchange_duration_seconds{issuer_kind, outcome}` (histogram)
  - `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind, category}` (counter)
  - `grafana_workload_identity_tokens_issued_total{role}` (counter)
  Registered once via `promauto.With(registerer)` in the service constructor; for unattributed tokens `issuer_kind="unknown"`.
- **Rationale**: All labels are small fixed enums; no URLs, subjects or org IDs (instrumentation.md).
- **Alternatives considered**: Per-issuer labels (unbounded cardinality).

## R-14: Testing approach

- **Decision**: Unit tests for validator, matcher, glob, role mapping, describe (leak tests asserting no policy/SA/org data in `error_description`), outbound guard (fake resolver); `testing/synctest` for key cache TTL/throttle, rate limiter, snapshot refresh and token expiry; `TestIntegration*` store tests on the SQL matrix; API tests in `pkg/tests/api/workloadidentity` using an `httptest.NewTLSServer` fake issuer (discovery + JWKS + RSA/EC key minting) with its CIDR permitted via config. Frontend: RTL tests for editor validation/preview/warnings and tabs, using MSW.
- **Rationale**: AGENTS.md test rules; synctest makes 60 s / 15 m behaviour deterministic.
- **Alternatives considered**: Real GitHub/GitLab tokens in CI (non-hermetic).

## R-15: Rate limiting (FR-024, FR-034)

- **Decision**: In-process `golang.org/x/time/rate` limiters in a bounded LRU (max 100k keys, idle eviction): post-verification key `sha256(iss|sub)` at `exchange_rate_limit`/min; pre-verification key client IP (from `web.RemoteAddr` honouring the existing proxy settings) at 60/min applied **only to failed** unverified attempts; Check issuer 10/min per user. Responses `429` + `Retry-After`. Limits are per replica (documented).
- **Rationale**: No shared rate-limit infrastructure exists in OSS; per-replica limits still bound abuse.
- **Alternatives considered**: Remote-cache counters (DB writes per exchange in default setups).

## R-16: History, attribution and logging (FR-031, FR-036–FR-039)

- **Decision**: One `workload_identity_exchange` row per attempt attributable to an SA (named SA, or ≥1 candidate policy whose issuer matched). Store JSON header and claims (claims capped at 8 KB, large values truncated), never raw tokens. Successful exchanges and policy CRUD are logged under logger `workload-identity` and emitted to the audit log hook where present (Enterprise). Pruning job every 10 m under `serverlock` keeps newest `history_size` per SA. Request attribution: the authn client puts `workload.policy_id`, `iss`, `sub`, `repository|project_path`, `ref`, `run_id|pipeline_id` into the identity's `AuthenticatedBy=workload_identity` plus request-log context fields.
- **Rationale**: Matches spec decisions; avoids replayable credentials at rest.
- **Alternatives considered**: Storing hashed tokens (no diagnostic value).

## R-17: Matching semantics details

- **Decision**: Issuer normalization: lowercase scheme/host, strip default port and a single trailing `/`. Audience match: exact string equality after the same trailing-slash normalization for URL-shaped values. Claim stringification: string as-is, numbers via `strconv.FormatFloat(v,'f',-1,64)` (so `123` not `1.23e2`), booleans `true|false`; arrays/objects → type mismatch for `equals`/`glob`; for `in`, an array claim never matches. Specificity: number of conditions, ties → latest `updated`. Ambiguity: > 1 distinct SA among matches. FR-007 check: at least one `equals`/`in` condition, or `glob` whose value has a literal prefix up to the first `/` with no wildcard, on the issuer kind's scoping claims.
- **Rationale**: Deterministic, explainable to users in the preview.
- **Alternatives considered**: Case-insensitive comparisons (GitHub claim values are case-sensitive).

## R-18: Frontend approach

- **Decision**: New tabs on the existing `ServiceAccountPage` gated by `config.featureToggles.workloadIdentity` and backend `GET /api/org/workload-identity` availability; RTK Query `createApi` with `createBaseQuery({ baseURL: '/api' })`; `@grafana/ui` forms; strings via `@grafana/i18n` `t()/Trans`; org switch on the org settings page for org admins.
- **Rationale**: AGENTS.md (RTK Query, function components, `useStyles2`); the existing SA page uses legacy Redux but new code should not extend it.
- **Alternatives considered**: Extending `state/actions.ts` (old Redux pattern).
