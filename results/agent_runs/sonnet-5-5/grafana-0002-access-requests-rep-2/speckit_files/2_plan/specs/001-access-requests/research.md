# Research: Access Requests & Just-in-Time Access

No `NEEDS CLARIFICATION` items remain in the Technical Context. Decisions below were made without human input.

## R1. Service shape: classic service vs. app-platform app
- **Decision**: Classic service in `pkg/services/accessrequests` with sqlstore tables and `/api/access-requests` HTTP routes.
- **Rationale**: Apply/revert must be transactional with SQL-backed org, team and permission data and needs compare-and-set state transitions. The existing grant APIs (resource permissions, team and org membership services) are service-level.
- **Alternatives**: A k8s-style app under `apps/` (more boilerplate, and decisions with CAS semantics and cross-service writes fit poorly); extending unified storage (out of scope and has compatibility constraints).

## R2. Applying and reverting grants
- **Decision**: Use existing services: resource permission service `SetUserPermission`/removal for resources, team service for membership, org service `UpdateOrgUser` for role. The grant row stores undo data (`createdPermission`, `addedMember`, `addedToOrg`, `previousRole`, `roleSetTo`). Revert removes only what is recorded, and restores role only if the current role equals `roleSetTo`.
- **Rationale**: FR-018 to FR-020 require ordinary access and precise reversion. Pre-existing equal or greater access is detected before apply, which records a no-op grant.
- **Alternatives**: Custom ephemeral permission layer in the evaluator (a new auth path, riskier and not "ordinary access"); snapshot-and-restore of all permissions (would clobber access given separately).

## R3. Reliable expiry
- **Decision**: A background service (sweep default 30s, configurable, bound well under the 2 min limit) takes a `serverlock` lock per sweep, selects grants where `ends_at <= now` and state `active`, and transitions via CAS (`active→reverting→ended`). Failures stay retryable with a backoff and increment a failure metric and log. Reminders at T-15 min use a `reminder_sent_at` column. Missing targets are treated as already reverted.
- **Rationale**: Survives restarts and HA since state lives in the DB. The sweeper runs even if the toggle is turned off.
- **Alternatives**: In-memory timers (lost on restart); DB-only expiry checked at auth time (would need to alter the auth path).

## R4. Authorization model
- **Decision**: New RBAC actions `access.requests:read`, `access.requests:decide`, `access.requests.policies:read/write`, granted via fixed roles to Admin (FR-041). Per-request visibility and decide rights are computed from resolved approvers, not scopes. Org-admin authority is a check of the org-admin role/permission, not a scope. Role elevation approval requires org-admin authority (FR-011).
- **Rationale**: Keeps the existing permission model and role handling, as the spec requires.
- **Alternatives**: Dedicated resource-permissions for each request (heavy, and approvers are dynamic).

## R5. Existence-hiding request page
- **Decision**: One endpoint `GET /api/access-requests/preview?kind&uid&orgId` returns the same response shape and timing class for missing targets and unseen existing ones (a generic "not available" with no body difference). Details are returned only to approvers and org admins. The frontend renders the request page from the not-found and forbidden handlers of dashboards, folders and data sources.
- **Rationale**: FR-002, FR-044, SC-008.
- **Alternatives**: Separate "exists" probe (leaks existence).

## R6. Slack integration
- **Decision**: Reuse contact point config. Add optional `signingSecret` (secure field) to the Slack integration schema. An unauthenticated-by-session endpoint `POST /api/access-requests/slack/actions` verifies `X-Slack-Signature` (v0 HMAC-SHA256, 5-min timestamp window, constant-time compare) against the secret of the contact point named in the message value. It then matches the clicker by normalized email (from the payload, else `users.info` with the bot token) to a resolved approver, and decides with channel `slack`. Contact points without a secret get a link-only message.
- **Rationale**: FR-028 to FR-030, SC-007.
- **Alternatives**: Match on request UID and channel ID only (forgeable); one global signing secret (does not fit per-contact-point config).

## R7. Four eyes and concurrency
- **Decision**: The decisions table has a unique `(request_uid, approver_user_id)`. The requester is excluded at resolution and re-checked at decide time. A single-approval decision is a CAS on the request `state=pending`. Two-approval policies count distinct approvers within a transaction, and any deny transitions immediately.
- **Rationale**: FR-013, FR-014, FR-017.

## R8. On-call sources
- **Decision**: An `oncall.Source` interface returning normalized on-call emails with `Irm`, `PagerDuty`, `Opsgenie` (US/EU hosts) and `Custom` (HTTP GET, JSONPath selecting emails). A per-policy TTL cache (default 30s). Timeout 5s, response cap 1 MiB. HTTP clients are built from the instance's restricted outbound client, and custom URLs are validated at save, test and call time (DNS-resolved IP checks against private, loopback, link-local and metadata ranges; redirects re-validated). Secrets are encrypted with the secrets service and never returned. Errors fall back to human approval and increment `access_requests_oncall_errors_total{source}`.
- **Rationale**: FR-031 to FR-036. Auto-approval is never applied to Admin elevation, or for kinds, levels or durations outside policy.
- **Alternatives**: Plain `http.Client` (SSRF risk).

## R9. Notifications
- **Decision**: In-app notification is the inbox ("waiting for me" and state filters) with a pending-count badge. No new notification subsystem is added. Email via `pkg/services/notifications` with new templates under `emails/templates`. Reminder and decision emails go to requester.
- **Rationale**: Avoids a new notification subsystem. The inbox is the in-app surface and a bell indicator uses the inbox count.
- **Alternatives**: New generic notification center (out of scope).

## R10. Policies and inheritance
- **Decision**: `access_request_policy` keyed by `(org_id, home_kind, home_uid)`; the folder lookup walks ancestors via the folder service, then the org default. Caps (instance max, ceiling 24h) are applied at save and again at request time. Policy changes affect pending requests at decide time (FR-017).

## R11. Configuration
- **Decision**: `[access_requests]` section: `enabled_cross_org`, `max_duration` (8h, ceiling 24h), `sweep_interval` (30s), `oncall_cache_ttl` (30s), `max_pending_per_user` (10). Org-level switches (feature on/off, role elevation on/off) are stored with the org default policy.

## R12. Observability
- **Decision**: Metrics `grafana_access_requests_total{kind,state}`, `..._decision_seconds{channel}`, `..._active_grants`, `..._oncall_errors_total{source}`, `..._revert_failures_total`. Structured logs and the audit log for each lifecycle event. The timeline is read from the `access_request_event` table.
