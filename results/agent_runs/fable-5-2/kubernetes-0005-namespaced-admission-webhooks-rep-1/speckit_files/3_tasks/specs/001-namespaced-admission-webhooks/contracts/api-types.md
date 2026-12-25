# Contract: API resources

Group/version: `admissionregistration.k8s.io/v1alpha1`. Served only when the `NamespacedAdmissionWebhooks` gate is on **and** the resources are enabled in `--runtime-config`.

| Resource | Kind | Short name | Scope | Subresources | Verbs |
|---|---|---|---|---|---|
| `namespacedvalidatingwebhookconfigurations` | `NamespacedValidatingWebhookConfiguration` | `nvwc` | Namespaced | `status` | create, get, list, watch, update, patch, delete, deletecollection |
| `namespacedmutatingwebhookconfigurations` | `NamespacedMutatingWebhookConfiguration` | `nmwc` | Namespaced | `status` | same |

Field types, defaults and validation: [../data-model.md](../data-model.md).

## Example

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: pci-rules
  namespace: payments-home
  annotations:
    admission.k8s.io/paused-until: "2026-12-25T03:15:00Z"   # optional
webhooks:
- name: images.payments.example
  scope: Team                       # Namespace (default) | Team
  clientConfig:
    url: https://policy.vendor.example/v1/admit
    authSecretRef:                  # optional
      namespace: platform-policy    # defaults to the config's namespace
      name: vendor-token
      key: token
  rules:
  - operations: ["CREATE", "UPDATE"]
    apiGroups: [""]
    apiVersions: ["v1"]
    resources: ["pods"]
  failurePolicy: Fail               # default
  timeoutSeconds: 10                # default, 1-30
  sideEffects: None
  admissionReviewVersions: ["v1"]
status:
  coveredNamespaces: 12
  lastCallTime: "2026-12-25T02:58:00Z"
  lastError: 'payments-home/pci-rules/images.payments.example: failed calling webhook: HTTP 401 Unauthorized: "token expired"'
  conditions:
  - type: CoverageHonored
    status: "True"
    reason: TeamHome
  - type: CredentialsHonored
    status: "True"
    reason: Resolved
```

## Write-time rejections

All are `422 Invalid` with a field path, except the limit, which is `403 Forbidden`.

| Condition | Field | Message |
|---|---|---|
| More than 10 webhooks | `webhooks` | `must have at most 10 items` |
| Namespace already holds the maximum number of configs | — | `namespace "<ns>" already has <n> namespaced webhook configurations; the limit is <n>` |
| `scope: Team` outside a designated home | `webhooks[i].scope` | `scope "Team" requires namespace "<ns>" to be designated by a cluster operator as a home namespace for its team; use scope "Namespace" or ask for the designation` |
| Both or neither of `url` / `service` | `webhooks[i].clientConfig` | `exactly one of url or service is required` |
| Service namespace outside the team | `webhooks[i].clientConfig.service.namespace` | `must be "<ns>" or a namespace with the same team label` |
| `authSecretRef` not permitted, missing, or host not approved | `webhooks[i].clientConfig.authSecretRef` | `authSecretRef cannot be used` (one text for all causes) |
| Cross-namespace `authSecretRef` with `service` | same | `a Secret in another namespace can only be used with url` |
| `matchConditions` uses `authorizer` | `webhooks[i].matchConditions[j].expression` | CEL compile error (undeclared reference) |
| Pause value not RFC 3339 | `metadata.annotations[admission.k8s.io/paused-until]` | `must be an RFC 3339 timestamp, for example "<now+15m>"` |
| Pause more than 30 minutes ahead | same | `must be no more than 30m0s from now (server time <now>)` |

## Default RBAC (gate on)

| ClusterRole | Verbs on both resources |
|---|---|
| `system:aggregate-to-view` (so `view`, `edit`, `admin`) | get, list, watch |
| `system:aggregate-to-admin` (so `admin`) | create, update, patch, delete |
| any default role | nothing on `…/status` |

## AdmissionReview sent to the webhook

Standard `admission.k8s.io/v1` (or `v1beta1` if that is all the webhook lists), identical in shape to what cluster-level webhooks receive: `uid`, `kind`, `resource`, `subResource`, `requestKind`, `requestResource`, `name`, `namespace`, `operation`, `userInfo`, `object`, `oldObject`, `options`, `dryRun`. HTTP `POST`, `Content-Type: application/json`, optional `Authorization: Bearer <token>`; no other credential and no client certificate.
