# Integration API

Conventions: [README.md](README.md).

## Authentication

Basic authentication with account name and service token, or `Authorization: Bearer <token>`. The `/self` routes accept only service tokens and work with any scope. A page that would show the web interface answers `403`.

| Situation | Answer |
|---|---|
| Token revoked, expired, or feature switched off | `401` |
| Account disabled | Refused with the server's existing answer for disabled accounts (`401`, or `503` on WebDAV) |

## Pair a device

`POST /pair`, no authentication.

```json
{"accountName": "warehouse-scanners", "code": "042917", "deviceName": "Copier hall 3"}
```

`200`:

```json
{
  "serverUrl": "https://cloud.example.com", "loginName": "warehouse-scanners",
  "token": "<72 characters>", "tokenId": 4712, "scope": null, "expiresAt": 1806019200
}
```

| Status | Meaning |
|---|---|
| `400 invalid_request` | Code is not 6 digits, or device name is empty or longer than 128 characters. Decided without looking at the account |
| `403 pairing_failed` | Every other reason, with the same body and the same minimum duration |
| `429 rate_limited` | Too many failed tries from this address. Affects only pairing |

If the answer is lost, the device must pair again. The first token stays listed as never used.

## Own account and token

| Method and path | Needs | Purpose |
|---|---|---|
| `GET /self` | any service token | Account name, display name, description, and own token: `id`, `name`, `scope`, `expiresAt`, `canDeliver` |
| `PUT /self/delivery` `{"url"}` | delivery permission | Set the delivery URL, same rules as for managers. All managers are notified |
| `POST /self/delivery/test` | delivery permission | Test delivery |
| `GET /self/delivery/log?limit&before` | delivery permission | Delivery log |

Without delivery permission: `403 delivery_permission_required`. There is no way to see other tokens or managers. An integration cannot remove the delivery URL.

## Rotate and give up the own token

Existing operations, unchanged for clients:

- `POST /ocs/v2.php/core/apppassword/rotate` returns `{"apppassword": "<new>"}`. Name, scope, delivery permission and expiry stay. The old secret and any pending one stop working at once.
- `DELETE /ocs/v2.php/core/apppassword` revokes the token.
