# Research: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question in the plan's Technical Context. Items marked **VERIFY** were not confirmed by reading code in this step and must be checked before the related task starts. The spec's Assumptions section already settles product questions and is not repeated here.

## Repository facts checked

- Feature toggles are declared in `pkg/services/featuremgmt/registry.go` (fields `Name`, `Stage`, `Owner`, `Expression`, `Generate`). `toggles_gen.go` is generated (`make gen-feature-toggles`).
- Permission writes exist: `pkg/services/accesscontrol/resourcepermissions/service.go` has `SetUserPermission`, `SetTeamPermission` and `SetBuiltInRolePermission`.
- Background work uses `pkg/registry/registry.go` `BackgroundService` (`Run(ctx) error`), and serverlock is used in `pkg/services/accesscontrol/acimpl/service.go`.
- Org membership writes: `pkg/services/org/orgimpl/store.go` `AddOrgUser` and `RemoveOrgUser`.
- Email: `pkg/services/notifications` exposes `EmailSender`.
- Alerting contact points: `pkg/services/ngalert/api/tooling/definitions/contact_points.go` defines Slack fields `bottoken` and `bot_token`, typed as `Secret`.
- Migrations: `pkg/services/sqlstore/migrations/*_mig.go`, with `migration_ids_golden_test.go` pinning IDs.
- Secrets: `pkg/services/secrets` (manager, kvstore, database) and `pkg/services/encryption`.
- Apps pattern: `apps/quotas`, `apps/playlist` (CUE `kinds/`, `pkg/apis`, `pkg/app`).
- Metrics rules: `contribute/backend/instrumentation.md` (naming, label cardinality, registration, duplicate registration).
- Frontend has no existing `access-requests` area. Existing areas that the request page must hook into: `public/app/features/dashboard-scene/pages/` (dashboard page), `browse-dashboards/`, `teams/`, `datasources/`.

---

## R-1: Classic service layout vs. App SDK app

- **Decision**: Build the domain in `pkg/services/accessrequest/` with HTTP handlers in `pkg/api/` and Wire DI. Do not create an `apps/accessrequest` App SDK app in v1.
- **Rationale**: Grants must write through the existing permission, team and org services in-process. The sweep is a long-running background task. Secrets go through the existing secrets service. These fit the classic layout directly. Public-preview timing (13.2) leaves little room for CUE codegen and App SDK registration on top of this.
- **Alternatives considered**:
  - `apps/accessrequest` (App SDK, CUE kinds): better fit for a future k8s-style API, but adds codegen, a separate `go.mod`, and a second module to version. Rejected for v1; the package boundary keeps a later move cheap.
  - Putting logic in `pkg/api/`: rejected by `AGENTS.md` (business logic belongs in `pkg/services/<domain>/`).

## R-2: Grant application and exact reversal (FR-017, FR-019, US3)

- **Decision**: Each grant record stores a *pre-state snapshot* taken at apply time: for a resource permission, whether a row existed and its previous level; for team membership, whether the user was already a member; for a basic role, the previous role. Reversal changes only what the grant changed, using the snapshot.
- **Rationale**: FR-019 requires exact reversal and keeping separately given access. The snapshot makes reversal deterministic even after a restart.
- **Rule for resource permissions**: Reversal removes the row only if (a) the snapshot says the row did not exist before and (b) the row's current level equals the grant's level. If a separate change was made during the window, the level differs and the row is kept (US3 scenario 3). Otherwise the previous level is restored.
- **VERIFY-1 result (T004)**: The table is `permission` (not `resource_permission`), one row per role, action and scope (`accesscontrol.Permission` in `pkg/services/accesscontrol/models.go`, with `ID`, `Created`, `Updated`). `setResourcePermission` in `pkg/services/accesscontrol/resourcepermissions/store.go` (around line 356) deletes only actions no longer in the command and inserts only missing actions (`createPermissions`, around line 809). It never rewrites an existing row, so a same-level set is a no-op. Neither the row `id` nor `updated` changes on a same-level write, so neither can detect a separate same-level grant.
- **Decision (T004)**: Revert removes the row when the snapshot says it did not exist and its current level equals the grant's level. A separate same-level grant made during the window is therefore removed with the grant. This is the safe direction (access ends on time, per FR-020), but it contradicts FR-019 and US3 scenario 3 for that one case. Closing the gap needs a store change in `resourcepermissions` (bump `updated` on a same-level set) or a product decision. This is recorded as a known limitation for the US3 task, not silently accepted.
- **Role elevation**: On reversal, the requester keeps the higher of the current role and the snapshot role (edge case "role changed during window"). Never lower a role given separately.
- **Alternatives considered**:
  - Always remove the permission on expiry: violates FR-019 and US3 scenario 3. Rejected.
  - Store only the grant and recompute on revert: cannot distinguish separate grants. Rejected.

## R-3: Expiry sweep, 60-second guarantee and restarts (FR-020, SC-003, FR-023)

- **Decision**: A `BackgroundService` ticks every 15 seconds. Each tick, under serverlock so only one Grafana instance acts, it selects active grants with `end_at <= now` (indexed), reverts them, and sets request state to `expired` or `revoked`. It also selects grants with `end_at - 15m <= now` and `reminded_at IS NULL` and sends the single reminder. Reversal failures are retried on later ticks and logged.
- **Rationale**: State lives in the database, so a restart during the window loses nothing. Reversal happens within one tick (≤15 s) plus processing time, inside the 60 s budget. Serverlock prevents duplicate work across HA instances, and a conditional `UPDATE ... WHERE state='active'` makes any overlap harmless.
- **Testing**: `testing/synctest` drives the clock so the 60-second bound and the restart case (state rebuilt from the DB) run without real sleeps.
- **Alternatives considered**: Per-grant `time.AfterFunc` timers: lost on restart and not HA-safe. Rejected. Lazy expiry on read: cannot revert for absent users and cannot send reminders. Rejected.

## R-4: Idempotent decisions and grant application (FR-013, FR-015, edge cases)

- **Decision**: Decisions are recorded with a conditional state transition (`UPDATE access_request SET state=... WHERE id=? AND state='pending'`). Only the winning transition applies the grant. Each (approver, request) pair has a unique decision row, so a second click by the same person does not count twice. Grant insert uses a unique key on `request_id`, so a retry cannot create a second grant.
- **Rationale**: Handles two-approval counting, duplicate Slack clicks and concurrent decisions without locks held across external calls.
- **Alternatives considered**: `SELECT ... FOR UPDATE` across the whole decision: not portable across SQLite, PostgreSQL and MySQL the same way. Rejected.

## R-5: Approver resolution and requester exclusion (FR-009..011, US2 scenario 6)

- **Decision**: Resolve approvers in `routing.go`: take the policy for the request's home (folder, then parent folders until a policy is found, team, or data source); if none, use the home's Admin holders; for the organization home, org admins. Expand teams to users, de-duplicate, remove the requester. If the set is empty, fall back to org admins other than the requester. If still empty, the request stays pending with status "no eligible approver".
- **Rationale**: Keeps routing as one pure function, which is easy to unit test table-driven.
- **Subfolder inheritance (FR-032) (T011 result)**: walk the folder ancestry; first explicit policy wins. Use `folder.Service.GetParents(ctx, folder.GetParentsQuery{UID, OrgID})` (`pkg/services/folder/service.go` line 48). The unified-storage implementation (`pkg/services/folder/folderimpl/unifiedstore.go` `GetParents`, around line 219) does one `Get` per level and stops silently on a Forbidden error. A requester without access to a parent would therefore cut the chain short. Decision: run the ancestry walk under a service identity, not the requester's identity, so that routing does not depend on who is asking. Routing is server-side only and the requester is never shown the ancestor list. Cost is bounded: one read per level, capped by `cfg.MaxNestedFolderDepth` (default 4, `pkg/setting/setting_folder.go`). Routing caps the loop at that depth plus one as a guard.

## R-6: Unified storage and dual-write (AGENTS.md compatibility)

- **Decision**: v1 does not change `pkg/storage/unified/`. Folder, dashboard and data source permission reads and writes keep using the existing `resourcepermissions` path.
- **VERIFY-4 result (T007)**: `pkg/services/accesscontrol/dualwrite` does not hook permission writes. `ZanzanaReconciler` (`dualwrite/reconciler.go`) and `resource_reconciler.go` periodically read RBAC from the legacy `permission` tables and reconcile them into Zanzana. The zanzana and shadow code in `acimpl/` (`legacy_user_permissions_shadow.go`, `legacy_check_shadow.go`) only compares reads. The one write-path redirect is in `resourcepermissions/service.go` `SetUserPermission` (around line 254): for team members it writes through the K8s API when `teamsMembershipRedirectEnabled` is set.
- **Decision (T007)**: Grant apply and revert call `resourcepermissions.Service.SetUserPermission` for resource permissions and team membership, the same method the Permissions tab and the team-members API use (`pkg/services/team/teamapi/team_members.go` around lines 327 and 346). Basic-role changes use the org service. Writing the `permission` table directly is not allowed, because it would skip the K8s team redirect and the Zanzana reconciliation input. v1 does not change `pkg/storage/unified/`, so no review against `pkg/storage/unified/AGENTS.md` is required for this feature.

## R-7: Slack integration (FR-039..043, US4, SC-007, SC-008)

- **Decision**: Reuse existing alerting contact points. Two posting modes: bot token (`chat.postMessage` and `chat.update`, using the bot token from the contact point) and incoming webhook (post with `blocks`; updates use the `response_url` from the click payload). The interactions endpoint verifies `X-Slack-Signature` and `X-Slack-Request-Timestamp` (reject if older than 5 minutes) when the contact point has a signing secret. Without one, a click is accepted only if the request ID and channel match the posted message and the Slack user maps to a resolved approver (FR-041).
- **Identity mapping (FR-042)**: Use the email in the click payload if present; otherwise call `users.info` with the bot token. Match case-insensitively to a Grafana user email.
- **VERIFY-2 result (T005)**: The contact point schema is `SlackIntegration` in `pkg/services/ngalert/api/tooling/definitions/contact_points.go` (around line 244). It has `URL` (incoming webhook, json `url`), `Token` (bot token, json `token`), and `EndpointURL`. It has **no signing-secret field**. Note: the earlier draft cited `bottoken` and `bot_token`; those belong to `TelegramIntegration` and `WebexIntegration`, not Slack. Slack platform behaviour (not verifiable in this repo): block-action clicks from a message posted with an incoming webhook are delivered to the Request URL of the Slack app that owns the webhook, not to Grafana.
- **Decision (T005)**: Keep FR-039 (both modes post Approve and Deny). Webhook mode needs the operator's Slack app Interactivity Request URL pointed at `POST /api/access-requests/slack/interactions`. Document this in the admin UI and in `contracts/slack-interactions.md`. Risk to record: because the schema has no signing secret, `X-Slack-Signature` verification cannot run for either mode today. Both modes therefore use the no-signing-secret path in the contract (FR-041). Adding a secure `signing_secret` field to `SlackIntegration` is a required follow-up before interactive decisions are considered production-safe; security review must confirm this trade-off.
- **Secret handling (FR-030) (VERIFY-5 result, T008)**: The accessor is `ContactPointService` in `pkg/services/ngalert/provisioning/contactpoints.go`. `GetContactPoints(ctx, ContactPointQuery{OrgID, Decrypt: true}, requester)` returns decrypted secure settings, but only for an OrgAdmin requester (the query doc comment says so). It uses `encryptionService secrets.Service` internally. `accessrequest` does not import `ngalert` in v1: it depends on a narrow interface declared in `accessrequest`, implemented by the provisioning service and bound in `pkg/server`. Import cycle check: `go list -deps ./pkg/services/ngalert/provisioning` shows no `pkg/api` and no `accessrequest` dependency, so a direct import would also compile. The interface keeps the dependency one-way. Read the token with a service identity scoped to the request's org, never log it, never return it.
- **Alternatives considered**: New Slack contact-point type: rejected, the spec requires reuse (FR-039, SC-008).

## R-8: On-call sources and outbound calls (FR-026..031, US5)

- **Decision**: `OnCallSource` interface with `IsOnCall(ctx, requesterEmail) (bool, error)` plus `Test(ctx)` for admins. Implementations for v1: PagerDuty and Opsgenie REST APIs (Grafana IRM schedules deferred, see IRM availability below), and a custom endpoint whose response is parsed for an email list at a configured JSON path. Results are cached per policy for 30 seconds in memory. Error or unexpected shape → "not on call", recorded as an error, never auto-approved (FR-027).
- **IRM availability (T011 result)**: No on-call interface exists in OSS `pkg/`. The only IRM reference is the `grafana-oncall-app` plugin entry in `pkg/services/navtree/navtreeimpl/applinks.go`. **Decision**: v1 omits the Grafana IRM schedule source. Ship PagerDuty, Opsgenie and custom endpoint only. Revisit when IRM exposes an in-process or API interface. Metric label `source` keeps the three values.
- **Outbound safety (FR-031) (VERIFY-3 result, T006)**: No allowlist or SSRF guard exists for admin-configured webhooks or the data source proxy in OSS. The existing egress hook is `validations.DataSourceRequestURLValidator` (`pkg/services/validations/service.go`). Its OSS implementation (`pkg/services/validations/oss.go`) is a no-op, and Enterprise supplies the real check. It is applied by the shared HTTP client provider in `pkg/infra/httpclient/httpclientprovider/http_client_provider.go` (`New(cfg, validator, tracer)`). **Decision**: On-call calls use the injected `httpclientprovider` client, so the same validator applies, with `https` required for custom and PagerDuty and Opsgenie base URLs. Loopback, link-local and private IP literals are rejected at URL validation as a defence in depth. Use a 5-second timeout and `io.LimitReader` for the response body (FR-031).
- **Test endpoint (FR-029)**: Returns status and body to the policy or org admin only. Stored secrets are write-only.
- **Alternatives considered**: Calling PagerDuty and Opsgenie through a generic plugin: rejected, adds a plugin dependency the spec does not name.

## R-9: Notifications (FR-036..038)

- **Decision**: Email through the existing mailer, and in-app as a computed signal (no store; see the VERIFY result below). Each new request, decision and reminder is sent when it happens; no digest (FR-038). The email link opens the request page; the decision is made after sign-in (Assumptions).
- **VERIFY result (T011)**: No server-side in-app notification store exists in `pkg/` (`pkg/services/notifications` only sends email and webhooks). In-app notification is frontend-only today. **Decision**: v1 adds no in-app store and no new table. The in-app signal is a server-computed count of pending requests the caller can decide, returned by the list API and shown on the request page. Email uses `notifications.EmailSender.SendEmailCommandHandler` (`pkg/services/notifications/notifications.go` line 28) with `SendEmailCommand{To, Template, Subject, Data}` (`models.go` line 21). Templates are `public/emails/<name>.html` plus `<name>.txt` (for example `ng_alert_notification.html`). Add an `access_request_*` pair there.

## R-10: Audit and observability (FR-051..053)

- **Decision**: Every event is written to the request timeline table and the server log (logger name `accessrequest`, structured fields without user input in log keys). Enterprise audit log writes go through an OSS no-op interface, with the Enterprise implementation provided behind the `enterprise` build tag, following the existing build-tag pattern (`AGENTS.md`, Build tags).
- **Metrics** (names to be confirmed against `contribute/backend/instrumentation.md`):
  - `grafana_access_requests_requests_total{kind,outcome}`
  - `grafana_access_requests_decision_seconds{channel}` (histogram)
  - `grafana_access_requests_active_grants` (gauge)
  - `grafana_access_requests_oncall_lookups_total{source,result}` (counter; `result` = `on_call`, `not_on_call`, `error`)
- **Rule**: No user, item or request identifiers as labels (cardinality). Register once in the constructor; no re-registration in tests (see the duplicate registration section of the instrumentation guide).

## R-11: Feature toggle and rollout (FR-049, FR-050)

- **Decision**: Toggle `accessRequests` in `registry.go`, `Stage: FeatureStagePublicPreview` (constant confirmed in `pkg/services/featuremgmt/models.go`), `Expression: "false"`, `Generate` for legacy Go and frontend. Owner must be set to the owning squad (to confirm with the product owner). Org-level disable and elevation toggle: decided below (T011 result).
- **Org settings store (T011 result)**: Org preferences were considered first. The org row in `preferences` (`pkg/services/preference/model.go`, `JSONData`) is not safe for this: `pkg/services/preference/prefimpl/pref.go` (around lines 128 and 152) replaces the whole `json_data` from the incoming command, so saving org preferences from the existing settings UI would silently drop access-request keys. **Decision**: store the org flags (`requests_enabled`, `elevation_enabled`) in a dedicated one-row-per-org table, `access_request_org_setting` (`org_id` unique). This is a deliberate deviation from the "prefer org preferences" note. It must be added to `data-model.md` and the migration task (T012 or T013) before implementation. Owner: the request-settings task.
- **Owner (VERIFY-7 resolved)**: `identityAccessTeam` (`@grafana/identity-access-team`, defined in `pkg/services/featuremgmt/codeowners.go`). Decision reason: the feature grants and reverts resource permissions, team membership and basic roles through `accesscontrol` and org services, which that team owns; it also owns the existing `externalServiceAccounts` toggle. Pending confirmation by the product owner.
- **Off-state**: With the toggle off, routes are not registered and the frontend shows the existing not-found and permission errors unchanged (FR-049).

## R-12: Frontend approach

- **Decision**: RTK Query slice in `public/app/features/access-requests/api/` for all endpoints. Request page is a single component driven by the item summary from the API (SC-010), not by the client-side dashboard model, so it works without access to the item. Policy tab component is shared by folder, team and data source pages. Sanitising: justification is rendered as text children only (FR-055).
- **Hook points (VERIFY-6 result, T009)**:
  - Dashboard not-found and permission error: `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` (around lines 147-155) renders `DashboardPageError` when there is a `loadError` and no dashboard. `public/app/features/dashboard/containers/DashboardPageError.tsx` splits on status: 404 renders `EntityNotFound`; any other status (including 403) renders the `Alert` with `data-testid="dashboard-page-error"`. Hook the request action in `DashboardPageError` for both branches, and only when the status is 403 or 404 and the feature toggle is on.
  - Folder Permissions tab: `public/app/features/browse-dashboards/components/FolderActionsButton.tsx` opens `showPermissionsDrawer` with `FolderPermissions` from `public/app/features/provisioning/components/Folders/FolderPermissions.tsx`. The gate is `canViewPermissions` from `public/app/features/browse-dashboards/permissions.ts`.
  - Team page: `public/app/features/teams/TeamPages.tsx` (around lines 66-70) falls back to the Settings page when the user lacks `ActionTeamsPermissionsRead`. The Permissions page is `public/app/features/teams/TeamPermissions.tsx`, which uses the shared `public/app/core/components/AccessControl/Permissions.tsx`.
  - Data source: `public/app/features/datasources/components/EditDataSource.tsx` (line 235) shows `DataSourceMissingRightsMessage` when the user lacks write rights. The Permissions tab link is in `public/app/features/datasources/state/navModel.ts` (lines 79-84), gated by `DataSourcesPermissionsRead` and the `dspermissions.enforcement` feature. The component that renders the data source Permissions page was not located in this pass. Decision: reuse `AccessControl/Permissions.tsx` as the shared policy tab, and confirm the mount point in the US6 task before wiring.
- **E2E location (VERIFY-8 result, T010)**: Root `playwright.config.ts` sets `testDirRoot = 'e2e-playwright'`. Suites are directories `e2e-playwright/<name>-suite` each registered as a project (for example `dashboards-suite` around line 145 and `alerting-suite` around line 157). Decision: put the three journeys in `e2e-playwright/access-requests-suite/` and register a project the same way.
- **Testing**: Jest + RTL per `frontend-testing-strategy`. Playwright for the three journeys (request, approve by email link, expiry) in the location above. Selectors added via `add-e2e-selectors` when components are built.

## R-13: Data retention and lapse (Assumptions: 7-day lapse)

- **Decision**: The sweep cancels pending requests older than 7 days and notifies the requester. Decided requests are kept for the audit trail; retention beyond that is out of scope.

## Open items summary

| ID | Item | Blocks | Owner action |
|---|---|---|---|
| VERIFY-1 | Resource-permission row identity to distinguish same-level separate grants (R-2) | US3 scenario 3 | Resolved (T004): neither row id nor `updated` changes on a same-level write. Decision: removal on expiry. Known gap; product decision or store change needed |
| VERIFY-2 | Webhook contact-point click delivery vs. Slack app Request URL (R-7) | FR-039 scope for webhook mode | Resolved (T005): keep FR-039, document the Request URL. Open risk: no signing-secret field in `SlackIntegration` |
| VERIFY-3 | Egress restriction mechanism for on-call calls (R-8) | FR-031 | Resolved (T006): `DataSourceRequestURLValidator` via the shared httpclient provider (no-op in OSS) |
| VERIFY-4 | Dualwrite and zanzana mirroring of permission writes (R-6) | Grant correctness | Resolved (T007): reconciler-based, grants use `SetUserPermission` |
| VERIFY-5 | Secure-settings accessor for contact points (R-7) | FR-030 | Resolved (T008): `ContactPointService` `Decrypt` (OrgAdmin only), behind a narrow interface, no cycle |
| VERIFY-6 | Frontend not-found hook points and Permissions tab components (R-12) | US1 and US6 | Resolved (T009): hook points listed in R-12; data source Permissions mount point still to confirm in US6 |
| VERIFY-7 | Feature-toggle owner (stage constant confirmed) (R-11) | Toggle generation | Resolved (T001): `identityAccessTeam`; pending product owner confirmation |
| VERIFY-8 | Playwright spec location and config (R-12) | E2E task placement | Resolved (T010): `e2e-playwright/access-requests-suite/` as a project |
| T011 items | Folder ancestry (R-5), IRM in OSS (R-8), in-app store and mail (R-9), org settings store (R-11) | Phase 2 | Resolved: `folder.Service.GetParents` under a service identity; IRM omitted in v1; no in-app store, email templates in `public/emails/`; dedicated org settings table (deviates from org preferences) |

None of these changes the architecture. Each changes an implementation detail, or requires a documented product trade-off (VERIFY-2). The checks above were run in T004 to T011; the rows show each result and the remaining product or operator decisions.
