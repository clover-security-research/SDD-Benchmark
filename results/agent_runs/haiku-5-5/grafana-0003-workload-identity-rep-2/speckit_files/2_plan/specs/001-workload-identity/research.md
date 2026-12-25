# Research: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question for the plan. No `NEEDS CLARIFICATION` markers remain in the spec or the plan. Where the spec left a choice open or where no human could be asked, the decision below is marked **Decided without reviewer** and records the reasoning, so reviewers can overturn it.

## Existing code this plan builds on

| Area | Existing code | How this feature uses it |
| --- | --- | --- |
| Service account tokens (`glsa_`) | `pkg/services/serviceaccounts/`, `pkg/services/authn/clients/api_key.go` | Workload tokens are a separate credential type. They are never written to the `api_key` table, so `ListTokens` (FR-025) excludes them without extra code. |
| Authn client pattern | `pkg/services/authn/clients/ext_jwt.go`, `authnimpl/registration.go` | New client `WorkloadIdentityToken` follows the same `authn.Client` shape and is registered the same way. |
| Local JWT verification with go-jose | `ext_jwt.go` (`jwt.ParseSigned`, `jose.ES256`) | Same library and algorithm family for verifying identity tokens and signing access tokens. |
| Instance signing keys | `pkg/services/signingkeys` (`GetOrCreatePrivateKey(ctx, prefix, alg)`) | Access tokens are signed with an instance key, so API requests verify locally and do not read the database (spec Assumptions). |
| JWT role expression | `pkg/services/authn/clients/jwt.go:211` via `util.SearchJSONForStringAttr` | Role mapping uses the same function, so the syntax matches `[auth.jwt] role_attribute_path` (FR-006). |
| Glob matching | `github.com/gobwas/glob` v0.2.3 (already in `go.mod`) | Implements the `glob` operator (FR-005). No new dependency. |
| JOSE verification | `github.com/go-jose/go-jose/v4` v4.1.9 (already in `go.mod`) | Signature, `exp`, `nbf` checks. |
| Encryption at rest | `pkg/services/secrets` (`Encrypt`/`Decrypt`) | Encrypts the presented identity token in exchange history. |
| Org-level flag storage | `pkg/services/kvstore` | Stores the per-org on/off switch (FR-033). No new table. |
| Migrations | `pkg/services/sqlstore/migrations/<feature>/migrations.go`, wired in `migrations.go` (e.g. `signingkeys`, `ssosettings`) | New feature-owned migration package. |
| Feature toggles | `pkg/services/featuremgmt/registry.go`, `make gen-feature-toggles` | Gates the whole feature. |
| Instance settings | `pkg/setting/setting_jwt.go` pattern, `conf/defaults.ini` | New `[auth.workload_identity]` section. |
| Service account routes | `pkg/services/serviceaccounts/api/api.go` (`/api/serviceaccounts/:serviceAccountId/...`) | New routes are nested under the same group and use the same UID resolver and access-control evaluators. |
| Frontend | `public/app/features/serviceaccounts/` (`ServiceAccountPage.tsx`, `components/`, `state/`) | New tabs and components. Data fetching uses RTK Query, as `AGENTS.md` requires. |

---

## R1. Where the exchange and the verifier live

- **Decision**: Three parts. (a) A feature package `pkg/services/workloadidentity/` holding the policy service, store, issuer key cache, evaluator, rate limiter, exchange service, and metrics. (b) A new authn client `pkg/services/authn/clients/workload_identity.go` that verifies workload access tokens on API requests. (c) HTTP handlers in `pkg/services/workloadidentity/api/`, registered from the existing service account route group for management and a new public route for the exchange.
- **Rationale**: Keeps business logic out of API handlers (`AGENTS.md` architecture rule). Keeps request-time verification separate from management code, so the hot path only needs the signing key and the claims.
- **Alternatives considered**:
  - *Put everything in `serviceaccounts`*: rejected. That package is already large and mixes management with the `glsa_` token store. A separate package keeps the diff reviewable and the Wire graph small.
  - *Reuse `ExtendedJWT` for verification*: rejected. `ExtendedJWT` trusts one configured JWKS for Grafana's own service-to-service tokens. Workload tokens need org and service-account binding and must not widen `[auth.extended_jwt]` (FR-035).

## R2. Access token format and prefix

- **Decision**: The access token is `glwi_` followed by a compact JWS (JWT) signed with ES256 using an instance key from `signingkeys` (key prefix `workload-identity`). Claims: `iss` (Grafana root URL), `aud` (`grafana`), `sub` (`service-account:<saUID>` or the numeric SA id, see data model), `exp`, `iat`, `nbf`, `jti` (the token identifier, stored in the exchange record), `org_id`, `sa_id`, `role`, and the attribution claims copied from the identity token (`repository`, `ref`, `run_id`, `project`, `pipeline`, `workload_sub`, `workload_iss`, each only when present).
- **Rationale**: The `glwi_` prefix is distinct from `glsa_` and from `gl`-prefixed Grafana keys, so the authn dispatcher can route it to the new client without a DB lookup. A self-contained signed token is the only way to meet "API requests do not read the database" (spec Assumptions, SC-004).
- **Alternatives considered**:
  - *Opaque random token with a DB lookup*: rejected. It violates SC-004 and the no-new-database-load goal.
  - *Plain JWT with no prefix*: rejected. FR-014 requires a prefix that identifies the token, and a prefix lets the dispatcher skip JWT parsing for other tokens.
- **Decided without reviewer**: The prefix `glwi_` and the claim names above.

## R3. Routing a `glwi_` bearer token in the authn service

- **Decision**: Register `WorkloadIdentityToken` in `authnimpl/registration.go` as a `HookClient`-free `authn.Client` that matches only `Bearer glwi_…` headers and returns "not applicable" for everything else. The client is registered before the API key client, and the registration only happens when the feature flag and `[auth.workload_identity] enabled` are both on.
- **Rationale**: Mirrors how `ExtendedJWT` is conditionally registered (`registration.go:106`). The prefix check is cheap and keeps `glsa_` handling unchanged (FR-035).
- **Open item for tasks**: Confirm how `authnimpl/service.go` orders clients and whether a non-matching client returns a "skip" result rather than an error. Verify against `api_key.go` before implementing.

## R4. Organization binding (FR-021, SC-007)

- **Decision**: The token carries `org_id`. After verification, the client sets the identity's org to the token's `org_id`. If the request carries `X-Grafana-Org-Id` (`authnimpl/service.go:583`) and it differs from the token's org, the request is refused, not switched.
- **Rationale**: Matches the spec edge case. A cross-org request must fail, not silently change org.

## R5. Trust policy evaluation

- **Decision**:
  - Issuer equality is a string compare against the token's `iss`, with no normalization. A trailing-slash mismatch is a refusal, which is the safer choice.
  - `equals`: exact string compare. Non-string claims are compared after JSON stringification of the claim value.
  - `glob`: `gobwas/glob` compiled once per policy with no separator characters, so `*` matches across `/` and `:`. Refs such as `refs/heads/feature/x` need this. Patterns are compiled at save time, and a compile error blocks the save (FR-008).
  - `in`: the claim must equal one of a list of values.
  - Audience: passes when the token's `aud` (string or array) contains the policy audience (FR-004).
  - A missing claim fails the condition and the failure text names the missing claim (spec edge case).
- **Rationale**: Three operators, no expression language, no regex. The set is small enough to test exhaustively.
- **Alternatives considered**: CEL or a JMESPath-based condition language. Rejected because the spec names exactly three operators (FR-005) and the role mapping already provides the expression power.

## R6. Role mapping (FR-006, US3)

- **Decision**: Evaluate the role mapping with `util.SearchJSONForStringAttr(expr, claims)`, the same call `jwt.go` makes for `role_attribute_path`. The result is used only when it is `Viewer`, `Editor` or `Admin`. Anything else falls back to the service account's own role, which is what the spec edge case requires.
- **Save-time validation** (FR-008, US3.4): compile/parse the expression, then evaluate it against a probe claim set built from each `equals` condition's expected value (every condition claim set to its expected value, plus the other probes). Refuse the save if any probe yields a non-empty value that is not `Viewer`, `Editor` or `Admin`, or if the expression fails to parse.
- **Decided without reviewer**: The probe-based check is a best-effort static check. A value that only appears for claims the probe does not set can still reach exchange time, and then the fallback applies. This is stated in the API error and in the quickstart.
- **Security note**: Per the spec, a role mapping can raise a role to Admin. This is flagged for security review in the spec Assumptions. No code change is made here.

## R7. Issuer key discovery and caching (FR-012, FR-013, SC-005)

- **Decision**:
  - Keys for `github.com` (GitHub Actions) and `gitlab.com` issuers are built in as known discovery URLs, so no configuration is needed (FR-013).
  - Other issuers are discovered from `<iss>/.well-known/openid-configuration`, reading `jwks_uri`, then fetching the JWKS.
  - Per issuer: cache the JWKS for 15 minutes. On an unknown `kid`, refresh once, subject to a minimum of 30 seconds between refreshes per issuer, using a per-issuer mutex so concurrent misses share one fetch.
  - Policies with a pasted key set (Kubernetes, FR-013) verify against that set and never fetch.
  - Outbound HTTP uses a client with a 5-second timeout, no redirects, an `https` scheme requirement (plain `http` is rejected), and a 64 KiB response cap.
- **Rationale**: Meets the cache and refresh rules in the spec and keeps issuer fetches bounded.
- **Alternatives considered**: `authlib.NewKeyRetriever` as used by `ext_jwt.go`. Rejected for policy-scoped issuers because it fetches a single configured URL, not per-issuer discovery. The implementation may still reuse its parsing helpers. Confirm in tasks.
- **Security note (SSRF)**: Policy issuers are attacker-influenced only by users with write access on the service account (trusted admins). The spec requires internal-network reach, so there is no IP blocklist. Mitigations are the `https`-only rule, no redirects, timeouts, the size cap, and the fact that only the discovery and JWKS URLs are fetched. Logged on every fetch with the issuer type, not the full URL. Flag for security review.

## R8. Algorithm allowlist and token checks (FR-011)

- **Decision**: Accept only `RS256` and `ES256` from identity tokens. Reject `none`, `HS*`, and any other `alg` before key lookup. Expiry and not-before are checked with 60 seconds of skew (edge case). Malformed JWS is refused with "token could not be read" and never reaches policy details.
- **Rationale**: Prevents algorithm confusion. `ES256` is used by `ext_jwt.go`; `RS256` is what GitHub, GitLab and most Kubernetes issuers sign with.

## R9. Rate limiting (FR-019)

- **Decision**: In-process token bucket keyed by `(issuer, sub)`, 600 per minute, applied after signature verification so that `sub` is trusted. Idle buckets are evicted after 10 minutes to bound memory. Over-limit exchanges return HTTP 429 with `Retry-After`.
- **Decided without reviewer (limitation)**: The limit is per Grafana process. In a multi-replica deployment the effective limit is up to `600 × replicas`. A shared limit would need a cache or DB write on every exchange. That is not in scope for the first version and is recorded for review. Metrics show the per-process rate.
- **Rationale for placement after verification**: Unverified `sub` is attacker-controlled, so limiting on it would let an attacker lock out a real pipeline by spoofing its `sub`. Signature checks are cheap enough that unverified floods are acceptable.

## R10. Exchange history (FR-026, FR-027, FR-028)

- **Decision**: Table `workload_identity_exchange` per service account. Each insert runs in the same transaction as trimming: delete rows beyond the newest 500 for that service account (`history_size` setting). Trimming on write satisfies the "within 10 minutes" rule with no background job.
- **Presented token**: Encrypted with `secrets.Service.Encrypt` before storage. Decrypted only when an Admin (on the service account) or org admin requests the full detail, or when Check policy runs against a stored exchange.
- **Failed exchanges without a service account**: Recorded in the history only when a service account is known (named by the caller, or the single matched candidate). Malformed tokens with no named service account, and tokens that match no policy, are written to the server log only, because no history can be attributed. **Decided without reviewer**: This departs from the spec edge case "the exchange is still recorded in the history" for the case where no service account is named. Reviewers should confirm.
- **Rationale**: History is per service account (FR-026). Without a service account there is nothing to attach the row to.

## R11. Org-level off switch (FR-033)

- **Decision**: `kvstore` entry, namespace `workload_identity`, key `enabled`, per organization. Default is on when the instance flag is on. The exchange checks it after resolving the candidate policy's org, and refuses with "Workload Identity is turned off for this organization".
- **Rationale**: Avoids a new table for one boolean. The check is one kvstore read per exchange. This is acceptable because exchanges are not API requests (SC-004 covers API requests only). If it proves hot, cache it with a short TTL.

## R12. Permissions (FR-027, FR-031)

- **Decision**:
  - Read access to policies and history: `serviceaccounts:read` scoped to the service account (`serviceaccounts.ScopeID`), matching `GET /tokens`.
  - Write, check and issuer checks: `serviceaccounts:write` scoped to the service account, which is also what `ListTokens` create uses.
  - Full presented token and Check policy against a stored exchange: Admin on the service account (`serviceaccounts.permissions:write` scoped to the SA) or org admin. Read-only users see outcome and claims only.
  - Exchange endpoint: no authentication (FR-032).
  - Org switch: org admin.
- **Open item for tasks**: Confirm that "Admin on the service account" maps to `serviceaccounts.permissions:write` in `accesscontrol` for the SA scope. Verify with `serviceaccounts/manager/roles.go` before wiring.

## R13. Instance configuration (FR-034)

- **Decision**: `pkg/setting/setting_workload_identity.go` reads `[auth.workload_identity]`:
  - `enabled` (default `false`)
  - `max_token_lifetime` (default `12h`)
  - `key_cache_ttl` (default `15m`)
  - `key_refresh_min_interval` (default `30s`)
  - `exchange_rate_limit_per_minute` (default `600`)
  - `max_policies_per_service_account` (default `20`)
  - `history_size` (default `500`)
  - `clock_skew` (default `60s`)

  Defaults go in `conf/defaults.ini`. The feature flag gates the UI and the routes. The instance setting gates the authn client and the exchange.
- **Rationale**: The `auth.*` prefix matches `auth.jwt` and `auth.extended_jwt`. Two gates match "off by default on self-managed" (FR-034) while letting Cloud enable it on a date (spec Assumptions).

## R14. Observability (FR-036, FR-037, `contribute/backend/instrumentation.md`)

- **Decision**: Prometheus metrics registered once in `metrics.go` with the injected registerer (no package-level global registration, to avoid duplicate-registration panics in tests):
  - `grafana_workload_identity_exchanges_total{issuer_type,outcome}`
  - `grafana_workload_identity_exchange_duration_seconds{issuer_type,outcome}`
  - `grafana_workload_identity_issuer_fetch_failures_total{issuer_type}`
  - `grafana_workload_identity_tokens_issued_total{role}`

  Labels are bounded enums: `issuer_type` is one of `github`, `gitlab`, `kubernetes`, `oidc`, `unknown`; `outcome` is a fixed set; `role` is Viewer, Editor, Admin. The issuer URL and the subject are never labels (cardinality rule in `AGENTS.md`).
- **Logs**: Every exchange logs one line through `log.New("workloadidentity.exchange")` with outcome, issuer type, policy UID and service account UID. Tokens, the full issuer URL and claim values are not logged.
- **Audit**: Successful exchanges and policy changes are written to the Enterprise audit log through the existing audit extension point. OSS has no audit sink, so OSS does nothing beyond the server log. Exact hook to be confirmed in tasks (Enterprise is a separate repo, so the OSS side only needs an interface).

## R15. Frontend approach

- **Decision**: New tabs on `ServiceAccountPage.tsx`: "Trust policies" and "Exchanges". Components under `public/app/features/serviceaccounts/workloadIdentity/`. RTK Query endpoints in a new API slice. Policy form uses the presets (FR-003). Live preview (US2.2) calls the stateless check endpoint with the draft policy and a pasted sample token, debounced. The frontend does not re-implement the evaluator, so backend and UI cannot disagree.
- **Rationale**: Single source of truth for evaluation. `AGENTS.md` requires RTK Query and function components.
- **Separate PR**: Frontend ships in its own PR, per `AGENTS.md`.
- **Testing**: Jest with React Testing Library, plus e2e selectors via the `add-e2e-selectors` skill when implementing.

## R16. Testing strategy

- **Decision**:
  - Unit tests with `testing/synctest` for TTL, refresh-interval and rate-limit timing (`AGENTS.md`: no sleeps).
  - Table-driven tests for the evaluator (operators, audience, missing claims, specificity tie-breaks).
  - Verifier tests with generated RS256 and ES256 keys, including `alg=none`, `HS256`, wrong audience, skew boundaries, and cross-org header.
  - Store tests as `TestIntegration*` for the database matrix, since they touch SQL. Trim-to-500 and the 20-policy limit are tested here.
  - Handler tests with the existing test-server helpers in `pkg/services/serviceaccounts/api`.
  - One end-to-end flow test (exchange → API call → history) in the integration suite.
  - Frontend: Jest tests for the form and the Exchanges table; Playwright e2e for the self-serve path (US2).
- **Golden test**: `pkg/services/sqlstore/migrations/migration_ids_golden_test.go` must be updated when migrations are added.

## R17. Open risks carried into the plan

- Per-process rate limit (R9). Needs a decision before GA.
- Admin-raised role mapping (spec Assumptions). Needs security review.
- Failure text without an SA name (spec §4.4 deviation). Needs Access Control sign-off.
- Probe-based save-time role mapping check (R6) is best-effort.
- Malformed-token history gap (R10).
- Private Kubernetes issuers with a private CA: the system trust store is used. Custom CA bundles are not in scope; pasted key sets are the fallback (FR-013).
