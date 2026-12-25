# Contract: Management API (people)

OCS API of the `service_accounts` app, used by the account page, the Accounts list and the admin section.

Base: `/ocs/v2.php/apps/service_accounts/api/v1` · JSON · `OCS-APIRequest: true`.

## Rules that apply to every route in this file

1. **Caller**: a signed-in person. A request authenticated as a service account is refused with `403` before anything else (FR-006).
2. **Authorisation before action**: the caller's role for the addressed account is resolved first. Routes addressed by token, code or log id load that object, take its account, and check that account (FR-005). A caller without a role gets `404` for the account, so its existence is not revealed.
3. **Roles**: `admin` = instance admin; `sa-admin` = member of a group the *Service accounts* admin section is delegated to; `manager` = eligible manager of the account.
4. **Confirm** = the route requires password re-confirmation, the same as creating an app password (FR-007).
5. **Feature off**: creating accounts, tokens and pairing codes answers `403`; reading, revoking, disabling and deleting keep working.
6. Secrets (`token`, `code`) appear only in the response of the request that created them.
7. Scoped app passwords cannot reach these routes (the app cannot be granted as a whole and the routes name no scope).

Errors: `400` invalid input (message says which field), `403` not allowed, `404` unknown or not visible, `409` conflict (name taken, badge taken), `412` password confirmation missing, `429` rate limit.

## Accounts

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts` | admin, sa-admin: all · manager: own | | List accounts with managers. |
| `POST /accounts` | admin, sa-admin | yes | Create. Body: `uid`, `displayName`, `description`, `managers[]` (`{type: "user"\|"group", id}`; at least one user). `409` if the name exists in any account source. |
| `GET /accounts/{uid}` | admin, sa-admin, manager | | Details. |
| `PUT /accounts/{uid}` | admin, sa-admin, manager | | Change `displayName`, `description`. |
| `PUT /accounts/{uid}/managers` | admin, sa-admin | yes | Replace the manager list; at least one user. |
| `POST /accounts/{uid}/disable` | admin, sa-admin, manager | | Disable. Records the role of the caller. |
| `POST /accounts/{uid}/enable` | a role at least as high as the one that disabled (manager < sa-admin < admin) | yes | Enable. `403` otherwise. |
| `DELETE /accounts/{uid}` | admin | yes | Delete the account. |
| `POST /accounts/convert` | admin | yes | Body: `uid`, `managers[]`, `confirm: true`. `400` with reason if not eligible (FR-074). |

Account object:

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Copiers in hall 3",
  "enabled": true,
  "disabledBy": null,
  "converted": false,
  "managers": [{"type": "user", "id": "anna", "displayName": "Anna", "eligible": true}],
  "role": "manager",
  "scan": {"enabled": false, "recipientGroups": null},
  "delivery": {"url": null, "setBy": null, "setAt": null, "pending": null}
}
```

## Tokens

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/tokens` | admin, sa-admin, manager | | List every credential, legacy ones included. Answers `{tokens, grantableApps}`, see below. |
| `POST /accounts/{uid}/tokens` | admin, manager | yes | Issue. Body: `name`, `scopes` (`null` = everything, else list as in the app-password picker), `scanPermission` (default false), `expiresInDays` (1…instance maximum). Response adds `token` once. |
| `PUT /tokens/{id}` | admin, manager | yes | Change `name`, `scopes`, `scanPermission`, `autoRotate`. |
| `POST /tokens/{id}/renew` | admin, manager | yes | Expiry = now + lifetime, capped at the maximum. Possible up to 30 days after expiry. `POST` only; links in notifications open the page and do nothing else. |
| `DELETE /tokens/{id}` | admin, sa-admin, manager | | Revoke: unusable at once and removed. |

Token object (never contains the value):

```json
{
  "id": 41,
  "name": "Copier hall 3",
  "scopes": null,
  "scanPermission": true,
  "createdBy": "anna",
  "createdAt": 1798761600,
  "expiresAt": 1806537600,
  "expired": false,
  "lastUsedAt": 1798848000,
  "lastUsedFrom": "203.0.113.7",
  "deviceName": "Copier hall 3",
  "legacy": false,
  "autoRotate": true,
  "rotation": "none"
}
```

`rotation` is `none`, `pending` (new value awaiting delivery) or `handover` (old and new both valid).

The list response carries the tokens and the apps a token of this account can be limited to as a whole, sorted by name, so the scope picker can offer them:

```json
{
  "tokens": [{"id": 41, "name": "Copier hall 3"}],
  "grantableApps": [{"id": "spreed", "name": "Talk"}]
}
```

`POST /accounts/{uid}/tokens` answers the token object plus `token`; `PUT /tokens/{id}` and `POST /tokens/{id}/renew` answer the token object; `DELETE /tokens/{id}` answers an empty object. `PUT /tokens/{id}` changes only the fields that are sent; sending `scopes: null` means everything.

## Pairing codes

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/pairing-code` | admin, sa-admin, manager | | State of the newest code (no code value). |
| `POST /accounts/{uid}/pairing-code` | admin, manager | yes | Create. Body: `devices` (1–50, default 1), `scopes`, `scanPermission`. Response adds `code` once. Cancels an older active code. `replace: true` copies devices, scopes and permission from the previous code. |
| `DELETE /accounts/{uid}/pairing-code` | admin, sa-admin, manager | | Cancel the active code. |

```json
{"id": 7, "state": "active", "devices": 2, "paired": 0, "failed": 0, "expiresAt": 1799366400, "scopes": null, "scanPermission": false, "createdBy": "anna"}
```

## Access (groups and shares)

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/access` | admin, sa-admin, manager | | Groups of the account and items shared directly with it (name, type, owner, permissions). |
| `GET /accounts/{uid}/groups/available?search=` | admin, manager | | Groups the caller may add. Manager: groups they are a member of and the instance allows sharing with. Never the admin group or a group holding a delegated admin section. |
| `POST /accounts/{uid}/groups` | admin, manager | yes | Body: `groupId`. Checked against the same rule as the picker; refused otherwise (FR-015, FR-016). |
| `DELETE /accounts/{uid}/groups/{groupId}` | admin, manager | | Remove from a group. |

## Delivery

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `PUT /accounts/{uid}/delivery` | admin, manager | yes | Body: `url`. Validated (see [delivery-webhook.md](./delivery-webhook.md)); `400` with reason if not permitted. Discards pending deliveries for the old address. |
| `POST /accounts/{uid}/delivery/confirm` | admin, manager | yes | Body: `url` (must equal the pending request). Validated again. |
| `DELETE /accounts/{uid}/delivery/pending` | admin, manager | | Reject a pending request. |
| `DELETE /accounts/{uid}/delivery` | admin, manager | | Remove the address; pending deliveries are discarded. |
| `POST /accounts/{uid}/delivery/test` | admin, manager | | Send a test message now; returns the log entry. Limited to 5 per account per hour (`429`). |
| `GET /accounts/{uid}/delivery/log?limit=&offset=` | admin, sa-admin, manager | | Attempts with time, destination, token id, status, duration and cleaned excerpt. |

## Scan to me settings

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `PUT /accounts/{uid}/scan` | admin, manager | yes | Body: `enabled`, `recipientGroups` (`null` = everyone, else group ids). |

## Instance settings

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /settings` | admin, sa-admin | | All settings. |
| `PUT /settings` | admin, sa-admin | yes | `maxTokenLifetimeDays` (7–365), `managerGroups`, `scanMaxSizeMb`, `badgeSelfEdit`. Sending `enabled`, `deliveryEnabled` or `approvedDestinations` needs `admin` (FR-078). |

`approvedDestinations` entries: `{"scheme": "http"|"https", "host": "hub.site.example", "port": 8443}`; host is an exact name or address, no wildcards.

## Personal settings of every person

| Method and path | Caller | Purpose |
|---|---|---|
| `GET /scan-preferences` | any person | `{folder, optOut, folderSharedWithOthers, badge, badgeEditable}` |
| `PUT /scan-preferences` | any person | Body: `folder`, `optOut`. `400` if the folder is not inside the person's own storage. |
| `GET /badges/{uid}` | admin | `{badge}` of that person, `null` if they have none. Used by the account edit dialog. |
| `PUT /badges/{uid}` | admin; the person themself if *badge self edit* is on | Body: `badge`. `409` if another person has it. |
| `DELETE /badges/{uid}` | same | Remove the badge number. |

## Changes to existing APIs

| API | Change |
|---|---|
| `GET /ocs/v2.php/cloud/users/details`, `…/users/{id}` | User details gain `isServiceAccount: bool`. |
| Provisioning API writes on a service account | Only instance admins; setting a password is refused for everyone; adding to the admin group, a delegated group, or as group admin is refused. |
| `GET /ocs/v2.php/apps/files_sharing/api/v1/sharees` | User results gain `isServiceAccount: bool`; for service accounts `subline` is the description. Search restrictions unchanged. |
| Capabilities | `service_accounts: {enabled, scanToMe, maxTokenLifetimeDays}`. |
