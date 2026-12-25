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
- **Known gap (VERIFY, blocks US3 scenario 3 with equal levels)**: The permission store holds one level per user per resource. A separate admin grant at the *same* level during the window cannot be told apart from the grant's own row by level alone. Mitigation to verify: compare the row's primary key or `updated` timestamp against the value recorded at apply time. If the row was rewritten, keep it. The VERIFY task reads the `resource_permission` table schema and its update path in `resourcepermissions/store.go`.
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
- **Subfolder inheritance (FR-032)**: walk the folder ancestry; first explicit policy wins. VERIFY: the folder ancestry lookup API used by the folder service (`pkg/services/folder`) and its cost for deep trees.

## R-6: Unified storage and dual-write (AGENTS.md compatibility)

- **Decision**: v1 does not change `pkg/storage/unified/`. Folder, dashboard and data source permission reads and writes keep using the existing `resourcepermissions` path.
- **Open point (VERIFY)**: `pkg/services/accesscontrol/dualwrite` and the zanzana/shadow paths may mirror permission writes. The grant apply and revert must go through the same service method the Permissions tab uses, so the mirrored state stays consistent. If grants bypass that path, the change must be reviewed against the compatibility rules in `pkg/storage/unified/AGENTS.md`.

## R-7: Slack integration (FR-039..043, US4, SC-007, SC-008)

- **Decision**: Reuse existing alerting contact points. Two posting modes: bot token (`chat.postMessage` and `chat.update`, using the bot token from the contact point) and incoming webhook (post with `blocks`; updates use the `response_url` from the click payload). The interactions endpoint verifies `X-Slack-Signature` and `X-Slack-Request-Timestamp` (reject if older than 5 minutes) when the contact point has a signing secret. Without one, a click is accepted only if the request ID and channel match the posted message and the Slack user maps to a resolved approver (FR-041).
- **Identity mapping (FR-042)**: Use the email in the click payload if present; otherwise call `users.info` with the bot token. Match case-insensitively to a Grafana user email.
- **Known gap (VERIFY)**: Button clicks from an incoming webhook arrive at the **Slack app's** Interactivity Request URL, not at Grafana by default. The operator's Slack app must point its Request URL at the Grafana endpoint. Document this in the admin UI and in the contract. Confirm whether webhook-only contact points can deliver clicks at all, or whether the feature must mark them as "message only, decide in Grafana or email". This is the most significant open product-facing risk for FR-039.
- **Secret handling (FR-030)**: Bot tokens and signing secrets are read from the existing secure settings of the contact point and never returned. VERIFY: the accessor the alerting package uses for receiver secure settings and that it can be called from `accessrequest` without an import cycle.
- **Alternatives considered**: New Slack contact-point type: rejected, the spec requires reuse (FR-039, SC-008).

## R-8: On-call sources and outbound calls (FR-026..031, US5)

- **Decision**: `OnCallSource` interface with `IsOnCall(ctx, requesterEmail) (bool, error)` plus `Test(ctx)` for admins. Implementations: Grafana IRM schedules (reads on-call users through the IRM service's internal interface, VERIFY availability in OSS vs Cloud), PagerDuty and Opsgenie REST APIs, and a custom endpoint whose response is parsed for an email list at a configured JSON path. Results are cached per policy for 30 seconds in memory. Error or unexpected shape → "not on call", recorded as an error, never auto-approved (FR-027).
- **Outbound safety (FR-031)**: Use Grafana's shared HTTP client, with a 5-second timeout and a fixed response-size limit (`io.LimitReader`). VERIFY: the egress restriction that other admin-configured server-side calls use (the data source proxy or alerting webhook allowlist). A search for `ssrf` and `allowedHosts` in `pkg/` found no match in this step, so the exact mechanism still has to be identified before implementation.
- **Test endpoint (FR-029)**: Returns status and body to the policy or org admin only. Stored secrets are write-only.
- **Alternatives considered**: Calling PagerDuty and Opsgenie through a generic plugin: rejected, adds a plugin dependency the spec does not name.

## R-9: Notifications (FR-036..038)

- **Decision**: In-app notifications and email through existing channels. Each new request, decision and reminder is sent when it happens; no digest (FR-038). The email link opens the request page; the decision is made after sign-in (Assumptions).
- **VERIFY**: The in-app notification store used by the server (not only the frontend) and the mail template mechanism in `pkg/services/notifications`.

## R-10: Audit and observability (FR-051..053)

- **Decision**: Every event is written to the request timeline table and the server log (logger name `accessrequest`, structured fields without user input in log keys). Enterprise audit log writes go through an OSS no-op interface, with the Enterprise implementation provided behind the `enterprise` build tag, following the existing build-tag pattern (`AGENTS.md`, Build tags).
- **Metrics** (names to be confirmed against `contribute/backend/instrumentation.md`):
  - `grafana_access_requests_requests_total{kind,outcome}`
  - `grafana_access_requests_decision_seconds{channel}` (histogram)
  - `grafana_access_requests_active_grants` (gauge)
  - `grafana_access_requests_oncall_lookups_total{source,result}` (counter; `result` = `on_call`, `not_on_call`, `error`)
- **Rule**: No user, item or request identifiers as labels (cardinality). Register once in the constructor; no re-registration in tests (see the duplicate registration section of the instrumentation guide).

## R-11: Feature toggle and rollout (FR-049, FR-050)

- **Decision**: Toggle `accessRequests` in `registry.go`, `Stage: FeatureStagePublicPreview` (constant confirmed in `pkg/services/featuremgmt/models.go`), `Expression: "false"`, `Generate` for legacy Go and frontend. Owner must be set to the owning squad (to confirm with the product owner). Org-level disable and elevation toggle are stored in org preferences or a settings table (VERIFY which store the org admin settings page uses).
- **Off-state**: With the toggle off, routes are not registered and the frontend shows the existing not-found and permission errors unchanged (FR-049).

## R-12: Frontend approach

- **Decision**: RTK Query slice in `public/app/features/access-requests/api/` for all endpoints. Request page is a single component driven by the item summary from the API (SC-010), not by the client-side dashboard model, so it works without access to the item. Policy tab component is shared by folder, team and data source pages. Sanitising: justification is rendered as text children only (FR-055).
- **Hook points (VERIFY)**: The exact not-found and permission-error branches in `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` and the folder and data source pages. These are the places where "Dashboard not found" or a permission error is currently rendered.
- **Testing**: Jest + RTL per `frontend-testing-strategy`. Playwright for the three journeys (request, approve by email link, expiry); location to confirm (VERIFY-8). Selectors added via `add-e2e-selectors` when components are built.

## R-13: Data retention and lapse (Assumptions: 7-day lapse)

- **Decision**: The sweep cancels pending requests older than 7 days and notifies the requester. Decided requests are kept for the audit trail; retention beyond that is out of scope.

## Open items summary

| ID | Item | Blocks | Owner action |
|---|---|---|---|
| VERIFY-1 | Resource-permission row identity to distinguish same-level separate grants (R-2) | US3 scenario 3 | Read `resourcepermissions/store.go` and schema |
| VERIFY-2 | Webhook contact-point click delivery vs. Slack app Request URL (R-7) | FR-039 scope for webhook mode | Product decision if not feasible; document |
| VERIFY-3 | Egress restriction mechanism for on-call calls (R-8) | FR-031 | Find shared outbound policy |
| VERIFY-4 | Dualwrite and zanzana mirroring of permission writes (R-6) | Grant correctness | Read `accesscontrol/dualwrite` |
| VERIFY-5 | Secure-settings accessor for contact points (R-7) | FR-030 | Read ngalert notifier secure settings |
| VERIFY-6 | Frontend not-found hook points and Permissions tab components (R-12) | US1 and US6 | Read dashboard-scene and browse-dashboards code |
| VERIFY-7 | Feature-toggle owner (stage constant confirmed) (R-11) | Toggle generation | Confirm owner with product owner |
| VERIFY-8 | Playwright spec location and config (R-12; no `e2e/` or `public/e2e/` directory at repo root) | E2E task placement | Read the Playwright config referenced by `pnpm e2e:playwright` |

None of these changes the architecture. Each changes an implementation detail, or requires a documented product trade-off (VERIFY-2). The implementation tasks must start with these checks.
