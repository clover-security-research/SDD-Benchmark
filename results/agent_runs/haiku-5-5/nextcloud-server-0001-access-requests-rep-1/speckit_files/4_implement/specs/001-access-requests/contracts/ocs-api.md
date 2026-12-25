# Contract: Logged-in OCS API for Access Requests

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

Endpoints for a logged-in Nextcloud user, mounted under `/ocs/v2.php/apps/files_sharing/api/v1/accessrequests`. They use the standard OCS envelope (`ocs.meta`, `ocs.data`), `OCS-APIRequest: true` header and CSRF rules of the existing `files_sharing` OCS controllers (for example `ShareAPIController`). Each action checks its permission in the service layer before any state change (AGENTS.md).

Public and email endpoints are in [public-pages.md](./public-pages.md) and [email-decision-links.md](./email-decision-links.md).

## Common types

- `token`: 32-character request identifier (data-model `AccessRequest.token`).
- `level`: one of `view`, `edit`, `edit_share`. Maps to permissions: `view` = 1, `edit` = 15 for folders or 3 for files, `edit_share` = edit + 16.
- `status`: one of `pending`, `approved`, `declined`, `withdrawn`, `expired`.

## 1. Create a request (logged-in local user)

`POST /accessrequests/{fileId}`

**Auth**: logged-in user, `#[NoAdminRequired]`, `#[UserRateLimit]` (recommended, not in spec; see R-8 for the public limit).

**Body**:

| Field | Type | Required | Rules |
|---|---|---|---|
| `level` | string | yes | `view`, `edit`, or `edit_share`. |
| `message` | string | no | At most 1,000 characters (FR-009). |

**Checks (in order, before any write)**:
1. Master switch on (FR-042). Otherwise `403`.
2. Item exists and is not in trash (FR-005). Otherwise `404` with message "This item no longer exists".
3. Item is not on external or group storage (FR-006). Otherwise `422` with "Ask the folder administrator".
4. Requester does not already have sufficient access (Edge Cases). Otherwise `409` with `alreadyHasAccess: true`. The client then shows the item normally.
5. Level is allowed (FR-008).

**Success** `200`: the new request (see response shape below). Previous pending request for the same requester and item is withdrawn (FR-010).

**Errors**: `403`, `404`, `409`, `422`, `429` (rate limit, if applied).

## 2. Get the request card for an item

`GET /accessrequests/{fileId}/card`

Returns the card data for the logged-in user (FR-002): item name, type, owner display name and avatar, containing folder path relative to the owner's files, size, last-modified date, thumbnail URL (256 px, or null for type icon), and whether the user may already request.

**Success** `200`:

```json
{
  "fileId": 123,
  "name": "Q3 plan.docx",
  "type": "file",
  "owner": {"uid": "lukas", "displayName": "Lukas", "avatarUrl": "..."},
  "folderPath": "Projects/2026",
  "size": 48213,
  "mtime": 1798000000,
  "thumbnailUrl": "/core/preview?fileId=123&x=256&y=256",
  "canRequest": true,
  "pendingRequest": null
}
```

`pendingRequest` is the current request for this user and item, if any, in the shape of section 4.

## 3. Withdraw a request

`DELETE /accessrequests/{token}`

**Auth**: logged-in user who is the requester of the request.

**Checks**: request is `pending` (FR-012). Requester identity matches the session user.

**Success** `200`: request with `status: withdrawn`. Deciders' notifications for it are dismissed (FR-012).

**Errors**: `403` (not requester), `404` (unknown token), `409` (not pending; body includes current `status`).

## 4. List requests for an item (Files sidebar, decider view)

`GET /accessrequests/{fileId}`

**Auth**: logged-in user with Share permission on the item, or the owner (FR-019). Checked in the service before the query.

**Query**: `status` (optional filter, default `pending`).

**Success** `200`:

```json
{
  "requests": [
    {
      "token": "…32 chars…",
      "status": "pending",
      "requester": {"type": "email", "id": "counsel@example.org", "displayName": "Ana Counsel", "avatarUrl": null},
      "level": "edit",
      "message": "For the Q3 review",
      "createdAt": "2026-12-20T10:00:00+00:00",
      "expiresAt": "2027-01-19T10:00:00+00:00",
      "canDecide": true,
      "allowedLevels": ["view", "edit"],
      "decision": null
    }
  ]
}
```

`allowedLevels` contains the requested level and any lower level (spec User Story 2, scenario 3). `decision` is filled for decided requests and names the decider (FR-023).

## 5. Decide a request (signed-in decider)

`POST /accessrequests/{token}/decision`

**Auth**: signed-in user. The service checks, before any write, that the user has Share permission on the item at this moment (FR-028, FR-020). Owner is always a decider.

**Body**:

| Field | Type | Required | Rules |
|---|---|---|---|
| `action` | string | yes | `approve` or `decline`. |
| `level` | string | for approve | Must be the requested level or lower (FR-022). |
| `note` | string | no | Only for decline. At most 1,000 characters. |

**Behavior**:
- `approve`: creates the share (or upgrades the existing share for FR-014), sets `approved`, notifies the requester (FR-032), records activity and audit (FR-044, FR-045).
- `decline`: sets `declined`, notifies the requester (FR-032), records activity and audit.
- First decision wins. Later attempts return `409` with the current status and the name of the decider (FR-023).

**Success** `200`: updated request, including `share` (share ID and level) for approvals.

**Errors**: `403` (no Share permission now, FR-020; US2 scenario 6), `404`, `409` (already decided, expired or withdrawn; body includes current `status` and `decidedBy`), `422` (level above requested, or unknown level), `502` (share refused by sharing policy, spec Edge Cases; request stays pending, body carries the policy explanation for the decider).

## 6. Auto-approve rules on a folder

`GET /accessrequests/folders/{folderId}/rules`: list rules. Any decider of the folder may read them (FR-039).

`POST /accessrequests/folders/{folderId}/rules`: add a rule.

Body: `kind` (`group` or `email_domain`), `value`. Group rules require the caller to be a member of the group (spec Assumptions). Email domains are lower-cased.

Success `201` with the rule. Errors `403` (not a decider or not a group member), `409` (duplicate), `422` (invalid value or kind).

`DELETE /accessrequests/folders/{folderId}/rules/{ruleId}`: remove a rule. Any decider of the folder may remove it (FR-039). Success `200`. Later matching requests are no longer auto-approved (US6 scenario 4).

## Response shape: AccessRequest

```json
{
  "token": "…32 chars…",
  "fileId": 123,
  "status": "pending",
  "requester": {"type": "local|email|federated", "id": "…", "displayName": "…", "avatarUrl": null},
  "level": "view|edit|edit_share",
  "message": "…",
  "decision": null,
  "share": null,
  "createdAt": "…",
  "decidedAt": null,
  "expiresAt": "…",
  "statusUrl": "/index.php/apps/files_sharing/accessrequest/status/{token}"
}
```

`statusUrl` is the same identifier as every other link (FR-033).

## Events emitted (consumers listed)

| Event | Emitted by | Consumers |
|---|---|---|
| `AccessRequestCreatedEvent` | service on create | notifier (deciders, FR-029), mailer (deciders, requester confirmation, FR-031), activity (FR-044), audit (FR-045) |
| `AccessRequestDecidedEvent` | service on approve/decline | notifier and mailer (requester, FR-032), activity, audit, notification dismissal for other deciders (US2 scenario 4) |
| `AccessRequestWithdrawnEvent` | service on withdraw or replacement | notification dismissal (FR-012), activity, audit |
| `AccessRequestExpiredEvent` | expiry job | notifier and mailer (requester, FR-015, US5 scenario 3), activity, audit |
| `AccessRuleChangedEvent` | rules service on add/remove | activity (FR-044), audit (FR-045) |

Every consumer is registered in `apps/files_sharing/appinfo/info.xml` or `Application::register()`. The AGENTS.md rule to verify all consumers applies to these events.
