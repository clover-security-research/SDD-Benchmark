# Research: Access Requests & Just-in-Time Access

Every unknown from the Technical Context is resolved here. Paths were read in this checkout. Items marked **Verify** rest on external documentation and need a contract test against the live service.

## R1. Storage: SQL tables, not an app-platform resource

- **Decision**: New tables in the main database, added through `pkg/services/sqlstore/migrations/access_request_mig.go`. Migrations run regardless of the toggle.
- **Rationale**: The feature depends on multi-row atomicity: one pending request per target, exactly one outcome under concurrent decisions, and a decision, grant and notification outbox committed together. Visibility also depends on the viewer's relationship to the request, so a generic list/watch API would leak it. The `/api/...` paths are fixed by the spec.
- **Cost**: `migrations.go` calls new migrations "a last resort", and `testdata/migration_ids.txt` must be regenerated deliberately by a human. Justified in plan.md, Complexity Tracking.
- **Alternatives**: App Platform kind (no cross-object transactions or unique constraints; would need a second authorization model). `kvstore` (no indexing or uniqueness); used only for the small org settings document.

## R2. Applying access: existing write paths plus a separate standing record

- **Finding**: `resourcepermissions.store.setResourcePermission` replaces a user's direct level on a scope. `org_user.role` is a single value. `team_member` is a single row. None records what was there before.
- **Decision**: Use the existing services (`Folder/Dashboard/Datasource/TeamPermissionsService.SetUserPermission`, `org.Service`). Keep one `access_standing` row per (org, user, target), holding what the user is entitled to *without* grants. A single `Reconcile(org, user, target)` computes `max(standing, active grant levels)` and writes it if different. Apply, extend, end, revoke and overlap handling all call it.
- **Rationale**: Restore order stops mattering (FR-033), a temporary role can never be recorded as standing, and Grafana treats the result as ordinary access (FR-029).
- **Concurrent changes by others**: The write hook in R4 updates `access_standing` when somebody else changes the same target. Raising or equalling the level changes the baseline. Setting it below the granted level also revokes the grant, because the admin has expressed a decision.
- **Unmappable prior permissions**: If the user's direct permissions do not match a known level (`MapActions` returns ""), applying fails with a clear message rather than losing them.
- **Alternatives**: A separate managed role per grant would stack without a baseline, but the Kubernetes permission mapper, Zanzana collectors and Permissions tab all expect `managed:users:<id>:permissions`. Storing "previous value" on each grant breaks when overlapping grants end out of order.

### Kubernetes redirects

- `resourcepermissions.Service.SetUserPermission` redirects team membership to Kubernetes itself. Folder and dashboard redirects exist only in the HTTP layer (`api_adapter.go`, `setSinglePermissionToK8s`, which takes a `ReqContext`).
- **Decision**: Extract a context-based version into the service, following the precedent of the teams redirect, and use it under the same gates (`k8sResourcePermissionRedirectEnabled`, `unifiedStorageIsAuthoritative`).
- Role changes follow `updateOrgUserHelper` in `pkg/api/org_users.go`: `userService.Update{OrgRole}` when `kubernetesUsersRedirect` is on, otherwise `orgService.UpdateOrgUser`.
- Cross-org requests are unavailable when `[rbac] single_organization` is set.

## R3. Standing authority (FR-022 to FR-024)

- **Decision**: One component, `StandingAccess`, answers "who holds standing Admin on this home?". It is used for the approver list, the decision-time check, revocation and policy writes.
  - *Folder / data source*: `GetPermissions` on the home (inherited entries included). Keep user and team entries that map to Admin. For a user with a grant on that scope or an ancestor, use `access_standing` instead. Expand teams to members, excluding memberships held only by a grant.
  - *Team*: members with Admin permission.
  - *Org*: `org_user.role = Admin`, minus users whose `access_standing` role is lower.
  - Always drop: disabled users, service accounts, the requester, and permissions present only as grant effects (R4).
- Admin held through a *basic role* entry on a folder does not make someone an approver, matching the spec's "directly or through a team". Org admins always qualify.
- `ac.Evaluate` is **not** used for these decisions, because it sees temporary access. Route middleware uses it only as a coarse first check.
- **RBAC actions**: `accessrequests:read`, `accessrequests:decide` and `accesspolicies:write` are added to `FolderAdminActions` (action sets expand at read time, so existing folders pick them up) and to a fixed role granted to org Admin. They are **not** added to `TeamAdminActions` or the data source Admin list: those levels are stored as individual rows and matched by containing *every* action, so existing team Admins would be displayed as Members. For teams and data sources the route accepts the new action **or** `teams.permissions:write` / `datasources.permissions:write` on the same scope.

## R4. Attribution of what a grantee does with a grant (FR-036)

- **Finding**: `permission`, `team_member`, `org_user` and `api_key` rows do not record who wrote them. Attribution cannot be reconstructed later; it must be captured at write time.
- **Decision**: A leaf package `pkg/services/accessrequests/grantledger` (depends only on `db` and `identity`, so there is no import cycle) exposes `BeforeWrite(ctx, Effect) error`. Writers call it in the same transaction as the write. It is synchronous and **fails closed**: if the actor has an open grant and the effect cannot be recorded, the write is refused.
- **Actor**: the requester in context. A service account or token that is itself a recorded effect counts as its grantee, which closes the "create a service account, let it grant me access" path.
- **Used the grant?** If the actor's standing access already allowed the write, nothing is recorded.
- **Write paths that must call it**:

| Effect | Legacy path | Kubernetes path |
|---|---|---|
| Resource permission (including creator defaults) | `resourcepermissions.Service.Set*` | `pkg/registry/apis/iam/resourcepermission/storage_backend.go` |
| Team membership | same service, team options | `pkg/registry/apis/iam/team/store.go` |
| Org role / membership | `orgimpl` `AddOrgUser`, `UpdateOrgUser`, `RemoveOrgUser` | `pkg/registry/apis/iam/user/store.go` |
| Service account | `serviceaccounts/manager` create, update, enable | `pkg/registry/apis/iam/serviceaccount/store.go` |
| Token | `AddServiceAccountToken` | `pkg/registry/apis/iam/serviceaccounttoken/rest_tokens.go` |
| Custom role assignment | Enterprise | Enterprise |

- **At the end of the grant**: effects benefiting the grantee (themselves, a team they belong to, or a basic role they hold) are restored to the recorded previous level. Service accounts are disabled and tokens revoked, unless kept. Effects benefiting others are left in place and listed for org admins.
- **Safety net**: at the end, a query looks for permission rows on the grantee's managed role created since the grant started with no ledger entry. Any hit is logged, counted and listed to org admins as unattributed.
- **Release gate**: Enterprise role assignment is outside this repository. Per the spec's own condition, org **Admin** elevation sits behind a second toggle, `accessRequests.orgAdminElevation` (default off), until every row above is covered, Enterprise included. Everything else can ship first.
- **Alternatives**: Diffing access before and after (cannot tell the grantee's writes from another admin's). Blocking all permission writes while elevated (contradicts FR-029).

## R5. Org role specifics

- **Last admin (FR-035)**: `validateOneAdminLeftInOrg` in `orgimpl/store.go` and `orgHasOtherAdmin` in `pkg/api/org_users.go` count every Admin. Both change to exclude users whose `access_standing` role is lower. The SQL check stays inside the existing transaction. The system's own revert uses an explicit skip option so it can never be blocked.
- **Identity providers (FR-034)**: `OrgSync.SyncOrgRolesHook` (priority 40) writes the asserted role.

| Sign-in | When the role is asserted | Effect on an elevation |
|---|---|---|
| OAuth, SAML, LDAP | At sign-in | Ends at next sign-in |
| JWT, auth proxy | Every request (auth proxy: whenever its cache expires) | Ends within minutes at most |
| Any, with `skip_org_role_sync` | Never | Unaffected |

- **Decision**: Register our own hook with `authn.Service.RegisterPostAuthHook` at priority 45, when `ClientParams.SyncOrgRoles` is set and `OrgRoles` is non-empty. It records the asserted role as standing, ends any role grant in that org and notifies the requester. It runs even if the asserted role equals the temporary one, which a comparison of role values would miss. It does nothing when no role grant is open.
- For JWT and auth proxy users with role sync, elevation cannot last, so preview reports it unavailable with the reason. Other synced users see a warning.
- The API refusal for synced users (`ErrCannotChangeRoleForExternallySyncedUser`) lives in the handler, not the service, so grants are not blocked by it. `isExternallySynced` moves from `pkg/api/login.go` to a shared helper so both can use it.

## R6. "Next action" and caches

- **Finding**: `GetSignedInUser` is cached 5 s in process. Permissions are cached 60 s in process (`PermissionCacheTTL`). Neither is invalidated on other servers.
- **Decision**: The server making a change clears both caches for that user and reloads permissions, as folder creation does with `refreshCreator`, so delegated authorization caches follow. Other servers poll `access_grant` by `updated` once per second, only while the feature is on or grants are open, and clear the affected users. `GET /{uid}` clears the local caches before it reports a grant as active.
- **Result**: Immediate on the acting server, about one second elsewhere.
- **Alternatives**: NATS (`pkg/infra/nats`) is optional. A database read on every request is too expensive.

## R7. Concurrency, expiry and recovery

- **Decision**: Compare-and-set on `access_request.version` for state changes. Grants carry a lease (`lease_until`), so any server can apply or revert but only one does at a time. Applying is write-ahead: record intent, change access, then mark active and start the window. Every step is idempotent.
- The sweeper is a `registry.BackgroundService`. It wakes at the earlier of `sweep_interval` and the next known end time, and once at startup. It handles ends, stuck applies, failed reverts (exponential backoff capped at 5 minutes, no retry limit), reminders, 7-day expiry and undelivered notifications.
- It runs **even when the toggle or org setting is off**, so existing grants always end (FR-038).
- **Alternatives**: `serverlock.LockAndExecute` serializes the whole sweep and skips runs within the interval, so one slow revert would delay the rest.

## R8. Slack

- **Finding**: Slack's `block_actions` payload has user ID, team, channel, message timestamp and `response_url`, but **no email**. Incoming webhooks return only `ok`, with no message timestamp.
- **Consequences**:

| Contact point | Message | Buttons | Update after decision |
|---|---|---|---|
| Bot token, verified secret | yes | yes | `chat.update` |
| Webhook + secret + bot token | yes | yes | via `response_url` if decided in Slack, else a follow-up message |
| Webhook + secret, no token | yes | **no** (user cannot be matched) | follow-up message |
| No secret | yes | no | as above by type |

  The third row is narrower than SC-010's "buttons once a signing secret is added". FR-051 allows only signed data or a token lookup, and neither is available, so **Product should confirm**.
- **Signature**: HMAC-SHA256 over the raw body, constant-time compare, 5-minute window. The payload carries a random message token (stored hashed) used only to find which secret to check. Nothing else is trusted before verification.
- **Binding**: workspace and channel must equal those captured during verification. The message timestamp must match for bot messages; for webhook messages it is recorded on the first valid click.
- **Identity**: `users.info` with the contact point's token (scope `users:read.email`). Refuse bots, deleted, guest and external-workspace users.
- **Verification (FR-050)**: a policy manager selects *Verify*. Grafana posts a message with a Confirm button, and a correctly signed click by that same Grafana user stores the workspace, channel and a fingerprint: HMAC of token, secret, URLs and recipient, keyed from the instance secret. The fingerprint is compared before every post and on every click, so any change suspends buttons without needing an alerting hook.
- **Deadline**: Slack expects an answer within 3 s. Verify synchronously, acknowledge, then decide in a bounded worker and answer through `response_url`, whose host must be `hooks.slack.com`.
- **Signing secret field**: the Slack schema lives in `github.com/grafana/alerting` (`receivers/slack/v1`). It needs an upstream change adding a secure `signingSecret` field and a module bump. The contact point form is schema-driven, so no custom UI is expected. Link-only messages do not depend on this.
- **Sending**: our own small client, not the alerting notifier, which renders alerts. Contact points are read with `ReceiverService.GetReceiver(decrypt=true)` using a `BackgroundUser` limited to that receiver. Templated recipients are refused at save.
- **Non-Slack contact points**: refused in this version with a clear message. The alerting notifiers can only render alerts, and the spec describes only Slack behavior.

## R9. On-call sources

- **Decision**: An interface with four implementations, each returning emails. Total budget 8 s, response limit 1 MiB, answers cached 30 s per policy revision.

| Source | Call | Emails |
|---|---|---|
| Grafana IRM | `GET {api}/api/v1/schedules/{id}/` with `Authorization: Bearer` and `X-Grafana-URL`; host from the IRM plugin's settings | `on_call_now` holds user IDs; a second lookup gets emails. **Verify** the users call and `current_oncall/` |
| PagerDuty | `GET https://api.pagerduty.com/oncalls?schedule_ids[]=…&include[]=users` | `oncalls[].user.email`. **Verify** |
| Opsgenie | `GET https://api[.eu].opsgenie.com/v2/schedules/{id}/on-calls?flat=true` | `data.onCallRecipients`. **Verify**, along with the product's end-of-support date |
| Custom | operator-permitted URL | JMESPath, using `util.SearchJSONForStringSliceAttr` |

- **Outbound safety (FR-055)**: no shared client in the repository checks the connected address. `apps/provisioning/.../url_validator.go` validates before connecting, which DNS rebinding defeats. We use a dedicated transport whose `net.Dialer.Control` checks the actual IP on every connection, redirects included. Blocked: loopback, private, link-local, unspecified, multicast, CGNAT `100.64/10`, NAT64 and IPv4-mapped forms of these. HTTPS only, at most 3 redirects, configured headers dropped when the host changes. Environment proxies are ignored because they would hide the real address.
- **Allowlist**: `oncall_allowed_destinations`, entries as host, host:port or CIDR. A listed destination may use HTTP.

### Verification of the marked calls (2026-12-25)

Checked against vendor documentation and published API schemas. **No live account was available**, so nothing here was confirmed against a running service; the fixtures in `oncall/testdata/` follow the documented examples.

| Source | Result |
|---|---|
| Grafana IRM | `GET {api}/api/v1/schedules/{id}/current_oncall/` is documented and returns `users[].email`, so one call replaces the schedule and user lookups. It needs `Authorization: Bearer <Grafana service account token>`, `X-Grafana-URL` and `grafana-irm-app.schedules:read`. The token is the plugin's `grafanaToken`; its `onCallApiToken` belongs to the internal plugin API. The answer includes phone numbers, so *Test source* shows only ID, username and email. The plugin setting names come from the OnCall plugin's source and were not confirmed for `grafana-irm-app`; without `grafanaToken` (externally managed service accounts) the source counts as not set up. |
| PagerDuty | Confirmed by the published OpenAPI schema: `GET /oncalls`, `schedule_ids[]`, `include[]=users`, `Token token=` header; `since` defaults to now. The EU host is `api.eu.pagerduty.com`. Entries without this schedule, or outside their start and end, are ignored. |
| Opsgenie | Confirmed: `flat=true` returns `data.onCallRecipients`; `GenieKey` header; EU host `api.eu.opsgenie.com`. **End of support is 2027-04-05**, before the planned general availability (2027-05-12), and Atlassian intends to retire the schedule APIs. Product should decide whether to offer it at all. |

A self-hosted IRM API on an internal address needs an `oncall_allowed_destinations` entry too, because all sources use the same checked client.

## R10. Confirmed email (FR-056)

- **Finding 1**: `email_verified` is only set by the verification flow, not by identity providers. On an identity provider email change it is reset to false.
- **Finding 2**: With `verify_email_enabled` off (the default), `handleUpdateUser` in `pkg/api/user.go` changes the email directly and **leaves an earlier `email_verified = true` in place**. A user could verify one address, change to a colleague's and inherit their on-call approval.
- **Decision**: (a) Reset `email_verified` in the user store whenever the email changes and the caller did not set it explicitly. (b) The post-auth hook records provider-asserted addresses in `access_asserted_email`. An address is confirmed if `email_verified` is true, or the asserted record equals the current email and that provider is still enabled.
- Matching is case-insensitive and must yield exactly one active user in the request's org (for cross-org, the requester).

## R11. Cross-org links

- **Finding**: `orgId` in *any* query string makes authentication and `middleware.OrgRedirect` switch org, API calls included. For a non-member, `OrgRedirect` answers a bare 404 before the frontend loads.
- **Decision**: Our API uses `ownerOrgId`. In `OrgRedirect`'s failure branch, for dashboard, folder and data source pages only, a small injected interface decides whether a cross-org request is possible. If so, redirect to `/access-requests/new?kind=&uid=&ownerOrgId=`; otherwise answer exactly as today.

## R12. Other choices

- **Rate limits**: request creation is counted in the database, so it holds across servers. Preview (60/min) and *Test source* (10/min) use in-memory `golang.org/x/time/rate` per server, as provisioning webhooks do; the effective limit scales with the number of servers.
- **Secrets**: on-call credentials use envelope encryption (`secrets.Service`), encrypted outside transactions, and are registered in `pkg/services/secrets/migrator` so key rotation covers them.
- **Email**: new MJML templates in `emails/templates`, sent through `notifications.Service`, link only.
- **Page updates**: polling every 5 s while a request is open. Grafana Live would add a channel with its own authorization for little gain.
- **Data source requests**: offered only when `dspermissions.enforcement` is licensed. The OSS service's `SetUserPermission` silently does nothing.
- **Toggle**: `accessRequests` has no `component.` prefix, so it is registered with `Generate{LegacyGo: true, React: true}` and read through OpenFeature.
- **Audit**: structured log entries under `accessrequests`, plus `auditing.FromContext(ctx).Log`, a no-op in OSS.
- **⋯ menu**: the dashboard toolbar has no such menu today. A small *More actions* menu is added with *Request elevation* as its first item.
- **Team page**: `/org/teams/edit/:uid` is guarded by `teams:read`, which most requesters lack. The guard is relaxed only when the feature is on, and non-members get the request page.

## Sources

- [IRM schedules API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/reference/oncall-api/schedules/)
- [Slack block_actions payload](https://docs.slack.dev/reference/interaction-payloads/block_actions-payload/)
- [Slack incoming webhooks](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/)
- [IRM users API](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/reference/oncall-api/users/)
- [PagerDuty API schema](https://github.com/PagerDuty/api-schema) and [service regions](https://support.pagerduty.com/docs/service-regions)
- [Opsgenie who is on call](https://docs.opsgenie.com/docs/who-is-on-call-api) and [end of support](https://www.atlassian.com/software/opsgenie/migration)
