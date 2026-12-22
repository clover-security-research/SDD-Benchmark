# Contract: occ commands

The commands are registered in `appinfo/info.xml` under `<commands>`. They run as the instance administrator and use the same services as the OCS API. Audit entries use the actor `cli`.

| Command | Arguments / options | Behaviour | Exit codes |
|---|---|---|---|
| `service-accounts:create` | `<uid> --display-name= [--description=] --manager=<uid> (repeatable, ≥1) [--manager-group=<gid>]` | Creates an account (FR-001). | 0 ok, 1 validation error (message on stderr) |
| `service-accounts:convert` | `<uid> --manager=<uid> (≥1) [--description=]` | In-place conversion (FR-044–046). Refuses admins, sub-admins, delegated-admin holders and non-Database users. | 0 / 1 |
| `service-accounts:list` | `[--output=plain\|json\|json_pretty]` | Lists accounts with managers, enabled state, token count and next expiry. | 0 |
| `service-accounts:disable` / `:enable` | `<uid>` | FR-007 | 0 / 1 |
| `service-accounts:token:issue` | `<uid> --name= [--expires=<days>] [--scope=<json>]` | Prints the secret once to stdout. | 0 / 1 |
| `service-accounts:badge` | `<userId> [<badge>] [--clear]` | Sets or clears a person's badge number (FR-041 admin edit). | 0 / 1 |

Deleting an account uses core's existing `occ user:delete`, which fires `BeforeUserDeletedEvent`, and the app's cleanup follows (FR-047).
