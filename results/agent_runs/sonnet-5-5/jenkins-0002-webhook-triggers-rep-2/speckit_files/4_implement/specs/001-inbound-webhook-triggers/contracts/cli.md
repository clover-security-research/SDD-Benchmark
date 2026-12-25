# Contract: CLI commands

Registered as `@Extension` `CLICommand`s in `hudson.cli`. They are hidden and fail with "not found" when the feature is switched off.

| Command | Arguments | Permission | Output |
|---|---|---|---|
| `list-webhooks JOB` | `--format` text or json | Read | One line per hook: name, preset, enabled, owner, URL. No secrets. |
| `create-webhook JOB --preset {github\|gitlab\|bitbucket\|generic} --name NAME [--event E]... [--ref-pattern GLOB] [--map PARAM=PATH]... [--also-start JOB]... [--callback-url URL] [--secret S]` | | Configure, and Build on each `--also-start` job | Prints the hook URL and the secret **once**. The caller becomes owner. `--secret` is only for the gitlab preset. |
| `delete-webhook JOB NAME` | | Configure | |
| `redeliver-webhook JOB NAME DELIVERY_ID` | | Build | The new delivery ID |

Exit codes follow existing commands: `0` success, `3` for a permission or not-found error (`AccessDeniedException`/`IllegalArgumentException` through `CLICommand`), `1` for validation errors.
