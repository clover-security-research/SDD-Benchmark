# Contract: Errors, audit, events and metrics

## Requester errors

Every message starts with `<namespace>/<config>/<webhook>: `.

| Case | HTTP status | Text after the prefix |
|---|---|---|
| Rejected | Webhook's code if 400–499, else 403 | Webhook's message, or `denied the request without explanation` |
| Non-2xx response | 500 | `webhook returned HTTP 404: <first 1 KiB of body>` |
| Malformed response | 500 | `invalid response (HTTP 200): <reason>: <first 1 KiB of body>` |
| Connection or TLS failure | 500 | The connection or TLS error text |
| Timeout | 500 | `timed out after 10s`, or that the 30-second total was reached |
| Destination refused | 500 | `destination "<host>" is not allowed` |
| Secret missing or not shared | 500 | `credential <namespace>/<name> does not exist or is not shared with namespace "<ns>"` |
| Destination not approved for credential | 500 | `destination "<host:port>" is not approved for credential <namespace>/<name>` |
| Concurrency limit | 500 | `too many calls in flight for this team (limit 20)` |
| Coverage unknown | 503, retriable | What could not be read (no webhook prefix) |

Non-printable characters are escaped and credentials redacted before truncation.

## Audit annotations

All are at Metadata level, with keys under `namespaced-webhook.admission.k8s.io`. `<n>` counts up within a request.

| Key | When |
|---|---|
| `mutating.namespaced-webhook.admission.k8s.io/call_<n>` | Each mutating call |
| `validating.namespaced-webhook.admission.k8s.io/call_<n>` | Each validating call |
| `paused.namespaced-webhook.admission.k8s.io/config_<n>` | Each paused config that would have matched |

```json
{
  "namespace": "payments-prod",
  "configuration": "egress-sidecar",
  "webhook": "sidecar.payments.example.com",
  "allowed": true,
  "mutated": true,
  "failedOpen": false,
  "changedFields": ["/spec/containers/1"],
  "changedFieldsTruncated": false,
  "annotations": {"ticket": "PAY-12"}
}
```

- `category` is added for any failed call, and `discarded: true` when a patch or Namespace result was dropped.
- `changedFields` are JSON pointers without values. `annotations` are those returned by the webhook.
- Patch values are never recorded by this feature at any level.
- Entries are bounded individually; a large `deletecollection` can still produce many. Audit log truncation options apply.

## Events

`WebhookCallFailed` and `WebhookTimeout`, type Warning, on the config. At most one per config and reason every 5 minutes. Same content rules as `status.lastError`: no response bodies, webhook messages or object content.

## Metrics (ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_namespaced_webhook_call_duration_seconds` | Histogram | `namespace`, `configuration`, `type`, `result` |
| `apiserver_namespaced_webhook_rejections_total` | Counter | `namespace`, `configuration`, `type`, `category` |
| `apiserver_namespaced_webhook_paused` | Gauge (0 or 1) | `namespace`, `configuration`, `type` |

`type` is `validating` or `mutating`. `result` is `allowed`, `rejected`, `failed` or `failed_open`. Series are removed when the config is deleted.
