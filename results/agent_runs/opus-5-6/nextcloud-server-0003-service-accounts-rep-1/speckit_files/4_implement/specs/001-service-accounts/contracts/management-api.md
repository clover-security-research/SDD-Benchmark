# Contract: Management API

Base: `/ocs/v2.php/apps/service_accounts/api/v1`. OCS envelope, JSON. Callers and roles follow the permission table in [plan.md](../plan.md#permissions). Used by the web interface; documented in `openapi.json`.

## Common rules

- Checks run in this order: signed in, password confirmation, no app-password session (writes), access to the account, permission for the operation, input. The confirmation is a check of the server that runs before any code of the app; its reply is the same for every account name.
- **C** marks operations needing password confirmation with the request (strict); **c** needs a recent one.
- Times are Unix timestamps. Secrets appear only in the reply that creates them.

| Status | Meaning |
|---|---|
| 400 | Invalid input; `message` is translated, `error` is a fixed code |
| 403 | Known account, operation not allowed for this person; or confirmation missing |
| 404 | Unknown account, or caller has no access to it (identical) |
| 409 | State changed, e.g. a proposal was replaced |
| 429 | Rate limit |
| 503 | Feature off, for operations that create something |

## Accounts

| Method and path | | Purpose |
|---|---|---|
| `GET /accounts` | | Accounts the caller manages; `?all=true` for admins; paged with `limit`, `offset`, `search`. Returns `{accounts, total}` |
| `POST /accounts` | C | Create: `uid`, `displayName`, `description`, `managers` |
| `GET /accounts/{uid}` | | Details, warnings (`no_active_manager`, `privileged_group`) |
| `PATCH /accounts/{uid}` | c | `displayName`, `description` |
| `PUT /accounts/{uid}/managers` | C | Replace list: `[{type: "user"\|"group", id}]` |
| `PUT /accounts/{uid}/enabled` | c | `{enabled}` |
| `DELETE /accounts/{uid}` | C | Instance admin |

Error codes: `name_taken`, `name_invalid`, `person_required`, `manager_not_eligible`, `disabled_by_admin`, `encryption_unsupported`. For every operation: `invalid_input`, `account_not_found`, `not_permitted`, `app_password_refused`, `impersonation_refused`, `feature_disabled`.

## Access

| Method and path | | Purpose |
|---|---|---|
| `GET /accounts/{uid}/access` | | `{groups, shares}`; shares are items shared directly, with name, owner and permissions |
| `GET /accounts/{uid}/access/group-candidates?search=` | | Groups the caller may add |
| `POST /accounts/{uid}/access/groups` | c | `{groupId}` |
| `DELETE /accounts/{uid}/access/groups/{groupId}` | c | |

`403 group_not_allowed` tells the caller to ask an admin. It is the same for groups that do not exist, so group names cannot be probed. `403 group_privileged` is returned only to instance admins.

## Tokens

| Method and path | | Purpose |
|---|---|---|
| `GET /accounts/{uid}/tokens` | | All credentials, including expired ones |
| `GET /accounts/{uid}/grantable-apps` | | Apps a token of the account can be limited to, for the scope picker |
| `POST /accounts/{uid}/tokens` | C | `name`, `scopes` (list or null), `expires` |
| `POST /accounts/{uid}/tokens/renew` | c | `{ids: [...]}`, 1–500; all or nothing |
| `PATCH /accounts/{uid}/tokens/{id}` | c | `{serverRotation}` |
| `DELETE /accounts/{uid}/tokens/{id}` | c | Revoke |

Token object:

```json
{
  "id": 812, "name": "Copier 3rd floor", "scopes": null,
  "state": "active", "createdBy": "tomasz", "createdAt": 1767000000,
  "expires": 1774776000, "lifetime": 7776000,
  "lastUsed": 1767003600, "lastAddress": "10.4.0.17",
  "deviceName": "Copier 3rd floor", "carriedOver": false,
  "serverRotation": true, "lastRotated": 1767000000, "rotationPending": false
}
```

`createdBy` is `null` for paired devices and carried-over tokens, which no person issued.

Creating returns `{token, account, details}`, where `token` is the secret. `400 expiry_too_long` carries `maxExpires`.

## Pairing codes

| Method and path | | Purpose |
|---|---|---|
| `GET /accounts/{uid}/pairing` | | Latest code: state, `used`, `maxDevices`, `expires`, scopes. Never the code |
| `POST /accounts/{uid}/pairing` | C | `{maxDevices}`; returns `{code, server, account, expires, maxDevices}` |
| `POST /accounts/{uid}/pairing/replace` | C | New code with the previous settings |
| `PUT /accounts/{uid}/pairing/scopes` | C | `{scopes}` for future devices |

Creating while a code is active returns `409 code_active` unless `replace: true` is sent.

## Delivery

| Method and path | | Purpose |
|---|---|---|
| `GET /accounts/{uid}/delivery` | | URL, proposal, affected token ids |
| `PUT /accounts/{uid}/delivery` | C | `{url, excludedTokenIds}` |
| `DELETE /accounts/{uid}/delivery` | c | |
| `POST /accounts/{uid}/delivery/proposal/confirm` | C | `{url}`; must equal the open proposal |
| `DELETE /accounts/{uid}/delivery/proposal` | c | Reject |
| `POST /accounts/{uid}/delivery/test` | c | Synchronous; 5 per 10 minutes and account |
| `GET /accounts/{uid}/delivery/log` | | Paged; `reply` must be rendered as text |

Error codes: `destination_not_approved`, `destination_forbidden`, `url_invalid`, `host_unresolvable`, `delivery_off`.

## Scan to me

| Method and path | | Purpose |
|---|---|---|
| `PUT /accounts/{uid}/scans` | c | `{enabled, groups}`; `groups: null` means everyone |
| `GET /scan-preferences` | | The caller's folder, whether it is shared, opt-out |
| `PUT /scan-preferences` | | `{folder, optOut}`; `folder: null` resets to `/Scans` |

The folder must belong to the caller; received shares are refused with `folder_invalid`, because scans count towards the recipient's storage limit. A folder that is shared with others is saved and answered with `sharedWithOthers: true`. The interface then asks whether to use it and restores the previous folder if the person declines.

## Conversion (instance admin)

| Method and path | | Purpose |
|---|---|---|
| `GET /conversion/{uid}` | | Preview: `allowed`, `reasons`, credentials kept and ended, warnings |
| `POST /conversion/{uid}` | C | `{managers, description}`; checks everything again |

Reasons: `is_admin`, `is_delegated_admin`, `is_group_admin`, `external_backend`, `own_account`, `is_manager`, `already_service_account`, `encryption_unsupported`, `account_not_found`. A refusal is a `409` with the list in `reasons`. An instance admin is reported only as `is_admin`.

## Policies

| Method and path | | Purpose |
|---|---|---|
| `GET /policies` | | Instance and service-account admins; `canChange` tells whether the caller may change them |
| `GET /policies/lifetime-impact?days=` | | Number of tokens that would be shortened |
| `PUT /policies` | C | Instance admin; any subset of the policy keys |

Policy keys: `enabled`, `maxTokenLifetimeDays` (7–365), `managerGroups`, `deliveryEnabled`, `approvedDestinations`.
