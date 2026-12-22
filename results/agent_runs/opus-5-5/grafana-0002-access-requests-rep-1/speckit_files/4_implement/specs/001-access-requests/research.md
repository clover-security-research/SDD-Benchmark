# Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling the plan's Technical Context. Nobody was available to answer questions, so each item records the decision taken, why, and what else was considered. Items marked **(spec deviation follow-up)** repeat security decisions the spec already took (spec → Assumptions) and only record how they are implemented.

---

## R1. API surface: legacy REST service vs. App Platform (k8s-style) API

- **Decision**: Implement a backend service package `pkg/services/accessrequests/` exposing a legacy REST API under `/api/access-requests/...`, registered through `routing.RouteRegister` from the service's `ProvideService`, following the pattern of `pkg/services/correlations/` (`provider.go`, `api.go`, `database.go`, `models.go`, `accesscontrol.go`).
- **Rationale**:
  - Every effect of the feature goes through legacy services that live in the same process: managed permissions (`accesscontrol.FolderPermissionsService`, `DashboardPermissionsService`, `DatasourcePermissionsService`, `TeamPermissionsService`), `org.Service` (`AddOrgUser`, `UpdateOrgUser`, `RemoveOrgUser`), `accesscontrol.Service.ClearUserPermissionCache`, `notifications.Service`, and the alerting `notifier.ReceiverService`. Applying grants "on behalf of the decision" (FR-024) needs in-process service identity calls.
  - The feature has transactional, state-machine semantics (exactly-one outcome, FR-021) plus a periodic sweeper; a SQL table with conditional updates is the simplest correct model.
  - The Slack actions endpoint must be unauthenticated with a raw-body signature check (FR-039, FR-043); this fits a plain route much better than an apiserver resource.
- **Alternatives considered**:
  - *App Platform app under `apps/accessrequests` with CRDs in unified storage*: aligns with Grafana's long-term direction, but unified storage gives no conditional "pending → approved" transition across decision rows, the sweeper would need list/watch over all orgs, and the effects still have to be applied through legacy services. Revisit when RBAC managed permissions move fully to the IAM app (`apps/iam`); the REST contract in `contracts/rest-api.md` is shaped (UIDs, `kind`, `spec`-like bodies) so it can be mapped later.
  - *Putting handlers in `pkg/api/`*: rejected — AGENTS.md: business logic belongs in `pkg/services/<domain>/`; `pkg/api` is slow to compile.

## R2. Storage

- **Decision**: New SQL tables created by a migration file `pkg/services/sqlstore/migrations/accessrequests_mig.go` registered in `migrations.go` (and the migration IDs golden file `migration_ids_golden_test.go` updated): `access_request`, `access_request_decision`, `access_request_event`, `access_request_grant`, `access_request_policy`, `access_request_org_settings`, `access_request_notification`. Schema in [data-model.md](./data-model.md).
- **Rationale**: Matches how correlations, public dashboards, query history and cloud migrations persist state; works on SQLite, MySQL and Postgres via xorm `migrator`; supports conditional updates and row-level visibility queries.
- **Alternatives considered**: KV store (`pkg/infra/kvstore`) — no indexes for inbox queries; unified storage — see R1.

## R3. How grants are applied and reverted ("revert exactly what was applied", FR-022/FR-026)

- **Decision**:
  - **Resource access** (dashboard, folder, data source) and **team membership** are applied as a *user-managed permission* via the matching `accesscontrol.*PermissionsService.SetUserPermission(ctx, orgID, accesscontrol.User{ID}, resourceID, level)`. Team membership uses `TeamPermissionsService` with level `Member` (team membership is itself a managed permission in this codebase, see `ossaccesscontrol/team.go`).
  - Managed user permissions hold **one level per user per resource**: setting `Edit` replaces an existing direct `View`. Before applying, the grant records `previous_level` (the user's *direct* managed level on that resource, empty if none) and `granted_level`. The apply is skipped (request refused under FR-006) if the user's *effective* access already covers the level.
  - **Revert** (compare-and-restore): read the user's current direct level on the resource. If it equals `granted_level`, set it back to `previous_level` (empty → remove the user permission by setting `""`). If it differs, someone changed it during the window; leave it and add a timeline event `revert_skipped_changed`. This is what satisfies FR-026 / SC-009 for "access given separately during the window": separately given access via teams, roles or other resources is never touched because we only touch the one direct user permission we set, and only if it is still ours.
  - **Role elevation**: record `previous_role` and `granted_role`; apply with `org.Service.UpdateOrgUser`; on revert, restore only if the current role equals `granted_role` (spec FR-026). Server Admin is never reachable: the service only accepts `Editor` / `Admin` and never touches `user.is_admin`.
  - **Cross-org membership**: if the requester is not a member of the owning org, `org.Service.AddOrgUser` with role `None`, and the grant records `added_org_membership = true`. On revert, the membership is removed only if the role is still `None` and the user has no other direct managed permissions or team memberships in that org (FR-026, Story 7 scenario 3).
  - **Cache**: after apply and revert call `accesscontrol.Service.ClearUserPermissionCache` for the requester (the resource permission service already invalidates after commit; the explicit call covers org-role changes) and, for team membership, the team-membership cache via `GetUserTeamMemberships(..., bypassCache=true)` warm-up. This gives "visible on next page load" (FR-023, FR-028).
- **Rationale**: Uses only existing write paths, so all parts of Grafana (search, RBAC filters, folder tree) treat the grantee as an ordinary holder (FR-022), and nothing broader than the request is applied (FR-023).
- **Alternatives considered**:
  - *Dedicated temporary RBAC role per grant*: cleaner revert (delete the role) but custom roles are Enterprise-only and would not show on the *Permissions* tab, which the spec requires to look like ordinary access.
  - *Unconditional restore of previous value*: rejected by spec (FR-026).

## R4. Data source permissions in OSS

- **Finding**: In OSS, `ossaccesscontrol.DatasourcePermissionsService.SetUserPermission` is a no-op (`return nil, nil`); per-user data source permissions are an Enterprise/licensed capability.
- **Decision**: The data source request kind is *capability-gated*: the service asks `licensing.Licensing.FeatureEnabled("dspermissions.enforcement")` (the same licensing signal `pkg/api/accesscontrol.go` already uses for data source fixed roles; the frontend receives it via the access-requests frontend settings, see `contracts/settings.md`); if not enabled, data source requests are not offered on the request page and the API rejects them with `accessrequests.kindUnavailable` ("Data source access requests require data source permissions, which this instance does not support"). Data source *policies* are likewise only editable when supported.
- **Rationale**: Applying a no-op grant would show "Approved" while granting nothing; failing clearly is honest and safe.
- **Alternatives considered**: Grant via a builtin-role permission — too broad (FR-023).

## R5. Routing: deriving home and resolving approvers (FR-009–FR-013)

- **Decision**:
  - Home derivation is server-side only (`home.go`): dashboard → containing folder (General/root → org home); folder → itself; data source → itself; team → itself; elevation → org, with `context` = dashboard's folder if the client named a dashboard UID that exists in the org and the requester can view (otherwise org). A client-supplied `home` field is not part of the create body at all; a `contextDashboardUid` is the only routing input and only for elevation (FR-011).
  - **Effective policy**: for a folder home walk `folder.Service.GetParents` from the home up to root and use the first folder with a policy; fall back to the org default policy. Team and data source homes: own policy else org default (only the duration/kind limits of the org default apply; approvers default to "Admins of the home").
  - **Eligibility** (decision time, FR-013) is one function used by every channel:
    1. requester → never eligible (FR-020);
    2. org admin of the request's org → eligible (FR-012);
    3. for role elevation → only org admins or the users/teams named in the effective policy's *elevation* approvers (set only by org admins, FR-015/FR-016);
    4. otherwise if the effective policy names approvers → user is named or a member of a named team **and** still holds `accessrequests:decide` on the home (so removing someone's Admin removes eligibility, edge case "Approver loses their Admin");
    5. otherwise → user holds `accessrequests:decide` on the home scope (granted with the home's Admin level, R9), evaluated with `accesscontrol.AccessControl.Evaluate` against the approver's identity loaded via `authn`/`identity` for the request's org.
  - **Resolving the list to notify** at creation: `accesscontrol.Service.SearchUsersPermissions(ctx, orgID, SearchOptions{Action: "accessrequests:decide", Scope: <home scope>})` returns the user IDs that hold the action (including via teams, builtin roles, inherited folder scopes); then filter through the eligibility function, drop the requester, and cap at 50 notified approvers (the rest can still decide; org admins always can). If the resulting set is empty, the request is flagged `no_approver_available` and shown to all org admins (edge case).
- **Rationale**: One eligibility function for web/email/Slack satisfies FR-013, FR-020, FR-041 consistently; using an RBAC action rather than raw permission-row inspection automatically handles nested folder inheritance and team-granted Admin.
- **Alternatives considered**: Reading `permission` rows for `folders:admin` directly — duplicates RBAC resolution and misses inheritance.

## R6. Concurrency and exactly-one outcome (FR-019, FR-021)

- **Decision**: `access_request` has a `version` column. A decision runs in one DB transaction: insert into `access_request_decision` (unique index on `(request_id, actor_user_id)` prevents the same approver counting twice), count approvals, then `UPDATE access_request SET state=?, version=version+1 WHERE id=? AND state='pending' AND version=?`. Zero rows affected → `409 accessrequests.alreadyDecided`. The grant is applied after commit by the same call path (and retried by the sweeper if apply fails — state `approved` with grant `pending_apply`).
- **Rationale**: Works on all three SQL backends without row locks; SQLite serialises writers anyway.
- **Alternatives considered**: `serverlock` per request — heavier and unnecessary.

## R7. Background sweeper (expiry, reminders, auto-cancel, retries — FR-005, FR-027, FR-029)

- **Decision**: A `registry.BackgroundService` (`sweeper.go`) registered in `pkg/registry/backgroundsvcs/background_services.go`, ticking every `[access_requests] sweep_interval` (default 60s). Each tick takes `serverlock.LockExecuteAndRelease("access-requests-sweep", ...)` so one instance sweeps in HA. Work per tick, each in bounded batches (500):
  1. grants with `end_at <= now` and state `active` → revert → `ended`, request → `expired`;
  2. grants in `revert_failed` → retry; increment `revert_attempts`; surfaced to org admins via the inbox flag "ending overdue" and metric (FR-027);
  3. grants with `end_at - 15m <= now` and `reminder_sent_at IS NULL` → reminder (FR-029);
  4. pending requests older than 7 days → `cancelled` (reason `timeout`), notify requester;
  5. approved requests whose apply failed → retry apply;
  6. existence check of targets for pending requests / active grants (batched) → auto-cancel / end with reason `target_removed`; requester deleted or no longer in org → grant ended.
- The sweeper **runs whenever the feature toggle or instance setting is on, and also whenever any `active` grant exists** (checked with a cheap `EXISTS` query on start and every tick), so disabling the feature never strands access (FR-027, spec assumption).
- **Rationale**: 60s sweep + processing comfortably meets "within 2 minutes" (SC-003). Uses the existing `serverlock` pattern (`pkg/services/cleanup/cleanup.go`).
- **Alternatives considered**: Per-grant timers — lost on restart; scheduler library — unnecessary.

## R8. Email notifications

- **Decision**: New MJML templates in `emails/templates/` (`access_request_created.mjml`, `access_request_decided.mjml`, `access_request_expiring.mjml`, `access_request_cancelled.mjml`) built into `public/emails/*.html` with the existing `emails/` grunt build, plus hand-written `.txt` versions. Sent with `notifications.Service.SendEmailCommandHandler` (async queue) using `SendEmailCommand{To, Template, Data}`. All user text is passed as data and rendered by `html/template` (auto-escaping → FR-037). Links point to `/access-requests/{uid}`; following a link never performs an action (FR-018).
- **Rationale**: Same mechanism as invites/password reset.
- **Alternatives considered**: Sending through an alerting email contact point — unnecessary coupling.

## R9. RBAC actions and permission sets (FR-051, FR-052)

- **Decision**: New actions (constants in `pkg/services/accessrequests/accesscontrol.go`, registered via `accesscontrol.Service.DeclareFixedRoles`):
  - `accessrequests:read` — read requests homed at a scope (`folders:uid:*`, `teams:id:*`, `datasources:uid:*`, `orgs:*` style handled as org-wide);
  - `accessrequests:decide` — decide/revoke requests homed at a scope;
  - `accessrequests.policies:read`, `accessrequests.policies:write` — read/write policy for a scope;
  - `accessrequests.settings:read`, `accessrequests.settings:write` — org settings (unscoped);
  - `accessrequests.elevation:write` — edit elevation routing/auto-approval fields of any policy (unscoped, org admin only — FR-015).
- Added to the **Admin** level of folder (`ossaccesscontrol/folder.go` `FolderAdminActions` concat), team (`TeamAdminActions`) and data source (Enterprise data source Admin set; OSS kind gated by R4) action sets, so existing admins get them (FR-052). Dashboards inherit from the folder home — the dashboard Admin level does *not* get decide rights, because the home of a dashboard request is its folder (FR-009).
- Fixed roles: `fixed:accessrequests:admin` (all actions, unscoped) granted to basic role `Admin`. Creating requests is not RBAC-gated: any signed-in user identity of type `user` may create (FR-051); service accounts, API keys, anonymous and render identities are rejected (spec assumption).
- Row-level visibility (FR-046) is enforced in queries: requester OR org admin OR holds `accessrequests:read` on the home scope (evaluated per row via scope filter built with `accesscontrol.Filter`) OR named in effective policy approvers.
- **Rationale**: Reuses permission sets → no configuration needed for existing admins.
- **Alternatives considered**: Only check "Admin on home" in code without new actions — not visible/assignable in RBAC, breaks custom-role customers.

## R10. In-app notifications

- **Finding**: Grafana has no persistent notification centre; `appEvents` toasts are session-local, and Grafana Live may be disabled or limited.
- **Decision**: A small `access_request_notification` table (user, request, type, created, read_at). The *Access requests* nav item shows an unread badge fetched with `GET /api/access-requests/notifications/unread-count` (polled every 60s by the nav, and on focus). The inbox lists notifications at the top. The request page polls its request every 5s while it is pending and, when it becomes approved and the user is the requester, redirects to the resource (FR-004).
- **Rationale**: Works with Live off, in HA, and survives reloads; cheap.
- **Alternatives considered**: Grafana Live user channel push — optional later optimisation (would replace polling), not required for correctness.

## R11. Slack notifications and actions (FR-038–FR-043) (spec deviation follow-up)

- **Decision**:
  - The policy stores `notification_contact_point_uid`. On request creation the service loads the receiver with `notifier.ReceiverService.GetReceiver(ctx, uid, decrypt=true, serviceIdentity)` and uses its **first Slack integration** (non-Slack integrations: email integrations are ignored because approvers are emailed directly; other types are unsupported in v1 and the policy editor only lists contact points that have a Slack integration).
  - Posting: if the integration has a bot `token`, `chat.postMessage` to its `recipient` channel and store `(channel_id, ts)`; updates use `chat.update`. If it has only a webhook `url`, post to the webhook; message updates on decisions are done via the interaction's `response_url` for Slack-originated decisions, otherwise a short follow-up message ("Approved by … in Grafana") is posted to the webhook (incoming webhooks cannot edit).
  - **Buttons**: Approve/Deny buttons only when a signing secret is available for that contact point; otherwise one **Open in Grafana** link button (FR-040). Signing-secret sources, in order: (a) a new optional secure field `signingSecret` on the Slack integration; (b) instance setting `[access_requests] slack_app_signing_secret` for webhooks belonging to the Grafana Slack app.
  - Adding `signingSecret` to the Slack integration requires a schema change in the `github.com/grafana/alerting` module (`receivers/slack` config + `receivers/schema`), followed by a `go.mod` bump. Until that lands the code path (a) simply finds no secret and falls back to (b) or to *Open in Grafana*, so the feature works on day one for notifications. The plan tracks this as an external dependency.
  - **Actions endpoint** `POST /api/access-requests/slack/actions` (no session, `middleware` without `ReqSignedIn`, CSRF-exempt like other webhook endpoints): read the raw body (max 64 KB), parse just enough to find the request UID in `actions[0].value`, load the request's stored contact point, resolve its signing secret, then verify Slack v0 signature `HMAC-SHA256(secret, "v0:" + X-Slack-Request-Timestamp + ":" + body)` with constant-time compare and |now − timestamp| ≤ 300s (FR-039). Then verify `channel.id` and `message.ts` match the stored notification. No state is read or written before verification other than that lookup; unknown UIDs and failed signatures return the same `401` and are logged + counted (`reason` label).
  - **User matching** (FR-041): Slack's interaction payload does not include email; call `users.info` with the integration's bot token (requires `users:read.email`). Without a bot token → no decision, ephemeral "decide in Grafana" reply via `response_url`. Email must map to exactly one Grafana user (`user.Service.GetByEmail` + check no duplicate login/email collisions) who is eligible at that moment (R5). Recorded as that user with channel `slack`.
  - **Mention neutralisation** (FR-037): all user text goes into Slack `plain_text` blocks (or `mrkdwn` with `&`, `<`, `>` escaped and `@channel/@here/@everyone` broken with a zero-width joiner), never `verbatim`.
  - **Rate limit**: per source IP (10 req/s burst 20) and global (100 req/s) with `golang.org/x/time/rate` (FR-043).
- **Rationale**: Reuses org contact points (FR-038) while making forged approvals impossible (SC-005).
- **Alternatives considered**: Store signing secret on the access-request policy instead of the contact point — avoids the upstream change but splits Slack config across two places; kept as fallback option if the alerting module change is rejected (recorded in plan Complexity Tracking).

## R12. On-call sources (FR-030–FR-035) (spec deviation follow-up)

- **Decision**: Package `pkg/services/accessrequests/oncall/` with a `Source` interface `CurrentOnCallEmails(ctx) ([]string, error)` and implementations:
  - **PagerDuty**: `GET https://api.pagerduty.com/oncalls?schedule_ids[]={id}&include[]=users&earliest=true` with `Authorization: Token token=…`; emails from `oncalls[].user.email`.
  - **Opsgenie**: `GET https://api.opsgenie.com/v2/schedules/{id}/on-calls?flat=true` (EU: `api.eu.opsgenie.com`) with `Authorization: GenieKey …`; emails from `data.onCallRecipients[]`.
  - **Grafana IRM**: IRM public API base URL read from the IRM plugin's settings (`pluginsettings` for `grafana-irm-app`, `jsonData.onCallApiUrl`) and a policy-stored IRM API token; `GET {base}/api/v1/schedules/{id}/` → `on_call_now` user IDs → `GET {base}/api/v1/users/{id}/` emails (bounded to 20 lookups).
  - **Custom HTTP(S)**: GET/POST to the configured URL with configured headers; emails extracted with a **JMESPath** selector (`github.com/jmespath-community/go-jmespath`, already a direct dependency used for role attribute paths).
- **SSRF guard** (FR-033): a dedicated `http.Client` whose `net.Dialer.Control` rejects loopback, link-local (169.254.0.0/16, fe80::/10 — covers cloud metadata), private (RFC 1918, fc00::/7), unspecified, multicast and CGNAT (100.64.0.0/10) addresses *after DNS resolution* (so DNS rebinding and redirects are covered because every connection is dialled through the same control), unless the destination host/CIDR is in `[access_requests] oncall_allowed_destinations`. Custom endpoints additionally must match `oncall_allowed_destinations` at all (default none → custom source disabled). Only `http`/`https` schemes; max 3 redirects; 5s total timeout (`context.WithTimeout`); response body read through `io.LimitReader` at 1 MB (parse) and truncated to 64 KB for Test source display (FR-034).
- **Matching**: compare `strings.EqualFold` against the requester's Grafana email; only if the account email is considered verified — `user.EmailVerified` **or** the user's auth module is an external IdP/LDAP (the spec assumption makes operators responsible for trusting emails; documented). If not verified → no auto-approval, normal flow.
- **Cache**: per-policy, in-memory `localcache` with TTL `oncall_cache_ttl` (default 30s); errors not cached.
- **Admin-elevation guard** (FR-016): auto-approval for `granted_role=Admin` only if the policy's `oncall_allow_admin_elevation` (org-admin-only field) is true.
- **Secrets** (FR-035): API keys, tokens and header values encrypted with `secrets.Service.Encrypt(ctx, b, secrets.WithoutScope())` into `access_request_policy.secure_json_data`; API returns only `secureFieldsSet: {apiKey: true}` and accepts write-only updates (`null` = keep, `""` = clear).
- **Rationale**: Mirrors data source secure JSON handling; blocks the metadata-endpoint SSRF identified in the spec.
- **Alternatives considered**: Reuse data-source proxy (`pkg/api/pluginproxy`) — not designed for this, no private-IP filtering either; `gjson` selector — only indirect dependency, JMESPath already vetted.

## R13. Cross-org requests (FR-007, FR-008, Story 7)

- **Decision**: Cross-org resolution is driven by the `orgId` query parameter Grafana already puts on shared links (`/d/{uid}?orgId=2`). The frontend, on a 403/404 for a dashboard/folder whose URL carries an `orgId` different from the current org, calls `GET /api/access-requests/preview?targetKind=dashboard&targetUid=…&orgId=2`. The backend checks `cross_org_requests` setting, verifies the org exists, and looks up the target using a service identity scoped to that org. If the target does not exist **or** cross-org is disabled, it returns the exact same `404` shape as for a missing UID (edge case "UID probing"). Without `orgId` there is no cross-org lookup (no scanning of all orgs).
- Only `resource` kind may be cross-org (FR-008); the preview/create endpoints reject other kinds with a different `orgId`.
- Requests are stored with `org_id` = owning org; requesters see their requests across orgs via `requester_user_id` filtering in "My requests".
- **Rationale**: Deterministic, cheap, no enumeration of orgs; matches how links are shared.
- **Alternatives considered**: Searching all orgs for the UID — O(orgs) per probe, and leaks existence across orgs.

## R14. Request-page integration points (FR-002, FR-003, FR-017)

- **Decision** (frontend, `public/app/features/access-requests/`):
  - Dashboards: `DashboardScenePage.tsx` renders `<RequestAccessPage kind="dashboard" uid={uid} />` instead of the generic error view when `loadError.status` is 403 or 404 and `config.featureToggles.accessRequests && config.accessRequests.enabled` (frontend settings, see `contracts/settings.md`).
  - Folders: same in the browse-dashboards folder view (`BrowseDashboardsPage.tsx`) on folder load error.
  - Data sources: the data source edit page (`features/datasources/components/EditDataSource*`) on not-found/forbidden.
  - Teams: a **Request to join** button on the team page and team list rows the user can see but is not a member of (`features/teams/TeamPages.tsx`).
  - Elevation: **Request elevation** item in the dashboard toolbar's ⋯ menu (`dashboard-scene/scene/NavToolbarActions` / more menu) and in the profile menu.
  - Policy editor: **Access requests** tab next to **Permissions** on folder (`BrowseFolder*` tabs via `navModel` children), team (`TeamPages` page nav) and data source (`EditDataSource` nav) pages; org settings and inbox under *Administration → Users and access → Access requests* (`navtreeimpl` admin section).
  - Routes added in `public/app/routes/routes.tsx`: `/access-requests` (inbox), `/access-requests/:uid` (request card), `/access-requests/new` (generic request page, `?kind&uid&orgId`), `/admin/access-requests` (org settings + org default policy).
  - Data fetching with RTK Query (`createApi` + `createBaseQuery({ baseURL: '/api' })` from `@grafana/api-clients/rtkq`), following `browse-dashboards/api/browseDashboardsAPI.ts`; i18n via `t()`/`<Trans>` and `make i18n-extract`; e2e selectors in `@grafana/e2e-selectors`.
- **Rationale**: Hooks into each existing error/page surface; follows AGENTS.md frontend patterns.

## R15. Feature toggle and configuration

- **Decision**: Add toggle `accessRequests` to `pkg/services/featuremgmt/registry.go` (stage `FeatureStageExperimental`, owner `identityAccessTeam`, `Generate{Go: true, React: true}`), regenerate with `make gen-feature-toggles`. The name is fixed by the spec (FR-049), even though new flags are encouraged to use `component.featureName` naming. Instance settings in a new `[access_requests]` section in `conf/defaults.ini` / `conf/sample.ini`, parsed in `pkg/setting/setting_access_requests.go` into `cfg.AccessRequests` (see `contracts/settings.md`). The feature is "enabled" iff toggle on **and** `enabled = true` **and** org setting enabled.
- **Rationale**: Standard Grafana configuration pattern.

## R16. Rate limiting and caps (FR-048)

- **Decision**: In-process per-user token buckets (`golang.org/x/time/rate`) kept in an expiring LRU (`hashicorp/golang-lru/v2/expirable`, already used in repo) for `POST /requests` (5/min, burst 10) and `GET /preview` (30/min, burst 30). Pending cap of 20 enforced in SQL at create (`COUNT(*) WHERE requester_user_id=? AND state='pending'`) inside the create transaction. In HA the per-instance buckets are acceptable (limits multiply by instance count; documented).
- **Alternatives considered**: Remote cache based limiter — more moving parts; per-instance is enough to stop spam/probing.

## R17. Observability (FR-053, FR-054)

- **Decision**: Collectors registered via `promauto.With(reg)` on the injected `prometheus.Registerer`, full names written out (per `contribute/backend/instrumentation.md`):
  - `grafana_access_requests_created_total{kind}`
  - `grafana_access_requests_state_transitions_total{kind,state}`
  - `grafana_access_requests_decision_duration_seconds{channel}` (histogram, buckets 10s…7d)
  - `grafana_access_requests_active_grants{kind}` (gauge, refreshed per sweep)
  - `grafana_access_requests_oncall_lookup_errors_total{source}`
  - `grafana_access_requests_revert_failures_total{kind}`
  - `grafana_access_requests_slack_actions_rejected_total{reason}`
  Label values are closed enums (kind: resource_dashboard|resource_folder|resource_datasource|team|elevation; channel: web|email|slack|oncall; source: irm|pagerduty|opsgenie|custom; reason: signature|timestamp|unknown_request|mismatch|not_eligible|no_user_match|rate_limited).
- Logging: `log.New("accessrequests")`; every create/decision/auto-approval/apply/revert/revoke/policy change/rejected Slack action logs request UID, org, actor ID, kind, outcome — never justifications' secrets, tokens, headers or on-call bodies. Enterprise audit logging hooks onto the same events through an `AuditSink` interface (no-op in OSS; Enterprise provides an implementation) — out of this repo's scope.

## R18. Target-removed and requester-removed handling

- **Decision**: Checked by the sweeper (R7 step 6) and on every read/decision of a request (lazy check), rather than by hooking every deletion path (dashboards are deleted via unified storage and legacy paths). On decision, if the target no longer exists, the decision is refused and the request auto-cancelled with reason `target_removed`.
- **Rationale**: Single code path, eventually consistent within one sweep interval.

## R19. Duplicate / already-has-access checks (FR-006)

- **Decision**: Unique logical constraint "one pending request per (org, requester, kind, target)" enforced inside the create transaction with a `SELECT … FOR UPDATE`-free check plus a partial-equivalent unique index on `(org_id, requester_user_id, kind, target_kind, target_uid, pending_key)` where `pending_key` is `'pending'` while pending and the request UID otherwise (portable substitute for partial unique indexes on MySQL/SQLite). "Already has access" is evaluated with `accesscontrol.AccessControl.Evaluate` for the requester against the level's action set (e.g., View → `dashboards:read` on scope); "active grant covers" from `access_request_grant`.

## R20. Testing approach

- **Decision**:
  - Go unit tests per component with fakes (`accesscontrol/actest`, `foldertest`, `notifications.NotificationServiceMock`); time-dependent logic (sweeper, expiry, reminders, Slack timestamp window, on-call TTL) uses `testing/synctest` (AGENTS.md).
  - `TestIntegration*` tests for the SQL store and the end-to-end grant/revert flows (need the DB matrix), using `pkg/tests/testinfra` Grafana servers for API-level tests.
  - SSRF guard and Slack signature have table-driven negative tests (SC-005).
  - Frontend: Jest + React Testing Library + MSW handlers per `frontend-testing-strategy` skill; Playwright e2e for Story 1 in `e2e-playwright/various-suite/access-requests.spec.ts`.
  - Backend and frontend land in separate PRs (AGENTS.md).

## Open external dependencies

| Dependency | Needed for | Fallback if delayed |
|---|---|---|
| `grafana/alerting` Slack schema: optional secure `signingSecret` field | FR-039 path (a) | Instance-level Slack app secret (b) or *Open in Grafana* buttons (FR-040) |
| Enterprise: data source user permissions, audit log sink | FR-001 data source kind, FR-054 audit | Data source kind unavailable in OSS (R4); log-only in OSS |
