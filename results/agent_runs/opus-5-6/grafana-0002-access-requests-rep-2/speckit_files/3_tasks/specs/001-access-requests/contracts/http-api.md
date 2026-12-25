# Contract: HTTP API

JSON over `/api`. Errors use Grafana's `errutil` shape (`message`, `messageId`, `statusCode`). With the toggle, instance switch or org setting off, creating and deciding return 404; reading history and revoking still work. Handlers carry swagger annotations.

"Sign-in" means an interactive human user. Service accounts, API keys, anonymous and public-dashboard viewers get 403 (FR-003).

## Requests: `/api/access-requests`

| Method and path | Who | Purpose |
|---|---|---|
| `GET /preview?kind=&uid=&ownerOrgId=&contextDashboardUid=` | sign-in | What the page needs before a request exists |
| `POST /` | sign-in | Create, or return the existing pending one |
| `GET /{uid}` | requester, eligible approver, org admin | View |
| `GET /?state=&role=requester\|approver&page=&perpage=` | sign-in | Inbox |
| `POST /{uid}/decision` | eligible approver | Approve or deny |
| `POST /{uid}/revoke` | eligible approver, org admin | End a grant early |
| `POST /{uid}/cancel` | requester | Cancel while pending |
| `POST /{uid}/effects/{id}/keep` | org admin | Keep a service account or token past the end |
| `POST /integrations/slack/actions` | signature only | See [slack.md](slack.md) |

`ownerOrgId`, not `orgId`: the latter switches the caller's org (research R11). `kind` is a target kind from the data model.

### Preview, 200

```json
{
  "target": {"kind": "dashboard", "uid": "abc", "title": "Payments latency"},
  "ownerOrg": null,
  "askedDisplayNames": ["Jonas Berg"],
  "notifiesSlack": true,
  "options": {"levels": ["View", "Edit", "Admin"], "defaultDurationSeconds": 14400, "maxDurationSeconds": 28800, "permanentAllowed": false},
  "pendingRequestUid": null,
  "warnings": ["role_managed_by_idp"],
  "unavailable": null
}
```

- Cross-org: `target` has only `kind`; `ownerOrg` has only `name`; `askedDisplayNames` is null.
- `unavailable` is a reason code: `already_has_access`, `team_externally_managed`, `role_reset_every_request`, `elevation_disabled`, `kind_not_allowed`.
- Nonexistent target, disabled feature, disallowed cross-org and unlicensed data source permissions all return the **same** 404 body.

### Create

```json
{"kind": "dashboard", "uid": "abc", "level": "View", "durationSeconds": 3600, "permanent": false,
 "justification": "Paged for checkout errors", "ownerOrgId": null, "contextDashboardUid": null,
 "homeKind": null, "homeUid": null, "extendsRequestUid": null}
```

- 201 created; 200 with the existing request if one is pending. The response is the requester view and may already be `approved` (on call).
- 400: bad level, justification or duration, permanent not allowed, kind not allowed, supplied home does not match.
- 404: as preview. 409: already has equal or higher access. 429: rate limited, with `Retry-After`.

### Views

Two separate response types built by separate functions, so a field cannot leak by omission. Property tests assert the exact key set.

**Requester view**: `uid`, `view: "requester"`, `kind`, `target` (kind, title; title omitted for cross-org until approved), `ownerOrgName` (cross-org), `level`, `durationSeconds`, `permanent`, `justification`, `state`, `created`, `expiresAt`, `askedDisplayNames`, `notifiesSlack`, `grant` (`status`, `startsAt`, `endsAt`), `timeline`, `canCancel`, `canExtend`, `notice` (for example, nobody else can decide). `targetUrl` appears only while the grant is active.

**Approver view**: the above plus `requester` (name, login, email), `resource` (folder path, description, tags; dashboard count and up to 50 titles; data source type, URL, database, user), `adminHolders` (name, login, email), `notificationDestinations`, `approvals` (`required`, `received`), `canDecide`, `cannotDecideReason`, `canRevoke`. Org admins also get `effects`.

The timeline shows a requester decision authors by display name only. Everyone else gets 404 from `GET /{uid}`.

### Decision

`{"decision": "approve", "comment": "", "via": "email"}`; `via` is optional and only `email` is accepted, otherwise the channel is `web`.

- 200 with the approver view. 403: own request, or no longer eligible. 404: not visible. 409: already decided, with the current state. Repeating one's own identical decision returns 200 with no effect.

## Policies: `/api/access-policies`

| Method and path | Who |
|---|---|
| `GET /{homeKind}/{homeUID}` | standing Admin on the home, org admin |
| `PUT /{homeKind}/{homeUID}` | same; org default: org admin |
| `DELETE /{homeKind}/{homeUID}` | same; falls back to the inherited policy |
| `POST /{homeKind}/{homeUID}/test-oncall` | same |
| `POST /{homeKind}/{homeUID}/verify-slack` | same; org admin if elevation is enabled |
| `GET`, `PUT /settings` | org admin |

`homeKind` is `folder`, `team`, `datasource` or `org` (UID `default`). Holding `accesspolicies:write` lets a call reach the handler; standing access is then checked.

```json
{"approvers": [{"kind": "team", "uid": "t1"}], "requiredApprovals": 2,
 "maxDurationSeconds": 14400, "defaultDurationSeconds": 7200, "allowedKinds": ["resource", "role"],
 "allowPermanent": false, "contactPointUid": "cp1", "elevation": "enabled",
 "onCall": {"type": "pagerduty", "settings": {"scheduleId": "P123", "region": "us"}, "secureFields": {"apiKey": true}, "secureSettings": {"apiKey": "…"}},
 "version": 3}
```

- `secureSettings` is write-only. Reads return `secureFields` booleans. Omitting a stored secret keeps it, unless type or destination changed: then 400.
- Reads add `source` (`own`, `inherited`, `default`, `builtin`), `inheritedFrom`, `slackState`, `warnings` (`too_few_approvers`, `contact_point_missing`, `elevation_suspended`).
- 400 above the ceiling includes `maxAllowedSeconds`. 403 for a contact point the caller cannot view. 409 on a stale `version`.
- `test-oncall` returns `{"status": 200, "emails": [...], "body": "…", "truncated": false}`: body up to 4 KiB, never headers. 429 above 10 per minute. A stored secret is used only if type and destination equal those saved.
- Settings: `{"enabled": true, "roleElevationEnabled": true}`.
