# Management API

Conventions: [README.md](README.md). Roles: **IA** instance admin, **SA** service-account admin, **M** manager of this account. A service account is never accepted as caller.

## Accounts

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts?search&limit&offset&unmanaged` | IA, SA: all. Others: the ones they manage | | List |
| `POST /accounts` | IA, SA | yes | Create |
| `GET /accounts/{uid}` | IA, SA, M | | Details |
| `PATCH /accounts/{uid}` | IA, SA, M | | `displayName`, `description`, `defaultScope` |
| `PUT /accounts/{uid}/managers` | IA, SA | yes | Replace managers |
| `POST /accounts/{uid}/disable` | IA, SA, M | | |
| `POST /accounts/{uid}/enable` | IA, SA, M | | `403 disabled_by_admin` for others than IA |
| `DELETE /accounts/{uid}` | IA | yes | Delete |
| `POST /conversions` | IA | yes | Convert an existing account |
| `GET /conversions/{uid}/preview` | IA | | Refusal reason, number of tokens carried over, warnings |

`POST /accounts`

```json
{
  "uid": "warehouse-scanners",
  "displayName": "Warehouse scanners",
  "description": "Handheld scanners in hall 3",
  "managers": [{"type": "user", "id": "tomasz"}, {"type": "group", "id": "it-support"}]
}
```

`201` with the account. Errors: `400 individual_manager_required`, `400 manager_not_allowed`, `409 name_taken` (never changes the existing account).

Account object:

```json
{
  "uid": "warehouse-scanners", "displayName": "…", "description": "…",
  "origin": "new", "enabled": true, "disabledByAdmin": false, "unmanaged": false,
  "createdBy": "ines", "createdAt": 1798243200, "defaultScope": null,
  "managers": [{"type": "user", "id": "tomasz", "displayName": "…", "active": true}],
  "scan": {"enabled": false, "groups": null, "unavailableReason": null},
  "permissions": {"editManagers": false, "delete": false, "enable": true}
}
```

`PUT …/managers` returns the account and `tokensToReplace`: the tokens created by removed managers.

`POST /conversions` takes `uid`, `managers` and `acceptFileAccess: true`. Errors (`409`, nothing changed): `has_admin_rights`, `external_directory`, `own_account`, `already_service_account`, `per_user_encryption`. Without `acceptFileAccess`: `400 confirmation_required`.

## Shares and groups

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/access` | IA, SA, M | | Direct shares (name, owner, permissions) and groups, with `canRemove` |
| `GET /accounts/{uid}/groups/candidates?search` | IA, SA, M | | Groups the caller may add |
| `POST /accounts/{uid}/groups` `{"gid"}` | IA, SA, M | yes | Add |
| `DELETE /accounts/{uid}/groups/{gid}` | IA, SA, M | | Remove |

IA may add any group except those with administration rights. SA and M only groups that they belong to or administer, that can be shared with, and that are not hidden. Errors: `403 group_not_allowed`, `409 group_has_admin_rights`, `409 group_managed_externally`.

## Tokens

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/tokens` | IA, SA, M | | List, including expired ones that can be renewed |
| `POST /accounts/{uid}/tokens` | IA, SA, M | yes | Issue |
| `POST /accounts/{uid}/tokens/{id}/renew` | IA, SA, M | yes | Expiry = now + lifetime |
| `PUT /accounts/{uid}/tokens/{id}/delivery-permission` `{"allowed"}` | IA, SA, M | yes | Grant or withdraw |
| `DELETE /accounts/{uid}/tokens/{id}` | IA, SA, M | | Revoke all its secrets |

`POST …/tokens` takes `name` (1 to 120 characters), `scope`, `lifetimeDays`, `canDeliver` (default false). `201`:

```json
{"token": {"…": "token object"}, "loginName": "warehouse-scanners", "secret": "<72 characters, only here>"}
```

Token object:

```json
{
  "id": 4711, "name": "CI export job", "scope": null, "origin": "issued",
  "createdBy": "tomasz", "createdByFormerManager": false, "createdAt": 1798243200, "expiresAt": 1806019200, "lifetimeDays": 90,
  "lastUsedAt": null, "lastIp": null, "deviceName": null,
  "canDeliver": false, "deliveryPending": false, "expired": false, "renewableUntil": 1806624000
}
```

`origin`: `issued`, `paired`, `carried_over`. Errors: `400 lifetime_too_long` with `maximumDays`, `400 invalid_scope`, `409 renewal_window_over`.

## Pairing codes

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/pairing-code` | IA, SA, M | | Latest code, without the digits |
| `POST /accounts/{uid}/pairing-code` | IA, SA, M | yes | Create |
| `POST /accounts/{uid}/pairing-code/replace` | IA, SA, M | yes | New code with the settings of the last one |
| `DELETE /accounts/{uid}/pairing-code` | IA, SA, M | | Cancel |

Create takes `deviceLimit` (1 to 50, default 1), `scope` (default: the account's), `replaceActive` (default false). `409 active_code_exists` unless `replaceActive` is true. `201` returns `code` (only here), `serverUrl`, `accountName`, `expiresAt`, `deviceLimit`, `scope`.

## Delivery

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /accounts/{uid}/delivery` | IA, SA, M | | Setting and pending rotations. Credentials in the URL are masked |
| `POST /accounts/{uid}/delivery/preview` `{"url"}` | IA, SA, M | | Whether the URL is accepted, and which tokens will be rotated and when |
| `PUT /accounts/{uid}/delivery` `{"url"}` | IA, SA, M | yes | Set or change |
| `DELETE /accounts/{uid}/delivery` | IA, SA, M | | Remove |
| `POST /accounts/{uid}/delivery/test` | IA, SA, M | | Send sample data, returns the log entry |
| `POST /accounts/{uid}/delivery/retry` `{"tokenId"}` | IA, SA, M | | Retry now |
| `GET /accounts/{uid}/delivery/log?limit&before` | IA, SA, M | | Attempts of the last 30 days |

Errors: `403 destination_not_approved`, `403 destination_refused` (own server, link-local, metadata), `403 encryption_required`, `409 delivery_disabled`. They do not say which addresses a name resolves to.

## Scan to me

`PUT /accounts/{uid}/scan` (IA, SA, M, confirm) with `enabled` and `groups` (`null` = everyone). `409 per_user_encryption` where not supported.

## Policies (instance admins)

| Method and path | Roles | Confirm | Purpose |
|---|---|---|---|
| `GET /policies` | IA, SA | | `enabled`, `maxTokenLifetimeDays`, `managerGroups` (`null` = everyone), `deliveryEnabled` |
| `POST /policies/preview` | IA | | Number of tokens shortened and accounts left without manager |
| `PUT /policies` | IA | yes | Change. Needs all four fields, `400 invalid_manager_groups` if `managerGroups` is missing |
| `GET /destinations` | IA, SA | | Approved destinations |
| `POST /destinations` `{"host","port","allowHttp"}` | IA | yes | Approve |
| `DELETE /destinations/{id}` | IA | | Withdraw. Pending deliveries to it stop |
| `GET /metrics` | IA | | Counts from FR-071 |
