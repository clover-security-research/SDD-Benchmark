# Contract: Management API (OCS)

Base: `/ocs/v2.php/apps/service_accounts/api/v1`. All requests need the `OCS-APIRequest: true` header. Responses use the standard OCS envelope. The caller is an authenticated user (session or token), and the **AccessGuard** runs before any data access.

Roles: **admin** = instance admin or member of a group delegated the *Service accounts* section. **manager** = direct or group manager of that account. A caller that is neither gets `403`, and unknown accounts get `404` for managers but `403` for non-managers, so existence does not leak.

A service token may not call the token, group or account endpoints (FR-013); it can only use the integration endpoints in [delivery-webhook.md](./delivery-webhook.md) and [scan-api.md](./scan-api.md).

## Accounts

| Verb / path | Who | Purpose |
|---|---|---|
| `GET /accounts` | admin: all, manager: own | List. Query `search`, `limit`, `offset`. |
| `POST /accounts` | admin | Create. Body: `uid`, `displayName`, `description`, `managers: [{type: "user"\|"group", id}]`. |
| `GET /accounts/{uid}` | admin, manager | Details, state, managers, scan settings, delivery config. |
| `PUT /accounts/{uid}` | admin, manager | Update display name, description, scan settings (`scanEnabled`, `scanGroups`). |
| `PUT /accounts/{uid}/managers` | admin | Replace managers. At least one user. |
| `POST /accounts/{uid}/disable`, `POST /accounts/{uid}/enable` | admin, manager | Reject or accept all tokens. |
| `DELETE /accounts/{uid}` | admin | Delete the account and its feature data. |
| `POST /accounts/{uid}/convert` | admin | Body: `managers`. Converts the existing user `uid` in place. |

Errors for `POST /accounts` and convert:
- `400` no user manager, a manager that is an admin or violates policy, a name that collides with a user or group, or invalid fields.
- `403` caller is not an admin or the feature is off.
- `409` the account is already a service account.
- On convert only: `400` target is an administrator.

## Tokens

| Verb / path | Who | Purpose |
|---|---|---|
| `GET /accounts/{uid}/tokens` | admin, manager | List all credentials, including legacy ones. |
| `POST /accounts/{uid}/tokens` | admin, manager | Body: `name`, `scope` (default null means full access), `expiresInDays`. Returns the secret once. |
| `POST /accounts/{uid}/tokens/{id}/renew` | admin, manager | Expiry becomes now plus lifetime. Allowed after expiry while the record exists. |
| `DELETE /accounts/{uid}/tokens/{id}` | admin, manager | Revoke at once. |
| `GET /renew/{signedToken}` (web page, POST to confirm) | manager | One-click renewal from the expiry mail. |

Token list item:

```json
{
  "id": 12, "name": "CI export job", "scope": null,
  "createdBy": "tomasz", "createdAt": 1766565000,
  "expiresAt": 1774341000, "lastUsed": 1766600000, "lastIp": "203.0.113.7",
  "deviceName": null, "legacy": false
}
```

Create response additionally includes `"secret": "<shown once>"`.

Errors:
- `400` `expiresInDays` is above the maximum token lifetime or below 1, or the scope is invalid.
- `403` the feature is off, or the caller is a service token.
- `404` unknown token for this account.

## Groups

| Verb / path | Who | Purpose |
|---|---|---|
| `GET /accounts/{uid}/groups` | admin, manager | Current memberships and the groups the caller may add (managers: only their own groups, never `admin`). |
| `POST /accounts/{uid}/groups` | admin, manager | Body: `groupId`. |
| `DELETE /accounts/{uid}/groups/{groupId}` | admin, manager | |

Errors: `403` group is `admin`, or the manager is not a member of the group. Each change is written to activity and to the audit log.

## Pairing codes (manager side)

| Verb / path | Who | Purpose |
|---|---|---|
| `GET /accounts/{uid}/pairing` | admin, manager | Current code state (never the code). |
| `POST /accounts/{uid}/pairing` | admin, manager | Body: `devices` (1–50, default 1). Returns the 6-digit code once, with `expiresAt`. |
| `POST /accounts/{uid}/pairing/replace` | admin, manager | New code with the same device count. The old code becomes invalid. |

Errors: `400` for devices outside 1–50.

## Policy and metrics

| Verb / path | Who | Purpose |
|---|---|---|
| `GET /settings`, `PUT /settings` | admin | `enabled`, `maxTokenLifetimeDays` (7–365), `managerGroups`, `deliveryEnabled`, `internalDeliveryHosts`. |
| `GET /metrics` | admin | The SC-012 values. |

A lowered maximum shortens existing longer-lived tokens (research R17), and the response states how many were shortened.

## Personal files setting (core app `files`)

`PUT /ocs/v2.php/apps/files/api/v1/scans-folder` with body `path`. The path must be a writable folder of the caller. An empty value resets to the default. It lives in `apps/files` because the setting is part of Files settings.

## Capabilities

`service_accounts` entry in `OCP\Capabilities`: `{enabled, maxTokenLifetimeDays, pairing: true, delivery: bool, scanToMe: true}`.
