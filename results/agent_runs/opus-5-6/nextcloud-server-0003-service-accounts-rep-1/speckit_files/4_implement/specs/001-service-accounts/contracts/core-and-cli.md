# Contract: Changed Core Behaviour, Existing APIs and Commands

## Existing APIs

| API | Change |
|---|---|
| `GET /cloud/users/{id}`, `/cloud/users/details` | New `serviceAccount` (bool); `badgeNumber` for the person and those who may edit the account |
| `GET /cloud/users/service-accounts` | New; same shape and permissions as `/cloud/users/disabled` |
| `PUT /cloud/users/{id}` with key `badgeNumber`, and the multi-field edit | Set by people who may edit the account; the person may only clear it. Refused if taken or the target is a service account: OCS code 101 for the single key, `422` with `errors.badgeNumber` for the multi-field edit. `badgeNumber` is an empty string when unset |
| Provisioning writes on a service account (groups, enable, disable, delete, edit) | Instance admin only; password, group-admin and device-wipe operations always refused |
| `GET …/files_sharing/api/v1/sharees` and core autocomplete | User results get `serviceAccount: true` and `description`. Existing search restrictions unchanged |
| `POST /core/apppassword/rotate` | Unchanged request and reply; for service tokens also cancels a pending rotation |
| `GET /core/getapppassword`, `DELETE /core/apppassword`, direct links, direct editing | `403` for service accounts |
| HTML pages | `403` for service tokens |

All additions are optional fields, so existing clients keep working. The affected `openapi.json` files are regenerated.

## Internal PHP contract

`OC\ServiceAccounts\TokenGuard`, used by the token provider and session:

| Method | Behaviour |
|---|---|
| `isServiceAccount(string $uid): bool` | From the backend; memoised per request |
| `assertUsable(PublicKeyToken $token): void` | Throws `ServiceTokenBlockedException` (extends `ExpiredTokenException`) if the feature is off or the account disabled |
| `findByPendingHash(string $hash): ?ServiceToken` | Second secret during rotation |
| `recordUse(PublicKeyToken $token, string $address): void` | Updates the last address when changed |

`PublicKeyTokenProvider` (not part of `IProvider`):

| Method | Behaviour |
|---|---|
| `issueServiceToken(...)` | Only way to create a token for a service account; expiry mandatory |
| `replaceSecret(PublicKeyToken $token, string $newSecret): bool` | Compare-and-swap; false if the token changed meanwhile |

No `OCP` API is added.

## Commands

| Command | Purpose |
|---|---|
| `occ service-account:list [--output=json]` | Accounts, managers, token counts |
| `occ service-account:convert <uid> --manager=<uid>… [--manager-group=<gid>…] [--description=…] [--dry-run]` | Same rules as the web conversion. Shows the preview and asks for confirmation unless `--no-interaction` is given |

Exit code 0 on success, 1 when refused, with the reason on standard error. `occ user:auth-tokens:add` and `occ user:resetpassword` refuse service accounts.

## Audit operations

Recorded through `CriticalActionPerformedEvent`:

| Operation | Events |
|---|---|
| `service_accounts.account.*` | created, deleted, converted, disabled, enabled |
| `service_accounts.managers.changed` | |
| `service_accounts.groups.changed` | added and removed |
| `service_accounts.token.*` | issued, renewed, rotated, revoked |
| `service_accounts.pairing.*` | succeeded, failed |
| `service_accounts.delivery.*` | proposed, confirmed, rejected, changed, removed |
| `service_accounts.scans.changed` | |
| `service_accounts.badge.changed` | Without the number |
| `service_accounts.policy.changed` | |

Each entry names the acting person, or the token id when an integration acts. Token values, codes and badge numbers are never included.
