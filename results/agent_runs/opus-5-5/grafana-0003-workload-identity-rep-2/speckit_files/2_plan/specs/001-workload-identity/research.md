# Phase 0 Research: Workload Identity for Service Accounts ("Keyless CI")

**Feature**: `001-workload-identity` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

No one was available to answer questions, so every open point below was decided from the spec, the existing Grafana code and current OIDC/OAuth practice. Each entry gives the decision, the reason, and the alternatives that were rejected. The code references are the places in this repository that each decision builds on.

---

## R1. Where the feature lives: legacy REST API, not an App Platform (`/apis`) resource

- **Decision**: Implement the backend as a new domain service `pkg/services/workloadidentity/` with SQL storage through `sqlstore`. Expose the management endpoints as legacy REST routes under `/api/serviceaccounts/:serviceAccountId/...`, next to the existing token routes (`pkg/services/serviceaccounts/api/api.go`). Expose the exchange endpoint as a separate route that needs no authentication.
- **Rationale**: Service account tokens, the feature closest to this one, are legacy REST + SQL today. The UI page (`public/app/features/serviceaccounts/ServiceAccountPage.tsx`) uses `/api/serviceaccounts/...`, and the permission middleware (`MiddlewareServiceAccountUIDResolver`, `accesscontrol.EvalPermission(..., serviceaccounts.ScopeID)`) can be reused as it is. This approach also keeps the feature out of `pkg/storage/unified/` and its cross-version compatibility rules.
- **Alternatives considered**: An `iam.grafana.app` `TrustPolicy` kind through the App SDK. This was rejected for the preview because it would need unified-storage dual-write, an exchange handler outside the k8s API anyway, and RBAC mapping for a sub-resource of service accounts that is not migrated yet. It can be added later behind the same service interface.

## R2. Exchange endpoint shape (RFC 8693)

- **Decision**: `POST /api/workload-identity/token`, registered with `middleware.NoAuth()`. It accepts `application/x-www-form-urlencoded` (RFC 8693 §2.1) and, for convenience, `application/json` with the same field names. Responses follow RFC 8693 §2.2 / RFC 6749 §5.2, with two extra fields: `service_account_uid` and `role`. See [contracts/exchange-api.md](./contracts/exchange-api.md).
- **Rationale**: Grafana's API lives under `/api`. A path outside `/api/serviceaccounts/` avoids clashing with the `:serviceAccountId` route matcher and makes clear that no session is needed. Clients (Terraform provider, Action, grafanactl) only need a fixed path.
- **Alternatives considered**: `/oauth2/token` (rejected: suggests that Grafana is a general OAuth authorization server); `/api/serviceaccounts/token-exchange` (rejected: the route group carries the TeamAuth owner and RBAC middleware conventions, which don't apply to an unauthenticated call).

## R3. Verifying external OIDC tokens

- **Decision**: Use `github.com/go-jose/go-jose/v4` (already a direct dependency, `go.mod`) to parse the JWS. Allowed algorithms: `RS256/384/512`, `PS256/384/512`, `ES256/384/512`, `EdDSA`. A key is used only when its JWK `alg` (if set) and `use` (if set, must be `sig`) fit the token. `none` and every `HS*` algorithm are rejected by the parser's algorithm allow-list. `exp` and `nbf` are checked with `jwt.Expected.ValidateWithLeeway(..., 60s)`. `exp` is required.
- **Order of steps (FR-014)**: (1) parse the token without verifying it and read only `iss`; (2) find the enabled candidate policies for that exact `iss` (and the named service account, if any); (3) for each distinct key source among the candidates (the issuer's discovered JWKS, or a policy's pasted JWKS), verify the signature and the time claims; (4) only then evaluate `aud`, conditions and the role mapping against the **verified** claims of the policies whose key source verified the token. Only the unverified `iss` is used before verification, and only as a lookup key. It is never logged or recorded beyond the server log and metric labels (the metric label is the fixed issuer kind, never the URL).
- **Rationale**: Grafana only fetches keys for issuers that an admin configured, so the `iss` claim cannot make Grafana fetch an arbitrary URL. Pasted Kubernetes key sets never trigger a fetch (FR-010).
- **Alternatives considered**: `github.com/coreos/go-oidc` (not in `go.mod`; its provider cache does not offer the per-issuer 30-second forced-refresh limit or the outbound restrictions we need); reusing `pkg/services/auth/jwt` (it is built around a single global JWKS from `[auth.jwt]` and is not multi-issuer).

## R4. Issuer discovery, key cache and refresh limit

- **Decision**: A new `issuer` package holds an in-process cache keyed by the normalized issuer URL. The cache stores the discovery document, the parsed `jose.JSONWebKeySet`, `fetchedAt`, `lastForcedRefreshAt` and the last error. Entries live for `issuer_cache_ttl` (15m). On an unknown `kid`, at most one forced refresh runs per issuer every 30 seconds. Concurrent refreshes are collapsed with `golang.org/x/sync/singleflight`. If a refresh fails while keys are still valid, the cached keys stay in use until their TTL ends. After that the error is `issuer keys unavailable` and `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind}` is incremented. The discovery `issuer` must equal the configured issuer exactly, and `jwks_uri` must be `https` and pass the same outbound checks.
- **HA**: Each Grafana replica keeps its own cache. This is acceptable: issuer keys are public and the fetch volume per replica is bounded by the TTL and the 30-second refresh limit.
- **Alternatives considered**: Storing the cache in `remotecache` (rejected: it adds a serialization and network cost to every exchange and gives little benefit, since JWKS are public and cheap to fetch); caching in the DB (rejected: it would let a poisoned or failed fetch persist across restarts).

## R5. Outbound HTTP restrictions (FR-011a, FR-028)

- **Decision**: Build the issuer HTTP client from the instance's `httpclient.Provider` (`pkg/infra/httpclient/provider.go`), so the instance proxy and CA settings apply. Wrap it with:
  - a `net.Dialer` `Control` hook that rejects the resolved IP after DNS resolution (this also stops DNS rebinding) when it is link-local (`169.254.0.0/16`, `fe80::/10`), a cloud metadata address (`fd00:ec2::254`, `100.100.100.200`), unspecified, or multicast. Loopback and RFC 1918 addresses stay **allowed**, because Halvorsen's private EKS issuer is on internal DNS (US4). Operators can add more CIDRs with `blocked_cidrs`. When the instance proxy is used, the proxy host is the dial target, so the proxy configuration is trusted;
  - `https` only, unless `[workload_identity] allow_insecure_http_issuers = true` (an operator opt-in, for dev/test);
  - at most 3 redirects, each re-checked against the same rules and kept on `https`;
  - a response body limit of 1 MiB through `io.LimitReader`, a 5-second timeout per request, and a 10-second overall timeout per discovery+JWKS pair.
- **Check issuer** uses the same fetcher. It returns only classified errors (`connection_refused`, `dns_error`, `tls_error`, `timeout`, `blocked_address`, `http_status`, `invalid_discovery_document`, `issuer_mismatch`, `invalid_jwks`, `too_large`, `too_many_redirects`), the HTTP status code, the discovered issuer, the `jwks_uri`, and the key IDs with their algorithms. It never returns bodies or headers.
- **Rationale**: There is no existing SSRF-safe dialer in `pkg/` (`grep` for `IsLinkLocal` and dialer `Control` hooks found none). Checking the IP at dial time is the only reliable way to block resolved metadata addresses.
- **Alternatives considered**: A hostname deny-list only (rejected: DNS rebinding and IPv6 forms get around it); blocking all private ranges (rejected: it breaks the private-cluster use case in US4).

## R6. Condition operators and the glob matcher

- **Decision**: Write a small matcher in `policy/glob.go` that compiles a pattern into an anchored `regexp`: `**` becomes `.*`, `*` becomes `[^/]*`, and every other character is passed through `regexp.QuoteMeta`. Compiled patterns are cached per policy version. `equals` is an exact, case-sensitive string comparison. `in` is an exact match against one of 1–100 values. Claims are read from the verified claim map. A claim that is missing or not a string fails with reason `missing` or `not_a_string`. Lists and other structured claims are only accepted for `equals` and `in`, and match when **any** element is a string that matches.
- **Rationale**: The spec defines only `*` and `**`. `github.com/gobwas/glob` (in `go.mod`) would also give meaning to `?`, `[...]` and `{a,b}`, which would surprise users and make the owner-pinning rule harder to check.
- **Alternatives considered**: `gobwas/glob` with `/` as separator (rejected for the reason above); `path.Match` (no `**` support).

## R7. Owner-pinning rule (FR-008, FR-009)

- **Decision**: Validation runs when a policy is created or updated and when it is enabled. For `github_actions` and `gitlab_com` policies, at least one condition must pin the owner:
  - **ID claims** (`repository_id`, `repository_owner_id`, `project_id`, `namespace_id`) and the owner claim `repository_owner`: operator `equals` or `in`, with non-empty values and no `*`.
  - **Path claims** (`repository`, `project_path`, `namespace_path`): `equals` or `in` with values that contain no `*`, or `glob` whose literal prefix (the text before the first `*`) contains a `/` with a non-empty segment before it (for example `kestrel/*` or `group/sub/**`, but not `*/repo`, `kes*` or `**`).
  - `github_actions` and `gitlab_com` must use their fixed issuers. `gitlab_self_managed` and `generic_oidc` may not use those issuers, after normalization (lowercase scheme and host, no trailing slash, no default port). `kubernetes` may not use them either.
  - Policies with no conditions are allowed only for `gitlab_self_managed`, `kubernetes` and `generic_oidc`, and the request must include `"acknowledgeUnrestricted": true`. The UI sets this flag only after the user confirms the warning dialog.

## R8. Role mapping expression

- **Decision**: Reuse `util.SearchJSONForStringAttr` (`pkg/util/json.go`), which uses JMESPath through `github.com/jmespath-community/go-jmespath`. This is the same engine as `[auth.jwt] role_attribute_path` (`pkg/services/authn/clients/jwt.go:211`). The expression is compiled when the policy is saved, and a parse error rejects the save (FR-006). At exchange time, an evaluation error or a result other than `Viewer`/`Editor`/`Admin` (compared case-insensitively, then normalized) falls back to the service account's role. The result is then capped with `min(mapped, saRole)` using `identity.RoleType.Includes` (`pkg/apimachinery/identity/role_type.go`). A service account with role `None` therefore always gets `None`.
- **Alternatives considered**: Using `OrgRoleMapper` (rejected: it handles org-mapping strings, not per-claim expressions); CEL (rejected: the spec requires the `role_attribute_path` syntax).

## R9. Workload token format and signing

- **Decision**: A workload token is `glwi_` followed by a compact JWS signed with **ES256**. The private key comes from `signingkeys.Service.GetOrCreatePrivateKey(ctx, "wi", jose.ES256)`, which uses the instance's stored and rotated key material (`pkg/services/signingkeys`), the same way `idimpl.LocalSigner` does with prefix `"id"`. The JWS header has `typ: "glwi+jwt"` and `kid`. The claims are listed in [contracts/workload-token.md](./contracts/workload-token.md): `iss` (instance root URL), `aud: "grafana:workload-identity"`, `sub: "service-account:<uid>"`, `jti`, `iat`, `nbf`, `exp`, `org_id`, `namespace`, `policy_uid`, `role`, and an `attr` object with the attribution claims.
- **Domain separation (FR-022)**: The verifier accepts a token only if (a) it has the `glwi_` prefix, (b) `typ` is `glwi+jwt`, (c) `kid` starts with `wi-` (key IDs are prefixed with the key prefix by `signingkeys`), and (d) `aud` is `grafana:workload-identity`. ID tokens (prefix `id`, no `glwi_`, other audience) and ext-JWT access tokens (`typ: at+jwt`) fail every one of these checks, and those verifiers reject `glwi_` strings because the prefix is not a valid JWS.
- **Verification** uses `signingkeys.Service.GetJWKS` with a 5-minute local cache. On an unknown `kid` the cache is refreshed, at most once per 10 seconds. Tokens are never stored on the server (spec: "not stored server-side").
- **Size**: about 700–900 bytes, which fits in an `Authorization` header.
- **Alternatives considered**: An opaque random token stored in `api_key` (rejected: it needs a DB lookup and write per exchange, and the tokens would show up in the Tokens tab, which FR-032 forbids); HMAC with an instance secret (rejected: other components could not verify it with only public keys, and a shared secret goes against the asymmetric-key direction of `signingkeys`).

## R10. Authentication client and its order among clients

- **Decision**: Add a new authn client `clients.WorkloadIdentity` (`pkg/services/authn/clients/workload_identity.go`), registered in `pkg/services/authn/authnimpl/registration.go` only when the feature toggle and `[workload_identity] enabled` are both on. `Test()` returns true when the bearer token starts with `glwi_`. `Priority()` is **25**, lower than the API key client (30), whose `Test()` accepts any bearer token. `APIKey.Test` also returns `false` for `glwi_` tokens, in the same way it already does for `v3.LocalAccessPolicyTokenPrefix`, so a workload token is never sent to the API-key lookup (which would cause a DB query and a misleading error).
- **Identity**: `Type: TypeServiceAccount`, `ID` = the service account's numeric ID, `UID`, `OrgID` = the token's org, `OrgRoles = {org: effectiveRole}`, `AuthenticatedBy = "workload_identity"`, and `ClientParams{SyncPermissions: true, FetchSyncedUser: false}`. The service account's login and name come from the revocation snapshot (R11), not from the user table. RBAC and the permission cache then treat the request like a `glsa_` request (FR-023).
- **Org binding (FR-024)**: If `r.OrgID` (set by authnimpl from the `/apis` namespace, `orgId` query or `X-Grafana-Org-Id`) is non-zero and differs from the token's org, return `errWorkloadTokenOrgMismatch` (401). This follows `validateApiKey`'s `errAPIKeyOrgMismatch`.
- **Request log (FR-037)**: The client puts `workloadidentity.Attribution{TokenID, Repository, Ref, RunID, ProjectPath, PipelineID, Sub}` on the request context. `pkg/middleware/loggermw/logger.go` `prepareLogParams` appends them as `wi_token_id`, `wi_repository`, … when they are present. Usage stats count them as service-account requests through the existing identity type.

## R11. Revocation and role ceiling without a DB query per request (FR-025, SC-005, SC-006)

- **Decision**: A `RevocationState` component answers `Check(orgID, saID, policyUID) → (saSnapshot, ok)` from an in-process cache built on `localcache.CacheService` (`pkg/infra/localcache`). Entries live for **30 seconds**. On a miss, it runs **one** batched query that loads the service account (`is_disabled`, role, login, name, uid), whether the policy exists and is enabled, and the org's Workload Identity switch, and caches the result. Hits need no DB access. With `jitter ≤ 5s`, the worst case for revocation is TTL + jitter, which is under 60 seconds on every replica. The instance-wide switch is read from config, so revocation at the instance level is immediate when the config is reloaded or the process restarts.
- **Local invalidation**: Writes in the same process (policy update/delete, service account update/delete, org switch) evict the matching entries right away. Other replicas converge within the TTL.
- **Effective role**: `min(token.role, snapshot.saRole)`, so lowering a service account's role applies within 60 seconds (US6-2).
- **Load**: With N distinct `(org, sa, policy)` triples in use, a replica runs at most N queries per 30 seconds. A `glsa_` token needs one `api_key` lookup plus one user-sync lookup per request (`FetchSyncedUser: true`), so SC-005 is met with margin.
- **Alternatives considered**: A per-`jti` deny-list in `remotecache` (rejected: revocation applies to whole policies, service accounts and orgs, not single tokens, and it would need a remote read per request); a DB read per request (forbidden by FR-025); a pub/sub broadcast for invalidation (rejected for preview: the TTL already meets the 60-second bound, and NATS is not available in every deployment).

## R12. Rate limiting (FR-020)

- **Decision**: An in-process token-bucket limiter using `golang.org/x/time/rate` (already used in `pkg/registry/apis/provisioning/webhooks/ratelimit.go`), kept in an expiring map (`localcache`, 10-minute idle TTL):
  1. **Per client IP** (from `web.RemoteAddr` / `X-Forwarded-For`, following `[server] router_logging` trusted-proxy rules as the rest of Grafana does). It is checked **before** any parsing. Limit `exchange_rate_limit_per_ip` per minute, default 1200, with burst = limit/10.
  2. **Per verified `(iss, sub)`**. It is checked right after the signature is verified and before policies are evaluated. Limit `exchange_rate_limit` (600) per minute.
  3. Forced JWKS refreshes are already limited to once every 30 seconds per issuer (R4), so made-up `kid`s cannot cause repeated fetches.
  4. **Check issuer**: 10 per minute per user. **Check policy**: 60 per minute per user.
- A request over a limit gets `429` with `error=slow_down`, a `Retry-After` header, and the exchange reference ID.
- **HA**: Limits apply per replica. This is documented. Operators who need global limits can put limits at their proxy.
- **Choice made**: The spec lists the per-IP limit without a name or default, so this plan adds the setting `exchange_rate_limit_per_ip` (default 1200, twice the per-subject limit, because hosted CI runners share egress IPs).

## R13. Storage

- **Decision**: Two new SQL tables through migrator migrations in `pkg/services/sqlstore/migrations/workloadidentity/` (registered in `migrations.go`): `workload_identity_trust_policy` and `workload_identity_exchange`. Details are in [data-model.md](./data-model.md). Conditions and pasted JWKS are stored as JSON text. The org switch is stored in the existing org-scoped **kvstore** (`pkg/infra/kvstore`, namespace `workload-identity`, key `enabled`) to avoid a third table. When the key is missing, the value is `true`, which means the feature is "on for the org when enabled for the instance". Org admins switch it off.
- **History pruning**: After each insert for a service account, in the same transaction, the oldest rows beyond `history_size` for that `service_account_id` are deleted, using the `(org_id, service_account_id, created)` index.
- **Cascades**: `ServiceAccountsStoreImpl.deleteServiceAccount` (`pkg/services/serviceaccounts/database/store.go`) also deletes policies and exchange records for that service account. The org deletion list in `pkg/services/org/orgimpl/store.go` (near `{table: "api_key", column: "org_id"}`) gets both tables.
- **Alternatives considered**: A separate org settings table (rejected: kvstore already provides org-scoped flags); storing exchanges in the server log only (rejected: FR-030 requires a per-service-account history in the UI).

## R14. RBAC actions and managed permissions (FR-026, FR-027)

- **Decision**: Add two actions in `pkg/services/serviceaccounts/models.go`:
  - `serviceaccounts.trustpolicies:read`, scope `serviceaccounts:id:<id>`, for listing policies and viewing exchange history;
  - `serviceaccounts.trustpolicies:write`, scope `serviceaccounts:id:<id>`, for create, update, enable/disable, delete, **Check policy** and **Check issuer**.
  - The org setting endpoints use `serviceaccounts.workloadidentity.settings:read|write` (no scope).
- **Grants**:
  - `ServiceAccountEditActions` (managed "Edit") gets `trustpolicies:read`. `ServiceAccountAdminActions` (managed "Admin") gets `:read` and `:write` (`pkg/services/accesscontrol/ossaccesscontrol/service_account.go`). Service account managed permissions have no "View" level, so "view access" means `serviceaccounts:read` on the service account. The fixed role `fixed:serviceaccounts:reader` gets `trustpolicies:read` and `fixed:serviceaccounts:writer` gets both (`pkg/services/serviceaccounts/manager/roles.go`). New fixed role `fixed:serviceaccounts.workloadidentity:writer`, granted to `Admin`, for the org switch.
  - Holders of Edit (not Admin) on a service account can read policies but not manage them, as FR-026 requires.
- **Migration for existing managed roles**: A code migration `pkg/services/sqlstore/migrations/accesscontrol/workload_identity_permissions.go`, modelled on `service_account_action_set_migration.go`, adds the granular `:read`/`:write` permissions to existing `managed:%` roles that hold `serviceaccounts:read`/`serviceaccounts:delete` (or the `serviceaccounts:edit`/`:admin` action-set tokens) on `serviceaccounts:id:%`. New grants get them from the action sets, because `StoreActionSet` appends the new actions.
- **Frontend**: The new action strings are added to `AccessControlAction` in `public/app/types/accessControl.ts`.

## R15. Configuration and feature toggle

- **Decision**:
  - Feature toggle `workloadIdentity`, stage `FeatureStageExperimental` (moves to private preview later), owner `identityAccessTeam`, `Expression: "false"`, `Generate{Go: true, React: true}`. Regenerate with `make gen-feature-toggles`.
  - `pkg/setting/setting_workload_identity.go` parses `[workload_identity]` into `cfg.WorkloadIdentity`. The section is also added to `conf/defaults.ini` and `conf/sample.ini`. The keys are listed in [contracts/configuration.md](./contracts/configuration.md).
  - Startup validation: `max_workload_token_lifetime` and `issuer_cache_ttl` must each be between 1m and 24h (24h is a hard ceiling), and `history_size` must be between 1 and 10000. All other numeric values must be > 0. The complete list is in [contracts/configuration.md](./contracts/configuration.md). Invalid values log an error and fall back to the defaults, following `setting_jwt.go`.
  - The frontend gets `workloadIdentityEnabled` through frontend settings, which is true only when both gates are on. Note: the existing `dtos.FrontendSettingsDTO.WorkloadIdentityEnabled` (`pkg/api/dtos/frontend_settings.go:51`) belongs to the **Azure** outbound feature. To avoid a collision, the new field is named `serviceAccountWorkloadIdentityEnabled`.

## R16. Metrics and logging (FR-035, FR-036)

- **Decision**: Registered once in `workloadidentityimpl/metrics.go` through the injected `prometheus.Registerer`, following `contribute/backend/instrumentation.md`. Namespace `grafana`, subsystem `workload_identity`:
  - `grafana_workload_identity_exchanges_total{issuer_kind, outcome}` (counter)
  - `grafana_workload_identity_exchange_duration_seconds{issuer_kind, outcome}` (histogram, default buckets)
  - `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind, reason}` (counter, `reason` is the fixed R5 classification)
  - `grafana_workload_identity_tokens_issued_total{role}` (counter)
  - `grafana_workload_identity_token_auth_rejections_total{reason}` (counter: `expired|revoked|org_mismatch|invalid`)
  - Label values are limited to enums: `issuer_kind ∈ {github_actions, gitlab_com, gitlab_self_managed, kubernetes, generic_oidc, unknown}`, `outcome ∈ {success, invalid_request, signature_failed, keys_unavailable, no_match, ambiguous, rate_limited, disabled, internal_error}`, `role ∈ {None, Viewer, Editor, Admin}`.
- **Logging**: `log.New("workloadidentity")`. Every exchange writes one line with `ref`, `outcome`, `reason`, `issuer_kind`, and (after verification) `iss`, `sub`, `sa_uid`, `policy_uid`. The subject token is never logged: it is never a field, and errors from go-jose are wrapped without the token.
- **Enterprise audit**: The service publishes events through a `workloadidentity.AuditSink` interface (`ExchangeSucceeded`, `PolicyChanged`). OSS binds a no-op implementation through Wire, and Enterprise binds its audit logger in `pkg/extensions`.

## R17. Frontend structure

- **Decision**: Put new code in `public/app/features/serviceaccounts/workloadIdentity/`. It adds **Trust policies** and **Exchanges** sections/tabs to `ServiceAccountPage.tsx`, shown when `config.featureToggles.workloadIdentity && config.serviceAccountWorkloadIdentityEnabled`. Data fetching uses RTK Query (`createApi` + `createBaseQuery`, like `public/app/api/clients/*`), as AGENTS.md prefers, in `workloadIdentity/api.ts`. Components: `TrustPoliciesTable`, `TrustPolicyEditor` (preset picker, conditions editor, role mapping field, lifetime, JWKS paste for Kubernetes, unrestricted confirmation `ConfirmModal`), `CheckIssuerDrawer`, `CheckPolicyDrawer`, `ExchangesTable` + `ExchangeDetailsDrawer`, and an org toggle in the service accounts list page settings. All strings go through `t()`/`<Trans>`, with `make i18n-extract`. E2E selectors are added to `@grafana/e2e-selectors`.
- **PR split**: Following AGENTS.md, backend and frontend ship as separate PRs. The backend comes first, and the frontend PR only depends on the documented API contract.

## R18. Testing approach

- **Decision**:
  - Unit tests for each package: glob, owner pinning, role ceiling, matching and tie-breaks, error-description redaction, token sign/verify and domain separation, issuer cache refresh limits and the dialer blocklist (using `httptest.NewTLSServer` and a fake resolver). Time-dependent tests (TTL, 30-second refresh, 60-second revocation, leeway) use `testing/synctest`, as AGENTS.md requires.
  - SQL store tests: `TestIntegration*` for the store and migrations (they need the DB matrix), following `contribute/backend/style-guide.md`.
  - API integration tests under `pkg/tests/api/workloadidentity/` with a test OIDC issuer (an `httptest` TLS server that serves discovery+JWKS and signs tokens). They cover all user-story acceptance scenarios end to end through the real HTTP server.
  - Frontend: Jest + RTL for the editor validation, presets, unrestricted warning, and hiding the Exchanges and Tokens tabs; a Playwright e2e for create-policy → exchange history visible. Follow the `frontend-testing-strategy` skill.
