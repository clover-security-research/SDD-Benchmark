# Contract: API objects and permissions

## Resources

| Kind | Resource | Short name |
|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | `nvwc` |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | `nmwc` |

Served in `admissionregistration.k8s.io/v1alpha1` only when `NamespacedAdmissionWebhooks` is on **and** the API version is enabled (`--runtime-config=admissionregistration.k8s.io/v1alpha1=true`).

## Example

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedMutatingWebhookConfiguration
metadata:
  name: egress-sidecar
  namespace: payments-prod
  annotations:
    admission.k8s.io/paused-until: "2027-01-10T03:15:00Z"   # optional
webhooks:
- name: sidecar.payments.example.com
  scope: Team                       # Namespace (default) | Team
  clientConfig:
    service: {name: policy, path: /mutate, port: 443}   # namespace defaults to payments-prod
    caBundle: <base64 PEM>
    authSecretRef: {name: policy-token, key: token}
  rules:
  - apiGroups: [""]
    apiVersions: ["v1"]
    operations: ["CREATE"]
    resources: ["pods"]
  failurePolicy: Fail
  timeoutSeconds: 10
  sideEffects: None
  admissionReviewVersions: ["v1"]
  reinvocationPolicy: IfNeeded      # mutating only
status:
  authorizedTeam: payments
  coveredNamespaces: 14
  lastCallTime: "2027-01-10T02:58:11Z"
  lastError:
    webhook: sidecar.payments.example.com
    category: HTTPError
    httpStatus: 503
    time: "2027-01-10T02:41:00Z"
```

Field rules are in [data-model.md](../data-model.md).

## Write errors

| Situation | Status | Message includes |
|---|---|---|
| Missing permission | 403 | Verb, resource, name and namespace that were denied |
| Excluded namespace | 403 | That the namespace is excluded by the operator |
| Over a limit | 403 | The limit, its value and whether it is per namespace or per team |
| `scope: Team` without a team label | 403 | The label key that is missing or empty |
| Invalid field, protected resource or pause time | 422 | Field path, and the permitted values or range |
| Namespace or limits could not be read | 503, retriable | What could not be read |

When a metadata-only update moves the config to a new authorized team, the response carries a warning naming the old and new team.

## Permissions

| Role | Rules added when the gate is on |
|---|---|
| `admin` (aggregated) | `create`, `update`, `patch`, `delete`, `deletecollection` on both resources |
| `view` (aggregated, so also `edit`) | `get`, `list`, `watch` on both resources |

Neither role gets `*/status` or `webhookteams`. The platform grants a team once:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: {name: webhook-team-payments}
rules:
- apiGroups: ["admissionregistration.k8s.io"]
  resources: ["webhookteams"]
  resourceNames: ["payments"]
  verbs: ["cover"]
```

It must be bound with a **ClusterRoleBinding**; a RoleBinding has no effect.
