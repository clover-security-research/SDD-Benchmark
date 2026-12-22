# Contract: Self API (service token, FR-028)

Base: `/ocs/v2.php/apps/service_accounts/api/v1/self`. The request is authenticated with the account's own token (Basic `uid:token` or Bearer). The routes are marked `#[NoAdminRequired]`, `#[NoTokenScopeRequired]` (the app is shipped) and `#[AllowServiceToken]`. Every route returns 403 when the caller is not a service account.

| Method & path | Body | Success | Errors |
|---|---|---|---|
| `GET /self` | | 200 `{uid, displayName, description, token: {id, name, expiresAt, lastRotatedAt}, delivery: {approvedUrl, pendingUrl}, scanToMe: {enabled}}` | |
| `PUT /self/delivery` | `{url}` | 202 `{state: "pending"}`. Managers are notified. | 400 `destination_not_allowed`/`https_required`; 403 delivery disabled |
| `POST /self/delivery/test` | | 200 `DeliveryLogEntry` | 429 |
| `GET /self/delivery/log` | `?limit&offset` | 200 `DeliveryLogEntry[]` | |

Existing core endpoints the token may use:

- `POST /ocs/v2.php/core/apppassword/rotate`: returns a new secret, same row, same expiry (FR-015).
- `DELETE /ocs/v2.php/core/apppassword`: the token revokes itself.

Refused for service tokens (FR-017; see research R-06): `GET /core/getapppassword*`, Login Flow, provisioning_api user/group edits, settings app routes, avatar changes, and every route in [ocs-manager-api.md](./ocs-manager-api.md).
