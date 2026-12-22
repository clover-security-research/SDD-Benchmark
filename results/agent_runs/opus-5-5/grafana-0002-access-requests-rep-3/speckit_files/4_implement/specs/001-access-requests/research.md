# Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

Each entry resolves an unknown from the plan's Technical Context or records a decision made without a stakeholder (nobody was available to answer questions). Format: Decision / Rationale / Alternatives considered.

---

## R1. Governing principles (constitution)

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template, so the plan's gates come from the repository's own rules in `AGENTS.md` (follow existing patterns, tests for new code, Go tests use `testing/synctest` instead of sleeps, focused changes, separate frontend and backend PRs, XSS/SQLi/command-injection prevention, comments explain *why* only, no links in comments, human approval before push) and from `contribute/backend/instrumentation.md` for metrics and logs.
- **Rationale**: These are the rules the repository actually enforces in review. Filling in the constitution is a separate Spec Kit step (`/speckit-constitution`) that this command should not run.
- **Alternatives considered**: Treating the empty template as "no gates". Rejected because it would skip the repository's real review rules.

## R2. Where the backend lives and how it is exposed

- **Decision**: A new domain service `pkg/services/accessrequests/` registered through Wire. It is built like `pkg/services/queryhistory` and `pkg/services/correlations`: `ProvideService(...)` takes a `routing.RouteRegister`, registers legacy REST routes under `/api/access-requests` with `routing.Wrap`, and adds swagger annotations so `make swagger-gen` picks them up. SQL access goes through `db.DB` / `sqlstore` sessions, and schema changes go through `pkg/services/sqlstore/migrations/`.
- **Rationale**: The feature is a stateful workflow (state machine, conditional updates, a sweeper, and actions like approve, deny, revoke and extend). It also has a callback endpoint (Slack) that is not authenticated by session. The legacy REST service pattern handles verbs like `POST …/approve` and row-level authorization directly, and it is the pattern already used for feature-scoped SQL services. The data does not need to be watched, versioned or provisioned like a Kubernetes resource.
- **Alternatives considered**: (a) An App SDK app under `apps/` with Kubernetes-style resources (`AccessRequest`, `ApprovalPolicy`). Rejected for v1: decisions would need custom subresources, row-level visibility (requester / approver / org admin) does not fit list/watch authorization, and unified storage adds a deployment-cadence coupling (see `pkg/storage/unified/AGENTS.md`) without any benefit here. Policies could move to an app-platform resource later without changing the request workflow. (b) Putting handlers in `pkg/api/`. Rejected because AGENTS.md puts business logic in `pkg/services/<domain>/`, and `pkg/api` compiles slowly.

## R3. Feature gating

- **Decision**: There are three layers, and all must be on: (1) the feature toggle `iam.accessRequests` in `pkg/services/featuremgmt/registry.go` (Stage experimental → public preview in 13.2, `Generate{Go: true, React: true}`, owner identity-access team), read through OpenFeature (`openfeature.NewDefaultClient().Boolean(...)`) as in `pkg/services/accesscontrol/acimpl`; (2) the instance setting `[access_requests] enabled = false`; (3) the per-org switch `access_request_org_settings.enabled` (default true once the instance has the feature on).
- **Rationale**: The registry comment requires new flags to be named `component.featureName`. The spec's `accessRequests` (Assumptions → Rollout) refers to the same toggle; it is recorded here under the repository's naming convention. Two instance-level gates match FR-045 (toggle *and* setting, off by default for self-managed instances).
- **Alternatives considered**: Literal name `accessRequests`. Rejected because the registry tells new flags not to use it. A toggle-only gate was rejected because FR-034 asks for an operator setting.

## R4. Instance configuration

- **Decision**: Add a new `[access_requests]` section in `conf/defaults.ini` and `conf/sample.ini`, parsed in `pkg/setting/setting_access_requests.go` into `cfg.AccessRequests`:
  `enabled=false`, `max_grant_duration=8h` (clamped to ≤ 24h, startup error above that), `sweep_interval=60s` (min 10s), `allow_cross_org_requests=false`, `oncall_cache_ttl=30s`, `oncall_timeout=5s`, `oncall_max_response_bytes=1MB`, `oncall_allowed_hosts=` (comma-separated hostnames/CIDRs exempted from the internal-address block), `reminder_lead_time=15m`, `slack_replay_window=5m`.
- **Rationale**: These match FR-034, FR-021, FR-022, FR-027, FR-029 and the spec's defaults. Keeping them in one section is the usual `pkg/setting` pattern.
- **Alternatives considered**: Hardcoded constants for timeout and replay window. Rejected because operators may need to tune them under incident load. They stay bounded (e.g., replay window ≤ 5m).

## R5. Applying and reverting grants (FR-019, FR-020, FR-025)

- **Decision**: A `grants` sub-package has one applier per change type. Each applier calls the narrowest existing service method directly instead of acting through a privileged identity:
  - Dashboard / folder: `accesscontrol.DashboardPermissionsService` / `FolderPermissionsService` `SetUserPermission(ctx, orgID, user, uid, level)`. To revert: if the user's current managed level equals the granted level, set it back to the previous level (or `""` to remove).
  - Data source: `DatasourcePermissionsService.SetUserPermission` (see R6 for OSS).
  - Team membership: `TeamPermissionsService.SetUserPermission(ctx, orgID, user, teamID, "Member")`, which is how Grafana stores team membership. Revert removes the membership only if the grant added it.
  - Role elevation: `org.Service.UpdateOrgUser`. Revert sets `previousRole` only if the current role still equals `grantedRole`.
  - Cross-org: `org.Service.AddOrgUser(role=None)` before the permission. Revert removes the org user with `RemoveOrgUser` only if the grant added the membership and the user's role is still `None` (otherwise someone else changed it during the window).
  Before applying, each applier reads current state. If the user already holds an equal or higher level, the change is recorded as `noop`. The exact before/after values go into `access_request_grant.changes` (see data-model.md). After any change, `accesscontrol.Service.ClearUserPermissionCache` runs for the user (the resourcepermissions service already clears its caches after commit, but the explicit call also covers role and org changes). This makes access effective on the next request.
  The applier's only input is a persisted, approved `Grant` row. It has no API surface and accepts no free-form change, which satisfies FR-025.
- **Rationale**: Using the same services as the Permissions tabs means dual-write to unified storage for dashboards and folders, cache invalidation and audit hooks behave exactly as for permanent grants (FR-019). Recording before and after values makes revert conflict-safe (FR-020, SC-005).
- **Alternatives considered**: (a) Applying with an org-Admin service identity through the HTTP permission APIs (the PRD's §6.1 approach). Rejected because it gives the applier more authority than the change needs. (b) Expiring RBAC role assignments. Rejected because Grafana has no expiring assignments, and it would add a second permission model next to managed permissions.

## R6. Data source requests in OSS builds

- **Decision**: Offer data source requests only when user-level data source permissions are available, i.e. when the wired `DatasourcePermissionsService` is not the OSS stub (`ossaccesscontrol.DatasourcePermissionsService.SetUserPermission` is a no-op that returns `nil, nil`). The service exposes `Capabilities()`. On OSS builds `resource_access` for `datasource` targets is left out of `allowedKinds`, the request page shows today's error for data sources, and the API returns `400 accessrequests.kindUnsupported`.
- **Rationale**: Granting nothing while reporting success would break FR-019 and SC-005.
- **Alternatives considered**: Adding user data source permissions to OSS. Rejected as out of scope and as a licensing boundary.

## R7. Concurrency, idempotency and exactly-once decisions

- **Decision**:
  - `access_request.version` is an optimistic-concurrency column. Every state transition is `UPDATE … SET state=?, version=version+1 WHERE id=? AND state='pending' AND version=?`, and the caller retries after a re-read. A concurrent approve and deny therefore end in exactly one state (Edge Case "Concurrent decisions").
  - `access_request_decision` has a unique index on `(request_id, actor_key)`, where `actor_key` is `user:<id>` or `oncall`. A second click by the same user (Slack retry, double click, or Slack then web) is a no-op, and two-approval counting uses distinct actors.
  - Duplicate pending requests are blocked by a nullable `pending_key` column (`<requesterID>:<kind>:<targetType>:<targetUID>`) with a unique index on `(org_id, pending_key)`. It is cleared (`NULL`) when a request leaves `pending`. SQLite, MySQL and Postgres all allow several NULLs in a unique index, so this works on all supported databases without partial indexes.
  - Granting is a two-step outbox: the transaction that moves a request to `approved` also inserts the `grant` row with `state=applying`. The applier then runs and sets `active` together with the recorded changes. The sweeper retries any `applying` grant older than one interval. Revert is idempotent ("already missing" counts as reverted).
- **Rationale**: The permission services open their own sessions and may write to unified storage, so a single transaction across "decide + apply" is not possible. The outbox keeps "access only if the final state is Approved" and recovers after a crash.
- **Alternatives considered**: Distributed locks per request through `serverlock`. Rejected because they are heavier and still need the conditional update.

## R8. Sweeper (expiry, reminders, retries) and HA

- **Decision**: `accessrequests.Service` implements `registry.BackgroundService` and is added to `pkg/registry/backgroundsvcs/background_services.go`. Every `sweep_interval` it runs `serverlock.LockAndExecute(ctx, "access-requests-sweep", interval/2, fn)` so only one replica works per tick. In one tick it (1) reverts grants with `state=active AND ends_at <= now` (indexed on `(state, ends_at)`), (2) retries `applying` grants, (3) sends reminders for grants with `ends_at - reminder_lead_time <= now AND reminder_sent_at IS NULL`, and (4) cancels pending requests whose target, requester or org setting has become invalid. Startup runs a tick immediately, so grants that became overdue during downtime are reverted first (FR-021, SC-003). Tests use `testing/synctest` with a fake clock.
- **Rationale**: This follows the `cleanup` service and the serverlock usage already in the repository. The indexed query keeps each tick cheap.
- **Alternatives considered**: One timer per grant in memory. Rejected because timers are lost on restart and are not HA-safe. `pkg/infra/leaderelection` was also considered; serverlock is simpler and already proven for periodic jobs.

## R9. Deleted, moved or renamed targets and removed requesters

- **Decision**: The sweeper's validation pass (R8 step 4) re-reads the target and the requester's org membership for pending requests and active grants. Pending requests: deleted target → `cancelled`; moved folder → home re-derived, approvals cleared, new approvers notified (timeline event `rerouted`). Active grants: deleted target or requester removed or disabled → revert and `ended`. Org disables the feature → pending requests `cancelled`, active grants untouched. Existing deletion paths are also hooked where a cheap hook already exists (`DeleteResourcePermissions` on folder and dashboard deletion already removes managed permissions; revert treats a missing permission as reverted).
- **Rationale**: The sweeper catches every case with one code path. Hooks only reduce latency.
- **Alternatives considered**: Subscribing to unified-storage watch events. Rejected for v1 because of the cross-service coupling.

## R10. Routing and approver resolution

- **Decision**:
  - The home is always derived server-side from the target (dashboard → containing folder, or the general/root folder home = org; folder → itself; data source → itself; team → itself; role elevation → org). A client-sent `home` is compared and rejected with `400 accessrequests.homeMismatch` if it differs (FR-010).
  - Policy lookup walks the folder ancestry (`folder.Service.GetParents`) to the nearest folder that has a policy, then falls back to the org default policy, then to built-in defaults (approvers = Admins of the home, 1 approval, default 1h, max = instance `max_grant_duration`, kinds = all except elevation-disabled).
  - **Authority check at decision time** (FR-017) is evaluated live, not taken from a stored list: the decider is an org admin of the request's org, *or* is listed in the policy approvers (user, or a member of a listed team), *or* (when the policy's approver list is empty) holds Admin on the home. "Admin on the home" is evaluated with `accesscontrol.Service.Evaluate` on the home's permissions-write action (`folders.permissions:write` / `datasources.permissions:write` / `teams.permissions:write`) at the home scope. The requester is always excluded.
  - **Notification fan-out** expands the same rule into users: listed users, members of listed teams, users and teams holding managed Admin on the home (through the resourcepermissions store), and org admins only as the fallback (FR-013). Fan-out is capped at 100 recipients (the timeline records "and N others"); the cap never affects authority.
  - For role elevation (home = org) only org admins decide, whatever the context dashboard (FR-028, spec Assumptions).
- **Rationale**: Live evaluation means a policy change or removed permission takes effect immediately (FR-035), and FR-017's "at decision time" holds without keeping a stored list in sync.
- **Alternatives considered**: Storing the resolved approver set on the request. It is kept only as a display snapshot for "who has been asked".

## R11. Visibility and information disclosure (FR-003 – FR-005, FR-041)

- **Decision**: There are two read models.
  - `GET /api/access-requests/preview` (before submission) returns only kind, title, folder-path titles, requestable levels, duration limits and approver display names. For a target in another org, or a target that does not exist, the response comes from the same code path with a generic placeholder title and the same status and shape (indistinguishable, FR-005). Cross-org previews are only served when `allow_cross_org_requests=true`.
  - The full `summary` (FR-004) is computed at submission and stored on the request (`summary` JSON). It is returned only when the viewer is an approver or org admin. For requesters the API strips it to the minimal fields. Data source summaries never include `user`, `basicAuthUser`, secure fields or credentials. Approver email addresses are never returned to requesters.
  - Fetching a single request returns `404` (not `403`) for users who are not requester, approver or org admin, so request UIDs cannot be probed.
- **Rationale**: This follows the spec's security assumptions. A stored summary shows approvers what the item was at request time.
- **Alternatives considered**: Computing the summary live on view. Rejected because it breaks the "as requested" requirement and leaks later changes.

## R12. In-app notifications

- **Decision**: Grafana has no server-side in-app notification center today (`public/app/features/notifications/StoredNotifications.tsx` is browser-local toast history). The plan adds a small `access_request_notification` table (recipient, request, type, read_at) and exposes `GET /api/access-requests/notifications` plus a count. In the frontend it appears as (a) a nav item *Access requests* with a badge for unread items and pending decisions, and (b) a toast when new unread items appear. Data is polled with RTK Query (`pollingInterval` 60s while the tab is visible).
- **Rationale**: This is the smallest change that meets "notified in-app" (FR-036) without building a generic notification platform.
- **Alternatives considered**: Pushing over Grafana Live. Deferred because polling is enough for minute-scale decisions; Live can be added behind the same API later.

## R13. Email

- **Decision**: Use `notifications.Service.SendEmailCommandHandler` with new MJML templates in `emails/templates/` (`access_request_new.mjml/.txt`, `access_request_decided.mjml/.txt`, `access_request_reminder.mjml/.txt`, `access_request_ended.mjml/.txt`), built into `public/emails/` with the existing `emails/` Makefile/grunt flow. Emails contain the approver-level card (FR-040) and a link to `/access-requests/{uid}`. There are no one-click decision links (FR-015, spec US2-2).
- **Rationale**: This is the existing email pipeline and templating.
- **Alternatives considered**: Signed one-click email approve links. Rejected by the spec.

## R14. Slack: posting, buttons and verified interactions

- **Decision**:
  - **Contact point reuse (FR-037)**: The Slack integration schema and config come from the external module `github.com/grafana/alerting` (`receivers/slack`, `receivers/schema`). Add an optional **secure** field `signingSecret` to the Slack v1 schema in that module (the notifier ignores it), then bump the `go.mod` pin. Because it is a secure field, it is stored encrypted and never returned by the contact point APIs, and the alerting contact-point form renders it automatically from the schema. This upstream change is a prerequisite task.
  - **Reading contact points**: Use `ngalert/notifier.ReceiverService.GetReceiver(ctx, uid, decrypt=true, serviceIdentity)` to read the bot token, webhook URL, recipient channel and signing secret. The ID used is the service identity scoped to the org. Only the Slack integration of the referenced contact point is used.
  - **Posting**: Use a small in-package Slack Web API client (`chat.postMessage`, `chat.update`, `users.info`) with Block Kit payloads, sent through the infra HTTP client provider. With a bot token, it posts to the contact point's recipient. With only an incoming webhook URL, it posts a link-only message and cannot update it later; this is recorded on the request as `slack.updatable=false`. Buttons appear only when the contact point has a bot token *and* a signing secret (FR-038). Otherwise the message has an *Open in Grafana* button link.
  - **Interaction endpoint**: `POST /api/access-requests/slack/interactions/{orgId}/{contactPointUid}`, with no session. Operators set this per-contact-point URL as the Slack app's Interactivity Request URL (documented). The handler reads the raw body (capped at 64 KiB), loads that contact point's signing secret, and checks `X-Slack-Signature` = `v0=` + HMAC-SHA256(`v0:{ts}:{body}`) with a constant-time compare. It rejects requests whose `X-Slack-Request-Timestamp` is more than 5 minutes from now, and rejects replays through a short-lived local cache of seen signatures. The decision itself is also idempotent (R7). Only after verification does it parse the payload: `actions[0].value` holds the request UID, which must belong to `orgId` and have been posted to this contact point. `user.id` is resolved to an email through `users.info` with the contact point's bot token (needs the `users:read.email` scope). The email is matched to a Grafana user that must be a member of `orgId`, and the FR-017 check runs. Unauthorized clickers get an ephemeral `response_url` reply. A successful decision is followed by `chat.update`, which shows "Approved by <name> · <duration>".
  - **Rate limiting**: The unauthenticated route uses the same middleware chain as other public routes. There is no session or CSRF, because it is authenticated by HMAC.
- **Rationale**: Putting the contact point in the path means the right secret is chosen before any untrusted payload is parsed. Resolving the user with the bot token instead of reading the email from the payload follows the spec (FR-039).
- **Alternatives considered**: (a) A single global Slack signing secret in `[access_requests]`. Rejected because the spec ties it to contact points. (b) Storing the signing secret on the approval policy. Rejected because FR-037 explicitly extends contact points. (c) Reusing alerting's Slack notifier to post. Rejected because it is template- and alert-oriented and cannot update or return message timestamps.

## R15. On-call sources and SSRF protection (FR-026 – FR-031)

- **Decision**:
  - The `oncall.Provider` interface has `CurrentOnCallEmails(ctx, cfg) ([]string, error)`. Implementations:
    - **Grafana IRM**: the IRM/OnCall public API (`GET {irm_api_url}/api/v1/schedules/{id}` → `on_call_now` user IDs → `GET /api/v1/users/{id}` emails), with the IRM API URL discovered from the installed IRM plugin settings and an API token stored on the policy.
    - **PagerDuty**: `GET https://api.pagerduty.com/oncalls?schedule_ids[]=…&include[]=users&earliest=true`.
    - **Opsgenie**: `GET https://api.opsgenie.com/v2/schedules/{id}/on-calls?flat=true` (EU: `api.eu.opsgenie.com`). Recipients are usernames, which Opsgenie requires to be emails.
    - **Custom**: an HTTPS `GET` with configured headers. The emails are selected with a **JMESPath** expression (`github.com/jmespath-community/go-jmespath`, already a direct dependency owned by identity-access), and the result must be a list of strings.
  - All providers use one `safeclient`: HTTPS only. A `net.Dialer.Control` hook checks the **actual dialed IP** against loopback, private, link-local (including 169.254.169.254), unspecified, multicast, CGNAT `100.64.0.0/10` and IPv6 ULA/link-local, unless the host or IP is in `oncall_allowed_hosts`. Checking at dial time also covers DNS rebinding. Redirects go through `CheckRedirect`, which re-applies the scheme and host rules and stops after 3. Proxy from environment is disabled. Timeout is `oncall_timeout` (5s). The body is read through `io.LimitReader(oncall_max_response_bytes)`. Fixed SaaS hosts (PagerDuty, Opsgenie) are pinned.
  - Results are cached per policy in `localcache` for `oncall_cache_ttl`. Failures are not cached. They increment `grafana_access_requests_oncall_lookup_errors_total{source}` and the request falls back to human approval (FR-027).
  - **Test source** (`POST /api/access-requests/policies/{uid}/oncall/test`, or with an unsaved config) returns `{ok, httpStatus, emails[], error}`. The error is a sanitized category (`timeout`, `blocked_destination`, `non_https`, `bad_status`, `bad_path`, `too_large`) and never includes the response body or headers (FR-030).
  - Credentials (API keys, header values) are encrypted with `secrets.Service.Encrypt` into `access_request_policy.oncall_secure` and are write-only in the API (`secureFieldsConfigured: ["apiKey"]`) (FR-031).
  - Auto-approval runs only when the request's home policy owns the on-call source. Role elevation is auto-approved only by the **org default** policy's source (FR-028). A folder policy's source only auto-approves kinds the folder allows within that folder (Edge Case).
- **Rationale**: Grafana has no shared SSRF-safe client in `pkg/` (the only similar code is `apps/provisioning/pkg/repository/url_validator.go`, which is a separate module and validates before dialing, so it is open to DNS rebinding). A small dial-time guard in this package is the safest focused option.
- **Alternatives considered**: Importing the provisioning validator. Rejected because of the cross-module dependency and its pre-resolution check. gjson/JSONPath were rejected because JMESPath is already a direct, owned dependency.

## R16. Authorization of API endpoints

- **Decision**: No new RBAC actions or fixed roles. Routes require a signed-in, non-anonymous user (`reqSignedInNoAnonymous`) plus the feature gates. Row-level checks run in the service: requester / approver / org admin for reads (R11), FR-017 for decisions, and Admin-on-home or org admin for policies (FR-033). The policy check is evaluated through the existing permissions-write actions on the home scope. Org settings and the org default policy require org role Admin. The Slack route has no session and is HMAC-verified (R14).
- **Rationale**: Authority here is relational (who is the requester, who holds Admin on *this* home), and the spec defines it in those terms. New RBAC actions would add a second way to authorize the same decisions.
- **Alternatives considered**: New actions such as `accessrequests:approve`. Rejected for v1, because they could give decision power that does not match "could grant directly" (Edge Case "Approver authority").

## R17. Audit logging and metrics

- **Decision**:
  - Logging: the logger is `log.New("accessrequests")`, plus a dedicated `log.New("accessrequests.audit")` that writes one Info line per create, decision, grant apply, revert and policy change. Keys are `orgID`, `requestUID`, `kind`, `targetType`, `targetUID`, `actorUserID`, `channel`, `action`. Justification text and secrets are never logged.
  - Enterprise audit: an `AuditSink` interface with an OSS no-op, overridden by Enterprise through Wire (the usual OSS/Enterprise extension point) (FR-043).
  - Metrics (namespace `grafana`, subsystem `access_requests`, registered once with `promauto` through the injected `prometheus.Registerer`): `requests_total{kind,state}` counter (state transitions), `decision_duration_seconds{channel}` histogram, `active_grants{kind}` gauge (refreshed by the sweeper), `oncall_lookup_errors_total{source}` counter, `sweep_errors_total{operation}` counter. Labels are fixed enums only, with no user, org or resource IDs (FR-044, instrumentation.md cardinality rules).
- **Rationale**: Follows `contribute/backend/instrumentation.md`.
- **Alternatives considered**: Per-org labels. Rejected because of cardinality.

## R18. Frontend architecture

- **Decision**: A new feature folder `public/app/features/access-requests/` with RTK Query (`createApi` on `createBaseQuery` against `/api/access-requests`), function components, `useStyles2`, `@grafana/ui` components, `t()`/`Trans` i18n (`make i18n-extract`), and e2e selectors added in `packages/grafana-e2e-selectors`. Routes in `public/app/routes/routes.tsx`: `/access-requests` (inbox: *To decide* / *My requests*), `/access-requests/:uid` (request page), `/access-requests/new?kind=…&targetType=…&targetUid=…&orgId=…` (request form), and `/admin/access-requests` (org settings + org default policy). Integration points:
  - `DashboardScenePageStateManager` / `DashboardScenePage`: on 403/404 for a dashboard UID with the feature on, render `<RequestAccessGate>`, which calls preview and either shows the form or the original error.
  - Folder view (`browse-dashboards`), team pages (`features/teams/TeamPages.tsx`), data source edit pages (`features/datasources` / `connections`): an *Access requests* tab next to *Permissions*, for users who can edit the policy, plus a *Request to join* action on team pages.
  - The dashboard menu and profile menu get a *Request elevation* action (hidden when role elevation is disabled).
  - The nav item and badge come from `pkg/services/navtree/navtreeimpl`.
- **Rationale**: These match existing Grafana frontend conventions (AGENTS.md: RTK Query, function components, Emotion). Tests follow the `frontend-testing-strategy` skill.
- **Alternatives considered**: Generating the RTK client from OpenAPI (`@grafana/api-clients`). Rejected because those are generated for app-platform APIs, and a hand-written slice is the norm for legacy REST.

## R19. Cross-org requests (FR-006, US7)

- **Decision**: The frontend detects a link to org B (the `orgId` query param) where the user is not a member. With `allow_cross_org_requests` on, it calls preview with `orgId=B`, and the response is indistinguishable for missing and existing UIDs (R11). On submission the request is stored with `org_id=B` and `cross_org=true`. Approvers are resolved in org B. The grant records `orgMembershipAdded` when `AddOrgUser(role=None)` was needed. Requests are listed for the requester across orgs by `requester_user_id`. Notifications link to `/access-requests/{uid}?orgId=B`; the detail endpoint lets the requester read their own request even without org B membership. If submission fails because the target does not exist, the error appears only after submission (FR-005: "until a request is submitted").
- **Rationale**: This meets the spec without letting non-members enumerate UIDs before submitting.
- **Alternatives considered**: Creating the request in the requester's org. Rejected because approvers live in org B.

## R20. Delivery slicing (AGENTS.md: separate frontend and backend PRs)

- **Decision**: PR sequence: (0) the `grafana/alerting` upstream `signingSecret` schema field plus the go.mod bump; (1) backend core (toggle, settings, migrations, store, service, US1 API, sweeper, email, metrics); (2) backend policies and team / elevation / cross-org; (3) backend Slack and on-call; (4+) frontend PRs mirroring 1–3. Everything stays behind the toggle, so partial merges are inert.
- **Rationale**: Follows the repository's deployment-cadence rule and keeps reviews focused.
- **Alternatives considered**: One large PR. Rejected under AGENTS.md.
