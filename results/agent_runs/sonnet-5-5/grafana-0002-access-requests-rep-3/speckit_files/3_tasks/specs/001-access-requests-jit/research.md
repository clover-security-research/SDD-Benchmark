# Research: Access Requests & Just-in-Time Access

Each entry is Decision / Rationale / Alternatives. There were no stakeholders, so these are the author's decisions.

## R1. Where the backend lives
- **Decision**: classic service `pkg/services/accessrequest` plus `pkg/api` handlers, with SQL tables created by `sqlstore` migrations.
- **Rationale**: the feature must apply and revert legacy resource permissions, team membership and org roles transactionally, and needs row-level locking for decisions. All of these are native to `sqlstore` and `resourcepermissions`.
- **Alternatives**: an App Platform app under `apps/` (rejected: unified-storage objects have no row locks, and dual-write with legacy ACLs is a compatibility burden); an enterprise-only service (rejected: the spec is for all editions, with audit logging as a hook).

## R2. Applying and reverting grants
- **Decision**: apply with `resourcepermissions.Service` (`SetUserPermission` for dashboards, folders and data sources), the team service for membership, and the org service for basic role and membership. The grant row records exactly what was changed: permission ID or previous permission, team membership created (yes/no), org membership created (yes/no), previous basic role and the role it set.
- **Rationale**: ordinary access (FR-029), and the same cache invalidation hooks that already exist. Recording "what we changed" makes revert exact (FR-030).
- **Revert rules**: a permission is removed only if the current value still equals what the grant set; if it was higher than before, restore it; if the row is gone, treat as done. A role is restored only if the current role still equals the elevated role the grant set (otherwise an admin changed it deliberately, so leave it). Overlapping grants are reference-counted: revert acts only when no other active grant for the same user and target needs it, and a "previous role" is taken from the earliest active elevation's baseline, never from an already elevated role (FR-031).
- **Alternatives**: a synthetic role or a separate "grant" permission source evaluated at check time (rejected: it diverges from "ordinary access" and from fixed-role evaluation).

## R3. Authority excludes grant-derived access (FR-016)
- **Decision**: the grant rows store the permission IDs/principal they created. Authority checks for approving, revoking and editing policies evaluate standing access by subtracting active-grant-derived permissions: Admin on a home counts only if there is no active grant for that user on that home covering it (checked in `decision.go` and `permissions.go` through a `StandingAdmin(user, home)` helper that queries standing permissions and excludes grant-owned ones). Org-admin status counts as standing unless an active role elevation to Admin exists, which can never exist by auto-approval (FR-019) and is approved by an org admin.
- **Rationale**: the helper keeps the rule in one place instead of changing RBAC evaluation.
- **Alternatives**: tag permissions in the `permission` table with an origin column (rejected: schema change to a core table, large blast radius).

## R4. Approver resolution and the home
- **Decision**: home is derived server-side from the target: dashboard to its folder (top level to org), folder to itself, data source to itself, team to itself, role elevation to the stated dashboard's folder or the org. Policy lookup walks the folder ancestor chain (folder service) to the first policy, then the org default. With no policy, approvers are the users with standing Admin on the home, then the remaining ones, then org admins other than the requester. The requester is always removed, de-duplicated by user ID across direct and team membership, and authority is re-resolved at decision time.
- **Role elevation (FR-017 to FR-019)**: Admin always needs an org admin. Editor needs an org admin unless the org setting `delegate_editor_elevation` is on.
- **Programmatic home (FR-015)**: the API accepts `homeUid`/`homeKind`, but the server recomputes the home and rejects a mismatch with 400.

## R5. Concurrency of decisions
- **Decision**: one transaction per decision. It does `SELECT ... FOR UPDATE` where the dialect supports it and otherwise a conditional `UPDATE ... WHERE state='pending' AND version=?`, with a unique `(request_id, approver_user_id)` index on decisions and a unique `request_id` index on grants. A losing writer gets 409 "already decided".
- **Rationale**: SQLite does not support `FOR UPDATE`; optimistic version compare-and-set works on all three databases.

## R6. Sweeper and verified revert
- **Decision**: `registry.BackgroundService` ticking every `sweep_interval` (default 60 s), run under `serverlock` so only one instance sweeps. Per tick: end due grants (state `ending`, revert, verify by re-reading, then `ended`), retry failed reverts with backoff, send reminders at `ends_at − 15 min` once (`reminder_sent_at`), and expire pending requests older than 24 h. Failures increment a metric and log an error and keep the grant active-in-effect and `revert_failed`. An additional lazy check occurs on request page reads.
- **Alternatives**: the existing `cleanup` service (rejected: daily cadence); per-grant timers (rejected: lost on restart).

## R7. Notifications
- **Decision**: email through `notifications.Service` with new templates under `public/emails/`, with the request link only and no decision in the link (FR-020). In-app notification: a table of notifications per user, read by the inbox badge, since there is no existing in-app notification channel to reuse. All user text is HTML-escaped in templates, and sent to Slack as `plain_text` objects with `@`-mentions neutralised (FR-004).

## R8. Rate limiting
- **Decision**: per-user token bucket in memory (golang.org/x/time/rate), keyed by user ID, with settings for create and preview. Per-instance only, which is acceptable for abuse protection; the DB unique constraint on a pending request covers duplicates.

## R9. Slack
- **Decision**: reuse the policy's contact point (ngalert receiver service) for posting. Buttons are only added when the receiver has a signing secret. Interactivity is received at `POST /api/access-requests/slack/interactions`, unauthenticated by session, and authenticated only by HMAC-SHA256 signature verification (`v0` scheme) and a timestamp window of 5 minutes, with replay protection (a seen-nonce cache of signature plus timestamp). Slack users map to Grafana users by verified email: the email in the payload, otherwise `users.info` with the receiver token. The action must map to exactly one user who is a resolved approver and is not the requester (FR-026 to FR-027).
- **Dependency**: the Slack integration schema (and a new optional `signingSecret` field) lives in the external `github.com/grafana/alerting` module. The plan assumes an upstream change plus a version bump. Until that lands, no contact point has a secret, so messages carry a link only. This degrades safely, as the spec requires.
- **Contact point permissions (FR-040)**: the policy editor lists only receivers the editor can use (receiver `alert.notifications.receivers:read` or equivalent test/use action).

## R10. On-call sources
- **Decision**: `onCall.Source` interface with `IsOnCall(ctx, email) (bool, error)`. Implementations: Grafana IRM (current on-call API), PagerDuty (`/oncalls`), Opsgenie (US `api.opsgenie.com`, EU `api.eu.opsgenie.com`) and custom HTTP(S) with a JSON path. A 3 s timeout, a per-policy cache with TTL `oncall_cache_ttl` (default 30 s), and any error is treated as "not on call" and counted (FR-046).
- **Identity (FR-045)**: match only on a verified email. Auto-approval requires that `user.email_verified` (or the equivalent signal from the auth provider) is true and that the email isn't self-editable on this instance (for example the profile edit is disabled, or the email came from the auth provider). If neither is guaranteed, auto-approval is unavailable. See contracts/oncall-source.md.
- **Secrets**: API keys and header values encrypted with `secrets.Service`, write-only over the API.

## R11. SSRF protection (FR-047)
- **Decision**: a dedicated HTTP client for custom sources that resolves the host, rejects loopback, private, link-local, ULA and metadata (169.254.169.254) addresses, re-validates the IP at dial time (a `net.Dialer.Control` hook) so DNS rebinding cannot bypass it, refuses redirects to non-public addresses, caps response size to 1 MiB, and is bypassed only with `[access_requests] oncall_allow_private_addresses = true`. *Test source* uses the same client and returns only status and the body (truncated).

## R12. Feature toggle and settings
- **Decision**: toggle `accessRequests`, stage experimental then public preview, owner IAM squad, `Generate{Frontend:true}` via the registry. Settings in `[access_requests]`: `enabled` (default false), `max_duration` (8h, cap 24h), `sweep_interval` (60s), `allow_cross_org` (false), `oncall_cache_ttl` (30s), `oncall_allow_private_addresses` (false). Org-level switches (feature off, role elevation off, default policy, delegate Editor elevation) are stored in `access_request_org_settings`. Detailed in contracts/settings-and-toggles.md.

## R13. Permissions (FR-053)
- **Decision**: actions `access.requests:read`, `access.requests:decide`, `access.policies:write` with scopes `folders:uid:*`, `teams:id:*`, `datasources:uid:*`, plus org scope for the org home. They are registered through the access control service as fixed roles held by the matching Admin levels (`fixed:folders:admin`, `fixed:teams:admin`, `fixed:datasources:admin` additions) and by org admin. Every handler calls `accesscontrol.Middleware` or an in-service check. Decision-time authority is checked per request (R3/R4).

## R14. Cross-org, user lifecycle and audit
- **Cross-org (FR-049)**: the link carries `orgId`. If `allow_cross_org` is off the API responds as not-found. On approval the user is added to the org with role `None` (recorded in the grant) and removed at the end if the grant created it and the user holds no other grant or manual change since.
- **User lifecycle (FR-037)**: subscribe to the user deactivate/delete and org member removal paths through the existing event bus or service hooks, and end the grants synchronously, with the sweeper as a safety net.
- **Audit (FR-052)**: structured logger entries for every event with actor and channel. Where an auditing service is present, emit an event through the existing auditing interface (an enterprise hook); OSS logs only.
- **Metrics (FR-051)**: `grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds{channel}`, `grafana_access_grants_active`, `grafana_access_oncall_lookup_errors_total{source}`, `grafana_access_grant_revert_failures_total`. Registered once through the shared registerer and with no unbounded labels.

## R15. Frontend integration
- **Decision**: when a dashboard, folder or data source load returns 403/404, call `POST /api/access-requests/preview`. If it returns a card, show `RequestAccessPage` in place of the error. If the preview returns not-found, show today's behaviour (FR-002, US1 scenario 6). *Request elevation* is a dashboard menu item. The *Approval policy* tab is added beside *Permissions* on folder, team and data source settings. The inbox route is `/access-requests`. All strings go through i18n (`make i18n-extract`), and the justification renders as plain text.
