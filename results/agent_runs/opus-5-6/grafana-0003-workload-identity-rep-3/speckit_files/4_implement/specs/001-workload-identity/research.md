# Research: Workload Identity for Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Findings come from reading this checkout and the pinned `authlib`, `go-jose` and `go-jmespath` modules. Nothing here has been proven by running code; items that need an early proof are marked **Prove first**.

## Open inputs

| Input | Status | What the plan does |
|---|---|---|
| PRD §8.2 (request fields) | The PRD is not in this repository | Field names in [token-exchange.md](./contracts/token-exchange.md) follow RFC 8693 plus two proposed extensions. **Compare with the PRD before clients are built.** |
| PRD §12 (metric names) | Same | Names in [operations.md](./contracts/operations.md) follow repository rules. **Compare with the PRD before release**; renaming later breaks dashboards. |
| D1–D12 in the spec | Awaiting product sign-off | Designed as the spec states |
| Constitution | Unfilled template | Gates come from `AGENTS.md` |

## R1. Where the feature lives

**Decision**: New service `pkg/services/workloadidentity/`, exposed through legacy REST under `/api`. Policies are managed below `/api/serviceaccounts/:serviceAccountId`.

**Rationale**: The spec fixes `/api/workload-identity/token`. Service accounts are managed by legacy REST with `serviceaccounts:id:<n>` scopes and an existing UID resolver, so the same middleware enforces FR-047. A separate package keeps issuer networking and token code out of the service account manager.

**Alternatives considered**: An App Platform resource (`apps/`) would need new authorization mapping and dual storage while its parent is still legacy. Extending `pkg/services/serviceaccounts` mixes unrelated concerns and enlarges a widely mocked interface.

## R2. Workload token format

**Decision**: `glwi_` followed by an ES256 JWT signed by the existing signing-key service with its own key prefix `workload-identity`. Verification requires the prefix, algorithm, `typ`, key-ID prefix, issuer and audience. Format: [workload-token.md](./contracts/workload-token.md).

**Rationale**: A signed token needs no lookup (FR-038). `signingkeysimpl` already creates, encrypts, shares and rotates keys: monthly keys valid for 33 days easily outlive a 12-hour token. The distinct `typ`, audience and key prefix stop ID tokens, plugin access tokens and workload tokens from replacing one another (FR-036). Attribution claims sit in one nested object, so they cannot collide with identity claims (FR-037).

**Alternatives considered**: Opaque stored tokens (database lookup per request, stored credential); reusing Grafana ID tokens (plugins and backends already trust those); a separate key store (duplicates rotation).

**Note**: `GetJWKS` uses the remote cache, which is the database by default. The verifier therefore keeps public keys in process and refreshes on an unknown key ID, rate-limited.

## R3. Authenticating requests

**Decision**: New authn client `pkg/services/authn/clients/workload_identity.go`, selected by the `glwi_` prefix and ordered before the API key client (priority 30), whose `Test` must exclude the prefix. It accepts the same header forms as `glsa_` tokens. It checks `OrgID` against the token as `api_key.go` does, and forces `IsGrafanaAdmin` false.

**Rationale**: Org selection by path, query and header is already resolved into `r.OrgID` before clients run, so one comparison covers FR-035. Later hooks supply the normal service account identity (FR-034).

**Consequences**
- `mergeExternalAuthInfo` in `user_sync.go` lists auth modules to skip; the new module must be added.
- The API key client accepts any other non-empty bearer value, so forgetting the exclusion would send workload tokens to token-hash lookup.
- With anonymous access enabled, a refused token falls through to anonymous, as `glsa_` does today. Documented, not changed.

**Alternatives considered**: Extending the API key client (mixes hashed and signed tokens); the JWT client (priority 20, for external sign-in and user provisioning).

## R4. Cut-off within 60 seconds without per-request lookups

**Decision**: Each token carries its policy UID, the policy's `epoch` and the org setting's `epoch`. Each server keeps an in-process policy-state cache:

- Loaded on demand by one joined query, deduplicated with singleflight.
- Refreshed after 20 seconds.
- Never used beyond 45 seconds, measured from when the query **started**. If it cannot be refreshed by then, the token is refused.

Disabling increments the epoch, so re-enabling does not revive old tokens (FR-041). Turning the org off does the same. Policy UIDs are always server-generated, so a deleted policy cannot be recreated under its old UID. Service account disabled state, deletion and role come from `GetSignedInUser`, already cached for 5 seconds. Exchanges always read the database directly (FR-023).

**Rationale**: 45 seconds plus request time stays under 60 on every server without messaging between servers. `glsa_` authentication already reads its token row, so one shared query per policy every 20 seconds is less work (FR-038, SC-005).

**Alternatives considered**: Broadcast invalidation (OSS has no guaranteed channel, and a lost message fails open); checking on every request (breaks FR-038); very short tokens (the spec allows 12 hours).

**Limits to document**: ID tokens already handed to plugins last up to 10 minutes; Live and watch connections that are already open are not closed; both match `glsa_` today. Changing the instance setting requires a restart, which itself ends acceptance. Re-enabling a *service account* revives its unexpired tokens, as today.

## R5. Which role a token carries

**Decision**: Every token stores `role`, the role after FR-014 limiting, and two flags: `mapped` (an expression returned a role) and `role_only` (that role was below the service account's role at issuance). On each request, with `live` being the service account's current role:

| Condition | Effective role | Permissions |
|---|---|---|
| `role_only` | lower of `role` and `live` | Role only |
| `live` < `role` (service account demoted) | `live` | Role only |
| `mapped` and `role` < `live` (service account promoted) | `role` | Role only |
| Otherwise | `live` | Same as the service account |

**Rationale**: `role_only` is permanent, so demoting the service account can never *restore* individually granted permissions to a restricted token. Treating demotion as role-only meets User Story 2 scenario 3 ("no more than Viewer access") and avoids stacked server-side caches: the RBAC server caches roles and permissions for 30 seconds each, which with client caches could exceed 60 seconds. A new exchange restores normal access. A service account with role None and custom permissions keeps them, because the mapped role is limited to None and equals its own.

**Accepted limit, found in implementation**: `live` comes from the signed-in user cache, which lasts 5 seconds. When a service account is promoted, a token whose mapped role equalled the old role is treated as unrestricted until that cache is refreshed, while an authorization server may already use the new role. For those seconds the token has the promoted access. Avoiding it needs a query on every request (SC-005). Tokens that were already limited at issuance (`role_only`) are not affected.

**Alternatives considered**: Fixing the role at issuance (breaks FR-040); intersecting role and direct permissions (contradicts FR-016 and is undefined for scopes).

**Terms**: *role capped* means the mapping asked for more than allowed (FR-014, visible to users). *Role-only* means individually granted permissions are excluded (FR-016).

## R6. Enforcing role-only access on every authorization path (highest risk)

Several paths rebuild permissions from the service account's UID and ignore the role on the request. Setting `OrgRole` alone would silently grant full access.

**Decision**: Carry an explicit role restriction on the identity and enforce it at each point:

| Path | Today | Change |
|---|---|---|
| `authn.Identity`, `user.SignedInUser` | No such concept | Optional interface in `pkg/apimachinery/identity`; a hook between user sync (100) and later hooks sets the role and clears teams and groups |
| Permission and decision caches | Keyed by `org-type-id` | `GetCacheKey()` includes the restriction |
| `acimpl.Service.GetUserPermissions` | Basic, team, direct, delegated, shadow and Zanzana permissions | Role-only identities use only cached basic-role permissions and skip the other routes |
| `SyncPermissionsHook` with the Enterprise service | Uses the identity's ID | Pass a requester with a role and no unique ID, as for anonymous |
| `AccessControl.evaluate` | Some actions go to the RBAC server by UID | Role-only identities always evaluate locally |
| `ResolveIdentity` (`accesscontrol/middleware.go`, `accesscontrol.go`, `pkg/api/org_users.go`) | Rebuilds full permissions | Carry the restriction over for the same identity; other-org and global resolution add nothing |
| `AccessClient` and user-permissions client (`/apis`, folders, dashboards) | Send only UID and groups | Send a restricted subject and no groups |
| gRPC metadata in `pkg/storage/unified/resource/grpc` | Sends raw UID and role | Send the restricted subject |
| ID tokens and `ext_jwt` plugin callbacks | Rebuild the service account from its subject | Restricted identifier in the ID token; `ext_jwt` restores the restriction or refuses |

The restricted subject is `service-account:<uid>=<role>`. `=` is not valid in either Grafana short UIDs or Kubernetes names, so it cannot match a real account. Updated RBAC and Zanzana servers resolve it to basic-role permissions only: the RBAC server has a role-only query for anonymous users, and Zanzana's `getContextuals` can add a basic-role tuple.

**Rationale**: An older authorization server finds no such user and denies, so mixed versions **fail closed**. The value also separates remote cache entries without a protocol change (FR-017).

**Constraints**
- The identity's own `GetUID()` stays the real UID so `createdBy`, audit and usage remain correct. Only outgoing authorization calls, storage metadata and ID tokens use the restricted form. Encoding must be idempotent.
- Unified storage must strip the suffix before writing or comparing `deletedBy`/`updatedBy`.
- Server support ships before clients send the new form, as `pkg/storage/unified/AGENTS.md` requires.
- **Prove first**: a test matrix that creates a folder with an Admin token, then attempts to change it with a Viewer token of the same account through every route and authorization mode.

**Alternatives considered**: A new field in the authorization protocol (older servers ignore it and grant full access, so it fails open); one shadow service account per role (pollutes lists, quotas and audit); limiting only local checks (leaves `/apis` with full access).

**Implementation record (T041)**

Structs that embed `AuthInfo` hide the optional restriction interface. Three forwarded it incorrectly and were fixed: `delegatedAuthInfo` (`iam/userpermissions/handler.go`), `userToReportTo` (`storage/unified/search/postrank_authz.go`) and `delegatedUserPermissionsAuthInfo` (`authz/user_permissions_client.go`). Any new wrapper must forward `GetRoleRestriction`.

ID tokens carry the restriction in both `sub` and `identifier`, because receivers read one or the other and authlib caches by subject. `/apis` requests take their identity from the ID token, and the authorization client wrapper covers identities that are not built from one, so the two layers are independent.

Call sites reviewed and left unchanged, for the security review (T136):

| Call site | Why it is safe |
|---|---|
| `api/dashboard.go` (creator name) | Display only |
| `api/index.go`, `accesscontrol/api/api.go`, `permissioncache/refresh.go`, `ngalert` `receivers.go` | Use `GetUserPermissions`, which is restricted |
| `SearchUsersPermissions` | Reads other users' permissions, filtered by the caller's own |
| `grpcserver/interceptors/auth.go` | Accepts only `glsa_` tokens; refuses `glwi_` |
| `rbac/legacypermissions/loader.go`, `zanzana_resolver.go` | Not reached by a restricted subject |
| Dual-write reconcilers, `cascade_delete_storage.go`, `storewrapper` | Act as a service, or keep the original UID only as a record |
| Preferences, snapshots, trash | Ownership by account, which is the same account for every role |
| Creator permissions on new folders and dashboards | Granted to the account; a restricted token does not use them |
| Local plugin token exchange | Copies both claims; its cache is keyed by the full token |

## R7. Matching a presented token

**Decision**

1. Limit by source address, bound the request size, parse the form and the token's unverified issuer and algorithm.
2. If no enabled policy on the instance uses the issuer, stop without any outbound request.
3. Verify the signature against each key source separately: the issuer's shared keys, and the pasted keys of candidate policies. A pasted key set can only authorize its own policy (FR-010).
4. Check expiry and not-before with 60 seconds of leeway, then the rate limit per issuer, subject and key source.
5. Evaluate candidates (issuer, audience, conditions). Within one service account, most conditions wins, then most recently updated. Matches on several accounts are refused.
6. Evaluate role mapping, compute lifetime, record, sign and return.

**Rationale**: Including the key source in the limit key stops someone with a pasted-key policy for another party's issuer from using up that party's allowance (FR-051).

**Indistinguishable failures (FR-026)**: Signature results depend only on the issuer across the instance, never on whether the named account exists. After verification, an unknown account, no policy for the issuer, and disabled account, policy or org share one response. Recording a failure happens in a bounded background queue so timing does not separate them.

**Alternatives considered**: Merging fetched and pasted keys (violates FR-010); instance-wide "most specific" (the capture risk in D4).

## R8. Shared issuers and owner pinning

**Decision**: The server derives the issuer kind from the issuer URL. Host `token.actions.githubusercontent.com` (any path) is GitHub; `gitlab.com` is GitLab.com. Both follow FR-006. Other known shared issuers (`accounts.google.com`, `app.terraform.io`, `agent.buildkite.com`) may not be saved as self-managed GitLab or Kubernetes, which would allow no conditions or pasted keys. The list is a constant in code.

A condition pins the owner when:

- `equals` or `in` is used with non-empty values. `sub` must also *begin* with a complete recognised owner segment, such as `repo:kestrel/`, `repository_owner:kestrel` or `project_path:kestrel/`.
- `glob` has the complete owner before the first wildcard, as in `kestrel/*`. A wildcard in a claim holding a single value (`repository_owner`, any ID) never counts.

**Rationale**: GitHub lets an owner customise `sub`, so `sub = environment:production` could match other customers. The check is slightly stricter than FR-006's wording but follows its purpose: the condition must pin the owner.

**Alternatives considered**: Trusting the preset sent by the client (forbidden by FR-007).

## R9. Condition matching

**Decision**: Case-sensitive, whole-value comparison on top-level claims. Decode with `json.Number` so numeric text is exact. Booleans use `true`/`false`. A list matches if any scalar element matches. Objects, null and missing claims fail. `glob` uses a small linear matcher where only `*` is special.

**Rationale**: Existing helper `SearchJSONForStringAttr` silently returns an empty string for non-text values, which hides failures. A dedicated matcher cannot backtrack exponentially and needs no escaping rules.

**Alternatives considered**: Regular expressions or path globs (`*` excludes `/`, contradicting FR-005); JMESPath conditions (harder to explain and to check for owner pinning).

## R10. Role mapping

**Decision**: Use the `go-jmespath` library behind `role_attribute_path`, with a dedicated evaluator that separates "nothing" (null or empty string → own role) from an error, a non-text value or any value other than the three roles (→ refuse). On save: check syntax, limit to 1,024 characters, and reject functions that can multiply memory (`pad_left`, `pad_right`, `replace`, `join`) by walking the syntax tree.

**Rationale**: Same syntax, but the existing helper treats failures as empty, which would turn a typo into the service account's full role. The library cannot be cancelled during evaluation, so limits apply before saving.

**Added in implementation**: Also refused are unknown functions, root references (`$`), `let` expressions, and expressions that could make a value more than 1,000 times larger than the claims. Nested projections and multi-selects can multiply memory without any of the four functions.

**Alternatives considered**: Reusing the social-login role helper (also accepts `GrafanaAdmin` and has fallbacks).

## R11. Issuer requests

**Decision**: A small OIDC discovery and key client in `pkg/services/workloadidentity/issuer/`, using `go-jose` and a dedicated `http.Transport`:

- `Dialer.Control` checks the resolved IP of every connection, including redirects and key locations.
- Blocks loopback, private, link-local, unspecified, multicast and carrier-grade NAT ranges, and their IPv4-mapped and NAT64 forms. Operator-permitted hosts, IPs or ranges are exempt.
- HTTPS only, at most 3 redirects, 10-second total limit, 1 MiB response limit, no cookies, credentials or environment proxy.
- Keys cached 15 minutes, usable for 1 further hour if refresh fails, refreshed on an unknown key at most every 30 seconds per issuer. Refresh is deduplicated and isolated per issuer.

**Rationale**: Checking the address at connection time defeats DNS rebinding; the provisioning validator (`apps/provisioning/pkg/repository/url_validator.go`) checks only beforehand, though its allowlist format is reused. A proxy would connect on Grafana's behalf and bypass the check.

**Consequences to document**: Installations with internet access only through a proxy must use pasted keys or allow direct egress. A private certificate authority must be in the server's trust store (`SSL_CERT_FILE`/`SSL_CERT_DIR`). Many Kubernetes API servers refuse anonymous discovery; pasted keys are the alternative.

**Alternatives considered**: `go-oidc` (key caching and refresh behaviour do not match FR-029); the JWT auth key client (no address restrictions).

## R12. Limits

**Decision**: In-memory limiters in bounded LRU caches, per server: 600 per minute per issuer, subject and key source; 1,200 per minute per source address; 10 issuer checks per minute per user. The source is the TCP peer unless the operator names a trusted client-IP header.

**Rationale**: Follows `pkg/registry/apis/provisioning/webhooks/ratelimit.go`. `web.RemoteAddr` trusts headers a client can forge.

**Consequences to document**: With N servers the effective limit is up to N times higher. Behind a load balancer all traffic shares one source unless the header is configured, hence the generous default.

**Alternatives considered**: Shared counters in the database or remote cache (adds writes to every attempt and a new failure mode).

## R13. History

**Decision**: Table `workload_identity_exchange`, 500 entries per service account. A success is inserted **before** the token is returned; if that fails, no token is issued. Qualifying failures are written in the background. After an insert, trimming keeps all successes that fit and gives failures at most the larger of half the entries or the space successes leave free.

**Rationale**: FR-044 requires every success to be recorded. The trimming rule keeps at least 250 recent successes under any flood of failures (FR-045) while using all available space.

**Alternatives considered**: Loki or log-only history (not available everywhere); two fixed halves (wastes space).

## R14. Permissions and upgrade

**Decision**: Add `serviceaccounts.trustpolicies:read` to the Edit and Admin levels and the fixed reader role; add `:write` to the Admin level and the fixed writer role. A code migration adds read, with the same scope, to managed and custom roles holding `serviceaccounts:read`, and write to managed roles holding the Admin level. It handles action-set-only storage, skips existing entries, and leaves `basic:`/`fixed:` roles to normal seeding. Actions are defined even when the feature is off.

**Rationale**: Managed permissions are stored as expanded actions, so changing the level definition alone does not reach existing holders (FR-048). Precedents: `service_account_action_set_migration.go`, `receiver_uid_permissions.go`. Defining the actions always means switching the toggle on later needs no second migration.

**Alternatives considered**: Reusing `serviceaccounts:write` (would let Edit holders create credentials, contradicting User Story 1 scenario 7).

## R15. Service account and org deletion

**Decision**: Delete policies and history in both service account deletion paths (`serviceaccounts/database/store.go` and `pkg/registry/apis/iam/legacy/service_account.go`) and in org deletion. A cleanup job in `pkg/services/cleanup` removes orphans.

**Rationale**: The two deletion paths are independent; handling one would leave policies behind. An orphaned policy still cannot issue tokens, because exchange requires an existing, enabled service account.

## R16. Logs, audit and metrics

**Decision**: Add attribution to the request logger where `contexthandler.go` adds `saTokenId`. Successful requests are not logged by default, so changing requests (not GET, HEAD or OPTIONS) made with a workload token are always logged. Publish events on the internal bus for exchanges, policy changes, issuer checks and org changes, which Enterprise audit can consume (FR-054).

**Rationale**: Without the extra rule, the successful delete in User Story 6 scenario 4 would never appear in the log.

**Alternatives considered**: Requiring `router_logging = true` (floods the log and is easily missed).

## R17. Frontend

**Decision**: Add tabs to `ServiceAccountPage.tsx` (Tokens, Trust policies, Exchanges) with components under `public/app/features/serviceaccounts/workloadIdentity/`. Use the generated legacy RTK Query client in `packages/grafana-api-clients`, `useStyles2`, `@grafana/ui` and i18n. Read the toggle through the generated React hook. The backend reports instance and org state.

**Rationale**: Follows current frontend rules without rewriting the Redux code already on the page. The client is generated from OpenAPI, so backend Swagger annotations must merge first.

**Alternatives considered**: Extending the old Redux reducers (contrary to `AGENTS.md` patterns).
