# Research: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No `NEEDS CLARIFICATION` items remained in the Technical Context after the spec was written. The decisions below resolve the open technical questions found while planning. Each decision was taken without asking, because no one was available to answer. Items marked **Verify** must be confirmed in code before the matching task starts.

Codebase facts come from exploration of the repository at the current commit. File references are repo-relative.

---

## R-01: Backend shape: domain package with legacy HTTP routes, not an App Platform app

**Decision**: Build `pkg/services/accessrequests/` as a domain service. Expose it over HTTP through routes registered in `pkg/api/` (`pkg/api/api.go` `registerRoutes`).

**Rationale**:
- The feature is a command API (submit, decide, revoke, extend, cancel, test-source), not a CRUD resource with versioned kinds. The App Platform (`apps/`, `make gen-apps`, CUE kinds) fits CRUD resources such as `apps/folder`.
- It needs a Slack inbound callback that is not Kubernetes-shaped, a background sweeper, and an on-call HTTP client. These fit a plain service plus routes.
- Business logic belongs in `pkg/services/<domain>/`, not in handlers (AGENTS.md).

**Alternatives considered**:
- `apps/access-requests/` with App SDK kinds: rejected. It would add CUE and codegen for a non-CRUD surface, and the Slack callback and sweeper would still be bespoke.
- Put the logic directly in `pkg/api/`: rejected. It breaks the AGENTS.md rule that business logic lives in services.

---

## R-02: Granting access uses the existing resource permissions service and the managed role model

**Decision**: Apply resource-access grants through `accesscontrol/resourcepermissions` (`SetUserPermission`, `SetTeamPermission`). Keys are `managed:users:<id>:permissions` and `managed:teams:<id>:permissions` (`pkg/services/accesscontrol/accesscontrol.go:410-418`). Revert uses the same service.

**Rationale**: This is the path the Permissions tabs already use. Grants then behave like any permanent holder of the access, as FR-015 requires. No new authorization path is added.

**Important constraint found in the code**: A user has one managed permission per resource, not one per grant. `SetUserPermission` replaces the level. Two things follow:
1. If the user already has a managed permission on the resource, applying a grant overwrites it. The grant must therefore snapshot the prior managed level and restore it on revert.
2. If someone else changes the same managed permission during the window, a naive revert would undo their change. FR-018 and SC-005 forbid that.

**Decision on conflicts**: On revert, restore the snapshot only if the current managed level still equals the level the grant set. If it differs, someone else changed it during the window; keep the current level and record a `revert_skipped_conflict` event in the timeline and log. This is the safe reading of FR-018.

**Alternatives considered**:
- Create a separate synthetic role per grant: rejected. It would bypass the existing managed model and show up unexpectedly in the Permissions tabs.
- Always remove the managed permission on revert: rejected. It violates FR-018 and SC-005.

**Verify (before grant applier task)**: Confirm that the dashboard and folder permission services are wired through `resourcepermissions.Service` with the managed role model, and confirm `DeleteResourcePermissions` or `SetUserPermission` with an empty level removes only the managed row.

---

## R-03: Team membership and org role changes

**Decision**:
- Team membership: add and remove through the team permission path used by `teamapi/team_members.go` (`addTeamMember` at line 77, `removeTeamMember` at line 301), not by writing team tables directly. The grant records whether the user was already a member; revert removes membership only if this grant added it.
- Basic role elevation: `org.Service.UpdateOrgUser` with `UpdateOrgUserCommand{Role, OrgID, UserID}` (`pkg/services/org/model.go:136`). The grant snapshots the prior role. Revert restores it only if the current role still equals the granted role, using the same conflict rule as R-02.
- Cross-org (US8): `org.Service.AddOrgUser` with role `None`, then a managed resource permission. Revert removes the org membership only if the grant created it.

**Rationale**: Reuses the services that already emit audit and hooks such as `AddOrUpdateTeamMemberHook` and `RemoveTeamMemberHook` (`teamimpl/store.go:649` and `:701`). That keeps behaviour identical to a manual change, which FR-015 requires.

**Alternatives considered**: Direct writes to `team_member` and `org_user`: rejected. They skip hooks and audit.

**Verify**: Confirm the team permissions path, not the raw team store, is what the team API uses, and confirm the exact name of the team-member add call on the team service, since `team.Service` (`pkg/services/team/team.go:14`) has no add method.

---

## R-04: Visibility of access changes on the next request (FR-020)

**Decision**: Treat the accesscontrol cache as a risk to verify. Require that a grant's apply and revert invalidate the cached permissions for the affected user, so that the next request sees the change.

**Rationale**: The spec requires visibility on the next request, not after a cache delay (FR-020, User Story 3 scenario 7). If `accesscontrol` caches permissions per user, the grant path must clear that cache entry.

**Verify (blocking for grant applier task)**: Locate the accesscontrol user-permission cache and its invalidation hooks. Confirm the resource-permissions set path already invalidates it. If it does not, the grant applier calls the existing invalidation directly. Do not ship the grant applier until this is confirmed by a test.

---

## R-05: Background sweeper and restart safety (FR-019, SC-003)

**Decision**: Implement the sweeper as a `registry.BackgroundService` (`pkg/registry/registry.go:25`), registered in `pkg/registry/backgroundsvcs/background_services.go`. It runs a ticker at `sweep_interval` (default 30 seconds, so the 60-second bound holds with margin). Each tick queries active grants where `end_at <= now` and reverts them. It also sends reminders for grants ending within 15 minutes (FR-025).

Grant state is persisted in the database, not in memory. On restart, the first tick reverts every grant past its end time. This is the restart behaviour spec edge case "server is down" requires.

**Rationale**: Existing services (for example `pkg/services/auth/authimpl/token_cleanup.go`, `pkg/services/cleanup/cleanup.go`) use the same background-service model. The sweeper is idempotent, so a repeated tick is harmless.

**Alternatives considered**:
- One in-memory timer per grant: rejected. Timers are lost on restart and do not scale.
- A cron via an external scheduler: rejected. Adds a dependency the feature does not need.

**Multi-instance note**: With several Grafana instances, every instance runs the sweeper. Revert must therefore be idempotent and guarded by a row-level state transition (`active` to `ended`/`revoked`) in one transaction, so that two instances cannot both revert the same grant. Use `UPDATE ... WHERE state = 'active'` and check the affected row count.

**Verify**: Confirm how other background services avoid duplicate work across instances in this repo, and match that approach.

---

## R-06: Slack integration

**Decision**:
- **Posting and updating messages**: post through the Slack Web API (`chat.postMessage`, then `chat.update`) using the contact point's bot token, from the `accessrequests/slack` package. Do not route through the Alertmanager Slack notifier.
- **Signing secret**: add an optional `signing_secret` field to `SlackIntegration` in `pkg/services/ngalert/api/tooling/definitions/contact_points.go` (near line 244). Store it as a secret. Existing contact points keep working without it (spec assumption).
- **Inbound callback**: new route `POST /api/access-requests/slack/interactions`. When a signing secret is set, verify the Slack `X-Slack-Signature` and `X-Slack-Request-Timestamp` headers with HMAC-SHA256 and reject timestamps older than five minutes (FR-027). When no secret is set, accept a click only if the request ID carried in the button value and the channel ID in the payload match the message posted for that request.
- **Identity**: match the click to a Grafana user by the email in the click payload where Slack provides it. Otherwise look it up with the contact point's credentials (FR-028). Refuse unmatched clicks.

**Rationale**: The repo has no Slack inbound route and no signing-secret support (research of `pkg/api/`, `pkg/services/ngalert`). Posting through the Slack Web API gives control over button blocks and message updates, which the Alertmanager notifier does not expose.

**Alternatives considered**:
- Use the Alertmanager Slack notifier for posting: rejected. The sender lives in the external Alertmanager fork (`go.mod`) and cannot render interactive buttons or update messages.
- Accept clicks without verification when no secret is set but rely only on channel matching: this is the spec's chosen behaviour (FR-027), so it is implemented as specified and documented as weaker.

**Verify**: Confirm the Slack token form used by existing contact points (`URL` or `Token` in `SlackIntegration`), since only a token can call `chat.postMessage`. If a contact point has only a webhook URL, Slack cannot update that message. Decide in the Slack task whether a webhook-only contact point receives the post without buttons, or the feature refuses to use it. Recommended: refuse and show a policy validation error, so buttons are never shown on a message that cannot be updated.

**Security**: Never log tokens or signing secrets. Store both encrypted. Never return them after save (FR-032).

---

## R-07: On-call sources and the 30-second cache (FR-029 to FR-033)

**Decision**:
- Provider clients in `accessrequests/oncall/`: Grafana IRM, PagerDuty, Opsgenie (US and EU endpoints), and a custom HTTP(S) JSON endpoint with a configurable JSON path to emails.
- Each client uses the Grafana HTTP client with a timeout (default 5 seconds). Any error, timeout or unusable answer leaves the request pending and increments `grafana_access_requests_oncall_errors_total{source}`.
- Cache: an in-process cache keyed by `(policy ID, requester email)` with a 30-second TTL (`oncall_cache_ttl`). In multi-instance deployments each instance caches independently; this is acceptable at a 30-second TTL and is recorded as a known limitation.
- **Test source**: calls the same client without caching and returns status, body and selected emails. Secrets are never echoed.
- Custom HTTP endpoints are restricted from reaching private network targets by default. This is a security constraint and must match existing outbound-request policy in the repo. **Verify** the existing SSRF guard used by data source and webhook code, and reuse it.

**Rationale**: The spec fixes the provider list, the cache duration and the fallback. The IRM plugin is a dependency, not a change.

**Alternatives considered**: A shared cache in the database: rejected for a 30-second TTL; it adds writes on every request.

---

## R-08: Persistence and migrations

**Decision**: Add a migration package `pkg/services/sqlstore/migrations/accessrequests/` with `AddMigration(mg *migrator.Migrator)`, registered from `pkg/services/sqlstore/migrations/migrations.go`. Follow the newer pattern in `pkg/services/sqlstore/migrations/ssosettings/migrations.go`. Tables are defined in the data model (data-model.md). Use indexes on `(org_id, state)`, `(requester_id, state)`, `end_at` for the sweeper, and a unique index on the active-duplicate key (spec edge case "duplicate requests").

**Rationale**: Matches the repo's per-package migration style. The newer style is preferred to the older `team_mig.go` style.

**Verify**: Check whether a migration ID golden test exists in the migrations directory. If it does, update it in the same PR.

---

## R-09: Storage access and SQL safety

**Decision**: Use the existing xorm-based session pattern in the store. All queries are parameterized. No string-built SQL. Transactions wrap decision recording and grant state transitions so that the decision and the grant application are either both committed or neither is (FR-016).

**Rationale**: AGENTS.md security rule (SQL injection), and FR-016 requires the recorded decision to exist before a grant applies. Recording the decision in a transaction and then applying the grant, with a state marker that lets the sweeper retry an unfinished apply, achieves that without holding a DB transaction across external calls.

**Decision detail for apply failures**: A failed apply does not mark the request approved (spec edge case). The request moves to `failed` with a reason visible to approvers. Retries are not automatic in this release.

---

## R-10: Routing and approvers

**Decision**: Resolve approvers at submission and store them with the request (FR-009). Resolution order:
1. Explicit approvers from the home's policy (users and teams).
2. If none, users holding Admin on the home (`accesscontrol` managed and builtin roles for the resource).
3. For the org home, org admins.
Then remove the requester (FR-012). If none remain, route to org admins excluding the requester. If the requester is the only org admin, the request is shown as needing attention and is not auto-approved.

Policy inheritance (FR-034): a folder policy applies to subfolders with no policy of their own. Resolution walks up the folder tree once at submission and stores the chosen policy ID with the request.

**Rationale**: Storing resolved approvers gives the stable behaviour the spec requires. Walking up the folder tree at submission avoids repeated lookups during decisions.

---

## R-11: Frontend integration point

**Decision**: Render the request page in place of the existing error state, gated by the `accessRequests` toggle:
- Dashboards: `DashboardScenePageStateManager.ts` sets `loadError` (for example line 1055, `status: 404`). `DashboardScenePage.tsx` renders the error at lines 149-151. The request page replaces that rendering when the toggle is on and the error is a not-found or permission error.
- Legacy dashboard path: `public/app/features/dashboard/containers/DashboardPageError.tsx`.
- Folders and data sources: `public/app/core/components/PageNotFound/EntityNotFound.tsx`.

The request page is a new feature directory `public/app/features/accessRequests/`. Routes are declared in `public/app/routes/routes.tsx` using the toggle pattern used by other features.

**Verify**: Grafana may return 404 rather than 403 for resources a user cannot see, to avoid revealing existence. If so, the request-page trigger must treat 404 from these specific endpoints as "may be access denied", and the API must confirm the resource exists before creating a request. Confirm which status the dashboard and folder APIs return for an unauthorised user before writing the trigger.

**Frontend API**: RTK Query `createApi` slice (`public/app/api/clients/` and `public/app/features/browse-dashboards/api/` show the pattern).

---

## R-12: Metrics, logging and audit

**Decision**:
- Metrics follow `contribute/backend/instrumentation.md`: full `grafana_` names in `Name`, `Namespace: "grafana"`, snake_case, `_total` suffix on counters, one registration. Planned metrics: `grafana_access_requests_created_total{kind}`, `grafana_access_requests_decided_total{kind,state,channel}`, `grafana_access_requests_time_to_decision_seconds{channel}` (histogram), `grafana_access_requests_active_grants` (gauge), `grafana_access_requests_oncall_errors_total{source}`, `grafana_access_requests_grant_revert_failures_total`. Labels are bounded (kind, state, channel, source). Never user or request IDs as labels.
- Logs: dedicated log source `accessrequests`. Every create, apply, revert and policy change is logged (FR-041).
- Audit: OSS has no-op hooks; Enterprise audit events are added through the existing audit hook mechanism, in a separate Enterprise change.

**Verify**: Check the rule about registering metrics in `contribute/backend/instrumentation.md` (lines 117-127) before registering the first metric.

---

## R-13: Testing approach

**Decision**:
- Backend unit tests: fakes for accesscontrol, team, org, notifications, secrets and Slack. Time-based tests (sweeper, cache TTL, window expiry, reminder timing) use `testing/synctest`, not sleeps.
- Backend integration: `TestIntegration*` for store and end-to-end grant apply and revert across SQLite, MySQL and Postgres (`make test-go-integration-postgres` and the MySQL equivalent after `make devenv sources=postgres_tests,mysql_tests`).
- Frontend: Jest and RTL for request page, inbox and policy editor. Playwright E2E for US1 and US2. Selectors via the `add-e2e-selectors` skill.
- Acceptance tests named in the spec (SC-003, SC-004, SC-005) map to backend integration tests.

---

## Open items carried to tasks

| ID | Item | Blocks | Owner step |
|----|------|--------|-----------|
| V-1 | Confirm dashboard and folder permission services use `resourcepermissions` with managed roles (R-02) | Grant applier | tasks |
| V-2 | Confirm accesscontrol cache invalidation on set and delete (R-04) | Grant applier, FR-020 test | tasks |
| V-3 | Confirm team membership add path and the team service method name (R-03) | Team grants | tasks |
| V-4 | Confirm whether Grafana returns 404 or 403 for an unauthorised dashboard and folder (R-11) | Request-page trigger | tasks |
| V-5 | Confirm Slack contact points always carry a token, or decide on webhook-only handling (R-06) | Slack task | tasks |
| V-6 | Confirm the SSRF guard for outbound HTTP to reuse for custom on-call endpoints (R-07) | On-call custom source | tasks |
| V-7 | Confirm multi-instance coordination pattern for background services (R-05) | Sweeper | tasks |
| V-8 | Check for a migration ID golden test (R-08) | Migration | tasks |
