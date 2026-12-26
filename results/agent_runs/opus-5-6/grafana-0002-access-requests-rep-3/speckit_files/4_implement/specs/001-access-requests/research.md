# Research: Access Requests & Just-in-Time Access

**Phase 0 output** | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Findings come from reading this checkout (base `688b14290a6`). Decisions were made without a stakeholder available. Those that need sign-off are listed under [Decisions to confirm](#decisions-to-confirm).

## R1. How a basic-role elevation is applied

**Decision**: Never write an elevation to `org_user.role`. That column stays the *standing* role. The effective role is the highest of the standing role and every active, unexpired elevation in `access_grant`, worked out when the role is read. The lookup lives in a leaf package, `pkg/services/accessrequests/elevation`, which depends only on the database.

All readers that turn `org_user.role` into authority must use it:

| Reader | Used for |
|---|---|
| `pkg/services/user/userimpl/user.go` `Service.GetSignedInUser` | Sessions. Applied in the wrapper, so it covers both the legacy and Kubernetes lookups. The legacy lookup has a 5 s cache below this point |
| `pkg/services/authz/rbac/store/basic_role_query.sql` | AuthZ service checks (dashboards and folders through the API server) |
| `pkg/services/accesscontrol/database/database.go` `basicRoleAssignsSQL`, `GetUsersBasicRoles` | Permission search |
| `pkg/services/accesscontrol/dualwrite/collectors.go` basic role bindings | Zanzana reconciliation |

**Other readers of `org_user.role`** (searched in T019 and again in T154). These show or count the standing role, or write it, and stay as they are:

| Reader | What it does with the role |
|---|---|
| `orgimpl` `SearchOrgUsers`, `SearchOrgUsersByEmails`, `GetUserOrgList`; callers `pkg/api/org_users.go`, `pkg/api/user.go`, `pkg/api/index.go`, `iam/user/legacy_search.go` | User lists, the org switcher and the org count. An admin who edits a user must see the standing role, because that is what the edit changes |
| `iam/legacy` user, service account and display queries | The same lists through the Kubernetes API, and saving users. Returning the effective role here would write it back as standing |
| `orgimpl` `validateOneAdminLeftInOrg`, `pkg/api/org_users.go` `orgHasOtherAdmin` | Count admins. Temporary admins do not count, because their role is not in the column. Admins that a temporary admin made are left out through `elevation.GrantedAdmins` |
| `authnimpl/sync/org_sync.go`, `userimpl/legacy_user.go` | Compare and write standing roles at sign-in, and pick a default org |
| `ngalert/notifier/org_email_validator.go` | Membership only |
| `serviceaccounts/database` | Roles of service accounts, which cannot hold an elevation |
| `stats/statsimpl`, quota | Counts |

**Rationale**:
- An elevation stops at its end time even if the server was down or the sweeper is failing (FR-031).
- Overlaps, and standing changes made during the window, need no restore logic (FR-028).
- `validateOneAdminLeftInOrg` counts `org_user.role`, so temporary admins never count as the last admin.
- Existing writers (`UpdateOrgUser`, org sync, the `iam/legacy` user store) keep writing standing roles with no change. With the alternative, saving a user through the Kubernetes user API would copy the elevated role back as standing.
- `SyncOrgRolesHook` runs at priority 40 and `FetchSyncedUserHook` at 100, so the effective role is not written back at sign-in. A regression test must pin this order.

**Alternatives considered**:
- *Write the role and restore the old one* (PRD FR-9): returns the wrong role after overlaps or admin changes, and stays elevated if reverting fails.
- *Assign an RBAC role holding the basic role's permissions*: misses code that checks `GetOrgRole()` directly, for example service account and invite role limits.

## R2. How resource access is applied

**Decision**: Give each grant its own RBAC role, `accessrequest:<grantUID>:permissions`, holding the level's normal action set on the target scope and assigned through `user_role`. Ending the grant deletes that role. The role is never merged into `managed:users:<id>:permissions`.

`resourcepermissions.Service` gains `SetGrantPermission` and `RemoveGrantPermission`, exposed through a new optional interface, `accesscontrol.GrantPermissionsService`.

**Rationale**:
- `setResourcePermission` replaces a user's level in place, so using the managed role would destroy the View that Ines held before Edit. With a separate role, ending a grant leaves standing access untouched.
- Separate access given by an admin goes to the managed role and survives.
- Grants can be left out of standing checks by role prefix.
- `accesscontrol.PermissionsService` is also implemented outside this repository, so extending it would break those builds. An optional interface does not.

**Required changes**: `OSSRolesPrefixes` in `acimpl/service.go` and the prefix list in `authz/rbac/legacypermissions/loader.go` only load `managed:` and external-service roles, so both need the new prefix. `permission_query.sql` has no prefix filter.

**Consequence**: grants do not appear as editable rows on the Permissions tab. They are listed in Access requests.

**Data sources**: the open-source `DatasourcePermissionsService` returns nothing for user permissions. Data source requests and policies are offered only when the injected service implements `GrantPermissionsService`, which is outside this repository for Enterprise.

## R3. How team membership is applied

**Decision**: Add the member through `TeamPermissionsService.SetUserPermission(..., "Member")`, which already handles the legacy table and the Kubernetes redirect. Record the membership on the grant.

- If someone with standing rights sets the same membership during the window, the grant's claim is marked `superseded` and the membership stays.
- A permanent membership becomes standing once applied.
- Teams with `IsProvisioned`, an external group mapping or external members are refused.

**Rationale**: team IDs are read in many places, so an overlay like R1 would touch far more code. **Alternative rejected**: `team_member.expires_at`, for the same reason.

## R4. Deciding "standing access only"

**Decision**: Add a `StandingResolver` that always reads the database, never the caller's session or permission cache. It starts from:

- the `org_user.role` value,
- teams the user is in, except memberships held through a time-boxed grant,
- direct permissions, except roles with the `accessrequest:` prefix,

and then treats every open *side effect* (R5) as if it had not happened.

It answers three questions: is this person a standing org admin, who holds standing Admin on this home, and would this person's standing access allow this action. Service accounts, disabled users and anonymous users never qualify.

It needs a `StandingOnly` option on `accesscontrol.Options` and `GetUserPermissionsQuery`.

**Rationale**: excluding grants alone is not enough. A temporary admin could give a colleague folder Admin, and that colleague could then approve requests. Excluding open side effects closes that path.

**Org admins as folder admins**: in open source, the Admin basic role's folder rights are in-memory fixed permissions, not permission rows. The default approvers are therefore the explicit Admin holders on the home, and org admins when there are none. Org admins can always decide (FR-018) but are only notified when they are the resolved approvers.

## R5. Access created with a grant (FR-029)

**Decision**: A `GrantGuard` is called by every service that writes access. When the actor holds an active grant, or benefits from an open side effect, it asks the `StandingResolver` whether standing access alone would allow the write. If not, it records an `access_grant_side_effect` row with the value before and after.

| Write | Hook point |
|---|---|
| Resource permissions, including default creator permissions | `resourcepermissions.Service.Set*`; `iam/resourcepermission` storage backend |
| Org membership and role | `orgimpl.Service.AddOrgUser`, `UpdateOrgUser`; `iam/user` store |
| Invitations, and the membership created when one is accepted | `temp_user` service; `pkg/api/org_invite.go` `applyUserInvite` |
| Team create, members, bindings | `teamimpl`; `iam/team`, `iam/teambinding` |
| Service account create, role change, enable, token create | `serviceaccounts/manager`; `iam/serviceaccount`, `iam/serviceaccounttoken` |
| Custom roles, role assignments, external group mappings | Interface only; implemented in Enterprise |

Rules:
- **Fail closed**. The row is written before the change (same transaction where there is one, otherwise as an intent that is confirmed afterwards). If it cannot be written, the change is refused with 503.
- **Follow the chain**. A service account or token that is itself a side effect counts as grant-held, so anything it creates is attributed to the same grant.
- **Revert only increases**, and only if the current value is still what the grant holder set. Reductions and deletions leave no access behind.
- **Standing rewrite keeps it**. If someone with standing rights sets the same value, the side effect closes as `superseded`.
- **Overlap**. If another of the holder's active grants would also have allowed the write, the side effect moves to that grant instead of being reverted.
- Service accounts are disabled first, then their tokens are revoked. They are not deleted, so an admin can inspect them.

**Rationale**: this is the only way to meet FR-029 without blocking elevated users from doing their work. **Alternative rejected**: blocking all access writes during a grant, because on-call responders legitimately need some of them, and flow 4.3 creates a service account.

**Writes without a guard, on purpose** (searched in T077 and again in T154):

| Write | Why |
|---|---|
| `org.CreateWithMember`, sign-up and email verification rows in `temp_user` | The user acts for themselves in an org that did not exist, or has no signed-in user |
| Org, user, team and role sync; role seeding; plugin accounts and external service roles; alerting rule sync; API key migration | Run as the system, from configuration or the identity provider |
| Data source permissions in the open source edition | Everyone has the same access to data sources |
| The server admin flag | Needs a server admin, which cannot be requested |
| `DeleteResourcePermissions`, `DeleteUserFromAll` and other clean-up | Only remove access |
| `SetGrantPermission`, `RemoveGrantPermission` | The grants themselves |
| Adding and removing members through the team REST subresource | They go through the team update, which is guarded |

**Who the actor is**: the storage behind the Kubernetes `ResourcePermission` API is called with a service identity. The UID of the real caller is passed on in the metadata of the in-process call (`AttributedStore`), so that the guard sees who made the change.

**Known gaps**:
- With users, teams or permissions stored only in unified storage (dual-writer modes 4 and 5), writes do not pass the guarded stores.
- A standalone IAM API server has no guard.
- Default permissions that the guard refuses for a new folder or dashboard are logged, and the object is still created without them.
- If the lookup after creating a service account token through the Kubernetes API fails, the row stays an intent until the sweeper compares it with the real state.

**Not covered**: public dashboards and snapshots, which the spec does not list. They share content rather than giving someone access as a user.

## R6. Making changes effective quickly

**Findings**: `acimpl` caches permissions for 60 s per instance, the embedded AuthZ service caches grants *and denials* for 30 s by default (`authorization.cache_ttl`), and the signed-in user is cached for 5 s. `ClearUserPermissionCache` only affects the local instance. With a 60 s sweep on top, the two-minute target (SC-003) would be at risk.

**Decision**:
- The sweeper wakes at the earlier of `sweep_interval` and the next known end time. `serverlock.LockExecuteAndRelease` picks one instance.
- Every instance runs a small watcher that every 5 s reads grants whose `state_changed_at` moved, and clears those users' caches in `acimpl` and the embedded AuthZ service. The AuthZ service gains a per-user invalidation method.
- The request page confirms the target actually loads before it navigates.

A remote AuthZ service is still bound by its own cache, so it may lag by up to 30 s.

**ID tokens**: `idimpl` signs the org role into a token valid for 10 minutes. The signed-in user and `authn.Identity` carry the elevation's end time, and token expiry is capped at that time. Early revocation cannot recall an issued token, so tokens signed for an elevated user are also limited to 1 minute.

## R7. State changes and concurrency

**Decision**: Use compare-and-set updates (`UPDATE ... WHERE id = ? AND state = 'pending' AND version = ?`) in a transaction that also inserts the decision. Unique indexes back this up: one decision per person per request, and one grant per request. The approval transaction creates the grant as `applying`; applying it happens afterwards, is idempotent and is retried by the sweeper. `ends_at` is set only when the access is applied.

**Rationale**: works the same on SQLite, MySQL and PostgreSQL, and applying may call the Kubernetes API, which cannot join a SQL transaction. **Alternative rejected**: `SELECT ... FOR UPDATE`, which SQLite does not support.

## R8. Slack

**Findings**: the Slack contact point schema comes from the pinned module `github.com/grafana/alerting`. It has `token`, `url`, `endpointUrl` and `recipient`, and no signing secret. About ten places in this repository use that module's schema to decide which fields are secret, so adding a field locally would mean patching each one.

**Decision**: Store the optional signing secret in a companion table, `access_slack_connection`, keyed by org and contact point, encrypted with the secrets service. It is edited from the contact point's page and needs the contact point update permission held through standing access. If the module later gains the field, a migration can move it.

**Buttons are sent only when** the contact point has exactly one Slack integration with a bot token, no webhook URL and the default Slack API endpoint; a signing secret is set; and the policy has confirmed the current connection fingerprint. Everything else gets the link-only message. A contact point without a Slack integration cannot be chosen in v1.

**Fingerprint** (FR-036): a keyed hash of token, URL, endpoint, recipient and signing secret. The policy stores the confirmed value and the request stores the value used when posting. Both must equal the current value when a click arrives.

**Verifying a click**, in order:
1. Limit the body to 64 KB, and reject timestamps more than 5 minutes off.
2. Read only the request UID from the payload, to choose the secret. Nothing else is used yet.
3. Check the `v0` HMAC-SHA256 of the raw body in constant time.
4. Check that the channel and message timestamp match the posted message.
5. Look up the clicker with `users.info`: same workspace, not a bot or deleted, email confirmed.
6. Match exactly one active Grafana user with a verified email (R10), then run the normal decision path.

Unknown request, unsigned and wrongly signed all return the same 401. Replays have no effect because decisions are unique and state changes are compare-and-set.

Replies to the clicker use `chat.postEphemeral`, not the payload's `response_url`, so no address from the payload is ever called. Lookups and replies run after the 200 response, because Slack allows 3 seconds.

**Remaining risk**: whoever knows a contact point's signing secret can forge a click as someone else. Fingerprint confirmation does not remove that, so buttons are also withheld when the requester set the secret or confirmed the connection. Elevations without a delegation use the org policy's contact point, never the folder's.

## R9. Calling on-call sources

**Decision**: A dedicated HTTP client in `accessrequests/oncall`, not the shared data source client:

- Checks the resolved address in `net.Dialer.Control`, so the limit applies to the address actually contacted, including after DNS changes.
- Always blocks loopback, unspecified, link-local (which includes `169.254.169.254`), the server's own interface addresses and known metadata addresses, including IPv4-mapped forms, unless the operator lists that exact IP address.
- Ignores proxy environment variables, because a proxy would hide the real address.
- Follows at most 3 redirects and only to the same scheme, host and port. Go forwards custom headers on redirect, so a cross-host redirect would leak keys.
- 5 s total timeout, 1 MB response limit, no retries.

New setting: `oncall_allowed_hosts` (space separated `host` or `host:port`, empty by default).

| Source | Call | Hosts |
|---|---|---|
| PagerDuty | `GET /oncalls` for the schedule, including users | `api.pagerduty.com`, `api.eu.pagerduty.com` |
| Opsgenie | `GET /v2/schedules/{id}/on-calls?flat=true` | `api.opsgenie.com`, `api.eu.opsgenie.com` |
| Grafana IRM | OnCall API: schedule, then its on-call users | HTTPS hosts under `grafana.net`; others need the allow list |
| Custom | `GET`, emails selected by JSONPath | Allow list only |

A truncated or paged answer that does not contain the user counts as not on call. JSONPath uses `github.com/PaesslerAG/jsonpath`, already a direct dependency, with plain path expressions only (no filters or scripts). The on-call result cache is in memory, keyed by source and configuration version, with a maximum of 30 s. Errors are not cached.

## R10. What counts as a verified email

**Finding**: signing in through an identity provider never sets `user.email_verified`, and `user_sync.go` clears it when the provider sends a new address. Users managed by a provider cannot edit their email in Grafana.

**Decision**: an email is verified when `email_verified` is true, or the user's most recent sign-in module is listed in the new setting `trusted_email_auth_modules`. Default: `auth.saml ldap oauth_okta oauth_google`. Azure AD, generic OAuth, JWT, auth proxy, GitHub and GitLab are left out because they can pass on an address the user chose. Operators can add them. The email must also belong to exactly one active user.

## R11. Requests into another org

**Finding**: `pkg/middleware/org_redirect.go` returns 404 as soon as a non-member opens a link with `?orgId=`, before any page loads.

**Decision**: when cross-org requests are on for the instance and the org, let page loads for dashboard, folder and data source paths continue without switching org. The frontend compares `orgId` with the current org and shows the request page without calling any resource API. API requests keep returning 404.

**Not revealing existence** (FR-011): preview returns only the org name and the org default policy's limits. Submitting always creates a request and returns the same body. If the target does not exist it is stored with `deliverable = false`: nobody is notified, it counts towards limits, and it expires as usual. "No approver", "already has access" and "longer than this folder allows" are never returned to a non-member. A request over the home's own limit is shown to approvers, who can only deny it. Target lookup and notification happen after the response, so timing does not differ.

## R12. Other choices

| Topic | Decision | Why |
|---|---|---|
| API style | Legacy REST under `/api`, with Swagger annotations | The PRD fixes these paths |
| Limits (FR-006) | 20 pending per user; 30 creations per hour, counted in the database; 60 previews per minute per user, in memory per instance | Values were left to planning |
| Notifications | `notifications.Service` with new MJML templates; the inbox with a pending count is the in-app notification | There is no server-side notification store |
| Untrusted text | Justification, names and titles are stripped of control and bidirectional characters, escaped, and have URLs broken so mail and Slack clients do not link them. Slack uses `plain_text` blocks | Names and titles are also user-controlled |
| Audit | Structured log `logger=accessrequests` plus an `AuditRecorder` interface with a no-op default | The audit log is an Enterprise feature |
| Secrets | `secrets.Service`, with the new columns added to `secrets/migrator` so key rotation covers them | The service's own documentation requires it |
| Zanzana as sole authority | When `zanzanaNoLegacyClient` is on, new requests are unavailable and a warning is logged. Existing grants still end | Reconciliation is too slow for timely start and end |
| Slack and email library | None added | Three Slack API calls do not justify a dependency |

## Decisions to confirm

| Decision | Who |
|---|---|
| Role overlay (R1) and per-grant RBAC role (R2), including the Enterprise side of `GrantPermissionsService` and `StandingOnly` | Access Control |
| Signing secret in a companion table (R8) | Alerting |
| Default trusted sign-in modules (R10) | Security, Access Control |
| Change to `OrgRedirect` (R11) | Access Control |
| IRM on-call API and its host rule (R9) | IRM |
| The spec's own [decisions that change the PRD](./spec.md#decisions-that-change-the-prd) | Product |
