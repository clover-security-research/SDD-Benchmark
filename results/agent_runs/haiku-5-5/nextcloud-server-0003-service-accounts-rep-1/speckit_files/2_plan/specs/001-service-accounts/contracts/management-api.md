# Contract: Management API (human users)

**Feature**: `001-service-accounts` | **Consumers**: the "Service accounts" settings section, the account page, and the Users list in `apps/settings`.

**Base path**: `/ocs/v2.php/apps/service_accounts/api/v1`. All responses use the OCS envelope already used across Nextcloud (`ocs.meta`, `ocs.data`). Requests need the `OCS-APIRequest: true` header and a session or a basic/app-password credential of a **human** user.

## Authorization (applies to every endpoint)

The checks below run before the operation (AGENTS.md). Denied calls return the error codes listed, and no state changes.

| Caller | Allowed |
|--------|---------|
| Instance administrator | Everything in this contract, including delete, re-enable and convert |
| Service-account administrator (group delegation, FR-006) | Create and list all service accounts. Not disable, not issue tokens or codes, unless also a manager. |
| Manager of the account (user, or member of a manager group) | Tokens, pairing codes, groups, delivery URL, Scan to me, disable. Not delete, not re-enable, not change managers. |
| Any other user | Refused |
| Any service-account token | Refused for every endpoint in this contract (FR-014, research R6) |

## Error codes

| HTTP | `ocs.data.error` | When |
|------|------------------|------|
| 403 | `forbidden` | Caller is not allowed (see table above) |
| 404 | `not_found` | Account, token, code or group does not exist, or the caller may not know it exists |
| 409 | `account_disabled` | Action refused because the account is disabled (User Story 4 AS3) |
| 409 | `badge_in_use` | Badge number belongs to another person (FR-030) |
| 422 | `lifetime_exceeds_maximum` | Requested expiry is beyond the instance maximum; message states the maximum (User Story 2 AS6) |
| 422 | `manager_required` | Removing the last manager (data-model rule) |
| 422 | `delivery_url_invalid` | Not an http(s) URL with a host, or over 2048 characters |

## Service accounts

### `GET /accounts`

List service accounts the caller may see (all for administrators and service-account administrators; managed accounts for managers).

Query: `filter` (optional, `all|enabled|disabled`), `search` (optional, matches uid, display name).

Response `data.accounts[]`:

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Scanners in hall 3",
  "enabled": true,
  "managers": [{ "type": "user", "id": "alice" }],
  "tokenCount": 2,
  "pairedDeviceCount": 1,
  "deliveryConfigured": true,
  "scanEnabled": false
}
```

### `POST /accounts`

Create a service account. Caller: administrator or service-account administrator. Body:

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Scanners in hall 3",
  "managers": [{ "type": "user", "id": "alice" }]
}
```

Rules: `managers` must contain at least one entry (FR-001). The account gets an unusable password. Success returns `201` with the account. A manager receives a notification.

### `GET /accounts/{uid}`

Account page data: settings, managers, tokens (see "Tokens"), pairing codes, groups, delivery state, Scan to me settings, legacy app passwords. Caller: manager, administrator.

### `PUT /accounts/{uid}`

Change `displayName` and `description`. Caller: manager, administrator.

### `POST /accounts/{uid}/disable` and `POST /accounts/{uid}/enable`

Disable: manager or administrator (FR-036). Enable: administrator only. Disabling rejects every token and pairing code of the account immediately (SC-004). The response includes `rejectedTokens` (count).

### `DELETE /accounts/{uid}`

Instance administrator only (FR-037). Removes the account's tokens, codes and delivery log. Returns `204`.

### `POST /accounts/{uid}/convert`

Administrator only (FR-038). Converts an existing ordinary local account. Body: `{ "managers": [{ "type": "user", "id": "alice" }] }`. Returns `200` with the account. Files, shares, group memberships and app passwords are kept; the password is removed.

## Managers

### `PUT /accounts/{uid}/managers`

Replace the manager list. Caller: manager, administrator (adding or removing managers requires an existing manager or administrator; a manager cannot make themselves an administrator, FR-005). Body: `{ "managers": [ ... ] }`. Refused with `422 manager_required` if the list is empty.

## Groups

### `GET /groups/picker`

Groups offered by the sharing dialog (the same source, FR-004). Query: `search`. Caller: manager, administrator.

### `PUT /accounts/{uid}/groups`

Replace group membership. Body: `{ "groups": ["Warehouse Hall 3"] }`. Caller: manager, administrator. Other users are refused (User Story 5 AS4). Returns `200`.

## Tokens

### `GET /accounts/{uid}/tokens`

Each entry (FR-009):

```json
{
  "id": 42,
  "name": "CI export job",
  "scope": "files:read",
  "createdBy": "alice",
  "createdAt": "2026-12-24T09:00:00Z",
  "expiresAt": "2027-03-24T09:00:00Z",
  "lastUsedAt": "2026-12-24T10:12:00Z",
  "lastIp": "10.0.4.12",
  "deviceName": null,
  "kind": "manual",
  "legacy": false
}
```

`legacy` is `true` for converted app passwords with no expiry (FR-039). `deviceName` is set for paired tokens. The token value is never included.

### `POST /accounts/{uid}/tokens`

Issue a token (FR-007). Body:

```json
{ "name": "CI export job", "scope": { "scopes": ["files:read"] }, "lifetimeDays": 30 }
```

`scope` omitted means "Everything this account can reach". `lifetimeDays` must be 1 to the instance maximum (7–365 configured; default 90). Response `201`:

```json
{ "id": 42, "name": "CI export job", "expiresAt": "2027-01-23T09:00:00Z", "token": "<shown once>" }
```

The `token` value is returned only in this response (FR-008). Later reads never include it.

### `POST /accounts/{uid}/tokens/{id}/renew`

Sets `expiresAt` to now + the token's lifetime (FR-010). Returns the new `expiresAt`.

### `DELETE /accounts/{uid}/tokens/{id}`

Revokes the token immediately and removes it (FR-010). Returns `204`.

## Pairing codes

### `POST /accounts/{uid}/pairing-codes`

Create a code (FR-015). Body: `{ "devices": 1 }` (1 to 50, default 1). Response `201`:

```json
{ "id": 7, "code": "482913", "devicesAllowed": 1, "expiresAt": "2027-01-01T09:00:00Z" }
```

The code is returned only in this response (FR-020). Creating a code replaces the previous active code, which is no longer accepted (User Story 3 AS5).

### `GET /accounts/{uid}/pairing-codes`

Lists codes with `state`, `devicesAllowed`, `devicesPaired`, `wrongAttempts`, `expiresAt`. The code value is never included.

### `POST /accounts/{uid}/pairing-codes/{id}/replace`

Replaces a used-up or expired code with a new one in one action (FR-020). Returns the new code as in create.

## Delivery and Scan to me

### `PUT /accounts/{uid}/delivery`

Set or clear the delivery URL (FR-021). Body: `{ "url": "https://scanner-hub.example.internal/tokens" }` or `{ "url": null }`. Writes an activity entry and an audit entry (User Story 6 AS1).

### `POST /accounts/{uid}/delivery/test`

Send a sample payload now (FR-024). Returns the logged attempt (see `GET .../delivery/log`).

### `GET /accounts/{uid}/delivery/log`

Query: `limit` (default 50, max 200). Each entry: `attemptedAt`, `url`, `trigger`, `httpStatus`, `durationMs`, `responseExcerpt` (at most 4 KB), `outcome` (FR-025).

### `PUT /accounts/{uid}/scan`

Turn Scan to me on or off and choose audience (FR-028). Body: `{ "enabled": true, "audience": "groups", "groups": ["Ward B"] }`. `audience` is `all` (default) or `groups`.

## Badge numbers

### `PUT /users/{uid}/badge`

Set or clear the badge number of a person (FR-030). Caller: the person themselves or an administrator. Body: `{ "badge": "0042871" }`. Duplicate returns `409 badge_in_use`.

## Instance settings (administrator)

### `GET /admin/settings` and `PUT /admin/settings`

Fields: `enabled` (feature on or off, FR-042), `deliveryEnabled` (FR-042), `maxTokenLifetimeDays` (7–365, default 90, FR-013). Turning the feature off stops creation of accounts, tokens and codes; existing tokens keep working (spec Assumptions).

## Notes for implementers

- Responses for pairing failures are defined in `device-api.md`, not here.
- Every write that changes access or credentials is recorded in the activity log of the account and its managers (FR-043) and in the administrator audit log (FR-044).
