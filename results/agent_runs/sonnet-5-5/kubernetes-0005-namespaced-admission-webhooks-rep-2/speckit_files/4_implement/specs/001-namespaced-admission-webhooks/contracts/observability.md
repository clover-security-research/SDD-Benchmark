# Contract: Metrics, Audit, Events

## Metrics
| Name | Type | Labels |
|------|------|--------|
| `apiserver_admission_namespaced_webhook_duration_seconds` | histogram | `namespace`, `config`, `webhook`, `type` (validating/mutating), `rejected` |
| `apiserver_admission_namespaced_webhook_rejection_count` | counter | `type`, `reason` ∈ {webhook_denied, call_failed, timeout, budget_exceeded, credential_error, destination_refused} |
| `apiserver_admission_namespaced_webhook_paused` | gauge | `namespace`, `config` |

Cardinality guard: only the first 500 distinct `(namespace, config, webhook)` tuples get their own series; the rest use `other`.

## Audit
One annotation per call: key `<namespace>.<config>.<webhook>.namespaced.admission.k8s.io/call` (suffix fixed), value `{"allowed":bool,"mutated":bool,"paths":[{"op":"add","path":"/metadata/labels/cost-center"}],"discarded":["pod-security.kubernetes.io/enforce"],"skipped":"paused"}`. Values are never recorded. The audit user stays the requester. A pause write is audited normally with the actor's identity.

## Events (on the config)
`WebhookCallFailed`, `WebhookTimeout` after repeated failures (rate-limited); `Paused` on each pause write.
