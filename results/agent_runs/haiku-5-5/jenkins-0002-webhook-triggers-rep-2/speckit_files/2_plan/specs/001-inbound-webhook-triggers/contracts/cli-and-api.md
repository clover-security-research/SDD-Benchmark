# Contract: Command Line and Machine-Readable API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data**: [../data-model.md](../data-model.md)

Two surfaces for scripts: the Jenkins CLI (FR-037) and the JSON views (FR-038). Both expose the same detail as the Deliveries tab, and neither exposes the secret after creation (FR-033).

## Jenkins CLI

Each command is a `CLICommand` under `core/src/main/java/hudson/cli/`. Names follow core's kebab-case convention (for example `CreateJobCommand` → `create-job`). All require the job's permission for the action named.

| Command | Arguments | Permission | Output |
|---|---|---|---|
| `list-webhooks` | `JOB` | Item/Read | Table: hook ID, name, preset, enabled, events, owner. No secret. |
| `create-webhook` | `JOB NAME PRESET` (`--events`, `--ref-pattern`, `--callback-url`, `--map PARAM=PATH`, `--also-start JOB`) | Item/Configure | Prints the hook ID, URL and secret **once**. Stdout only; the secret is not logged. |
| `delete-webhook` | `JOB HOOK_ID` | Item/Configure | Confirmation. Delivery history is removed with the hook. |
| `redeliver-webhook` | `JOB HOOK_ID DELIVERY_ID` | Item/Read and Item/Build (FR-035) | The new delivery ID, and the builds it started. |

Exit codes follow core CLI convention: `0` on success, non-zero with a message on stderr for a usage or permission error.

## JSON views

Standard `api/json` (`hudson.model.Api`) on these views, using `@Exported` beans:

| Path | Returns | Permission |
|---|---|---|
| `{job}/webhooks/api/json` | Hooks: id, name, preset, enabled, events, refPattern, mappings, alsoStart, callbackUrl, owner, history. **No secret.** | Item/Read |
| `{job}/webhooks/hook/{hookId}/deliveries/api/json` | The last N deliveries (default 500): id, providerDeliveryId, receivedAt, sourceAddress, event, outcome, reason, parameters, notes, buildRefs, callback. Headers and body included when `?full=true`. | Item/Read |
| `{job}/webhooks/hook/{hookId}/deliveries/{deliveryId}/api/json` | One delivery, full detail (headers, query and body as received, redacted GitLab token). | Item/Read |

Query parameters: `tree` (standard `api/json` filter) is supported; `full=true` on the deliveries views includes raw content. Raw body is returned as a string in JSON, and as the original bytes when the view is requested with `Accept: application/octet-stream`.

## Redeliver (web)

The Deliveries tab offers **Redeliver** per delivery, except for `rejected` ones (FR-034). It is a POST to `{job}/webhooks/hook/{hookId}/deliveries/{deliveryId}/redeliver`, which requires Item/Read and Item/Build and a valid CSRF crumb (`@RequirePOST`). It returns a redirect to the new delivery.

## Stability

- The CLI argument names and the JSON field names above are the public contract. Changes follow core's compatibility rules: new fields and options may be added; existing ones are not removed or renamed without a deprecation.
- `@since 2.591` on all new public Java APIs.
