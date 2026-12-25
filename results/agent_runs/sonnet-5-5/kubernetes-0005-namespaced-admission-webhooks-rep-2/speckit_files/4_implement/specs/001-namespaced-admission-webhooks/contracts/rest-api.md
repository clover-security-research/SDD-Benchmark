# Contract: REST API

Base: `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{ns}/`

| Resource | Verbs | Subresources |
|----------|-------|--------------|
| `namespacedvalidatingwebhookconfigurations` (short `nvwc`) | create, get, list, watch, update, patch, delete, deletecollection | `status` (get, update, patch; system only) |
| `namespacedmutatingwebhookconfigurations` (short `nmwc`) | same | `status` |

- Not served when the gate is off (discovery omits them).
- Kinds registered in `register.go` of v1alpha1 and in the internal group. Wire format is protobuf-capable via `make update`.

## Example

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: registry-prefix
  namespace: payments-prod
  annotations:
    admission.k8s.io/paused-until: "2026-12-24T03:15:00Z"   # optional
webhooks:
- name: registry.payments-prod.example.com
  scope: Team                       # Namespace (default) | Team
  clientConfig:
    url: https://policy.vendor.example/v1/admit
    credentialRef: {name: vendor-token, key: token}
  rules:
  - {apiGroups: [""], apiVersions: ["v1"], operations: [CREATE], resources: [pods]}
  failurePolicy: Fail
  timeoutSeconds: 10
  sideEffects: None
  admissionReviewVersions: [v1]
```

## Validation errors (field path, message)

| Input | Error |
|-------|-------|
| `namespaceSelector` set | `webhooks[i].namespaceSelector: Forbidden: namespaceSelector is not supported; coverage comes from scope` |
| `url` not https, has userinfo or fragment | `...clientConfig.url: Invalid value: must be an https URL without user info or fragment` |
| both or neither of url/service | `...clientConfig: Required value: exactly one of url or service` |
| `timeoutSeconds` outside 1–30 | `...timeoutSeconds: Invalid value: must be between 1 and 30` |
| `scope` unknown | `...scope: Unsupported value: supported values: "Namespace", "Team"` |
| more than 10 webhooks | `webhooks: Too many: must have at most 10 items` |
| config count over the namespace limit | `metadata.namespace: Forbidden: namespace already has the maximum of N configurations` |
| excluded namespace | `metadata.namespace: Forbidden: namespace is excluded from namespaced admission webhooks` |
| `credentialRef` not readable or not published | `...credentialRef: Forbidden: credential ns/name is not available to this namespace` |
| credential host binding mismatch | `...credentialRef: Forbidden: credential is bound to host "h" and cannot be used for host "x"` |
| `paused-until` invalid, past, or over 30 min | `metadata.annotations[admission.k8s.io/paused-until]: Invalid value: must be RFC 3339 and at most 30m in the future` |

## Authorization
Aggregated roles (bootstrap policy): `admin` gets create/update/patch/delete/get/list/watch on both resources (not `status`); `view` gets get/list/watch and `status` read; `edit` gets nothing. Pause needs `update`/`patch`, so `edit` is denied.
