# Contract: API `admissionregistration.k8s.io/v1alpha1`

Authoritative Go types go in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`. Field semantics are in `../data-model.md`.

## Example (validating, team scope, vendor credential)

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: registry-policy
  namespace: nordvik            # team name; namespace must carry team=nordvik
  annotations:
    admission.k8s.io/paused-until: "2026-12-24T03:20:00Z"
webhooks:
- name: registry.nordvik.example
  scope: Team
  clientConfig:
    url: https://policy.vendor.example/validate
    bearerTokenSecretRef: {name: vendor-token, key: token, namespace: platform}
  rules:
  - {apiGroups: [""], apiVersions: ["v1"], operations: [CREATE, UPDATE], resources: ["pods"]}
  failurePolicy: Fail
  timeoutSeconds: 5
  sideEffects: None
  admissionReviewVersions: ["v1"]
```

The object has top-level `webhooks`, matching the v1 configuration kinds.

## Endpoints

| Verb | Path |
|---|---|
| CRUD, list, watch | `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{ns}/namespacedvalidatingwebhookconfigurations[/{name}]` |
| CRUD, list, watch | `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{ns}/namespacedmutatingwebhookconfigurations[/{name}]` |
| get, update, patch | `.../{name}/status` |

Short names: `nvwc`, `nmwc`. Category: `api-extensions`.

## Validation error contract (FR-004, US6.2, US4.3)

Errors are field errors naming the path, for example:
- `webhooks[0].clientConfig.url: Invalid value: "http://x": must use https`
- `metadata.annotations[admission.k8s.io/paused-until]: Invalid value: "…": must be in the future and at most 30m0s ahead`
- `webhooks[0].clientConfig.bearerTokenSecretRef: Forbidden: secret platform/vendor-token is not shared with namespace nordvik for destination policy.vendor.example; ask the owners of namespace platform to add it to the annotation namespaced-webhook.admission.k8s.io/share`
- `webhooks: Too many: 11: must have at most 10 items`
- Namespace limit (admission, not strategy): `namespace nordvik already has 10 namespaced webhook configurations (limit 10)`

## RBAC contract (FR-027)

| Aggregated role | Verbs on both kinds (and `/status` read) |
|---|---|
| `admin` | create, update, patch, delete, get, list, watch (`/status`: get, list, watch) |
| `edit` | get, list, watch |
| `view` | get, list, watch |

`/status` write is not granted to any aggregated role. Only the API server writes it.
