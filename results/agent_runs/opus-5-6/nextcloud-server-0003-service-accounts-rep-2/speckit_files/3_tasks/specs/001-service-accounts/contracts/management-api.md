# Contract: Management API

For signed-in people. Base path `/ocs/v2.php/apps/service_accounts/api/v1`, usual OCS envelope and `OCS-APIRequest: true` header. The OpenAPI file is generated from the controllers.

## Common rules

- Sessions opened with an app password or service token get `403` (FR-007).
- An account or item the caller may not see gets `404`, exactly like one that does not exist (FR-006).
- **PC** = strict password confirmation in the same request.
- Invalid input gets `400` with a translated `message` and a fixed `reason`.
- Everything except settings and disabling returns `403 feature_disabled` while the feature is off.

**Roles**: **A** instance admin, **S** service-account admin, **M** eligible manager of this account. *S* includes only what is listed, not the rights of *M*.

## Accounts

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `GET /accounts` | A, S: all. M: own | | List, with `limit`, `offset`, `search` |
| `POST /accounts` | A, S | yes | Create: `accountName`, `displayName`, `description`, `managers[]` |
| `GET /accounts/{uid}` | A, S, M | | Details. S gets no scopes, URL or groups |
| `PUT /accounts/{uid}` | A, M | | Display name, description, default scope |
| `PUT /accounts/{uid}/managers` | A, S, M | yes | Replace the list. S must not add themselves or a group they are in |
| `POST /accounts/{uid}/disable` | A, M | | |
| `POST /accounts/{uid}/enable` | A; M only if a manager disabled it | | |
| `DELETE /accounts/{uid}` | A | yes | |
| `POST /conversions` | A | yes | `userId`, `managers[]`, `acknowledged: true` |

Reasons: `named_manager_required`, `manager_not_allowed`, `account_name_taken`, `encryption_requires_password`. For conversion also `is_admin`, `is_group_admin`, `is_delegated_admin`, `is_self`, `external_backend`, `already_service`.

The managers response includes `tokensOfFormerManagers`, so the interface can offer *Revoke* (FR-010).

## Groups

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/access` | A, M | | Folders shared directly, and groups |
| `GET /accounts/{uid}/groups/candidates?search=` | A, M | | Only groups this caller may add |
| `POST /accounts/{uid}/groups/{gid}` | A, M | yes | `403 group_not_allowed` without saying why |
| `DELETE /accounts/{uid}/groups/{gid}` | A, M | yes | |

## Tokens

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/tokens` | A, M | | Every credential, including expired ones |
| `POST /accounts/{uid}/tokens` | A, M | yes | `name`, `scopes` (null = everything), `expiresAt`, `canManageDelivery` |
| `POST /accounts/{uid}/tokens/{id}/renew` | A, M | yes | |
| `DELETE /accounts/{uid}/tokens/{id}` | A, M | | |

`POST` returns the secret once:

```json
{ "secret": "ncs_…", "loginName": "warehouse-scanners", "token": { "id": 4711, "…": "…" } }
```

Token object: `id`, `name`, `scopes`, `origin`, `deviceName`, `createdBy`, `createdAt`, `expiresAt`, `expired`, `lastUsed`, `lastAddress`, `canManageDelivery`, `secretChangedAt`, `deliveryPending`. It never contains a secret. A missing or late `expiresAt` returns `400 expiry_required` or `400 expiry_too_late`.

## Pairing codes

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/pairing-code` | A, M | | State and counts, never the code |
| `POST /accounts/{uid}/pairing-code` | A, M | yes | `scopes`, `maxDevices`. Cancels an active code; the interface warns first |
| `POST /accounts/{uid}/pairing-code/replace` | A, M | yes | Same settings, new code |
| `DELETE /accounts/{uid}/pairing-code` | A, M | | Cancel |

Creating and replacing return `code` once. The setup sheet is printed from that response in the browser, so it cannot be printed again later.

## Delivery

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/delivery` | A, M | | URL without credentials, last change, pending deliveries |
| `PUT /accounts/{uid}/delivery` | A, M | yes | `url`; empty removes it |
| `POST /accounts/{uid}/delivery/test` | A, M | | Returns the log entry. `429` after 10 per hour |
| `POST /accounts/{uid}/tokens/{id}/deliver` | A, M | yes | *Try again* |
| `GET /accounts/{uid}/delivery/log` | A, M | | |

Reasons: `destination_not_approved`, `destination_forbidden`, `encryption_required`, `invalid_url`, `delivery_disabled`.

## Scan to me

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `PUT /accounts/{uid}/scan` | A, M | yes | `enabled`, `groups` (null = everyone) |
| `GET`, `PUT /me/scan-preferences` | Any person, for themselves | | `folder`, `receiveScans`. Returns `folderIsShared` |
| `GET`, `DELETE /me/badge` | Any person, for themselves | | |
| `GET /badges/{userId}` | Admins who may edit that person | | |
| `PUT /badges/{userId}` | Same | yes | `409 badge_taken` without naming the owner |

## Instance settings

| Method and path | Roles | PC | Purpose |
|---|---|---|---|
| `GET /settings` | A, S | | |
| `PUT /settings` | A, S | yes | Turning the feature off needs `confirmed: true`, otherwise `409` with account and token counts |
| `GET`, `POST /destinations`, `DELETE /destinations/{id}` | A | yes, except `GET` | `scheme`, `host`, `port`, `allowUnencrypted` |

## Changes to existing interfaces

- Accounts API: adds `accountType` (`person` or `service`) and `GET /cloud/users/service` for the filter. Writes on a service account need an instance admin; a group admin can still remove one from their group.
- Sharee and autocomplete results: add `accountType`; `subline` holds the description of a service account.

## Commands

| Command | Purpose |
|---|---|
| `occ service-accounts:convert <uid> --manager=<uid>… [--manager-group=<gid>…] [--force]` | Convert. Asks for confirmation unless `--force` |
| `occ service-accounts:stats [--output=json]` | Totals only (FR-064) |
