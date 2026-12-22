# Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Every unknown in the Technical Context was settled here by reading the repository and choosing the option that best fits Grafana's existing patterns. Each entry gives the decision, why it was chosen, and what else was considered. The seven security deviations recorded in the spec's Assumptions are treated as **accepted requirements** for planning. They still need PRD-owner sign-off before GA (see R-25).

---

## R-01 API style: legacy REST service, not an App Platform (k8s) resource

- **Decision**: Build a backend service at `pkg/services/accessrequest/` with HTTP handlers registered under `/api/access-requests` from `pkg/api/api.go`. Store data in SQL tables through `sqlstore` migrations. Do **not** add an `apps/accessrequests` App SDK app in v1.
- **Rationale**:
  - The feature depends on transactional state machines: one outcome per request under concurrent decisions, conditional grant claims by the sweeper. It also makes cross-service side effects (managed permissions, team membership, org role) under a recorded-decision authority. SQL transactions with optimistic `version` columns express this directly.
  - The Slack interaction endpoint has no session and must be authenticated by signature. Cross-org preview and create touch an org the caller is not a member of. Neither fits namespaced k8s request authentication without custom authorizers.
  - The neighbouring IAM features this one builds on (`resourcepermissions`, `team`, `org`) still expose legacy REST alongside their k8s APIs. `resourcepermissions` is the closest analogue.
  - Keeping v1 out of `pkg/storage/unified/` avoids the two-way compatibility rules in `pkg/storage/unified/AGENTS.md`.
- **Alternatives considered**:
  - App Platform resources (`AccessRequest`, `ApprovalPolicy`) in unified storage. Rejected for v1: there is no transactional compare-and-swap across request, decision and grant, and the sweeper needs an indexed `ends_at` query. It can be revisited once the API is stable. The REST DTOs are shaped so they map 1:1 to future kinds.
  - A plugin or app plugin. Rejected because the feature must change core permissions and roles atomically, with the authority of the recorded decision.

## R-02 Applying grants: reuse the existing permission services, with service identity

- **Decision**: Grants are applied through existing services only:
  - **Dashboard / folder / data source**: `accesscontrol.PermissionsService.SetUserPermission`. Use the dashboard, folder and data source permission services from `pkg/services/accesscontrol/ossaccesscontrol/`, with levels `View`/`Edit`/`Admin`; data source `Query`/`Edit`/`Admin`.
  - **Team membership**: the team permissions service, `SetUserPermission(..., "Member")`. That is how `teamimpl.AddOrUpdateTeamMemberHook` is reached today.
  - **Basic role**: `org.Service.UpdateOrgUser`.
  - **Cross-org membership**: `org.Service.AddOrgUser` with role `None`.

  Calls run under a service identity (`identity.WithServiceIdentityContext` for the request's org). The *grant engine* is the only code path that may call them for a user other than the caller. It accepts only an `Approved` request ID, never caller-supplied targets (FR-031).
- **Before-state capture (FR-033)**: in the same unit of work, the engine reads the user's current direct managed permission on the resource, the current team membership and permission, the current basic role and whether the user was already an org member. It stores that in `access_grant.previous_*`.
- **Rationale**: Managed permissions are "ordinary Grafana access" (FR-030). Search, alerting, Explore and the k8s authorizers (including the Zanzana dual-write path that `resourcepermissions` already handles) then treat the grant exactly like a permanent assignment. Using the service rather than raw SQL keeps the dual-write and hooks consistent.
- **Alternatives considered**:
  - A separate "temporary permission" table consulted by the evaluator. Rejected: every evaluator, the search filter and Zanzana sync would need changes, which the spec forbids ("does not change how they work").
  - Fixed/custom role assignment with expiry. Not available in OSS, and broader than requested.

## R-03 Revert semantics (FR-034)

- **Decision**: On end or revoke, the engine compares the **current** state with what the grant **set**:
  - **Managed permission**: if the current direct user permission equals `applied_level`, then restore `previous_level` (via `SetUserPermission`), or remove it (`SetUserPermission(..., "")`) when there was none. If it differs, someone changed it during the window: leave it and record `revert_outcome=skipped_changed`.
  - **Team**: remove membership only if `previous_member=false` and the user is still a plain `Member` (not promoted to team Admin).
  - **Basic role**: restore `previous_role` only if the current role equals `applied_role`.
  - **Cross-org**: run `RemoveOrgUser` only if `created_org_membership=true` and there are no other active grants in that org. The user must also have no managed permissions or team memberships in that org other than this grant's, and a basic role still `None`. Otherwise remove only the grant's own access.
  - **Target deleted**: a missing target is a successful revert (`revert_outcome=target_gone`).
- **Rationale**: This is the literal reading of FR-034, and it never removes access that was given separately.
- **Alternatives considered**: Unconditional restore of the previous state, which is the PRD wording. Rejected by the spec (Assumptions: "Revert semantics").

## R-04 Overlapping role elevations

- **Decision**: There is at most one `active` grant of kind `role_elevation` per (user, org), enforced by a partial-uniqueness emulation: a `role_slot` column set to `"<org>:<user>"` while active and `NULL` otherwise, with a unique index. Dialect-agnostic: SQLite, MySQL and Postgres all allow multiple NULLs in a unique index. A newer approval runs in one transaction:
  1. mark the old grant `ended` (`end_reason=superseded`);
  2. copy its `previous_role` into the new grant;
  3. apply the new role.
- **Rationale**: Matches the spec's edge case ("keeps the role the user had before the first elevation").

## R-05 Concurrency: one outcome per request

- **Decision**: `access_request.version` gives optimistic concurrency. Every transition is `UPDATE … SET state=?, version=version+1 WHERE id=? AND state='pending' AND version=?`. If 0 rows are affected, re-read and return `409 Request already {state}` (FR-022). A decision row is inserted only in the same transaction that succeeded. Two-approval policies count distinct `actor_user_id` in `access_request_decision` inside the transaction. `UNIQUE(request_id, actor_user_id)` prevents double-counting.
- **Alternatives considered**: `serverlock` per request. Too coarse, and it has no read-your-write semantics. `SELECT … FOR UPDATE` is not portable to SQLite.

## R-06 Sweeper and scheduling (FR-016, FR-035, FR-036, FR-038)

- **Decision**: An `accessrequest.Sweeper` registered as a `registry.BackgroundService` in `pkg/registry/backgroundsvcs/background_services.go`. Every `sweep_interval` (default 60s) it runs inside `serverlock.LockExecuteAndRelease("access-requests-sweep", …)` and does four jobs:
  1. revert `active` grants with `ends_at <= now`;
  2. send reminders for `active` grants with `ends_at - 15m <= now` and `reminder_sent_at IS NULL`;
  3. expire `pending` requests older than 7 days;
  4. cancel `pending` requests in orgs where the feature is off, and requests whose target, requester or org membership is gone.

  Each row is claimed with a conditional update, so a run interrupted halfway is safe to repeat. On startup the service runs one sweep immediately, which covers FR-035's "server down" case. The sweeper runs **whenever the instance setting `enabled` was ever on**, which is detected by the existence of `active` grants. It runs regardless of the feature toggle, org setting or elevation setting, so FR-036 holds: if the toggle is turned off, the sweeper still starts when un-reverted active grants exist.
- **Rationale**: `serverlock` is the repo's standard HA singleton mechanism (used by cleanup and alerting). Conditional claims make double execution harmless.
- **Testing**: use `testing/synctest` with a fake clock (AGENTS.md: no sleeps).

## R-07 Permission cache invalidation, including HA (FR-032)

- **Decision**: After apply and after revert, call `accesscontrol.Service.ClearUserPermissionCache` for the user in the affected org. For basic-role changes, also invalidate any authn/identity cache keyed by the user (verified during implementation, see the `authn`/`usersync` code). For HA, every instance runs a lightweight **grant-change watcher**. Every 5s it reads `access_grant` rows whose `updated_at` is later than its watermark and clears the cache for those users locally.
- **Rationale**: `ClearUserPermissionCache` is local (`localcache`) in `acimpl`. The instance that applies the change gives "next request" semantics. Other instances converge within 5s, which is well under the spec's "within seconds" for revoke and SC-003's 2 minutes.
- **Alternatives considered**:
  - A remote cache (Redis) pub/sub. Not always configured.
  - Lowering `PermissionCacheTTL`. That is global and costly.

## R-08 Approver resolution and the four-eyes / no-escalation rules (FR-012 to FR-014, FR-019 to FR-021)

- **Decision**: `resolver.Resolve(ctx, request) → []Approver` runs at creation and again whenever a decision arrives (the deciding user is re-checked live). The steps:
  1. Find the effective policy. Folder: walk up the ancestors via `folder.Service.GetParents`, then fall back to the org default policy. Team / data source: its own policy, then the org default.
  2. Expand users and teams from the policy. Policy approvers are honoured only if the policy's `updated_by` user **currently** holds Admin on the home or is an org admin ("named by someone who holds that Admin", FR-020). Otherwise fall back to the Admins of the home.
  3. With no policy approvers, use the users who hold Admin on the home: direct user, team-inherited and basic-role holders of the `Admin` managed permission. For the org home, use the org admins.
  4. Remove the requester (FR-019).
  5. For `role_elevation`, drop users whose basic role is below the requested role (FR-020).
  6. If the set is empty, use org admins minus the requester, again filtered by step 5. If that is still empty, set `no_eligible_approver=true`.

  The resolved set is stored in `access_request_approver`, which is used for notification and visibility. At decision time, `canDecide(user, request)` re-applies the eligibility checks (2), (4) and (5), and lets any org admin decide even if they are not in the stored set (FR-014).
- **Home validation (FR-013)**: The server derives the home from the target. For a dashboard that is its folder, or the org for root dashboards (the "General" level is treated as the org home). A client-supplied home must equal it. For elevation, a folder home is accepted only if `dashboards:read` is satisfied for at least one dashboard in it, checked with the search service under the requester's identity. Otherwise the request is silently re-homed to the org.
- **Elevation on folder homes (FR-028 vs. US3 AS1)**: The built-in default (no org-default row) and an org-default policy allow `role_elevation` on folder homes, because neither was chosen by a non-admin. An explicit folder policy allows elevation only if `updated_by_org_admin=true`. If the effective folder policy does not allow elevation, the request is **re-homed to the org** instead of refused, mirroring FR-013's fallback. It is refused (`403 kindNotAllowed`) only if the org home also disallows it or `role_elevation_enabled=false`. Resource and team kinds that a policy excludes are refused (US2 AS6).

## R-09 Resource summary and disclosure (FR-007 to FR-011)

- **Decision**: `summary.Build(ctx, target, audience)` reads under a service identity and returns two layers. `public` holds kind, title, folder path (titles only), org name and approver display names. `restricted` holds description, tags, child dashboard titles (up to 20), and data source type, URL and database. `restricted` is persisted in the snapshot but serialized only when the viewer is an approver or org admin. The data source `user`, `basicAuthUser`, `jsonData` and secure fields are never read into the struct. Approvers are serialized as `{uid, displayName}` (display name = `name`, falling back to `login` **only for approvers and admins viewing**; requesters see `name` or "A Grafana user").
- **Enumeration (FR-011)**: Unknown IDs, resources the user cannot request and resources in orgs that are off for the feature all return the same `404 {"messageId":"accessrequests.notRequestable"}` body with constant-shape timing (no early return before the rate limiter). The rate limit is a per-user token bucket (`golang.org/x/time/rate`, kept in a bounded LRU keyed by user UID): preview 30/min, create 10/min. Over the limit, the endpoint returns 429.

## R-10 Request page placement in the frontend (FR-003, FR-005)

- **Decision**: A new feature folder, `public/app/features/access-requests/`, with an RTK Query API slice (`api/accessRequestsApi.ts`) generated from the OpenAPI spec, following the `public/app/api/clients` pattern. It contains:
  - **`AccessRequestPrompt` component**. It is rendered in place of the not-found and forbidden state in: the dashboard-scene load error path (`DashboardScenePageStateManager` 404/403), the browse-dashboards folder page (`/dashboards/f/:uid`) and the data source edit page (`/connections/datasources/edit/:uid`). It is gated by `config.featureToggles.accessRequests && config.accessRequests.enabled`.
  - **Routes**: `/access-requests` (inbox: *To review* / *My requests* / *Active grants*), `/access-requests/:uid` (request card and decision UI), `/access-requests/new?kind=…&target=…&orgId=…&home=…` (generic entry for elevation and runbooks).
  - **Entry points**: a dashboard **⋯** menu item "Request elevation" (dashboard-scene toolbar menu), a profile-page "Request role elevation" button (the "general location outside dashboards"), and a team page "Request to join" button.
  - **Policy editor**: an "Approval policy" tab next to *Permissions* on the folder, team and data source pages. Org default policy and org settings go under *Administration → Users and access → Access requests*.
- **Auto-navigate on approval (US1 AS4)**: The request page polls `GET /api/access-requests/:uid` every 5s while `pending` (RTK Query `pollingInterval`, paused when the tab is hidden). When the state becomes `approved`, it does `locationService.replace(targetUrl)` with a full reload (`window.location.assign`), so the boot data and permissions refresh.
  - Alternative considered: Grafana Live push to a per-user channel. Rejected for v1 as extra moving parts. Polling is bounded to open request pages.
- **Testing**: follow the `frontend-testing-strategy` skill. Use RTL plus MSW handlers for the API slice, and Playwright for the US1 flow.

## R-11 In-app notifications

- **Decision**: Grafana has no persistent per-user notification store. `features/notifications/StoredNotifications` is a client-side toast history. "In-app" is therefore delivered as:
  - an **Access requests** nav item (under the user's profile and under *Administration → Users and access*) with a badge count of requests awaiting the viewer's decision plus own requests decided since the last visit (`GET /api/access-requests/counts`);
  - a toast (`appEvents`) when a polled request changes state.

  The per-user "seen" watermark is stored in `access_request_seen` (user, last_seen_at).
- **Alternatives considered**: Building a generic notification-center service. That is out of scope and should be a separate feature.

## R-12 Email

- **Decision**: Add MJML and text templates to `emails/templates/`: `access_request_new` (approvers), `access_request_decided` (requester), `access_request_expiring` (requester, Extend link) and `access_grant_revoked`. Compile them to `public/emails/` with the existing `emails/` build. Send through `notifications.Service.SendEmailCommandHandler` asynchronously (`SendEmailCommandHandlerSync` is not used, so a failure never blocks a request). Links point to `/access-requests/:uid`. They are plain links, never one-click decisions (FR-018). All user text goes through the template's HTML escaping (`html/template`).

## R-13 Slack: reuse alerting contact points, add a signing secret (FR-039 to FR-043)

- **Decision**:
  - **Contact point lookup**: the policy stores the contact point (receiver) UID. At notify time the service calls the ngalert `ReceiverService.GetReceiver(ctx, uid, decrypt=true, serviceIdentity)` and takes the first Slack integration.
  - **Signing secret**: add an optional secure field `signingSecret` to the Slack integration schema. The Slack notifier and schema live in the `github.com/grafana/alerting` module (`notify/receivers/slack`), so this needs a small upstream change plus a `go.mod` bump. The notifier ignores the field when sending alerts. The contact-point form shows it automatically from the schema. The plan tracks it as a prerequisite PR (backend, separate from the frontend per AGENTS.md).
  - **Posting**:
    - With a **bot token** (`token` + `recipient`): `chat.postMessage` with Block Kit. Store `channel` and `ts` in `access_request_notification`, so `chat.update` can show the outcome.
    - With an **incoming-webhook URL**: link-only message with no buttons. Incoming webhooks return no `ts`, so the message cannot be updated. The link opens the live request page, which always shows the current state. This is the documented interpretation of FR-023 "update the Slack message **if one was posted** [that can be updated]"; FR-039's "exactly one message" wins over posting a follow-up.
  - **Buttons**: only when the contact point uses a bot token **and** has `signingSecret`, or when a `SlackAppVerifier` (interface with a no-op OSS implementation and an Enterprise/Cloud hook for the Grafana Slack app) says the channel is app-managed.
  - **Inbound endpoint**: `POST /api/access-requests/slack/interactions`. It is unauthenticated at the HTTP layer (registered without `reqSignedIn`, with a body limit of 64 KiB). It does the following:
    1. Parses `payload.actions[0].value` = `<requestUID>` and `payload.channel.id` / `payload.message.ts`, and loads the stored notification by (requestUID, channel, ts).
    2. Verifies `v0=HMAC_SHA256(signingSecret, "v0:"+ts+":"+rawBody)` against `X-Slack-Signature` with `hmac.Equal`, using **that notification's** contact point secret.
    3. Requires `|now - X-Slack-Request-Timestamp| <= 5m`.
    4. Prevents replay by inserting the hash of `X-Slack-Signature` into `access_request_slack_replay`, unique, pruned after 10 minutes.
    5. Resolves the clicker's email via `users.info` with the contact point's bot token. Payload emails are never trusted.
    6. Looks up Grafana users by email. Anything other than exactly one match means refusal.
    7. Passes the user to the same `Decide` path, with channel `slack`.

    Refusals reply with an ephemeral `response_url` message: "Please decide in Grafana: <link>". Every attempt is audited (FR-050).
  - **Plain text (FR-043)**: user text is sent as `plain_text` blocks, or as `mrkdwn` with `&`, `<` and `>` escaped and `verbatim: true`. That neutralises `<!channel>`, `<@U…>` and links.
- **Rationale**: Slack's documented request-signing scheme is the only way to authenticate the stateless callback. Looking up `users.info` with the bot token avoids trusting payload fields, which the spec allows only when the call is verified.
- **Alternatives considered**:
  - Storing the signing secret in the policy instead of the contact point. Rejected because FR-040 says contact points gain the setting.
  - A Slack OAuth app shipped in OSS. Out of scope.

## R-14 On-call sources (FR-044 to FR-047)

- **Decision**: An `oncall.Source` interface, `IsOnCall(ctx, email) (bool, error)`, with four implementations:
  - **Grafana IRM**: calls the IRM plugin's resource API through the plugin client (`plugins.Client.CallResource`, plugin `grafana-irm-app`) for the configured schedule IDs. The request goes through the plugin's own auth, with no stored key needed.
  - **PagerDuty**: `GET https://api.pagerduty.com/oncalls?schedule_ids[]=…` with `Authorization: Token token=…`, following pagination, and reading `user.email` with `include[]=users`.
  - **Opsgenie**: `GET https://api.{eu.}opsgenie.com/v2/schedules/{id}/on-calls?flat=true` with `GenieKey`. `onCallRecipients` are emails.
  - **Custom**: HTTPS `GET` with optional headers. A JSON path (`github.com/PaesslerAG/jsonpath`, or an equivalent already in `go.mod`; verify during implementation, otherwise use a minimal dotted-path plus `[*]` evaluator) selects a string array.

  Answers are cached per policy (`localcache`, TTL `oncall_cache_ttl`, default 30s) as a set of lowercase emails. Lookup is synchronous within request creation, with a 3s timeout. On error, the request is routed to humans and `grafana_access_requests_oncall_lookup_errors_total{source}` is incremented.
- **Trustworthy email (FR-045)**: The requester's email is trustworthy if `user.EmailVerified` is true, **or** the user is managed by an external identity provider. The latter holds when `user.IsExternallySynced` is set or a `user_auth` entry exists for an enabled provider whose settings make email sync authoritative. The check lives in a single helper, `trustedEmail(ctx, user) (string, bool)`.
- **Egress control (FR-047)**: A dedicated `http.Client` built from `pkg/infra/httpclient` with:
  - a custom `net.Dialer.Control`, which rejects resolved IPs that are loopback, link-local (including `169.254.169.254`), private (RFC 1918 and ULA `fc00::/7`), unspecified, multicast, or CGNAT `100.64.0.0/10`. The check runs at **dial time**, so it covers DNS rebinding and every redirect;
  - a `CheckRedirect` that requires `https` on every hop and allows at most 3 redirects;
  - a total timeout of 3s and a response body capped with `io.LimitReader` at 1 MiB;
  - `[access_requests] oncall_egress_allowlist` (CIDRs and hostnames), which explicitly re-allows internal targets.

  **Test source** (`POST /api/access-requests/policies/test-oncall-source`, org admin only) returns the status code, whether the path matched a string array, the parsed emails, and the JSON body pretty-printed and truncated to 4 KiB. A body is returned only when the dial passed the checks; blocked calls return just `{"error":"destination not allowed"}`.
- **Secrets**: API keys and header values are encrypted with `secrets.Service.Encrypt` (envelope encryption, as used by data sources) into `access_request_policy.oncall_secure_json`. They are never serialized back; responses show `secureFieldsSet: {apiKey: true}`, following the data source pattern.

## R-15 Feature toggle and settings (FR-052, FR-037, FR-048)

- **Decision**:
  - **Toggle**: add `accessRequests` to `pkg/services/featuremgmt/registry.go` with `Stage: FeatureStageExperimental`, `Owner: identityAccessTeam`, `Expression: "false"` and `Generate: {LegacyGo: true, LegacyFrontend: true}`, then run `make gen-feature-toggles`.
  - **Settings**: a new `[access_requests]` section in `conf/defaults.ini` and `conf/sample.ini`, parsed in `pkg/setting/setting_access_requests.go` into `cfg.AccessRequests`:
    - `enabled = false`
    - `max_grant_duration = 8h`, clamped to 24h with a startup warning
    - `sweep_interval = 60s`, minimum 10s
    - `allow_cross_org_requests = true`
    - `oncall_cache_ttl = 30s`
    - `oncall_egress_allowlist =` (empty)
    - `pending_timeout = 168h`, internal and not documented as tunable
  - **Frontend**: `config.accessRequests = { enabled, maxGrantDuration }` is exposed through frontend settings (`pkg/api/dtos/frontend_settings.go`).
- **Effective enablement**: toggle AND `enabled` AND the org's `access_request_org_settings.enabled` (default **true** once the instance is enabled). All user-facing endpoints return 404 when the feature is off. The sweeper is the exception (R-06).

## R-16 Access-control actions and fixed roles (FR-049)

- **Decision**: New actions in `pkg/services/accessrequest/accesscontrol.go`:
  - `accessrequests:create` (scope-less): granted to the `Viewer` basic role and to `None` through a fixed role `fixed:accessrequests:requester`, and assignable to `None` via basic-role seeding.
  - `accessrequests:read` and `accessrequests:decide`, with scopes `folders:uid:*`, `teams:id:*`, `datasources:uid:*` and `accessrequests:home:org`:
    - added to the managed-permission level **Admin** of folders, teams and data sources, by extending the `PermissionsToActions` maps in `ossaccesscontrol/folder.go`, `team.go` and `datasource.go`;
    - granted at `accessrequests:home:org` to org Admins through `fixed:accessrequests:admin`.
  - `accessrequests.policies:read` and `accessrequests.policies:write` on the same home scopes: Admin level plus org Admin.
  - `accessrequests.settings:write` and `accessrequests.oncall:write` (org-level, scope-less): org Admin only, via `fixed:accessrequests:admin` (FR-028).
  - `accessrequests.grants:revoke`, on the same home scopes as decide.

  Handlers check actions with `accesscontrol.EvalPermission` **and** the domain rules (FR-019/FR-020) in the service layer. Actions alone never authorize a decision.
- **Rationale**: FR-049 requires actions mapped to Admin levels. Adding them to the managed-permission maps makes existing folder, team and data source Admins work with no migration. Role elevation and the four-eyes rule cannot be expressed as RBAC, so they stay in the service.

## R-17 Programmatic access (FR-006)

- **Decision**: Every UI operation is a documented REST endpoint, annotated with swagger comments so `make swagger-gen` publishes them in `public/api-merged.json` and the generated RTK client. Service-account tokens can create requests for the service account itself and decide them if the service account is an eligible approver; the same rules apply. API keys of any kind can never call the Slack endpoint.

## R-18 Audit and logging (FR-050)

- **Decision**: Use a dedicated logger, `log.New("accessrequests.audit")`, with structured fields `event`, `requestUID`, `kind`, `actorUID`, `channel`, `outcome`, `reason` and `orgID`. An `AuditSink` interface defaults to a no-op in OSS, and the Enterprise auditing module can implement it (wired by Wire with an OSS default binding). Events: `create`, `decide`, `decide_refused`, `auto_approve`, `apply`, `revert`, `revoke`, `cancel`, `expire`, `policy_update`, `org_settings_update` and `slack_refused`.

## R-19 Metrics (FR-051)

- **Decision**: Follow `contribute/backend/instrumentation.md`. Namespace `grafana`, subsystem `access_requests`, registered once in a `metrics.go` constructor with `promauto.With(registerer)`. The `registerer` is injected through Wire to avoid duplicate registration in tests.
  - `grafana_access_requests_total{kind, state}` (counter, incremented on each transition into `state`)
  - `grafana_access_requests_time_to_decision_seconds{channel}` (histogram; buckets 1s, 5s, 10s, 30s, 1m, 5m, 15m, 1h, 4h, 24h, 7d)
  - `grafana_access_requests_active_grants{kind}` (gauge, refreshed by the sweeper)
  - `grafana_access_requests_oncall_lookup_errors_total{source}`
  - `grafana_access_requests_slack_interactions_total{outcome}`

  The labels are bounded enums. There are no user, org or resource labels.

## R-20 Data model storage details

- **Decision**: Tables are created in `pkg/services/sqlstore/migrations/accessrequest/` and registered from `migrations.go` behind no toggle; migrations always run, as for other features. Rows use string `uid` (`util.GenerateShortUID`) for the API and `int64` `id` for joins. Times are stored as `DATETIME` (UTC). See [data-model.md](./data-model.md). Integration tests use `TestIntegration*` and run on the SQL matrix, since the concurrency and partial-uniqueness semantics depend on the dialect.

## R-21 Cross-org flow (FR-048, US8)

- **Decision**: Preview and create accept `orgId`. If the caller is not a member of `orgId` and `allow_cross_org_requests=true`, the request is created in `orgId` (the target is resolved under a service identity in that org). It is visible to the requester through `GET /api/access-requests/:uid`, which authorizes the requester by `requester_user_id` regardless of the current org. Approval adds an org membership with `None` (`created_org_membership=true`) plus the requested managed permission. Because users cannot switch to an org they are not in, the frontend link from a dashboard in another org includes `?orgId=`, and the not-found path for a non-member calls preview with that org. When the setting is off, preview returns the generic 404 (today's behaviour).
- **Org settings**: a request for an org whose `access_request_org_settings.enabled=false` returns the generic 404.

## R-22 Limits and validation

- **Decision**:
  - justification: 1–500 runes, trimmed, control characters stripped;
  - duration: a Go duration string or seconds, at least 15m, at most `min(policy.max, cfg.max_grant_duration)`;
  - `"permanent"` allowed only for `team_membership` when the policy permits it;
  - one pending request per (requester, org, kind, target), enforced by a `pending_key` unique column, the same NULL-when-not-pending technique as R-04. A duplicate returns `409` with the existing UID, and the UI navigates to it;
  - at most 10 pending per requester instance-wide, checked by count inside the create transaction;
  - "already has the access or more": checked with the requester's evaluator (`dashboards:write` for Edit, and so on) before insert, returning `200 {"alreadyHasAccess":true}` from preview and `409` from create.

## R-23 Requester / target lifecycle hooks (Edge cases)

- **Decision**: Rather than adding hooks into the user, org, team, folder, dashboard and data source deletion code (spread across legacy and k8s paths), the sweeper reconciles: each tick, pending requests and active grants whose requester, org membership or target no longer exists are cancelled or ended. Where a direct hook already exists cheaply (`user.Service` delete → `RemoveUsersMemberships`), the service also registers a cleanup to shorten latency. The latency is bounded by `sweep_interval`.

## R-24 Org-wide toggles (US2, FR-028, FR-036)

- **Decision**: `access_request_org_settings(org_id, enabled, role_elevation_enabled, updated_by, updated)` with defaults `enabled=true` and `role_elevation_enabled=true`. Turning `enabled` off cancels pending requests in that org in the same transaction (`cancel_reason=feature_disabled`) and leaves active grants for the sweeper. Turning off elevation blocks new elevation requests (403 with `messageId accessrequests.elevationDisabled`) and hides the UI entry points.

## R-25 Open governance item

- The spec's seven "Deliberate deviations from the PRD" are planned as written. They do not block the plan, since they are stricter than the PRD. They must be confirmed by the PRD owners before the feature leaves *experimental*. The plan records this under Complexity Tracking / follow-ups, not as an unresolved clarification.
