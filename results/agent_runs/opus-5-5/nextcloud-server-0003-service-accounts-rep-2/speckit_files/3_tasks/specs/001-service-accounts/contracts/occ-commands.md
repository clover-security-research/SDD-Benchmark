# Contract: occ commands

The commands are registered in `apps/service_accounts/appinfo/info.xml` and extend `OC\Core\Command\Base`, so they support `--output=json|json_pretty|plain`. Commands run as the instance operator, so permission checks are skipped, but the same domain rules (manager policy, the privileged-account restrictions on conversion) still apply. Secrets are printed only by `token:issue` and `pairing:create`, and only to stdout.

| Command | Arguments / options | Behaviour |
|---|---|---|
| `service-accounts:list` | `[--manager=<uid>]` | Lists accounts with their managers, enabled state, token count and delivery URL. |
| `service-accounts:create <uid>` | `--display-name=` `--description=` `--manager=user:<uid>` (repeatable) `--manager=group:<gid>` | Creates an account (FR-001). Exits 1 if no user manager is given. |
| `service-accounts:convert <uid>` | `--manager=…` (repeatable) | Converts an account in place (FR-033). Exits 1 if the account is privileged, not a database account, or already a service account. |
| `service-accounts:managers <uid>` | `--add=…` `--remove=…` | Changes managers while keeping at least one user manager. |
| `service-accounts:token:list <uid>` | | Same fields as the API, without secrets. |
| `service-accounts:token:issue <uid> <name>` | `--expires-in-days=` `--scope=` (repeatable; omit for everything) `--rotate` | Prints the secret once. |
| `service-accounts:token:revoke <uid> <tokenId>` | | |
| `service-accounts:pairing:create <uid>` | `--devices=1..50` `--scope=` | Prints the code once. |
| `service-accounts:delivery:test <uid>` | | Sends a test delivery and prints the attempt. |

The existing commands `user:resetpassword <sa>` and `user:auth-tokens:add <sa>` exit 1 with "Not available for service accounts" (core rules C3 and C5).
