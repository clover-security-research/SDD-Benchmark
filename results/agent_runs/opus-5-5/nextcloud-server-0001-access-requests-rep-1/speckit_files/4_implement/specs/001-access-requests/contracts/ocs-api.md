# Contract: OCS API (logged-in users and admins)

Base: `/ocs/v2.php/apps/files_sharing/api/v1/access-requests` (routes declared with
`#[ApiRoute]` on `OCA\Files_Sharing\Controller\AccessRequestAPIController` and
`AccessRequestSettingsController`). All responses use the OCS envelope; `OCS-APIRequest: true`
required. Response types are declared in `apps/files_sharing/lib/ResponseDefinitions.php` and
exported to `apps/files_sharing/openapi.json` (`composer run openapi`).

Common types:

```text
AccessLevel     = "view" | "edit" | "edit_share"
RequesterType   = "local" | "email" | "federated"
RequestStatus   = "unverified" | "pending" | "approved" | "declined" | "withdrawn" | "expired" | "closed"

FilesSharingAccessRequest = {
  id: int, fileId: int, itemName: string, itemType: "file" | "folder",
  requester: { type: RequesterType, id: string, displayName: string, avatarUrl: string|null },
  requestedLevel: AccessLevel, message: string|null,
  status: RequestStatus, createdAt: int,
  isUpgrade: bool, currentLevel: AccessLevel|null,      # upgrade / partial auto-approval
  previousDecline: { at: int, note: string|null } | null,
  allowedLevels: AccessLevel[],                          # for the calling decider (FR-017/018)
  decidedBy: { type: "user"|"rule", displayName: string, ruleCreator: string|null } | null,
  decidedLevel: AccessLevel|null
}
```

Errors are OCS errors with HTTP status; `message` is translated and safe to show.

## Requester endpoints

### `GET /item/{fileId}` — request card data (FR-001, FR-002, FR-005)

`#[NoAdminRequired]`, `#[UserRateLimit(limit: 60, period: 600)]`.

- `200 { state: "requestable", itemName, itemType, owner: { id, displayName }, levels: AccessLevel[], pending: { id, requestedLevel, message, createdAt } | null }`
- `200 { state: "has_access" }` → client redirects to `/f/{fileId}` (US1-6)
- `200 { state: "ask_admin" }` → group folder / external storage visible to the caller (R4)
- `200 { state: "unavailable" }` → unknown, trashed, unsupported, disabled — identical body in all cases.

Never returns path, size, mtime, preview or share list.

### `POST /` — create or replace a local request (FR-007, FR-010)

`#[NoAdminRequired]`, `#[UserRateLimit(limit: 20, period: 3600)]`.
Body: `{ fileId: int, level: AccessLevel, message?: string, upgradeShareId?: string }`

- `201 { request: FilesSharingAccessRequest }` (`status` is `pending` or `approved` if a group rule
  granted everything requested)
- `400` invalid level / message too long / level already held
- `404 { state: "unavailable" }` same as the card for ineligible items
- `403` feature disabled

### `DELETE /{id}` — withdraw own request (FR-030)

`#[NoAdminRequired]`. `200` on `pending → withdrawn`; `404` if not the caller's request; `409` if no
longer pending.

## Decider endpoints

All re-run the decider check (R5) and caps (R6) on every call; the requester can never decide
(FR-023).

### `GET /?fileId={fileId}` — pending requests for an item (sidebar, US2-3)

`200 { requests: FilesSharingAccessRequest[] }`; `403` if the caller is not a decider (no data).

### `POST /{id}/approve` — approve (FR-016 – FR-021)

Body or query: `{ level?: AccessLevel, source?: "notification" | "sidebar" | "api" }`
(`level` defaults to the requested level — notification "Approve"). Query parameters are accepted
because notification action links carry no body.

- `200 { request, shareId }`
- `403` not a decider / level above caller's cap / caller is the requester
- `409 { answeredBy: string }` already decided (FR-021)
- `422 { reason: string }` share policy refused; request stays pending (FR-019)
- `410` upgrade share removed → request closed (US4-3)

### `POST /{id}/decline`

Body: `{ note?: string (≤ 1000), source? }` → `200 { request }`; same `403`/`409` as approve.

## Auto-approve rules (US6)

### `GET /rules?folderId={id}` → `200 { rules: [{ id, kind: "group"|"domain", value, displayName, creator: { id, displayName }, createdAt }] }`

### `POST /rules` — body `{ folderId: int, kind: "group"|"domain", value: string }`

- `201 { rule }`; `400` invalid domain/group; `403` not a decider, not in the group, or rules
  disabled; `409` duplicate.

### `DELETE /rules/{ruleId}` → `200`; `403` if the caller is not a current decider of the folder.

## Admin settings (US7)

`OCA\Files_Sharing\Controller\AccessRequestSettingsController`, admin only (no
`#[NoAdminRequired]`), `#[PasswordConfirmationRequired]` on writes.

### `GET /settings` → `200 { enabled: bool, allowEmail: "" | "yes" | "no", allowFederated: "" | "yes" | "no", rulesEnabled: bool, expiryDays: int, remoteAllowlist: string[], effective: { email: bool, federated: bool } }`

### `PUT /settings` — any subset of the writable fields above

`200` with the full settings object; `400 { field, message }` for out-of-range expiry (1–90) or an
invalid allowlist entry.

## Capability

`GET /ocs/v2.php/cloud/capabilities` → `files_sharing.access_requests`:

```json
{ "enabled": true, "email": true, "federated": false, "rules": true }
```
