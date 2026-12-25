# Contract: CLI

Same permission checks as the UI; commands are absent when the feature is switched off.

| Command | Arguments | Permission | Output |
|---|---|---|---|
| `list-webhooks` | `JOB` | Item.READ | one line per hook: id, name, preset, enabled, owner (never secret) |
| `create-webhook` | `JOB --preset github\|gitlab\|bitbucket\|generic --name NAME [--event E]... [--ref-pattern GLOB] [--callback-url URL]` | Item.CONFIGURE | hook id, URL path, and the secret once on stdout |
| `delete-webhook` | `JOB HOOK-ID` | Item.CONFIGURE | confirmation |
| `redeliver-webhook` | `JOB DELIVERY-ID` | Item.BUILD on the job and all also-start jobs | new delivery ID |

Exit codes follow `CLICommand` conventions (3 for permission/validation failure, 4 for unknown job or hook). Hook limit (20) and also-start rules produce a clear error.
