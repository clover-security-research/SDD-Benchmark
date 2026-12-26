# Contract: Errors, Status, Events, Metrics and Audit

**Common rule**: none of these ever contain a credential, a response body, a request object, or raw transport error text. The webhook's own message appears only in the rejection shown to the requester.

## Errors shown to the requester

`<id>` is `<namespace>/<config>/<webhook>`.

| Case | Code | Message |
|---|---|---|
| Denied | 403 | `<id>: denied the request: <message, up to 1 KiB>` |
| Denied without a message | 403 | `<id>: denied the request without explanation` |
| Failed call | 500 | `<id>: webhook call failed: Timeout` |
| Failed call with HTTP status | 500 | `<id>: webhook call failed: HTTPStatus (404)` |
| Exempt requester's Pod (FR-014) | 403 | `namespaced webhooks changed this pod so that it violates PodSecurity "restricted:latest": <reasons>; changed by: <id>, ...` |

`<id>` is always at the start of the status message. `kubectl` puts its own `Error from server` text before it.

## Status

Fields are in the [data model](../data-model.md#configuration-status). Each API server writes at most once a minute per config, and merges by latest time.

## Events

On the config, in its namespace, after 3 failed calls of a webhook in 5 minutes. At most one per webhook and reason every 5 minutes.

| Reason | Type | Message |
|---|---|---|
| `WebhookTimeout` | Warning | `webhook "<name>" timed out 3 times in the last 5 minutes` |
| `WebhookCallFailed` | Warning | `webhook "<name>" failed 3 times in the last 5 minutes; last failure: HTTPStatus (401)` |

## Metrics

All ALPHA. Common labels: `type` (`validating` or `mutating`), `config_namespace`, `config`.

| Metric | Type | Extra labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_call_duration_seconds` | Histogram | `outcome`: `allowed`, `denied`, `failed`, `failed_open` |
| `apiserver_admission_namespaced_webhook_rejections_total` | Counter | `reason`: `denied` or a failure category |
| `apiserver_admission_namespaced_webhook_paused` | Gauge, 0 or 1 | none |

- A denial or failure on a Namespace object does not count as a rejection.
- All series for a config are removed when it is deleted.
- Existing `apiserver_admission_webhook_*` metrics do not include namespaced webhooks.
- The shared match-condition metrics (`apiserver_admission_match_condition_*`) do include them, by webhook name only.

## Audit annotations

Recorded at `Metadata` level and above. `<uid>` is the UID of the `AdmissionReview`, or a generated one for a paused webhook.

`call.namespaced-webhook.admission.k8s.io/<uid>`:

```json
{
  "configNamespace": "payments-prod",
  "configKind": "NamespacedMutatingWebhookConfiguration",
  "config": "sidecar",
  "webhook": "pods.inject.payments.example",
  "outcome": "allowed",
  "changed": true,
  "changedPaths": ["/spec/containers/1", "/metadata/labels/team-sidecar"],
  "changedPathsTruncated": false
}
```

| Field | Values |
|---|---|
| `outcome` | `allowed`, `denied`, `failed`, `failedOpen`, `paused` |
| `category`, `httpStatusCode` | Present on failure |
| `notEnforced` | `true` when a denial or failure on a Namespace object did not block |
| `changedPaths` | JSON Pointers without values, sorted, up to 50 and 4 KiB. Only changes that were kept |

`annotations.namespaced-webhook.admission.k8s.io/<uid>`: a JSON object with the annotations supplied by the webhook, up to 1 KiB, and `"truncated": true` if shortened.

The configuration object's own audit events show who paused it and when.
