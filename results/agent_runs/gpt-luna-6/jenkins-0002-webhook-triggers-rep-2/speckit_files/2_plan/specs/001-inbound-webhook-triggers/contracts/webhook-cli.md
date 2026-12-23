# CLI Contract: Inbound Webhook Triggers

The commands are Jenkins `CLICommand` extensions and use the authenticated CLI identity. `JOB` is resolved using normal Jenkins CLI item resolution. Commands check permissions explicitly and return a non-zero exit code on validation, lookup, or authorization failure.

## Commands

| Command | Permission | Behavior |
|---|---|---|
| `webhook-list JOB [--format json]` | `Item.READ` | List hooks without any secret values. JSON output follows the job JSON hook representation. |
| `webhook-create JOB --name NAME --provider PRESET --event EVENT [--event EVENT ...] [--ref GLOB] [--map PARAM=PATH ...] [--target FULL_NAME ...] [--callback URL] [--disabled]` | `Item.CONFIGURE` | Create a hook with generated secret. GitLab also accepts `--secret SECRET` for a user-selected GitLab token. Prints the generated secret and endpoint once as structured output. |
| `webhook-delete JOB HOOK_ID` | `Item.CONFIGURE` | Delete the selected hook and its retained deliveries. |
| `webhook-redeliver JOB HOOK_ID RECORD_ID` | `Item.READ` | Durably create and enqueue a redelivery with a new delivery ID, linked to the source record. Provider secret validation is skipped. |

## Output

List and mutation output is UTF-8. `--format json` produces machine-readable output; human output includes IDs, names, provider, enabled state, and endpoint but never a secret. Create output is the only list or management operation that returns the generated secret. The caller is responsible for storing that one-time value securely.

Example create result:

```json
{
  "id": "opaque-hook-id",
  "name": "main branch build",
  "provider": "GITHUB",
  "endpoint": "{JENKINS_URL}/webhook/opaque-hook-id",
  "secret": "generated-secret-returned-once"
}
```

Errors go to standard error and must not include secret values. CLI commands use the same validation and persistence path as the job JSON API and UI so that all management surfaces have identical behavior.
