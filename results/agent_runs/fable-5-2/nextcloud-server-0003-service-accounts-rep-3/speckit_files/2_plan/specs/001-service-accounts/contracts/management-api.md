# Contract: Management API (people)

OCS API of the `service_accounts` app, used by the settings pages. Base path:

```text
/ocs/v2.php/apps/service_accounts/api/v1
```

Standard OCS envelope and `OCS-APIRequest: true` header. The generated `apps/service_accounts/openapi.json` is the authoritative schema once implemented; this document fixes behaviour.

## Rules that apply to every route

1. **People only.** The request must come from a browser session. A request authenticated with an app password or service token, or whose account is a service account, gets `404`.
2. **Check first.** The role check runs before any lookup or change.
3. **No existence leak.** "Not allowed" and "does not exist" both return `404` with the same body, for accounts, tokens, pairing codes, delivery settings and logs. Identifiers are always resolved inside the account in the path; a token id that belongs to another account is `404`.
4. **Re-confirmation.** Routes marked 🔒 require password confirmation in the same request (`#[PasswordConfirmationRequired(strict: true)]`), as creating an app password does.
5. **Feature off.** Routes marked ⏻ return `403` with `message: "Service accounts are turned off"` while the feature is off. Unmarked routes keep working.
6. **No secrets.** A token secret or pairing code appears only in the response of the route that creates it.

Roles: **A** instance admin, **S** service-account admin (includes A), **M** manager of the account in the path (A is always allowed where M is).

## Accounts

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `GET /accounts` | any person | | S: all accounts. Others: accounts they manage (empty list if none). |
| `POST /accounts` | S | 🔒 ⏻ | Body `uid`, `displayName`, `description`, `managers: [{type: "user"\|"group", id}]`. `400` if the name is invalid or taken, if no manager is an individual user, or if a manager is not eligible. `201` with the account. |
| `GET /accounts/{uid}` | S, M | | Account details (below). |
| `PUT /accounts/{uid}` | S | | Body `displayName?`, `description?`. |
| `PUT /accounts/{uid}/managers` | S | 🔒 ⏻ | Body `managers`. `400` if no individual user remains or a manager is not eligible. |
| `PUT /accounts/{uid}/enabled` | M | | Body `enabled: bool`. Disabling is always allowed. Enabling: ⏻; `403` for a manager when an admin disabled the account. |
| `GET /accounts/convert/{uid}` | A | ⏻ | Preview for conversion: groups, number of app passwords, blocking reasons. |
| `POST /accounts/convert` | A | 🔒 ⏻ | Body `uid`, `description`, `managers`. `400` with reasons if the account is an administrator, holds delegated administration, is a group admin, or is not in the instance's own account database. |

Deleting a service account uses the existing account deletion (Accounts list, provisioning API, `occ user:delete`), which is limited to instance admins for service accounts. There is no route that turns a service account back into a personal account.

**Account object**

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Handhelds in hall 3",
  "enabled": true,
  "disabledBy": null,
  "converted": false,
  "managers": [{ "type": "user", "id": "tomasz", "displayName": "Tomasz" }],
  "hasIndividualManager": true,
  "scanToMe": { "enabled": false, "recipients": "everyone", "groups": [] },
  "defaultScope": null,
  "canManage": true
}
```

`canManage` tells the page whether the caller is a manager (S who are not managers see the account but none of the sub-resources below).

## Tokens

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `GET /accounts/{uid}/tokens` | M | | All credentials that can act as the account, including paired and carried-over ones and expired ones still renewable. |
| `POST /accounts/{uid}/tokens` | M | 🔒 ⏻ | Body `name`, `scopes: string[] \| null` (null = everything), `expiresInDays?`. An expiry beyond the maximum is capped; the response sets `capped: true`. `201` with the token and `secret`. |
| `POST /accounts/{uid}/tokens/{id}/renew` | M | ⏻ | Expiry = now + the token's lifetime, capped by the current maximum. Secret unchanged. Works for expired tokens still listed. |
| `DELETE /accounts/{uid}/tokens/{id}` | M | | Revokes at once, including a secret waiting for delivery. |

**Token object**

```json
{
  "id": 4711,
  "name": "CI export job",
  "scopes": null,
  "createdBy": "tomasz",
  "createdAt": 1798243200,
  "expiresAt": 1806019200,
  "state": "active",
  "lastUsed": 1798329600,
  "lastIp": "203.0.113.7",
  "deviceName": null,
  "paired": false,
  "carriedOver": false,
  "lastRotatedAt": null
}
```

`state` is `active` or `expired`. The creation response adds `"secret": "…"` and `"capped": false`.

## Pairing codes

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `GET /accounts/{uid}/pairing-code` | M | | Current or most recent code without the code itself: state, expiry, devices allowed and paired, scope. |
| `POST /accounts/{uid}/pairing-code` | M | 🔒 ⏻ | Body `devices` (1–50, default 1), `scopes: string[] \| null`. Ends any active code. `201` with the state and `code` (6 digits). |
| `POST /accounts/{uid}/pairing-code/replace` | M | 🔒 ⏻ | New code with the settings of the last one. |
| `DELETE /accounts/{uid}/pairing-code` | M | | Cancels the active code. |

`state`: `active`, `completed`, `used_up`, `expired`, `replaced`, `cancelled`.

## Access

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `GET /accounts/{uid}/access` | M | | `shares` (folders shared directly with the account: path, owner, permissions), `groups` (the account's groups), `addableGroups` (groups the caller may add). |
| `POST /accounts/{uid}/groups` | M | ⏻ | Body `groupId`. `403` unless the group is in the caller's `addableGroups`. |
| `DELETE /accounts/{uid}/groups/{groupId}` | M | | Any group the account is in. |

`addableGroups` contains only groups the caller is a member of, that the instance allows sharing with, and that are neither the administrators group, a group with delegated administration rights, nor a group used by the service-account policies. Instance admins change groups without these limits from the Accounts list.

## Delivery

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `GET /accounts/{uid}/delivery` | M | | `url`, `setBy`, `setAt`, `proposal: {url, tokenId, tokenName, proposedAt} \| null`, `pending` (number of secrets waiting). |
| `PUT /accounts/{uid}/delivery` | M | 🔒 ⏻ | Body `url`. `400` with `reason` `not_https`, `destination_needs_approval`, `invalid_url`. `403` when delivery is turned off instance-wide. |
| `DELETE /accounts/{uid}/delivery` | M | | Removes the URL and drops pending deliveries. |
| `POST /accounts/{uid}/delivery/confirm` | M | 🔒 ⏻ | Makes the proposal the delivery URL after re-checking the destination rule. |
| `DELETE /accounts/{uid}/delivery/proposal` | M | | Rejects the proposal. |
| `POST /accounts/{uid}/delivery/test` | M | ⏻ | Sends the test payload to the confirmed URL now. Returns the log entry. Limited to 5 per 5 minutes per caller. `400` if there is no confirmed URL. |
| `GET /accounts/{uid}/delivery/log?limit=&offset=` | M | | Newest first. |

**Log entry**: `{ id, time, kind: "rotation"|"test", tokenId, url, status, error, durationMs, excerpt }`. `excerpt` is plain text and never contains a secret.

## Scan to me

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `PUT /accounts/{uid}/scan-to-me` | M | ⏻ (when enabling) | Body `enabled`, `recipients: "everyone" \| "groups"`, `groups: string[]`. |
| `GET /scan/folder` | any person | | The caller's Scans folder. |
| `PUT /scan/folder` | any person | | Body `path`. `400` if the folder is not inside the caller's own files, was shared with them, or is on external storage. |

## Policies

| Method and path | Role | Flags | Behaviour |
|---|---|---|---|
| `GET /policies` | A | | All values of FR-073. S receive only `enabled`, `maxTokenLifetimeDays` and `managerGroups`, read-only. |
| `PUT /policies` | A | 🔒 | Any subset of `enabled`, `maxTokenLifetimeDays` (7–365), `managerGroups`, `deliveryEnabled`, `deliveryAllowedHosts` (`host:port`), `badgeNumberAdminManaged`, `scanMaxSizeMb`, `scanFormats`. Lowering the lifetime shortens existing expiries in the same request and returns `shortenedTokens`. |

## Additions to existing APIs

| Where | Change |
|---|---|
| `provisioning_api` user data (`GET /cloud/users/details`, `GET /cloud/users/{id}`) | New fields `serviceAccount: bool` and `serviceAccountDescription: string`; new filter for service accounts in the users search. |
| `provisioning_api` `PUT /cloud/users/{id}` | `password` is refused for a service account; group admins and the account itself cannot edit a service account; `badge_number` is an editable field subject to the admin-managed policy and uniqueness. |
| Sharee search (`GET /apps/files_sharing/api/v1/sharees`) | User results for service accounts carry `isServiceAccount: true` and the description as `subline`. |
| Capabilities | `service_accounts: { enabled, "scan-to-me": bool, "max-token-lifetime-days": int }`. |
