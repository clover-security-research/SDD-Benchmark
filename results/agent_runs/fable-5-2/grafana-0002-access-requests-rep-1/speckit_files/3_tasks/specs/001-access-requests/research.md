# Phase 0 Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every open point below was decided by the planner from the spec and from what exists in this repository; each is recorded as Decision / Rationale / Alternatives. Items marked **⚠ confirm** change or narrow observable behavior and should be looked at by Identity & Access before implementation starts.

Repository facts cited here were checked in this checkout (Go 1.27.4, Node 26.13, React 19, RTK 2.12).

---

## R1. Where the backend lives: legacy service vs. App SDK app

- **Decision**: A new legacy-style domain service at `pkg/services/accessrequest/` (interface + models in the package root, implementation in sub-packages), SQL storage through `pkg/infra/db` with migrations in `pkg/services/sqlstore/migrations/accessrequest/`, HTTP routes registered by the service under `/api/access-requests`, Wire providers in `pkg/server/wire.go`.
- **Rationale**: The feature is a transactional state machine (compare-and-set on request state, unique constraints for duplicates and decisions, a sweeper that must atomically claim overdue grants) and it orchestrates three legacy services that are still the write path for the things it changes: `resourcepermissions.Service.SetUserPermission`, `team.Service`, `org.Service`. `AGENTS.md` prescribes "business logic in `pkg/services/<domain>/`, database via `sqlstore`".
- **Alternatives considered**: An App SDK app under `apps/` (as `apps/iam`, `apps/folder`) — rejected for v1: unified storage has no multi-row transactions or conditional updates across kinds, and would bring the two-directional compatibility rules of `pkg/storage/unified/AGENTS.md` into a security-critical first version. The HTTP contract is kept resource-shaped so a later move is possible.

## R2. How grants are applied (FR-026, FR-027)

- **Decision**: Grants are applied by the access-request service itself, calling the existing service-layer writers with no caller identity:
  - dashboard / folder / data source → the corresponding `accesscontrol.*PermissionsService.SetUserPermission(ctx, orgID, user, resourceID, level)` (managed permission),
  - team → `team.Service` membership add (permission `Member`),
  - role elevation → `org.Service.UpdateOrgUser`,
  - cross-org → `org.Service.AddOrgUser` with `identity.RoleNone` first, then the resource permission.
  After every apply and revert it calls `accesscontrol.Service.ClearUserPermissionCache` for the affected user and org so the change is effective immediately.
- **Rationale**: These calls are not authorization-checked (authorization for them normally happens in HTTP middleware), which is exactly what FR-027 needs: the authority is the validated request, not the approver's own permissions. This makes the single internal function `grants.Apply(requestID)` a privileged operation, so it is unexported outside the service, takes only a request ID, re-loads and re-validates the request itself (R6), and writes exactly `request.target/level` — never values from an HTTP body.
- **Alternatives considered**: Calling the permission HTTP handlers as the approver — rejected: approvers named in a policy need not hold `*.permissions:write`, and it would let the approver's privileges, not the request, define what is written. A parallel "temporary permission" store consulted by the evaluator — rejected: FR-026 requires ordinary access.

## R3. Exact revert without clobbering separate changes (FR-028 – FR-030, SC-005)

- **Decision**: Compare-and-revert on a recorded *fingerprint*, inside one DB transaction per grant.
  - At apply time the grant records: `prior_level` (the user's *directly assigned managed* level on that resource, or none — inherited and role-derived access is never recorded or touched), `applied_level`, and an `applied_fingerprint` identifying the rows it wrote (managed-permission row IDs + `updated`; `team_member.id` + `updated`; `org_user.id` + `updated` + role).
  - If the user's existing direct level is already ≥ the requested level the request was refused earlier (FR-006), so a grant always raises.
  - At revert the current state is read under the same transaction. **Only if the current fingerprint equals `applied_fingerprint`** does the grant write: restore `max(prior_level, highest applied_level of other still-active grants on the same (org, user, target))`, or remove if that is none. If the fingerprint differs, somebody else wrote that tuple during the window: nothing is written, and the grant is closed with `end_reason = superseded`.
  - Overlapping grants on one tuple: a later grant inherits the earlier grant's `prior_level` as its own baseline (it does not record the earlier grant's temporary level as "prior"), and when it overwrites the rows it updates the earlier grant's `applied_fingerprint` to "covered by grant N". When either ends, the formula above yields the right level (acceptance scenario US3-9), and nothing temporary is ever restored as if it were permanent.
  - Team membership: `added_membership = false` when the user was already a member → revert is a no-op. Org role: `prior_org_role` restored only if the current role still equals the role the grant set and the `org_user` row is untouched. Cross-org: the added `org_user` row is removed only if (a) its fingerprint is unchanged, (b) the user holds no other managed permission, team membership or active grant in that org, and (c) it is not the user's last org (`org.Service.RemoveOrgUser` deletes users without any org — see `orgimpl/store.go`, `UserWasDeleted`).
- **Rationale**: Value comparison alone cannot tell "admin re-set the same level on purpose" from "untouched"; `SetUserPermission` rewrites the managed permission rows and `UpdateOrgUser` bumps `updated`, so row identity + timestamp detects any separate write. This implements "revert only what is still the grant's own".
- **Alternatives considered**: (1) Restore the stored prior value unconditionally (PRD FR-9) — rejected by the spec (departure 8). (2) Intercept every write path with hooks (`resourcepermissions.ResourceHooks`) to detach grants — more invasive, hooks do not exist for org-role writes; kept as a possible hardening. (3) Shadow "temporary role" objects — not ordinary access.
- **Risks to verify during implementation**: (a) when team membership writes are redirected to the Kubernetes-style API (`teamsMembershipRedirectEnabled` in `resourcepermissions/service.go`, `pkg/services/team/teamk8s`), the fingerprint must come from that source of truth (resource version) instead of the legacy row; (b) `UpdateOrgUser` refuses to demote the last org admin (`org.ErrLastOrgAdmin`) — the revert then stays "active, failing" and is surfaced by the failed-revert metric rather than forced.

## R4. Home resolution, policy lookup, client-supplied home (FR-015 – FR-017)

- **Decision**: `home.Resolve(orgID, kind, target)` is the only source of the home: dashboard → containing folder UID (dashboards in the root → the org home); folder → itself; data source → itself; team → itself; role elevation → the org. The effective policy for a folder home is the nearest policy walking `folder.Service.GetParents`, then the org default. The create API accepts an optional `home` and rejects the request with 400 if it differs from the resolved one — but only when the requester may see the target; otherwise a mismatching home is ignored and the uniform response is returned (R5). The home is re-resolved at every decision and at approval (target moved → new home's approvers).
- **Rationale**: FR-015; departure 2.
- **Alternatives considered**: Storing the home once at creation — rejected: the "target moves" edge case requires decision-time resolution.

## R5. No information disclosure, no existence oracle (FR-009 – FR-011, SC-006)

- **Decision**:
  1. A single `visibility.For(requester, target)` decides between two response shapes: **minimal** (kind + the reference the caller supplied, nothing else) and **detailed** (what the requester's existing permissions already let them read, plus approver display names if they can read the home).
  2. For a target the requester cannot read — whether it exists or not, in their org or another — `GET /preview` and `POST /` return byte-for-byte the same shape and status. A request row is always stored, with `resolved = false` when the target (or org) does not exist; unresolved requests are never routed or announced, are visible only to their requester, and are auto-cancelled after 7 days exactly like an unanswered real one. They are never resolved later, even if an object with that UID is created.
  3. Duplicate, rate-limit, pending-cap and cool-down checks run **before** target resolution and depend only on (requester, org, kind, reference, level), so they behave identically for real and non-existent targets.
  4. Routing and notification are done asynchronously after the response (in-process queue drained by the service, re-driven by the sweeper), so response time does not depend on existence or on the number of approvers. The create path performs the same store lookups in both cases.
  5. Defaults shown on the minimal page (default/maximum duration) come from the instance settings, not from the home's policy.
- **⚠ confirm — conflict between FR-006 and FR-010**: FR-006 says a request whose duration exceeds the home's maximum, or whose kind the home's policy does not allow, MUST be refused; refusing synchronously for an unseen target reveals that the target exists and has a policy. **Decision**: policy-specific refusals (with the "maximum is 4 h" message of US4-4/US4-6) are returned only to requesters who can already read the home. For other requesters the request is accepted with the uniform response; if the kind is not allowed it is stored unrouted (like an unresolved one); if the duration exceeds the home's maximum it is routed, shown to approvers as "exceeds the maximum for this home", and cannot be approved (FR-025) — approvers deny it. The instance maximum, which is public, is always enforced synchronously.
- **Rationale**: FR-010 and SC-006 are security requirements; FR-006's messages are a usability requirement that can be met wherever it leaks nothing.
- **Alternatives considered**: Silently clamping the duration to the policy maximum — rejected: the requester would be told a duration that is not what they get. Returning 404 for non-existent targets — rejected by FR-010.
- Request UIDs are 128-bit random values. Endpoints addressing a request return 404 (not 403) to anyone not entitled to view it (FR-013).

## R6. Approver eligibility and the single decision path (FR-017 – FR-025, SC-003, SC-007)

- **Decision**: Every decision, from every channel (HTTP, Slack, on-call), goes through one function `decisions.Decide(ctx, requestUID, actor, verdict, channel)` which, in one DB transaction:
  1. loads the request `FOR UPDATE`-equivalent via optimistic `version` compare-and-set; rejects if state ≠ pending;
  2. rejects if `actor.userID == request.requester_user_id` — unconditionally, before any permission is looked at, so no role, policy entry, team membership or temporary elevation can make a requester their own approver;
  3. rejects service accounts, disabled users and anonymous identities;
  4. re-resolves home and effective policy and checks eligibility **now**: actor is listed in the policy (directly or through a listed team) or — when the list is empty — holds `accessrequests:decide` on the home scope; or actor holds it org-wide (org admins). For role elevation only the org-home scope or membership of an org-admin-managed elevation rule's approver list counts — folder Admin never does (R7);
  5. inserts the decision (unique on request + actor, so one person cannot supply both approvals), evaluates the outcome (deny wins immediately; approvals counted among *distinct, currently eligible, non-requester* actors against the policy's current `required_approvals`);
  6. on approval re-validates per FR-025 (target exists, kind allowed, duration within current policy and instance maximum, requester active and still needing the access, feature enabled for instance and org); a request that fails is left pending with a visible reason rather than granted;
  7. flips the state and creates the grant row in the same transaction; the actual permission write (R2) follows immediately and is retried by the sweeper if it fails.
- **Fallback routing**: if the resolved approver set minus the requester is empty, org admins are used; if that is empty too the request is marked "cannot be approved" and the requester is told (edge case in spec).
- **Rationale**: One choke point makes SC-003 and SC-007 testable and prevents channel-specific bypasses.
- **Alternatives considered**: Checking eligibility in each HTTP handler / Slack handler — rejected (drift between channels). Snapshotting approvers at creation — rejected by FR-020.

## R7. Role elevation is governed by org admins only (FR-016, FR-019, FR-034)

- **Decision**: Elevation requests have the org as home. The originating dashboard is supplied by the client, validated server-side (the requester must be able to read it; otherwise it is dropped), and its folder chain selects at most one `elevation rule`. Elevation rules and the org default policy can only be written with `accessrequests.settings:write` (org Admin). The folder policy API has no fields for elevation; a folder policy's approvers, on-call source and `allowed_kinds` never apply to elevation. Requested role ∈ {Editor, Admin}; Grafana Admin (server admin) is not representable in the model. Auto-approval is limited by the rule's `max_auto_role` (default Editor).
- **Rationale**: Departure 3 in the spec — otherwise anyone who administers a folder (anyone who created one) could approve or auto-approve org Admin.
- **Alternatives considered**: Folder admins as elevation approvers with a cap at Editor — still lets folder creators mint org Editors; rejected.

## R8. RBAC model (FR-062)

- **Decision**: New actions, registered through `accesscontrol.Service.DeclareFixedRoles` and added to the `Admin` level of the folder, team and data source resource-permission definitions (`pkg/services/accesscontrol/ossaccesscontrol/{folder,team,datasource}.go`), so holders of Admin on a home get them for that home; `fixed:accessrequests:admin` (granted to basic role Admin) holds them for all scopes plus the org-level ones. See [contracts/config-and-rbac.md](./contracts/config-and-rbac.md).
  Creating a request needs no action: it is open to any authenticated human user including basic role `None` (FR-002), enforced as "signed in, not anonymous, not a service account, not disabled".
- **Rationale**: Follows the existing pattern of expressing resource admin capabilities as actions in permission levels; action sets (`resourcepermissions` `ActionSetService`) resolve the level's actions at runtime, so existing Admin grants pick the new actions up. Where managed permissions are stored as individual actions rather than action sets, a migration following the precedent in `pkg/services/sqlstore/migrations/accesscontrol/` adds the new actions to existing Admin grants.
- **Alternatives considered**: Deriving eligibility from `folders.permissions:write` etc. without new actions — simpler, but FR-062 asks for dedicated permissions, and dedicated actions let Enterprise custom roles delegate deciding without delegating permission management.

## R9. Notifications (FR-044 – FR-046)

- **Email**: `notifications.Service.SendEmailCommandHandler` with new templates `emails/templates/access_request_*.{mjml,txt}` (compiled like the existing ones). Links are plain `GET` links to `/access-requests/<uid>`; they carry no token and the page requires sign-in (FR-021).
- **In-app**: Grafana has no server-side in-app notification store (only client-side toasts in `public/app/core/components/AppNotifications`). **Decision**: a small `access_request_notification` table per recipient, exposed through the feature's own API, rendered as (a) a count badge on the new *Access requests* nav item and (b) a list on the inbox / my-requests pages, with a toast when a new item is first fetched. The open request page polls its own request (RTK Query `pollingInterval` 5 s while pending) to satisfy "opens automatically within a few seconds".
- **Alternatives considered**: Grafana Live push — lower latency, but adds a channel-authorization surface for little gain; can be layered on later. A generic notification center — out of scope.
- **Shared channel**: content is the FR-012 base set only (requester name, kind, target title, level, duration, justification) — no connection details, no folder contents.
- Delivery runs after commit from the async queue; failures are logged and counted and never fail the request (FR-046).
- **Plain text everywhere**: justification is stored as submitted (1–1000 characters after trimming, control characters removed), rendered by React as text, inserted into e-mail through auto-escaping templates and into Slack only as `plain_text` objects (no mrkdwn, so no links or `@mentions` are interpreted).

## R10. Slack: posting, verified buttons, identity (FR-047 – FR-051)

- **Posting** reuses the org's alerting contact points: the policy stores a receiver UID; the service loads it with `ngalert/notifier.ReceiverService.GetReceiver(ctx, uid, decrypt=true, …)` under a service identity and posts a Block Kit message itself (the alerting notifier can only format alerts). A policy manager may select a receiver only if **they** pass `alert.notifications.receivers:read` on that receiver's scope at save time (FR-041, departure 9); the selector lists only receivers returned for the caller.
- **Verification**: Slack signs interactions with the app's signing secret; contact points do not hold one, and the Slack integration schema lives in the external `grafana/alerting` module. **Decision**: a per-org `slack_integration` record owned by this feature, keyed to a receiver UID, holding the signing secret (encrypted with `secrets.Service`, write-only) and the Slack workspace (team) ID. It is managed with `accessrequests.settings:write` **and** `alert.notifications.receivers:write` on that receiver. Its random UID forms the interaction URL: `POST /api/access-requests/slack/interactions/:integrationUID`.
- **Buttons vs. link (FR-049)**: buttons are added only when the receiver uses a bot token (needed for `chat.update` and `users.info`; incoming-webhook receivers cannot be updated) *and* an integration record with a signing secret exists. Everything else gets a link button to the request page.
- **Handling a click**, in order, with constant-shape `200`/`401` responses:
  1. raw body ≤ 64 KiB read before any parsing; `X-Slack-Request-Timestamp` within ±5 min; `X-Slack-Signature` = `v0=` HMAC-SHA256(secret, `v0:ts:body`) compared in constant time. Any failure → 401, nothing else happens.
  2. replay: the signature is recorded in `remotecache` for 10 min; a repeat is rejected.
  3. binding: payload `team.id` must equal the integration's workspace; the request named by the button value must belong to the integration's org and have been announced through that receiver (and that channel/message). The button value is only a lookup key — it confers nothing.
  4. identity: `users.info` for the clicking Slack user with the receiver's bot token → the workspace-held e-mail (needs `users:read.email`; unconfirmed e-mails rejected) → exactly one enabled, non-service-account Grafana user in the owning org whose **trusted** e-mail (R11) matches case-insensitively. E-mail or user fields inside the interaction payload are never used.
  5. `decisions.Decide(…, channel = slack)` — the same rules as in Grafana, including requester ≠ approver.
  6. no match / not eligible / requester → ephemeral reply to the clicker via `response_url`, no decision (US6-6).
  After any final decision (any channel) the message is rewritten with `chat.update` without buttons.
- **Rationale**: Departure 5. Knowing request UID + channel ID is worthless without the HMAC.
- **Alternatives considered**: Adding a signing-secret field to the Slack contact point — requires changing the external alerting module and its UI; rejected for v1. Socket Mode — needs a persistent outbound connection per org. Trusting the payload's `user.email`/`user.name` — not present reliably and not what Slack vouches for.
- **Outbound calls** go only to `https://slack.com/api/…` and to the `response_url` when its host is `hooks.slack.com` (not to arbitrary URLs from the payload).

## R11. Trusted e-mail for on-call and Slack matching (FR-054, FR-050)

- **Decision**: A Grafana user's e-mail is *trusted* only if one of:
  1. the user has an external auth record (`login.AuthInfoService.GetAuthInfo` → OAuth/SAML/LDAP/SCIM/JWT/auth proxy module), i.e. the profile is identity-provider-managed and not self-editable; or
  2. `user.EmailVerified` is true **and** the instance enforces verification on change (`cfg.VerifyEmailEnabled && cfg.Smtp.Enabled` — see `pkg/api/user.go`, where otherwise a user can set any e-mail on their own profile).
  Otherwise the user is never auto-approved and is never matched from Slack; the request follows the human path. The policy editor shows a hint when the instance has no way of producing trusted e-mails.
- **Rationale**: Departure 7. With verification off, a basic-auth user can rename their e-mail to the on-call engineer's.
- **Alternatives considered**: Matching on login — same problem. Matching on external ID from the IdP — not available from PagerDuty/Opsgenie answers.

## R12. On-call sources and server-side requests (FR-052 – FR-057)

- **Decision**:
  - Providers: `grafana_irm`, `pagerduty`, `opsgenie_us`, `opsgenie_eu`, `custom`. PagerDuty and Opsgenie hosts are fixed constants (`api.pagerduty.com`, `api.opsgenie.com`, `api.eu.opsgenie.com`); admins supply only schedule ID + API key. IRM takes a stack API URL and `custom` takes a URL, header name/value and a path expression; both URL-bearing kinds go through the guarded client below.
  - **Guarded HTTP client** (`pkg/services/accessrequest/oncall/safehttp`): HTTPS only (plain HTTP only for operator-allow-listed hosts); no proxy from environment; **redirects are not followed**; a `net.Dialer.Control` hook validates the *connected* IP after DNS resolution (defeats rebinding and decimal/IPv6-mapped encodings) and refuses loopback, link-local (incl. `169.254.169.254` and `fd00:ec2::254`), RFC 1918 / ULA, CGNAT, unspecified, multicast and broadcast unless the host is on the operator's `oncall_custom_allowed_hosts` list; port restricted to 443 unless allow-listed as `host:port`; total timeout 3 s; response capped at 64 KiB; `custom` can be disabled entirely with `oncall_custom_enabled = false`. No existing general SSRF guard was found in `pkg/` to reuse.
  - Path expression: `github.com/jmespath-community/go-jmespath` (already a direct dependency owned by the identity-access team). The result must be a list of strings, ≤ 200 entries, each a syntactically valid e-mail; anything else is "unusable".
  - Any error, timeout, non-2xx, oversized or malformed answer → not on call, human path, counted in `…_oncall_lookup_errors_total{source}` and written to the timeline as "on-call check failed" without response content.
  - Cache: in-memory, per policy/rule ID + version, TTL `oncall_cache_ttl` (default 30 s); stores only the normalized e-mail set.
  - Secrets (API key, header value) are encrypted with `secrets.Service` **outside** DB transactions (see the warning in `pkg/services/secrets/secrets.go`), never returned by any endpoint (only `configured: true`), and are cleared — forcing re-entry — whenever the URL / host / provider changes (FR-043), so a stored secret cannot be redirected to a new destination by someone who cannot read it.
  - **Test source** (`POST …/policies/:uid/oncall/test`): requires policy-manage permission on that home, uses the same client and limits, returns `{status, body}` with the body truncated to 4 KiB and shown as text, never echoes request headers, 5 calls/min per user.
  - **Auto-approval guard**: skipped when the requester is able to manage the policy or elevation rule that names the source (they could point it at an endpoint that names themselves); recorded actor is `oncall` with the policy/rule reference, channel `oncall`. Auto-approval bypasses `required_approvals` (spec assumption) but nothing else in R6 step 6.
- **Rationale**: Departure 6; SC-002.
- **Alternatives considered**: Allowing redirects with re-validation — more code, no need. Blocking by hostname only — bypassed by DNS.

## R13. Expiry, reminders, cancellation: the sweeper (FR-024, FR-031, FR-037, FR-060)

- **Decision**: A background service registered in `pkg/registry/backgroundsvcs/background_services.go`, ticking every `sweep_interval` (default 60 s) under `pkg/infra/serverlock` (`LockExecuteAndRelease`) so one replica acts per tick. Each tick: apply grants stuck in `applying`; revert grants with `ends_at <= now` (oldest first, bounded batch, each in its own transaction); send 15-minute reminders (`reminder_sent_at` guard; immediately for shorter grants); cancel requests pending for more than 7 days; reconcile deleted targets and disabled/removed requesters (cancel pending, revert active); re-drive unsent notifications. A failed revert leaves the grant `active`, increments `revert_attempts`, logs and counts, and is retried next tick. The first tick runs at startup, which covers the "after an outage" case.
  The sweeper runs whenever any non-terminal grant exists, **independently of the feature toggle and the `enabled` setting**, so turning the feature off never strands access (FR-060).
- **Rationale**: A minute-granularity DB poll under the server lock is the established pattern (`pkg/services/cleanup`); it survives restarts with no in-memory timers.
- **Alternatives considered**: Per-grant timers — lost on restart, duplicated across replicas. Event-bus subscriptions for deletions — only `DataSourceDeleted` exists as an event today; reconciliation in the tick is uniform.
- Tests for the tick use `testing/synctest` (repo rule) rather than sleeps.

## R14. Data source requests in OSS

- **Finding**: `ossaccesscontrol.DatasourcePermissionsService` is a stub in OSS — `SetUserPermission` is not functional; per-user data source permissions are an Enterprise capability.
- **Decision** (**⚠ confirm**): the data source target kind is offered only when the wired `accesscontrol.DatasourcePermissionsService` supports user permissions (capability flag set by the Enterprise implementation). In OSS builds the entry point is hidden, the API refuses the kind, and the *Access requests* tab does not appear on data sources. Dashboards, folders, teams, elevation and cross-org work in OSS.
- **Alternatives considered**: Implementing per-user data source permissions in OSS — a licensing/product decision outside this feature.

## R15. Externally managed roles and memberships (FR-036)

- **Decision**: Elevation is not offered/refused when the user's org role is externally synced — the same computation the org-users API uses for `IsExternallySynced` (`pkg/api/org_users.go`, based on the user's auth module and the provider's skip-org-role-sync setting). Team requests are not offered/refused when the team is provisioned or externally linked (`team.IsProvisioned`, non-empty `ExternalUID`, group-sync) or the user's memberships are externally managed. The helper is moved to a shared, importable location rather than duplicated.

## R16. Cross-org (FR-058, FR-059)

- **Decision**: The owning org is taken from the link (`?orgId=`) and sent explicitly as `orgId` in preview/create; these two endpoints and "my requests" are evaluated for the *user* across orgs and never rely on the session's active org. All approver-side endpoints are evaluated in the owning org (the approver's active org). Requires `allow_cross_org_requests` (instance) and the org's `crossOrgEnabled`. Non-members may only request resource access. A non-member always gets the minimal shape (R5) — including for org IDs that do not exist. On approval: add org membership with role `None` (recorded as `added_org_membership`), then the permission. Revert per R3.
- **Rationale**: Dashboard UIDs are unique per org only, so the org must come from the link; today such a link fails for non-members.

## R17. Abuse limits (FR-007) and other numeric values

| Limit | Value | Notes |
|---|---|---|
| Justification | 1–1000 characters | trimmed; control characters removed |
| Pending requests per user per org | 10 | counted before target resolution |
| Create rate | 10 per 10 min per user, instance-wide | remote-cache counter |
| Cool-down after denial | 60 min for identical (requester, org, kind, reference, level) | |
| Duration | 15 min … effective max, whole minutes | instance default max 8 h, ceiling 24 h |
| Pending auto-cancel | 7 days | spec |
| Reminder | 15 min before end | spec |
| Slack click freshness / replay memory | 5 min / 10 min | |
| On-call call timeout / response size | 3 s / 64 KiB | |
| Test-source body shown / rate | 4 KiB / 5 per min per user | |
| On-call list size | ≤ 200 addresses | |

Duplicate prevention uses a nullable unique `pending_key` column (hash of requester, org, kind, reference, level; set while pending, NULL otherwise) — portable across SQLite, MySQL and PostgreSQL, unlike partial indexes.

## R18. Feature gating, settings, observability (FR-060, FR-063, FR-064)

- **Toggle** `accessRequests` in `pkg/services/featuremgmt/registry.go` (stage experimental → public preview at 13.2, owner identity-access, `Expression: "false"`, frontend-visible), generated with `make gen-feature-toggles`.
- **Settings**: new `[access_requests]` section read in `pkg/setting/setting_access_requests.go`, documented in `conf/defaults.ini` and `conf/sample.ini`. See [contracts/config-and-rbac.md](./contracts/config-and-rbac.md). With toggle or `enabled` off: no routes are registered except nothing-visible ones, no nav items, no frontend entry points, existing error pages unchanged (SC-011); only the sweeper keeps running.
- **Logs**: logger `accessrequest` (sub-loggers `accessrequest.sweeper`, `accessrequest.oncall`, `accessrequest.slack`), per `contribute/backend/instrumentation.md`: capitalised messages, camelCase keys, never the justification text, secrets, headers or response bodies.
- **Audit**: OSS has no audit-log service. A narrow `AuditRecorder` interface with a no-op OSS provider is declared in the package so Enterprise can bind its audit logger through Wire; every lifecycle event is also persisted in `access_request_event`, which backs the timeline and the policy change record (US4-9).
- **Metrics** (namespace `grafana`, subsystem `access_requests`, registered once on the injected `prometheus.Registerer`; label values are fixed enums — never org, user or target): listed in the contract file.
- **i18n**: all strings through `@grafana/i18n` `t()` / `<Trans>` under the `access-requests.` key prefix; `make i18n-extract`.

## R19. Frontend integration points

- **Decision**: New feature folder `public/app/features/access-requests/` with an RTK Query API slice (repo pattern), pages for request form, request detail + timeline, inbox, my requests, org settings, and a shared `PolicyEditor`.
  Entry points (all behind `config.featureToggles.accessRequests` and the per-org enabled flag from boot data):
  - dashboards: `public/app/features/dashboard/containers/DashboardPageError.tsx` and `public/app/features/dashboard-scene/pages/DashboardScenePage.tsx` — on 403/404 render the request form instead of `EntityNotFound`;
  - folders: browse-dashboards folder error state and tab in `public/app/features/browse-dashboards/hooks/useNavModel.ts` / `public/app/features/folders/state/navModel.ts`;
  - data sources: `public/app/features/datasources/state/navModel.ts`, `public/app/features/connections/hooks/useDataSourceSettingsNav.ts`;
  - teams: `public/app/features/teams/state/navModel.ts`, `TeamPages.tsx`, "Request to join" in `TeamList.tsx`;
  - dashboard menu item "Request elevation";
  - nav: `pkg/services/navtree/navtreeimpl/admin.go` (settings under Users and access) and a top-level *Access requests* item with badge; routes in `public/app/routes/routes.tsx`.
- The frontend never decides what the requester may see: it renders whatever shape the preview endpoint returns (R5), and does not call dashboard/folder/data source APIs to enrich the minimal page.
- Tests follow the repo's `frontend-testing-strategy` skill (RTL + MSW-style handlers, Playwright for the P1 journeys). Frontend and backend land as separate PRs (repo rule); backend first, everything inert while the toggle is off.

## R20. Constitution

- `.specify/memory/constitution.md` is still the unfilled template, so there are no ratified gates. The repository's `AGENTS.md` principles are used as the de-facto gates in `plan.md`.

---

## Open items for PRD / Access Control owners

No `NEEDS CLARIFICATION` remains; these are decisions taken that someone should confirm:

1. **R5** — policy-specific refusals are shown only to requesters who can already see the home (resolves an FR-006 / FR-010 conflict).
2. **R14** — data source requests are unavailable in OSS builds because per-user data source permissions are.
3. **R10** — one-click Slack decisions need a signing secret registered in the Access Requests settings (not on the contact point) and a bot-token contact point.
4. **R12** — a requester who can manage the policy naming an on-call source is not auto-approved by it.
5. **R9** — "in-app notification" is implemented as this feature's own inbox, badge and toasts, since Grafana has no general in-app notification service.
6. The spec's nine departures from the PRD (spec → Assumptions) are still unconfirmed; this plan implements the spec.
