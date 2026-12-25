# Contract: Reporting (Events, Audit, Metrics, Status)

**Feature**: `001-namespaced-admission-webhooks` | **Scope**: what operators and reviewers can observe

Everything here is subject to FR-017: no credential value appears in any of it.

## Events (FR-028)

Recorded on the configuration object.

| Reason | Type | When | Message |
|---|---|---|---|
| `WebhookCallFailed` | `Warning` | A call fails for a reason other than timeout | `<namespace>/<configuration>/<webhook>: <failure text>` (same text as the error) |
| `WebhookTimeout` | `Warning` | A call times out | `<namespace>/<configuration>/<webhook>: timed out after <N>s` |

Repeated events are collapsed by the event recorder's correlator, so a failing webhook does not produce one event per request.

## Audit (FR-032, FR-037, FR-038)

Each namespaced webhook call adds exactly one audit annotation to the request's audit event. The user in the event stays the requester.

| Key | Value | Notes |
|---|---|---|
| `<namespace>/<configuration>/<webhook>` | `allowed=<true\|false>;mutated=<true\|false>` | No patch content (FR-037, A-13) |
| `<namespace>/<configuration>/<webhook>/reinvoke-<n>` | Same format | Used for reinvocation passes after the first. Open point in R-9 |

Setting or clearing `admission.k8s.io/paused-until` is an update to the configuration, so the request's audit event records the requester (FR-032).

## Metrics (FR-039, R-10)

| Name | Type | Labels | Meaning |
|---|---|---|---|
| `apiserver_admission_namespaced_webhook_duration_seconds` | histogram | `namespace`, `configuration`, `webhook`, `type` (`validating`/`mutating`), `rejected` (`true`/`false`) | Duration of each namespaced call |
| `apiserver_admission_namespaced_webhook_rejections_total` | counter | `namespace`, `configuration`, `reason` | Rejections by reason (`denied`, `failed`, `timeout`, `credential`, `redirect`) |
| `apiserver_admission_namespaced_webhook_paused` | gauge | `namespace`, `configuration` | 1 while the configuration is paused, 0 otherwise |

Cardinality is noted in R-10 for review before beta.

## Status (FR-027)

Written through the `status` subresource, throttled as described in R-8.

| Field | Source |
|---|---|
| `coveredNamespaces` | Coverage index (R-3) |
| `lastCallTime` | Time of the most recent call attempt |
| `lastError` | Same text as the most recent error (the form developers see). Empty when the last call succeeded |
| `teamLabelMissing` | True when a `Team`-scoped webhook lives in a namespace without the team label (edge case) |

## Developer-facing error text (SC-003)

For every rejected or failed namespaced call, the error names `<namespace>/<configuration>/<webhook>` and includes either the webhook's message or the HTTP status and response excerpt. These are the forms in [webhook-call.md](./webhook-call.md#response-handling).
