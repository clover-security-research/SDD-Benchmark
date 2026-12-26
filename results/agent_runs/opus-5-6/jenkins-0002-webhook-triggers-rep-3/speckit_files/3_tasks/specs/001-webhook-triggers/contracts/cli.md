# Contract: CLI Commands

All commands act as the CLI user, and use the same service and view code as the pages. Exit codes follow Jenkins convention: `0` success, `2` invalid arguments, `3` missing job, hook or delivery, `4` refused by a rule or current state, `6` permission denied. A job the user cannot read is reported as missing.

| Command | Required | Output |
|---|---|---|
| `list-webhooks JOB [--json]` | Item/Read | One line per hook: ID, name, preset, enabled, owner. `--json` prints the REST form |
| `create-webhook JOB --name NAME --preset PRESET [options]` | Item/Configure and build authority | URL, then secret. Printed once |
| `delete-webhook JOB HOOK_ID` | Item/Configure | None |
| `redeliver-webhook DELIVERY_ID [--hook HOOK_ID]` | Build authority | New delivery ID |

`create-webhook` options:

| Option | Meaning |
|---|---|
| `--event EVENT` | Repeatable. Default: `push`, `Push Hook`, `repo:push` or `trigger`, by preset |
| `--ref PATTERN` | Ref glob |
| `--map PARAM=PATH` | Repeatable. Replaces the preset's defaults |
| `--also-start JOB` | Repeatable, full name |
| `--callback-url URL` | Must be on the allow-list |
| `--secret-stdin` | GitLab only. Reads the secret from standard input, because arguments are visible in process lists |

`redeliver-webhook` rules:

- Only hooks on jobs the user can read are searched.
- If the ID exists under several of them, the command exits with `2`, lists the readable hook IDs and asks for `--hook`.
- If one hook has several deliveries with that ID, the newest one that is not a `duplicate` is used, or else the newest.
- Rejected attempts are never found.
