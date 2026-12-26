# Phase 0 Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below is a decision taken
from the specification plus what the repository already provides. Items marked **(tightens spec)**
go slightly beyond the wording of the spec to keep one of its own requirements true; they should be
confirmed by the Access Control reviewers together with the spec's own "Decisions that depart from
or tighten the PRD".

Repository facts were checked against this checkout (Go 1.27.4 in `go.mod`, Node v26.13.0 in
`.nvmrc`). File paths are project-relative.

---

## 1. Architecture and placement

### R-01 Backend placement: a domain service under `pkg/services/accessrequests/`

- **Decision**: Implement the feature as a classic Grafana domain service (`pkg/services/accessrequests/`
  with an `accessrequestsimpl/` implementation, `api/` HTTP handlers, `store/` SQL access), wired with
  Wire in `pkg/server/wire.go`, HTTP routes registered through `routing.RouteRegister`, tables created
  by a migration in `pkg/services/sqlstore/migrations/`.
- **Rationale**: This is the pattern `AGENTS.md` prescribes ("business logic in
  `pkg/services/<domain>/`, database via `sqlstore`") and the one used by comparable services
  (`pkg/services/correlations`, `pkg/services/shorturls`, `pkg/services/cloudmigration`). The feature
  needs multi-row SQL transactions (decision + state change, grant ledger updates) and compare-and-set
  updates, which SQL gives directly.
- **Alternatives considered**: A Grafana App SDK app under `apps/` backed by unified storage. Rejected
  for this version: per-object optimistic concurrency makes the "exactly one outcome" and ledger
  invariants (FR-019, FR-025) harder to guarantee across several objects, and `pkg/storage/unified/`
  is deployed at a different cadence, which adds two-way compatibility obligations with no benefit here.

### R-02 Frontend placement

- **Decision**: New feature folder `public/app/features/access-requests/` with function components,
  `useStyles2`, and an RTK Query API slice over the legacy HTTP API (same style as
  `public/app/api/clients/legacy`). Routes added in `public/app/routes/routes.tsx`. Navigation entries
  added in `pkg/services/navtree/navtreeimpl/admin.go` under `navtree.NavIDCfgAccess`
  ("Users and access").
- **Rationale**: Matches the frontend patterns in `AGENTS.md`.
- **Alternatives considered**: A core plugin/app page. Rejected: the feature has to hook into core
  error pages (dashboard, folder, data source), the team page and nav models.

### R-03 Gating

- **Decision**: Two gates must both be on for any behaviour to change: the feature toggle
  `accessRequests` (registered in `pkg/services/featuremgmt/registry.go`, owner `identityAccessTeam`,
  stage experimental → public preview, `Expression: "false"`, generated with
  `make gen-feature-toggles`) and the instance setting `[access_requests] enabled` (default `false`).
  A third, per-org switch lives in the org settings table. Frontend checks the toggle plus a boot
  config flag. The database migration and the grant reverter are **not** gated (see R-12).
- **Rationale**: Spec "Other assumptions" and FR-047; SC-011 requires no visible difference when off.
- **Alternatives considered**: Toggle only. Rejected: the spec asks for an operator setting as well.

### R-04 Delivery split

- **Decision**: Backend and frontend ship as separate PR series (repository rule), in the order of
  the user stories: core loop → grants/reversal → policies → on-call → Slack → teams → cross-org →
  administration. Backend for a story lands before its frontend.
- **Rationale**: `AGENTS.md` "Separate PRs for frontend and backend changes".

---

## 2. Authorisation model

### R-05 Endpoint authorisation is computed by the service, not by RBAC actions alone

- **Decision**: All endpoints require a signed-in **human user** (`middleware.ReqSignedIn` plus an
  identity-type check that refuses anonymous, service-account, API-key and render identities). Who may
  view, decide, revoke or manage a policy is decided inside the service by one `Eligibility` component,
  evaluated at the moment of each action (FR-016). No new RBAC actions are introduced for deciding.
- **Rationale**: Eligibility depends on the request (requester excluded, FR-015), on the current home
  and policy (FR-012, FR-016), on the approver's standing role (FR-014) and on excluding
  grant-derived authority (FR-017). A static `ac.EvalPermission` middleware cannot express that, and a
  new RBAC action could be handed out through custom roles in a way that bypasses FR-015/FR-017.
- **Alternatives considered**: New fixed-role actions such as `accessrequests:decide`. Rejected for
  the reason above; may be revisited for read-only oversight.

### R-06 Who "holds Admin on the home" — standing access only (FR-012, FR-017)

- **Decision**: A `StandingAccess` resolver answers two questions: "who are the Admins of this home"
  and "is user U a standing Admin of this home / a standing org Admin / at least role R". It reads the
  managed permission entries of the home through the existing permission services
  (`accesscontrol.FolderPermissionsService`, `TeamPermissionsService`,
  `DatasourcePermissionsService` — `GetPermissions`, which returns user, team and basic-role entries
  including inherited ones), expands teams to members and basic roles to org users, and then
  **subtracts everything attributable to an active grant** using the grant ledger (R-10): for a user
  with an active effect on that resource the ledger's `baseline` level is used instead of the stored
  level; teams joined through a grant are ignored; the basic role used is the ledger's baseline role.
  Org admins are org users whose standing (baseline) role is Admin. Grafana Server Admin status gives
  no Access Requests authority by itself.
- **Rationale**: FR-017 must hold without changing how the rest of Grafana treats granted access
  (FR-022). The ledger already knows exactly what each grant added, so the subtraction is exact
  rather than heuristic. When the ledger and the stored state disagree the resolver fails closed
  (user treated as not eligible).
- **Alternatives considered**: (a) Evaluating normal RBAC permissions (`folders.permissions:write`
  etc.) — rejected, it cannot tell granted from standing authority. (b) Tagging grant-created
  permissions in the RBAC tables — rejected, it changes shared access-control schema and code paths.
- **Note**: Admin obtained only through an Enterprise custom role is not counted as "Admin on the
  home" for approver resolution; such users can be named in the policy.

### R-07 The requester is never an approver; fallback to org admins (FR-015)

- **Decision**: The requester is removed from the resolved set at resolution time and again at
  decision time, on every channel (web, Slack, on-call is not a person). If the set is empty, standing
  org admins other than the requester are used; if still empty, creation is refused with a clear
  error. With two approvals required and fewer than two eligible people, org admins top the set up.
  A unique index on (request, actor) prevents one person counting twice.
- **Rationale**: FR-015, FR-019, edge cases "No eligible approver" and "only one eligible approver".

### R-08 Role elevation on folders (FR-013, FR-014) **(tightens spec)**

- **Decision**:
  1. A folder is an *elevation home* only if its own policy has `elevation_enabled = true`, set by an
     org admin. For a "Request elevation" from a dashboard, the home is the **nearest
     elevation-enabled folder at or above the dashboard's folder**; if none, the org.
  2. For role-elevation requests the whole policy (approvers, required approvals, durations, on-call
     source, contact point, maximum auto-approved role) is taken from that enabled folder's policy,
     never from a nearer subfolder policy.
  3. On a policy with `elevation_enabled = true`, these fields are writable by org admins only:
     `elevation_enabled`, `elevation_max_auto_role`, whether role elevation is an allowed kind, the
     on-call source **and the Slack contact point**.
  4. A human approval of an elevation request counts only if the approver's *standing* org role is at
     least the requested role. On-call auto-approval of elevation is capped by
     `elevation_max_auto_role` (default Editor).
- **Rationale**: The spec says the folder "or one of its ancestors" may be enabled. Read literally, a
  user with Edit on an enabled folder could create a subfolder, become its Admin, attach their own
  policy with their own on-call source, and auto-approve their own elevation. Anchoring the home and
  the policy at the folder the org admin actually enabled keeps the spec's intent (service owners
  decide) without that path. The contact point is added to the locked fields because Slack is a
  decision channel (see R-21).
- **Alternatives considered**: Forbidding policies on subfolders of enabled folders — rejected, it
  would break ordinary resource-access routing for those subfolders.

### R-09 Home is derived, the stated home must match (FR-010, FR-011)

- **Decision**: `HomeResolver` computes the home from the target (and for elevation from the
  referenced dashboard) using a background service identity so that the requester's lack of access
  does not matter. The API accepts `home` and rejects the request with `400` if it differs. The home's
  org must equal the request's org. A dashboard without a folder has the org as home. Policy lookup
  walks `folder.Service.GetParents` from the home upward, then the org default policy.
- **Rationale**: FR-011. Home is re-derived at decision time so that a moved dashboard is decided by
  its current home (edge case), and a deleted target cancels the request.

---

## 3. Grants and reversal

### R-10 Grants are applied through existing services and tracked in a ledger (FR-022, FR-023, FR-025)

- **Decision**: Access is applied only through the existing service-layer APIs, as a background
  service identity, never by direct SQL into RBAC tables:
  - dashboard/folder/data source → `SetUserPermission` on the matching permissions service;
  - team membership → `accesscontrol.TeamPermissionsService.SetUserPermission` (which runs
    `teamimpl.AddOrUpdateTeamMemberHook` / `RemoveTeamMemberHook`);
  - role elevation → `org.Service.UpdateOrgUser`;
  - cross-org membership → `org.Service.AddOrgUser` with `org.RoleNone` / `RemoveOrgUser`.

  Every (org, user, effect kind, target) that Access Requests touches has one **effect** row
  (`access_grant_effect`) holding `baseline` (what the user has without any grant), `applied` (what
  Access Requests last wrote) and the active grants that reference it. The value written is always
  `max(baseline, levels of active grants)`. When a grant ends the same formula is recomputed; when the
  last grant ends the baseline is written back and the effect row is removed.
- **Rationale**: Using the services keeps dual-write/Zanzana/K8s redirects, cache invalidation and
  hooks working (FR-022: "ordinary Grafana access"). The ledger gives the exact semantics of FR-025:
  prior access restored (acceptance 2.4), overlapping grants neither cut short nor left behind (2.6).
  The applier receives only the fields of the approved request (FR-023).
- **Alternatives considered**: (a) Remember "previous value" per grant and restore it — rejected by
  the spec itself (wrong with overlaps and administrator changes). (b) Native expiry on RBAC
  assignments — does not exist in the permission stores and would change shared schema.

### R-11 Administrator changes during a window (FR-025, acceptance 2.3 and 2.5)

- **Decision**: Changes made by anyone other than Access Requests to something an active effect
  covers are observed **inside the same database transaction** and folded into the ledger:
  - resource permissions and team membership: a small observer invoked from the existing `OnSetUser`
    hook option (`pkg/services/accesscontrol/resourcepermissions/options.go`) configured in
    `pkg/services/accesscontrol/ossaccesscontrol/{folder,dashboard,team}.go`;
  - basic role and org membership: an equivalent observer invoked from
    `orgimpl` `UpdateOrgUser` / `RemoveOrgUser`.

  Access Requests marks its own writes through the context so they are not treated as administrator
  changes. An observed change sets `baseline` to the administrator's value. If that value is at or
  above `applied`, the grants simply have nothing left to remove at the end ("separately given access
  is kept" — including when the administrator sets the *same* level, which a value comparison could
  not detect). If it is below `applied` (a demotion or removal), the administrator's value stands and
  the remaining active grants on that effect are ended as Revoked with reason
  `superseded_by_admin_change`. As a safety net the reverter also compares stored state with `applied`
  before writing and, on unexplained drift, treats the stored value as the new baseline and writes
  nothing.
- **Rationale**: FR-025 requires "the administrator's change stands". Only an in-transaction observer
  can see a same-value write.
- **Alternatives considered**: Value comparison only at end of window — cannot detect same-value
  grants by an administrator. Wrapping the HTTP permission endpoints — misses provisioning, API and
  other internal callers.

### R-12 Reverter: background service, HA-safe, always on (FR-026, FR-028, SC-003)

- **Decision**: A `registry.BackgroundService` (registered in
  `pkg/registry/backgroundsvcs/background_services.go`) runs a sweep immediately on start and then
  every `[access_requests] revert_interval` (default 30s, accepted range 10s–60s). Each sweep runs
  under `serverlock.ServerLockService.LockExecuteAndRelease` so that only one instance in an HA setup
  works at a time. A sweep: (1) reverts grants whose `ends_at` has passed; (2) retries failed
  reversals with backoff capped at the interval; (3) finishes applications left half-done by a crash;
  (4) sends the 15-minute reminders; (5) closes pending requests older than 7 days as Cancelled;
  (6) cancels requests / ends grants whose target, team or user has disappeared or been disabled.
  The service is **not** disabled by the toggle, the instance setting or the org switch: with the
  feature off it only performs steps 1–3 and 6 for grants that already exist, and does nothing at all
  when there are none. A grant is reported `ended` only after its reversal succeeded; until then it
  stays `ending` with the error recorded, logged and counted in a metric.
- **Rationale**: FR-026 ("within two minutes", "retried until it succeeds", "catch up after downtime",
  "continue when the feature is turned off"). 30s interval + one retry stays inside two minutes.
  Tests use `testing/synctest` for time, per `AGENTS.md`.
- **Alternatives considered**: One timer per grant (lost on restart, not HA-safe); reusing
  `pkg/services/cleanup` (hourly cadence, too coarse).

### R-13 Externally managed roles and teams (edge cases)

- **Decision**: Role sync on login goes through `OrgSync.SyncOrgRolesHook`
  (`pkg/services/authn/authnimpl/sync/org_sync.go`), which calls `org.Service.UpdateOrgUser`. That
  call passes through the observer of R-11 in a dedicated "provider sync" mode: the provider's role
  becomes the ledger `baseline` and the value actually stored stays `max(provider role, active
  grants)`, so the grant holds for its window and the user ends on the provider's role. Role
  elevation is refused, with an explanation, for a user whose role is managed by a mechanism that
  does not pass through this path (the applier exposes a capability check that other editions can
  extend). Team membership requests are not offered for teams with externally synchronised members
  (`IsExternal` membership / team sync).
- **Rationale**: Edge cases "Basic role is managed by an external identity provider" and "Team
  membership is managed externally".
- **To verify during implementation**: the exact helper that tells whether a user's role is
  externally synced (auth-info / `IsSkipOrgRoleSyncEnabled` on the authn client).

### R-14 Immediate effect (FR-022)

- **Decision**: After apply and after revert the service clears the user's permission cache
  (`accesscontrol.Service.ClearUserPermissionCache`; the permission services already invalidate
  after commit) and the signed-in-user cache entry used by the user service, so the next request sees
  the new role/permissions.
- **Rationale**: "MUST take effect on the requester's next action".

### R-15 Extension (FR-029)

- **Decision**: `Extend` creates an ordinary request with `extends_grant_id`. On approval, if the
  linked grant is still active, its `ends_at` becomes `min(ends_at + requested, now + policy max)` in
  the same transaction as the decision; no grant row is created. If the grant has ended, the request
  is treated as a new request and creates a normal grant.
- **Rationale**: FR-029 and edge case "Extension requested or approved after the grant has ended".

### R-16 Cross-org (FR-030, FR-044)

- **Decision**: Target lookup is by UID in the user's current org first; if absent, in other orgs
  only when `[access_requests] allow_cross_org` is true and the owning org allows non-member requests.
  Because UIDs are unique per org rather than per instance, a UID that matches in more than one other
  org is resolved only if the link carries `orgId`; otherwise it is treated as not found. Approval
  adds an `org_member` effect (baseline "not a member", applied `None` role) plus the resource
  effect. At the end the org membership is removed only if its effect baseline is still "not a
  member" and the user holds nothing else in that org (no other active grant, role still `None`, no
  team membership, no other managed permission).
- **Rationale**: FR-030, FR-044, acceptance 7.2–7.5.

---

## 4. Requests, decisions, card

### R-17 Exactly one outcome under concurrency (FR-019)

- **Decision**: A decision is one transaction: re-check eligibility, insert the decision row (unique
  on request + actor), then `UPDATE access_request SET state=?, version=version+1 WHERE id=? AND
  state='pending' AND version=?`. Zero rows affected means somebody else finished first: the
  transaction rolls back and the API answers `409` with the existing outcome. With two approvals
  required, the count of approvals by *currently eligible, distinct* approvers is taken inside the
  same transaction. Duplicate pending requests are prevented by a nullable unique `pending_key`
  column that is set while pending and cleared on close (portable across SQLite, MySQL, PostgreSQL).
- **Rationale**: FR-019, FR-004, edge case "Simultaneous decisions". Store tests are named
  `TestIntegration*` to run on the SQL matrix.

### R-18 The card: one stored summary, two renderings (FR-006, FR-007, FR-008)

- **Decision**: The summary is assembled server-side with a background identity, sanitised (data
  source URL user-info stripped; only non-secret fields read; no `secureJsonData`), and stored once as
  JSON on the request. The API has two response shapes, `RequestFullView` and `RequestLimitedView`,
  built by one function that picks the shape from the viewer's eligibility at read time. The limited
  shape is an allow-list (kind, title, approver display names, channel name) — never the full shape
  with fields blanked. Preview before submission stores nothing and returns the limited shape unless
  the viewer is an eligible approver/org admin of the owning org.
- **Rationale**: FR-007 and SC-007; an allow-list cannot leak a field added later.
- **Alternatives considered**: Filtering in the frontend — rejected, the data would already have left
  the server.

### R-19 Rate limits and existence disclosure (FR-009)

- **Decision**: Creation is limited per user using counts in the database (works across HA nodes):
  at most 10 created requests per rolling hour and 20 pending at once. Preview is limited per user to
  30 per minute with an in-process `golang.org/x/time/rate` limiter (same library as
  `pkg/api/frontend_logging.go`). Limits are checked before approver resolution and before any
  notification. Justification is 1–1000 characters, stored and rendered as plain text. A non-existent
  UID returns the same `404` as today.
- **Rationale**: FR-009, edge case "Request flooding". The spec accepts that an existing resource's
  kind and title are shown to a signed-in user (assumption "One card, two views").

### R-20 "Resource opens without reload" (acceptance 1.6)

- **Decision**: The request page polls the request (RTK Query `pollingInterval`, 5s while pending and
  the tab is visible) and navigates to the resource when the state becomes Approved.
- **Rationale**: Simple and independent of websocket availability.
- **Alternatives considered**: Grafana Live channel — more moving parts for no user-visible gain.

---

## 5. Slack

### R-21 Posting and deciding from Slack (FR-039–FR-042) **(tightens spec)**

- **Decision**:
  - Access Requests posts its own message with the Slack Web API using the token and recipient of the
    chosen alerting contact point, read (decrypted) through
    `ngalert/notifier.ReceiverService.GetReceiver` with a background identity. It stores channel id
    and message timestamp on the request to update the message later. Contact points that use an
    incoming-webhook URL get a plain link message (no buttons, no later update).
  - The signing secret is **not** added to the alerting integration schema (that schema lives in the
    external `github.com/grafana/alerting` module). It is kept in an Access Requests table
    (`access_request_slack_binding`) per (org, contact point), encrypted with `secrets.Service`, and is
    shown as an extra "Access Requests" section on the contact point form and on the admin page.
  - Setting or changing the signing secret requires a standing **org admin**. The binding stores a
    fingerprint of the Slack settings it was approved for (API URL, token hash, recipient). If the
    contact point is later changed so the fingerprint no longer matches, buttons are no longer
    offered until an org admin re-enters the secret. Buttons are only offered when the contact point
    talks to the official Slack API host.
  - Incoming actions go to `POST /api/access-requests/slack/actions/:bindingId`. The body is
    verified with Slack's `v0` HMAC-SHA256 signature against that binding's secret, with a constant
    time comparison and a timestamp no older than 5 minutes. After that the request named in the
    payload must have been announced **through the same binding**, and channel and message timestamp
    must match what was stored. The clicking user's email is fetched from Slack (`users.info`) with
    the contact point's token, never taken from the payload; it must match exactly one user of the
    org by verified email (R-23), and that user must pass the normal `Eligibility` check.
  - Any failure records no decision, is logged (FR-048), and where Slack allows it the person gets an
    ephemeral explanation.
- **Rationale**: FR-040/FR-041. The org-admin and fingerprint rules are added because anyone allowed
  to edit a contact point could otherwise repoint it (custom API URL, different workspace and signing
  secret) and manufacture "verified" approvals by any approver; binding the secret to the settings it
  was approved for mirrors FR-033.
- **Alternatives considered**: Extending the upstream Slack integration schema — outside this
  repository. Sending through the Alertmanager notification pipeline — cannot return the message
  timestamp needed for updates and cannot carry interactive blocks.

### R-22 Text safety in every channel (FR-043)

- **Decision**: User-supplied text (justification, titles, names) is rendered as plain text
  everywhere: React text nodes in the UI (no `dangerouslySetInnerHTML`, no Markdown), `html/template`
  auto-escaping in email templates (`emails/templates/*.mjml` + `.txt`), and Slack `plain_text`
  objects with `&`, `<`, `>` escaped so that links and mentions are not interpreted. External messages
  contain only the fields listed in FR-043.
- **Rationale**: FR-043, edge case "Hostile text", repository security principle (XSS).

---

## 6. On-call

### R-23 Verified email only (FR-035, FR-041)

- **Decision**: An email is usable for matching only if `user.EmailVerified` is true or the user's
  identity (and therefore email) is asserted by an external identity provider. Matching is
  case-insensitive, and must yield exactly one user (`org.Service.SearchOrgUsersByEmails`).
- **Rationale**: FR-035; a self-declared address could be set to match someone on call.

### R-24 On-call sources and outbound HTTP safety (FR-034, FR-036, FR-037, FR-038)

- **Decision**: An `oncall.Source` interface with four implementations.
  - PagerDuty and Opsgenie (US/EU) call fixed vendor hosts; the policy stores only schedule
    identifiers and an API key.
  - Grafana IRM uses the base URL from `[access_requests] irm_api_url` (operator-set); the policy
    stores schedule id and key.
  - Custom endpoint: HTTPS (HTTP only for hosts explicitly allowed), `GET`, optional headers, and a
    JMESPath expression (`github.com/jmespath-community/go-jmespath`, already a dependency owned by
    the IAM team) selecting the email list.

  All calls use one dedicated HTTP client: no proxy from environment for custom endpoints, redirects
  not followed, 5s total timeout, 64 KiB response cap, and a dialer `Control` hook that checks the
  **resolved** IP at connect time and refuses loopback, private, link-local (incl. cloud metadata),
  unspecified and IPv4-mapped equivalents unless the host is listed in
  `[access_requests] oncall_allowed_hosts`. The URL is also validated on save (same rules, same idea
  as `apps/provisioning/pkg/repository/url_validator.go`). Any error, timeout, non-2xx, oversized or
  unparsable answer means "not on call" and the request continues on the normal path; the failure is
  logged and counted. Answers are cached per policy for `oncall_cache_ttl` (default and maximum 30s);
  the cache is dropped when the policy changes. "Test source" runs the identical code path, is
  available only to those who may edit that policy's on-call source, is rate-limited, and returns
  status and the size-capped body as text.
- **Rationale**: FR-036–FR-038; checking at connect time covers DNS rebinding and redirects.
- **Alternatives considered**: Validating only the URL string — defeated by DNS. Reusing the data
  source proxy — different trust model and settings.

### R-25 Policy secrets (FR-033)

- **Decision**: On-call keys and header values are encrypted with `secrets.Service` and stored in a
  separate column; reads return only `{configured: true}` per secret. The policy stores a
  `destination fingerprint` (source type, region, normalised URL). An update whose destination
  differs from the stored fingerprint must include new secret values, otherwise it is rejected.
- **Rationale**: FR-033; prevents redirecting a stored key to another address.

---

## 7. Notifications, records, operations

### R-26 In-app notifications (FR-043)

- **Decision**: Grafana's existing "notifications" UI (`public/app/features/notifications`) only keeps
  browser-local toasts, so Access Requests adds a small server-side per-user notification list
  (`access_request_notification`), exposed through the API, shown as a badge on the "Access requests"
  nav item and as toasts while the user is active (polled every 60s).
- **Rationale**: Notifications must reach approvers who were not online when the request was made.
- **Alternatives considered**: Grafana Live push only — lost when the user is offline.

### R-27 Email (FR-043)

- **Decision**: Use `notifications.Service` (`SendEmailCommand`) with new templates
  `emails/templates/access_request_*.mjml` / `.txt`. Emails carry a link to the request page with a
  `src=email` marker; opening it never decides anything, and the decision made after signing in is
  recorded with channel `email`. If SMTP is not configured, email is skipped silently.
- **Rationale**: FR-018, FR-020, assumption about outgoing mail.

### R-28 Audit and logs (FR-048)

- **Decision**: Every event is written with a dedicated structured logger (`accessrequests.audit`)
  with stable keys (event, org, request uid, actor, channel, outcome) and passed to an `AuditSink`
  interface whose OSS implementation does nothing more; editions with an audit log provide their own.
  User-supplied values are logged as quoted attributes, never interpolated into the message, per
  `contribute/backend/instrumentation.md`. Secrets and justifications' full text are not logged.
- **Rationale**: FR-048; OSS has no legacy-API audit log.

### R-29 Metrics (FR-049)

- **Decision**: Registered once on the injected `prometheus.Registerer`, no registerer prefixing,
  bounded label values, initialised to zero:
  - `grafana_access_requests_total{kind,state}` (counter, incremented on each state reached);
  - `grafana_access_requests_decision_duration_seconds{channel}` (histogram);
  - `grafana_access_requests_active_grants` (gauge);
  - `grafana_access_requests_oncall_lookup_failures_total{source}` (counter);
  - `grafana_access_requests_revert_failures_total` (counter).
- **Rationale**: FR-049 and `contribute/backend/instrumentation.md` (naming, cardinality,
  registration).

### R-30 Data source requests in OSS

- **Decision**: Appliers are registered per target kind. The data source applier is available only
  when the edition provides a working `DatasourcePermissionsService` (in OSS it is a no-op stub in
  `pkg/services/accesscontrol/ossaccesscontrol/datasource.go`). Where it is unavailable the data
  source kind is reported as not available and its request page is not shown.
- **Rationale**: Spec assumption "Data source access requests are available where per-data-source
  permissions are available".

### R-31 Testing approach

- **Decision**: Go unit tests for eligibility, home/policy resolution, ledger arithmetic, Slack
  signature verification, outbound destination guard and view shaping; `testing/synctest` for the
  reverter and reminders; `TestIntegration*` store tests for transactions and unique constraints on
  the SQL matrix; HTTP handler tests for authorisation of each endpoint. Frontend: React Testing
  Library tests following the `frontend-testing-strategy` skill; one Playwright journey for the core
  loop. A table-driven "reversal matrix" test covers every row of acceptance scenarios 2.3–2.6, 6.4
  and 7.3.
- **Rationale**: `AGENTS.md` testing rules; SC-004–SC-007 are stated as "100% of tested scenarios".

---

## Open items carried to implementation

None block planning. To confirm with reviewers: R-08 (elevation home anchored at the enabled folder),
R-21 (org-admin-only Slack signing secret with settings fingerprint), R-13 (helper used to detect
externally synced roles), R-06 note on custom roles.
