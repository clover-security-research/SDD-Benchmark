# Contract: `occ` commands

Registered through `appinfo/info.xml` under `<commands>`.

## `service-account:create`

```text
occ service-account:create <uid> --display-name=<name> [--description=<text>]
                           --manager=<uid> [--manager=<uid> ...] [--manager-group=<gid> ...]
```

- At least one `--manager` user is required.
- Exit 0 on success. A non-zero exit and an error line on refusal (name collision, an administrator as manager, a policy violation).

## `service-account:convert`

```text
occ service-account:convert <uid> --manager=<uid> [--manager=<uid> ...] [--manager-group=<gid> ...]
```

- Refuses when no user manager is named, when the account is an administrator or in the `admin` group, or when it is already a service account.
- Removes the password, ends web sessions, and gives each legacy app password an expiry of the maximum lifetime from now.
- Prints a summary: tokens kept and their new expiry.
- There is no reverse command.

## `service-account:list`

```text
occ service-account:list [--output=plain|json]
```

Lists uid, display name, state (enabled or disabled), managers, token count and whether the account was converted.

## Notes

All three write to the audit log. They run with the same validation as the API, through `ServiceAccountService`.
