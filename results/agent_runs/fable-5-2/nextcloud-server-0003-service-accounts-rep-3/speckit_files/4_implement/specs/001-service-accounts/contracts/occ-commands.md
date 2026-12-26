# Contract: Command line

Commands registered by the `service_accounts` app in `appinfo/info.xml`. They follow the conventions of the existing `occ` commands (`--output=json|json_pretty|plain` where a list is printed, exit code `0` on success, non-zero on failure, errors on stderr).

Commands that create or convert are refused while the feature is turned off.

## `service-account:convert`

```text
occ service-account:convert <uid> --manager=<uid> [--manager=<uid> …] [--manager-group=<gid> …] [--description=<text>] [--dry-run]
```

Turns an existing personal account into a service account in place.

- At least one `--manager` naming an individual user is required. Without it the command fails with exit code `1` and changes nothing.
- Refused, with the reasons listed and nothing changed, when the account is an administrator, holds delegated administration rights, is a group admin, is already a service account, or is not held in the instance's own account database; and when a named manager does not exist, is disabled, is a service account or is outside the "who can be a manager" groups.
- `--dry-run` prints what the account can reach (groups, number of app passwords) and the blocking reasons, and changes nothing.
- On success prints the number of app passwords carried over and their new expiry date.

There is no command to convert a service account back.

## `service-account:create`

```text
occ service-account:create <uid> --display-name=<name> --manager=<uid> [--manager=<uid> …] [--manager-group=<gid> …] [--description=<text>]
```

Same validation as the API. Does not create a token.

## `service-account:list`

```text
occ service-account:list [--output=json]
```

Account name, display name, enabled state, managers, number of active tokens, and whether an individual manager exists. Never prints a secret or a pairing code.

## Existing commands

- `occ user:delete <uid>` deletes a service account with everything that belongs to it.
- `occ user:disable <uid>` / `user:enable <uid>` count as disabling or enabling by an admin.
- `occ user:resetpassword <uid>` is refused for a service account.
- `occ user:auth-tokens:list <uid>` lists its tokens as for any account.
