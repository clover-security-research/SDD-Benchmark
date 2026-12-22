# Contract: OCS API (`service_accounts` app)

Base path: `/ocs/v2.php/apps/service_accounts/api/v1`. Every request needs the `OCS-APIRequest: true` header, and responses use the standard OCS envelope (`ocs.meta`, `ocs.data`). Routes are declared with `#[ApiRoute]`. The generated `apps/service_accounts/openapi.json` is the machine-readable source of truth once it is implemented, and this document is the design-time contract.

## Shared rules

- **Feature switch**:
  - If `enabled=false`, every route returns 404. The exception is the policy routes, so an admin can turn the feature back on.
  - The settings page also stays reachable.
- **Hiding accounts**: when the caller has no right to see an account, the API answers **404** with the same body as for a non-existent account. Nothing is revealed.
- **Permissions**: each route names its action from [permissions.md](./permissions.md). The check runs in the service before any read or write.
- **Token-authenticated callers**:
  - A **service token** reaches only the `/self/*` and `/scan/*` routes.
  - `/self/*` needs the `service_accounts:integration` scope.
  - `/scan/*` needs the `service_accounts:scan` scope.
  - A token with full access satisfies both.
  - Management routes need a user session or a user's own app password, and refuse callers that are service accounts.
- **Errors**:
  - 400 means validation failed, with `ocs.data.message`.
  - 403 means the action is not allowed.
  - 404 means not found or hidden.
  - 409 means a state conflict, for example removing the last user manager, or a URL already set.

## Types (`ResponseDefinitions.php`)

```text
ServiceAccountsManager = { type: "user"|"group", id: string, displayName: string }
ServiceAccountsAccount = {
  uid: string, displayName: string, description: string, enabled: bool,
  createdAt: int, createdBy: ?string, converted: bool,
  managers: list<ServiceAccountsManager>, hasUserManager: bool,
  privileged: bool,                       // holds admin/sub-admin/delegated rights (FR-007)
  scanToMe: { enabled: bool, recipientGroups: ?list<string> },
  delivery: { url: ?string, setByType: ?string, setAt: ?int, registrationWindowUntil: ?int },
  permissions: list<string>               // actions the caller may do on this account (drives UI)
}
ServiceAccountsToken = {
  id: int, name: string, kind: "manual"|"paired"|"legacy"|"unknown",
  scopes: ?list<string>,                  // null = everything this account can reach
  createdBy: ?string, createdAt: int, expiresAt: int, lifetime: int,
  lastUsed: ?int, lastIp: ?string, deviceName: ?string,
  rotationEnrolled: bool, lastRotatedAt: int, deliveryPendingUntil: ?int
}
ServiceAccountsTokenWithSecret = ServiceAccountsToken & { token: string }   // only in issue/pair responses
ServiceAccountsPairingCode = {
  id: int, state: "active"|"used_up"|"expired"|"replaced", expiresAt: int,
  maxDevices: int, devicesPaired: int, failedAttempts: int, scopes: ?list<string>,
  createdBy: string, createdAt: int
}
ServiceAccountsPairingCodeWithSecret = ServiceAccountsPairingCode & { code: string }  // 6 digits, shown once
ServiceAccountsDeliveryAttempt = {
  id: int, tokenId: ?int, kind: "rotation"|"test", url: string, httpStatus: ?int,
  error: ?string, durationMs: int, responseExcerpt: ?string, createdAt: int
}
ServiceAccountsScanFile = { fileId: int, name: string, size: int, mtime: int, mimetype: string, hasPreview: bool }
```

## Accounts

| Method and path | Action | Body or query | Success |
|---|---|---|---|
| `GET /accounts` | `account.list` (admins and delegated admins see all; managers see their own) | `?search=&limit=&offset=` | 200 `list<Account>` |
| `POST /accounts` | `account.create` | `{uid, displayName, description?, managers: list<{type,id}>}` | 201 `Account` |
| `GET /accounts/{uid}` | `account.view` | | 200 `Account` |
| `PUT /accounts/{uid}` | `account.edit` | `{displayName?, description?}` | 200 `Account` |
| `PUT /accounts/{uid}/managers` | `account.managers` | `{managers: list<{type,id}>}` (replaces the full list) | 200 `Account`; 400 if there is no user manager or the policy is violated |
| `POST /accounts/{uid}/disable` | `account.disable` | | 200 `Account` |
| `POST /accounts/{uid}/enable` | `account.disable` | | 200 `Account` |
| `DELETE /accounts/{uid}` | `account.delete` | | 200 |
| `POST /accounts/convert` | `account.convert` | `{uid, managers}` | 201 `Account`; 403 if the account is privileged or not a database account |
| `GET /accounts/{uid}/access` | `account.view` | | 200 `{groups: list<{id,displayName}>, directShares: list<{path,owner,permissions,shareType}>}` |
| `POST /accounts/{uid}/groups/{gid}` | `account.groups` | | 200; 403 if the group is not allowed for the caller (FR-006) |
| `DELETE /accounts/{uid}/groups/{gid}` | `account.groups` | | 200 |
| `GET /accounts/{uid}/groups/assignable` | `account.groups` | `?search=` | 200 `list<{id,displayName}>`: only groups the caller may use |

## Tokens

| Method and path | Action | Body | Success |
|---|---|---|---|
| `GET /accounts/{uid}/tokens` | `token.list` | | 200 `list<Token>` |
| `POST /accounts/{uid}/tokens` | `token.issue` | `{name, scopes?: ?list<string>, expiresAt?: int, rotationEnrolled?: bool}` | 201 `TokenWithSecret`; 400 if `expiresAt` > now + max |
| `POST /accounts/{uid}/tokens/{id}/renew` | `token.renew` | | 200 `Token` |
| `PUT /accounts/{uid}/tokens/{id}` | `token.renew` | `{name?, rotationEnrolled?}` | 200 `Token` |
| `DELETE /accounts/{uid}/tokens/{id}` | `token.revoke` | | 200 |

Issuing, renewing and pairing are refused with 403 when the account is `privileged` and the caller is not an instance admin (FR-007).

## Pairing

| Method and path | Action | Body | Success |
|---|---|---|---|
| `GET /accounts/{uid}/pairing-code` | `pairing.manage` | | 200 `?PairingCode` (current, or most recent) |
| `POST /accounts/{uid}/pairing-code` | `pairing.manage` | `{maxDevices?: 1..50, scopes?: ?list<string>}` | 201 `PairingCodeWithSecret`; any previous code becomes `replaced` |
| `POST /accounts/{uid}/pairing-code/replace` | `pairing.manage` | | 201 `PairingCodeWithSecret`, same settings as the previous code |
| `DELETE /accounts/{uid}/pairing-code` | `pairing.manage` | | 200 (the current code becomes `replaced`) |

### Device pairing (public, no session)

`POST /pair`. It is `#[PublicPage]`, has **no** `#[BruteForceProtection]` and uses CSRF-exempt OCS.

```json
// request
{ "account": "warehouse-scanners", "code": "493027", "deviceName": "Zebra MC33 #0042" }
// 200
{ "tokenId": 41, "token": "<72 chars>", "loginName": "warehouse-scanners",
  "expiresAt": 1797465600, "scopes": null, "rotationEnrolled": true }
// 403 — identical body for every failure (FR-017)
{ "message": "Pairing failed" }
```

- `deviceName` is 1–120 characters after trimming, and becomes the token name.
- Failure cases that all return the identical 403:
  - unknown account;
  - not a service account;
  - disabled account;
  - no active code;
  - expired code;
  - used-up code;
  - wrong code;
  - account throttle exceeded;
  - `enabled=false`.

## Delivery (managers and admins)

| Method and path | Action | Body | Success |
|---|---|---|---|
| `PUT /accounts/{uid}/delivery` | `delivery.manage` | `{url: ?string}` (null clears the URL) | 200 `Account`; 400 if the destination is not allowed |
| `POST /accounts/{uid}/delivery/registration-window` | `delivery.manage` | `{hours?: int}` | 200 `Account`; 409 if a URL is already set |
| `POST /accounts/{uid}/delivery/test` | `delivery.manage` | | 200 `DeliveryAttempt` |
| `GET /accounts/{uid}/delivery/log` | `delivery.log` | `?limit=50&offset=` | 200 `list<DeliveryAttempt>` |

`delivery.manage` on a privileged account is limited to instance admins (FR-007).

## Scan to me settings (managers)

| Method and path | Action | Body | Success |
|---|---|---|---|
| `PUT /accounts/{uid}/scan-to-me` | `scan.manage` | `{enabled: bool, recipientGroups: ?list<string>}` | 200 `Account` |

## Self-service API for integrations (service-token callers, `service_accounts:integration`)

The calling account is always the token's own account. There is no `{uid}` parameter, so a token cannot address another account.

| Method and path | Body | Success |
|---|---|---|
| `GET /self` | | 200 `Account` without `managers[].id` for groups and without `permissions` |
| `GET /self/delivery/log` | `?limit=&offset=` | 200 `list<DeliveryAttempt>` |
| `PUT /self/delivery` | `{url}` | 200; **409** if a URL is already set; **403** if no registration window is open; 400 if the destination is not allowed. Notifies the managers. |
| `POST /self/delivery/test` | | 200 `DeliveryAttempt` |

Token rotation uses the existing `POST /ocs/v2.php/core/apppassword/rotate` (unchanged contract, keeps the expiry).

## Scan to me device API (service-token callers, `service_accounts:scan`)

`{recipient}` is a username or `badge:<number>`, URL-encoded. If Scan to me is off, or the recipient is not available, the route returns 404 with `{"message":"Recipient not available"}`.

| Method and path | Body | Success |
|---|---|---|
| `POST /scan/{recipient}/files` | `multipart/form-data` with a `file` field; optional `name` field | 201 `ScanFile`; 507 if the quota is exceeded |
| `GET /scan/{recipient}/recent` | | 200 `list<ScanFile>`: at most 5, from the last 24 h, delivered by this account, still in the current Scans folder, newest first |
| `GET /scan/{recipient}/files/{fileId}` | | 200 binary stream (non-OCS `StreamResponse`); 404 `not found` unless the file meets the `/recent` criteria |
| `GET /scan/{recipient}/files/{fileId}/preview?x=256&y=256` | | 200 image; same 404 rule |

## Person endpoints (any signed-in person)

| Method and path | Body | Success |
|---|---|---|
| `GET /me/scans-folder` | | 200 `{path: string}` |
| `PUT /me/scans-folder` | `{path}` | 200; 400 if the path is not a writable folder in the caller's own files |
| `PUT /me/badge` | `{badge: ?string}` | 200; 403 unless `badge_self_edit`; 409 if the badge is taken |

## Admin endpoints

| Method and path | Attribute | Body | Success |
|---|---|---|---|
| `GET /policy` | `#[AuthorizedAdminSetting(Admin::class)]` | | 200 policy object (all keys from the data-model app configuration) |
| `PUT /policy` | same | partial policy | 200; 400 on range errors (`max_token_lifetime_days` must be 7–365) |
| `PUT /badges/{userId}` | admin or sub-admin of the user | `{badge: ?string}` | 200; 409 if the badge is taken; 400 if the target is a service account |

## Changes to existing APIs

| API | Change |
|---|---|
| `provisioning_api` `GET /cloud/users/details`, `/cloud/users/{id}` | Adds `isServiceAccount: bool` and `serviceAccountDescription: ?string`. |
| `provisioning_api` `GET /cloud/users/service/details` (new, next to `disabled` and `recent`) | Lists service accounts. Visible to admins, sub-admins (scoped to their groups, as for the existing routes) and delegated service-account admins. |
| `provisioning_api` `PUT /cloud/users/{id}` with `key=password` | Returns 403 "Service accounts cannot have a password" for service accounts. |
| `core` `GET /core/autocomplete/get` / sharees (`files_sharing` `ShareesAPIController`) | User results gain `isServiceAccount` and use the description as `subline`. |
| `core` `GET /core/getapppassword`, `/getapppassword-onetime`; Login Flow v1/v2 grant | Return 403 for a service-account caller. |
