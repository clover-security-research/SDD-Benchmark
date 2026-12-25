# Research: Workload Identity

All decisions below were made without stakeholder input; nothing remains marked NEEDS CLARIFICATION.

## R1 Token format and signing
- **Decision**: Workload tokens are `glwi_` + a compact JWT signed ES256 with a key from the existing `signingkeys` service (`typ: at+jwt`), claims: `iss` (instance URL), `sub` (`service-account:<uid>`), `aud`, `exp`, `iat`, `jti`, `org`, `role`, `policy`, plus attribution claims (`repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `oidc_sub`).
- **Rationale**: Stateless validation satisfies FR-015/SC-005; the prefix makes secret scanning possible (FR-016); reuses key rotation.
- **Alternatives**: DB-backed opaque tokens (violates FR-015, G6); reuse of the extended-JWT (access-policy) client (different identity model, cloud-only semantics).

## R2 Revocation without per-request DB reads
- **Decision**: Table `workload_identity_revocation` holds `(org_id, service_account_id, revoked_before)` watermarks and org-disabled markers. A background runner polls changes every 15 s (single `updated > last_seen` query) into an in-memory map; the authn client checks `iat` against the watermark. Service-account disable/delete and org-off and "revoke issued tokens" write a watermark. Worst-case staleness 15 s + clock skew < 60 s.
- **Rationale**: One bounded query per node per interval, independent of request rate; HA-safe.
- **Alternatives**: in-process invalidation only (breaks multi-node); short fixed token life (conflicts with 12 h maximum); per-request cache with TTL on SA lookup (still reads DB on miss at scale).

## R3 Authn integration
- **Decision**: New `clients.WorkloadIdentity` implementing `authn.Client` (`Test` matches bearer token with `glwi_` prefix), registered before `APIKey` in `registration.go` only when the toggle and setting are on. It builds an `authn.Identity` of type service account with the token's org and role, then rejects a differing `X-Grafana-Org-Id` (FR-014). It is not routed through `sync` hooks that read the DB; permissions come from the role's basic-role permissions via the existing access control service cache.
- **Rationale**: Same extension point as `api_key.go`; automatically valid on every route that accepts service account tokens.
- **Alternatives**: reuse `APIKey` client with a flag (couples two credential models).

## R4 Exchange endpoint
- **Decision**: `POST /api/workload-identity/token`, form-encoded RFC 8693 (`grant_type=urn:ietf:params:oauth:grant-type:token-exchange`, `subject_token`, `subject_token_type=urn:ietf:params:oauth:token-type:jwt`, optional `service_account`, `requested_lifetime`). Registered unauthenticated (`reqNoAuth`-style) in `pkg/api`. Verification order: parse unverified header/claims → look up candidate policies by issuer → fetch keys → verify signature, `exp`/`nbf` with 60 s leeway → audience → conditions. Most specific match = most conditions, tie → latest `updated`; multi-SA match without `service_account` → ambiguity error (FR-010).
- **Alternatives**: custom JSON endpoint (non-standard); GET with query token (token in logs).

## R5 Issuer discovery, key cache and SSRF
- **Decision**: `issuer` package holds an `http.Client` built from `pkg/infra/httpclient` with a custom dialer `Control` hook that rejects loopback, link-local, private and unspecified addresses (resolved IP checked at connect time, defeating DNS rebinding) unless the destination CIDR is in `[workload_identity] allowed_networks`; redirects and cross-host `jwks_uri` are refused unless `allow_redirects` / `allow_cross_host_metadata` are set. Response size cap 1 MiB, 5 s timeout. Key sets cached per issuer (default 15 min TTL) with `singleflight`; refresh on unknown `kid` at most once per 30 s per issuer; stale keys beyond TTL are not used if refresh fails. Pasted key sets are stored on the policy and bypass the network.
- **Check issuer** uses the same client, truncates the failure body to 1 KiB and requires the write permission.
- **Alternatives**: allowlist of issuers only (breaks Generic OIDC, G2).

## R6 Role mapping
- **Decision**: Evaluate the expression with `util.SearchJSONForStringAttr` (same as `JWTAuthRoleAttributePath`) over the verified claims, with a claims-size cap and evaluation timeout via a goroutine/context guard; parse with `org.RoleType`; cap with the service account's current role at exchange time (and show the cap). Invalid result → SA role.

## R7 Failure explanation and disclosure
- **Decision**: Evaluator returns a structured per-policy result; a renderer produces the `invalid_grant` description. Per-policy detail is emitted only after signature+time validity and audience match per policy; otherwise the generic reason. `terse_errors` setting omits org/SA names. Tokens are never logged; request bodies for this route are excluded from request logging.
- **Rate limit**: token bucket per issuer+subject (default 600/min) plus a per-client-IP bucket for unauthenticated attempts, in-memory per node (documented as per-node).

## R8 Presented-token retention
- **Decision**: Store the presented OIDC token encrypted with the `secrets` service in `workload_identity_exchange.presented_token`, with `presented_token_expires`; pruning nulls the column after expiry. Only returned to callers with write permission. Failures recorded only after signature verification.

## R9 Metrics and logs
- **Decision**: Counters/histograms registered once in `metrics.go`: `grafana_workload_identity_exchanges_total{issuer_kind,outcome}`, `…_exchange_duration_seconds{issuer_kind}`, `…_issuer_fetch_errors_total{issuer_kind}`, `…_tokens_issued_total{role}`. `issuer_kind` ∈ fixed enum (github, gitlab, gitlab_self_managed, kubernetes, generic). Attribution claims are added to the request log context from the authn client; Enterprise audit via the existing audit event interface.

## R10 Testing approach
- Stub issuer with `httptest` and generated keys; `synctest` for cache TTL, 30 s refresh throttle, revocation poll, pruning; integration tests for the store under `TestIntegration*`; a no-DB-read test that wraps the store with a counting fake while authenticating 2,000 tokens; frontend RTL tests for form validation (shared-issuer scoping rule, live preview) and a Playwright flow.

## R11 Permissions and settings
- **Decision**: New actions `workloadidentity.policies:read` / `:write` added to the service account resource-permission action sets (View→read, Admin→read+write) and to the org admin basic role; history with claims/tokens requires write. Org-level switch stored in `workload_identity_org_setting`, surfaced on the Service accounts → Settings page. Instance settings in `[workload_identity]`: `enabled`, `max_token_lifetime` (12h), `issuer_cache_ttl` (15m), `rate_limit_per_minute` (600), `history_size` (500), `allowed_networks`, `allow_redirects`, `allow_cross_host_metadata`, `terse_errors`.
