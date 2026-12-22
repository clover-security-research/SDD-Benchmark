# Contract: occ Commands

Registered in `apps/service_accounts/appinfo/info.xml` `<commands>`. These are the occ commands. occ runs with instance-admin authority, but it applies the same validation as the API, including the FR-010 guards and the manager rules. Every command supports `--output=json|json_pretty|plain` through `OC\Core\Command\Base`.

| Command | Arguments / options | Behaviour | Exit codes |
|---|---|---|---|
| `service-accounts:create` | `<id> --display-name= --description= --manager-user=* --manager-group=*` | Creates an account. At least one `--manager-user` is required. | 0 ok, 1 validation error (message on stderr) |
| `service-accounts:convert` | `<id> --manager-user=* --manager-group=* [--description=]` | Converts in place (US8). It fails without a manager user and leaves the account unchanged. | 0 / 1 |
| `service-accounts:list` | `[--disabled] [--no-user-manager]` | Lists accounts with managers, token count, delivery state. `--no-user-manager` shows orphans; a column flags managers outside the current policy. | 0 |
| `service-accounts:managers` | `<id> [--add-user=*] [--remove-user=*] [--add-group=*] [--remove-group=*]` | Changes managers; refuses to drop the last user manager. | 0 / 1 |
| `service-accounts:disable` / `:enable` | `<id>` | Same effects as the UI (FR-042) | 0 / 1 |
| `service-accounts:delete` | `<id> [--force]` | Deletes the account (normal user deletion). Asks for confirmation without `--force`. | 0 / 1 |
| `service-accounts:token:list` | `<id>` | Lists credentials (no secrets) | 0 |
| `service-accounts:token:revoke` | `<id> <tokenId>` | Revokes a token | 0 / 1 |

Token issuing is deliberately not offered on the command line, so secrets don't end up in shell history or logs. Admins and managers issue tokens through the UI or API. Every command dispatches the same audit events as the API, with actor `occ`.
