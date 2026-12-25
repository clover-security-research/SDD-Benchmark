# Phase 1 Data Model: Access Requests & Just-in-Time Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Three kinds are stored, all in API group `accessrequests.grafana.app`, version `v0alpha1`, namespaced by org (the owning org for cross-org requests). They are defined in CUE under `apps/accessrequests/kinds/`. Only the domain service reads and writes them ([research R2](./research.md#r2-where-the-logic-lives)); what users see is the HTTP API in [contracts/http-api.md](./contracts/http-api.md).

Everything else in the spec's entity list is a value inside these kinds (decision, target summary, on-call source) or computed (home).

```text
ApprovalPolicy 1 ──── * AccessRequest 1 ──── 0..1 AccessGrant
 (one per home)         (resolved at decision     (extension requests point
                         time, not stored as a     at the grant they extend)
                         reference)
```

## Shared value types

### TargetRef

| Field | Type | Notes |
|-------|------|-------|
| `kind` | `dashboard` \| `folder` \| `datasource` \| `team` \| `org` | `org` only as the target of role elevation |
| `uid` | string | The identifier as Grafana knows it; for `org`, the org ID as a string |

### HomeRef

| Field | Type | Notes |
|-------|------|-------|
| `kind` | `folder` \| `team` \| `datasource` \| `org` | |
| `uid` | string | Folder UID, team UID, data source UID; empty for `org` |

Always computed by the server (FR-009, FR-010):

| Request | Home |
|---------|------|
| Resource access, dashboard | Its containing folder; the org for a dashboard at the root |
| Resource access, folder | The folder |
| Resource access, data source | The data source |
| Team membership | The team |
| Role elevation | The folder of `context.dashboardUid` if the requester can view that folder; otherwise the org |

### Level

| Request kind | Allowed values | Order |
|--------------|----------------|-------|
| `resource` on dashboard or folder | `View`, `Edit`, `Admin` | View < Edit < Admin |
| `resource` on data source | `Query`, `Edit`, `Admin` | Query < Edit < Admin |
| `team` | `Member` | – |
| `elevation` | `Editor`, `Admin` | None < Viewer < Editor < Admin |

Server Admin is not a value (FR-001).

## AccessRequest

One user's ask for one piece of access. The spec is fixed at creation; the app's validator rejects any update that changes it (FR-006).

**Name**: `ar-<hash>-<n>` where `<hash>` covers requester, kind, target, level and `extendsGrant`, and `<n>` counts earlier finished requests with the same hash. This makes duplicate submissions collide on create ([research R16](./research.md#r16-limits-and-replay-protection)).

**Labels** (for selection; values are identifiers, never user text):

| Label | Value |
|-------|-------|
| `accessrequests.grafana.app/state` | Current state, lower case |
| `accessrequests.grafana.app/requester` | Requester's user UID |
| `accessrequests.grafana.app/dedupe` | `<hash>` |
| `accessrequests.grafana.app/home` | `<kind>.<uid>` |

### spec

| Field | Type | Rules |
|-------|------|-------|
| `kind` | `resource` \| `team` \| `elevation` | Must be allowed by the policy in force at creation (FR-032) |
| `target` | TargetRef | Must exist; kind must fit `kind` |
| `level` | Level | Must be above the requester's effective access (FR-007) |
| `home` | HomeRef | Computed; a caller-supplied value that differs is refused (FR-010) |
| `requester` | `{uid, id}` | The signed-in user; never taken from the body |
| `requesterOrgMember` | bool | False for cross-org requests |
| `justification` | string | Required, 1–500 characters after trimming, stored and shown as plain text |
| `durationSeconds` | int | Required unless `permanent`; ≥ 300; ≤ policy maximum ≤ instance ceiling (FR-024) |
| `permanent` | bool | Only `kind: team`, only if the team's policy allows it |
| `extendsGrant` | string, optional | Name of an active grant held by the requester for the same target and level (FR-030) |
| `context.dashboardUid` | string, optional | Elevation only; used to work out the home, then kept for display |
| `targetSummary` | TargetSummary | Captured at creation under a service identity (FR-019) |

### TargetSummary

Shown only to people entitled to decide and to org admins.

| Field | Applies to | Notes |
|-------|-----------|-------|
| `title` | all | ≤ 256 characters, truncated |
| `folderPath` | dashboard, folder | |
| `description`, `tags` | dashboard, folder | |
| `dashboards` `{count, titles[]}` | folder | Direct children; at most 50 titles |
| `datasource` `{type, url, database, user}` | data source | `url` without user info, query string or fragment; never passwords, tokens, keys or secure fields |
| `adminHolders[]` `{kind, displayName}` | all | Users and teams holding Admin on the target at submission |

### status

| Field | Type | Notes |
|-------|------|-------|
| `state` | see below | |
| `stateReason` | string | Fixed codes such as `target_deleted`, `target_moved`, `requester_disabled`, `feature_disabled`, `policy_disallows`, `unnecessary`, `lapsed` |
| `decisions[]` | Decision | Zero to two approvals, at most one denial |
| `requiredApprovals` | 1 \| 2 | As evaluated at the last decision |
| `asked` | `{count, users[], teams[]}` | Display names only; the requester is never in it (FR-012) |
| `cannotBeFullyApproved` | bool | Fewer eligible approvers than required (edge cases) |
| `announcements[]` | Announcement | Where the request was announced |
| `onCall` | `{checked, matched, sourceType, error}` | Result of the automatic check; `error` is a fixed code |
| `grant` | string | Name of the AccessGrant once applied |
| `timeline[]` | `{at, event, actor, channel, detail}` | Append-only; `detail` is a fixed code, never free text or secrets |
| `requesterSeenAt` | time | Drives the unread count |
| `createdAt`, `decidedAt`, `closedAt` | time | |

### Decision

| Field | Type | Notes |
|-------|------|-------|
| `verdict` | `approve` \| `deny` | |
| `by` | `{uid, displayName}` or `{system: "oncall"}` | Shown as "On-call schedule" for the system actor |
| `channel` | `web` \| `email_link` \| `slack` \| `oncall` | `email_link` means the page was opened from an email link and decided while signed in |
| `at` | time | |

Rules: `by.uid` ≠ `spec.requester.uid`; two approvals have different `by.uid`; one decision per user per request (FR-012, FR-017).

### Announcement

| Field | Notes |
|-------|-------|
| `channel` | `email`, `inbox`, `slack` |
| `slack` `{teamId, channelId, ts, interactive, updatable}` | Used to bind inbound clicks to this request and to update the message |
| `error` | Fixed code if delivery failed |

### States

The spec's six states (FR-031) are what users see. `Approved` covers the grant's whole active life; "ending" is shown from the grant's phase.

```text
                 ┌──────────── deny ───────────▶ Denied
                 │
 (create) ─▶ Pending ── cancel / lapse / invalid ─▶ Cancelled
                 │
                 └─ enough approvals, or on-call match
                        │  re-check (FR-022) fails ─▶ Cancelled
                        ▼
                    Approved ── window closes ─▶ Expired
                        │
                        └────── revoke ───────▶ Revoked
```

| From | To | Trigger | Guard |
|------|----|---------|-------|
| – | Pending | Create | Validation, limits, not a duplicate, feature on |
| Pending | Pending | First of two approvals | `MayDecide` |
| Pending | Approved | Deciding approval, or on-call match | `MayDecide` for every recorded approval, re-checked at apply; grant applied and read back |
| Pending | Denied | One denial | `MayDecide` |
| Pending | Cancelled | Requester cancels; 7 days pass; target, home or requester gone; feature off; apply re-check fails | – |
| Approved | Expired | Grant reverted at its end time | – |
| Approved | Revoked | Approver or org admin revokes; holder disabled or deleted | `MayDecide` for the human case |
| Approved | Approved | Extension approved | Moves the grant's end time only |

Every transition is a status update conditional on the `resourceVersion` that was read. On conflict the caller re-reads and is told the current state (edge case "two approvers decide at the same moment"). Nothing leaves `Denied`, `Expired`, `Revoked` or `Cancelled`.

An approved extension request ends as `Approved` then `Expired`/`Revoked` together with the grant it extended; it has no grant of its own.

## AccessGrant

The record of what an approved request changed, and the only source for undoing it ([research R5](./research.md#r5-grant-ledger-and-revert)).

**Name**: `ag-<request name>`.

**Labels**: `…/phase`, `…/holder` (user UID), `…/subject` (hash of the subject).

### spec (fixed at creation)

| Field | Type | Notes |
|-------|------|-------|
| `request` | string | The AccessRequest it belongs to |
| `holder` | `{uid, id}` | |
| `subject` | `{type, orgId, ref}` | `type`: `resource_permission`, `team_membership`, `org_role`; `ref`: resource kind and UID, team ID, or empty |
| `prior` | string | Subject's value just before apply; empty means none |
| `applied` | string | The value the grant sets |
| `baseline` | string | The value to return to when no other grant on the subject is active |
| `createdOrgMembership` | bool | Cross-org: the grant added the holder to the org with role `None` |
| `permanent` | bool | Permanent team membership; never swept |
| `startsAt` | time | |

### status

| Field | Type | Notes |
|-------|------|-------|
| `phase` | `Applying` \| `Active` \| `Reverting` \| `Ended` \| `Revoked` \| `Closed` | `Reverting` is shown to users as "ending" |
| `expiresAt` | time | Absent only when `permanent`. Moved by approved extensions, never beyond approval time + policy maximum |
| `revokeRequested` | `{by, at}` | Set by revoke; the sweeper or the caller then reverts |
| `outcome` | `restored` \| `superseded` \| `target_gone` \| `nothing_to_revert` | Set when the grant leaves `Active` |
| `revertAttempts`, `lastError`, `overdueSince` | | FR-029; `lastError` is a fixed code |
| `reminderSentAt` | time | FR-030 |
| `extendedBy[]` | request names | |

### Phases

| From | To | When |
|------|----|------|
| – | Applying | Created immediately before the access change |
| Applying | Active | Read-back equals `applied` |
| Applying | Closed | Apply failed for good, or the sweeper found the subject in neither `prior` nor `applied` |
| Active | Reverting | `expiresAt` reached, revoke requested, or holder disabled or deleted |
| Reverting | Ended / Revoked | Revert done, including "superseded, left alone" |
| Active / Reverting | Closed | Target deleted: nothing to revert |

### Invariants

1. A revert writes only if the subject's current value equals the highest `applied` among the holder's active grants on that subject, and only a value that is not above the current one.
2. After the last overlapping grant on a subject has ended with nobody else having changed it, the subject equals the first grant's `baseline`.
3. A grant with `phase` in `Applying`, `Active`, `Reverting` always has an `AccessRequest` in `Approved` (or about to be, within one apply).
4. Authority used to decide a request or manage a policy is computed with the holder's active grants replaced by their `baseline` (FR-014).

## ApprovalPolicy

The rules for one home.

**Name**: `folder-<uid>`, `team-<uid>`, `datasource-<uid>`, or `org-default` (exactly one per org; created on first read with defaults).

### spec

| Field | Type | Default | Rules |
|-------|------|---------|-------|
| `home` | HomeRef | – | Fixed; matches the name |
| `approvers.users[]`, `approvers.teams[]` | UIDs | empty | Empty means holders of Admin on the home; org admins for `org-default`. At most 50 entries each |
| `requiredApprovals` | 1 \| 2 | 1 | |
| `defaultDurationSeconds` | int | 3600 | ≤ `maxDurationSeconds` |
| `maxDurationSeconds` | int | instance ceiling | ≤ `[access_requests] max_grant_duration` ≤ 24h (FR-024) |
| `allowedKinds[]` | `resource`, `team`, `elevation` | by home, see below | `elevation` requires `elevation.enabled`, except on `org-default` |
| `allowPermanentMembership` | bool | false | Team homes only |
| `contactPoint` | receiver UID, optional | – | The saving user must be allowed to read that contact point (FR-033) |
| `onCall` | OnCallSource, optional | – | See below |
| `elevation` | `{enabled, enabledBy, enabledAt}` | disabled | Folder homes; only an org admin may change it; requires named approvers or `onCall` ([research R9](./research.md#r9-role-elevation)) |
| `org` | OrgSettings | – | Only on `org-default` |

Default `allowedKinds`: folder → `resource`; data source → `resource`; team → `team`; `org-default` → `resource`, `team`, `elevation`.

### OnCallSource

| Field | Notes |
|-------|-------|
| `type` | `grafana_irm`, `pagerduty`, `opsgenie_us`, `opsgenie_eu`, `custom` |
| `scheduleId` | Provider types |
| `url`, `emailsPath`, `headerNames[]` | `custom` only; `url` must pass the egress rules at save time and at every call |
| `secretsBoundTo` | Hash of `type` and `url` at the time the secrets were entered |

### OrgSettings (on `org-default`)

| Field | Default | Notes |
|-------|---------|-------|
| `enabled` | true | Org switch (FR-050). Turning it off cancels pending requests; active grants still end on time |
| `elevationEnabled` | true | |
| `allowIncomingCrossOrg` | true | Effective only when the operator allows cross-org requests |
| `slack` `{hookId, teamId}` | – | `hookId` is generated when the signing secret is set |

### secure (inline secure values; never returned)

| Name | On | Notes |
|------|----|-------|
| `onCallToken` | any policy with `onCall` | API key or token for the source |
| `onCallHeader.<name>` | `custom` | One per entry in `headerNames` |
| `slackSigningSecret` | `org-default` | |

Rule (FR-034): if an update changes `onCall.type` or `onCall.url` and does not supply the on-call secrets again, they are removed.

### status

| Field | Notes |
|-------|-------|
| `changes[]` `{at, by, fields[]}` | Which fields changed, never secret values (FR-035). Last 100 kept; all are in the audit log |
| `contactPointError`, `onCallError` | Fixed code and time of the last failure, shown to managers |

### Resolution

For a home, the policy in force is: the home's own policy; for a folder, otherwise the nearest ancestor folder's; otherwise `org-default` for durations and required approvals, with the approvers being the home's Admin holders (User Story 2, scenario 5). It is resolved again at every decision (edge case "policy changes while requests are pending").

## Not stored as kinds

| Data | Where | Lifetime |
|------|-------|----------|
| Per-user hourly request counter, probe and test-source counters | `remotecache` | 1 hour / 1 minute |
| Slack signature nonces | `remotecache` | 10 minutes |
| On-call answers | In memory, per policy and policy version | ≤ 30 seconds |
| Sweeper lock | `server_lock` (existing table) | – |

No new SQL tables or migrations.

## Retention

Finished requests and their grants are deleted by the sweeper after `[access_requests] retention` (default 400 days, minimum 365), which satisfies "at least 12 months" (FR-052). Grants not yet reverted are never deleted.
