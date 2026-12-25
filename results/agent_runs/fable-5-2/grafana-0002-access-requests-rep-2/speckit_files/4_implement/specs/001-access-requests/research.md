# Phase 0 Research: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Every unknown in the plan's Technical Context is resolved below. Nobody was available to answer questions, so each item is a decision made from what the repository itself says and does. Paths are repository-relative. Where a fact was read from the code it is stated plainly; where something could not be checked in this checkout it is listed under [Not verified](#not-verified--check-first-during-implementation).

## Decision index

| # | Topic | Decision |
|---|-------|----------|
| R1 | Storage | App Platform kinds in a new App SDK app; no new SQL migrations |
| R2 | Where the logic lives | Domain service `pkg/services/accessrequests`, the only reader and writer of the kinds |
| R3 | HTTP surface | `/api/access-requests/...` routes owned by the domain service |
| R4 | Gating | ini `[access_requests] enabled` at startup, flag `grafana.accessRequests` per request, org switch |
| R5 | Grant ledger and revert | Intent log in `AccessGrant`; compare-before-revert; never raise |
| R6 | Applying each kind of access | Existing permission, team and org services, with read-back |
| R7 | Data source access in OSS | Offered only where per-user data source permissions actually work |
| R8 | Authority and approvers | Evaluated at decision time; grant-derived authority excluded, failing closed |
| R9 | Role elevation | Org-admin enablement per policy, with named approvers or an on-call source required |
| R10 | Expiry and recovery | Background sweeper under `serverlock`; readiness gate on the first sweep |
| R11 | Non-disclosure | One probe endpoint with a uniform 404; summaries only for approvers |
| R12 | Slack | Own minimal Slack client; signing secret held per org, not on the contact point |
| R13 | On-call sources and egress | Dial-time address guard, operator allow-list, bounded responses |
| R14 | Secrets | Inline secure values on `ApprovalPolicy` |
| R15 | Email and in-app notifications | Existing `notifications.EmailSender`; inbox with unread count |
| R16 | Limits and replay protection | `remotecache` counters and nonces; per-IP limiter on the Slack endpoint |
| R17 | Audit, logs, metrics | Structured logs, apiserver audit logger, injected Prometheus registerer |
| R18 | Frontend | Probe on existing error states; generated RTK Query client; polling |
| R19 | Cross-org | Request stored in the owning org; membership `None` tracked in the ledger |
| R20 | Lifecycle of deleted or disabled things | Sweeper reconciliation plus two direct calls |
| R21 | Testing | `Test*` with `synctest`, `TestIntegration*` for the API, RTL and Playwright |
| R22 | Delivery | Backend and frontend in separate pull requests, in story order |

---

## R1. Storage: App Platform kinds, not new SQL tables

**Decision**: Persist requests, grants and policies as three App Platform kinds (`AccessRequest`, `AccessGrant`, `ApprovalPolicy`) in a new App SDK app `apps/accessrequests/` (group `accessrequests.grafana.app`, version `v0alpha1`), installed through `pkg/registry/apps/accessrequests/`.

**Rationale**:

- `pkg/services/sqlstore/migrations/migrations.go` (migration guide, rule 5) says: "Adding a migration is a last resort. Resources are moving to the app platform, so schema added here is a dead end." `migration_ids_golden_test.go` fails on any new migration until a human deliberately regenerates `testdata/migration_ids.txt`. The PRD's table definitions would hit both.
- The properties this feature needs from storage are available on the kinds: optimistic concurrency through `metadata.resourceVersion` (one outcome when two approvers decide at once), create-if-absent through deterministic names (one request when the same request is submitted twice), label selectors for the sweeper and the inbox, and admission validators for immutability.
- Atomicity across the request record and the access itself is not available with SQL either: dashboards and folders are already served through the Kubernetes-style API (`pkg/services/dashboards/service/dashboard_service.go`, `pkg/services/folder/folderimpl/folder_unifiedstorage.go`), so the design needs an intent log regardless (R5).
- Writes through the API server pass the API server's audit hook (`pkg/apiserver/auditing`), which Enterprise fills in.

**Alternatives considered**:

- *Four legacy SQL tables as in the PRD*: familiar, transactional with `team_member` and `org_user`, but contradicts the repository's stated direction and needs a human-gated golden-file change. Rejected.
- *`kv_store` rows*: no schema change, but no compare-and-swap, no selectors, no validation. Rejected.
- *Adding kinds to `apps/iam`*: `apps/iam` is registered through the older `pkg/registry/apis/iam` builder with legacy dual-write storage; a new self-contained app is smaller and follows `apps/shorturl` + `pkg/registry/apps/shorturl`. Rejected.

## R2. Where the logic lives

**Decision**: All behaviour lives in a domain service `pkg/services/accessrequests/` wired in `pkg/server/wire_core.go`. It reads and writes the three kinds through `pkg/services/apiserver/client.K8sHandler` under a service identity (`identity.WithServiceIdentity`). The app's authorizer (`apps/accessrequests/pkg/app/authorizer.go`) allows only service identities (`identity.IsServiceIdentity`); every other caller is denied on every verb.

**Rationale**: An app is its own Go module and cannot import `pkg/services/...`, but this feature is almost entirely orchestration of core services (access control, teams, orgs, folders, alerting receivers, email). `shorturl` and the dashboards service already pair a core service with App Platform storage. Closing the raw kinds to users is what makes FR-048 and FR-003 hold: generic `list` and `watch` cannot filter per object by "requester, approver or org admin", and a requester must never read the stored target summary.

**Alternatives considered**: *Logic in app reconcilers and custom routes* — would need every core service passed through `SpecificConfig`, and the namespace authorizer (`pkg/services/apiserver/auth/authorizer/namespace.go`) denies callers whose org differs from the namespace, which breaks cross-org requests (FR-045). Rejected.

## R3. HTTP surface

**Decision**: Routes under `/api/access-requests/` registered by the domain service with `routing.RouteRegister` (pattern: `pkg/services/queryhistory/api.go`, `pkg/services/correlations/api.go`), with `// swagger:route` annotations so they land in `public/openapi3.json`. Errors use `errutil` bases with `messageID`s `accessrequests.<identifier>` (`contribute/backend/errors.md`). The contract is in [contracts/http-api.md](./contracts/http-api.md).

**Rationale**: Three callers do not fit namespaced `/apis` routes: a non-member of the owning org (cross-org), Slack (no Grafana identity at all), and a requester who must get an identical 404 for "does not exist" and "not for you". One service-owned surface lets every response pass through the same disclosure filter.

**Alternatives considered**: *App custom routes under `/apis/accessrequests.grafana.app`* for the in-org operations and `/api` only for the exceptions — two surfaces with two authorization paths for one state machine. Rejected for this version; the storage is already where a later move would need it.

## R4. Gating

**Decision**: Three layers.

1. `[access_requests] enabled` in `conf/defaults.ini` (default `false`), read by `pkg/setting/setting_access_requests.go`. Decides at startup whether user-facing routes and the nav item are registered.
2. Feature flag `grafana.accessRequests` in `pkg/services/featuremgmt/registry.go` (`Stage: FeatureStageExperimental`, `Generate{Go: true, React: true}`, `Expression: "false"`, owner `identityAccessTeam`), evaluated per request with the OpenFeature client.
3. The org's own switch on its default policy (FR-050).

The sweeper and the app's storage are **not** gated by any of them (FR-051).

**Rationale**: `contribute/feature-toggles.md` requires new flags to be dotted (`component.flagName`; `verifyFlagName` in `toggles_gen_test.go` enforces it) and evaluated at runtime through OpenFeature; `FeatureToggles.IsEnabled` and `IsEnabledGlobally` are deprecated, and the latter's comment says startup decisions belong in settings. The PRD's toggle name `accessRequests` therefore becomes `grafana.accessRequests`.

**Alternatives considered**: *Legacy-named flag `accessRequests` with `LegacyGo`/`LegacyFrontend`* — the guide reserves those targets for flags that already exist. Rejected.

## R5. Grant ledger and revert

**Decision**: `AccessGrant` is an intent log and the only record of what a grant changed. Nothing in `permission`, `team_member` or `org_user` says who wrote a row (verified: no author column; one managed role per user, one row per role, action and scope), so provenance cannot be recovered from the access itself.

*Subject*: the single piece of state a grant touches — the holder's **direct** managed permission on one resource, the holder's membership of one team, or the holder's basic role in one org.

*Apply*, in this order, each step idempotent:

1. Read the subject's current value. Create the `AccessGrant` in phase `Applying` with `prior` (current value), `applied` (target value) and `baseline` (see below). The name is derived from the request name, so a second attempt finds the first.
2. Change the access through the ordinary service (R6).
3. Read the subject back. If it equals `applied`, set phase `Active`; otherwise fail the apply.

A crash between steps leaves an `Applying` grant. The sweeper resolves it: subject equals `applied` → `Active`; subject equals `prior` and the request is still valid and unexpired → retry; anything else → `Closed` with the reason recorded.

*Revert*:

1. `expected` = the highest `applied` value among the holder's grants on this subject that are `Active` or `Reverting`, this one included.
2. `desired` = the highest `applied` value among the **others** still active, or this grant's `baseline` if there are none.
3. If the subject's current value equals `expected` and `desired` is not above it, set the subject to `desired`. Otherwise change nothing, record `outcome: superseded`, and mark the holder's other active grants on the same subject `superseded` as well, so a later revert cannot undo the outside change.
4. Set phase `Ended` or `Revoked`. On error, stay in `Reverting`, count the attempt and retry on the next sweep.

*Baseline*: `prior` if the holder has no other active grant on the subject at apply time; otherwise that grant's `baseline`. This is what makes "Editor for 2h, then Admin for 1h" end at the original role in either order (FR-027).

**Rationale**: FR-026 forbids undoing other people's changes and forbids raising access; SC-004 requires exact restoration when nobody interfered. Comparing against what the ledger says the grants left behind is the only test available without provenance on the rows, and "equal to expected, and desired not above current" can only lower access.

**Alternatives considered**:

- *Store only the previous value and write it back at expiry* (the PRD's wording): restores a role an admin deliberately lowered during the window. Rejected in the spec.
- *A second, time-boxed permission layer evaluated alongside RBAC*: clean revert, but the spec requires granted access to be ordinary access (FR-021) and the PRD puts RBAC changes out of scope.

**Accepted limitation**: if someone re-saves exactly the value a grant applied during the window, the revert cannot tell and will end the access at expiry. The timeline shows what was reverted.

## R6. Applying each kind of access

| Subject | Read | Apply and revert | Notes verified in the code |
|---------|------|------------------|----------------------------|
| Dashboard or folder permission | `PermissionsService.GetPermissions`, keeping entries with the holder's `UserID`, `IsManaged`, not `IsInherited`; `MapActions` gives `View`/`Edit`/`Admin` | `DashboardPermissionsService` / `FolderPermissionsService` `.SetUserPermission(ctx, orgID, accesscontrol.User{ID}, uid, level)`; empty level removes | Already clears the holder's permission cache after commit (`resourcepermissions/service.go`) |
| Team membership | `team.Service.IsTeamMember`, `GetTeamMembers` for permission and `External` | `TeamPermissionsService.SetUserPermission(ctx, orgID, user, strconv.FormatInt(teamID, 10), "Member")`; empty removes | `team.Service` has no add/remove methods; this is how `teamapi` does it. Revert only if still a plain, non-external Member |
| Org basic role | `org.Service` org-user lookup | `org.Service.UpdateOrgUser`, then `accesscontrol.Service.ClearUserPermissionCache` | `UpdateOrgUser` does not clear the cache itself (`pkg/api/org_users.go` does it in the handler). `org.ErrLastOrgAdmin` on revert leaves the grant `Reverting` and overdue |
| Cross-org membership | org-user lookup | `org.Service.AddOrgUser` with `org.RoleNone`; `RemoveOrgUser` on revert under FR-046's conditions | `RemoveOrgUser` also deletes the user's team memberships in that org, so the "no other access" check runs first; `ShouldDeleteOrphanedUser` is never set |

"Grants nothing new" (FR-007) is judged on **effective** access: `userService.GetSignedInUser` for the requester in the target org, then `accesscontrol.AccessControl.Evaluate`. The ledger works on the **direct** value. A user with View through a team who is granted Edit directly has `prior` empty and ends with View through the team again.

Externally managed state (spec edge case): elevation is refused when the requester's role is externally synced; membership requests are refused for provisioned teams and for teams with external group sync. The role check today is an unexported method (`isExternallySynced` in `pkg/api/login.go`); it is extracted into an exported helper used by both callers, with no change in behaviour.

**Alternatives considered**: writing `permission`, `team_member` and `org_user` rows directly — bypasses validation, hooks, cache invalidation and the Kubernetes redirect paths. Rejected.

## R7. Data source access in OSS

**Decision**: Data source targets are requestable only on builds where per-user data source permissions work. The service decides with a capability check at startup and confirms on every apply by read-back (R5 step 3). Where the capability is absent, data source targets are "cannot be requested" and get the ordinary not-found (FR-005).

**Rationale**: `pkg/services/accesscontrol/ossaccesscontrol/datasource.go` returns `nil, nil` from `SetUserPermission` and `GetPermissions`. Reporting a grant that changed nothing would be worse than not offering it.

**Alternatives considered**: *Managed permissions for data sources written by this feature in OSS* — changes how data source RBAC works, which the spec puts out of scope.

## R8. Authority and approvers

**Decision**: One function, `MayDecide(ctx, request, actor)`, used by every channel and again immediately before apply (FR-015, FR-022). It resolves the home and the policy in force **now**, then requires all of:

- the actor is not the requester (FR-012), whatever role they hold;
- the actor is active and a member of the request's org;
- the actor is an org admin by **baseline** role, or is in the policy's approver set (named user; member of a named team; or, when the policy names nobody, holder of Admin on the home);
- for role elevation, R9.

*Grant-derived authority (FR-014)* is excluded by substitution, failing closed:

- basic role → the `baseline` role if the actor holds an active elevation grant;
- team membership → ignored for teams joined through an active time-boxed membership grant;
- Admin on the home → ignored if the actor holds an active resource grant at Admin on the home or any ancestor folder. If such an actor would also qualify some other way, they are still excluded until the grant ends; org admins remain the fallback.

Being named as an approver is not derived from access and is unaffected.

"Holders of Admin on the home" comes from `GetPermissions` on the home (it returns inherited entries; `folder.Service.GetParents` is called with a service identity because it stops silently at the first ancestor the caller cannot see). Direct users and members of teams holding Admin are approvers. Basic-role assignments count for authority but are not expanded into notification lists. Notifications go to at most 50 resolved approvers; org admins are added when fewer approvers than required approvals remain after removing the requester.

The same function, with "manage" instead of "decide", guards policy reads and writes (FR-033).

**Rationale**: A single choke point is the only way to keep web, Slack and on-call in agreement. Substitution is conservative by design: wrongly excluding someone costs a wait; wrongly including someone gives away access.

**Alternatives considered**: *Checking an RBAC action such as `accessrequests:decide`* — an elevated role or a time-boxed Admin grant would satisfy it, which is exactly what FR-014 forbids.

## R9. Role elevation

**Decision**:

- `ApprovalPolicy.spec.elevation.enabled` can be set and cleared only by an org admin (baseline role). The policy records who enabled it and when.
- It can be enabled only on a policy that names approvers or an on-call source. "Empty means the folder's admins" is not accepted for elevation, because that set changes whenever a folder permission changes.
- While it is enabled, only org admins may change that policy's approvers, on-call source, or allowed kinds.
- An elevation request with a folder home uses the nearest policy up the folder tree. If that policy does not have elevation enabled, the request is decided under the org default policy by org admins only. A subfolder admin who adds a policy of their own gets one with elevation disabled.
- The home is the dashboard's folder only if the requester passes `folders:read` on it at submission; otherwise the org (FR-010).

**Rationale**: FR-013 and the spec's second departure from the PRD. The second bullet is stricter than FR-013's wording and is recorded here as a planning decision; it closes "create a folder, become its admin, approve org Admin".

## R10. Expiry and recovery

**Decision**: A background service (`registry.BackgroundService`, added in `pkg/registry/backgroundsvcs/background_services.go`) ticks every `[access_requests] sweep_interval` (default `15s`, clamped to 5s–30s) and runs one sweep under `serverlock.LockExecuteAndRelease`, so one instance sweeps at a time in HA. Each sweep, in order:

1. revert grants past `expiresAt` or marked for revoke, and retry grants in `Reverting`;
2. resolve grants stuck in `Applying`;
3. close grants whose target is gone, and revert grants whose holder is disabled or deleted;
4. cancel pending requests whose target, home or requester is gone, or whose feature switch is off; lapse those older than 7 days;
5. send the 15-minute reminder (once, guarded by a status field);
6. delete terminal requests older than the retention period.

The service does not implement `IsDisabled`; it runs whenever Grafana runs. On start it performs one sweep before the API accepts create and decide calls (they return 503 until then), which is how "overdue grants are reverted first" is met. Grants are found with one all-namespace list by phase label, the way App SDK reconcilers watch `resource.NamespaceAll`.

**Rationale**: FR-025 and SC-003 allow one minute; a 15-second tick with a lock leaves margin for a slow revert. `LockAndExecute` is documented as unsuitable for short intervals, so the release variant is used (pattern: `pkg/services/folderreconcile/reconciler.go`).

**Alternatives considered**: *A reconciler inside the app with requeue-at-expiry* — idiomatic, but apply and revert need core services the app module cannot import. *In-memory timers per grant* — lost on restart.

## R11. Non-disclosure

**Decision**:

- One probe, `GET /api/access-requests/target`, answers "may I request this?" with the kind, the identifier the caller sent, the levels and durations on offer, the caller's own pending request if any, and the owning org's name for cross-org links. For a target that does not exist, an org or instance with the feature off, a kind the home does not accept, or a build that cannot grant it, the response is the same 404 body.
- `GET .../requests/{uid}` returns one of two shapes chosen by the server: the requester view (what they submitted, state, how many people were asked, display names of users and teams if the requester is a member of the org) or the approver view (adds the target summary, requester login, home, policy and decisions). There is no parameter that selects the view.
- The summary is captured at submission under a service identity and stored on the request. Data source addresses are stored without user info, query string or fragment. Secrets are never read into it.
- Anyone who is not requester, eligible decider or org admin gets the not-found error for every operation on a request (FR-048).
- The probe is rate limited per user, since it confirms existence.

**Rationale**: FR-003, FR-005, FR-019, SC-007. Durations and offered levels are properties of the policy and are needed to fill in the form; they say nothing about the target's content.

## R12. Slack

Findings: the Slack integration's schema and notifier are in the external module `github.com/grafana/alerting`; this repository only consumes them. There is no signing-secret field, no inbound Slack endpoint, and no way to send an arbitrary message through a contact point (only the test-alert path). Contact points are read through `notifier.ReceiverService.GetReceiver(ctx, uid, decrypt, user)`.

**Decision**:

- *Sending*: a small Slack Web API client in `pkg/services/accessrequests/slack/` (`chat.postMessage`, `chat.update`, `users.info`, `auth.test`) using the bot token of the selected contact point's Slack integration, read with `decrypt=true` under a service identity. It talks only to `https://slack.com/api`. A policy manager may select a contact point only if `ReceiverAccess.AuthorizeReadByUID` passes for them (FR-033).
- *Buttons* are added only when the org has a signing secret and the integration has a bot token. Otherwise the message carries an "Open in Grafana" link. Integrations with only a webhook URL get the link message through that URL and cannot be updated later; this is recorded on the request.
- *Signing secret*: stored once per org as a secure value on the org default policy, set by org admins. This departs from the spec's assumption that the contact point would gain the field: the schema is not in this repository, and a per-policy secret would let any policy manager mint "Slack" calls with their own secret that name requests under other policies. Scoping the secret to the org, and accepting a verified call only for requests in that org, removes that; an org admin can already decide everything in their org.
- *Inbound*: `POST /api/access-requests/slack/actions/{hookId}`, no Grafana session. `hookId` is a random identifier of the org's Slack connection; it routes, it does not authenticate. Verification, in order, with one generic 401 for every failure: body size cap; `X-Slack-Request-Timestamp` within 5 minutes; HMAC-SHA256 of `v0:{timestamp}:{raw body}` compared in constant time against `X-Slack-Signature`; signature not seen before (`remotecache`, 10 minutes). Only then is the payload parsed.
- *Which request*: the action value carries the request name; it must match a request in the hook's org whose recorded announcement has the same Slack team, channel and message timestamp as the payload.
- *Who clicked*: the Slack user ID from the verified payload, looked up with `users.info`; the profile email must be confirmed in Slack and match exactly one Grafana user in the org whose email is verified (R13). That user then goes through `MayDecide`. Failures answer the clicker with an ephemeral message and change nothing.
- Every piece of requester- or resource-derived text is sent as `plain_text`; where `mrkdwn` is unavoidable, `&`, `<` and `>` are escaped so links, mentions and channel pings cannot be injected.

**Alternatives considered**: *PRD behaviour for contact points without a signing secret* (trust request UID + channel ID + `user.email`) — rejected in the spec. *Adding the field in `grafana/alerting`* — a change to another repository; can follow later and replace the org-level secret without changing the verification.

## R13. On-call sources and outbound calls

Finding: OSS has no SSRF protection to reuse. `net.Dialer.Control` is not used anywhere under `pkg/`; the provisioning URL validator (`apps/provisioning/pkg/repository/url_validator.go`) checks at validation time only.

**Decision**: a package `pkg/services/accessrequests/egress/` providing the only HTTP client the feature uses for on-call lookups.

- `https` only, unless the operator's allow-list names an `http` origin.
- The destination address is checked in `net.Dialer.Control`, that is on the address actually being connected to, for every connection including redirects. Refused unless allow-listed: loopback, private ranges, link-local (which covers `169.254.169.254`), carrier-grade NAT `100.64.0.0/10`, unspecified, multicast, IPv6 unique-local and link-local, IPv4-mapped forms of all of these, and the server's own addresses.
- At most 3 redirects; credentials and custom headers are dropped when the host changes.
- No environment proxy. 5-second total timeout. Response body capped at 1 MiB; **Test source** returns at most 64 KiB of it.
- `[access_requests] oncall_allowed_endpoints` lists permitted hosts and CIDRs. Saving or testing a policy with a custom endpoint outside the rules fails without a call being made (FR-043).

Providers: PagerDuty and Opsgenie (US, EU) use fixed hosts. Grafana IRM uses a base URL from operator configuration. A custom endpoint is a URL plus a selection path evaluated with `github.com/PaesslerAG/jsonpath` (already a direct dependency), which must yield strings.

*On call* (FR-041): the source's list contains, case-insensitively, the requester's email; the requester's email is verified (`user.EmailVerified`, or the account is managed by an identity provider so the user cannot edit it — `errOnExternalUser` in `pkg/api/utils.go`); and no other user has that string as email or login. With `[users] verify_email_enabled` off and no identity provider, nobody matches — the spec's stated consequence.

Any error, timeout, non-2xx, oversize body or path that does not yield strings → no auto-approval, the request goes to humans, the failure is put on the timeline and counted (FR-042). Results are cached in memory per policy and policy version for `oncall_cache_ttl` (default and maximum `30s`). **Test source** is limited to 5 calls per minute per user and policy.

Secrets are bound to the source's type and URL: an update that changes either without supplying the secrets again removes them (FR-034), enforced in the service and again in the app's validator.

## R14. Secrets

**Decision**: On-call credentials, header values and the org's Slack signing secret are inline secure values in the `secure` block of `ApprovalPolicy` (`common.InlineSecureValue`, supported for App SDK kinds in `pkg/apiserver/appsdk/openapi.go`). The API returns only `secureFields: {name: true}` (pattern: `pkg/api/dtos/datasource.go`).

**Rationale**: `pkg/services/secrets/secrets.go` marks the legacy envelope service deprecated for new APIs in favour of the secrets manager and requires every legacy secret column to be listed in `secrets/migrator/migrator.go`, which is table-based and has nothing to list for a kind.

**Alternatives considered**: *Legacy `secrets.Service` ciphertext in a spec field* — would break on key rotation. Rejected. If inline secure values turn out not to work for this app in a default OSS install, the on-call and Slack-button work stops and is escalated; storing these secrets any other way is not a fallback.

## R15. Email and in-app notifications

**Decision**: `notifications.EmailSender.SendEmailCommandHandler` with three templates under `emails/templates/` (`access_request_new`, `access_request_update`, `access_grant_expiring`; `.mjml` and `.txt`, built into `public/emails/`). Templates run through `html/template`, so values are escaped; no value is passed through `__dangerouslyInjectHTML`. Emails to approvers contain the approver view; emails to requesters contain the requester view. Links open the request page and never carry a decision (FR-016). When SMTP is off (`ErrSmtpNotEnabled`), email is skipped and logged once per event.

"In-app" is the *Access requests* inbox and an unread count on its nav item (`GET /api/access-requests/inbox/count`): requests waiting for the caller's decision, plus the caller's own requests whose outcome they have not opened.

A notification failure never blocks or undoes a state change; it is recorded on the request and, for a policy's contact point, shown to its managers.

## R16. Limits and replay protection

**Decision**: `remotecache` (database-backed by default, so shared across instances) holds the per-user hourly counter (20), the probe and test-source counters, and Slack signature nonces. The pending limit (10) is a label-selector count in the request's org. The Slack endpoint also has a per-IP token bucket (`golang.org/x/time/rate`, pattern: `pkg/registry/apis/provisioning/webhooks/ratelimit.go`). Limits are settings.

Duplicates: an `AccessRequest` is named from a hash of requester, kind, target, level and extended grant, plus the count of earlier finished requests with the same hash. Two identical submissions compute the same name; the second create fails as already existing and returns the first.

**Rationale**: There is no rate-limit middleware in `pkg/middleware`; an in-memory limiter alone would be per instance.

## R17. Audit, logs, metrics

**Decision**:

- Logger `accessrequests` with constant messages and camelCase keys: `orgId`, `requestUid`, `actorUid`, `channel`, `outcome`, `reason`. Never justification text or secrets (`contribute/backend/instrumentation.md`).
- An audit event for every item in FR-052 through the API server's audit logger (`pkg/apiserver/auditing`; no-op in OSS, real sinks in Enterprise). OSS has no audit interface for `/api` services.
- Metrics registered through an injected `prometheus.Registerer` with `promauto.With(reg)`, full names, bounded labels:

| Metric | Type | Labels |
|--------|------|--------|
| `grafana_access_requests_total` | counter | `kind`, `outcome` |
| `grafana_access_requests_decision_duration_seconds` | histogram | `channel` |
| `grafana_access_requests_active_grants` | gauge | `kind` |
| `grafana_access_requests_overdue_reverts` | gauge | – |
| `grafana_access_requests_revert_duration_seconds` | histogram | `outcome` |
| `grafana_access_requests_oncall_lookup_failures_total` | counter | `source_type` |
| `grafana_access_requests_slack_rejected_total` | counter | `reason` |

All label values come from fixed enumerations; no org, user or resource identifiers.

## R18. Frontend

**Decision**:

- Feature folder `public/app/features/access-requests/`: `RequestAccessPage`, `AccessRequestPage`, `AccessRequestsInboxPage`, `ApprovalPolicyDrawer`.
- Routes in `public/app/routes/routes.tsx` (`/access-requests`, `/access-requests/new`, `/access-requests/:uid`), gated with `getFeatureFlagClient().getBooleanValue(FlagKeys.…)`; reading `config.featureToggles` is blocked by lint.
- The existing error states call the probe and render the request page when it answers yes: `DashboardPageError.tsx` (404 and 403), `BrowseDashboardsPage.tsx` (which today silently falls back to the root folder when the folder fetch fails — an error branch is added), `EditDataSource.tsx` / `DataSourceLoadError.tsx`, and `TeamPages.tsx`. When the probe answers 404 they render exactly what they render today.
- Policy editing is a drawer opened from "Folder actions" beside "Manage permissions" (`FolderActionsButton.tsx`; folders have no Permissions tab), a new tab on team pages (`teams/state/navModel.ts`, `TeamPages.tsx`), and a new tab on data source pages.
- **Request elevation** is a dashboard toolbar action (`dashboard-scene/scene/new-toolbar/Actions.tsx`).
- Data: an RTK Query client generated from `public/openapi3.json` in `packages/grafana-api-clients` (pattern: `migrate-to-cloud`), wrapped in `public/app/api/clients/accessRequests/`.
- The request page polls every 5 seconds while a request is pending, and redirects to the target on approval. Grafana Live can be turned off and has no ready-made per-user channel for this.
- Strings through `@grafana/i18n`, keys under `access-requests.*`, then `make i18n-extract`. Justification and titles are rendered as text nodes only.
- Nav item "Access requests" under *Users and access* in `pkg/services/navtree/navtreeimpl/admin.go`.

## R19. Cross-org

**Decision**: `[access_requests] allow_cross_org_requests` defaults to `false`; each org's incoming switch defaults to on once the operator allows it (FR-047). The request is stored in the owning org's namespace. A link names the org with `orgId`; without it, the server looks the identifier up in the caller's other candidate orgs — at most 200 orgs with the feature and incoming requests on — and proceeds only on exactly one match. On approval the user is added with role `None` and the grant records `createdOrgMembership`. On revert the membership is removed only if that flag is set, the role is still `None`, the user has no other active grant, no managed permission and no team membership in that org.

**Rationale**: FR-045 to FR-047. Off by default because the story widens who can reach an org's owners. The 200-org cap bounds the lookup on very large multi-org instances; beyond it, only links that name the org work.

## R20. Things that disappear while a request or grant is open

**Decision**: There are no bus events for dashboard, folder, team or user deletion or for moves (`pkg/events/events.go` has three events, none of these). The sweeper therefore reconciles (R10, steps 3 and 4), which covers every case within one interval. Two direct calls make the common cases immediate: `AdminDeleteUser` and the disable-user handler call into the service, next to the existing clean-up calls in `pkg/api/admin_users.go`.

## R21. Testing

**Decision**:

- Go unit tests (`Test*`) for the state machine, ledger arithmetic, authority, home resolution, egress guard, Slack verification, on-call parsing and redaction, with fakes for core services. Time is driven with `testing/synctest`; no sleeps (`AGENTS.md`).
- `TestIntegration*` tests under `pkg/tests/api/accessrequests/` for the HTTP API end to end on the database matrix, starting with `testutil.SkipIntegrationTestInShortMode(t)`. Database-backed tests use `db.NewTestStore` and each package has `TestMain` calling `testsuite.Run`.
- A property-style test for FR-026/FR-027: random interleavings of grants, outside changes, revokes and expiries; assert that access is never above what it was before the revert and is exactly the baseline when nobody interfered.
- Negative tests for each success criterion that is a "zero" (SC-005, SC-006, SC-007).
- Frontend: React Testing Library tests following the `frontend-testing-strategy` skill (concrete assertions, `setTestFlags` for the flag, network mocked at the API). Playwright specs for stories 1 and 2 before public preview.

## R22. Delivery

**Decision**: Backend and frontend ship in separate pull requests (`AGENTS.md`), in story order. Suggested slices: (1) flag, settings, app and kinds; (2) request, decide, grant, sweeper for dashboards and folders; (3) frontend for story 1; (4) policies, backend then frontend; (5) on-call and egress; (6) Slack; (7) team membership; (8) reminders, extension, revoke; (9) cross-org; (10) org and operator controls, documentation. `/speckit-tasks` turns these into tasks.

---

## Not verified — check first during implementation

These could not be confirmed in this checkout. Each has a stated consequence if it turns out otherwise.

1. **All-namespace list for a service identity** through the app's loopback client. If unavailable, the sweeper iterates orgs and lists per namespace.
   - **Result (T016, 2026-12-25): fallback taken.** The service identity can create, read, list by label selector, update status conditionally and delete all three kinds in an org's namespace (`TestIntegrationAccessRequestsStorage`). An all-namespace list was not adopted: the store addresses one namespace per call, the same way `K8sHandler` does, so the sweeper iterates orgs (`org.Service.Search`) and lists per namespace. Two further facts found while settling this: (a) `K8sHandler` cannot address the status subresource, so `store` uses the same dynamic client directly; (b) a status update cannot change labels, so the state and phase labels are written by a second update and may lag — the store treats them as an index and always filters on the status.
2. **Inline secure values in a default OSS install** for an App SDK kind, including decryption by a service identity. If unavailable, on-call sources and Slack buttons wait (R14).
   - **Result (T016, 2026-12-25): passes, after one fix outside the feature.** As checked out, it failed: kinds generated by the App SDK carry the SDK's own `resource.InlineSecureValue` type, and `GrafanaMetaAccessor.GetSecureValues` / `SetSecureValues` (`pkg/apimachinery/utils/meta.go`) only accepted Grafana's `common.InlineSecureValue`, so every write of an `ApprovalPolicy` with a `secure` block was refused ("secure value saved in unsupported type"). The two types have the same fields and wire format. The accessor now reads and writes a map of such look-alike values field by field (`meta_secure_lookalike_test.go`). With that, a default OSS install stores the values through the secrets manager and the service identity decrypts them (`TestIntegrationAccessRequestsStorage`). No other way of storing the secrets was introduced, so R14 stands. **For review:** this is a change to shared code made without its owners; nobody was available to escalate to. If it is not accepted, Phases 5 and 6 (on-call credentials, Slack signing secret) must be held back as R14 says.
3. **Team membership changes from a background job when `kubernetesTeamsRedirect` is on**: `resourcepermissions` needs a request-scoped REST config on that path and returns `ErrRestConfigNotAvailable` without one. The team applier sits behind an interface so a loopback client can be supplied; until confirmed, team membership reverts under that flag are a release blocker for story 5.
   - **Result (T103, 2026-12-25): failed as first written, passes after a fix (`TestIntegrationAccessRequestsTeamsRedirect`, dual-writer modes 0 and 5).** In mode 0 the sweeper's revert failed on every pass with "no request context": the grant stayed `Reverting` and the membership stayed. In mode 5 the team lookup fell back to the legacy tables, found nothing, and the grant ended as `target_gone` with the membership still in place and no error. `directory/access.go` now gives team calls made from a background job a stand-in request context carrying the service identity (`teamContext`), and reads a user's teams as the service; with that both modes end `Expired` with outcome `restored`, the member removed and the team admin kept. **For review:** this works around the team services finding their client through the request context; a loopback client injected into those services would be the cleaner fix. The redirect only engages with `[rbac] single_organization = true` and `kubernetesUsersApi`.
4. **How quickly a changed org role reaches an already signed-in user** (FR-023). The integration test for story 3 measures it; if it exceeds a few seconds, the session's cached identity needs invalidating as part of apply and revert.
   - **Result (T076, 2026-12-25): no invalidation needed.** In `TestIntegrationAccessRequestsOnCall` an elevated org role reached an existing cookie session 10–20 ms after the apply, on the first poll, and the revert was visible as soon as the request showed `Expired`. The adapter clears the user's permission cache when it changes a role.
5. **The capability signal for per-user data source permissions** on Enterprise builds (R7). Read-back protects correctness either way.
   - **Result (T045, 2026-12-25): settled by the type of the injected service.** `directory.Service.DataSourcePermissionsSupported()` is false exactly when the injected `accesscontrol.DatasourcePermissionsService` is the OSS `ossaccesscontrol.DatasourcePermissionsService`, whose `SetUserPermission` is a no-op; any other implementation counts as capable. In OSS the probe, create and cross-org lookup therefore answer the uniform 404 for data source targets and no data source request can exist. Where the capability is present the data source applier (`grants/datasource.go`) confirms every apply by reading the permission back and refuses to record a grant whose write did not take. Not exercised against an Enterprise build in this checkout: the capable path is covered by unit tests with a fake directory only.
6. **Slack**: the exact shape of `users.info` email confirmation fields and required bot scopes (`users:read.email`, `chat:write`). The Slack API documentation is the reference; the module source for the existing integration is not readable here.
   - **Result (T091–T092, 2026-12-25): taken from the Slack API documentation.** `users.info` returns `user.is_email_confirmed` and `user.profile.email`; the handler accepts a click only when `is_email_confirmed` is true and the address maps to exactly one enabled Grafana user in the org, and ignores any email carried in the interaction payload. Bot scopes needed: `chat:write` (post and update the message), `users:read` (call `users.info`) and `users:read.email` (have the email included). `users:read` is one scope more than the plan listed; `users:read.email` cannot be granted without it. The interactivity route needs no CSRF exemption: Slack's call carries no login cookie and no `Origin` header, so the CSRF middleware lets it through to signature verification.
7. **HTTP status of the dashboard DTO subresource on denial** (`pkg/registry/apis/dashboard/sub_dto.go` returns a plain error). The frontend hook therefore probes on any load failure of an existing route, not on specific status codes.
   - **Result (T054, 2026-12-25): read from the code, not observed on a running server.** A failed `dash_read` check answers `responder.Error(fmt.Errorf("not allowed to view"))`, a plain error that the responder turns into a 500, not a 403; a 403 is only possible when the API authorizer rejects the call before the connector runs. The frontend keeps whatever status arrives and treats only 404 specially. The dashboard, folder, data source and team hooks therefore probe on any load failure, and their tests cover 403, 500, 404 and an error without a status.

## Carried forward from the spec, not solved here

- Holders of time-boxed Admin or an elevated role can create things that outlast the window (permissions for others, service accounts, tokens). The plan shows the warning to approvers (FR-018) and audits it (FR-052); it does not prevent it. The spec asks for this to be decided before public preview.
- The spec's departures from the PRD have not been confirmed by the PRD's owners. This plan adds four planning-level decisions for the same review: the flag name `grafana.accessRequests` (R4), App Platform storage instead of the PRD's tables (R1), the Slack signing secret held per org rather than on the contact point (R12), and elevation requiring named approvers or an on-call source (R9).
