# Contract: Web Pages, API and CLI

All paths are relative to `job/<name>/`. Reading requires Item/Read. Every change requires `POST` with a crumb (or API token), plus the permissions in the [data model](../data-model.md#permission-rules).

## Pages

| Path | Content |
|---|---|
| `webhooks/` | Hooks, **Add webhook**, conversion notice |
| `webhooks/deliveries/` | Deliveries of all hooks of the job, filter by hook and outcome |
| `webhooks/<hook-id>/` | Owner first, then URL, settings, parameter URL generator, `curl` example (Generic), change log |
| `webhooks/<hook-id>/deliveries/` | Deliveries, and separately rejected calls |
| `webhooks/<hook-id>/deliveries/<key>/` | Headers, query and body next to parameters, targets, callback, **Redeliver** |

The hook page also shows:

- a warning before create and take-ownership that builds run with the user's permissions and that people who can change target jobs influence them (FR-008);
- a prompt to take ownership if the owner is missing or disabled;
- a warning that regenerating the secret invalidates parameter URLs;
- advice not to put credentials in bodies, and a note that calls without a delivery ID cannot be recognised as retries.

Bodies, headers and callback responses are rendered as escaped text.

## Actions

| `POST` path | Result |
|---|---|
| `webhooks/create` | JSON `{id, url, secret}`; the only time the secret is returned |
| `webhooks/<hook-id>/update`, `enable`, `disable`, `delete` | Redirect or `204` |
| `webhooks/<hook-id>/regenerateSecret` | JSON `{secret}`; for GitLab an optional supplied secret, which is not echoed |
| `webhooks/<hook-id>/takeOwnership` | `204` |
| `webhooks/<hook-id>/parameterUrl` | JSON `{url}` with a signed query |
| `webhooks/<hook-id>/deliveries/<key>/redeliver` | `202` with JSON `{delivery}` |
| `webhooks/convertRemoteTrigger` | As `create` |
| `webhooks/removeRemoteTrigger` | `204` |

Responses containing a secret or signed URL carry `Cache-Control: no-store`.

Statuses: `400` invalid input, `403` missing permission, `404` not found, `409` for a hook limit reached, a disabled hook or an unauthenticated delivery on redelivery, `503` backlog full.

## JSON API

`webhooks/api/json`

```json
{"hooks": [{
  "id": "…", "name": "GitHub", "url": "https://jenkins.example/webhook/…/", "preset": "GITHUB",
  "enabled": true, "owner": "alice", "ownerValid": true,
  "events": ["push"], "refPattern": "refs/heads/main",
  "mappings": [{"parameter": "BRANCH", "path": "$.ref"}],
  "alsoStart": ["svc-billing"], "hiddenAlsoStartCount": 1,
  "callbackUrl": "https://deploy.example/result", "allowedCallbackHosts": [],
  "createdBy": "alice", "createdAt": 0, "editedBy": "bob", "editedAt": 0
}]}
```

`webhooks/<hook-id>/deliveries/api/json?depth=1`

```json
{"deliveries": [{
  "key": "…", "id": "…", "receivedAt": 0, "sourceIp": "192.0.2.1", "event": "push",
  "outcome": "triggered", "reason": null, "original": null, "requestedBy": null,
  "headers": [{"name": "X-Gitlab-Token", "value": "[redacted]"}],
  "query": "", "body": "{…}", "bodyWithheldReason": null,
  "parameters": [{"name": "BRANCH", "value": "main", "source": "body", "truncated": false}],
  "targets": [{"job": "svc-billing", "state": "COMPLETED", "number": 7, "result": "SUCCESS", "url": "…", "reason": null}],
  "hiddenTargetCount": 1,
  "callback": {"state": "SUCCEEDED", "destination": "https://deploy.example/result", "status": 200, "latencyMs": 85, "response": "ok", "reason": null}
}], "rejected": []}
```

- Without `depth=1`, headers, query, body, parameters and response are omitted.
- Bodies are read one at a time. Use `tree=deliveries[…]{0,20}` for a range.
- Masked values are `****`; redacted ones are `[redacted]`.
- Jobs the viewer cannot see are only counted. Their names are also removed from reasons.
- Secrets are never exported. `job/<name>/api/json` contains no hook data.

`manage/webhooks/api/json` (Overall/SystemRead) returns, for the last 60 minutes: deliveries per minute by outcome, acknowledgement latency and delivery-to-start time (median, p95, p99), current backlog and callback success rate.

## CLI

| Command | Output |
|---|---|
| `list-webhooks <job>` | One line per hook: ID, preset, enabled state, owner, name |
| `create-webhook <job> --preset github\|gitlab\|bitbucket-cloud\|generic --name <name> [--event <event>]… [--ref-pattern <glob>]` | URL and secret, once |
| `delete-webhook <job> <hook-id>` | Nothing |
| `redeliver-webhook <job> <delivery-id> [--hook <hook-id>]` | New delivery ID |

- Without `--event`, the defaults are `push`, `Push Hook`, `repo:push` or `trigger`.
- `redeliver-webhook` finds the original delivery with that ID, not its duplicates. If several hooks have one, it fails and asks for `--hook`.
- Exit codes follow `CLICommand`: 0 success, 3 invalid argument, 4 illegal state, 5 abort, 6 missing permission.
- Permission checks, redaction and masking are the same as in the UI.
