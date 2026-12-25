# Research: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings come from reading this repository at `688b14290a6` and the pinned `authlib`, `go-jmespath` and `centrifuge` sources. Nobody was available for questions, so each open point was decided here.

## R1. Where the feature lives

- **Decision**: A new package tree, `pkg/services/workloadidentity`, using the legacy SQL store and `/api` routes, wired next to service accounts. Policies are not a Kubernetes-style resource in this release.
- **Rationale**: Service accounts, tokens and their permissions are managed through `/api/serviceaccounts` and `pkg/services/serviceaccounts`. The service account page uses that API. Permissions are scoped by `serviceaccounts:id:<id>`.
- **Alternatives considered**: An App SDK resource under `iam.grafana.app` (that API is still behind flags, and the exchange needs indexed cross-org lookup by issuer); adding everything to `serviceaccounts/manager` (it would couple token exchange to CRUD).

## R2. Workload token format and signing

- **Decision**: `glwi_` followed by an ES256 JWT, signed through `signingkeys.Service.GetOrCreatePrivateKey` with key prefix `workload-identity`. Verification requires all of: the `glwi_` prefix, `typ: glwi+jwt`, algorithm ES256, a `kid` starting with `workload-identity-`, `iss` equal to `cfg.AppURL`, and `aud` equal to `grafana-workload-identity`.
- **Rationale**: Token contents are enough to authenticate without a per-request lookup (FR-038). The separate `typ`, `kid` prefix and audience give the two-way separation in FR-037: `authlib` accepts only `typ` `jwt` or `at+jwt`, so a workload token is not usable as an ID token, or the reverse. The `iss` check rejects tokens from a copied database served at another URL.
- **Details that matter**:
  - `GetJWKS` reads the remote cache, which can be the SQL database. The verifier therefore holds public keys in process memory for 5 minutes. An unknown `kid` with the right prefix triggers one reload, at most every 10 seconds.
  - Signing keys rotate monthly and expire after 33 days. A maximum token lifetime above 24 hours could outlive its key, so the setting is capped at 24 hours.
- **Alternatives considered**: Opaque random tokens (need a table and a lookup per request); encrypting the token (claims shown are the workload's own).

## R3. Revocation

- **Decision**: Each policy row has an integer `token_epoch`. A token carries the epoch read at exchange and is valid only while it equals the policy's current epoch. Disabling a policy, disabling its service account, or turning the feature off for the org increments the epoch in the same transaction. Every server keeps an in-memory snapshot of policies, service account state and role, and org settings, reloaded every 15 seconds with jitter.
- **Rationale**: A counter does not depend on clocks. A "revoked before" timestamp could let a token survive disable-then-enable if two servers' clocks differ, or if both happen between polls. `tokens_revoked_at` is stored for display only.
- **Paths that disable a service account** (all must increment the epoch):
  1. `serviceaccounts/database/store.go` `UpdateServiceAccount`
  2. `serviceaccounts/database/store.go` `EnableServiceAccount`, which has no transaction today and must gain one (also used for plugin accounts)
  3. `registry/apis/iam/legacy/service_account.go` `UpdateServiceAccount`

  The generic user update and batch-disable queries exclude service accounts, so they need no change.

- **Deletion**: Remove policies and history in `ServiceAccountDeletions`, in the IAM legacy `DeleteServiceAccount`, and in the table list in `org/orgimpl/store.go` `Delete`.
- **Token newer than the snapshot**: Another server may see a token whose policy it has not loaded. The same happens when a disabled policy, service account or org was enabled again since the last reload. If the snapshot would reject the token for any reason _other than a lower epoch_, and the token was issued after the snapshot started (less 60 seconds of clock skew), the server does one shared reload, at most once per second, then decides. An older token is rejected at once, so this cannot become a lookup per request.
- **Failure**: The snapshot's age is measured from when its query started. At 5 minutes without a successful reload, all workload tokens are rejected (FR-042).
- **Alternatives considered**: Remote cache invalidation (the cache may be absent or evict entries); NATS (optional component); short tokens with refresh (contradicts the lifetime in the spec).

## R4. Enforcing the token's role in every component (FR-035)

This is the riskiest part of the feature. Permissions are decided in several places, and some of them look up the service account's stored role.

| Place                                                         | Today                                     | Change                                                                                                                                                     |
| ------------------------------------------------------------- | ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `userSync.FetchSyncedUserHook` (100)                          | Overwrites the role with the stored one   | New hook at 105 sets the role to the lower of token role and stored role                                                                                   |
| `authn.Identity.GetCacheKey`, `user.SignedInUser.GetCacheKey` | Org, type and ID only                     | Append the bound role. Covers the permission caches, Zanzana cache and `singleFlight` in `acimpl`, plus the legacy loader, which receives the caller's key |
| `ClearUserPermissionCache`                                    | Clears one key                            | For service accounts, clear the unbound key and every bound-role key                                                                                       |
| ID token (`idimpl`)                                           | Cache key already includes the role       | Set `authenticatedBy` so other services can recognise the token                                                                                            |
| Authorization server (`authz/rbac`)                           | Looks up the stored role from the subject | Read the bound role from the subject (below); add it to permission, denial and `sf` keys                                                                   |
| `authlib` client cache                                        | Keyed by `GetSubject()`, sends `GetUID()` | Decorator overrides both                                                                                                                                   |
| Legacy check request                                          | Sends `user.GetUID()`                     | Send the bound subject                                                                                                                                     |
| Zanzana `GetUserPermissions`                                  | Follows the stored basic-role assignment  | For a bound subject, load the real account's grants, drop basic-role assignments and add the bound one                                                     |
| Zanzana `Check`, `List`, `BatchCheck`                         | Same, but cannot exclude one stored tuple | Never used for bound identities; the decorator sends them to the RBAC client                                                                               |

- **Decision**: Every workload identity is _role-bound_. An `AccessClient` decorator, outermost in both `ProvideAuthZClients` and `ProvideStandaloneAuthZClient`, rewrites its subject to `service-account:<uid>~role.<role>`.
- **Rationale for encoding it in the subject**: The request message belongs to `authlib`, and a new field or header would be ignored by an older server, which would then grant the stored role. An older server given this subject finds no such account and denies. `~` cannot occur in a Grafana UID. The server applies the lower of the bound and stored roles.
- **Always bound, even when the roles are equal**: Otherwise raising the service account's role would raise tokens already issued, and a cached ID token would carry that to other services for up to 10 minutes.
- **Other services**: They see the caller through its ID token. The decorator recognises `authenticatedBy = workload_identity` and reads `role` from the already verified token. A missing or invalid role is a denial.
- **Deployment order**: A separately deployed storage or API service that lacks the decorator would send the plain subject and get the stored role. All services that make authorization calls must be upgraded **before** the toggle is turned on. The toggle and setting are off by default; this is a release gate, listed in the plan.
- **`zanzanaNoLegacyClient`** (experimental): there is no RBAC client to use. The feature reports itself unavailable and logs why.
- **Known limitation**: Permissions that exist only in Zanzana are not seen by RBAC checks for workload tokens. This gives less access, never more.
- **Alternatives considered**: An `authlib` protocol change (another repository, and unsafe with older servers); separate shadow service accounts per role (duplicates grants, breaks attribution); evaluating only from the permission list (does not cover Kubernetes-style resources).

## R5. One org only (FR-036)

- **Decision**: The authentication client compares the token's org with _each_ org named by the request: the `/apis` namespace, `orgId`, `targetOrgId` and `X-Grafana-Org-Id`. Any mismatch is rejected.
- **Decision**: `authnimpl.Service.ResolveIdentity` refuses to resolve the current caller into another org, or the global org, when that caller is a workload identity.
- **Rationale**: `orgIDFromRequest` returns only the first org it finds, so a conflicting header could go unnoticed. `AuthorizeInOrgMiddleware`, `HasGlobalAccess` and `org_users.go` rebuild an identity from its ID alone, which would lose both the role and the org binding. One check in `ResolveIdentity` covers all three.

## R6. Authentication client behaviour

- **Decision**: A new client, priority 12, is always registered and claims any `glwi_` token from `Authorization: Bearer` or basic auth with user `api_key`. Its errors end authentication instead of falling through. `APIKey.Test` returns false for `glwi_`.
- **Rationale**: The queue tries the next client after a failure, and the anonymous client accepts everything. A revoked token could otherwise become an anonymous session, and a token could reach a database lookup as an API key. Registering it even when the feature is off gives a clear rejection (FR-057).
- **Database load**: `GetSignedInUser` stays, cached for 5 seconds as for `glsa_` tokens. The API key lookup disappears, so load is lower than today.
- **gRPC server**: Not an HTTP API route, so workload tokens are refused there. `grpcserver/interceptors/auth.go` currently writes the rejected token to the log. That must be removed (FR-048).

## R7. Live connections

- **Decision**: Workload connections to `/api/live/ws` get centrifuge `ExpireAt` 30 seconds ahead and an `OnRefresh` handler that rechecks expiry and the snapshot. The push WebSocket handlers run the same check every 30 seconds and close on failure (`apps/live/pkg/pushws`, a separate Go module, takes the check as a callback in its config).
- **Rationale**: A WebSocket authenticates once. Without this, it would outlive revocation. Worst case is 15 + 30 = 45 seconds, inside the limit.

## R8. Verifying the presented token

- **Decision**: `go-jose/v4` with RS256/384/512, PS256/384/512, ES256/384/512 and EdDSA only. Order: size, structure, algorithm, candidate keys, signature, `exp` required, `nbf`, 60 seconds of leeway, then policies.
- **Decision**: The existing `pkg/services/auth/jwt` verifier is not reused. It accepts HMAC, has one instance-wide key source and does not require `exp`.
- **Key sources**: Discovery keys are cached per issuer. Pasted keys are tried separately, and a signature verified by a pasted set makes only the policies holding that set eligible (FR-021). It also counts as "verified" only for the service accounts that own those policies, so one org's pasted key cannot be used to write forged failures into another org's history. If discovery fails but a pasted set verifies the token, the exchange continues with those policies.
- **Uniform answers**: Verification considers all enabled policies for the issuer _before_ looking at `service_account`, so naming an account never changes the error. If no enabled policy uses the issuer, no request is made and the ordinary "no policy accepted" response is returned.
- **Residual exposure**: Someone who presents a _badly signed_ token can tell from the error whether the instance uses that issuer at all, though not which org or account. FR-019 forbids contacting unused issuers, so this cannot be hidden fully. Timing may reveal the same fact. Neither reveals anything about valid tokens beyond that.
- **Self-issued tokens**: A presented `glwi_` token is refused, and a policy cannot name this instance as issuer, or Grafana ID tokens forwarded to plugins could be exchanged.

## R9. Fetching issuer metadata safely (FR-016 to FR-020)

- **Decision**: A dedicated HTTP client. A dialer `Control` hook checks the address actually being connected to, for every connection. HTTPS only, at most 3 redirects, 1 MiB per response, 10 seconds overall, no credentials sent.
- **Blocked by default**: loopback, private, link-local, unspecified, multicast, carrier-grade NAT, reserved ranges, and IPv6 forms that embed an IPv4 address (mapped, NAT64, 6to4), which are unwrapped first.
- **Allowlist**: Hosts, IPs or CIDRs. A host entry permits private addresses only for requests to that host. Known cloud metadata addresses are permitted only by an exact IP entry; a CIDR or host entry is not enough.
- **Proxy**: `http.ProxyFromEnvironment` is honoured. With a proxy, Grafana connects to the proxy and cannot see the final address, so the target is resolved and checked first. If it cannot be resolved locally, it is refused unless the host is allowlisted or is a built-in public issuer.
- **Reuse**: The Git provisioning `URLValidator` checks before connecting, so DNS can change between check and use. Its CIDR entries would also permit metadata addresses. Its configuration format is kept; its code is not.
- **Cache**: In memory per server, 15 minutes. Unknown key ID or a failed fetch retries at most every 30 seconds per issuer. A failed refresh keeps the old keys until they expire. Check issuer bypasses the cache and does not fill it.
- **Certificates**: The system certificate pool is used. A cluster with a private CA can add it to the host's pool or use a pasted key set. No new CA setting is added.

## R10. Conditions and shared issuers

- **Decision**: Claims are top-level names. Strings, numbers and booleans compare by their text; for a list, any element may match; objects never match. `glob` is a small matcher written for FR-007, not `path.Match`.
- **Shared issuers**: A table in code, matched on the normalised issuer host, whatever preset was chosen:

| Issuer host                                      | Claims that pin the owner                                                                                |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| `token.actions.githubusercontent.com` (any path) | `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `sub` starting `repo:<owner>/` |
| `gitlab.com`                                     | `project_path`, `project_id`, `namespace_path`, `namespace_id`, `sub` starting `project_path:<group>/`   |

- **Rules**: The first path segment (the owner) must be literal and non-empty. ID claims must be literal. Every value of an `in` condition must qualify. A `sub` that does not start with the prefix above is refused, because GitHub lets repositories customise `sub`; `environment:prod` could come from anyone. `job_workflow_ref` does not qualify, because anyone can call a public reusable workflow.
- **Database comparison**: MySQL compares text without regard to case. Issuers are looked up by SHA-256 hash and compared again in Go.

## R11. Role mapping

- **Decision**: Compile with `go-jmespath` when saving, evaluate with it at exchange, and inspect the raw result. `null` means the service account's role. `Viewer`, `Editor` or `Admin` is used if within the ceiling. Everything else is refused, including `false`, an empty string, `None` and `GrafanaAdmin`.
- **Rationale**: `util.SearchJSONForStringAttr` turns every non-string into an empty string, which would hide errors as "returned nothing". Note that `ref == 'x' && 'Admin'` returns `false`, not `null`, when it does not match, so it is refused. The editor must recommend `|| 'Viewer'`.
- **Limits**: 1,024 characters. `pad_left` and `pad_right` are rejected at save because their width argument can allocate unbounded memory.

## R12. Rate limits

- **Decision**: Two in-memory limiters per server, with bounded size as in `provisioning/webhooks/ratelimit.go`: one by client address before verification (300 per minute), one by issuer and subject after it (600 per minute). A third limits checks per user (30 per minute).
- **Client address**: `web.RemoteAddr` trusts `X-Real-IP` and `X-Forwarded-For` from anyone. The limiter uses the TCP peer unless the operator names a trusted header.
- **Consequence**: With several servers, the effective limit is multiplied by the number of servers. The remote cache has no atomic increment, so a shared limit is not practical now. This must be documented.

## R13. History

- **Decision**: One table. Successes are written before the response. Failures go through a bounded in-memory queue, so response time does not reveal whether an account exists; a full queue drops entries and counts them.
- **Retention**: With limit `N` (500), `S` successes and `F` failures, keep `min(F, max(N/5, N - S))` newest failures and fill the rest with the newest successes. `N/5` is the 100-entry share at the default.
- **Contents**: Claims only, 1 KiB per value and 8 KiB in total, with a flag when shortened. Tokens and signatures are never stored.

## R14. Permissions

- **Decision**: Two new actions. Add `:read` to the service account Edit action list, and both to Admin. Org admins get them through the existing fixed reader and writer roles.
- **No migration needed**: Managed service account permissions already store the `serviceaccounts:edit` or `serviceaccounts:admin` action set, backfilled by an earlier migration. Sets expand when read, so existing grants gain the new actions. An upgrade test must prove this.
- **Org switch**: Requires `:write` on `serviceaccounts:*`, which only org admins hold.

## R15. Logs, audit and metrics

- **Decision**: `contexthandler` adds token ID, policy and attribution to the request logger. `loggermw` currently logs successful requests only when `router_logging` is on, which would hide the dashboard deletion in User Story 7. Successful _mutating_ requests with a workload token are therefore always logged.
- **Sanitising**: Token values are cut to 256 characters and control characters are replaced before logging.
- **Audit**: OSS has no general audit log. An `AuditRecorder` interface with an OSS no-op, bound in `pkg/server/wireext`, lets Enterprise supply its own. Enterprise needs a matching change.
- **Metrics**: Full `grafana_` names, as `contribute/backend/instrumentation.md` asks, registered on the injected registerer.

## R16. Configuration and toggle

- **Decision**: Toggle `workloadIdentity` generated for Go and React, evaluated at runtime through OpenFeature. New flags normally need a `component.` prefix, but the spec fixes this name, so it uses the `LegacyGo` target, which exempts it. Settings live in `[workload_identity]`.

## R17. Frontend

- **Decision**: Add tabs (_Tokens_, _Trust policies_, _Exchanges_) to `ServiceAccountPage` when the feature is available, and leave the page unchanged otherwise. Data comes from RTK Query hooks generated from the OpenAPI spec. Forms use `react-hook-form` and `@grafana/ui`.
- **Rationale**: The page has no tabs today, though the spec refers to a _Tokens_ tab. Older code here uses thunks, but the repository guidance prefers RTK Query for new work.

## R18. Points to check against the PRD

The PRD is not in this repository. Where the spec points to it, the contracts contain a proposal derived from the spec and RFC 8693:

| Spec reference    | Proposed here                                                            | Check                                                  |
| ----------------- | ------------------------------------------------------------------------ | ------------------------------------------------------ |
| FR-022 (PRD §8.2) | Request parameter names, notably `expires_in` for the requested lifetime | Names used by the GitHub Action and Terraform provider |
| FR-053 (PRD §12)  | Metric names and labels                                                  | Dashboards that expect specific names                  |
| FR-004 (PRD FR-3) | Preset issuers and suggested conditions                                  | Wording and defaults                                   |

These affect names, not design. They should be confirmed before the exchange contract is published.
