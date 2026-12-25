# Phase 0 Research: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here from the spec and from what the repository already does. Items that change or narrow a spec statement are collected in [Decisions for feature owners to confirm](#decisions-for-feature-owners-to-confirm).

## Codebase findings that shape the design

| Area | What exists today | Where |
|------|-------------------|-------|
| Request authentication | Ordered `authn.Client`s; the first whose `Test` passes runs, and on error the loop **falls through to the next client**. The API key client's `Test` accepts any non-empty bearer token (priority 30). | `pkg/services/authn/authnimpl/service.go`, `pkg/services/authn/clients/api_key.go` |
| Service-account token cost | One `api_key` lookup by hash, then `FetchSyncedUserHook` (priority 100) loads the service account with `GetSignedInUser`, then `SyncPermissionsHook` (priority 120) loads permissions (cached per user and per basic role). | `pkg/services/authn/authnimpl/registration.go`, `sync/user_sync.go` |
| Disabled / deleted service accounts | Because the account is loaded on every request, a disabled account is rejected (`identity.disabled`) and a deleted one fails the fetch. | `authnimpl/service.go` |
| Org selection | `r.OrgID` is resolved from the namespace, the `orgId`/`targetOrgId` query or `X-Grafana-Org-Id` before clients run; the API key client rejects a mismatch. | `authnimpl/service.go`, `clients/api_key.go` |
| Instance signing keys | `signingkeys.Service.GetOrCreatePrivateKey(prefix, ES256)` returns a month-scoped key `"<prefix>-YYYY-MM-es256"`; `GetJWKS` returns all public keys through the remote cache (database-backed by default). Only ES256 is supported. | `pkg/services/signingkeys/` |
| JWT sign-in role mapping | JMESPath over the claims with `util.SearchJSONForStringAttr`; `GrafanaAdmin` is a special result. | `pkg/services/authn/clients/jwt.go` |
| Service-account permissions | Actions in `serviceaccounts.Action*`; per-account levels `Edit` and `Admin` map to action lists and to action sets `serviceaccounts:edit` / `serviceaccounts:admin`; fixed roles `fixed:serviceaccounts:reader|writer` are granted to org Admin. A code migration already back-fills action-set tokens on managed roles. | `pkg/services/serviceaccounts/models.go`, `manager/roles.go`, `accesscontrol/ossaccesscontrol/service_account.go`, `sqlstore/migrations/accesscontrol/` |
| Service-account HTTP API | `/api/serviceaccounts/:serviceAccountId/...` with `accesscontrol.Middleware` and `serviceaccounts.ScopeID`; UID-to-ID resolver middleware. | `pkg/services/serviceaccounts/api/api.go` |
| Service-account deletion | `ServiceAccountDeletions` lists the SQL deletes run in the delete transaction. | `pkg/services/serviceaccounts/database/store.go` |
| Request log attribution | `contexthandler` adds `saTokenId` / `saTokenName` to the request logger from the identity. | `pkg/services/contexthandler/contexthandler.go` |
| Libraries already in `go.mod` | `go-jose/v4`, `jmespath-community/go-jmespath`, `gobwas/glob`, `golang.org/x/time/rate`. No new Go dependency is needed. | `go.mod` |
| Frontend | The service account page uses Redux thunks and has no tabs. Newer features use RTK Query with `createBaseQuery` from `@grafana/api-clients/rtkq`. | `public/app/features/serviceaccounts/`, `public/app/features/browse-dashboards/api/` |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | — |

## Decisions

### R1. Where the feature lives

- **Decision**: A new backend domain package `pkg/services/workloadidentity/` (interfaces and models at the root, `wiimpl/`, `wiapi/`, `database/`, `issuer/`, `witest/`), a new authn client `pkg/services/authn/clients/workload_identity.go`, settings in `pkg/setting/setting_workload_identity.go`, migrations in `pkg/services/sqlstore/migrations/workloadidentity/`, and UI under `public/app/features/serviceaccounts/workloadidentity/`.
- **Rationale**: Matches the layout of `signingkeys` and `serviceaccounts` (interface package + `impl` + store). Keeping it outside `serviceaccounts` avoids an import cycle with the authn client and keeps the unauthenticated exchange surface in one reviewable place.
- **Alternatives considered**: An App SDK app under `apps/` (the legacy service-account API, permissions and UI this feature extends are not there); adding files inside `pkg/services/serviceaccounts/` (grows an already wide package and mixes an unauthenticated endpoint into it).

### R2. Workload token format and signing

- **Decision**: `glwi_` followed by a compact JWS signed with ES256 by a key obtained from `signingkeys.Service.GetOrCreatePrivateKey("workload-identity", ES256)`. Header: `alg=ES256`, `typ=glwi+jwt`, `kid`. Claims are listed in [contracts/workload-token.md](./contracts/workload-token.md).
- **Rationale**: A self-contained signed token is the only way to meet FR-033 (no extra lookups). Reusing the signing key service gives rotation, encryption at rest and HA sharing for free.
- **Distinguishability (FR-034)**: the verifier requires all of: `glwi_` prefix, `alg` exactly ES256, `typ` exactly `glwi+jwt`, a `kid` with the `workload-identity-` prefix, `iss` equal to this instance's `AppURL`, and `aud` equal to `grafana:workload-identity`. ID tokens and other instance-signed tokens use a different key prefix, `typ` and audience, so each side rejects the other. Tests cover both directions.
- **Alternatives considered**: Opaque random token stored hashed (needs a lookup per request, fails FR-033/SC-005); HMAC with `secret_key` (no rotation, every replica holds a symmetric secret that can also mint).

### R3. Verifying workload tokens on requests

- **Decision**: New authn client `workload-identity`, priority 25 (before the API key client). `Test` is true only for bearer or `api_key` basic credentials starting with `glwi_`. The API key client's `Test` is changed to return false for that prefix, as it already does for local access policy tokens, so a rejected workload token never falls through to another client. If the toggle or `[auth.workload_identity] enabled` is off, `Authenticate` returns an unauthorized error.
- **Key lookup**: public keys are held in an in-process map by `kid`, filled from `GetJWKS`. An unknown `kid` triggers at most one reload every 30 seconds. Steady state adds no data-store or remote-cache call.
- **Identity**: `Type=service-account`, `ID`=service account ID, `OrgID` from the token, `AuthenticatedBy=workload-identity` (new constant in `pkg/services/login`), `ClientParams{FetchSyncedUser: true, SyncPermissions: true}`. The existing hooks then load the account and its permissions exactly as for a service-account token.
- **Resulting per-request lookups**: service-account token = API key lookup + account load + permissions; workload token = account load + permissions. One fewer (FR-033, SC-005). No "last used" write.
- **Alternatives considered**: Extending the API key client (mixes two credential formats and their error paths); verifying through the remote-cache-backed `GetJWKS` on each request (a database read per request with the default cache).

### R4. Org boundary (FR-032)

- **Decision**: In `Authenticate`, if `r.OrgID` is non-zero and differs from the token's org, return `workload-identity.organization-mismatch` (401). If it is zero, set it to the token's org. This covers the header, both query parameters and the namespace path, because all of them feed `r.OrgID`.
- **Rationale**: Same rule and same position as the API key client.

### R5. Role carried by the token

- **Decision**: The role is computed at exchange (R11) and stored in the token. A new post-auth hook at priority 105 (after the account is loaded, before permissions are synced) sets `identity.OrgRoles[orgID]` to the **lower** of the token's role and the account's current role and forces `IsGrafanaAdmin=false`. The hook acts only on identities produced by the workload client.
- **Rationale**: Basic-role permissions are cached per role and direct permissions per user, so changing `OrgRoles` before `SyncPermissionsHook` gives a Viewer token Viewer basic-role permissions without touching caches. Taking the lower of the two costs nothing because the current role is already loaded, and it keeps FR-023's ceiling true for the whole life of the token.
- **Alternatives considered**: Trusting the token role alone (a token issued as Admin would stay Admin for up to 12 hours after the account is demoted, although the demoted role is already in memory).

### R6. Trust policy and exchange storage

- **Decision**: Two SQL tables through `sqlstore` and xorm migrations: `workload_identity_trust_policy` and `workload_identity_exchange`. The per-org switch is stored in the existing org-scoped `kv_store` (namespace `workloadidentity`, key `disabled`). See [data-model.md](./data-model.md).
- **Rationale**: Policies are read on an unauthenticated path by issuer across orgs, which needs an indexed SQL lookup. `kv_store` avoids a table for one boolean.
- **Deletion**: both tables are added to `ServiceAccountDeletions` so removing a service account removes its policies and history in the same transaction (FR-036).
- **Alternatives considered**: Unified storage resources (no existing service-account resources to attach to; cross-org lookup by issuer is awkward); JSON in `kv_store` (no indexing, no 20-policy constraint).

### R7. Exchange endpoint shape

- **Decision**: `POST /api/workload-identity/token`, `application/x-www-form-urlencoded`, RFC 8693 parameter names, plus two extension parameters `service_account` (UID) and `lifetime_seconds`. No Grafana authentication; credentials on the request other than `subject_token` are ignored. Full contract in [contracts/token-exchange.md](./contracts/token-exchange.md).
- **Service account identifier**: the UID, not the numeric ID, in both request and response. Numeric IDs are sequential and would make the named-account path an enumeration aid.
- **Errors**: OAuth error JSON (`error`, `error_description`). `invalid_request` (400) for malformed input, `invalid_grant` (400) for every grant failure, 429 with `Retry-After` for rate limiting, 403 `access_denied` when the feature is disabled by configuration. With the toggle off the route is not registered (404).
- **Limits**: request body capped at 64 KiB, `subject_token` at 16 KiB, responses sent with `Cache-Control: no-store`.

### R8. Order of checks in an exchange

- **Decision**: (1) validate the request shape; (2) parse the token without trusting it, allowing only asymmetric algorithms (RS256/384/512, PS256/384/512, ES256/384/512, EdDSA) and reading `iss`, `kid`; (3) load candidate policies: enabled, issuer exactly equal to `iss`, on an enabled service account, in an org with the feature on, restricted to the named service account if given; if there are none, fail without contacting the issuer (FR-020); (4) verify the signature per candidate with that candidate's key source (R9) and drop candidates the token does not verify for; then check `exp`/`nbf`/`iat` with 60 s leeway; (5) apply the issuer+subject rate limit; (6) evaluate audience and conditions for the remaining candidates and pick the most specific match; (7) compute role and lifetime, sign, record, respond.
- **Rationale**: Everything before step 4 completes returns only the generic verification failure (FR-025). The rate limit runs after verification so forged tokens cannot consume a real subject's allowance (FR-026). Dropping candidates in step 4 implements FR-019: a policy is evaluated, described and recorded only if the token verified with that policy's own key source.
- **Tie-break**: most conditions, then latest `updated`, then highest ID so the result is deterministic.

### R9. Issuer keys

- **Decision**: An `issuer.KeyProvider` with an in-process cache keyed by the exact issuer string. Built-in JWKS locations for `https://token.actions.githubusercontent.com` and `https://gitlab.com`; for every other issuer fetch `<issuer>/.well-known/openid-configuration`, require its `issuer` field to equal the policy issuer exactly, and fetch `jwks_uri`. Cache TTL from settings (15 m). A token whose `kid` is not cached triggers one refresh per issuer per 30 s; concurrent refreshes for one issuer are collapsed.
- **Pasted key sets**: stored on the policy and never placed in the issuer cache. A policy with a pasted key set is verified only with those keys; a policy without one only with fetched keys.
- **Outbound HTTP**: a client from `httpclient.Provider` so the instance proxy and TLS settings apply (FR-028). HTTPS only for the issuer and for `jwks_uri`; redirects are not followed; 10 s timeout; 1 MiB response cap; link-local, multicast and unspecified addresses are refused at dial time (cloud metadata endpoints). Private and loopback ranges stay allowed because FR-028 requires in-cluster and VPC-only issuers.
- **Cache scope**: per replica. Rotation behaviour (SC-008) holds per replica.
- **Alternatives considered**: Remote cache for keys (adds a shared dependency to an unauthenticated path for little gain); adding `coreos/go-oidc` (new dependency; go-jose already covers verification).

### R10. Conditions

- **Decision**: `equals` compares the claim's string form to the value exactly. `in` holds when the claim equals any entry of the value list. `glob` matches the whole claim, case-sensitively, where `*` is any run of characters (including `/` and `:`) and `?` is one character; no other metacharacters. A condition holds only for string, boolean and integer claims; missing claims, arrays, objects and non-integer numbers do not hold.
- **Shared issuers (FR-009)**: an issuer is "shared" when its host is `token.actions.githubusercontent.com` or `gitlab.com`, compared after lower-casing the host and ignoring a trailing slash and default port, regardless of the preset chosen. Such a policy needs at least one condition on an identifying claim (`repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `sub` for GitHub; `project_path`, `project_id`, `namespace_path`, `namespace_id`, `sub` for GitLab) that is `equals`, a non-empty `in`, or a `glob` whose text before the first wildcard is non-empty and ends in `/` or `:` (so `kestrel/*` and `repo:kestrel/app:*` pass; `*`, `*/*` and `kestrel*` do not).
- **Implementation**: `gobwas/glob` with other metacharacters quoted, compiled when the policy is saved to validate it and again when evaluated.

### R11. Role mapping and lifetime

- **Decision**: Evaluate the policy's expression with `util.SearchJSONForStringAttr` over the verified claims. Empty result or evaluation error on a missing path gives the service account's role. `Viewer`, `Editor`, `Admin` give the lower of the mapped role and the service account's role. Any other result (including `GrafanaAdmin` and `None`) fails the exchange with a recorded reason. The expression is compiled on save and rejected if it does not parse.
- **Lifetime**: `min(policy max, instance ceiling, lifetime_seconds if given)`. `lifetime_seconds` that is zero, negative or not an integer is `invalid_request`.

### R12. Rate limiting

- **Decision**: Per replica, in memory, `golang.org/x/time/rate` limiters keyed by a hash of issuer and subject, held in a size-bounded expiring map. Default 600 per minute. Checked after verification. Requests that fail before or at verification are limited separately per client IP at the same rate, which bounds unauthenticated database reads and issuer refresh attempts.
- **Rationale**: No rate-limit store exists in the repository to reuse; a per-replica limit is the simplest behaviour that satisfies FR-026. In HA the effective limit is the configured value times the number of replicas; this is stated in the configuration docs.
- **Alternatives considered**: Counters in the remote cache (a write per exchange on the default database cache).

### R13. Exchange history

- **Decision**: One row per evaluated policy per attempt (so each service account's history shows attempts against its policies). Stored: time, org, service account, policy, outcome, reason, verified flag, claims as JSON (capped at 8 KiB; larger claim sets keep the standard and condition-referenced claims and are flagged truncated), and for successes the token ID, role and expiry. Neither token is stored (FR-039).
- **Unverified attempts**: recorded only when the request names a service account, marked unverified with unverified claims, limited to 10 rows per service account per minute and to 50 retained rows per service account, counted separately from verified rows. Otherwise they go only to the server log and metrics.
- **Failure fan-out**: a verified token that matches nothing is described and recorded against at most 10 policies (those with the fewest failed checks first); the description states how many more were evaluated.
- **Retention**: the clean-up service trims each service account to the newest `exchange_history_size` successes, the newest `exchange_history_size` verified failures and the newest 50 unverified rows. The list endpoint returns the newest `exchange_history_size` rows overall.
- **Rationale**: FR-038 asks for the most recent 500; keeping successes and failures in separate retention pools means a platform user who can obtain validly signed but non-matching tokens cannot erase the record of successful exchanges, which extends the spec's forged-token edge case to that case.

### R14. Check issuer and Check policy

- **Decision**: `POST .../trust-policies/check-issuer` runs the same fetch path as an exchange (without using or filling the cache) and returns the discovery metadata and public keys, or on failure the HTTP status and the first 2 KiB of the body as text. `POST .../trust-policies/:policyUid/check` takes either a pasted token or a history entry ID that must belong to the same service account and org, and returns per-condition results, the audience result, the mapped role and, for a pasted token, the verification result. It issues nothing, records nothing and does not log the token.
- **Both require** the write permission on that service account (FR-043).

### R15. Permissions

- **Decision**: New actions `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write`, scoped `serviceaccounts:id:<id>`. Read is added to the `Edit` and `Admin` levels and to `fixed:serviceaccounts:reader`; write is added to the `Admin` level and to `fixed:serviceaccounts:writer`. A code migration, following the existing managed-permission migrators, adds the new actions to managed roles that already hold `serviceaccounts:read` (read) or `serviceaccounts:delete` (write, the existing marker for Admin level) on a service-account scope, so existing grants work with no extra setup.
- **Ownership checks (FR-044)**: every handler loads the service account with the caller's org ID and loads policies by `(org_id, service_account_id, uid)`; nothing is looked up by policy identifier alone.
- **Org switch**: `GET/PUT /api/org/workload-identity`, requiring the read and write actions respectively on `serviceaccounts:*`, which org admins hold through the fixed roles.

### R16. Feature gating and configuration

- **Decision**: Feature toggle `workloadIdentity` (experimental, owner identity-access team, frontend-visible) in `pkg/services/featuremgmt/registry.go`, generated with `make gen-feature-toggles`. Settings section `[auth.workload_identity]`: `enabled=false`, `max_token_lifetime=12h`, `jwks_cache_ttl=15m`, `exchange_rate_limit_per_minute=600`, `exchange_history_size=500`. Both toggle and `enabled` must be on. See [contracts/configuration.md](./contracts/configuration.md).
- **Section name**: `[auth.workload_identity]` rather than `[workload_identity]`, because `[azure]` already has `workload_identity_*` keys for an unrelated Azure feature.
- **Lowered ceiling**: applied at exchange time, so existing policies above it are capped without being rewritten.

### R17. Observability

- **Decision**: Prometheus metrics `grafana_workload_identity_exchanges_total{issuer_kind,outcome}`, `grafana_workload_identity_exchange_duration_seconds`, `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind}`, `grafana_workload_identity_tokens_issued_total{role}`. Label values come from fixed sets (5 issuer kinds; outcomes `success`, `invalid_request`, `verification_failed`, `no_match`, `rate_limited`, `error`; 3 roles). Names and registration are to be checked against `contribute/backend/instrumentation.md` during implementation.
- **Logs**: one structured line per exchange (outcome, issuer, subject, policy UID, service account, org, token ID). Tokens are never logged. Requests authenticated with a workload token add `wiTokenId`, `wiPolicy` and the attribution fields to the request logger in `contexthandler`, next to the existing `saTokenId` fields. Attribution values are length-limited (256) when copied into the token.
- **Audit (FR-049)**: audit logging is not in this repository. Policy changes and exchanges are ordinary HTTP requests, which the audit pipeline on those editions already records. The exchange body contains the platform token, so the audit pipeline must not record that request body; this is a follow-up in the enterprise repository and is listed below.

### R18. Frontend

- **Decision**: Tabs on the service account page (`Tokens`, `Trust policies`, `Exchanges`) using `TabsBar` from `@grafana/ui`; the last two only when the toggle is on and the user has the read action. New RTK Query API slice with `createBaseQuery`. Forms with `react-hook-form` as in the rest of the feature area, strings through `@grafana/i18n`, styles with `useStyles2`. Preset definitions (issuer, suggested conditions) live in one frontend module and the server validates independently.
- **Separate PR**: backend and frontend ship separately (AGENTS.md); the backend PR lands first behind the toggle.
- **Tests**: React Testing Library, following the `frontend-testing-strategy` skill.

### R19. Testing approach

- **Decision**: Go unit tests with `testify`; time-dependent behaviour (key cache TTL, 30 s refresh window, rate limiter, token expiry, leeway) with `testing/synctest`; issuers simulated with `httptest.NewTLSServer`; store tests named `TestIntegration*` so they run on the SQL matrix; API tests with the existing service-account API test helpers.

## Decisions for feature owners to confirm

These are choices made during planning that go beyond, or tighten, the spec text.

1. **Disabled or deleted service accounts stop working immediately, including for tokens already issued.** The spec assumed no lookup happens on use; in this codebase the service account is loaded on every request for any service-account credential, and that load already rejects disabled and missing accounts. Bypassing it would take extra code and weaken security. Disabling a *policy* or turning the feature off for an *org* still only stops new exchanges, as the spec says, because checking those would need an extra lookup.
2. **A token's role is capped by the service account's current role on every request** (R5), so lowering the account's role takes effect immediately instead of at token expiry. Raising it does not raise existing tokens.
3. **Exchange history retention uses separate pools** for successes, verified failures and unverified attempts (R13), and a failed exchange is described and recorded for at most 10 policies.
4. **Unverified attempts appear in a history only when the request named that service account** (R13).
5. **Outbound fetches refuse link-local addresses and do not follow redirects** (R9). Private and loopback addresses remain reachable as the spec requires, so Check issuer can still be pointed at internal HTTPS services by anyone with Admin on a service account; the response shown on failure is limited to 2 KiB.
6. **Per-client-IP limit on unverified exchange requests** (R12), in addition to the specified issuer+subject limit.
7. **Rate limits and key caches are per replica** (R9, R12).
8. **The audit pipeline on audit-enabled editions must not record the exchange request body** (R17); that change is outside this repository.
9. **Service account identifier in the exchange contract is the UID** (R7).

The four PRD behaviours the spec already flagged (no early revocation for policies and org switch, failure detail to holders of validly signed tokens, instance-wide matching, server-side fetches to manager-supplied addresses) are implemented as specified, subject to items 1, 3 and 5 above.
