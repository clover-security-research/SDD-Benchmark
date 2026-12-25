# Research: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Date**: 2026-12-25

Findings come from reading this checkout (`688b14290a6`) and `grafana/authlib` at the version in `go.mod`. No clarification is left open. Items marked **CONFIRM** were decided without the people who own them.

## R0. The PRD is not in the repository — CONFIRM

The spec cites PRD §8.2 (exchange parameters), §12 (metrics) and setting names as fixed external contracts, but the PRD text is not in this repository.

- **Decision**: Define those names here, using RFC 8693 and Grafana conventions, in [contracts/](./contracts/). Compare them with the PRD before the first release that exposes them.
- **At risk of differing**: `service_account` and `expires_in` request parameters, the error extension fields, management API paths, `[workload_identity]` keys, metric names.
- **Alternative**: Stop until the PRD is supplied. Rejected because names are cheap to change before release and the design does not depend on them.

## R1. Management API style and storage

- **Decision**: Legacy REST routes under `/api/serviceaccounts/:serviceAccountId/…`, two new SQL tables, and the org setting in `kvstore`.
- **Rationale**: Permissions, tokens and the UI for service accounts all use this API. The exchange must join policies to `user` and `org_user` in one statement (R6), and history needs high-volume insert and prune.
- **Alternatives**: App-platform resources in `apps/iam`. The migration golden test warns that new legacy schema must be migrated again later, so this is a real cost. Rejected because service accounts are still legacy-backed, atomic revocation needs a shared transaction, and the exchange history does not suit unified storage. Recorded in the plan's Complexity Tracking.

## R2. Feature gating

- **Decision**: Toggle `workloadIdentity` with `Generate{LegacyGo: true, React: true}`, evaluated per request with the OpenFeature client, plus `[workload_identity] enabled = false`. When either is off, the routes return 404 and the authentication client rejects `glwi_` tokens.
- **Rationale**: New flags should be named `component.flag`, but the spec fixes the name `workloadIdentity`. A legacy generation target is what the naming check accepts for undotted names.
- **Note**: The frontend must not use `workloadIdentityEnabled` from `config`. That name already belongs to Azure workload identity. The UI reads availability from `GET /api/org/workload-identity`.

## R3. Workload token format and keys

- **Decision**: `glwi_` + an ES256 JWT signed through `signingkeys.Service` with its own key prefix `workload-identity`, header `typ: glwi+jwt`, and `iss` = instance public URL. See [contracts/workload-token.md](./contracts/workload-token.md).
- **Separation from other tokens (FR-033)**: `/api/signing-keys/keys` publishes every key in the store, so key separation alone is not enough. authlib verifiers require `typ` to be `jwt` (ID token) or `at+jwt` (access token), so they reject ours even with the prefix stripped. Our verifier requires the prefix, our `typ`, our key-ID prefix, issuer and audience, so it rejects theirs.
- **Finding the public key**: `GetJWKS` is cached for 12 hours in the remote cache, and a race between listing and invalidation can leave a new key out of it. The verifier therefore first calls `GetOrCreatePrivateKey` and uses its public half when the key ID matches (local cache, 60 s), then falls back to `GetJWKS` for last month's key. Verified public keys stay in a small in-process map, so normal requests make no database or remote cache call. Unknown key IDs are looked up at most once every 10 s.
- **Alternatives**: Opaque tokens in the database (a read per request, breaks FR-034). Reusing the ID-token key (weaker separation).

## R4. Authentication client

- **Decision**: New `authn.ContextAwareClient` in `pkg/services/authn/clients/workload_identity.go`, priority 25 (after JWT at 20, before API key at 30). It reads the token exactly as `APIKey` does, including basic auth with user `api_key`.
- **API key client**: `APIKey.Test` accepts any bearer value, so it must return false for the `glwi_` prefix.
- **No fall-through (FR-032)**: `authn.Service.Authenticate` tries the next client after a failure, and `Anonymous.Test` always returns true. A rejected workload token would therefore succeed as anonymous, or as the user of a session cookie. A new error type, handled like `TokenNeedsRotationError`, ends authentication at once. Only this client returns it, so existing methods are unchanged (FR-063).
- **Org check**: `orgIDFromRequest` already merges the `/apis` namespace, `orgId`/`targetOrgId` and `X-Grafana-Org-Id`. Any non-zero value other than the token's org is rejected. After `FetchSyncedUserHook`, the org is compared again, so a service account removed from its org is rejected.
- **gRPC server**: `pkg/services/grpcserver/interceptors/auth.go` authenticates `glsa_` tokens itself. It must accept `glwi_` through the same verifier (FR-031). It also logs the raw token when authentication fails; that field must be removed (FR-052).

## R5. Making the mapped role effective everywhere

This is the highest-risk part of the feature. Setting `Identity.OrgRoles` is enough for legacy RBAC, but several paths ignore it and use the role in the database.

| Path | Today | Effect on a Viewer token of an Admin service account |
|---|---|---|
| `authlib.AccessClient` (`/apis/*`, folders, dashboards, unified storage) | Sends only the subject; `rbac.Service` loads the basic role from the database | Acts as **Admin** |
| `acimpl.GetUserPermissions`, delegated and legacy-loader modes | Loads by user ID | Acts as **Admin** |
| `acimpl.Evaluate`, legacy-check mode | Loads by user ID | Acts as **Admin** |
| `acimpl.getCachedUserPermissions` | `singleFlight` key has no role | Concurrent Viewer and Admin requests can **share one result** |
| Zanzana permission merge | Resolves by subject, including role bindings; cache key has no role | Can add **Admin** permissions |

**Decision**

1. A post-auth hook at priority 105 (after `FetchSyncedUser` at 100, before `SyncPermissions` at 120) sets the org role to the lower of the token's role and the service account's current role. This also satisfies FR-037 on each request.
2. When the token's role and the current role differ, the identity is **role-limited**. Its `AuthenticatedBy` is `workloadidentity_rolelimited` instead of `workloadidentity`. That value already reaches `SignedInUser` and is part of the ID-token cache key, so limited and unlimited identities never share an ID token.
3. `idimpl` puts `AuthenticatedBy` in the ID token for role-limited identities only. The role claim is already there. This carries the limit into embedded unified storage, which rebuilds the caller from the ID token.
4. `authz.newAuthZClients` wraps the access client. Role-limited callers go to an in-process RBAC server with a **role ceiling**; everyone else is unaffected. authlib discards the caller's context, so the ceiling cannot travel in it. Four static clients (None, Viewer, Editor, Admin) each add their ceiling as metadata on the in-process channel. The metadata is accepted only on that channel.
5. In `rbac.Service`, the basic role becomes the lower of database role and ceiling, and the ceiling joins every user-permission, denial and single-flight key.
6. In `acimpl`, role-limited callers always use local evaluation with the identity's role and skip the Zanzana merge. The single-flight key gains the role for everyone, which cannot change existing results.
7. If the caller is marked role-limited but no valid role can be read, access is denied.

**Remote unified storage**: With `storage_type = unified-grpc` (or `unified-kv-grpc`), a separately deployed server does its own authorization and older versions would ignore the limit. There the feature fails closed: saving a role mapping is rejected, an exchange whose role is below the service account's role fails, and a token that becomes role-limited later is rejected. Unmapped tokens work normally. **CONFIRM**: this means User Story 3 is unavailable on such deployments until those services understand the limit, which is probably relevant to Grafana Cloud.

**Accepted limits, to be documented**

- Role-limited tokens do not receive grants that exist only in Zanzana. This errs towards less access.
- Plugins that look up a service account's permissions by ID, instead of using the request's identity, see its full role.

**Alternatives**: Send a new field to the authz server (needs an authlib and protocol change; old servers would silently ignore it). Convert the role to a list of allowed actions (loses scopes). Create a shadow service account per role (contradicts User Story 3).

## R6. Revocation within 60 seconds

- **Decision**: Each policy row has a `generation`. A token carries its policy's UID and generation and is valid only while they are current.
- **What increments it**: disabling a policy; disabling its service account (all its policies); turning the org off (all policies in the org). Deleting the policy, service account or org removes the row. The increment is in the same transaction as the change, so tokens stay invalid after re-enabling (FR-036).
- **Where**: `serviceaccounts/database` (`EnableServiceAccount`, `UpdateServiceAccount`, `ServiceAccountDeletions`) and the separate SQL in `registry/apis/iam/legacy` (`UpdateServiceAccount`, `DeleteServiceAccount`). `userimpl` update and batch-disable queries exclude service accounts, so they need no change. A small leaf package holds the statements to avoid an import cycle.
- **Checking**: Every server keeps an in-memory map of enabled policies (UID → generation, org, service account), reloaded every 10 s. Age is measured from the start of the load. If it exceeds 50 s, all workload tokens are rejected (FR-038).
- **New policies**: A token can reach a server that has not yet loaded its policy. If the policy is missing, or the token's generation is newer, the server reads that one row and remembers the answer, including "deleted". This happens only after signature verification. Repeat reads for one policy are limited to one per second.
- **Races**: The exchange reads policy, generation and service account state in one statement, and reads the org setting **after** it. A concurrent disable then either blocks the exchange or makes the new token's generation stale.
- **Instance switch**: With the feature off, a restarted server rejects every token. FR-036 does not list the instance setting, but re-enabling should not revive tokens: a server that starts with the feature off, and finds a marker left in `kvstore` by an enabled server, increments all generations and clears the marker. Changing the toggle at runtime blocks tokens but does not increment generations; documented.
- **Alternatives**: "Not before" timestamps (depend on clocks agreeing). A revocation list (another table to prune). NATS or live push (optional infrastructure, still needs the poll).

## R7. Verifying the presented token

- **Decision**: go-jose v4, already used. Accept RS256/384/512, PS256/384/512, ES256/384/512 and EdDSA. Limits: 64 KB request, 16 KB token, form body only.
- **Order**: parse → address limit → load candidate policies → signature → time → issuer/subject limit → audience and conditions → choose → org setting → role → issue → record.
- **Not revealing policies (FR-029)**: An attacker could send forged tokens and compare answers. When the issuer has an enabled fetched-key policy anywhere in the instance, the signature is checked against those keys even if the named service account has no policy for it. A forged token, and a token from an issuer this request has no keys for, both return `The token signature could not be verified.` A genuine token naming an unknown service account gets the same answer as one naming an account with no policy for that issuer. The docs explain the ambiguity; the response does not.
- **Residual signal**: `503` for unreachable keys, required by FR-027, shows that the issuer is configured somewhere.
- **Bounds**: An exchange naming no service account considers at most 1,000 policies and makes at most 50 signature checks against pasted key sets. Above that it asks for a service account name. Signature work runs behind a per-server concurrency limit.
- **Pasted keys**: Checked only against their own policy. Keys must be public and asymmetric; at most 20 keys and 64 KB.

## R8. Fetching issuer data safely

The repository has no reusable SSRF-safe client. `keySetHTTP` in `auth/jwt` follows redirects anywhere, uses proxies and has no size limit, so it is not reused.

- **Decision**: New `oidc` package with its own transport.
  - `net.Dialer.Control` checks the resolved address at connect time, so DNS rebinding and every redirect are covered.
  - HTTPS only, system roots, no proxy, no cookies or credentials, at most 3 redirects, 5 s per request and 10 s overall, 512 KB per response.
  - Non-public addresses are refused unless they match `allowed_private_destinations` (host or CIDR, optional port). IPv4-mapped, NAT64 and 6to4 forms are unwrapped first.
  - Cloud metadata addresses are always refused, including the public Azure address `168.63.129.16`.
- **Cache**: In memory per server, 15 minutes, single-flight. One attempt per issuer per 30 s for unknown key IDs **and** for failures, so forged tokens cannot drive outbound traffic.
- **Check issuer**: Same client, but it neither reads nor writes the shared cache. Limited to 10 per minute per user.
- **Per server, not per installation — CONFIRM**: "At most every 30 seconds per issuer" (FR-046) and the 600/minute limit (FR-049) hold on each server. `remotecache` has no atomic counter and defaults to the database, which forged traffic could then load.
- **No proxy — CONFIRM**: Behind a proxy, Grafana cannot check the address actually reached (FR-044). Installations with proxy-only egress must allow direct egress to their issuers, or use pasted keys for Kubernetes.
- **Private CAs**: Add the CA to the server's system trust store. No setting is added, as FR-061 does not list one.

## R9. Conditions and shared issuers

- **`glob`**: Escaped, `*` becomes `[^/:]*`, and the whole value is matched with Go's linear-time `regexp`.
- **Shared issuers**: Decided by the issuer URL's host (`token.actions.githubusercontent.com`, `gitlab.com`), case-insensitively, whatever kind was chosen. The enterprise-specific GitHub issuer paths follow the same rule.
- **What fixes the owner**: Every value of the condition must do so (`in` can hold several).
  - `repository`, `project_path`: literal text before the first `/`, and the `/` present.
  - `repository_owner`, `namespace_path`: literal first segment.
  - `repository_id`, `repository_owner_id`, `project_id`, `namespace_id`: no wildcard.
  - `sub`: must begin `repo:<owner>/`, `repository_owner:<owner>`, `repository_owner_id:<id>` or `repository_id:<id>` (GitHub), or `project_path:<group>/` (GitLab). GitHub lets repositories customise `sub`, so a value such as `environment:prod` could come from anyone and does not count.
- **Alternatives**: `gobwas/glob` (its `*` rules and extra syntax differ from FR-005).

## R10. Role mapping

- **Decision**: `jmespath-community/go-jmespath`, as in the JWT role mapping, through a new strict evaluator. `util.SearchJSONForStringAttr` turns any non-string into an empty string, so `false` would silently grant the full role (breaks FR-025).
- **Results**: `null` → the service account's role. Exactly `Viewer`, `Editor` or `Admin` → that role. Anything else, including an empty string, `None` or `GrafanaAdmin`, → failure.
- **Bounding work (FR-050)**: The library has no timeout and an expression can use exponential memory (`pad_left('a', 1000000000)`, repeated `[@,@]`). On save the parsed tree is checked: at most 1,024 characters and 100 nodes; functions limited to `contains`, `starts_with`, `ends_with`, `lower`, `upper`, `not_null`, `length`, `type`; multi-select elements only literals or field paths; no `let` or flatten; projections nested at most twice. This is a subset of the JWT syntax and covers its documented role examples.

## R11. Rate limits

- **Decision**: `golang.org/x/time/rate` buckets in a bounded LRU.
  - Verified: key = issuer + subject + **key source** (fetched keys, or the policy holding the pasted keys). Without the key source, someone could paste their own keys for GitHub's issuer and use up a victim's limit.
  - Unverified: 300/minute per client address (IPv6 by /64). A token is refunded when its signature is verified, so many jobs behind one NAT are not affected.
- **Known weakness**: `web.RemoteAddr` trusts `X-Real-IP` and `X-Forwarded-For`, so the address can be forged when Grafana is directly exposed. The concurrency limit in R7 protects the server in that case.

## R12. History

- **Decision**: One table, written in the request. Successes write one row. If a success cannot be recorded, the exchange fails.
- **Failures with no service account named**: Policies are ranked by checks passed. A row, with the same reference ID, is written for each of the best-ranked service accounts, at most 10. Otherwise one stranger's token would write to every service account in the instance.
- **Pipeline message**: Lists the claims rejected by the best-ranked policy only.
- **Flood cap**: 600 failure rows per minute per service account per server. The rest are counted in a metric and logged with their reference ID, so in a flood FR-030 is met by the server log only.
- **Pruning**: Every 5 minutes under `serverlock`, deleting rows older than the 500th newest per service account and outcome.

## R13. Permissions

- **Decision**: Add `serviceaccounts.trustpolicies:read` and `:write`. Add read to the Edit and Admin levels and `fixed:serviceaccounts:reader`; add write to Admin and `fixed:serviceaccounts:writer`. Add both to the Zanzana translations.
- **No data migration**: Service-account grants already store action-set tokens (`serviceaccounts:edit`, `serviceaccounts:admin`), backfilled by an existing migration and expanded when read. Existing holders gain the new actions on upgrade. An integration test will prove it.
- **No View level — CONFIRM**: FR-012 mentions a View level, but this repository defines only Edit and Admin for service accounts. Read access comes from the reader role. A new View level is outside this feature.
- **Org setting**: Changing it requires the org Admin role itself (`middleware.ReqOrgAdmin`), not a grantable permission (FR-062).

## R14. Audit and request logs

- **Audit**: A small `AuditRecorder` interface with a no-op OSS implementation, bound in `pkg/server/wireext/oss.go`. Enterprise supplies its own.
- **Request log**: `Identity` gains a `WorkloadIdentity` struct; `contexthandler` adds its fields to the request logger beside the existing `saTokenId`. Successful requests are logged only when `router_logging` is on, so the docs must say it is required for attribution (User Story 6, scenario 4).
- **Untrusted values**: Truncated to 256 bytes, control characters escaped. RFC 6749 also bars `"` and `\` from `error_description`.

## R15. Frontend

- **Decision**: Function components, hooks and RTK Query in `public/app/features/serviceaccounts/workloadIdentity/`. The page gains tabs (Tokens, Trust policies, Exchanges) only when the feature is available, so it is unchanged otherwise.
- **Delivery**: Backend and frontend in separate PRs, backend first, as `AGENTS.md` requires.
