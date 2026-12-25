# Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question for the plan. Each entry is a decision with its rationale and the alternatives considered. Decisions that were not obvious from the codebase are marked **Assumption** and must be confirmed in review; they are also restated in the plan's Technical Context.

Codebase facts below were checked against this checkout (Go 1.27.4 per `go.mod`, Node 26.13.0 per `.nvmrc`).

---

## R1. Where the backend lives

**Decision**: A new Go package `pkg/services/accessrequests/` holds the domain logic (routing, state machine, grants, sweeper, on-call, Slack and email delivery). The HTTP handlers live in `pkg/api/accessrequests*.go` and only translate requests to service calls.

**Rationale**: `AGENTS.md` requires business logic in `pkg/services/<domain>/` and not in API handlers. Existing domain services (`pkg/services/team`, `pkg/services/org`, `pkg/services/folder`) follow this split. Plain HTTP routes in `pkg/api` match how team, org and folder endpoints are exposed today.

**Alternatives considered**:
- *New App SDK app under `apps/accessrequests/`* (like `apps/iam`, `apps/quotas`). Rejected for v1: the App SDK path adds kinds, codegen (`make gen-apps`), and a separate Go module, and the feature needs a background sweeper and cross-service calls that are simpler inside the core process. Revisit if the feature later needs Kubernetes-style resource APIs.
- *Put everything in `pkg/services/accesscontrol`*. Rejected: that package owns authorization evaluation, and mixing request workflows into it would widen its responsibility.

---

## R2. Persistence

**Decision**: New tables in the main Grafana database, created by a migration package under `pkg/services/sqlstore/migrations/accessrequests/`, accessed through a `store` interface in the service package backed by `sqlstore` (xorm). Tables are listed in `data-model.md`.

**Rationale**: `AGENTS.md` names `sqlstore` as the database access path and `pkg/services/sqlstore/migrations/` as the migration home. Existing features with their own tables (for example `pkg/services/sqlstore/migrations/accesscontrol/`) use the same layout. The spec has no multi-instance storage requirement that would need unified storage.

**Alternatives considered**:
- *Unified storage (`pkg/storage/unified`)*. Rejected: it adds a second deployment-cadence contract (see `pkg/storage/unified/AGENTS.md`) for no gain in v1, and this feature does not change search or resource storage.
- *Store state in the Alertmanager or kvstore*. Rejected: requests and grants need transactional state transitions and queryable history, which kvstore does not provide.

---

## R3. Applying and reverting grants (FR-015, FR-017)

**Decision**: A grant applies through the existing services only, never by writing RBAC tables directly:
- Dashboard and folder permissions: the existing resource-permission service (`pkg/services/accesscontrol/resourcepermissions`), creating a user permission for the level requested.
- Data source permissions: the same resource-permission mechanism, scoped to the data source.
- Team membership: the existing team service (`pkg/services/team`), adding the user as a member or admin.
- Organization role elevation: the existing org service (`pkg/services/org`, `UpdateOrgUser`).
- Cross-org access: the org service (`AddOrgUser`) with the `None` role plus the requested access.

Before applying a change, the service records what it changed in the grant row (`changes` JSON: prior org role, whether the org membership was created, whether a permission was created, whether a team membership was added). Revert removes only those recorded items. Nothing else is touched, so access given by other routes survives (FR-017, User Story 3 scenario 4).

**Rationale**: Using the existing services keeps the feature inside the current permission model, as the spec's Assumptions require ("the feature uses them unchanged"). Recording exactly what was changed is the only way to satisfy "remove exactly what the grant added".

**Alternatives considered**:
- *Compute the reverse from the current state at expiry*. Rejected: it would remove access that was given by other means during the window (for example a later View grant).
- *Create a separate temporary role per grant*. Rejected: it adds custom-role churn and does not handle org role restoration.

**Resolved (T005)**: The methods are on `accesscontrol.PermissionsService` (`pkg/services/accesscontrol/accesscontrol.go`), which the folder, dashboard and data source permission services implement.
- Create or change a user's level: `SetUserPermission(ctx, orgID, accesscontrol.User{ID: userID}, resourceID, permission)`, with `permission` `View`, `Edit` or `Admin` (`Query`, `Edit` or `Admin` for data sources).
- Remove a user's permission: the same call with `permission = ""`. `setResourcePermission` deletes every current row on the resource that is not in the new action set, so an empty set removes the user's permission.
- Read: `GetPermissions(ctx, requester, resourceID)`, with `MapActions` giving the level name.

Caveat: the OSS data source `SetUserPermission` is a stub that returns nil (`pkg/services/accesscontrol/ossaccesscontrol/datasource.go`), so a user grant on a data source has no effect in OSS builds until that is implemented. The team permission service has no `MapActions`, so team admins are not read through it; a team home falls back to org admins until the team story adds that lookup.

---

## R4. Expiry and the sweeper (FR-016, FR-018, edge case on restart)

**Decision**: A background service implementing Grafana's background-service pattern (see `pkg/services/grpcserver/service.go` for an example of a registered service) runs every `sweep_interval` (default 60 seconds). Each run selects active grants whose end time has passed and reverts them. The first run after startup handles every overdue grant, which covers the "Grafana was down" edge case. Revert is idempotent: a grant is moved to `ended` or `revoked` in a single conditional update before its changes are reverted, so a crash mid-revert is retried on the next run.

**Rationale**: A polling sweeper matches the spec's one-minute tolerance and is simple to reason about after a restart. The conditional state update prevents double revert when several Grafana instances run the sweeper.

**Alternatives considered**:
- *One timer per grant*. Rejected: timers are lost on restart and do not scale across instances.
- *Lazy expiry on read only*. Rejected: an unread expired grant would stay in effect and violate SC-002.

**Testing**: Sweep timing is tested with `testing/synctest` rather than sleeps, as `AGENTS.md` requires.

---

## R5. Concurrency of decisions (FR-011, FR-012, User Story 2 scenario 6)

**Decision**: Every state change is a conditional update (`UPDATE ... WHERE id = ? AND state = 'pending'`). The second of two concurrent decisions updates zero rows and is refused with "already decided". Two-approval requests record each approver's decision in a decision table with a unique `(request_id, approver_user_id)` constraint.

**Rationale**: This works the same on SQLite, MySQL and Postgres, which Grafana supports, without relying on row locks that behave differently across them.

**Alternatives considered**: `SELECT ... FOR UPDATE`. Rejected: not supported uniformly by SQLite, and the conditional update already gives the required first-wins behavior.

---

## R6. Approver resolution and four-eyes (FR-005, FR-007, FR-008, FR-009)

**Decision**: Approvers are resolved from the request's home policy in this order:
1. The explicit approver list on the policy (users and teams). Team members are expanded at routing time; deleted teams are dropped.
2. If the list is empty, users holding Admin on the home (folder, team or data source permission).
3. For an org-level home, org admins.

The requester is removed from the set. Org admins other than the requester are the fallback when no eligible approver remains. If none exists, the request stays pending and is shown to org admins as having no eligible approver (spec edge case; see the four-eyes assumption in the spec).

**Rationale**: Matches the spec exactly and keeps resolution in one function that is easy to unit test.

**Alternatives considered**: Recording self-approval as the PRD text suggests. Rejected by the spec's four-eyes assumption (G4 / FR-009).

---

## R7. Routing home for each request (FR-005, FR-006)

**Decision**: The home is computed server-side from the target and never trusted from the client alone. The programmatic API requires an explicit home field (FR-006). The request page sends the same field, which the server checks against the target. For a dashboard, the home is its folder; for a folder, the folder itself; for a data source, the data source; for a team, the team; for elevation from a dashboard, the dashboard's folder; otherwise the organization.

**Rationale**: Server-side derivation prevents a requester from routing a request to a folder whose admins they want to reach. The explicit field keeps the API self-describing as FR-006 requires.

---

## R8. Frontend placement and data fetching

**Decision**:
- Request page, inbox and request card: new feature folder `public/app/features/access-requests/`.
- Data fetching: RTK Query slice in the same folder, as `AGENTS.md` requires for new frontend data fetching.
- Routes: registered next to the existing app routes under `public/app/routes/`, with the paths `/access-requests` (inbox), `/access-requests/new` (request page) and `/access-requests/:id` (request card).
- Dashboard "not found" interception: the error path in `public/app/features/dashboard-scene/pages/DashboardScenePageStateManager.ts` (currently throws `Dashboard not found` at lines around 355, 729, 1258) is extended to render the request page for permission and not-found errors when the feature is enabled.
- Policy tab: added next to *Permissions* in the folder, team and data source settings. The existing permissions UI in `public/app/features/browse-dashboards/` and `public/app/features/datasources/` is the insertion point.
- Feature gating: `config.featureToggles.accessRequests` checked in the frontend, the same way other toggles are read.

**Rationale**: Keeps the feature self-contained, matches the Redux Toolkit and RTK Query conventions in `AGENTS.md`, and reuses the existing not-found path so SC-004 holds for every resource type.

**Alternatives considered**: A separate top-level app shell. Rejected: the request page has to appear in place of the error page (FR-003), which requires the existing routes to render it.

---

## R9. Slack interactions and the message update (FR-029 to FR-032)

**Decision**:
- *Posting*: the request card is posted to the contact point's Slack destination, with Approve and Deny buttons, through the existing Slack integration path used by alerting contact points.
- *Clicks*: a new endpoint `POST /api/access-requests/slack/interactions` receives button clicks. The request is decided as the Grafana user whose email matches the clicking Slack user (FR-030). No match records nothing.
- *Verification*: when the contact point has a signing secret, the request signature (`X-Slack-Signature`, `X-Slack-Request-Timestamp`) is verified with HMAC-SHA256 and a 5-minute timestamp window. Without a signing secret, a click is accepted only when the request id and channel match the message Grafana posted (FR-031).
- *Message update*: the decision updates the Slack message through the interaction's `response_url`, which Slack provides for each click. Decisions made in the web or by email are posted as a follow-up message to the same channel.

**Rationale**: `response_url` works with webhook-type Slack contact points, which hold no bot token, so existing contact points keep working unchanged (SC-007). A bot token is not required.

**Alternatives considered**:
- *`chat.update` with a bot token*. Rejected as the default: existing webhook contact points have no bot token, so this would force reconfiguration, which the spec forbids. It is used only where a bot token already exists.

**Assumption, needs product confirmation (kept as stated, T007)**: `response_url` is valid for a limited window and a few updates, so a decision made long after the click falls back to a follow-up post, not an in-place edit. FR-032 is satisfied for the click path; for later decisions the channel gets a follow-up message.

**Gap found**: the Slack integration definition in `pkg/services/ngalert/api/tooling/definitions/contact_points.go` (`SlackIntegration`) has no signing-secret field. Adding an optional, encrypted `signingSecret` setting is part of this feature and is delivered in its own PR, because it touches alerting configuration (see plan, Delivery).

---

## R10. Email and the approval link (FR-010, FR-014, User Story 4 scenario 6)

**Decision**: Email uses the existing notifications service (`pkg/services/notifications`), with new templates for request-arrived, decided, expiring-soon (15 minutes before end, FR-022) and expired/revoked. Links point to the request page and carry no decision capability: the decision is still made after the user is signed in to the request page, so an email link cannot be replayed to approve (a forwarded email cannot approve).

**Rationale**: Reuses the existing mail path. Requiring a signed-in decision avoids single-click email approvals, which the spec does not ask for and which are weaker than the signed-in web decision.

**Note**: The spec's wording "from the notification email" (FR-010) is satisfied by the link-to-decide flow above. Product should confirm that an email decision requires a sign-in step; this is recorded as an assumption (T007, kept as the plan states, pending product confirmation).

---

## R11. In-app notifications (FR-014)

**Decision**: The in-app notification for a requester or approver is a server-side notification record in the new service, shown in the access requests inbox and as a count badge. The transient toast system in `public/app/core/components/AppNotifications/` is not used for this, because toasts do not persist.

**Rationale**: No persistent in-app notification store was found for requesters and approvers in this checkout. `AppNotifications/StoredNotificationItem.tsx` exists, but it is client-side and not suitable for approvers who must see requests across sessions.

**Assumption**: No shared cross-feature notification center exists to plug into. If one is added before implementation, this decision is revisited.

---

## R12. On-call sources (FR-033 to FR-038)

**Decision**: A provider interface in `pkg/services/accessrequests/oncall/` with four implementations: Grafana IRM schedules, PagerDuty, Opsgenie (US and EU regions), and a custom HTTP(S) source. Each returns a list of email addresses. The custom source selects emails from a JSON response with a configurable path (JSON path, for example `$.oncall[*].email`). Answers are cached per policy for 30 seconds (`oncall_cache_ttl`, FR-036). Failures, malformed data and empty lists resolve to "not on call" and are counted and logged, and never approve (FR-035). Credentials and header values are stored with the existing secrets service (`pkg/services/secrets`) and encrypted at rest (FR-038). The **Test source** action runs the same provider and shows status and body, with secret values masked.

**Rationale**: One interface with four small providers keeps each external API isolated and testable against recorded responses. Reusing the secrets service matches how other encrypted settings are stored.

**Alternatives considered**: One generic HTTP provider configured for each vendor. Rejected: vendor response shapes and auth differ, and the spec names the four sources explicitly.

**Security (resolved, T006)**: The alerting webhook notifier applies no private-address or allow-list restriction. Its client is `github.com/grafana/alerting/http` (`http/client.go`), which uses the default dialer. It only strips sensitive headers on a redirect. There is therefore no existing restriction for the on-call provider to reuse. Instead, outbound calls to private or loopback addresses are refused unless the operator sets `[access_requests] allow_private_oncall_endpoints = true`, which defaults to `false` in `conf/defaults.ini`. Redirects to another host are not followed (T096).

---

## R13. Feature toggle and configuration (FR-043)

**Decision**:
- Feature toggle `accessRequests` added to `pkg/services/featuremgmt/registry.go` with stage `PublicPreview`, expression `false` (off by default on self-managed instances), and owner `identityAccessTeam` (`@grafana/identity-access-team`). This is the squad that owns resource permissions and team membership, which the feature changes (resolved T002, open item 3). Generated files come from `make gen-feature-toggles`.
- Server configuration section `[access_requests]` in `conf/defaults.ini`, read through `pkg/setting`, with keys: `enabled`, `max_grant_duration` (default `8h`, hard ceiling `24h`), `sweep_interval` (default `60s`, must be positive), `cross_org_enabled` (default `true`), `oncall_cache_ttl` (default `30s`), `allow_private_oncall_endpoints` (default `false`, R12).

**Rationale**: The spec requires both a toggle and operator-set rollout options (FR-043). The toggle gates the feature; the section holds the numeric and boolean limits.

**Alternatives considered**: Putting limits in the toggle expression. Rejected: toggles are for rollout state, and limits need typed values with validation.

---

## R14. Dependency injection and generated code

**Decision**: The new service, its store, the sweeper and the on-call providers are constructed in their package's `ProvideService` and wired in `pkg/server/wire.go`. `make gen-go` regenerates `wire_gen.go`. Feature-toggle generation runs via `make gen-feature-toggles`. The OpenAPI document is regenerated with `make swagger-gen` for the new HTTP routes.

**Rationale**: These are the standard generators in `AGENTS.md`, and running them is part of the change, not a manual edit.

---

## R15. Metrics (Constitution gate; `contribute/backend/instrumentation.md`)

**Decision**: Prometheus metrics with the `grafana_access_requests_` prefix, registered once in the service constructor:
- `requests_total{kind,outcome}`: created, approved, denied, expired, revoked, cancelled, refused.
- `decisions_total{channel}`: channel is one of `web`, `email`, `slack`, `oncall`.
- `grants_active` (gauge), `grants_reverted_total{reason}`.
- `oncall_lookups_total{provider,outcome}` where outcome is `ok`, `error`, `malformed`, `empty`.
- `sweep_duration_seconds` (histogram).

Labels are bounded enums. No user, request id or resource uid is used as a label (cardinality rule in `AGENTS.md`).

**Rationale**: Satisfies the instrumentation guide's naming and cardinality requirements and gives the operators in FR-041 and SC-002 the signals they need.

---

## R16. Logging and audit (FR-041)

**Decision**: Every creation, decision, grant, revert and policy change is written to the server log through `pkg/infra/log` with a named logger (`accessrequests`, plus `accessrequests.oncall`, `accessrequests.slack`). Keys use camelCase. Log messages begin with a capital letter. Enterprise audit entries are added where the enterprise build is installed, as the spec's Assumptions say; the OSS build writes only server logs.

**Rationale**: Follows `contribute/backend/instrumentation.md` and the spec's audit requirement.

---

## R17. Testing approach

**Decision**:
- *Backend unit tests*: state machine, four-eyes, routing, grant change recording and revert, sweeper timing (with `testing/synctest`), on-call provider parsing with recorded responses, Slack signature verification. Store fakes follow existing `*test` fixtures.
- *Backend integration tests*: store and migrations, named `TestIntegration*` so they run in the SQL database matrix (SQLite, MySQL, Postgres) per `AGENTS.md`.
- *Frontend*: unit tests for the request page, inbox and policy tab, following the `frontend-testing-strategy` skill. Panel-specific guidance does not apply.
- *E2E*: Playwright flows for the request-and-approve loop, with selectors added through `add-e2e-selectors`.

**Rationale**: Matches the repo's test classification rules and the spec's independent-test statements for each story.

---

## R18. Delivery and PR split

**Decision**: Delivered as separate PRs in this order, as `AGENTS.md` requires separate frontend and backend PRs:
1. Backend foundation: migrations, store, state machine, routing, grants and sweeper, with the API. Behind the toggle.
2. Backend Slack and on-call: the interaction endpoint, providers, and the signing-secret field on the Slack integration (touches alerting, reviewed separately).
3. Frontend: request page, inbox, request card, and policy tab.
4. Cross-org and team/role elevation as follow-ups in the same series, after the core loop is in review.

**Rationale**: Each PR is independently reviewable and deployable, and the toggle keeps the feature off until all pieces land.

---

## R19. Unified storage compatibility (AGENTS.md)

**Decision**: This feature does not change `pkg/storage/unified/`. It reads folder and dashboard data through the existing services. If a later change needs unified storage, the rules in `pkg/storage/unified/AGENTS.md` apply, including the requirement that client and server changes are not mixed in one PR.

---

## Open items carried to tasks

These are not blockers for planning. Each is a task in the next step.

1. Confirm the resource-permission service method names for create and remove of a user permission (R3).
2. Confirm which URL restriction the alerting webhook notifier applies to outbound calls (R12).
3. Confirm the owner squad variable for the `accessRequests` toggle (R13).
4. Confirm the requirement that an email decision needs a sign-in step (R10).
5. Confirm the `response_url` update behavior and window for the Slack message update (R9).
6. Product confirmation of the self-approval resolution, already recorded in the spec's Assumptions.
