# Contract: Command line and PHP API

## occ commands (app `service_accounts`)

All commands run as the instance operator and are recorded in the audit log with actor `cli`.

| Command | Behaviour | Exit codes |
|---|---|---|
| `service-accounts:list [--output=json]` | uid, display name, enabled, managers, token count, next expiry | 0 |
| `service-accounts:create <uid> --display-name= --description= --manager=<uid>… [--manager-group=<gid>…]` | Same validation as the API | 0 · 1 validation error |
| `service-accounts:convert <uid> --manager=<uid>… [--manager-group=<gid>…] [--yes]` | Converts a local, non-administrative account. Without `--yes` it prints that the managers gain access to everything the account can reach and asks for confirmation | 0 · 1 refused (reason printed) · 2 aborted |
| `service-accounts:managers <uid> [--add=<uid>] [--remove=<uid>] [--add-group=] [--remove-group=]` | Shows or changes managers; at least one individual user must remain | 0 · 1 |

No command prints or accepts a token secret or pairing code.

Existing commands: `user:resetpassword` fails for a service account; `user:auth-tokens:add` fails for a
service account (tokens are issued by managers); `user:disable`, `user:enable`, `user:delete` work and count
as admin actions.

## Public PHP API (new, `@since 36.0.0`)

```php
namespace OCP\ServiceAccount;

interface IServiceAccountRegistry {
	/** Whether the account is a service account */
	public function isServiceAccount(string $uid): bool;

	/** The description of a service account, null for other accounts */
	public function getDescription(string $uid): ?string;
}
```

Guarantees other apps can rely on for an account where `isServiceAccount()` is true:

- It has no password and `IUser::canChangePassword()` is false.
- `OC\User\Session::completeLogin()` throws `LoginException` unless the login is by token, and no session token
  can be created for it.
- `IGroupManager::isAdmin()` and `isDelegatedAdmin()` and `ISubAdmin::isSubAdmin()` are false.
- Every token of it is a passwordless app password with an expiry.

## Token scopes (new)

| Scope | Opens |
|---|---|
| `service_accounts:scan:write` | Scan to me routes |
| `service_accounts:self:delivery` | Self-service destination and delivery-log routes |

`service_accounts` cannot be granted as a whole app.

## Audit operations

`service_accounts.account.{created,deleted,converted,disabled,enabled}`,
`service_accounts.managers.changed`, `service_accounts.group.{added,removed}`,
`service_accounts.token.{issued,renewed,revoked}`, `service_accounts.pairing.{succeeded,failed}`,
`service_accounts.destination.{registered,approved,changed}`, `service_accounts.scan_settings.changed`,
`service_accounts.management.refused`.

Parameters are identifiers (account, token id, code id, group id, actor) only.
