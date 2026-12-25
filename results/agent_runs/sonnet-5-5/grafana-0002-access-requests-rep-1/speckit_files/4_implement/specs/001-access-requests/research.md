# Phase 0 Research: Access Requests & Just-in-Time Access

No `NEEDS CLARIFICATION` markers remain. Open points were resolved as below, since nobody was available to answer.

## R-0 Governing rules
- **Decision**: The constitution file is an unfilled template. Treat `AGENTS.md` and `contribute/backend/*` as the project rules and record "no ratified gates".
- **Rationale**: Inventing principles would be unfounded. The repo rules are explicit and checkable.
- **Alternatives**: Run `/speckit-constitution` first. Rejected as out of scope for this step.

## R-1 Where the backend lives
- **Decision**: New `pkg/services/accessrequest/` using SQL tables and Wire DI.
- **Rationale**: Grants must call legacy services (`resourcepermissions`, team, org membership), and the 4-eyes and decision rules need transactional guarantees with SQL. This is the established pattern for `pkg/services/*`.
- **Alternatives**: An App SDK app under `apps/` with unified storage. Rejected: it would need a cross-API bridge for every grant and revert, plus unified-storage compatibility rules (`pkg/storage/unified/AGENTS.md`), for no benefit in v1.

## R-2 How grants are applied (FR-014/015/016)
- **Decision**: Reuse `resourcepermissions.Service` (`SetUserPermission` on folders, dashboards and data sources), the team service for membership, and the org service for basic role and org membership. Each grant stores a *revert record*: previous permission or role, whether a membership already existed, and whether the org membership was added by the grant. Revert is conditional: remove the managed permission only if it is still the one the grant set, restore the role only if it is still the granted one, and drop org membership only if no other access remains in that org.
- **Rationale**: Ordinary access means every existing authorization path works unchanged. The conditional revert satisfies "exactly what it applied". The decision authorizes the change through a background/service identity, so the approver's own rights are not used (but FR-009 scope is checked before approval).
- **Alternatives**: A custom authorization overlay checked at request time. Rejected: it must patch every access check and would miss search, alerting and plugins.
- **Cache**: Call the access-control cache invalidation (`permissioncache`/`acimpl` clear-user-permissions) after apply and revert. Also check `ends_at` at read time so an overdue grant never extends access (spec US5-5).

## R-3 Approver resolution and four-eyes (FR-007/008/009/011/013)
- **Decision**: Resolve approvers at creation (to show and notify them) and *re-evaluate eligibility at decision time*. Eligibility is "holds Admin on the home (or is a listed approver or team member), or is an org admin", and is never the requester. The scope check (FR-009) requires authority over the home. A unique `(request_id, decider_user_id)` constraint plus a transactional state update gives "same approver can't count twice" and first-decision-wins (conditional update on `state='pending'` and the approval count).
- **Rationale**: Doing this in the service layer makes it channel-independent (web, email link, Slack, on-call). Every channel calls the same `Decide()`.
- **Fallbacks**: Empty or deleted approver list → home admins → org admins other than the requester. If none remain, the request stays pending flagged `no_eligible_approver`.
- **Alternatives**: Check only at creation. Rejected by FR-013.

## R-4 Policy inheritance
- **Decision**: Walk the folder ancestry using the folder service (nearest ancestor with a policy), else the org default policy. Data source and team policies are looked up directly. Requests snapshot the policy values in force at creation (spec US7-1).
- **Alternatives**: Copy policies down to children. Rejected: stale on re-parenting.

## R-5 Role elevation (FR-005, US4-3/4)
- **Decision**: Home is the org. Approvers are org admins or the org default policy's approvers. The viewed dashboard's folder is stored as `context_folder_uid` and its admins are informed only (no decision rights). On-call auto-approval: never for Admin. For Editor, only if the *org default* policy has an on-call source listing the requester.
- **Rationale**: An org-wide role exceeds folder-owner authority.

## R-6 Slack integration (FR-030–032)
- **Decision**: Read the Slack contact point through the existing alerting receiver provisioning service, supporting bot-token and incoming-webhook types. Add an optional `signingSecret` setting (stored in secure settings) to the Slack integration schema. Post one message with Approve/Deny buttons only if a signing secret exists. Otherwise post a link-only message. Add a public (no session) `POST /api/access-requests/slack/actions` endpoint that identifies the contact point from the signed payload's `action_id`/`value`, and verifies HMAC-SHA256 `v0` with a 5-minute timestamp window, constant-time compare. Replay is blocked by recording the decision idempotently (request state check). The Slack user is matched by verified email from the payload, or `users.info` via the bot token. Zero or multiple matches, a non-approver or the requester → no decision plus an ephemeral explanation. After a decision, update the message with `chat.update` or `response_url`.
- **Rationale**: Request ID and channel are not secrets (spec).
- **Alternatives**: Trust the Slack payload without a signature. Rejected for security. A separate Slack app per instance. Rejected: reuses existing contact points (FR-032).
- **Dependency note**: Contact point schema lives in the `grafana/alerting` module. If the signing-secret field is not yet in the vendored version, implement it in the ngalert receiver settings layer and in a follow-up bump. The tasks step must verify this first.

## R-7 On-call sources (FR-022–025)
- **Decision**: An `oncall.Source` interface with implementations for Grafana IRM (via the plugin API), PagerDuty (`/oncalls`), Opsgenie (US/EU hosts) and a custom endpoint (a JSON-path selecting emails). A shared HTTP client with a 3s timeout, a 64KB response limit, and a dialer `Control` hook that rejects loopback, link-local, private and metadata IPs after DNS resolution (and on redirects) unless the operator allowlists the destination. Cache per policy with the configured TTL (default 30s, never longer). Case-insensitive email match on the verified email. Every error, timeout or ambiguity results in "not on call" (fail closed), with a counter and a log entry.
- **Alternatives**: Check the hostname string only. Rejected: DNS rebinding. Existing `pkg/util/proxyutil` or `ssrf` helpers should be reused if present (check at task time).

## R-8 Sweeper and multi-instance safety (FR-017–021, US5)
- **Decision**: A background service, registered in the background-services registry, that ticks at the configured interval (default 60s). Per tick it takes a `serverlock` for the batch, then claims rows with an atomic conditional state transition (`active → reverting`) so concurrent sweepers cannot double-revert. It handles: expiry, pending lifetime (→ cancelled), 15-minute reminders for grants of at least 30 minutes (marked by a `reminder_sent_at` column), and retries for failed reverts (`revert_attempts`, surfaced to org admins and in metrics). Startup runs the same query, so overdue grants revert after downtime.
- **Rationale**: Matches the existing `serverlock` and cleanup patterns. Tests use `synctest`.

## R-9 Extension (FR-019)
- **Decision**: An extension is a new request with `extends_grant_id`. On approval, update the existing grant's `ends_at = now + duration` (capped by the policy max measured from approval time) and do not create a second grant. Deny leaves it unchanged. The Extend action is only offered while the grant is active.

## R-10 Preview privacy (FR-033/034)
- **Decision**: Two response shapes. `GET /preview` returns the minimal set (kind, title, folder path, owner display names, approver/destination names) for any signed-in user, and returns an identical "not available" response for non-existent IDs and cross-org IDs when disabled. The request detail adds the captured resource summary only for approvers and org admins (a role-checked serializer). Data source passwords and secrets are never read.
- **Anti-enumeration**: The same status code and body for unknown and forbidden-cross-org, with no timing branch that is cheap to observe.

## R-11 Settings, toggle, permissions, audit, metrics
- **Toggle**: `accessRequests` in `registry.go` (stage: experimental → preview). Run `make gen-feature-toggles`. The instance setting `[access_requests] enabled` is also required (off by default).
- **Settings**: `[access_requests]` with `enabled`, `max_duration` (8h, ≤24h ceiling enforced in code), `sweep_interval` (60s), `allow_cross_org` , `oncall_cache_ttl` (30s), `oncall_allowed_hosts`, `pending_lifetime` (24h), `max_pending_per_user` (20).
- **Org settings** (off for org, disable role elevation, default policy): stored in `access_policy` rows with `scope_type='org'`, plus an `org_setting` row (or a column on the org default policy). See data-model.
- **Permissions**: `accessrequests:read`, `accessrequests:decide`, `accessrequests.policies:write` with scopes on folders/teams/datasources/org; added to fixed roles for Admin (and org admins) through the existing role registration.
- **Audit/Logs**: structured logs for every create/decide/apply/revert/policy change, mirrored to the auditing hook if available. Never log secrets.
- **Metrics** (Prometheus, low-cardinality): `grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds{channel}`, `grafana_access_grants_active`, `grafana_access_oncall_errors_total{source}`, `grafana_access_grant_revert_failures_total`.

## R-12 Testing approach
- Go unit tests with fakes for each state-machine and eligibility rule (4-eyes, two approvals, race, redundant, home mismatch). `TestIntegration*` for the store and the apply/revert round-trip on real SQL. `synctest` for the sweeper, the TTL cache and pending-lifetime. A table-driven SSRF test. Slack signature tests (valid, tampered, stale, missing secret). Frontend RTL tests per `frontend-testing-strategy`. One Playwright flow.

## R-13 404/403 interception (FR-002)
- **Decision**: Frontend-led. When dashboard/folder/datasource loading returns 403/404 and the feature is enabled, route to `/access-request/:kind/:uid`. The backend preview endpoint decides what to show and returns the same neutral response for non-existent IDs (R-10). The existing behavior is unchanged when the toggle is off.
- **Alternatives**: Change the server's 404 responses. Rejected: it would alter behavior for API clients.

## R-14 Cross-org (FR-004)
- **Decision**: The preview and create endpoints resolve the target by UID across orgs only when `allow_cross_org` is on. On approval, add the org membership with role `None` (marked `org_membership_added` in the revert record), then apply the permission. Revert removes the membership only if no other access remains in that org.

## Resolved at task time (T001)
- **Slack `signingSecret`**: The vendored `github.com/grafana/alerting` version in `go.mod` (`v0.0.0-20261113222548-56ba26dfa050`) has no `signingSecret` field in `receivers/slack` (v1 or legacy schemas). The schema lives in an external module and cannot be changed from this repository. Decision: the Slack notifier reads an optional `signingSecret` entry from the contact point's *secure settings* as returned by the receiver provisioning service. Until the schema gains the field, no signing secret is found, so the service posts link-only messages and `slack_signing_secret_missing` is reported. The interactive endpoint accepts only verified calls. A follow-up `grafana/alerting` bump will add the field to the schema. The reader is isolated in `notify/slack.go` so that bump needs no change elsewhere.
- **SSRF helper**: Neither `pkg/util/proxyutil` nor any other package offers an IP-range-rejecting dialer (only loopback checks in `pkg/infra/nats` and `pluginauth`). The on-call package implements its own guarded dialer (`oncall/client.go`) with a `net.Dialer.Control` hook.
