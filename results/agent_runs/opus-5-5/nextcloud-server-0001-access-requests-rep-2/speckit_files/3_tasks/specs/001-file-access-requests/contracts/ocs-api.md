# Contract: OCS API — Access Requests

**Base**: `/ocs/v2.php/apps/files_sharing/api/v1`. Controllers use `#[ApiRoute]` attributes and
`OCSController`. Responses use the standard OCS envelope (`ocs.meta`, `ocs.data`). Request and
response types are declared in `ResponseDefinitions.php` (`FilesSharingAccessRequest`, …), and
`apps/files_sharing/openapi.json` is regenerated (`composer run openapi`).

All endpoints return `503 {"error":"disabled"}` when `access_requests_enabled = false` (FR-032).
Logged-in endpoints need a session or app password with scope `TokenScopes::FILES_SHARING`
(the existing scope).

## Types

```ts
type Level = 'view' | 'edit' | 'edit_share'
type RequesterType = 'user' | 'email' | 'federated'
type PublicStatus = 'pending' | 'approved' | 'declined' | 'withdrawn' | 'expired' | 'undeliverable'

// Deciders only. Never returned to requesters.
interface FilesSharingAccessRequest {
  id: number
  fileId: number
  requesterType: RequesterType
  requesterId: string          // uid / email / Cloud ID
  requesterName: string
  requesterAvatarUrl: string | null // local: core avatar route; federated: data: URL of the stored PNG; email: null (placeholder)
  verified: boolean
  requestedLevel: Level
  maxGrantableLevel: Level     // FR-014 cap for the calling decider
  message: string | null       // raw text; clients must render it as text
  isUpgrade: boolean           // linked to an existing share (US3)
  createdAt: number
  expiresAt: number
}

interface FilesSharingAccessRule {
  id: number
  folderId: number
  kind: 'group' | 'domain'
  value: string
  displayValue: string         // group display name / domain
  creatorUid: string
  creatorDisplayName: string
  active: boolean              // false when lapsed (FR-024)
  createdAt: number
}
```

---

## Requester endpoints (logged-in local user)

### `POST /access-requests`
`#[NoAdminRequired] #[UserRateLimit(limit: 20, period: 3600)]`

Body: `{ fileId: number, level: Level, message?: string }`, or `{ shareId: string, level: Level, message?: string }` for an upgrade (US3).

| Status | Body (`ocs.data`) | When |
|---|---|---|
| 201 | `{ status: 'pending', requestId: number }` | Always for an inaccessible or unknown `fileId` (identical for all IDs, FR-002). |
| 200 | `{ status: 'already_has_access', redirect: string }` | The user can already open the item and, for a new request, holds ≥ the requested level (spec edge case). |
| 400 | `{ error: 'invalid_level' \| 'message_too_long' }` | Validation. |
| 400 | `{ error: 'invalid_share' }` | Upgrade: `shareId` is not a share whose recipient is the caller. Only the caller's own shares are considered, so this is not an oracle. |
| 409 | `{ error: 'already_being_decided' }` | Replace attempted while a decision is in progress. |
| 429 | – | Rate limited. |

`requestId` is returned only to the requester. It replaces any open request (FR-006).

### `GET /access-requests/mine?fileId={id}`
Returns `{ request: { id, status: PublicStatus, requestedLevel, decidedLevel?, createdAt } | null }`.
It is used by the request page to show the pending state and **Withdraw**. It returns `null` when no
own request exists, for every ID.

### `DELETE /access-requests/{id}`
Withdraw your own open request (FR-029). 200 `{status:'withdrawn'}`. 404 if the request is not the
caller's or is not open. Dismisses notifications and invalidates links.

---

## Decider endpoints

### `GET /access-requests?fileId={id}`
`#[NoAdminRequired]`. Returns pending requests for the item:
`{ requests: FilesSharingAccessRequest[], canManageRules: boolean }`.
Returns **403** unless the caller passes `DeciderService::assertDecider` for `fileId` (FR-019). The
caller can already see the item, so this does not enumerate.

### `POST /access-requests/{id}/decision`
`#[NoAdminRequired]`. This endpoint is also the target of the notification actions.

Body: `{ action: 'approve' | 'decline', level?: Level, note?: string, via?: 'notification' | 'sidebar' }`.
`level` defaults to `min(requestedLevel, maxGrantableLevel)`. The "Approve as View only" action
sends `level: 'view'`.

| Status | Body | When |
|---|---|---|
| 200 | `{ status: 'approved', level: Level, shareId: string }` / `{ status: 'declined' }` | Decision applied. |
| 403 | `{ error: 'not_a_decider' }` | Decider check failed (US2-AS3). The request stays pending. |
| 400 | `{ error: 'level_not_allowed' }` | `level` > requested or > the decider's own permissions (US2-AS5). |
| 409 | `{ error: 'already_decided', status: PublicStatus, decidedByName: string }` | Lost the race or the request is closed (US2-AS4, FR-018). |
| 410 | `{ error: 'share_gone' }` | Upgrade: the linked share was deleted. The request is closed (US3-AS3). |
| 410 | `{ error: 'item_gone' }` / `{ error: 'requester_gone' }` | Item deleted or trashed, or requester disabled or deleted. The request is closed as expired. |
| 422 | `{ error: 'policy', message: string }` | `IShareManager` refused (localized message). The request stays pending. |

### Rules (US6)

- `GET /access-requests/rules?folderId={id}` → `{ rules: FilesSharingAccessRule[] }`. 403 for
  non-deciders, 404 `{error:'rules_disabled'}` when rules are disabled.
- `POST /access-requests/rules` — body `{ folderId, kind: 'group'|'domain', value }`. 201 returns the
  rule. 400 `invalid_value` / `not_a_folder` / `not_member_of_group` / `kind_disabled`. 403
  `not_a_decider`. 409 `duplicate`.
- `DELETE /access-requests/rules/{id}`. Any decider of the rule's folder may delete it. 200 or 403.
- `GET /access-requests/rules/groups?folderId={id}` → the caller's own groups
  (`{ groups: {id, displayName}[] }`) for the picker (US6-AS1).

---

## Capabilities

`files_sharing.Capabilities` gets this addition (logged-in and public):

```json
"files_sharing": {
  "access_requests": {
    "enabled": true,
    "email": true,
    "federated": true,
    "rules": true
  }
}
```

These are static admin flags only and reveal nothing about items.
