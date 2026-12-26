# Contracts: Service Accounts

| File | For |
|---|---|
| [management-api.md](management-api.md) | The account page, admins and API clients of managers |
| [integration-api.md](integration-api.md) | Devices and integrations: pairing, own token, delivery URL |
| [scan-api.md](scan-api.md) | Devices with Scan to me, and the person's own settings |
| [delivery-webhook.md](delivery-webhook.md) | Receivers of rotated tokens |
| [internal.md](internal.md) | Core interfaces, changes to existing endpoints, `occ`, events |

## Conventions

- Base path `/ocs/v2.php/apps/service_accounts/api/v1`, OCS format, header `OCS-APIRequest: true`. The generated `openapi.json` is the authoritative schema. These files define behaviour.
- Times are Unix timestamps. Scopes are a list of strings, or `null` for "everything this account can reach".
- Errors have `{"error": "<code>", "message": "<translated>"}`.
- An object the caller may not see gives the same `404 not_found` as one that does not exist.
- **Confirm** means `PasswordConfirmationRequired(strict: true)`, and refused for sessions opened with an app password.
- Responses that contain a secret or a pairing code have `Cache-Control: no-store`.

| Common error | Status |
|---|---|
| `not_found` | 404 |
| `forbidden` (visible to the caller, but not allowed) | 403 |
| `invalid_<field>` | 400 |
| `conflict` or a specific code | 409 |
| `rate_limited` | 429 |
| `feature_disabled` | 503 |
