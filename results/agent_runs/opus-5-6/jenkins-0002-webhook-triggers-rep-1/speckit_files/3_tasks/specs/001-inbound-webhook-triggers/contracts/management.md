# Contract: UI, REST API and CLI

All paths go through the same service, so permissions, validation and redaction are identical. Permissions are defined in [data-model.md](../data-model.md#who-may-change-what). Without Item/Read the response is that of any hidden job.

## Pages and endpoints under `job/<name>/webhooks/`

| Path | Method | Purpose |
|---|---|---|
| (index) | GET | Hook list, **Add webhook** |
| `new`, `create` | GET, POST | Form; creates and shows the secret once |
| `<hook-id>/` | GET | Owner (at the top), settings, change entries, Generic `curl` example |
| `<hook-id>/configSubmit` | POST | Edit |
| `<hook-id>/enable`, `disable`, `takeOwnership`, `doDelete` | POST | |
| `<hook-id>/regenerateSecret` | POST | New secret, shown once |
| `<hook-id>/signUrl` | POST | Complete signed URL for the given parameters |
| `<hook-id>/deliveries/` | GET | Accepted and rejected lists |
| `<hook-id>/deliveries/<seq>/` | GET | Details |
| `<hook-id>/deliveries/<seq>/redeliver` | POST | Redeliver |
| `convert` | POST | Convert "Trigger builds remotely" |

Writes need a crumb, or an API token as elsewhere in Jenkins. Responses containing a secret or signed URL have `Cache-Control: no-store`, and neither is logged. Refusals: `403` missing permission, `400` invalid input, `409` for redelivering a rejected delivery or through a disabled hook.

## Read API

`webhooks/api/json`:

```json
{"hooks": [{"id": "3f0c…", "name": "github", "preset": "GITHUB", "url": "https://jenkins.example/webhook/3f0c…/",
  "owner": "alice", "ownerValid": true, "enabled": true, "hasSecret": true, "events": ["push"], "refPattern": "refs/heads/main",
  "mappings": [{"parameter": "BRANCH", "path": "$.ref"}], "alsoStart": [{"job": "svc-billing"}, {"hidden": true}],
  "callbackUrl": null, "approvedCallbackDestinations": [],
  "changes": [{"time": 1798066800000, "user": "alice", "type": "created", "fields": []}]}]}
```

`webhooks/<hook-id>/deliveries/api/json?depth=1`:

```json
{"deliveries": [{"id": "72d3…", "receivedAt": 1798066800000, "sourceIp": "192.0.2.1", "event": "push",
  "outcome": "triggered", "reason": null, "redeliveryOf": null, "requestedBy": null, "proof": "valid",
  "headers": [{"name": "X-Hub-Signature-256", "value": "[redacted]"}], "query": "", "body": "{…}",
  "parameters": [{"name": "BRANCH", "value": "refs/heads/main"}],
  "builds": [{"job": "payments-api", "number": 42, "result": "SUCCESS", "url": "…", "reason": null}, {"hidden": true}],
  "callback": {"state": "SENT", "url": "…", "statusCode": 200, "latencyMillis": 80, "response": "ok", "reason": null}}],
 "rejected": [{"time": 1798066800000, "sourceIp": "192.0.2.9", "event": "push", "id": "x", "reason": "wrong signature"}]}
```

`depth=0` omits headers, query, body and parameters.

## CLI

| Command | Output |
|---|---|
| `list-webhooks <job>` | ID, name, preset, owner, enabled, one hook per line |
| `create-webhook <job> --preset github\|gitlab\|bitbucket-cloud\|generic --name <name> [--event <e>]… [--ref <pattern>]` | URL, then secret, once |
| `delete-webhook <job> <hook-id>` | |
| `redeliver-webhook <job> <delivery-id> [--hook <hook-id>]` | New delivery ID. `--hook` is required if several hooks have that ID |

Without `--event`, `create-webhook` selects `push` for GitHub, `Push Hook` for GitLab, `repo:push` for Bitbucket Cloud and `trigger` for Generic. Exit codes follow existing `CLICommand` conventions (2 bad argument, 3 not found, 4 refused by state, 6 permission).

## Administration

- **Manage Jenkins → System → Webhooks**, and configuration as code under `unclassified: webhooks:` with the fields in the data model.
- `/manage/webhook-metrics/` and `…/api/json` (Overall/SystemRead): deliveries per minute by outcome, acknowledgement latency, backlog depth, time to build start, callback success rate.

## Job configuration XML

Hooks appear as one `<jenkins.triggers.webhook.WebhookJobProperty>` under `<properties>`. Uploads follow [research R2](../research.md). The secret is an envelope usable only by that hook on that controller.
