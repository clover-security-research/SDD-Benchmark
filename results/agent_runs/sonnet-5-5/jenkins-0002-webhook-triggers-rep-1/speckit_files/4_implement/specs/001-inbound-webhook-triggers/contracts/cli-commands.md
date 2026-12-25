# CLI contracts (`hudson.cli`)

| Command | Arguments | Behaviour | Permission |
|---|---|---|---|
| `list-webhooks JOB` | | One line per hook: id, name, preset, enabled, owner. Never prints secrets. | Item/Read |
| `create-webhook JOB --name N --preset P [--events E...] [--ref-pattern G] [--map NAME=JSONPATH...] [--also-start JOB...] [--callback-url U] [--secret S (GitLab only)]` | | Creates hook, prints URL path and the secret once. | Item/Configure |
| `delete-webhook JOB HOOK` | | Deletes hook. | Item/Configure |
| `redeliver-webhook JOB HOOK DELIVERY` | | Prints new delivery ID; runs as caller. | Item/Configure + Item/Build |

Errors use the standard `CLICommand` exit codes (3 for permission, 4 for validation, matching existing commands).
