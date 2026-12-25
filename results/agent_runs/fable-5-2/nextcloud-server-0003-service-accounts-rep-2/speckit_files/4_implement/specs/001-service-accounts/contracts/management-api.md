# Contract: Management API (signed-in people)

OCS, base `/ocs/v2.php/apps/service_accounts/api/v1`. JSON in and out, `OCS-APIRequest: true`.
The generated `apps/service_accounts/openapi.json` is the authoritative schema once implemented; this document
fixes routes, roles and behaviour.

## Rules for every route in this document

- The caller is a person with a browser session. Requests authenticated as a service account are refused with
  403 before the controller runs, whatever the token's scope.
- The role is checked first, against the account named in the path. If the caller may not see the account, or a
  token, code or log entry does not belong to that account, the answer is **404** with the same body as for an
  object that does not exist.
- Routes marked **PC** require recent password confirmation (`#[PasswordConfirmationRequired]`).
- While the feature is switched off, routes that issue or widen access answer 403 `feature_disabled`; reading
  and revoking keep working.
- Secrets (`token`, `code`) appear only in the response of the request that created them.

Roles: **A** instance admin · **SA** service-account admin (includes A) · **M** eligible manager of the
account · **A/M** either.

Errors use the OCS envelope with a stable `data.error` string, for example `manager_required`,
`manager_not_allowed`, `lifetime_too_long`, `group_not_allowed`, `destination_not_allowed`, `not_convertible`.

## Accounts

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/accounts` | SA: all · others: those they manage | | List `Account` |
| POST | `/accounts` | SA | | Create. Body `uid`, `displayName`, `description`, `managers: {users: string[], groups: string[]}`. 400 if no individual user is named or a manager is not allowed; 409 if `uid` exists |
| GET | `/accounts/{uid}` | SA, M | | `Account` with `access`, `managers`, `destination`, `pairingCode`, `scanToMe` |
| PUT | `/accounts/{uid}` | SA | | Change `displayName`, `description` |
| PUT | `/accounts/{uid}/managers` | SA | PC | Replace the manager list; same validation as create |
| POST | `/accounts/{uid}/disable` | SA, M | | Disable. Recorded as disabled by admin (SA) or by manager |
| POST | `/accounts/{uid}/enable` | A always · SA, M only if a manager disabled it | PC | Re-enable |
| DELETE | `/accounts/{uid}` | A | PC | Delete the account and everything belonging to it |
| POST | `/accounts/convert` | A | PC | Body `uid`, `managers`, `confirm: true`. 400 `not_convertible` with `reason` (`administrator`, `delegated_role`, `self`, `not_local`, `already_service_account`) |

`Account`: `uid`, `displayName`, `description`, `enabled`, `disabledBy` (`manager`\|`admin`\|null),
`converted`, `managerCount`, `tokenCount`, `nextExpiry`.

## Access

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/accounts/{uid}/access` | A/M | | `groups: {id, displayName, removable}[]`, `shares: {id, path, owner, permissions}[]` |
| GET | `/accounts/{uid}/access/groups/available` | A/M | | Groups the caller may add: for M only groups the caller belongs to; never administrative groups |
| POST | `/accounts/{uid}/access/groups` | A/M | PC | Body `groupId`. 403 `group_not_allowed` if not in the list above |
| DELETE | `/accounts/{uid}/access/groups/{groupId}` | A/M | | M only for groups the caller belongs to |

## Tokens

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/accounts/{uid}/tokens` | A/M | | List `Token`, including legacy credentials |
| POST | `/accounts/{uid}/tokens` | A/M | PC | Body `name`, `scopes` (list or null = everything), `expiresInDays`. 400 `lifetime_too_long` beyond the maximum. Response `Token` plus `token` (secret, once) |
| POST | `/accounts/{uid}/tokens/{id}/renew` | A/M | PC | Expiry = now + the token's lifetime, capped by the current maximum. Works for tokens expired less than 30 days |
| DELETE | `/accounts/{uid}/tokens/{id}` | A/M | | Revoke at once, including any pending rotation |

`Token`: `id`, `name`, `scopes`, `createdBy`, `createdAt`, `expiresAt`, `lastUsed`, `lastAddress`,
`deviceName`, `legacy`, `expired`, `rotationPending`.

## Pairing codes

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/accounts/{uid}/pairing-code` | A/M | | Current code's state: `state` (`active`\|`used_up`\|`expired`\|`replaced`\|`none`), `expiresAt`, `maxDevices`, `devicesPaired`. Never the code |
| POST | `/accounts/{uid}/pairing-code` | A/M | PC | Body `maxDevices` (1–50, default 1), `scopes`. Retires the previous code. Response includes `code` (6 digits, once) |
| DELETE | `/accounts/{uid}/pairing-code` | A/M | | Retire the current code |

## Delivery

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/accounts/{uid}/destination` | A/M | | `url`, `setBy`, `setAt`, `pending: {url, registeredByToken, at}\|null` |
| PUT | `/accounts/{uid}/destination` | A/M | PC | Body `url`. 400 `destination_not_allowed` with `reason` (`scheme`, `internal_address`, `unresolvable`, `delivery_disabled`). Discards pending secrets |
| POST | `/accounts/{uid}/destination/approve` | A/M | PC | Makes the pending URL active after re-checking it |
| DELETE | `/accounts/{uid}/destination/pending` | A/M | | Reject the pending URL |
| DELETE | `/accounts/{uid}/destination` | A/M | | Remove; discards pending secrets |
| POST | `/accounts/{uid}/destination/test` | A/M | | Sends the sample message to the active URL only. 5 per 10 minutes per account (429) |
| GET | `/accounts/{uid}/delivery-log` | A/M | | `limit`, `offset`. Entries: `id`, `time`, `host`, `kind`, `tokenId`, `status`, `error`, `durationMs`, `responseExcerpt` |

## Scan to me (account side)

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/accounts/{uid}/scan-to-me` | A/M | | `enabled`, `groups` (null = everyone), `availableOnInstance` |
| PUT | `/accounts/{uid}/scan-to-me` | A/M | PC | Body `enabled`, `groups`. 403 if switched off instance-wide |

## Personal settings (any signed-in person, about themselves)

| Verb | Path | Behaviour |
|---|---|---|
| GET | `/me/scan-to-me` | `optedOut`, `folderId`, `folderPath`, `badge`, `badgeEditable` |
| PUT | `/me/scan-to-me` | Body `optedOut`, `folderId`. 400 `folder_not_allowed` unless the folder is inside the person's own files and creatable |
| PUT | `/me/badge` | Body `badge`. 403 unless the admin allows self-editing; 409 `badge_taken` |

## Instance settings

| Verb | Path | Role | PC | Behaviour |
|---|---|---|---|---|
| GET | `/policies` | SA | | All policy values of data-model.md |
| PUT | `/policies` | A | PC | Partial update; values validated against their ranges |
| GET | `/delivery-hosts` | SA | | Approved hosts |
| POST | `/delivery-hosts` | A | PC | Body `host`, `allowHttp` |
| DELETE | `/delivery-hosts/{id}` | A | PC | |
| PUT | `/badges/{userId}` | A | PC | Body `badge` (empty to clear). 409 `badge_taken`; 400 for service accounts |

## Changes to existing APIs

- Provisioning API user data (`AUserDataOCSController::getUserData`) gains `serviceAccount: bool` and
  `serviceAccountDescription: string|null`; `GET /cloud/users/details` gains the filter value used by the
  *Service accounts* entry of the Accounts list.
- Sharee search rows of type user (`Files_SharingShareeUser`) gain `isServiceAccount: bool` and, for service
  accounts, `shareWithDescription` holding the description. Search restrictions are unchanged.
- Setting a password for a service account through any existing route fails the same way it does for a
  backend that cannot change passwords.
