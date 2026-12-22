# Contract: OCS API for admins and managers

Base: `/ocs/v2.php/apps/service_accounts/api/v1`. All routes are declared with `#[ApiRoute]`, need `OCS-APIRequest: true`, and return JSON (`?format=json`). Response types go into `lib/ResponseDefinitions.php` and `openapi.json`.

**Auth & roles**: `IA` = instance admin, `SA` = service-account admin (delegated), `M` = manager of `{uid}`.

- Every route rejects requests authenticated with a service account's own token. It also rejects any token whose user is non-interactive, using `ServiceTokenRestrictionMiddleware` plus `AccessService::requireHuman()`.
- The role check runs **before** any read or write.
- Unknown `{uid}`, a personal account's uid, and "not a manager" all return **404** `{"message":"Not found"}` (US2-8).
- Write routes use `#[PasswordConfirmationRequired]` where the action issues or exposes credentials: issue token, create or replace a pairing code, approve or set a delivery URL, and convert.

## Types

```ts
ServiceAccount = {
  uid: string, displayName: string, description: string, enabled: boolean,
  createdAt: number, createdBy: string, convertedAt: number|null,
  managers: { type: 'user'|'group', id: string, displayName: string, outsideAllowedGroups: boolean }[],
  defaultScope: Scope|null, scanToMe: { enabled: boolean, groups: string[]|null },
  delivery: { approvedUrl: string|null, pendingUrl: string|null, pendingSetBy: string|null },
  pairingCode: PairingCodeInfo|null,
}
Scope = { scopes?: string[], filesystem?: boolean }   // core TokenScopes blob; null = everything
Credential = {
  id: number, kind: 'token'|'device'|'legacy', name: string, scope: Scope|null,
  createdBy: string|null, createdAt: number, expiresAt: number, expired: boolean,
  lastUsed: number|null, lastIp: string|null, deviceName: string|null, lastRotatedAt: number,
  pendingRotation: boolean
}
PairingCodeInfo = { state: 'active'|'used_up'|'expired'|'replaced', expiresAt: number,
                    deviceCount: number, devicesPaired: number, wrongTries: number }
```

## Accounts

| Method & path | Roles | Body / query | Success | Errors |
|---|---|---|---|---|
| `GET /accounts` | IA, SA: all; M: the ones they manage | `?search=&limit=50&offset=` | 200 `ServiceAccount[]` | |
| `POST /accounts` | IA, SA | `{uid, displayName, description?, managers:[{type,id}]}` | 201 `ServiceAccount` + notification to the managers | 400 `uid_invalid`/`uid_taken`/`manager_required`/`manager_not_allowed`; 403 feature disabled |
| `GET /accounts/{uid}` | IA, SA, M | | 200 `ServiceAccount` | 404 |
| `PUT /accounts/{uid}` | IA, SA, M | `{displayName?, description?, defaultScope?}` | 200 | 400 |
| `PUT /accounts/{uid}/managers` | IA, SA, M | `{managers:[{type,id}]}` (full replace, ≥1 user) | 200 | 400 `manager_required`, `manager_not_allowed`, `manager_is_service_account` |
| `POST /accounts/{uid}/disable` / `enable` | IA, SA, M | | 200 | |
| `DELETE /accounts/{uid}` | **IA only** | | 200 | 403 for SA/M |
| `POST /accounts/convert` | **IA only** | `{uid, description?, managers:[…]}` | 200 `ServiceAccount` | 400 `not_database_user`, `is_admin`, `is_subadmin`, `has_delegation`, `is_self`, `manager_required` |

## Access (groups and shares)

| Method & path | Roles | Body | Success | Errors |
|---|---|---|---|---|
| `GET /accounts/{uid}/access` | IA, SA, M | | 200 `{groups:[{id,displayName,removable}], shares:[{id, path, owner, ownerDisplayName, permissions}]}` | |
| `GET /accounts/{uid}/access/groups/candidates` | M (own groups, filtered), IA (all except admin) | `?search=` | 200 `{id,displayName}[]` | |
| `POST /accounts/{uid}/access/groups` | IA, M | `{groupId}` | 200 | 403 `group_not_allowed` (not a member, `admin`, delegated-admin group, excluded from sharing) |
| `DELETE /accounts/{uid}/access/groups/{gid}` | IA, M | | 200 | 403 |

SA has no group rights unless they are also a manager. This follows FR-002 and FR-008, which name managers and instance admins.

## Credentials

| Method & path | Roles | Body | Success | Errors |
|---|---|---|---|---|
| `GET /accounts/{uid}/credentials` | IA, SA, M | `?limit=100&offset=` | 200 `Credential[]` (includes expired ≤ 7 d) | |
| `POST /accounts/{uid}/credentials` | IA, M | `{name, scope: Scope|null, expiresAt}` | 201 `{credential: Credential, secret: string}`, the **only** time the secret is returned | 400 `expiry_too_late` (> now + max), `expiry_in_past`, `name_required`, `scope_invalid`; 403 disabled feature or account |
| `POST /accounts/{uid}/credentials/{id}/renew` | IA, M | | 200 `Credential` (`expiresAt = now + min(lifetime, max)`) | 404 when the token is not of this account or has been removed |
| `DELETE /accounts/{uid}/credentials/{id}` | IA, SA, M | | 200 | 404 |

## Pairing codes

| Method & path | Roles | Body | Success | Errors |
|---|---|---|---|---|
| `POST /accounts/{uid}/pairing-code` | IA, M | `{deviceCount: 1..50}` (default 1) | 201 `{code: "123456", info: PairingCodeInfo, setup: {serverUrl, accountName}}`. The code is returned only here. | 400 `device_count_invalid`; 403 disabled |
| `POST /accounts/{uid}/pairing-code/replace` | IA, M | | 201, same as above, `deviceCount` copied from the latest code | 404 no previous code |
| `DELETE /accounts/{uid}/pairing-code` | IA, M | | 200 | |

## Delivery

| Method & path | Roles | Body | Success | Errors |
|---|---|---|---|---|
| `PUT /accounts/{uid}/delivery` | IA, M | `{url}` | 200 (stored as approved) | 400 `destination_not_allowed`, `https_required`, `url_invalid`; 403 delivery disabled |
| `POST /accounts/{uid}/delivery/approve` | IA, M | | 200 (pending → approved) | 404 none pending |
| `DELETE /accounts/{uid}/delivery` | IA, M | `?which=approved\|pending` | 200 (cancels pending deliveries) | |
| `POST /accounts/{uid}/delivery/test` | IA, M | | 200 `DeliveryLogEntry` | 429 rate limited (3/min per account) |
| `GET /accounts/{uid}/delivery/log` | IA, SA, M | `?limit=50&offset=` | 200 `DeliveryLogEntry[]` | |

`DeliveryLogEntry = {id, createdAt, url, tokenId|null, test, httpStatus|null, error|null, durationMs, responseExcerpt}`

## Scan to me settings

| Method & path | Roles | Body | Success |
|---|---|---|---|
| `PUT /accounts/{uid}/scan-to-me` | IA, M | `{enabled: bool, groups: string[]|null}` | 200 |

## Instance policy

| Method & path | Roles | Body | Success | Errors |
|---|---|---|---|---|
| `GET /policy` | IA, SA (`#[AuthorizedAdminSetting(Admin::class)]`) | | 200 `{enabled, maxTokenLifetimeDays, managerGroups, deliveryEnabled, deliveryDestinations, warnings: string[]}` | |
| `PUT /policy` | **IA only** | same fields | 200 | 400 `lifetime_out_of_range`, `destination_invalid` |

## Badge (admin)

| Method & path | Roles | Body | Success |
|---|---|---|---|
| `PUT /users/{userId}/badge` | IA | `{badge: string}` | 200 |
