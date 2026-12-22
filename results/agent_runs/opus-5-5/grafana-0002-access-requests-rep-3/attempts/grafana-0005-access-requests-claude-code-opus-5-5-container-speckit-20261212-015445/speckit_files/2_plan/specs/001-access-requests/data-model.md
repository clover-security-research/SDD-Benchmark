# Data Model: Access Requests & Just-in-Time Access

**Feature**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All entities are App Platform kinds in API group `accessrequests.grafana.app`, version `v0alpha1`,
stored in unified storage (research R1). A namespace corresponds to one org (`default` for org 1,
`org-<id>` otherwise, the standard Grafana namespace mapping). Field names are the JSON names. Types are
abbreviated: `string`, `int`, `bool`, `time` (RFC 3339 UTC), `duration` (Go duration string, e.g.
`"4h"`).

Labels the service sets (used for list selectors, never user-editable):

| Label | On | Values |
|---|---|---|
| `accessrequests.grafana.app/state` | AccessRequest, AccessGrant | request state / grant state |
| `accessrequests.grafana.app/requester` | AccessRequest, AccessGrant | requester user UID |
| `accessrequests.grafana.app/home` | AccessRequest | `<homeKind>-<homeUID>` |
| `accessrequests.grafana.app/target` | AccessRequest | `<targetKind>-<targetUID>` (duplicate detection, target-deletion cleanup) |

---

## 1. AccessRequest

What a user asked for. Written only by the access-requests service identity (research R2).

### spec (immutable after creation)

| Field | Type | Rules / source |
|---|---|---|
| `kind` | enum `resource` \| `team` \| `elevation` | FR-001 |
| `target.kind` | enum `dashboard` \| `folder` \| `datasource` \| `team` \| `org` | `team` only with kind `team`. `org` only with kind `elevation` |
| `target.uid` | string | dashboard/folder/data source UID, team UID. Empty for `org` |
| `level` | enum | resource dashboard/folder: `View` \| `Edit` \| `Admin`. Data source: `Query` \| `Edit` \| `Admin`. Team: `Member` |
| `role` | enum `Editor` \| `Admin` | elevation only. Must be > current basic role. `Grafana Admin` is not representable (FR-001) |
| `home.kind` | enum `folder` \| `team` \| `datasource` \| `org` | **server-derived** (FR-006, FR-016) |
| `home.uid` | string | empty for `org` |
| `context.dashboardUID` | string, optional | elevation only: the dashboard the user was viewing (FR-006) |
| `requester.uid` / `requester.id` | string / int | signed-in user. Never client-supplied |
| `justification` | string | required, 1–500 chars after trim (FR-004) |
| `duration` | duration, or `"permanent"` | ≤ effective policy max ≤ instance `max_grant_duration` (FR-022). `"permanent"` only for kind `team` when the team policy has `allowPermanent` |
| `extends` | string, optional | name of the active `AccessGrant` this request extends (Story 8). Same requester, kind, target and level as that grant |
| `crossOrg` | bool | true when the requester isn't a member of this org (FR-035). Kind must be `resource` |
| `summary` | object | approver summary captured at submission (FR-015). See §1.1 |
| `policyRef` | string | name of the `AccessPolicy` that applied at creation (`org-default` or a home policy, or empty = built-in defaults) |
| `requiredApprovals` | int 1\|2 | copied from the policy at creation |

### status

| Field | Type | Notes |
|---|---|---|
| `state` | enum (see state machine) | mirrors the label |
| `approvers` | list of `{userUID, displayName}` | resolved at creation, max 50. Display only. Decisions re-resolve (FR-010) |
| `approverTeams` | list of `{teamUID, name}` | policy teams, display only |
| `decisions` | list of Decision (§2) | unique per `actor.userUID` (the on-call actor appears at most once) |
| `grantRef` | string, optional | name of the AccessGrant (= request name, or the extended grant's name) |
| `announcement` | object, optional | `{contactPointUID, contactPointVersion, slackChannelID, slackMessageTS, interactive bool}` (FR-028) |
| `timeline` | list of `{time, type, actorUID?, channel?, message}` | max 100 entries (FR-034) |
| `createdAt`, `decidedAt`, `endedAt` | time | |

### 1.1 Summary (captured at submission)

`targetTitle`, `folderPath[]` (titles), `description`, `tags[]`, `dashboardCount` and `dashboardTitles[]`
(first 20) for folders, `datasourceType` and `connectionDisplayName` (host name only) for data sources,
`adminHolders[]` (display names), `requesterBasicRole`. **Never** secure JSON fields, URLs with
credentials, database names or user names, and never email addresses (FR-013, FR-014, FR-031).
Shown only through approver views (contracts: `ApproverRequestView`).

### State machine

```text
            create
              │
              ▼
          ┌────────┐ cancel (requester)            ┌───────────┐
          │pending │──────────────────────────────▶│ cancelled │
          └────────┘ target/requester deleted       └───────────┘
            │    │
     deny   │    │ approvals ≥ required (human or on-call)
            ▼    ▼
     ┌────────┐ ┌──────────┐
     │ denied │ │ approved │──── grant ends at endTime ──▶ expired
     └────────┘ └──────────┘──── revoke (approver/org admin/requester) ──▶ revoked
                      │
                      └── target/requester deleted ──▶ revoked (reason recorded)
```

- Terminal: `denied`, `cancelled`, `expired`, `revoked`. Any decide/cancel on a non-`pending` request →
  `409` (FR-012).
- `approved` + kind `team` + permanent: stays `approved`. Its grant has no end, and it can still be revoked.
- **Extension requests**: on approval they don't create a new grant. They move `extends` grant's
  `endTime` by the request's `duration` and then become `expired` together with that grant (their own
  `grantRef` = the extended grant).

### Validation summary (create)

1. Feature enabled (toggle, instance `enabled`, org settings `enabled`), and for elevation org
   `elevationEnabled` (FR-005, FR-036). Cross-org: instance `allow_cross_org_requests` and target org
   `acceptCrossOrg`.
2. Server derives home; supplied home must match (FR-016).
3. Kind allowed by effective policy `allowedKinds` (FR-005).
4. Requester doesn't already hold the level or higher (FR-005). Elevation role > current role.
5. No identical `pending` request (same requester, target, level/role). If one exists → `409` with its name.
6. Duration bounds (FR-022). Rate limits (FR-041).
7. Data source kind supported in this build (research R5).

---

## 2. Decision (embedded in AccessRequest.status.decisions)

| Field | Type | Notes |
|---|---|---|
| `actor.type` | enum `user` \| `oncall` | |
| `actor.userUID` | string | for `user` |
| `actor.displayName` | string | `On-call schedule` for `oncall` |
| `channel` | enum `web` \| `email-link` \| `slack` \| `oncall` | `email-link` = decided on the web after following the email link (query param `?src=email`) |
| `decision` | enum `approve` \| `deny` | |
| `comment` | string, optional, ≤ 500 | |
| `time` | time | |

Rules: actor ≠ requester (FR-008). Actor must be in the re-resolved decider set at the time of decision
(FR-010). A second `approve` by the same actor is a no-op (edge case). `oncall` decisions only from the
on-call evaluator and only within the policy's auto-approve scope (FR-024).

---

## 3. AccessGrant

The access applied for an approved request (research R4). Written only by the Granter.

### spec

| Field | Type | Notes |
|---|---|---|
| `requestName` | string | owning AccessRequest |
| `user.uid` / `user.id` | string / int | grantee |
| `kind`, `target`, `level` / `role` | as in request | |
| `startTime` | time | |
| `endTime` | time or null | null only for permanent team membership |

### status

| Field | Type | Notes |
|---|---|---|
| `state` | enum `active` \| `ended` \| `revoked` | `ended` = expiry. Mirrors the label |
| `applied.permission` | `{resourceKind, resourceUID, grantedLevel, previousLevel?}` | previous **direct user** level on that resource, if any |
| `applied.teamMembership` | `{teamUID, teamID, created bool, permission}` | |
| `applied.orgMembership` | `{orgID, created bool}` | cross-org (FR-035) |
| `applied.basicRole` | `{previous, granted}` | elevation |
| `revert` | `{time, reason: expired\|revoked\|targetDeleted\|requesterRemoved, outcome: reverted\|notRevertedChangedExternally\|targetGone, details[]}` | FR-020, FR-032 |
| `reminderSentAt` | time, optional | Story 8 |
| `extensions` | list of `{requestName, addedDuration, newEndTime}` | Story 8 |

### State transitions

```text
active ──(now ≥ endTime, sweeper)──▶ ended
active ──(revoke)─────────────────▶ revoked
active ──(extension approved)─────▶ active (endTime moved)
```

Revert rule: research R4 ("undo only what is still as the grant set it").

---

## 4. AccessPolicy

Per home approval policy (FR-007, FR-022, FR-024..FR-027, FR-033). Name `<homeKind>-<homeUID>` or
`org-default`. Editable through generic kind CRUD, authorized by research R6.

### spec

| Field | Type | Default | Rules |
|---|---|---|---|
| `home.kind` / `home.uid` | enum / string | — | must match the object name |
| `approvers.users[]` | user UIDs | `[]` | |
| `approvers.teams[]` | team UIDs | `[]` | empty users + teams = Admins of the home |
| `requiredApprovals` | int | 1 | 1 or 2 |
| `defaultDuration` | duration | `1h` | ≤ `maxDuration` |
| `maxDuration` | duration | `4h` | ≤ instance `max_grant_duration`. Save rejected otherwise (Story 2 #4: **reject** chosen over silent cap) |
| `allowPermanent` | bool | false | team homes only |
| `allowedKinds[]` | `resource` \| `team` \| `elevation` | all applicable to the home kind | |
| `autoApprove.kinds[]` / `autoApprove.maxLevel` / `autoApprove.maxRole` | | `resource` up to `Edit`, `elevation` up to `Editor` | can't include Admin elevation. Never applied to cross-org (FR-024) |
| `contactPointUID` | string, optional | | must be an existing Slack contact point in the org (research R11) |
| `onCall` | object, optional | | §4.1 |

### 4.1 onCall

| Field | Type | Notes |
|---|---|---|
| `type` | enum `grafana_irm` \| `pagerduty` \| `opsgenie` \| `custom` | `custom` (and any type not in org `homeAdminOnCallTypes`) settable only by org admins (FR-033) |
| `scheduleID` | string | irm/pagerduty/opsgenie |
| `region` | enum `us` \| `eu` | opsgenie |
| `url` | string | irm base URL or custom endpoint. HTTPS unless `oncall_allow_http`. SSRF-checked at save **and** at dial time |
| `method` | `GET` \| `POST` | custom |
| `emailSelector` | string (JMESPath) | custom. Must compile and evaluate to a list of strings |
| `secure.apiToken` | InlineSecureValue | irm/pagerduty/opsgenie |
| `secure.headers` | map name → InlineSecureValue | custom |

---

## 5. AccessRequestSettings

Org-level settings, singleton `default` per namespace (FR-036, FR-009, FR-035). Only org admins
(`accessrequests.settings:write`) can write. Readable by any org member, because the UI needs to know if
the feature is on.

| Field | Type | Default |
|---|---|---|
| `enabled` | bool | true (instance `enabled` still gates) |
| `elevationEnabled` | bool | true |
| `folderApproversDecideEditorElevation` | bool | true |
| `acceptCrossOrg` | bool | true (instance `allow_cross_org_requests` still gates, default false) |
| `homeAdminOnCallTypes[]` | on-call types | `grafana_irm`, `pagerduty`, `opsgenie` (not `custom`) |

When the object is missing, the defaults apply.

---

## 6. Relationships

```text
AccessRequestSettings (1 per org)
AccessPolicy (0..1 per home) ──applies to──▶ AccessRequest (n)  [via home + folder inheritance]
AccessRequest (1) ──approved──▶ AccessGrant (0..1)      [same name]
AccessRequest(extension) ──extends──▶ AccessGrant (1)
AccessRequest ──announced via──▶ Slack contact point (ngalert receiver, by UID)
AccessGrant ──applied as──▶ managed permission | team membership | org user role | org membership
```

## 7. Non-entity transient state (remotecache, research R13)

| Key | TTL | Purpose |
|---|---|---|
| `ar:create:<orgID>:<userID>:<hour>` | 1h | create rate limit |
| `ar:preview:<userID>:<minute>` | 1m | preview rate limit |
| `ar:slack:sig:<signature>` | 10m | Slack replay protection |
| on-call result (in-process `localcache`) | `oncall_cache_ttl` | per policy name + resourceVersion |
