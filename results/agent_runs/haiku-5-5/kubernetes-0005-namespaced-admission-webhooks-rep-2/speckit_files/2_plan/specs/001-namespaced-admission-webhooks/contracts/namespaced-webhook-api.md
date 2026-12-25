# Contract: Namespaced Webhook API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Plan**: [plan.md](../plan.md)

This is the user-facing contract: the API kinds, the annotation, the status fields, the error text, the audit key, the metrics, and the event reasons. Field definitions are in the data model.

## API surface

| Item | Value |
|---|---|
| Group/version | `admissionregistration.k8s.io/v1alpha1` |
| Kinds | `NamespacedValidatingWebhookConfiguration`, `NamespacedMutatingWebhookConfiguration` |
| Resources | `namespacedvalidatingwebhookconfigurations`, `namespacedmutatingwebhookconfigurations` |
| Scope | Namespaced |
| Subresources | `status` |
| Gate | `NamespacedAdmissionWebhooks` (alpha, default off) |
| Short names | None (Assumptions, PRD Q1) |

Only the `v1alpha1` version is served (FR-050). The kinds are not served when the gate is off.

## RBAC contract

| Verb | Subject holds in namespace | Result |
|---|---|---|
| create, update, patch, delete | `admin` (using the RBAC they already hold) | Allowed (FR-043) |
| get, list, watch | `view` | Allowed, including `status` (FR-044) |
| create, update, patch, delete | `edit` only | Refused by normal authorization (FR-045) |
| Reference `authSecretRef` | Can `get` the referenced Secret | Write allowed (FR-024) |

## Annotation contract

| Key | Value | Meaning |
|---|---|---|
| `admission.k8s.io/paused-until` | RFC 3339 time, at most 30 minutes after the write | While now is before this time, the config's own webhooks are not called (FR-033, FR-034). Unpausing: remove the key or set a past time. |

## Error text contract

Each message names the config and webhook. Placeholders are in angle brackets.

| Case | Message format | Source |
|---|---|---|
| Webhook rejection | `<namespace>/<config>/<webhook>: <webhook status message>` | FR-038 |
| Non-success HTTP status | `<namespace>/<config>/<webhook>: webhook returned HTTP <status>: <first 1 KiB of body>` | FR-039 |
| Malformed AdmissionReview | `<namespace>/<config>/<webhook>: malformed AdmissionReview response: <first 1 KiB of body>` | US5-3 |
| Connection or TLS failure | `<namespace>/<config>/<webhook>: call failed: <connection or TLS error text>` | FR-039 |
| Timeout | `<namespace>/<config>/<webhook>: call timed out after <n>s` | FR-039, FR-042 |
| Redirect limit | `<namespace>/<config>/<webhook>: more than 3 redirects` | FR-027 |
| Bearer echoed in body | The exact credential value is replaced with `[REDACTED]` before display or storage | FR-040 |
| Limit exceeded | `<limit> namespaced <kind> configurations per namespace; this namespace has <count>` | FR-009 |
| Webhook count | `a configuration may hold at most 10 webhooks; this one has <count>` | FR-009 |
| Missing Secret key | `Secret <namespace>/<name> has no key <key>` (never the value) | Edge cases |
| Secret not readable | `Secret <namespace>/<name> is not readable by the submitter (no read access)` | FR-024 |
| Pause too far ahead | `pause-until may be at most 30 minutes after the write` | FR-033 |
| Pause malformed | `pause-until must be an RFC 3339 time` | Edge cases |
| Excluded namespace | `namespace <name> is excluded from namespaced webhooks` | FR-019 |
| Audit key too long | `<namespace>.<config>.<webhook>` must be at most 63 characters so its audit key is valid | Research R11 |

No message contains the Secret value (FR-026).

## Status contract

| Field | Meaning |
|---|---|
| `coveredNamespaces` | Count of covered namespaces (FR-041) |
| `lastCallTime` | Time of the last call (US8-3) |
| `lastError` | Same text as the user-visible error, redacted; empty on success (FR-041) |
| `paused` | `true` while the pause is in effect (FR-036) |
| `conditions[TeamLabelMissing]` | `True` for a `Team`-scoped config in a namespace without the team label (FR-015) |

Status updates are coalesced: written on error change, pause change, or at most every 30 seconds (Research R9).

## Event contract

| Reason | When | Object |
|---|---|---|
| `WebhookCallFailed` | A call fails for a reason other than timeout | The config |
| `WebhookTimeout` | A call times out | The config |

## Audit contract

| Key | Value |
|---|---|
| `namespaced-webhook.admission.k8s.io/<namespace>.<config>.<webhook>` | `allowed=<bool>,mutated=<bool>` |

One annotation per call (FR-052). No patch body (FR-053). The audit user stays the requester.

## Metrics contract

| Metric | Type | Labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_duration_seconds` | histogram | `namespace`, `configuration`, `webhook`, `call_type`, `rejected` |
| `apiserver_admission_namespaced_webhook_rejections_total` | counter | `namespace`, `configuration`, `webhook`, `call_type`, `reason` |
| `apiserver_admission_namespaced_webhook_paused` | gauge | `namespace`, `configuration` |

`call_type` is `validating` or `mutating`. The metric names follow the existing `apiserver_admission_webhook_*` names. They are reviewed before merge.

## kubectl contract (follow-up change, R14)

| Command | Behaviour |
|---|---|
| `kubectl create nvwc <name> ...` | Creates a `NamespacedValidatingWebhookConfiguration` |
| `kubectl create nmwc <name> ...` | Creates a `NamespacedMutatingWebhookConfiguration` |
| `kubectl admission pause <config> --for <duration>` | Sets `admission.k8s.io/paused-until`; the server enforces the 30-minute maximum |

Exact flags follow the PRD examples. The server does not require these commands.
