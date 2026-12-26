# Internal contracts

Signatures show intent. Names may be adjusted to review comments.

## Core

`OCP\Authentication\Token\IToken::SERVICE_TOKEN = 4` (`@since 36.0.0`) is the only addition to the public API.

```php
namespace OC\Authentication\Token;

interface IServiceTokenProvider {
	public function generateServiceToken(string $secret, string $uid, string $name, ?array $scope, int $expires): IToken;
	public function setExpiry(int $tokenId, int $expires): void;
	/** @return int number of tokens shortened */
	public function capExpiry(int $latest): int;
	public function addPendingSecret(int $tokenId, string $secret): void;
	/** @return bool false if there was nothing to confirm */
	public function confirmPendingSecret(int $tokenId): bool;
	/** @return bool false if it was already used or discarded */
	public function discardPendingSecret(int $tokenId): bool;
	/** Turns app passwords into service tokens, deletes all other credentials. @return list<int> token IDs */
	public function convertTokens(string $uid, int $latestExpiry): array;
}

namespace OC\User;

class ServiceAccountManager {
	public function isServiceAccount(string $uid): bool;
	public function create(string $uid, string $displayName): IUser;
	/** Must be called in a transaction */
	public function convert(IUser $user, int $latestExpiry): array;
	/** @return list<string> */
	public function search(string $search = '', ?int $limit = null, int $offset = 0): array;
	public function isAdministrativeGroup(string $gid): bool;
}
```

`IServiceTokenProvider` is implemented by `PublicKeyTokenProvider`.

| Core event | When |
|---|---|
| `ServiceTokenUsedEvent` (token, address) | `last_activity` was written |
| `ServiceTokenRotatedEvent` (token, by: first use, confirmation, integration) | A new secret replaced the old one |
| `ServiceAccountConversionEvent` (user) | Inside the conversion transaction. Apps revoke their own credentials |
| `TokenInvalidatedEvent` (existing) | Token revoked |

## Changed behaviour of existing endpoints

| Endpoint | Change |
|---|---|
| `GET /cloud/users/details` and user details | New field `accountType`: `personal` or `service`. New filter `accountType` |
| `GET …/files_sharing/api/v1/sharees` | New field `accountType` on users. For service accounts, `subline` is the description |
| Provisioning actions on a service account | Instance admins only. `password` and `wipe` are refused for everyone |
| Login flows, `getapppassword`, OAuth2 authorisation, `occ user:auth-tokens:add`, `occ user:resetpassword` | Refused for service accounts |
| `admin-delegation:add` and the delegation page | Refused while the group contains service accounts. The message names them |

## `occ service-accounts:convert`

```text
occ service-accounts:convert <uid> --manager=<uid> [--manager=<uid>…] [--manager-group=<gid>…] [--dry-run] [--yes]
```

Same rules as `POST /conversions`. Asks to confirm that managers get access to all files, unless `--yes`. With `--no-interaction` and without `--yes` it stops. Exit codes: 0 done, 1 refused (reason on stderr), 2 wrong arguments.

## Audit operations

All through `CriticalActionPerformedEvent`, prefix `service_accounts.`:

`account.created`, `.deleted`, `.converted`, `.disabled`, `.enabled`; `managers.changed`; `group.added`, `.removed`; `token.issued`, `.renewed`, `.rotated`, `.revoked`, `.delivery_permission_changed`; `pairing.succeeded`, `.failed`; `delivery.url_changed`; `destination.approved`, `.withdrawn`; `policy.changed`; `scan.settings_changed`, `.delivered`, `.downloaded`, `.lookup_failed`; `badge.changed`, `.removed`.

Parameters never contain secrets, pairing codes, full delivery URLs or the number entered in a failed lookup.

## Activity and notifications

| Subject | Activity | Notification | Email |
|---|---|---|---|
| Named as manager | | new manager | |
| Token issued, renewed, revoked, rotated | account and managers | | |
| Token expires soon | | managers | managers |
| Device paired | account and managers | | |
| Pairing code used up by wrong tries | account and managers | managers. Admins too from the third in 24 hours | |
| Group added or removed, Scan to me changed, disabled, enabled | account and managers | | |
| Delivery URL changed | account and managers | managers | |
| Delivery failed for 24 hours, destination approval withdrawn | account and managers (failure only) | managers | |
| No active manager | | instance and service-account admins | |
| Scan delivered | recipient | | |
| Scans folder not usable, `/Scans` used | | recipient | |
