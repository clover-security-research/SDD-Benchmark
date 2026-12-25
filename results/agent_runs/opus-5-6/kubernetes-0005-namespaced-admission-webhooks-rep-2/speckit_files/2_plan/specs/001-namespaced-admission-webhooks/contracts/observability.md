# Contract: Audit, metrics, events

## Audit

One annotation per matching webhook call or skip, at `Metadata` level.

Key: `namespaced-webhook.admission.k8s.io/call_<n>`, `n` unique within the request.

```json
{"namespace":"payments-policy","kind":"NamespacedMutatingWebhookConfiguration",
 "configuration":"sidecar","webhook":"inject.payments.example.com",
 "attempt":0,"round":0,"outcome":"Allowed","mutated":true,
 "changedPaths":["/spec/containers/1"],"truncated":false}
```

- `outcome`: `Allowed`, `Denied`, `FailedClosed`, `FailedOpen`, `NotEnforced`, `Paused`, `MutationWithheld`.
- `category` is present on failures, using the status categories.
- `changedPaths` are JSON pointers without values, limited to 4 KiB; `truncated` says if any were dropped.
- `attempt` rises when the server retries after a write conflict. The highest attempt is the one stored.
- Annotations returned by the webhook are discarded.

## Metrics (ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_namespaced_admission_webhook_duration_seconds` | histogram | `namespace`, `type`, `configuration`, `webhook` |
| `apiserver_namespaced_admission_webhook_rejections_total` | counter | as above, `reason` (`denied` or a category) |
| `apiserver_namespaced_admission_webhook_paused` | gauge, 0/1 | `namespace`, `type`, `configuration` |

`type` is `validating` or `mutating`. All series of a config are removed when it is deleted, and those of a webhook when it is removed from its config. The paused gauge is computed at scrape time, so it clears on expiry.

## Events

On the config, type `Warning`, reason `WebhookTimeout` (`Timeout`, `BudgetExhausted`) or `WebhookCallFailed` (all else). Emitted after 3 failures in 5 minutes, at most once per config, reason and 5 minutes. The message has webhook, category, HTTP status and count only.
