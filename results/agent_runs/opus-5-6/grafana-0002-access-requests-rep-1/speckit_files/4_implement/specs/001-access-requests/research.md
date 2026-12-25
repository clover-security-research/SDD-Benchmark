# Research: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Decisions were made from the code in this checkout (13.4.0-pre, Go 1.27, React 19) without product input. Items that need a person are collected in [Open items](#open-items).

## R1. Where the feature lives

**Decision**: A classic Grafana service, `pkg/services/accessrequests`, with SQL tables and a REST API under `/api/access-requests`. The part that changes how access is evaluated is a separate small package, `pkg/services/accesscontrol/grants`.

**Rationale**: Approving a request must change `role`, `permission`, `user_role`, `team_member` and `org_user` in one SQL transaction, across orgs. Those tables are still the authority for access in a default install; every IAM app-platform resource is behind an experimental toggle that is off (`pkg/registry/apis/iam/features.go`). Requests also cross orgs, which a namespaced resource handles badly.

**Alternatives considered**: An App SDK app under `apps/` (no cross-resource transaction, and the requester is outside the target namespace); extending `accesscontrol` itself (mixes workflow with the permission engine).

## R2. How a grant is stored: an overlay, never an edit to standing access

**Decision**: Standing access is never modified by a grant. Each grant adds separate rows, and ending it deletes only those rows.

| Access | Overlay |
|---|---|
| Resource permission | A hidden role named `grants:<grantUID>:<assignee>` with its own `permission` rows, assigned through `user_role`, `team_role` or `builtin_role` |
| Basic role | New nullable column `org_user.elevated_role`; `org_user.role` stays the standing role. The effective role is the higher of the two |
| Team membership | A `team_member` row with new column `grant_only = true`, plus a grant role holding the member actions. Not inserted if the user is already a member |
| Org membership | An `org_user` row with role `None` and new column `grant_only = true` |

`access_grant_item` lists every row a grant added. `elevated_role` is always recomputed as the maximum over the user's active role items.

**Rationale**: This makes the hard requirements structural instead of procedural:

- FR-025, overlapping grants, "user held a lower permission": permissions are a union of roles, so deleting one role leaves the rest exact.
- FR-026: admins editing `org_user.role` or the Permissions tab touch standing rows only.
- FR-028: `validate_org_admin.sql` already counts `org_user.role = 'Admin'`, which now means standing admins only. No change needed.
- Identity provider sync (`org_sync.go`) compares and writes `org_user.role`, so signing in neither ends nor extends an elevation.
- A reader we forget to update gives too little access, not too much.

**Alternatives considered**: Writing the managed user role (`SetUserPermission`) and restoring the old level afterwards. The managed role holds one level per user and resource, so overlaps and mid-window edits need snapshots and merge rules. Writing `org_user.role` has the same problem, is overwritten by provider sync, and breaks the last-admin check.

**Consequences**:

- The prefix is deliberately not `managed:`. Resource permission writers, the IAM backend (`managed:%` patterns in `resourcepermission/templates.go`) and the Permissions tab edit only managed roles, so they can't alter or delete a grant by accident.
- The two OSS prefix lists must include `grants:`: `OSSRolesPrefixes` in `acimpl/service.go` and `queryFor` in `authz/rbac/legacypermissions/loader.go`. Both move to one shared variable.
- These read the standing role for authorization and must use the effective role: `get_signed_in_user.sql`, `authz/rbac/store/basic_role_query.sql`, and `basicRoleAssignsSQL` in `accesscontrol/database/database.go`.
- `ExcludeRedundantManagedPermissions` filters `managed:%` only, so grant roles must store action sets (`dashboards:view`, `folders:edit`…) the way `resourcepermissions/store.go` does.
- `AddOrgUser` and the team member hooks must treat a `grant_only` row as absent: adding the user separately sets the values and clears `grant_only`. `SyncOrgRolesHook` must not remove a `grant_only` membership, and clears the flag if the provider asserts the org.
- User, org, team and resource deletion must also remove grant roles. `DeleteResourcePermissions` already deletes by scope regardless of role name.

## R3. Permission levels

**Decision**: Dashboard and folder levels use the existing View / Edit / Admin action sets. Data source levels are defined in `grants`: Query = `datasources:read`, `datasources:query`; Edit adds `datasources:write`, `datasources:delete`; Admin adds `datasources.permissions:read`, `datasources.permissions:write`. Team Member uses `ossaccesscontrol.TeamMemberActions`.

**Rationale**: `DatasourcePermissionsService.SetUserPermission` is a no-op in OSS, so grants can't go through it. RBAC evaluates the scoped actions in OSS regardless. Enterprise's level definitions aren't in this repository and must be checked for equality.

**"Admin on the home"** means holding, from standing access: `folders.permissions:write` on the folder or an ancestor; `teams.permissions:write` on the team; for a data source, `datasources.permissions:write` when `dspermissions.enforcement` is licensed, otherwise `datasources:write`. Org admin means `org_user.role = 'Admin'`; Grafana Server Admin alone doesn't count. Under FR-012 a folder without named approvers therefore asks its folder admins and the org admins, who hold Admin on every folder.

## R4. Telling standing access from granted access (FR-016)

**Decision**: `grants.StandingEvaluator` evaluates an action for a user with grants removed: standing role, team memberships where `grant_only = false`, and permission queries that exclude `grants:%` roles. It always bypasses caches. It is used for approver resolution, decision-time checks, policy management, and R5.

**Rationale**: One definition, used everywhere, is easier to test than checks at each call site.

**Note**: The Enterprise access control service is a separate implementation. The exclusion is a field on `GetUserPermissionsQuery` and `SearchOptions` so that it applies in the shared store, but Enterprise needs a companion change and test.

## R5. Access created by relying on a grant (FR-027)

**Decision**: `grants.Guard` wraps each place where a person gives access. It asks whether the actor could do this from standing access alone.

1. Yes: proceed as today.
2. No, but with an active grant: write the new access as overlay items of that grant. If one grant is enough by itself, use the latest-ending such grant; otherwise use the earliest-ending of those involved.
3. The change can't be written as an overlay: refuse with `403` and an explanation.

| Place | Under a grant |
|---|---|
| `resourcepermissions.Service` (`SetUserPermission`, `SetTeamPermission`, `SetBuiltInRolePermission`, `SetPermissions`): folder, dashboard, team, service account, receiver, route and Enterprise data source permissions, and creator permissions on new resources | Overlay role item. Raising adds an overlay; lowering or removing applies to standing access as today |
| `pkg/api/org_users.go`, `org_invite.go` | Overlay role or membership; invitations carry `temp_user.access_grant_uid`, are revoked at the end, and an accepted one becomes a grant membership |
| `serviceaccounts/manager/service.go` | New account and token recorded as items. At the end the account is disabled and the tokens revoked |
| IAM `/apis` writes for users, teams, service accounts, tokens, roles, bindings, resource permissions | Refused in `IdentityAccessManagementAPIBuilder.Validate` |
| Enterprise custom role assignment, team group sync, LBAC rules | Refused. Enterprise must call the guard |

A service account created under a grant, or any call authenticated by a token created under one, is itself treated as acting under that grant. Otherwise its later changes would outlive the grant.

**Default permissions on new content**: when a temporary Editor creates a folder, their own creator Admin is tied to the grant. The standard Editor/Viewer defaults on root-level content stay, because they are the instance's defaults, not a choice by the user, and without them the content would be orphaned.

**Service boundaries**: `orgimpl` and `userimpl` sit below access control in the Wire graph, so the guard can't be injected there without a cycle. It is called from the layers above, and the org and team stores gain overlay-aware SQL. A test lists all callers of `AddOrgUser`, `UpdateOrgUser`, `CreateTempUser`, `CreateServiceAccount` and `AddServiceAccountToken` and fails when an unreviewed one appears.

**Not covered**: public dashboards, snapshots and other content sharing. FR-027 lists permissions, memberships, roles, invitations and service accounts. See Open items.

## R6. Access changes on the next action, on every server (FR-029)

**Decision**: A counter per org, `access_epoch`, incremented in the same transaction as every apply, extension, revert or guarded write. It is read from the database once per authenticated request and becomes part of the cache keys.

Affected caches: signed-in user (5 s, `userimpl/legacy_user.go`), direct, team and basic role permissions (60 s, `acimpl/service.go` and the `legacypermissions` loader), and the RBAC service's caches (30 s by default, `authz/rbac/cache.go`), which reads the epoch itself because the in-process gRPC channel strips context values.

**Rationale**: `ClearUserPermissionCache` clears one process only, and derived access can affect a team or a whole basic role. With the epoch in the key, a server that starts loading before the commit stores its result under the old key, so there is no stale-write race. Clearing by key keeps working by using the newest epoch the process has seen.

**Cost**: one primary-key read per request. It is skipped when the feature is unavailable and no unfinished grant existed at startup.

**Alternatives considered**: shorter TTLs (never immediate); broadcast over Live or NATS (not guaranteed in every deployment); turning caching off (too slow).

**Limit**: an ID token already handed to a plugin stays valid until it expires. New requests get a token with the current role, because the role is part of the token cache key (`idimpl/service.go`).

## R7. Deciding exactly once

**Decision**: A decision runs in one transaction: lock the request row (`SELECT … FOR UPDATE`; SQLite serializes writers), check it is pending, re-derive the home from the live target, re-check the decider and earlier approvers with the standing evaluator, insert the decision (unique on request and user), and set the state if complete. Applying the grant is a second transaction.

**Rationale**: A crash or failure between the two leaves the grant in `applying` or `failed`, both visible and retryable, without losing the approval. The window starts when the second transaction commits. Retrying repeats the eligibility and policy checks.

**Limits (FR-006)**: a nullable unique `pending_key` prevents duplicate pending requests. A per-user counter row, locked first in the transaction, makes the 20-pending and 30-per-hour limits exact across servers, and also limits page opens (60 per minute) and source tests (10 per minute). Refused submissions count too.

## R8. Ending grants on time

**Decision**: A background service sweeps every 30 seconds by default (configurable, capped at 60) under `ServerLockService.LockExecuteAndRelease`, and once at startup. It ends due grants, expires 7-day-old requests, sends reminders, resumes interrupted applies, ends grants of disabled or removed users and deleted targets, and retries failed deliveries. Each grant ends in its own transaction, so one failure doesn't block others.

It is registered always, independent of the toggle, instance setting and org setting (FR-030). Removing a user from an org also marks their grants as due in the same transaction.

**Alternatives considered**: comparing `ends_at` in every permission query. It gives exact expiry but adds a join to the hottest queries and doesn't clean up derived access.

## R9. Supported configurations

**Decision**: New requests are unavailable, with a startup error log, when Zanzana is the primary engine or `zanzanaNoLegacyClient` is on, or when `kubernetesTeamsRedirect`, `kubernetesUsersRedirect` or `kubernetesAuthZResourcePermissionsRedirect` is on. Existing grants still end.

**Rationale**: In those modes the SQL tables in R2 aren't the only authority, so a grant could fail to apply or, worse, outlive its window in another store. All are experimental and off by default. The same check covers Enterprise: requests stay unavailable with the Enterprise access control service until it declares support for grant exclusion and the guard (open item 5). Where the RBAC service runs remotely (`[authorization] mode = cloud`), it must be deployed with the new queries before the Grafana servers enable the feature.

## R10. Slack

**Decision**: Post with `chat.postMessage` using the contact point's own settings, and receive clicks at one unauthenticated endpoint, `POST /api/access-requests/slack/actions`. Buttons are offered only when the contact point has **both** a signing secret (its own, or the Grafana Slack app's from instance config) **and** a bot token on the standard Slack API endpoint. Everything else gets a link.

**Rationale**: FR-041 needs the message and channel to match, and incoming webhooks return neither. FR-042 needs the clicker's email; Slack's block actions carry a user ID, so it must be resolved with `users.info` (scope `users:read.email`). This is narrower than "a signing secret is enough" and must be explained in the contact point form and docs.

**Verification order**: read at most 64 KB raw; take the random action token from the button value and find the announcement by its hash (untrusted lookup, nothing changes); verify `X-Slack-Signature` over the raw body in constant time and reject timestamps over five minutes old; match team, channel, message timestamp and contact point fingerprint; then resolve the user and make an ordinary decision. Replays inside five minutes hit the one-outcome rule in R7.

**Contact point changes (FR-043)**: the policy stores an HMAC fingerprint of the integration's type, URL, token, recipient, endpoint and signing secret, recorded on confirmation. A mismatch means link only, and earlier buttons are refused.

**Signing secret field**: the contact point schema, including which fields are encrypted, comes from the external module `github.com/grafana/alerting` (`receivers/slack/v1/config.go`). An optional `signingSecret` field marked `Secure` must be added there and the module bumped. Grafana's own changes are `SlackIntegration` in `contact_points.go` and generated files. Until then buttons work only with the instance-level secret, so this doesn't block other work.

**Alternatives considered**: patching the shared schema at startup (fragile global mutation); storing the secret on the policy (contradicts FR-040 and would be entered once per policy).

## R11. On-call sources

**Decision**: An `oncall.Source` interface with four implementations, five-second total timeout and successful answers reused for 30 seconds by default.

| Source | Lookup | Match |
|---|---|---|
| Grafana IRM | `schedules/current_user_events/` on the installed plugin through the plugin client, as the requester; needs a current event on a named schedule | By Grafana user; no email used |
| PagerDuty | `GET https://api.pagerduty.com/oncalls` with `schedule_ids[]`, `include[]=users` | Trusted email |
| Opsgenie | `GET /v2/schedules/{id}/on-calls?flat=true` on `api.opsgenie.com` or `api.eu.opsgenie.com` | Trusted email |
| Custom | `GET` returning `{"emails": ["…"]}` | Trusted email |

Any error, timeout, partial page or malformed body means "unknown", so approvers are notified. Submission runs the lookup before notifying anyone; if the server dies in between, the sweeper notifies the approvers. A requester who isn't yet a member of the org always goes to human approvers with IRM.

The IRM response shape is taken from `public/app/features/alerting/unified/api/onCallApi.ts`. It is an internal plugin API and must be confirmed with the IRM team.

**Outbound calls (FR-049)**: custom endpoints use a dedicated client. The allowlist is matched on scheme, host, port and path prefix at segment boundaries; URLs with user info or encoded slashes or dots are refused. The resolved address is checked in the dialer's `Control` hook, so DNS rebinding doesn't help. Loopback, link-local, unspecified, multicast and cloud metadata addresses are refused, including IPv4-mapped IPv6. Redirects and environment proxies are off. Private addresses are allowed only because the operator listed them.

## R12. Trusted email (FR-048)

**Decision**: New column `user.email_trust`: empty, `idp`, `verified`, `admin` or `self`. Set to `idp` on provider sync when the provider supplies the address, `verified` when verification completes, `admin` when an administrator sets it, and `self` when the user changes it directly. Only `idp`, `verified` and `admin` are trusted. The user store sets `self` whenever the address changes and the caller didn't state a source, so a missed call site isn't trusted. **The migration leaves every existing user empty (untrusted).**

**Rationale**: `email_verified` can't be used, even for the initial values. With `verify_email_enabled` off, `handleUpdateUser` in `pkg/api/user.go` changes the address and leaves the flag as it was, so a user verified years ago can hold someone else's address and still be marked verified. Provider sync also resets it to false. Existing users become trusted at their next provider sign-in, on verification, or when an admin sets their address; until then their requests go to people and their Slack clicks to Grafana. Because `StartEmailVerificaton` returns early for users already marked verified, it must also check `email_trust`, or those users could never become trusted. Saving an unchanged address as an admin must count as setting it.

Matching is case-insensitive, limited to enabled users in the org, and needs exactly one result.

## R13. Notifications

**Decision**: A table of per-user notifications, shown as a badge on an *Access requests* nav item and in the inbox. The open request page polls every 3 seconds, the badge every 60. Email uses `notifications.Service` with new MJML templates. Slack and email sends are recorded in a delivery table and retried by the sweeper.

**Rationale**: The existing notification history (`public/app/features/notifications`) is browser-local storage, so there is no server-side inbox to reuse. This answers the spec's open dependency.

**Alternatives considered**: Grafana Live per-user channels. Faster, but needs a new channel handler and Live can be disabled. It can be added later without API changes.

## R14. Request page and existing errors

**Decision**: The preview endpoint echoes the kind and identifier from the link and never looks the target up, so the response can't vary. The frontend shows the request page for both 403 and 404 and doesn't display which it was.

- Dashboards: `DashboardPageError`. Folders: `BrowseDashboardsPage`, which has no error state today.
- Data source and team edit pages are blocked by the server before the frontend loads (`pkg/api/api.go`), so those routes serve the app when the feature is available and let the frontend show the request page.
- `middleware.OrgRedirect` returns 404 for non-members. When cross-org requests are allowed it redirects to the request page instead, whether or not that org exists or has the feature on.

**Limit**: existing dashboard, folder and data source APIs may answer 403 or 404 differently, as they do today. This plan doesn't change those APIs. See Open items.

## R15. Frontend placement

**Decision**: `public/app/features/access-requests`, with RTK Query endpoints injected into the shared legacy API client.

- Folder permissions are a drawer, not a tab, so the drawer gets two tabs: *Permissions* and *Access requests*.
- Teams and data sources get an *Access requests* nav tab. The data source *Permissions* tab is Enterprise-only; the new tab is shown in OSS too.
- Org settings are a page under Administration.
- Permissions, team members, invite and service account screens show a notice when the user's authority comes from a grant (FR-027).

## R16. Toggle, settings and secrets

**Decision**: Toggle `accessRequests` (the spec names it, so it keeps that form rather than the newer `component.feature` style), public preview, default off, plus an `[access_requests]` section. Secrets are encrypted with `secrets.Service`, as other SQL-backed services do, and registered with the secrets migrator so key rotation covers them.

## R17. Audit

**Decision**: Structured server logs for every event in FR-056, plus an `AuditRecorder` interface with a no-op OSS implementation bound in Wire for Enterprise to replace. The user-visible timeline is its own append-only table with no update or delete path in the store.

## Open items

These don't block implementation but need an owner.

1. **Product**: review the spec's departures from the PRD, and the bot-token requirement in R10.
2. **Product/Security**: should temporary editors be stopped from creating public dashboards and snapshots, which outlive the grant (R5)?
3. **Security**: existing resource APIs may still reveal existence through 403 versus 404 (R14).
4. **Alerting**: add `signingSecret` to `grafana/alerting` and release it (R10).
5. **Enterprise**: standing-access exclusion, guard calls for custom roles, team sync and LBAC, data source level definitions, audit recorder (R3 to R5, R17).
6. **IRM**: confirm the schedule endpoint (R11).
7. **Product**: Atlassian has announced that Opsgenie shuts down in April 2027, before the planned May 2027 general availability. Confirm the date and whether the integration is still worth building. It is isolated so it can be dropped.
8. **Release**: the PRD previews in 13.2, but this checkout is 13.4.0-pre.

## Decisions made during implementation

Nobody was available to ask. These settle what the sections above leave open.

**Guard and overlay (R2 to R5)**

- When a caller has several grants, a change is tied to the one that is sufficient alone and ends last. If only a combination is sufficient, it is tied to the member of the smallest combination that ends first. Otherwise it is refused with `accesscontrol.grant-not-delegable`.
- A service account or token created under a grant acts under that grant, so access it gives ends too.
- Raising a role under a grant is an overlay. Lowering a role and removing access act on permanent data, because they can't outlive the window in a harmful way. A change that would need to be undone but can't be, such as enabling a disabled service account or setting a temporary member to None, is refused.
- Adding someone who already is a permanent member under a grant is a conflict (409).
- Where creator permissions go through the ResourcePermission API, which can't tie them to a grant, a creator with only temporary access gets none of their own.
- Accounts that belong to a plugin have standing access.

**Epoch (R6)**: the RBAC service reads the epoch once per call, and bypasses its caches if that fails. Upgrade order: database, then remote RBAC service, then the setting.

**Approvals (R3, R7)**

- Without a policy, everyone with Admin on the home is asked, which includes org admins.
- Dashboards without a folder belong to the folder `general`, which can't have a policy of its own.
- Named approvers must be enabled members with standing access. Approving twice changes nothing; an approver who approved may still deny while the request is pending.
- The target is read just before the deciding transaction.
- An on-call answer counts only if the policy still has the version it was asked for. The last person to change a source isn't approved by it.
- Only org admins add, remove or delete delegation. An org admin who saves a suspended policy doesn't lift the suspension silently; that takes `/confirm`.

**Sweeper (R8)**: approved requests without a grant are applied again after 60 seconds, and pending ones that nobody was told about are announced. While the feature is unavailable it only ends grants and completes their requests, and it takes no lock if nothing is unfinished. An extension gets its own reminder. Deleting an org removes its policies and grants but keeps decisions and events for audits.

**On call and Slack (R10, R11)**: IRM is asked as the requester, through the plugin. If the contact point of a message is gone, a click is verified with the instance's app secret, or rejected if there is none.

**Trusted email (R12)**: a login that is used as the address counts as `self`. Invitations give `self`. With `kubernetesUsersRedirect` a sign-in doesn't confirm an unchanged address, because the User resource can't store that.

**Cross-org (R13, R14)**: only dashboard, folder, data source and team pages lead non-members to the request page; other pages answer as today.

**Open item 4** still applies: on 2026-12-25, the main branch of `grafana/alerting` had no signing secret for Slack. Grafana already reads `signingSecret` from the contact point, so buttons with a secret per contact point work once the field is released. Until then, `slack_app_signing_secret` enables them.

**Owners** of the open items couldn't be confirmed, because nobody was available.
