# Contract: Namespaced Admission Webhook API

**Feature**: `001-namespaced-admission-webhooks` | **Scope**: the API surface that users and tools depend on

The shapes here are the public contract. The Go types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` must match them, and the generated OpenAPI and protobuf files are derived from those types with `make update`.

## Resources

| Kind | Resource (plural) | Short name | Scope | Group/version |
|---|---|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | `nvwc` | Namespaced | `admissionregistration.k8s.io/v1alpha1` |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | `nmwc` | Namespaced | `admissionregistration.k8s.io/v1alpha1` |

Each kind also serves:

- `status` subresource: `GET`, `PUT`, `PATCH` by the API server only (team users may read it).
- A read-only coverage view, `GET /apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/namespacedwebhookcoverage`. It is a custom endpoint, not a subresource of the core `namespaces` resource, because the route has to sit under this group. See [R-15](../research.md#r-15-cross-namespace-visibility-of-covering-configurations-fr-034). Its route shape needs API review.

## Object shape

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration   # or NamespacedMutatingWebhookConfiguration
metadata:
  name: payments-guardrails
  namespace: payments-prod
  annotations:
    admission.k8s.io/paused-until: "2026-12-24T18:30:00Z"   # optional, <= now + 30m (FR-029)
webhooks:
- name: image-registry.payments.example          # unique within the configuration
  scope: Team                                    # Namespace (default) | Team (FR-007)
  clientConfig:
    url: https://policy.payments.example/validate    # https only; or use service:
    # service: {namespace: policy, name: validator, path: /validate, port: 443}
    caBundle: <base64, optional>                 # omitted => system roots (FR-003)
  credentialRef:                                 # optional (FR-015)
    secretName: policy-token
    key: token
    namespace: platform-shared                   # optional; defaults to owner namespace
  rules:
  - apiGroups: [""]
    apiVersions: ["v1"]
    operations: ["CREATE", "UPDATE"]
    resources: ["pods"]
  objectSelector: {}                             # optional
  matchConditions: []                            # optional
  failurePolicy: Fail                            # Fail (default) | Ignore (FR-004)
  timeoutSeconds: 10                             # 1..30, default 10 (FR-004)
  sideEffects: NoneOnDryRun                      # as cluster-level
  admissionReviewVersions: ["v1"]
  # NamespacedMutatingWebhook only:
  # reinvocationPolicy: IfNeeded                 # Never (default) | IfNeeded (FR-022)
status:
  coveredNamespaces: 42
  lastCallTime: "2026-12-24T16:40:12Z"
  lastError: "payments-prod/payments-guardrails/image-registry.payments.example: token expired (HTTP 401): ..."
  teamLabelMissing: false
```

**Not accepted**: `namespaceSelector` on any webhook entry. Rejected with an error naming the field (FR-002, FR-006).

## Validation errors

Every rejection names the offending field. Required wording:

| Condition | Error contains |
|---|---|
| Non-`https://` URL | `webhooks[<i>].clientConfig.url` and `must use https` |
| Both or neither of `url`, `service` | `webhooks[<i>].clientConfig` and `exactly one of url or service` |
| `timeoutSeconds` outside 1..30 | `webhooks[<i>].timeoutSeconds` and `must be between 1 and 30` |
| Unknown `scope` | `webhooks[<i>].scope`, and the accepted values `Namespace, Team` |
| `namespaceSelector` present | `webhooks[<i>].namespaceSelector` and `is not supported` |
| More than 10 webhooks | `webhooks` and `at most 10` |
| Owner namespace excluded | the excluded namespace name and `cannot hold namespaced admission webhook configurations` |
| Per-namespace limit exceeded | the namespace name, the limit, and `configurations` |
| Credential Secret in another namespace without marker | the Secret name, and `must be annotated admission.k8s.io/shareable: "true" to be referenced from another namespace` |
| Pause time not RFC 3339 | `admission.k8s.io/paused-until` and `RFC 3339` |
| Pause time in the past | `admission.k8s.io/paused-until` and `must be in the future` |
| Pause time later than `now + 30m` | `admission.k8s.io/paused-until` and `at most 30 minutes ahead (<the computed maximum>)` |

## Coverage visibility (new subresource)

`GET /apis/admissionregistration.k8s.io/v1alpha1/namespaces/{M}/namespacedwebhookcoverage`

- Authorization: a `get` on the subresource `namespacedwebhookcoverage` in namespace `M`. Granted to `admin` and `view` of `M` through RoleBindings (FR-034, R-15).
- Response: a list of covering configurations, each with `namespace`, `name`, `kind`, `scope`, the webhook names, and the status fields. No `spec`, no URLs, no credential references, no credential values.

## RBAC (FR-033 to FR-035)

| Role | Verbs on the two kinds in its namespace | Notes |
|---|---|---|
| `admin` | `create`, `update`, `patch`, `delete`, `get`, `list`, `watch` | Namespace-scoped, no cluster-level permission needed (FR-035) |
| `view` | `get`, `list`, `watch` (including `status`) | Cannot read credential values (FR-034) |
| `edit` | Same as `admin` on the two kinds | Follows the existing aggregation pattern |

Aggregation: add the kinds to the existing aggregated roles, using the same labels as the cluster-level webhook kinds.

## Annotations

| Key | Object | Value | Effect |
|---|---|---|---|
| `admission.k8s.io/paused-until` | namespaced configuration | RFC 3339 time, at most 30 minutes ahead | Skips the configuration's namespaced webhooks for covered namespaces until the time (FR-030) |
| `admission.k8s.io/shareable` | Secret | `"true"` | Allows the Secret to be referenced from other namespaces (FR-016, R-5) |

## Kube-apiserver flags (FR-043, R-13)

| Flag | Default | Purpose |
|---|---|---|
| `--namespaced-admission-team-label-key` | `team` | Label key that defines a team (FR-008) |
| `--namespaced-admission-excluded-namespaces` | `kube-system,kube-public,kube-node-lease` | Namespaces that are never covered (FR-011) |
| `--namespaced-admission-max-configs-per-namespace` | `10` | Per-namespace configuration limit (FR-005) |

Flag names are proposed and are revisited before beta.

## Feature gate

| Gate | Stage | Default | Gates |
|---|---|---|---|
| `NamespacedAdmissionWebhooks` | Alpha (1.38) | `false` | The two admission plugins (the call path). Storage is always served (R-2). |

## Compatibility

- With the gate off, stored configurations remain and are ignored. No migration is needed (FR-041, FR-042).
- Cluster-level kinds, their behavior and their short names are unchanged (FR-024).
