# Contract: Management API

**Audience**: Nextcloud web UI (Accounts list, sharing dialog, personal and admin settings) and
third-party clients acting as a manager or administrator.

**Base path**: `/ocs/v2.php/apps/service_accounts/api/v1` (OCS, session or Basic auth, `OCS-APIRequest: true` header, JSON response format as for other OCS APIs).

**Authorization**: Every endpoint runs `ServiceAccountAccessPolicy` before the operation (FR-006).
Allowed actors per endpoint are listed below. Any other user gets `403` and nothing is read or written.

- **Admin**: instance administrator.
- **Delegated**: member of a group in the delegated service-account admin section (FR-047).
- **Manager**: user listed as a manager of the account (FR-006).

Responses use the standard OCS envelope. Errors use the codes below.

## Settings (instance-wide)

| Method | Path | Allowed | Purpose |
|--------|------|---------|---------|
| GET | `/settings` | Admin, Delegated (read) | Feature state, max lifetime, manager policy, delivery switch (FR-041..FR-044) |
| PUT | `/settings` | Admin | Set `enabled`, `maxTokenLifetimeDays` (7..365), `managerGroups`, `deliveryEnabled` |

PUT body:

```json
{
  "enabled": true,
  "maxTokenLifetimeDays": 90,
  "managerGroups": [],
  "deliveryEnabled": true
}
```

Validation: `maxTokenLifetimeDays` between 7 and 365, default 90 (FR-042). `managerGroups` empty
means everyone may be a manager (FR-043).

## Accounts

| Method | Path | Allowed | Purpose |
|--------|------|---------|---------|
| GET | `/accounts?filter=service` | Admin, Delegated | List service accounts (FR-003) |
| POST | `/accounts` | Admin, Delegated | Create (FR-001) |
| GET | `/accounts/{uid}` | Admin, Delegated, Manager | Settings, managers, state |
| PUT | `/accounts/{uid}` | Admin, Delegated, Manager | Update description, Scan to me, delivery address |
| POST | `/accounts/{uid}/disable` | Admin, Delegated, Manager | Disable; refuses all tokens (FR-011) |
| POST | `/accounts/{uid}/enable` | Admin, Delegated, Manager | Re-enable; does not restore revoked tokens (FR-011) |
| DELETE | `/accounts/{uid}` | Admin, Delegated | Delete account, tokens, codes and log (FR-038) |
| POST | `/accounts/convert` | Admin | Convert an existing account (FR-040) |

POST `/accounts` body:

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Scanners on the loading dock",
  "managers": [
    { "type": "user", "id": "alice" }
  ]
}
```

Rules:

- `uid` follows the normal Nextcloud user ID rules. Must not exist.
- `managers` has at least one entry of `type` `user` (FR-001). Entries of `type` `group` are allowed. Each manager must pass the `managerGroups` policy (FR-043).
- No password field is accepted. The response never includes a password (FR-002).

Response `201`: the account object (see below). The managers receive a notification (US1 scenario 1).

POST `/accounts/convert` body:

```json
{
  "uid": "scanner",
  "managers": [
    { "type": "user", "id": "alice" }
  ]
}
```

Rules: at least one manager (FR-040). The account keeps files, shares, groups and app passwords. The password hash is removed. The conversion is written to the admin audit log.

Account object:

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Scanners on the loading dock",
  "state": "active",
  "managers": [{ "type": "user", "id": "alice", "displayName": "Alice" }],
  "scanToMe": { "enabled": false, "policy": "everyone", "groups": [] },
  "delivery": { "address": null, "setBy": null, "setByType": null, "setAt": null, "nextRotationAt": null },
  "createdAt": 1798000000,
  "createdBy": "admin"
}
```

## Managers and group membership

| Method | Path | Allowed | Purpose |
|--------|------|---------|---------|
| POST | `/accounts/{uid}/managers` | Admin, Delegated, Manager | Add user or group manager (FR-045 audit) |
| DELETE | `/accounts/{uid}/managers/{type}/{id}` | Admin, Delegated, Manager | Remove manager; last user manager is refused or triggers notification (FR-039) |
| GET | `/accounts/{uid}/groups` | Admin, Delegated, Manager | Group memberships |
| POST | `/accounts/{uid}/groups` | Admin, Delegated, Manager | Add to group (FR-005) |
| DELETE | `/accounts/{uid}/groups/{gid}` | Admin, Delegated, Manager | Remove from group (FR-005) |

Group picker: the groups returned by the existing sharee search for groups, so the same groups
are offered as for sharing (FR-005, US2 scenario 4). Non-managers get `403` (US2 scenario 3).

## Tokens

| Method | Path | Allowed | Purpose |
|--------|------|---------|---------|
| GET | `/accounts/{uid}/tokens` | Admin, Delegated, Manager | List (FR-009) |
| POST | `/accounts/{uid}/tokens` | Admin, Delegated, Manager | Issue (FR-007, FR-008) |
| POST | `/accounts/{uid}/tokens/{id}/renew` | Admin, Delegated, Manager | Renew (FR-010) |
| DELETE | `/accounts/{uid}/tokens/{id}` | Admin, Delegated, Manager | Revoke immediately (FR-010) |
| POST | `/accounts/{uid}/tokens/{id}/rotate` | Integration holding a token of the account | Rotate its own token (FR-012) |

POST `/accounts/{uid}/tokens` body:

```json
{
  "name": "CI export job",
  "scope": null,
  "expiryDays": 30
}
```

Rules:

- `scope` null means "everything this account can reach" (spec assumptions, existing scope picker). Otherwise the existing `TokenScopes` shape is used.
- `expiryDays` is capped at `maxTokenLifetimeDays`. A request above the maximum is capped, and the response contains `expiryCapped: true` (spec US3 scenario 6).

Response `201`:

```json
{
  "id": 42,
  "name": "CI export job",
  "token": "<shown once>",
  "scope": null,
  "createdBy": "alice",
  "createdAt": 1798000000,
  "expires": 1805776000,
  "expiryCapped": false
}
```

The `token` value is returned only in this response (FR-008). Later list responses omit it.

Token list item (FR-009):

```json
{
  "id": 42,
  "name": "CI export job",
  "scope": null,
  "createdBy": "alice",
  "createdAt": 1798000000,
  "expires": 1805776000,
  "lastUsedAt": 1798100000,
  "lastIp": "192.0.2.10",
  "deviceName": null,
  "expired": false
}
```

Rotate (integration): authenticated with the integration's own token. Returns a new token value
with a new lifetime and invalidates the old one (FR-012, US5 scenario 8). The response shape is
the same as issue. The rotation is recorded in account activity.

## Pairing codes

| Method | Path | Allowed | Purpose |
|--------|------|---------|---------|
| GET | `/accounts/{uid}/pairing-codes` | Admin, Delegated, Manager | Show active code state (no code value) |
| POST | `/accounts/{uid}/pairing-codes` | Admin, Delegated, Manager | Create code (FR-014) |
| POST | `/accounts/{uid}/pairing-codes/replace` | Admin, Delegated, Manager | Replace used-up or expired code (FR-017) |

POST body:

```json
{ "deviceLimit": 1 }
```

`deviceLimit` is 1 to 50, default 1 (FR-014). Response `201` returns the 6-digit `code` once and
`expiresAt` (7 days). The code is not returned again (FR-014 storage rule).

Replace: `409` if the current code is still active (FR-017 scope).

## Delivery

| Method | Path | Allowed | Purpose |
|--------|------|---------|---------|
| PUT | `/accounts/{uid}/delivery` | Admin, Delegated, Manager, Integration (token of the account) | Set delivery address (FR-021, FR-028) |
| DELETE | `/accounts/{uid}/delivery` | Admin, Delegated, Manager | Clear address; stops rotation |
| POST | `/accounts/{uid}/delivery/test` | Admin, Delegated, Manager | Send sample payload, no rotation (FR-025) |
| GET | `/accounts/{uid}/delivery/log` | Admin, Delegated, Manager, Integration | Delivery log (FR-026) |

PUT body: `{ "address": "https://scanner-hub.example.internal/token" }`.

Log entry:

```json
{
  "time": 1798100000,
  "trigger": "rotation",
  "address": "https://scanner-hub.example.internal/token",
  "httpStatus": 204,
  "durationMs": 182,
  "responseExcerpt": ""
}
```

`responseExcerpt` is at most 4 KB (FR-026). Local network addresses are allowed (FR-027).

## Activity and audit

Managers receive activity entries for the events in FR-046. Admin audit entries follow FR-045.
Neither has a separate endpoint; both use the existing activity and audit views.

## Errors

| Status | Code | When |
|--------|------|------|
| 400 | `invalid_input` | Validation failure (no user manager, lifetime out of range, bad URL) |
| 403 | `forbidden` | Actor not allowed (checked before any change) |
| 404 | `not_found` | Account, token or code does not exist for this account |
| 409 | `conflict` | Replace while code still active; convert of a non-convertible account |
| 422 | `delivery_failed` | Test delivery failed; body includes the log entry |
