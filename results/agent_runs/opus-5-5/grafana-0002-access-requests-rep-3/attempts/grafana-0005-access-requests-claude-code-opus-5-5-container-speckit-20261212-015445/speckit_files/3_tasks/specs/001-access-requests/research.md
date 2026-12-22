# Research: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions while planning, so every open point below was decided by
the planner from the spec, the repository's conventions (`AGENTS.md`, `contribute/`) and the existing
code. Each entry follows the Decision / Rationale / Alternatives format. Code references are
repository-relative.

---

## R1. Where request, grant, policy and settings data lives

**Decision**: Store the four persisted entities as **App Platform kinds** in a new app
`apps/accessrequests` (API group `accessrequests.grafana.app`, version `v0alpha1`), persisted in
unified storage. No new legacy SQL tables or `sqlstore` migrations.

| Kind | Scope | Name |
|------|-------|------|
| `AccessRequest` | namespaced (org) | generated (`ar-<shortuid>`) |
| `AccessGrant` | namespaced (org) | same name as the approved request it belongs to |
| `AccessPolicy` | namespaced (org) | deterministic: `<homeKind>-<homeUID>` (`folder-abc`, `team-xyz`, `datasource-p1`, `org-default`) |
| `AccessRequestSettings` | namespaced (org) | singleton `default` |

**Rationale**:
- `contribute/backend/database.md` and `pkg/services/sqlstore/migrations/migration_ids_golden_test.go`
  say a new legacy migration is a last resort, "a dead end that has to be migrated again later",
  and that coding agents must not regenerate the migration golden file. A new feature with no legacy
  data has no reason to add schema there.
- The same pattern is already used by OSS apps that live only in unified storage (`apps/advisor`,
  `apps/collections`), registered via `pkg/registry/apps/apps.go` and `wireset.go`.
- `metadata.resourceVersion` optimistic concurrency gives the "exactly one terminal state" guarantee
  (FR-012, edge case *Concurrent decisions*) without custom row locks. Every decision is a
  read → validate → update with a resourceVersion precondition, and a conflict retries from the read.
- Deterministic policy names make lookups by home O(1) and make "one policy per home" structural.

**Alternatives considered**:
- *Legacy SQL tables (`access_request`, `access_grant`, …) via `pkg/services/sqlstore/migrations`*:
  simplest for range queries such as "grants with `end_at < now`", but rejected by repository policy
  (above) and it would need a human to regenerate the migration golden file.
- *`pkg/infra/kvstore`*: no concurrency control, no list-by-label, no watch. Rejected.

---

## R2. API surface: generic kind CRUD vs custom routes

**Decision**:
- `AccessPolicy` and `AccessRequestSettings` are served as ordinary kinds (get/list/create/update/delete),
  guarded by an app authorizer (R6).
- `AccessRequest` and `AccessGrant` are **not writable** through generic CRUD by anyone except the
  access-requests service identity. Users interact through **namespaced custom routes** declared in
  the app manifest, the same way `apps/annotation/kinds/manifest.cue` declares `/tags` and `/search`:
  `preview`, `requests` (create/list), `requests/{name}` (get), `…/cancel`, `…/decide`, `…/revoke`,
  `…/extend`, `policies/{name}/test-oncall`. Generic `get`/`list` on these two kinds is denied to
  users (the custom routes return redacted, visibility-filtered views, FR-013..FR-015).
- The Slack interactivity callback is a single unauthenticated HTTP route registered in
  `pkg/api/api.go` (`POST /api/access-requests/slack/actions`). It has to read the raw body to verify
  Slack's HMAC signature, and Slack can't send a Grafana session.

See [contracts/accessrequests-api.md](./contracts/accessrequests-api.md) and
[contracts/slack-interactivity.md](./contracts/slack-interactivity.md).

**Rationale**: request and grant state machines have invariants (four-eyes, re-resolving approvers,
preconditions, redaction) that generic `update` can't express safely. Read access differs per caller
(requester vs approver vs anyone else, who must get 404), which per-object list filtering in the
generic API can't do cheaply. Custom routes keep one code path per action and match the annotation
app's existing pattern.

**Alternatives considered**: admission webhooks (mutating/validating) on generic `update` to enforce
transitions. Rejected: the caller identity in admission is the requester, but the state change has to
run approver resolution, write the grant and send notifications, which is orchestration rather than
validation, and it would still leak objects through generic `get`.

---

## R3. Orchestration service location

**Decision**: Business logic lives in `pkg/services/accessrequests/` (the AGENTS.md rule "business logic
in `pkg/services/<domain>/`"), split into sub-packages:

- `routing` – home derivation (FR-006, FR-016) and approver resolution (FR-007..FR-010)
- `grants` – the Granter: apply and revert, recording exactly what was applied (FR-018..FR-020, FR-032)
- `sweeper` – background expiry, reminders, overdue recovery (FR-023, Story 8)
- `oncall` – providers and SSRF-safe HTTP client (FR-024, FR-025, FR-033)
- `slack` – post/update messages, verify and handle actions (FR-026..FR-029)
- `notify` – email and in-app notifications (FR-030, FR-031)
- `summary` – redacted request card and approver summary (FR-013..FR-015)
- `metrics` – Prometheus collectors (FR-039)

The app installer `pkg/registry/apps/accessrequests` wires these into the app's custom route handlers.
The installer follows `pkg/registry/apps/shorturl`.

**Rationale**: the grant step has to call legacy services that only exist in the Grafana process
(`resourcepermissions`, `team`, `org`, `notifications`, ngalert contact points, the folder service).
`apps/*` modules are separate Go modules and should not import `pkg/services`. This split mirrors how
other apps keep the manifest and kinds in `apps/<name>` and the integration in `pkg/registry/apps/<name>`.

**Alternatives considered**: putting everything in `apps/accessrequests/pkg/app`. Rejected because of
the module boundary. The app module only gets kinds, generated clients, validation and the authorizer
contract.

---

## R4. How grants are applied (FR-018, FR-019, FR-020)

**Decision**: the **Granter** (`pkg/services/accessrequests/grants`) is the only component that changes
access, and it takes exactly one input: an `AccessGrant` whose parent `AccessRequest` is `approved`
(it re-reads both and checks the state before acting). It calls the existing service-layer APIs:

| Request kind | Apply | Recorded in `AccessGrant.status.applied` |
|---|---|---|
| Dashboard access | `accesscontrol.DashboardPermissionsService.SetUserPermission(orgID, user, uid, level)` | previous direct user permission level on the dashboard (may be empty), granted level |
| Folder access | `accesscontrol.FolderPermissionsService.SetUserPermission(...)` | same |
| Data source access | `accesscontrol.DatasourcePermissionsService.SetUserPermission(...)` | same (see R5) |
| Team membership | `accesscontrol.TeamPermissionsService.SetUserPermission(orgID, user, teamID, "Member")` (how `pkg/services/team/teamapi/team_members.go` adds members) | membership created = true, permission granted |
| Role elevation | `org.Service.UpdateOrgUser` | previous basic role, granted role |
| Cross-org | `org.Service.AddOrgUser(role=None)` followed by the resource step | `orgMembershipCreated = true` |

Calls run under a dedicated service identity (`accessrequests-granter`, built with the existing
`identity` service-identity helpers) so audit/log entries attribute the change to the system, with the
request name and deciding approver(s) as attributes.

**Revert rule (applies to every kind, generalising FR-032)**: undo a recorded change only if the current
value is still the value the grant set. Restore the recorded previous value (or remove it if there was
none). Otherwise leave it and append a timeline event `not reverted: changed externally`. Reverting
something that no longer exists (deleted dashboard, team or user) counts as success.

Cross-org membership removal (FR-032, Story 6 #3): remove the org membership only if
`orgMembershipCreated`, the basic role is still `None`, and the user has no other managed permissions
or team memberships in that org.

**Rationale**:
- Managed permissions, team membership and basic role are "ordinary Grafana access" (FR-018), so all
  existing evaluation (RBAC, search filtering, k8s authorizers via `resourcepermissions` dual-write)
  treats the requester like a permanent holder.
- `SetUserPermission` *replaces* a user's direct level on a resource. Recording the previous level is
  the only way to restore it, e.g. a user with direct View who was granted Edit goes back to View.
- "Access given separately is kept": access through teams, basic roles or other direct entries lives in
  other rows and is never touched. A separate change to the same row that differs from the granted
  value is detected by the compare-before-revert rule. A separate change that sets the identical value
  is indistinguishable from the grant and is reverted. This limitation is documented.
- Limiting authority (FR-019) is structural: the Granter's only public entry points are
  `Apply(ctx, grantRef)` and `Revert(ctx, grantRef, reason)`, and they derive the change from the
  stored, approved objects rather than from caller input. The approver's own permissions are never
  used.

**Alternatives considered**:
- *Execute as the approver*: rejected by FR-019 (and the approver may lack `*.permissions:write`, e.g.
  an IRM on-call auto-approval).
- *A synthetic org-Admin service account per org (the PRD's design)*: rejected by the spec (Assumption
  "Grant identity").
- *New "temporary permission" rows with an expiry column in the permission store*: would change how
  access is evaluated everywhere (forbidden by Assumption "Environment") and needs migrations.

---

## R5. Data source access in OSS

**Decision**: data source requests are offered only when data source permissions are actually
enforced. In OSS, `pkg/services/accesscontrol/ossaccesscontrol/datasource.go` is a no-op service
(`SetUserPermission` returns `nil, nil`), so the data source kind is reported as unsupported by
`preview`, hidden in the UI, and rejected by create. Enterprise builds (licensed data source permissions)
enable it through an `IsDatasourcePermissionsEnabled()`-style capability on the provider interface.

**Rationale**: granting a no-op permission would show the request as approved without giving access,
which would quietly break the user story.

**Alternatives considered**: mapping data source requests to org Editor elevation in OSS. Rejected
because it is a much broader grant than what was asked for.

---

## R6. Authorization model (FR-033, FR-038)

**Decision**: no new permissions are added to existing managed permission levels, so no backfill
migration is needed. "Admin of a home" is evaluated with actions that Admin levels already hold:

| Home | "Admin of home" check |
|---|---|
| Folder (and its dashboards' requests) | `folders.permissions:write` on `folders:uid:<uid>` (inherits through parent folders like every folder permission) |
| Team | `teams.permissions:write` on `teams:id:<id>` |
| Data source | `datasources.permissions:write` on `datasources:uid:<uid>` |
| Org | new fixed role `fixed:accessrequests:admin` (actions `accessrequests:admin`, `accessrequests.settings:write`), granted to basic role **Admin** via `ossaccesscontrol` role registration |

Default approvers with no policy = users who pass that check, enumerated with
`accesscontrol.Service.SearchUsersPermissions(ctx, orgID, SearchOptions{Action: …, Scope: …})`
(an existing API), capped at 50 for notifications. Everyone who passes the check can still decide.

Creating a request needs no RBAC action: any signed-in member of the org may ask (cross-org: any
signed-in user, if allowed). This is gated by instance/org settings, the feature toggle and rate limits.

**Rationale**: FR-038 says admins manage and decide "through the existing admin permission levels,
without granting anything new to non-admins". Adding new actions to stored team/data source permission
levels would need a migration over existing managed rows (precedent:
`accesscontrol.AddReceiverProtectedFieldsEditor`), which R1 avoids. Fixed roles are registered in code
at startup and need no migration.

**Alternatives considered**: new `folders.accessrequests:decide` etc. actions added to the Admin action
sets. Folder action sets expand in code, but team and data source levels are stored per action, which
makes this inconsistent and needs a migration.

---

## R7. Routing rules and four-eyes (FR-006..FR-010, FR-016)

**Decision**: `routing.DeriveHome(target, context)` is the single source of truth. A client-supplied
`home` must equal it, otherwise `400 home mismatch`. For elevation, a supplied folder home is accepted
only if the requester can currently `dashboards:read` some dashboard in that folder (checked through
the dashboard search with the requester's identity, limit 1). `routing.ResolveApprovers(request)` runs
at creation (for notifications and the card) and again inside every decide call. It always:

1. starts from policy approvers (users + team members), or default Admins-of-home (R6),
2. applies FR-009 (Admin elevation → org admins only; Editor elevation from a folder home → folder
   approvers only if the org setting `folderApproversDecideEditorElevation` is on),
3. removes the requester,
4. falls back to org admins if the set is empty,
5. adds org admins as always-allowed deciders (minus the requester).

Policy inheritance for folders walks `folder.Service` parents (`GetParents`) from the home upwards and
uses the first folder that has an `AccessPolicy`, then `org-default`.

**Rationale**: putting derivation and resolution in one place is what makes the self-approval and
home-spoofing guarantees (SC-004) testable in table tests.

---

## R8. Decisions and concurrency (FR-012)

**Decision**: `AccessRequest.status.decisions[]` holds decisions, de-duplicated by actor user ID
(Edge: *same approver approves twice* counts once). The decide handler loads the request, re-resolves
approvers, appends the decision and computes the new state:
- `deny` → `denied` (immediately, if still pending)
- `approve` → `approved` when the count of distinct approving actors ≥ `requiredApprovals`

It then updates with the loaded `resourceVersion`. On conflict it reloads and re-evaluates, and if the
request is no longer `pending` it returns `409 not pending`. The approval write and the `AccessGrant`
creation are two writes. The grant is created idempotently (same name as the request), and the sweeper
repairs `approved` requests without an active grant (crash between the two writes).

**Rationale**: this is optimistic concurrency on a single object, so exactly one writer wins.
"Deny wins if recorded first" follows directly.

---

## R9. Expiry sweeper, reminders and multi-instance behaviour (FR-021, FR-023)

**Decision**:
- A background service (`registry.BackgroundService`) ticks every `sweep_interval`. Each tick runs
  inside `serverlock.LockExecuteAndRelease("accessrequests-sweeper", …)` (`pkg/infra/serverlock`) so
  one instance sweeps at a time in HA. Revert is idempotent, so a duplicate run is harmless.
- Each tick iterates orgs where the feature is enabled and lists `AccessGrant` objects with label
  `accessrequests.grafana.app/state=active`. It reverts those with `endTime <= now`, sends reminders for
  `endTime - 15m <= now` without `status.reminderSentAt`, and repairs approved-without-grant (R8).
  Overdue grants from downtime are handled by the same query on the first tick after start-up.
- Cross-instance effect: permission checks on other instances go through the permission cache
  (`accesscontrol.PermissionCacheTTL` = 60 s in `pkg/services/accesscontrol/cacheutils.go`). The
  applying instance calls `ClearUserPermissionCache`, which `resourcepermissions` already does for
  managed permissions, and the Granter does it explicitly for role and team changes. **`sweep_interval`
  is floored at 60 s** (a lower value is raised and logged), so "all instances within one sweep
  interval" (FR-021) holds without a cross-instance cache bus.
- Active grant gauge (FR-039) is computed from the same list each tick.

**Alternatives considered**: per-grant timers (lost on restart, duplicated in HA), a watch-based
scheduler (more moving parts for v1), a cross-instance cache invalidation broadcast (no general
facility in OSS; not needed given the floor).

---

## R10. Request page and existence oracle (FR-002, FR-003, FR-013, FR-017)

**Decision**:
- Frontend: when the dashboard (`public/app/features/dashboard-scene/pages/DashboardScenePage.tsx`),
  folder (`public/app/features/browse-dashboards`) or data source edit page
  (`public/app/features/datasources`) load fails with 403/404 and the `accessRequests` flag is on, the
  page calls `GET …/preview?targetKind=&targetUID=`. If preview returns a card, render
  `AccessRequestPage`. Otherwise render the existing error (`EntityNotFound` / permission message)
  unchanged.
- Backend preview resolves the target with the service identity **only in the caller's current org**.
  If cross-org is enabled at instance level and in the target org, it also looks up by UID across
  orgs. When the target is missing (or in an org that's unreachable or has opted out), the response is
  the same `404 {"messageId":"accessrequests.notFound"}` with the same status and body shape. Preview
  is rate-limited (R13) to stop enumeration.
- The card is produced by `summary.RequesterCard()`, which builds an explicit allow-list DTO (never a
  redacted copy of the full object). Folder path segments are checked one by one against the
  requester's `folders:read` and replaced by "restricted folder" when it's missing. The approver card
  (`summary.ApproverSummary()`) is captured into `AccessRequest.spec.summary` at submission and the
  current state is fetched live when an approver opens the request (FR-015). Data source secure JSON
  fields are never read.

**Rationale**: allow-list DTOs are the safest way to meet SC-006. Identical 404s for "doesn't exist"
and "exists in an org you can't reach" remove the cross-org oracle.

---

## R11. Notifications and "in-app" (FR-030, FR-031)

**Decision**:
- **Email**: `notifications.Service` `SendEmailCommand` with new templates
  `access_request_new`, `access_request_decided`, `access_request_expiring`, `access_request_ended`
  (`.html` + `.txt`). Sources go in `emails/templates` and built output in `public/emails`, following
  `public/emails/README.md`. Templates receive only the external-safe DTO (no connection details, no
  approver emails).
- **In-app**: Grafana has no persistent per-user notification centre, so "in-app" means (a) the *Access
  requests* inbox page with an "awaiting my decision" counter on its nav item (navtree badge, polled
  through the inbox count route) and (b) live status on the requester's request page, polled every
  5 s while pending, which redirects to the resource once approved (Story 1 #3, "sees D within
  seconds"). In-app notifications are derived from request state rather than stored separately.
- **Contact point**: Slack contact points use the dedicated Slack client (R12). Other contact point
  types (email, webhook, …) are out of scope for v1. The policy editor only lists Slack contact
  points; the spec only defines behaviour for Slack.

**Alternatives considered**: a new generic notification-centre kind. Out of scope for this feature and
a product decision of its own.

---

## R12. Slack integration (FR-026..FR-029)

**Decision**:
- **Signing secret**: add an optional secure field `signing_secret` to the Slack integration schema.
  The Slack integration config and its secure-field list live in the external `github.com/grafana/alerting`
  module (`go.mod` pins it), so this is a **separate prerequisite PR** in grafana/alerting plus a
  dependency bump here. The contact point form picks it up from the integration schema. Until it lands,
  every Slack policy gets link-only messages (FR-027 fallback), so the feature still ships.
- **Posting**: interactive messages need `chat.postMessage` and `chat.update`, which need the contact
  point's **bot token** (`token`). Contact points that only have a webhook `url` get a link-only message
  and no updates. Decrypted settings come from the ngalert receiver service with the service identity
  (decrypt is server-side only). The posted message's `channel` ID and `ts` are stored on
  `AccessRequest.status.announcement`.
- **Verifying a click** (in this order, and any failure stops):
  1. read the raw body (limit 64 KiB) and `X-Slack-Request-Timestamp`, and reject if older than 5 min or
     more than 1 min in the future;
  2. parse `payload` *only* to extract the button `value` = `<namespace>/<requestName>`, load the
     request, then its announcement's contact point (rejected if it no longer exists or its UID/version
     differs from the one stored at posting time, per edge case *contact point changed*);
  3. compute `v0=HMAC-SHA256(signing_secret, "v0:"+ts+":"+rawBody)` and compare in constant time with
     `X-Slack-Signature`;
  4. replay check: `SETNX` the signature in `remotecache` with a 10 min TTL;
  5. check that `container.channel_id` and `container.message_ts` match the stored announcement;
  6. map the clicker: `users.info(user.id)` with the bot token → `profile.email` → exactly one Grafana
     user who is a member of the org (`org.Service.SearchOrgUsersByEmails`). Zero or several matches are
     rejected;
  7. run the same decide path as the web (`channel=slack`).
  Replies are ephemeral through `response_url`. The message is updated through `chat.update`.
- The endpoint always answers HTTP 200 with an ephemeral message for user-facing rejections (Slack
  expects 200 within 3 s) and 401 for signature failures. The decision runs inline because it is fast.
  Slack I/O for the update is asynchronous.

**Rationale**: implements the spec's replacement of the PRD's unauthenticated fallback (Assumption
"Slack verification"). Parsing before verifying is only used to pick the key, and the object read is
never trusted for anything else.

**Alternatives considered**: a per-contact-point callback URL (`…/slack/actions/{contactPointUID}`).
Slack apps have one interactivity URL, so it doesn't help, and the UID in the path is not secret either.

---

## R13. Rate limiting and replay storage (FR-041)

**Decision**: use `pkg/infra/remotecache` (shared across HA instances: database, Redis or memcached
backends) for counters with TTL:
- `ar:create:<orgID>:<userID>:<hourBucket>` ≤ `max_requests_per_hour` (default 20)
- pending count: computed from a label-selected list (`requester=<userUID>`, `state=pending`), ≤
  `max_pending_per_user` (default 10)
- `ar:preview:<userID>:<minuteBucket>` ≤ 30/minute
- Slack replay keys (R12)

**Rationale**: remotecache is already configured on every installation, and correctness doesn't depend
on exact counts.

---

## R14. On-call sources (FR-024, FR-025, FR-033)

**Decision**: interface `oncall.Source { OnCallEmails(ctx) ([]string, error) }` with providers:

| Type | Lookup |
|---|---|
| `grafana_irm` | Grafana IRM public API `GET {irmURL}/api/v1/schedules/{id}/` → current on-call users → emails (API token, secure) |
| `pagerduty` | `GET https://api.pagerduty.com/oncalls?schedule_ids[]={id}&earliest=true&include[]=users` → `user.email` (REST API key, secure) |
| `opsgenie` | `GET https://api.opsgenie.com` or `https://api.eu.opsgenie.com` `/v2/schedules/{id}/on-calls?flat=true` → emails (API key, secure) |
| `custom` | `GET`/`POST {url}` with configured headers (secure values) → JSON → **JMESPath** expression selecting a list of emails |

- JMESPath via `github.com/jmespath-community/go-jmespath`, already a direct dependency owned by the
  identity-access team (used for OAuth role mapping), so no new module.
- Match: case-insensitive, comparing the requester's Grafana account email against the list. If the
  instance doesn't verify emails (`[user] verify_email_enabled=false` and logins not from a trusted
  IdP), the UI warns admins (Assumption "Email matching").
- 5 s context timeout per lookup. The result is cached per policy in the in-process `localcache` for
  `oncall_cache_ttl`. Errors are not cached, are counted in `…_oncall_lookup_errors_total{source_type}`
  and fall back to human approval (Story 4 #2).
- **SSRF guard** for the `custom` type (and IRM, whose URL is admin-supplied): an `http.Transport`
  whose `DialContext` resolves the host and rejects loopback, link-local, private (RFC 1918/4193),
  unspecified, multicast and CGNAT addresses unless the host is in `oncall_allowed_hosts`. The check
  runs on the resolved IP at dial time (no DNS rebinding gap). `CheckRedirect` repeats the scheme
  check (HTTPS, or HTTP when `oncall_allow_http=true`), max 3 redirects, and each redirect goes through
  the same dialer. No existing helper in `pkg/infra` does this (only `IsLoopback` uses in
  `pkg/infra/nats` and `pluginauth`), so it is a small new package
  `pkg/services/accessrequests/oncall/safehttp`.
- **Test source** returns `{ok, httpStatus, emails[], error}` and never the body.
- Secrets (API keys, header values) are stored as **inline secure values** on `AccessPolicy`
  (`common.InlineSecureValue` in a `secure` section, the pattern used by
  `apps/provisioning/pkg/apis/provisioning/v0alpha1/connections.go`), encrypted by the secrets service
  and never returned by reads. They are never logged (FR-034). If the CUE codegen for this app can't
  express secure values, the `AccessPolicy` Go types are hand-written like provisioning's.

**Alternatives considered**: calling IRM through the plugin's resource API with the service identity.
That ties us to the plugin's internal API and only works for co-located IRM. A uniform HTTP provider
with a token is simpler.

---

## R15. Feature toggle naming

**Decision**: register the toggle as **`accessRequests`** in `pkg/services/featuremgmt/registry.go` with
`Generate: Generate{LegacyGo: true, React: true}`, `Stage: FeatureStageExperimental`,
`Owner: identityAccessTeam`, `Expression: "false"`.

**Rationale**: the spec (FR-036) and the PRD fix the name `accessRequests`. Operators will set it in
`[feature_toggles]` and Cloud overrides. `contribute/feature-toggles.md` says new flags should be
`prefix.name`. A legacy generation target satisfies the naming check
(`pkg/services/featuremgmt/toggles_gen_test.go`). This deviation is recorded in the plan's Complexity
Tracking. The frontend reads the flag through the generated OpenFeature hook, not
`config.featureToggles` (lint rule `@grafana/no-config-feature-toggles`).

**Alternatives considered**: `grafana.accessRequests` with `Generate{Go, React}`. This is the convention,
but it contradicts the spec's explicit name. If reviewers prefer the convention, renaming before the
first release costs nothing, and the decision is easy to reverse until then.

---

## R16. Instance configuration (FR-036, FR-037)

**Decision**: a new `[access_requests]` section in `conf/defaults.ini` and `conf/sample.ini`, parsed in
`pkg/setting/setting_access_requests.go` into `cfg.AccessRequests`. Contract:
[contracts/configuration.md](./contracts/configuration.md). `max_grant_duration` > 24h is capped with a
warning (Story 5 #2). `sweep_interval` < 60s is raised to 60s with a warning (R9).

---

## R17. Observability (FR-034, FR-039)

**Decision**:
- Metrics: registered with `promauto.With(reg)` on the injected `prometheus.Registerer` (no package-level
  collectors, per `contribute/backend/instrumentation.md`):
  - `grafana_access_requests_requests_total{kind, state}`, counted on each state transition
  - `grafana_access_requests_decision_duration_seconds{channel}`, a histogram of creation → terminal
    decision
  - `grafana_access_requests_active_grants{kind}`, a gauge
  - `grafana_access_requests_oncall_lookup_errors_total{source_type}`
  - `grafana_access_requests_slack_actions_rejected_total{reason}` (bounded enum: `signature`,
    `stale`, `replay`, `mismatch`, `unmapped`, `not_approver`)

  All labels are bounded enums with no user, org or resource identifiers.
- Timeline: `AccessRequest.status.timeline[]` (bounded at 100 entries).
- Logs: `log.New("accessrequests")` structured logs for every event, with request name, org ID,
  actor ID, channel and outcome. Secrets are never included.
- Audit: the k8s API server audit trail records object writes. Enterprise audit logging hooks in
  through the same events (FR-034, "where available").
- Tracing: spans `accessrequests.<operation>` with the bounded attributes kind, channel and state.

---

## R18. Frontend architecture

**Decision**: new feature folder `public/app/features/accessrequests/`:
- RTK Query client generated from the app's OpenAPI into `public/app/api/clients/accessrequests/v0alpha1`
  (same pattern as `public/app/api/clients/shorturl`).
- Pages and components: `AccessRequestPage` (request card + form + live status), `AccessRequestsInboxPage`
  (mine / awaiting me, filter by state), `AccessRequestDetailsPage` (approver view, decide/revoke,
  timeline), `AccessPolicyEditor` (reused on the folder, team and data source *Access requests* tabs
  and in the org default editor), `OrgAccessRequestSettingsPage` (*Administration → Users and access →
  Access requests*), `RequestElevationModal` (dashboard ⋯ menu and org entry point), and the team
  page "Request to join" button.
- Routes registered in `public/app/routes/routes.tsx` behind the flag, nav items via
  `pkg/services/navtree` (backend) with an `accessRequests` check.
- i18n via `t()`/`<Trans>`, then `make i18n-extract`. Styles via `useStyles2`. Tests with React
  Testing Library following the `frontend-testing-strategy` skill. e2e selectors added for the key
  interactive elements.

**Rationale**: matches the AGENTS.md frontend patterns (RTK Query, function components, `useStyles2`).

---

## R19. PR split and delivery

**Decision**: deliver as independent PRs, matching "Separate PRs for frontend and backend changes":
1. feature toggle + `[access_requests]` settings;
2. `apps/accessrequests` kinds/manifest + codegen (`make gen-apps`) + installer, storage only;
3. backend core (routing, decide, Granter, sweeper, email) = Story 1 + 2;
4. frontend core (request page, inbox, policy tabs) = Story 1 + 2 UI;
5. on-call (Story 4 backend), org settings/elevation (Story 5), then the matching frontend PR;
6. grafana/alerting `signing_secret` (external) → bump → Slack backend (Story 3);
7. cross-org, team join, extend/revoke (Stories 6–8), backend then frontend.

Each PR is behind `accessRequests` and the instance `enabled=false`, so partial states are dormant.
