# Phase 0 Research: Workload Identity

No `NEEDS CLARIFICATION` remained in the spec; the items below record design decisions, grounded in the existing code.

## R1. Format of the issued token
- **Decision**: `glwi_` + compact JWT (ES256 or the instance's existing alg) signed through `signingkeys.Service.GetOrCreatePrivateKey`; verified in-process with `GetJWKS`. Claims: `iss`=root URL, `sub`=`service-account:<uid>`, `org`, `sa`, `role`, `pol`, `jti`, `iat`, `exp`, plus attribution claims (repository, ref, run, project_path, pipeline, subject).
- **Rationale**: Stateless verification meets FR-019/SC-005 (no per-request DB read). The `glwi_` prefix lets the authn client `Test()` cheaply and lets secret scanners recognise it. Reuses the existing signing key service.
- **Alternatives**: Opaque random tokens stored in `api_key` (rejected: DB read per request and pollutes token list, violating FR-019/FR-022); reusing the ext-JWT client (rejected: different trust model, `X-Access-Token` header, namespace semantics).

## R2. Revocation without per-request DB reads
- **Decision**: An in-memory snapshot refreshed every 30 s (bound < 60 s) from the DB holding: disabled/deleted policy IDs, disabled/deleted SA IDs, orgs with the feature off, and current SA roles (for the cap). Token verification checks `pol`, `sa`, `org` against the snapshot. Instance-wide toggle is checked live from feature toggles. Local writes also update the snapshot immediately on the same node. Snapshot loads use one query per table for the whole instance, not per request.
- **Rationale**: Meets FR-021 / SC-004 in HA setups where other nodes only learn via polling. Fails closed: if the last successful refresh is older than 60 s, tokens are rejected.
- **Alternatives**: Per-request lookup with short cache (rejected: DB load scales with traffic); pub/sub invalidation via remotecache (rejected as sole mechanism: not guaranteed delivery).

## R3. Issuer key discovery and SSRF protection
- **Decision**: New `issuerkeys` package using the `httpclient` provider (instance outbound settings). Discovery at `<issuer>/.well-known/openid-configuration`; built-in JWKS URLs for GitHub (`https://token.actions.githubusercontent.com`) and GitLab.com. Reject non-HTTPS issuers (except with operator private-network allowance), resolve host and reject loopback/link-local/private/metadata ranges at dial time (custom `DialContext` control to defeat DNS rebinding) unless `[workload_identity] allow_private_issuers = true`; `jwks_uri` host must equal issuer host unless `allow_cross_host_jwks = true`. Response size capped (1 MiB), timeout 5 s, no redirects off-host. Cache 15 min per issuer (`singleflight`); unknown `kid` forces at most one refresh per 30 s per issuer. Check issuer returns parsed discovery document and JWKS on success; on failure only status and a 200-char excerpt.
- **Rationale**: FR-020. `pkg/services/auth/jwt/key_sets.go` has an HTTP key set but with remotecache and fixed config, so it is not reusable for dynamic per-policy issuers; its patterns (HTTPS check, size limits) are followed.
- **Alternatives**: `authlib` key retriever (rejected: single static URL); always allowing private IPs (rejected: SSRF).
- Issuers with no enabled policy are never contacted: the unverified `iss` is looked up in the policy table (indexed) before any fetch.

## R4. Matching, specificity and ambiguity
- **Decision**: Decode the token unverified only to read `iss`, `kid`, `alg`. Load enabled policies for that issuer (optionally limited to the named SA UID). Verify signature once per issuer keyset, then evaluate each policy: audience contains policy audience, all conditions hold. Per SA choose the most conditions, ties by latest `updated`. If matches span more than one SA and none was named, fail ambiguous (FR-012).
- **Rationale**: Straight from FR-011/012. Algorithms allowed: RS256/ES256/PS256 families only (reject `none`/HS*).

## R5. Role mapping and cap
- **Decision**: Evaluate with `util.SearchJSONForStringAttr(path, claims)` (same as JWT login). Normalise via `org.RoleType.IsValid`. If mapping present and result empty/invalid, deny (fail closed). Cap = min(mapped, SA's current org role); the cap is re-applied at verification time using the snapshot's SA role (role reduction propagates within 60 s).
- **Alternatives**: Fall back to SA role on empty (rejected per spec assumption).

## R6. Failure messages and tenant isolation
- **Decision**: Two renderers. Named SA: per-policy diagnostic (policy, SA, org id/name, per-condition expected/actual). Unnamed: category only ("audience mismatch", "condition mismatch") plus advice to name the SA. Signature/expiry/unknown issuer messages are generic and shared. Response is always 400 `invalid_grant`. Per-condition results come from the same evaluator as Check policy.
- **Rationale**: FR-015/023, SC-008. A table-driven test asserts no leakage of policy/SA/org names in the unnamed path.

## R7. Rate limiting
- **Decision**: In-process token buckets (`golang.org/x/time/rate`) keyed on `issuer+sub` (verified tokens, default 600/min) and, for signature-failing attempts, keyed on client IP (via the existing request client-IP helper) with a separate lower limit. Key-refresh throttle is per issuer, independent of the caller. Unverified subjects never create bucket entries (bounded LRU).
- **Rationale**: FR-016 and the flooding edge case. Per-node limits are acceptable; documented.

## R8. History storage
- **Decision**: Table `workload_identity_exchange` with indexes on `(service_account_id, created)` and `token_expires`. Insert on each attributed exchange (success or failure after signature verified and an SA attributed; unattributed and bad-signature attempts only logged/counted). Background job every 5 min prunes beyond 500 per SA (delete where id < Nth newest) and nulls `presented_token` where `token_exp < now`. Presented token is encrypted with the `secrets` service at rest.
- **Rationale**: FR-024/025. Flooding cannot evict history because only verified, attributed exchanges are stored.
- **Alternatives**: Reuse `auth_token`/audit tables (rejected: different retention and access rules); KV store (rejected: no queryable pruning).

## R9. Authn integration and org isolation
- **Decision**: `clients.WorkloadIdentity` implements `authn.Client` + `ContextAwareClient`: `Test` on `glwi_` bearer (Authorization Bearer or basic password like API keys), priority just below API key. Identity: `Type=ServiceAccount`, `OrgID` from token, `OrgRoles={org: role}`, `AuthenticatedBy="workloadidentity"`, `SyncPermissions` true, plus attribution claims in `Identity.Claims`/log context. In `authnimpl/service.go`, when the authenticating client is workload identity, `orgIDFromHeader` is ignored (FR-018: ignored rather than rejected, never acts elsewhere); implement via an identity flag checked after authentication so org switching is not attempted.
- **Rationale**: Reuses the service-account permission sync so access control, audit and usage accounting match tokens (FR-017). Routes accepting SA tokens already pass through the authn middleware.
- Open point to verify during implementation: that every code path performing org switching (`ClientParams`/`orgIDFromHeader`) is covered; a regression test asserts it.

## R10. Access control
- **Decision**: New actions `serviceaccounts.workloadidentity:read` (list policies/history, scope `serviceaccounts:id:*`) and `serviceaccounts.workloadidentity:write` (create/update/delete/check, plus view presented tokens). Added to `fixed:serviceaccounts:reader` (read) and `fixed:serviceaccounts:writer` (write) in `manager/roles.go`, and into the SA permission-level action sets (View → read, Admin → write) so the "Admin on a service account" user can manage policies while being an org Editor. Registered in the same role registration path as existing SA actions.
- **Alternatives**: Reuse `serviceaccounts:write` (rejected: Edit on SA would then be enough to create trust; spec requires Admin on SA or org admin).

## R11. Org-level switch and settings
- **Decision**: Table `workload_identity_org_setting(org_id, enabled)` (default enabled when missing); toggle in the service accounts settings page. Instance settings in `[workload_identity]`: `max_token_lifetime` (12h), `key_cache_ttl` (15m), `rate_limit_per_minute` (600), `history_size` (500), `allow_private_issuers`, `allow_cross_host_jwks`.

## R12. Observability
- **Decision**: Metrics registered on `prometheus.Registerer` per `contribute/backend/instrumentation.md`: `grafana_workload_identity_exchanges_total{issuer_kind,outcome}`, `..._tokens_issued_total{role}`, `..._issuer_fetch_errors_total{issuer_kind}`, `..._exchange_duration_seconds`. Issuer kind (github, gitlab, kubernetes, generic) is a bounded label, never the issuer URL. Enterprise audit events emitted through the existing auditing hook; OSS builds log only.

## R13. Frontend
- **Decision**: Extend `public/app/features/serviceaccounts` with RTK Query endpoints (`state/`), a `TrustPolicies` section on `ServiceAccountPage` below the token list, and an org switch in settings. i18n via `make i18n-extract`. Gate on `config.featureToggles.workloadIdentity` and permissions.

## R14. Gating, rollout
- **Decision**: Toggle `workloadIdentity`, stage Experimental then Public Preview at 13.2, owner `identityAccessTeam`, expression `false`. Public exchange route returns 404 when disabled; authn client `IsEnabled` follows the toggle; snapshot rejects tokens when toggled off.
