# Contract: CLI commands

**Covers**: FR-047, US6-4, US12. `hudson.cli.CLICommand` extensions in `jenkins.webhooks.cli`, args4j
arguments, i18n short descriptions in `Messages.properties`. Exit codes follow `CLICommand` conventions
(0 OK, 3 bad argument / validation, 6 permission denied, 1 other). When the feature is disabled, every command
fails with exit code 1 and "Webhooks are disabled on this controller".

## `list-webhooks JOB [--format text|json]`

- Permission: `Item.READ` on JOB.
- Output (text, tab-separated): `<hook-id>\t<name>\t<preset>\t<enabled>\t<owner>\t<url>`; json: same objects as REST `webhooks/api/json`.
- Never prints a secret in any form.

## `create-webhook JOB --preset github|gitlab|bitbucket-cloud|generic --name NAME [--event E]… [--ref-pattern GLOB] [--map PARAM=PATH]… [--also-start JOB]… [--callback-url URL] [--allow-callback scheme://host[:port]]… [--require-timestamp] [--disabled] [--secret-stdin]`

- Permission: `Item.CONFIGURE` on JOB; FR-010 applies with the caller as owner (exit 3 with message naming job + permission).
- `--secret-stdin` only for `gitlab` (reads the user's own token from stdin; 16–255 chars).
- Without `--map`, preset default mappings are used.
- Output: `id: <hook-id>`, `url: <url>`, `secret: <secret>` — printed exactly once (generated secret; for `--secret-stdin` the secret line is omitted).

## `delete-webhook JOB HOOK_ID`

- Permission: `Item.CONFIGURE` on JOB. Unknown hook → exit 3.

## `redeliver-webhook JOB DELIVERY_ID [--hook HOOK_ID]`

- Permission: `Item.BUILD` on JOB.
- If DELIVERY_ID exists on several hooks of the job, `--hook` is required (exit 3 otherwise).
- Output: new delivery ID `<original>-r<n>`. Builds run on behalf of the caller (FR-045).
