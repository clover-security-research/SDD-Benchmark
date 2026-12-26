# Phase 0 Research: Workload Identity for Service Accounts

**Feature**: `001-workload-identity` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point was decided here and is recorded as Decision / Rationale / Alternatives. Items marked **[review]** go beyond what the spec states or limit a spec requirement and should be confirmed by the PRD author and the identity and access team.

The spec's own "Decisions that differ from, or tighten, the PRD" were taken as given; the spec asks for them to be reviewed with the PRD author, and that review has not happened.

## Findings in the existing code

These are facts read from this checkout; the decisions below rest on them.

| Area | Finding | Where |
|------|---------|-------|
| Service-account token authentication | The `APIKey` client accepts any non-empty bearer token (`looksLikeApiKey`), priority 30, and rejects a request whose organization differs from the key's. It returns an identity with `FetchSyncedUser` and `SyncPermissions`. | `pkg/services/authn/clients/api_key.go` |
| Post-auth hooks | `FetchSyncedUserHook` (priority 100) loads the service account from the database on every request and sets `OrgRoles`, `IsDisabled`. A missing account fails authentication; a disabled one is refused after the hooks. `SyncPermissionsHook` runs at 120, the ID-token hook at 140. | `pkg/services/authn/authnimpl/registration.go`, `sync/user_sync.go`, `authnimpl/service.go` |
| Legacy permission evaluation | Permissions are assembled from the identity's basic role (cached per role and organization), team permissions and the user's direct permissions. The basic role comes from the identity, so changing `OrgRoles` before priority 120 changes the result. | `pkg/services/accesscontrol/acimpl/service.go` |
| AuthZ service path (`/apis`, delegated user permissions) | The RBAC AuthZ service resolves the basic role **from the database by user UID** and caches permissions keyed by user UID. It does not look at the role on the identity. It can run in-process or remotely; Zanzana can replace it. | `pkg/services/authz/rbac/service.go`, `pkg/services/authz/rbac.go` |
| Instance signing keys | `signingkeys.Service.GetOrCreatePrivateKey(prefix, ES256)` returns a key whose ID is `<prefix>-<YYYY-MM>-es256`; all public keys are served from one JWKS. ID tokens use prefix `id`, header `typ: jwt`. Only ES256 is supported. | `pkg/services/signingkeys/`, `pkg/services/auth/idimpl/signer.go` |
| Role mapping syntax | JWT sign-in evaluates `role_attribute_path` with `util.SearchJSONForStringAttr` (JMESPath). That helper returns an empty string for a non-string result. | `pkg/services/authn/clients/jwt.go`, `pkg/util/json.go` |
| Libraries already in `go.mod` | `go-jose/v4` (JWS/JWT/JWKS), `gobwas/glob`, `jmespath-community/go-jmespath`, `golang.org/x/time/rate`. | `go.mod` |
| Outbound destination checks | The provisioning app has a URL validator with an allowlist that blocks loopback, private, link-local and unspecified addresses. It validates before the request, not at connection time. | `apps/provisioning/pkg/repository/url_validator.go` |
| Rate limiting | A bounded, LRU, per-key token-bucket limiter with an optional trusted client-IP header exists for provisioning webhooks. | `pkg/registry/apis/provisioning/webhooks/ratelimit.go` |
| Service-account permissions | Managed permission levels are *Edit* (`read`, `write`) and *Admin* (plus `delete`, `permissions:read/write`). Fixed roles are declared in `manager/roles.go`. | `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`, `pkg/services/serviceaccounts/manager/roles.go` |
| Service-account deletion | There are several paths: the legacy store (`ServiceAccountDeletions`), the IAM API legacy store, and organization/user deletion. | `pkg/services/serviceaccounts/database/store.go`, `pkg/registry/apis/iam/legacy/service_account.go` |
| Request log | `contexthandler` adds `saTokenId` and `saTokenName` to the request logger from fields on `authn.Identity`. | `pkg/services/contexthandler/contexthandler.go` |
| Unauthenticated exchange precedent | The plugin token exchange registers a route outside sign-in, caps the body at 64 KiB and uses the socket peer address rather than forwarded headers. | `pkg/services/pluginsintegration/pluginauth/tokenexchange/service.go` |
| Configuration | `[service_accounts]` exists. `[azure] workload_identity_*` also exists and means something else. | `conf/defaults.ini` |
| Frontend | The service-account page is a Redux-connected page without tabs; tokens and permissions are sections. | `public/app/features/serviceaccounts/` |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. | — |

Not verified in this environment: the Go module cache is empty, so `authlib`'s verifiers could not be read and nothing was compiled. R5 does not depend on their behaviour and adds a test for it.

## R1. Where the code lives

- **Decision**: A new backend package `pkg/services/serviceaccounts/workloadidentity/` with sub-packages for the store, issuer keys, policy evaluation, exchange, token signing/validation and HTTP API. One new authn client, `pkg/services/authn/clients/workload_identity.go`, depends on a small validator interface. Frontend code is added under `public/app/features/serviceaccounts/`.
- **Rationale**: Follows the existing layout (`extsvcaccounts`, `secretscan` sit under `serviceaccounts`; authn clients sit in `authn/clients`). Wire provides the services.
- **Alternatives considered**: A new App SDK app under `apps/` with a Kubernetes-style API. Rejected: service accounts and their tokens are still served by the legacy API and SQL store; the exchange endpoint is not a resource API; it would add a second storage and authorization model to an already security-sensitive feature.

## R2. Storage

- **Decision**: Two SQL tables added through `pkg/services/sqlstore/migrations/`: `sa_trust_policy` and `sa_token_exchange` (see [data-model.md](./data-model.md)). The per-organization on/off switch is stored in the existing key-value store (`kvstore`, namespace `workloadidentity`, key `enabled`). Issuer keys are cached in memory per process and never written to the database. Workload tokens are not stored.
- **Rationale**: Matches how service-account tokens and SSO settings are stored; the key-value store already scopes by organization. Not storing tokens satisfies FR-029 without touching the *Tokens* list and keeps per-request database work down (FR-025).
- **Alternatives considered**: Unified storage resources (rejected with R1). Storing issued tokens in `api_key` (rejected: they would appear in the *Tokens* list and add a write per exchange and a read per request).

## R3. Workload token format and signing

- **Decision**: The token is `glwi_` followed by a compact JWS signed with ES256 by the instance signing-key service using the dedicated key prefix `workload-identity`. Header `typ` is `glwi+jwt`. Claims: `iss` (instance URL), `aud` = `grafana:workload-identity`, `sub` (service account UID), `jti`, `iat`, `exp`, organization ID, service account ID, policy UID, policy revision, role, and a fixed set of attribution values. Details in [contracts/workload-token.md](./contracts/workload-token.md).
- **Rationale**: The spec assumes reuse of the instance signing keys. A signed token needs no database lookup to authenticate. The prefix makes it recognisable to secret scanners (FR-014).
- **Alternatives considered**: An opaque random token stored hashed in a table (rejected: one more database read per request and a write per exchange; FR-025). A separate key store for this feature (rejected: duplicates key rotation and storage).

## R4. Authenticating requests that carry a workload token

- **Decision**: A new authn client, registered only when the feature is enabled on the instance and the `workloadIdentity` toggle is on. It tests for the `glwi_` prefix (in the same header forms the `APIKey` client reads) and has a priority ahead of `APIKey`; `APIKey.Test` returns false for that prefix. It verifies the token (R5), checks revocation state (R7), refuses a request whose organization (header, query or `/apis` namespace) differs from the token's, and returns a service-account identity with `FetchSyncedUser` and `SyncPermissions`, like `APIKey` does. No "last used" write is made.
- **Rationale**: Reusing the service-account identity and the existing hooks gives "every API route that accepts service-account tokens" (FR-023) without touching routes. When the feature is off, the client is absent and `APIKey` rejects the token as an invalid key (US7.3).
- **Alternatives considered**: Extending the `APIKey` client (rejected: mixes two credential types and their failure modes in one client).

## R5. Keeping workload tokens and other instance-signed tokens apart (FR-025)

- **Decision**: Validation accepts a token only if all hold: the `glwi_` prefix is present; the algorithm is ES256; `typ` is `glwi+jwt`; the key ID has the `workload-identity-` prefix and is found in the instance key set; `iss` equals the instance URL; `aud` is exactly `grafana:workload-identity`. The exchange endpoint refuses subject tokens that start with `glwi_` or whose issuer is the instance itself, and a trust policy cannot name the instance's own URL as issuer.
- **Rationale**: The instance publishes one key set for every purpose, so the key alone does not separate token kinds. Type, audience and key prefix each separate workload tokens from ID tokens independently. Tests will present an ID token and a plugin access token to the workload client, and a workload token (with and without the prefix) to the extended-JWT and ID-token verifiers, and expect refusal in every case.
- **Alternatives considered**: Relying on the prefix alone (rejected: the prefix is not signed).

## R6. Making the token's role effective everywhere

This is the main design risk. Two authorization paths exist and only one reads the role from the identity (see Findings).

- **Decision**:
  1. A post-auth hook registered between `FetchSyncedUserHook` (100) and the permission hooks (110, 120) sets the identity's role for workload identities to the lower of the token's role and the role just read from the database, and records whether the token's role is lower ("capped"). Legacy permission evaluation and the ID token then use the effective role. Lowering the service account's role takes effect on the next request.
  2. `authn.Identity` gets a workload-token field (token ID, policy UID, role, capped flag, attribution), in the same way it already has `ServiceAccountTokenID`; the conversion to `user.SignedInUser` carries it.
  3. The `authlib.AccessClient` and user-permissions client provided by `pkg/services/authz` are wrapped. For a workload identity that is not capped the wrapper passes through (the database role is the right one). For a capped identity it passes the effective role to the in-process RBAC service, which uses it instead of the stored basic role and includes it in its permission and denial cache keys. Where the engine cannot honour a role bound (remote AuthZ service, Zanzana as the engine) a capped identity is **denied**. An identity that claims workload authentication but does not expose the role bound is denied.
- **Rationale**: FR-006, FR-023 and US4.1 require that a token mapped to Viewer cannot write. Without step 3 such a token would have the service account's full role on every route authorized through the AuthZ service, and a cached Admin decision could be served to a Viewer token. Denying is the safe failure where the bound cannot be carried.
- **Consequence [review]**: With a remote AuthZ service or Zanzana as the engine, tokens whose mapped role is lower than the service account's role get 403 on routes authorized by that engine until the AuthZ request can carry a role bound (a change in `authlib`, outside this repository). Tokens that carry the service account's own role work everywhere. This limits US4 on those deployments and must be resolved before general availability.
- **Alternatives considered**: Only overriding the identity's role (rejected: leaves the AuthZ path at the full role). Mapping roles to separate service accounts (rejected: contradicts US4). Changing the AuthZ protocol now (rejected: `authlib` lives in another repository).

## R7. Stopping issued tokens within one minute (FR-024)

- **Decision**: Three sources, none adding a per-request database query beyond what a service-account token costs today:
  - *Service account deleted, disabled or role lowered*: already read on every request by `FetchSyncedUserHook`; effective immediately.
  - *Policy disabled or deleted, organization switch off*: the validator keeps an in-memory entry per policy UID (exists, enabled, owner, revision) and per organization (enabled), each reloaded from the database at most every 30 seconds, with concurrent loads collapsed. A token is refused when its policy is missing, disabled, owned by a different service account or organization than the token says, or when the organization switch is off.
  - *Instance switch or toggle off*: the client is not registered.
- **Rationale**: A 30-second refresh on every node gives the one-minute bound without cross-node invalidation. A service-account token costs one key lookup and one user query per request; a workload token costs the user query plus, amortised, far less than one query (SC-005).
- **Decision [review]**: The token carries the policy's *revision*, which increases whenever issuer, audience, conditions, role mapping or the pasted key set change. A token with an older revision is refused. The spec only requires this for disable and delete; without it, removing a compromised repository from a policy would leave that repository's tokens valid for up to 12 hours. Workloads simply exchange again.
- **Alternatives considered**: A revocation list in the remote cache (rejected: more moving parts, same bound). Checking the policy in the database on every request (rejected: FR-025).

## R8. Verifying presented tokens (FR-012)

- **Decision**: `go-jose/v4` with an explicit algorithm list: RS256/384/512, PS256/384/512, ES256/384/512, EdDSA. `none` and HS* are not in the list. Keys come only from the policy's key source: the shared per-issuer cache, or the policy's own pasted key set. Header parameters that carry or point to keys (`jwk`, `jku`, `x5u`, `x5c`) are ignored. `exp` is required; `exp`, `nbf` and `iat` are checked with 60 seconds' leeway. Audience is compared for exact equality with one of the token's values. Issuer is compared as an exact string. Presented tokens above 16 KiB and request bodies above 64 KiB are refused.
- **Rationale**: The spec's rules, with the library already used for JWT sign-in.
- **Per-policy authenticity**: A token counts as verified *for a policy* only when that policy's own key source verifies it. Error detail, history records and matching use only policies for which the token is verified. This keeps a pasted key set from influencing anything outside its policy (FR-010), including what another party's error message reveals.
- **Alternatives considered**: Reusing `pkg/services/auth/jwt` (rejected: it is configured from one static `[auth.jwt]` section and allows shared-secret algorithms).

## R9. Issuer discovery, key cache and outbound restrictions (FR-018 to FR-021)

- **Decision**:
  - Built-in key locations for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`). Other issuers: `<issuer>/.well-known/openid-configuration`, accepted only if its `issuer` equals the policy's issuer exactly, then its `jwks_uri`.
  - A dedicated HTTP client: HTTPS only (including `jwks_uri` and redirects), at most 3 redirects, no proxy from the environment, 5 seconds per fetch, response limits of 64 KiB (discovery) and 512 KiB (keys), no cookies, no credentials.
  - The destination check runs in the dialer's `Control` function on the address actually being connected to, so it covers every redirect and every resolved address and is not defeated by a name that resolves differently between check and connection. Blocked unless permitted: loopback, private (RFC 1918, IPv6 unique local), link-local (including `169.254.169.254`), carrier-grade NAT, unspecified, multicast, and IPv4-mapped forms of these. The operator permits destinations with a list of host names and CIDR ranges.
  - Cache per issuer string: discovery metadata and keys, 15 minutes by default. An unknown key ID triggers one refresh, at most once per 30 seconds per issuer, with concurrent callers sharing one fetch. Failures are cached for 30 seconds.
  - The exchange endpoint looks up enabled policies by the token's issuer **before** any fetch; no policy means no fetch.
  - Check issuer returns parsed metadata and key descriptions (key ID, type, algorithm, use) on success; on failure a failure kind (`dns`, `connect`, `tls`, `http_status` with the status code, `invalid_metadata`, `invalid_keys`, `not_permitted`, `timeout`, `too_large`, `redirect`) and nothing from the response body.
- **Rationale**: FR-020 and FR-021. A check before the request alone (as in the provisioning validator) leaves redirects and DNS changes uncovered.
- **Consequence**: Installations that reach the internet only through an HTTP proxy cannot fetch issuer keys at preview; they can use pasted key sets for Kubernetes. Recorded in the docs task.
- **Alternatives considered**: The shared outbound HTTP client provider (rejected: follows redirects anywhere and honours proxies, and has no destination policy).

## R10. Trust policy rules

- **Decision**:
  - Conditions name top-level claims. Operators: `equals`, `in`, `glob` (`gobwas/glob`, no separators, whole value, case-sensitive; compiled when the policy is saved). A missing claim never matches. Text, number and boolean values are compared in text form; arrays and objects are compared as compact JSON.
  - Limits: 20 policies per service account; 20 conditions per policy; 50 values per `in`; 256 characters per value; role mapping 1,024 characters; pasted key set 64 KiB, at most 20 keys, public keys only.
  - Shared public issuers (FR-009) are recognised by issuer URL, ignoring the chosen preset. A policy on one must contain at least one condition on an ownership claim — GitHub: `repository`, `repository_owner`, `repository_id`, `repository_owner_id`, `sub`; GitLab.com: `project_path`, `namespace_path`, `project_id`, `namespace_id`, `sub` — using `equals`, `in`, or a `glob` whose pattern fixes the owner (a literal prefix up to and including the first `/` after the owner name; for `sub`, the literal `repo:<owner>/` or `project_path:<group>/`).
  - Pasted key sets are allowed only for the Kubernetes kind and never for a shared public issuer.
  - The issuer cannot be the instance's own URL. The audience cannot be empty.
  - Trust policies cannot be added to externally managed (plugin) service accounts.
- **Rationale**: Each rule closes a way to make a policy wider than its author intends, or to verify a public issuer's tokens with keys the policy author supplied.
- **Alternatives considered**: Claim paths into nested objects (rejected for preview: the presets need only top-level claims).

## R11. Role mapping (FR-006)

- **Decision**: Evaluate the expression with the same JMESPath engine as JWT sign-in, but look at the raw result: no result or an empty string means "no mapping" and the service account's role is used; `Viewer`, `Editor` or `Admin` is used after taking the lower of it and the service account's role; anything else (another string, including `GrafanaAdmin` and `None`, or a non-string value) or an evaluation error fails the exchange. The expression is compiled when the policy is saved.
- **Rationale**: The existing helper turns a non-string result into an empty string, which would silently give the service account's full role where FR-006 requires failure.

## R12. Exchange endpoint (FR-011 to FR-017)

- **Decision**: `POST /api/workload-identity/token`, form-encoded, RFC 8693 (`grant_type`, `subject_token`, `subject_token_type`), with two extension parameters: `service_account` (UID) and `lifetime` (seconds). No session and no Grafana credential; outside sign-in and not subject to CSRF checks that depend on a session. Contract in [contracts/token-exchange.md](./contracts/token-exchange.md).
- **Order of work**: instance and toggle check → limiter for unverified requests → size and form checks → read issuer and key ID without trusting them → candidate policies (enabled, issuer equal, organization switch on, service account not disabled; restricted to the named service account when one is named) → signature per key source → time and audience checks → limiter per issuer and subject → conditions and selection → role → sign → record, log, count.
- **Selection**: as FR-013. Without a named service account, matches on more than one service account fail with a request to name it.
- **Disclosure**: as FR-015, with two additions. (a) Naming a service account that does not exist, is in an organization with the feature off, or has no enabled policy for the token's issuer returns the same generic answer as "no policy accepted" and writes no history, so the endpoint does not confirm service account UIDs. (b) Detail is given only for policies for which the token is verified (R8).
- **Rate limits (FR-016)**: In memory, per process, bounded maps with least-recently-used eviction. Verified tokens: per issuer and subject, default 600 per minute. Unverified requests: per client address — the socket peer by default, or a header named by the operator when Grafana runs behind a trusted proxy that sets it — plus one process-wide ceiling for unverified requests. HTTP 429 with `Retry-After`.
- **Consequence**: Limits are per Grafana process; with N processes the effective limit is up to N times the setting.
- **Alternatives considered**: Putting the service account in RFC 8693's `resource` or `audience` (rejected: `resource` must be a URI and `audience` already has a meaning on the presented token; a named extension parameter is harder to misuse). A limiter in the remote cache (rejected for preview: adds a cache round trip to an unauthenticated endpoint).

## R13. Exchange history (FR-026 to FR-028)

- **Decision**: One row per verified exchange for a service account. Stored: time, policy, outcome, reason code, per-check detail (expected and actual), the token's claims (each value cut to 256 characters, whole document at most 8 KiB), and for successes the issued token's ID, role and expiry. Neither token is stored, in any form. Retention is separate per outcome: the newest *N* successes and the newest *N* failures per service account (*N* = history size, default 500); the list returns the newest 500 overall. A background job prunes every 10 minutes and removes rows and policies whose service account no longer exists.
- **Bounding failure writes [review]**: Failure rows for one service account pass a per-service-account budget (30 per minute per process) and identical failures (same policy, reason and subject) within a minute are written once. Beyond that, failures go to the log and metrics only.
- **Rationale**: Anyone with an account on a trusted public platform can produce authentic tokens under many subjects and name a victim's service account; the per-subject limit alone would not bound the rows written. Separate retention keeps failures from displacing successes.
- **Alternatives considered**: One shared limit of 500 with failures pruned first (rejected: a burst between prunes could still exceed it and the rule is harder to state).

## R14. Permissions (FR-031 to FR-033)

- **Decision**: New actions `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write`, scoped like other service-account actions (`serviceaccounts:id:<id>`), and `serviceaccounts.workloadidentity:write` (no scope) for the organization switch. Read is added to the managed *Edit* and *Admin* levels, write to *Admin* only. The fixed roles `fixed:serviceaccounts:reader` (read) and `fixed:serviceaccounts:writer` (read, write, organization switch) get the new actions, so organization admins have them. Every handler resolves the service account from the URL within the caller's organization, authorizes against it, and the store filters every statement by organization, service account and policy UID together.
- **Rationale**: FR-031 and FR-032. Existing managed permissions are stored as action rows, so existing *Edit*/*Admin* grants need the new actions added: a migration adds them for existing grants.
- **Alternatives considered**: Reusing `serviceaccounts:write` (rejected: *Edit* holders have it, and the spec reserves policy changes for *Admin*).

## R15. Feature gating and configuration (FR-034)

- **Decision**: Toggle `workloadIdentity` (experimental, identity and access team). New section `[service_accounts.workload_identity]`: `enabled` (false), `max_token_lifetime` (12h), `jwks_cache_ttl` (15m), `exchange_rate_limit_per_minute` (600), `exchange_history_size` (500), `allowed_private_issuer_destinations` (empty), `client_ip_header` (empty). Both the setting and the toggle must be on. When off, routes are not registered (404) and the authn client is absent. Contract in [contracts/configuration.md](./contracts/configuration.md).
- **Rationale**: The section name sits beside `[service_accounts]` and avoids confusion with `[azure] workload_identity_*`.

## R16. Observability (FR-030)

- **Decision**: Metrics registered with `promauto.With(reg)`, full names written out, per `contribute/backend/instrumentation.md`:
  - `grafana_workload_identity_exchanges_total{issuer_kind, outcome}`
  - `grafana_workload_identity_exchange_duration_seconds{outcome}`
  - `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind, reason}`
  - `grafana_workload_identity_tokens_issued_total{role}`

  `issuer_kind` is one of the five kinds or `unknown`; `outcome` and `reason` are fixed lists. Nothing from a token is used as a label value. Every exchange is logged with a reference ID; tokens are never logged. Requests made with a workload token carry `wiTokenId`, `wiPolicy` and the attribution values (`repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`) in the request logger; values are cut to 128 characters and stripped of control characters when the token is issued and again when logged.
- **Audit**: The package defines a recorder interface for successful exchanges and policy changes with a no-op implementation in OSS, provided through Wire so Enterprise can replace it.

## R17. Frontend (FR-003, FR-004, FR-008, FR-033, FR-035)

- **Decision**: In `public/app/features/serviceaccounts/`: a *Trust policies* section below *Tokens*, an editor with preset picker, live condition preview, Check issuer and Check policy, and an *Exchanges* tab on the service-account page. Data fetching with RTK Query. The organization switch goes on the service accounts list page. Everything is shown only when the toggle is on and `GET /api/org/workload-identity` reports the feature available; that response also supplies the default audience and lifetime ceiling, so the boot configuration is not changed. Presets live in the frontend; the backend enforces the rules regardless of preset.
- **Rationale**: Repository conventions (RTK Query for new data fetching, function components, `useStyles2`, i18n through `@grafana/i18n`). Frontend and backend ship as separate pull requests, backend first.

## R18. Testing approach

- **Decision**: Go unit tests beside each package, using `testing/synctest` for everything time-based (cache lifetimes, refresh spacing, limiter refill, revocation delay, token expiry). `TestIntegration*` tests for the SQL store and migrations. HTTP tests for the management API and the exchange endpoint with a local test issuer. Authn client tests modelled on `api_key_test.go`. Frontend tests with Jest and React Testing Library following the `frontend-testing-strategy` skill. A security test list mapped to SC-007 is in [quickstart.md](./quickstart.md).

## R19. Constitution

- **Decision**: The constitution file is the unfilled template, so it defines no gates. The plan uses the repository's `AGENTS.md` principles as its gates.
- **Rationale**: Inventing a constitution is the job of `/speckit-constitution`, not of this step.

## Open items carried forward

1. Role-capped tokens on remote AuthZ or Zanzana are denied (R6). Needs an `authlib` change before general availability.
2. Policy edits revoke issued tokens through the revision (R7). Goes beyond the spec.
3. Failure-history write budget (R13). Value of 30 per minute is a chosen default.
4. No outbound proxy support for issuer fetches (R9).
5. Rate limits are per process (R12).
6. Verify at implementation that the signing-key service still serves last month's public key after a month change, so that tokens issued just before it keep working.
7. The spec's ten deviations from the PRD remain unreviewed by the PRD author.
