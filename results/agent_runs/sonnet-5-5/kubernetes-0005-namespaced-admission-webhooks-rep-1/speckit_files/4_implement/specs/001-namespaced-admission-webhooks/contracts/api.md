# Contract: REST API and Admission Behavior

## Resources

| Resource | Verbs | Subresource |
|----------|-------|-------------|
| `namespacedvalidatingwebhookconfigurations` (`nvwc`) | create, get, list, watch, update, patch, delete, deletecollection | `status` (get, update, patch) |
| `namespacedmutatingwebhookconfigurations` (`nmwc`) | same | `status` |

Path: `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{ns}/namespacedvalidatingwebhookconfigurations[/{name}[/status]]` (and `...mutating...`).

## Example object

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: registry-allowlist
  namespace: payments-prod
  annotations:
    admission.k8s.io/paused-until: "2026-12-24T03:15:00Z"   # optional
spec:
  webhooks:
  - name: images.quillon.example
    scope: Team                       # needs the per-team grant
    clientConfig:
      url: https://policy.quillon.example/validate
      credentialRef: {name: quillon-token, key: token}   # namespace defaults to payments-prod
    rules:
    - {apiGroups: [""], apiVersions: ["v1"], operations: [CREATE, UPDATE], resources: [pods]}
    failurePolicy: Fail
    timeoutSeconds: 10
    sideEffects: None
    admissionReviewVersions: ["v1"]
status:
  coveredNamespaces: 14
  lastCallTime: "2026-12-24T03:01:12Z"
  lastError: ""
```

## Write-time validation errors (stable, specific messages)

| Condition | Message must state |
|-----------|--------------------|
| `timeoutSeconds` outside 1-30, bad `failurePolicy`, non-https URL, `url`+`service`, `namespaceSelector` | The field and the allowed values |
| More than 10 webhooks, or more than the per-namespace config limit | The limit |
| Pause value invalid, past, or over 30 min | "at most 30m ahead", RFC 3339 |
| `scope: Team` without the grant | The missing permission (`use` on `namespacedwebhookteams/<team>`) |
| Service namespace not allowed | Allowed namespaces rule |
| URL resolves to loopback/link-local/metadata/API server | The rejected class |
| Cross-namespace Secret not made available | The Secret reference (never the value) |

## Admission call contract

- Request body: `admission.k8s.io/v1` `AdmissionReview` with `userInfo`, `object`, `oldObject`, `options`, `dryRun`; nothing else from API server credentials/headers (FR-013).
- Header: `Authorization: Bearer <secret value>` only when `credentialRef` is set, only to the configured host over https, only along redirects to the same host (max 3, https only).
- Rejection error: `<namespace>/<config>/<webhook>: <webhook message>`.
- Failure error: `<namespace>/<config>/<webhook>: <kind>: HTTP <status>: <first 1 KiB, printable, redacted>` where kind is one of `non-2xx`, `malformed review`, `TLS error`, `dial error`, `timeout`, `credential error`, `destination not permitted`.
- Protected-key error: `<namespace>/<config>/<webhook>: label "<key>" is protected` for `pod-security.kubernetes.io/*` and the team label key.
- Audit annotation: key `namespacedwebhook.admission.k8s.io/<namespace>/<config>/<webhook>`, value `allowed=<bool>,mutated=<bool>`.

## Events and metrics

- Events on the config: `WebhookCallFailed`, `WebhookTimeout` (rate-limited).
- Metrics (names assumed, prefix `apiserver_admission_namespaced_webhook_`): `call_duration_seconds{namespace,config,webhook,type,rejected}`, `rejection_total{namespace,config,reason}`, `paused{namespace,config}`, plus `index_sync_lag_seconds`.
