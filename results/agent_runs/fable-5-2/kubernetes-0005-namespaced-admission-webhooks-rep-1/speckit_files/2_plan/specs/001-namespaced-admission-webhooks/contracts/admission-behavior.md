# Contract: admission behaviour, errors, audit, events, metrics

`<id>` below is `<config namespace>/<config name>/<webhook name>`.

## Position in the chain

```text
... MutatingAdmissionPolicy, MutatingAdmissionWebhook, NamespacedMutatingAdmissionWebhook,
    ValidatingAdmissionPolicy, AuthorizationConditionsEnforcer, ValidatingAdmissionWebhook,
    NamespacedValidatingAdmissionWebhook, ResourceQuota, AlwaysDeny
```

## Which webhooks are considered for a request

Evaluated in this order; the first matching row ends the evaluation.

| # | Condition | Result |
|---|---|---|
| 1 | Gate off, or resources not served | None |
| 2 | Resource is on the excluded-virtual list, a protected resource, or one of the two config resources | None |
| 3 | Cluster-scoped resource other than `namespaces` | None |
| 4 | `namespaces`: subresource set, operation not CREATE/UPDATE, or validating plugin | None |
| 5 | Target namespace is excluded | None |
| 6 | Coverage data or operator settings not ready after the standard wait | Request fails: `ServerTimeout`, `Retry-After: 1` |
| 7 | Otherwise | All webhooks of configs in the target namespace, plus `scope: Team` webhooks from honoured home namespaces whose team value equals the target namespace's non-empty team label |

Target namespace labels: the stored Namespace for namespaced resources; the incoming object for Namespace CREATE; the old object for Namespace UPDATE.

Order: config namespace, config name, index in `webhooks`. Mutating webhooks run sequentially in that order; validating webhooks run concurrently and the first denial in that order is reported.

Each considered webhook is then filtered by pause, `rules` (with equivalent-resource matching), `objectSelector` and `matchConditions`.

## Outcomes

| Situation | `failurePolicy: Fail` | `failurePolicy: Ignore` | Namespace object |
|---|---|---|---|
| Allowed | proceed | proceed | proceed; patch applied only if permitted |
| Denied | reject | reject | proceed unmodified |
| Call failure, timeout, budget exhausted | reject | proceed | proceed unmodified |
| Service, credential or destination refused | reject | proceed | proceed unmodified |
| Config paused | skipped | skipped | skipped |
| Dry-run request, `sideEffects` not `None`/`NoneOnDryRun` | reject (as cluster-level) | reject | proceed unmodified |

Timeout per call: `min(timeoutSeconds, remaining request budget)`; for Namespace objects additionally at most 5 s in total.

Redirects: 307 and 308 only, at most 3, `https` only, every hop subject to the destination policy. The bearer token is sent only when the hop's `host:port` equals the configured one.

## Messages shown to the requester

| Case | HTTP status of the API response | Message |
|---|---|---|
| Denial | From the webhook, at least 400 | `<id>: denied the request: <webhook message or reason>` / `<id>: denied the request without explanation` |
| Non-2xx from the endpoint | 500 | `<id>: failed calling webhook: HTTP <code> <status text>: "<body>"` |
| Unparseable or invalid AdmissionReview | 500 | `<id>: failed calling webhook: invalid response (HTTP <code>): "<body>"` |
| Dial, TLS or other transport error | 500 | `<id>: failed calling webhook: <transport error text>` |
| Timeout or budget exhausted | 500 | `<id>: failed calling webhook: timed out after <duration>` |
| Destination refused (first hop or redirect) | 500 | `<id>: failed calling webhook: destination "<host>" is not allowed for namespaced webhooks` |
| Redirect not followed | 500 | `<id>: failed calling webhook: redirect to "<host>" not followed: <too many redirects \| not https \| HTTP <code> redirects are not supported>` |
| Secret reference unusable | 500 | `<id>: failed calling webhook: authSecretRef cannot be used` |
| Service reference unusable | 500 | `<id>: failed calling webhook: service "<ns>/<name>" cannot be used` |
| Not ready | 500 `ServerTimeout` | `namespaced admission webhooks are not ready; retry the request` |

`<body>` is at most the first 1024 bytes of the response, with invalid UTF-8 and non-printable characters replaced and line breaks folded to spaces; `…` is appended when truncated. No body is ever included for a refused destination. No message contains a Secret value or a resolved IP address of a refused destination.

Warnings returned by a webhook are passed to the requester prefixed with `<id>: `.

## Audit annotations

One per call, per skipped config and per discarded response.

| Key | Value (JSON) |
|---|---|
| `namespaced.webhook.admission.k8s.io/<admit\|validate>_round_<r>_index_<i>` | `{"namespace":"…","configuration":"…","webhook":"…","allowed":true,"mutated":false,"result":"Allowed"}` |
| same, when `mutated` is true | adds `"changedFields":["/metadata/labels/cost-center","/spec/containers/1"]` (paths only, at most 50, then `"changedFieldsTruncated":true`) |
| `namespaced.webhook.admission.k8s.io/<namespace>/<config>/<webhook>/<key>` | Value of an `auditAnnotations` entry returned by the webhook |

`result` is one of `Allowed`, `Denied`, `FailedOpen`, `FailedClosed`, `SkippedPaused`, `Discarded`. `allowed` is false for `Denied` and `FailedClosed`. Patch contents are never recorded. The audit event's user is unchanged.

## Events (on the config object)

| Reason | Type | When |
|---|---|---|
| `WebhookCallFailed` | Warning | A call failed for a reason other than timeout |
| `WebhookTimeout` | Warning | A call timed out or the budget ran out |
| `WebhookResponseDiscarded` | Warning | A Namespace-object response was discarded |

At most one event per config per minute; repeats are aggregated by the event correlator. The message is the call-failure text above.

## Metrics (alpha)

| Name | Type | Labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_duration_seconds` | Histogram | `namespace`, `config`, `name`, `type` (`admit`\|`validate`), `rejected` |
| `apiserver_admission_namespaced_webhook_rejection_count` | Counter | `namespace`, `config`, `reason` (`denied`\|`call_error`\|`timeout`\|`destination_refused`\|`credential_error`\|`internal_error`) |
| `apiserver_admission_namespaced_webhook_paused` | Gauge | `namespace`, `config` |

`namespace` and `config` are those of the config object. Series are removed when the config is deleted.

## Namespace objects

A response's patch is applied only if, comparing the Namespace before and after the patch, every difference is a key added or changed in `metadata.labels` or `metadata.annotations`, and none of the affected keys is reserved (`*.kubernetes.io`, `*.k8s.io`, the team label key, operator `reservedNamespaceKeys`). Otherwise the whole response is discarded, the request proceeds unmodified, and a `Discarded` audit annotation and `WebhookResponseDiscarded` event are recorded.
