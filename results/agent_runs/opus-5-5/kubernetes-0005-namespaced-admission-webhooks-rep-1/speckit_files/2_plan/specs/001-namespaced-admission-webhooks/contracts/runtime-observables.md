# Contract: runtime behaviour visible to users and operators

## Admission chain position

```
mutating:   … MutatingAdmissionPolicy → MutatingAdmissionWebhook → NamespacedMutatingAdmissionWebhook
validating: … PodSecurity … ValidatingAdmissionPolicy → AuthorizationConditionsEnforcer →
            ValidatingAdmissionWebhook → NamespacedValidatingAdmissionWebhook → ResourceQuota
```
Both plugins are default-on, inert unless `--feature-gates=NamespacedAdmissionWebhooks=true`.

## Request sent to the webhook

Standard `admission.k8s.io/v1` `AdmissionReview` (identical construction to cluster webhooks:
`uid, kind, resource, subResource, requestKind, requestResource, name, namespace, operation, userInfo,
object, oldObject, dryRun, options`). Headers: `Content-Type: application/json`,
`Authorization: Bearer <token>` only when `authSecretRef` is set. HTTP/1.1, no redirects followed.

## Error messages returned to the requester

| Outcome | Message |
|---|---|
| Rejection | `<ns>/<config>/<webhook>: <webhook status.message or reason>` |
| HTTP non-2xx | `<ns>/<config>/<webhook>: failed calling webhook: HTTPError: HTTP <code>: <≤1 KiB body>` |
| Redirect | `<ns>/<config>/<webhook>: failed calling webhook: Redirect: HTTP <code> to "<Location>" (redirects are not followed; configure the target URL directly)` |
| Timeout | `<ns>/<config>/<webhook>: failed calling webhook: Timeout: no response within <n>s` |
| Connection / TLS | `<ns>/<config>/<webhook>: failed calling webhook: ConnectionError|TLSError: <Go error text>` |
| Malformed | `<ns>/<config>/<webhook>: failed calling webhook: MalformedResponse: <decode error>` |
| Credential | `<ns>/<config>/<webhook>: failed calling webhook: CredentialUnavailable: Secret "<ns>/<name>" key "<key>" not found` |
| Destination | `<ns>/<config>/<webhook>: failed calling webhook: DestinationDenied: <host> resolves to <ip>, which is not an allowed webhook destination` |
| Namespace patch | `<ns>/<config>/<webhook>: failed calling webhook: PatchForbidden: patch modifies reserved key "<key>"` (or `field "<path>"`) |
| Dry-run unsupported | `<ns>/<config>/<webhook>: webhook does not support dry run` |

Failures under `failurePolicy: Ignore` do not reject; they add a warning header with the same text
and the audit annotation `failed-open.namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>=true`.

Per-request cap skip warning (one per skipped config):
`namespaced webhook configuration <ns>/<config> skipped: request already matches 20 namespaced webhooks`.

## Audit annotations

| Key | Level | Value |
|---|---|---|
| `namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` | Metadata | `{"allowed":true,"mutated":false}` |
| `mutation.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` | Metadata | `{"configuration":"<ns>/<config>","webhook":"<w>","mutated":true}` |
| `patch.namespaced-webhook.admission.k8s.io/round_<r>_index_<i>` | Request | `{"configuration":"<ns>/<config>","webhook":"<w>","patch":[…],"patchType":"JSONPatch"}` |
| `failed-open.namespaced-webhook.admission.k8s.io/<ns>.<config>.<webhook>` | Metadata | `true` |

Pause set/clear appears as an ordinary `update`/`patch` audit event on the config.

## Metrics (stability ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_admission_duration_seconds` | Histogram (buckets as cluster webhook metric) | `namespace, config, webhook, type(admit\|validating), rejected` |
| `apiserver_admission_namespaced_webhook_rejection_count` | Counter | `namespace, config, reason` (`Rejected` or a failure class) |
| `apiserver_admission_namespaced_webhook_paused` | Gauge (0/1) | `namespace, config` |

## Events (on the config object, `reportingController=kube-apiserver`)

| Reason | Type | When |
|---|---|---|
| `WebhookTimeout` | Warning | ≥3 timeouts of one webhook in 60 s; then ≤1/60 s per webhook per API server |
| `WebhookCallFailed` | Warning | same rule for other failure classes |

Event messages contain webhook identity, class and HTTP status only — never body text or tokens.

## kube-apiserver flags

| Flag | Type | Default |
|---|---|---|
| `--namespaced-admission-webhook-team-label` | string (label key) | `team` |
| `--namespaced-admission-webhook-excluded-namespaces` | []string | `kube-system,kube-public,kube-node-lease` |
| `--namespaced-admission-webhook-max-configs-per-namespace` | int ≥1 | `10` |
| `--namespaced-admission-webhook-denied-cidrs` | []CIDR | empty |

## RBAC additions (bootstrap policy, only when the gate is enabled)

- `system:aggregate-to-admin`: `create, update, patch, delete, deletecollection` on
  `namespacedvalidatingwebhookconfigurations`, `namespacedmutatingwebhookconfigurations`
  (`admin` also inherits `view`'s reads through aggregation).
- `system:aggregate-to-view`: `get, list, watch` on both resources and their `/status`.
- `edit` gains nothing (team webhooks are an admin power).
- Nothing grants `register` on `webhookteams`.
