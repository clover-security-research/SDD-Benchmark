# Contract: runtime behaviour visible to users, webhook servers, auditors and monitoring

## 1. Request to the webhook server (FR-025)

- `POST` with `Content-Type: application/json`, body `admission.k8s.io/v1` `AdmissionReview` (v1beta1 only if `admissionReviewVersions` lists it before v1). The body has the same fields as cluster-level webhooks: `uid`, `kind`, `resource`, `subResource`, `requestKind`, `requestResource`, `name`, `namespace`, `operation`, `userInfo` (original requester), `object`, `oldObject`, `dryRun`, `options`.
- `Authorization: Bearer <value>` is sent only when `authSecretRef` is set, only over HTTPS, and only to an allowed host (FR-024).
- Dry-run requests are sent only to hooks with `sideEffects: None` or `NoneOnDryRun`. Others are treated as `failurePolicy` failures, as for cluster-level webhooks.

## 2. Response handling

Same as cluster-level webhooks: `response.allowed`, `response.status`, `response.patch` (JSONPatch, mutating only), `response.warnings`, `response.auditAnnotations`. Audit annotation keys returned by the webhook are prefixed `<ns>.<config>.<webhook>/`. Patches go through the mutation guard (FR-018–FR-020). A refused patch becomes a `MutationRefused` failure.

## 3. Errors returned to the API client

| Situation | HTTP code to client | `Status.Message` |
|---|---|---|
| Webhook denies | webhook-provided code, default 403 | `<ns>/<config>/<webhook>: <webhook message>` |
| Call failure, `failurePolicy: Fail` | 500 (internal error) | `<ns>/<config>/<webhook>: <Category>: [HTTP <code>: ]<detail ≤1KiB, redacted>` |
| Call failure, `failurePolicy: Ignore` | request proceeds | warning header `<ns>/<config>/<webhook>: failed open: <Category>` |

Categories: `HTTPStatus`, `MalformedResponse`, `TLS`, `Connection`, `Timeout`, `DestinationNotAllowed`, `MutationRefused`, `CredentialNotFound`, `CredentialNotAllowed`.

`CredentialNotFound` detail: `secret "<ns>/<name>" key "<key>" not found`.
`DestinationNotAllowed` detail: `destination <ip> for host "<host>" is in a denied range`. The detail never names which internal range matched.

## 4. Audit annotations (FR-031)

| Key | Level | Value |
|---|---|---|
| `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` | Metadata | `{"allowed":true,"mutated":false}` |
| `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` | Request | `{"namespace":"…","configuration":"…","webhook":"…","patch":[…],"patchType":"JSONPatch","namespaced":true}` |
| `failed-open.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` | Metadata | `{"namespace":"…","configuration":"…","webhook":"…"}` |
| `<ns>.<config>.<webhook>/<key>` | Metadata | value returned by the webhook |

If a key would exceed the qualified-name length limit, `<ns>.<config>.<webhook>` is replaced by its 16-hex-char SHA-256 prefix and the full identity is added to the value as `"id":"<ns>/<config>/<webhook>"`.

## 5. Events on configs

`involvedObject` = the config. Reasons: `WebhookCallFailed`, `WebhookTimeout`, `TooManyWebhooks`, `AuthorCannotRead`. At most 1 per (config, reason) per minute per apiserver, plus the client-go spam filter. Messages use the FR-029 text.

## 6. Metrics (FR-032), all ALPHA

| Name | Type | Labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_admission_duration_seconds` | histogram | `type` (admit\|validating), `operation`, `rejected` |
| `apiserver_admission_namespaced_webhook_rejection_count` | counter | `type`, `operation`, `error_type` (Denied + categories in §3) |
| `apiserver_admission_namespaced_webhook_fail_open_count` | counter | `type` |
| `apiserver_admission_namespaced_webhook_skipped_total` | counter | `type`, `reason` (limit\|budget\|paused\|author_cannot_read) |
| `apiserver_admission_namespaced_webhook_paused_configurations` | gauge | `type` |

No namespace, config, webhook or host labels.

## 7. Exemptions (FR-013): namespaced webhooks are never called for

- admission configuration kinds (VWC, MWC, VAP, VAPB, MAP, MAPB, NVWC, NMWC)
- `namespaces` DELETE, `namespaces/status`, `namespaces/finalize`
- `namespaces` UPDATE changing any reserved label/annotation key
- any request in an excluded namespace
- any request in a namespace covered by an effective pause
