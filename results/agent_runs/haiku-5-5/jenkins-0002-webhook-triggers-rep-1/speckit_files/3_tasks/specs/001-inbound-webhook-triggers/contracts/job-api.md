# Contract: Command-Line Operations and Read-Only JSON API

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Covers FR-041 (CLI) and FR-042 (read-only programmatic access). Implemented in `jenkins.webhook.cli` (CLI, research.md D-15) and `jenkins.webhook.WebhookJobAction`/`DeliveriesJobAction` (JSON). Permissions use the existing job permissions; no new roles (spec Assumptions).

## Permissions

| Operation | Permission |
|-----------|-----------|
| List webhooks (no secrets) | `Item.READ` |
| List deliveries and read delivery details | `Item.READ` (FR-037) |
| Create, edit, delete webhook; regenerate secret; take ownership | `Item.CONFIGURE` (FR-009, FR-010) |
| Redeliver | `Item.BUILD` on the job and a non-`REJECTED` delivery (FR-039, FR-040) |

## CLI (FR-041)

Commands are invoked through the existing Jenkins CLI (`java -jar jenkins-cli.jar ...`). All take `JOB` as a full job name.

### `list-webhooks JOB`

- Output: one row per webhook: `id`, `name`, `preset`, `owner`, `enabled`, `events`. Never prints the secret.
- Exit code 0.

### `create-webhook JOB --name NAME --preset {github|gitlab|bitbucket-cloud|generic} [--event EVENT]... [--ref-pattern GLOB] [--map PARAM=PATH]... [--also-start JOB]... [--callback URL] [--gitlab-secret-stdin]`

- Creates the webhook owned by the invoking user.
- Prints the webhook URL and the generated secret **once**, on standard output, and nothing else secret-related afterward.
- With `--gitlab-secret-stdin` (GitLab preset only), reads the secret from standard input (≥ 16 chars) instead of generating one, so it does not appear in shell history.
- Exit code 0 on success; non-zero with the validation message on failure (including the 21st webhook on a job).

### `delete-webhook JOB WEBHOOK_ID`

- Deletes the webhook and its configuration; its stored deliveries are removed. Requires `Item.CONFIGURE`.

### `redeliver-delivery JOB WEBHOOK_ID DELIVERY_ID`

- Starts a redelivery (D-20). Prints the new delivery id (`<original>-r<n>`).
- Requires `Item.BUILD`; a `REJECTED` delivery is refused with an explanation.

## Read-only JSON API (FR-042)

Served under the job and webhook pages with Jenkins' standard `api/json` convention.

### `GET /job/<JOB>/webhooks/api/json`

```json
{
  "webhooks": [
    {
      "id": "3f9c0a1e7b2d4c58a1e0f2d3c4b5a697",
      "name": "monorepo-push",
      "preset": "GITHUB",
      "owner": "alice",
      "enabled": true,
      "events": ["push", "pull_request"],
      "refPattern": "refs/heads/main",
      "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
      "additionalJobs": ["halden/services/svc-billing"],
      "callbackUrl": null,
      "urlPath": "/webhook/3f9c0a1e7b2d4c58a1e0f2d3c4b5a697/"
    }
  ]
}
```

- No `secret` field, ever (FR-042).

### `GET /job/<JOB>/deliveries/api/json?webhook=<WEBHOOK_ID>&limit=<n>`

- Returns up to `limit` (default 500, max 500) deliveries of the webhook, newest first, with the same detail as the UI (FR-036): `deliveryId`, `receivedAt`, `sourceAddress`, `event`, `outcome`, `reason`, `headers` (all), `queryString`, `body` (as text up to 5 MB, or base64 when not valid UTF-8), `derivedParameters`, `builds`, `failures`, `callback`, `originalId`.
- Omitting `webhook` returns the deliveries of every webhook on the job, each carrying its `webhookId`.

```json
{
  "deliveries": [
    {
      "deliveryId": "72d3162e-cc78-11e3-81ab-4c9367dc0958",
      "webhookId": "3f9c0a1e7b2d4c58a1e0f2d3c4b5a697",
      "receivedAt": "2026-12-24T10:15:03Z",
      "sourceAddress": "140.82.112.4",
      "event": "push",
      "outcome": "filtered",
      "reason": "filtered: ref \"refs/heads/feature/x\" does not match \"refs/heads/main\"",
      "headers": [{"name": "X-GitHub-Event", "value": "push"}],
      "queryString": "",
      "body": "{\"ref\":\"refs/heads/feature/x\"}",
      "derivedParameters": [{"name": "BRANCH", "value": "refs/heads/feature/x", "truncated": false, "missingPath": false}],
      "builds": [],
      "failures": [],
      "callback": null,
      "originalId": null
    }
  ]
}
```

- Timestamps are ISO-8601 UTC.
- The auto-refreshing Deliveries page polls this endpoint every 5 s (research.md D-19).

### `GET /job/<JOB>/webhooks/<WEBHOOK_ID>/api/json` and `POST /job/<JOB>/deliveries/<DELIVERY_ID>/redeliver`

- Single-item variants. The redeliver `POST` requires a crumb (it is not under `/webhook/`), `@RequirePOST`, and `Item.BUILD`.

## Errors

| Case | HTTP status (JSON API) | CLI |
|------|------------------------|-----|
| Job not found or not readable | 404 | "No such job" |
| Missing permission | 403 | "Permission denied" |
| Webhook or delivery not found | 404 | "No such webhook/delivery" |
| Redelivery of a rejected delivery | 409 with `{"error": "not-redeliverable"}` | Explanation |
| Feature disabled (`jenkins.webhook.enabled=false`) | 404 | "Webhooks are disabled on this controller" |
