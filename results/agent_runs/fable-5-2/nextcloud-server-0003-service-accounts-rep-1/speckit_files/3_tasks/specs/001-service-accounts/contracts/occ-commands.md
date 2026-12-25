# Contract: Command Line

Commands registered by the `service_accounts` app. All accept `--output=json|json_pretty|plain` like other occ commands. Exit code `0` on success, `1` on refusal with the reason on stderr.

## `occ service-account:convert <uid> --manager=<uid> [--manager=<uid> …] [--manager-group=<gid> …] [--yes]`

Converts an existing account in place (FR-073).

- At least one `--manager` that is a person is required.
- Without `--yes` the command prints what will happen (the managers gain control of the account and everything it can reach; password, sessions and other sign-in credentials are removed; app passwords get an expiry) and asks for confirmation. With `--no-interaction` and without `--yes` it refuses.
- Refused, with the reason, for an administrator, a group administrator, a member of a group holding a delegated admin section, or an account that is not from the built-in account source.
- Output: number of sessions ended, number of app passwords kept as legacy credentials and their new expiry date.

## `occ service-account:list`

Lists service accounts: uid, display name, enabled, managers, number of tokens, earliest token expiry.

## `occ service-account:tokens <uid>`

Lists the credentials of one account: id, name, created by, expires, last used, last address, legacy, rotation state. Never prints a token value.

## Changes to existing commands

| Command | Change |
|---|---|
| `occ user:resetpassword <service account>` | Refused. |
| `occ user:auth-tokens:add <service account>` | Refused; tokens for service accounts come from the account page, pairing or rotation. |
| `occ group:adduser admin <service account>` | Refused; same for groups holding a delegated admin section. |
