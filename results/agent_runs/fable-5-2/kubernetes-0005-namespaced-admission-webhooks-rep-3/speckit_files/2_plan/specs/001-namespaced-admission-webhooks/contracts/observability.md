# Contract: Errors, status, events, audit, metrics

`<id>` below is `<namespace>/<config>/<webhook>`, the namespace being the config's home namespace.

## Errors returned to the requester

| Case | HTTP | Message |
|---|---|---|
| Denial | Code from the webhook's `status`, default 400 | `<id>: <webhook message>` |
| Call failure, `failurePolicy: Fail` | 500 | `<id>: failed calling webhook: <cause>` |
| Dry-run with side effects | 400 | `<id>: dry run is not supported by this webhook` |

`<cause>` is one of:

| Category | Text |
|---|---|
| Non-success status | `HTTP <code>: <body>` |
| Connection / TLS | The transport error text, e.g. `dial tcp 10.2.3.4:443: connect: connection refused`, `tls: failed to verify certificate: ...` |
| Timeout | `context deadline exceeded after <n>s` |
| Malformed response | `invalid AdmissionReview response: <reason>` |
| Refused destination | `destination <ip> is not allowed` |
| Disallowed redirect | `redirect to "<host>" is not allowed` / `more than 3 redirects` / `redirect status <code> is not supported` |
| Credential | `credential "<ns>/<name>" is not available to this webhook` |
| Disallowed Namespace change | `response changes protected or non-metadata fields of the Namespace` |

`<body>`: credential occurrences replaced with `[REDACTED]`, then non-printable characters removed, then cut to 1024 bytes. Always in that order.

## Status

`status.lastError` holds exactly the message from the table above for the latest failed call, including failures that were ignored. `status.lastCallTime` is refreshed at most once a minute. `status.coveredNamespaces` follows coverage changes within about 10 seconds.

## Events

Emitted on the config object, type `Warning`, by `kube-apiserver`.

| Reason | When | Message |
|---|---|---|
| `WebhookTimeout` | 3 consecutive timeouts of one webhook, then at most once per 5 minutes | Same text as the error. |
| `WebhookCallFailed` | 3 consecutive other failures of one webhook, then at most once per 5 minutes | Same text as the error. |

## Audit annotations

Added to the audit entry of the request being admitted. The entry's user is the requester.

| Key | Value (JSON) | When |
|---|---|---|
| `mutation.namespaced.webhook.admission.k8s.io/round_<r>_index_<i>` | `{"namespace":"…","configuration":"…","webhook":"…","allowed":true,"mutated":true,"changedKeys":["labels/cost-center"]}` | Each mutating call. `changedKeys` only for Namespace objects. |
| `validation.namespaced.webhook.admission.k8s.io/index_<i>` | `{"namespace":"…","configuration":"…","webhook":"…","allowed":false}` | Each validating call. |
| `failed-open.namespaced.webhook.admission.k8s.io/<phase>_round_<r>_index_<i>` | `{"namespace":"…","configuration":"…","webhook":"…"}` | A failed call or (Namespace objects) a denial that was ignored. |
| `paused.namespaced.webhook.admission.k8s.io/<phase>_index_<n>` | `{"namespace":"…","configuration":"…","pausedUntil":"…"}` | Once per paused config that covers the request. |

`<i>` is the entry's position in the ordered hook list for that request; `<phase>` is `mutating` or `validating`. Patch contents are never recorded. `auditAnnotations` from team webhook responses are not recorded.

## Metrics

All ALPHA stability, registered only when the gate is on. Series for a config are removed when it is deleted.

| Name | Type | Labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_duration_seconds` | Histogram | `namespace`, `config`, `name`, `type` (`admit`/`validating`), `operation`, `rejected` |
| `apiserver_admission_namespaced_webhook_rejection_total` | Counter | `namespace`, `config`, `name`, `type`, `operation`, `error_type` (`no_error`, `calling_webhook_error`, `apiserver_internal_error`) |
| `apiserver_admission_namespaced_webhook_fail_open_total` | Counter | `namespace`, `config`, `name`, `type` |
| `apiserver_admission_namespaced_webhook_config_paused` | Gauge (1 while paused) | `namespace`, `config`, `type` |

`namespace` is the config's home namespace. Cardinality is bounded by namespaces × `maxConfigurationsPerNamespace` × 10.

## Logs

Call failures are logged at `V(2)` with `<id>` and the sanitized cause. Credential values, patches and request objects are never logged.
