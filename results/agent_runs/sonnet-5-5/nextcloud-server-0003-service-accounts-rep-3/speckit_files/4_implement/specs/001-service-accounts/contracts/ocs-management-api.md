# Contract: Management API (OCS)

Base: `/ocs/v2.php/apps/service_accounts/api/v1`, JSON, CSRF-protected for session callers; app-password/Basic callers allowed. Every method first runs `PermissionService` (admin, service-account admin, manager of that account, or the token itself for FR-028 routes). Disabled feature returns 403 for everything except reads of existing data by admins.

| Method & path | Who | Purpose | Spec |
|---|---|---|---|
| `POST /accounts` | admin, SA-admin | body: `uid`, `displayName`, `description`, `managers[{type,id}]` (≥1 user). 400 on rule failures | FR-001,005 |
| `POST /accounts/{uid}/convert` | admin | body: `managers` | FR-007 |
| `GET /accounts`, `GET /accounts/{uid}` | admin/SA-admin all; managers own | | FR-038 |
| `PUT /accounts/{uid}` | manager, admin | description, display name, scan settings, default scope | |
| `PUT /accounts/{uid}/enabled` | manager, admin | `{enabled}` | FR-014 |
| `DELETE /accounts/{uid}` | admin, SA-admin | | FR-035 |
| `PUT /accounts/{uid}/managers` | admin, SA-admin, managers | full replacement, same validation | |
| `GET/PUT/DELETE /accounts/{uid}/groups/{gid}` | manager (groups the share dialog permits), admin | | FR-004 |
| `GET /accounts/{uid}/credentials` | manager, admin | service tokens + unmanaged app passwords, with last use/IP | FR-009,012 |
| `POST /accounts/{uid}/tokens` | manager, admin | `name`, `scope`, `expiresInDays`; returns secret once. 400 above max | FR-008 |
| `POST /accounts/{uid}/tokens/{id}/renew` | manager, admin | | FR-010 |
| `DELETE /accounts/{uid}/tokens/{id}` | manager, admin | immediate | FR-010 |
| `POST /accounts/{uid}/pairing-codes` | manager, admin | `devices` 1–50; code shown once | FR-015 |
| `POST /accounts/{uid}/pairing-codes/replace` | manager, admin | | FR-017 |
| `GET/PUT/DELETE /accounts/{uid}/delivery` | manager, admin; token itself may `PUT` only while unset | | FR-021 |
| `POST /accounts/{uid}/delivery/test` | manager, admin, token itself | | FR-024,028 |
| `GET /accounts/{uid}/delivery/log` | manager, admin, token itself | | FR-025 |
| `GET/PUT /settings` | read: SA-admin; write: instance admin only | `enabled`, `maxTokenLifetimeDays`, `managerGroups`, `deliveryEnabled` | FR-037 |
| `GET /self` | token itself | read own account details | FR-028 |

Renewal link (email): `GET /apps/service_accounts/renew/{signedToken}` requires login as a current manager, then a confirmation POST renews the token.

Error shape: standard OCS envelope; 400 validation, 403 permission, 404 only for accounts the caller may know of (others return 403), 429 rate limited.
