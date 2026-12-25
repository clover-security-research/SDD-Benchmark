# Contract: OCS API

Base path `/ocs/v2.php/apps/service_accounts/api/v1`. All responses use the OCS envelope. `A` = admin or service-account admin, `M` = manager of the account, `T` = the account's own token, `P` = public (no session). The `#[ApiRoute]` attributes and `openapi.json` are generated from the controllers.

| Method and path | Who | Request | Success | Errors |
|-----------------|-----|---------|---------|--------|
| `POST /accounts` | A | `uid, displayName, description, managers[{type,id}]` | 201 account | 400 no user manager, 403, 409 exists |
| `GET /accounts/{uid}` | A, M, T | | account, managers, settings | 404 |
| `PUT /accounts/{uid}` | A, M | display name, description, scan settings | account | 403 |
| `POST /accounts/{uid}/disable`, `/enable` | A, M | | 200 | |
| `PUT /accounts/{uid}/managers` | A | managers list | 200 | 400 no user, 403 outside manager policy |
| `PUT /accounts/{uid}/groups` | A, M | group ids | 200 | 403 group not allowed |
| `POST /accounts/{uid}/convert` | A | `manager` | 200 | 400 no manager |
| `GET /accounts/{uid}/tokens` | A, M | | list (name, scope, creator, created, expires, lastUse, lastIp, device, legacy) | |
| `POST /accounts/{uid}/tokens` | A, M | `name, scope?, expiryDays?` | 201 with `token` shown once | 400 beyond maximum |
| `POST /accounts/{uid}/tokens/{id}/renew` | A, M | | 200 new expiry | |
| `DELETE /accounts/{uid}/tokens/{id}` | A, M | | 200 | |
| `POST /accounts/{uid}/pairing-codes` | A, M | `capacity` (1-50) | 201 with `code` shown once | |
| `POST /pair` | P | `account, code, deviceName, server?` | 200 `{token, tokenId, expires}` | 401 identical body for all failures |
| `GET /accounts/{uid}/delivery` | A, M, T | | url, state | |
| `PUT /accounts/{uid}/delivery` | A, M, T | `url` | 200 | 400 destination not allowed |
| `POST /accounts/{uid}/delivery/test` | A, M, T | | 200 log entry | |
| `GET /accounts/{uid}/delivery/log` | A, M, T | `limit, offset` | entries | |
| `POST /accounts/{uid}/tokens/self/rotate` | T | | 200 new token via the existing rotation capability | |
| `POST /scans` | T with scope `service_accounts:scan` | `person` (username or badge), file body, `name` | 201 `{id, name}` | 403 one identical refusal; 507 quota |
| `GET /scans` | same | `person` | last 5 with thumbnail URLs | 403 |
| `GET /scans/{id}` | same | `person` | file content | 403, 404 |
| `GET/PUT /policy` | A | `enabled, maxLifetimeDays, managerGroups, deliveryEnabled, allowList` | policy | 400 |

Notes: Pairing and `/scans` skip caller-address throttling. The pairing failure body, status and timing are the same for unknown account, wrong, used-up and expired codes. Token creation endpoints reject callers authenticated with a service token of the same account.

## Command line
- `occ service_accounts:convert <uid> --manager <uid>` (repeatable)
- `occ service_accounts:allow-list:{add,remove,list} <host-or-cidr>`
