# Contract: `admissionregistration.k8s.io/v1alpha1`

Field rules and defaults are in the [data model](../data-model.md).

| Kind | Resource | Short name | Scope |
|---|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | `nvwc` | Namespaced |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | `nmwc` | Namespaced |
| `AdmissionWebhookTeam` | `admissionwebhookteams` | none | Cluster |

The kinds are served only if the feature gate, the `v1alpha1` API and the `NamespacedAdmissionWebhook` plugin are all enabled.

## Examples

A rule for one namespace, served in-cluster:

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: pod-rules
  namespace: payments-prod
webhooks:
- name: pods.policy.payments.example
  clientConfig:
    service: {namespace: payments-prod, name: policy, path: /validate}
    caBundle: <base64 PEM>
  rules:
  - {apiGroups: [""], apiVersions: ["v1"], operations: ["CREATE", "UPDATE"], resources: ["pods"]}
  sideEffects: None
  admissionReviewVersions: ["v1"]
```

Team-wide, with a vendor token published by the platform:

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: AdmissionWebhookTeam
metadata:
  name: payments
spec:
  team: payments
  homeNamespaces:
  - name: payments-prod
---
apiVersion: v1
kind: Secret
metadata:
  name: vendor-token
  namespace: platform-policy
  annotations:
    admission.k8s.io/webhook-allowed-hosts: policy.vendor.example,eu.policy.vendor.example
    admission.k8s.io/webhook-allowed-namespaces: payments-prod
stringData:
  token: <token>
---
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: vendor-policy
  namespace: payments-prod
webhooks:
- name: workloads.policy.vendor.example
  scope: Team
  clientConfig:
    url: https://policy.vendor.example/v1/validate
    authSecretRef: {namespace: platform-policy, name: vendor-token}
  rules:
  - {apiGroups: ["apps"], apiVersions: ["v1"], operations: ["CREATE", "UPDATE"], resources: ["deployments"]}
  sideEffects: None
  admissionReviewVersions: ["v1"]
```

## Default permissions

Added while the gate is on:

| Role | New configuration kinds | `/status` | `AdmissionWebhookTeam` |
|---|---|---|---|
| `view` | get, list, watch | get, list, watch | none |
| `edit` | as `view` (by aggregation) | as `view` | none |
| `admin` | `view` plus create, update, patch, delete | as `view` | none |
| `cluster-admin` | all | all | all |

The write rule goes in `system:aggregate-to-admin`, not in `system:aggregate-to-edit`.

## Checks on write

Static errors are `422 Invalid` with a field path. The checks below run on the final object, after all mutation, and return `403 Forbidden`. They apply to entries that were added or changed, compared by webhook name. Metadata-only updates skip them, apart from pause validation.

| Check | Message (after the standard prefix) |
|---|---|
| Namespace is excluded | `namespace "X" is excluded from namespaced admission webhooks by the cluster operator` |
| Too many configs | `namespace "X" already has 10 namespaced webhook configurations (limit 10, both kinds combined)` |
| Author lacks access to a matched type | `webhooks[0].rules[1]: you must be able to get, list, watch, create, update "deployments.apps" in namespace "X" to intercept it; missing: update` |
| Rule names only protected resources | `webhooks[0].rules[0]: "rolebindings.rbac.authorization.k8s.io" can not be intercepted by namespaced webhooks` |
| `Team` scope without registration | `webhooks[0].scope: namespace "X" is not a registered home for team "payments"; ask a cluster administrator to add it to an AdmissionWebhookTeam, or use scope: Namespace` |
| `Team` scope, no team label | `webhooks[0].scope: namespace "X" has no "team" label` |
| `url` names a cluster Service or its address | `webhooks[0].clientConfig.url: use clientConfig.service to call a Service in this cluster` |
| Refused destination | `webhooks[0].clientConfig: this destination is not allowed for namespaced webhooks` |
| Service not usable | `webhooks[0].clientConfig.service: Service "ns/name" is not available to namespace "X"; its namespace must belong to the same registered team, or its owner must list "X" in the admission.k8s.io/webhook-allowed-namespaces annotation` |
| Own-namespace Secret not readable | `webhooks[0].clientConfig.authSecretRef: you must be able to get Secret "name" in namespace "X"` |
| Secret in another namespace not usable | `webhooks[0].clientConfig.authSecretRef: Secret "ns/name" is not available to namespace "X" for host "H"` |

The last message, and the Service message, are identical whether or not the object exists.

Access rules in detail:

- Read is `get`, `list` and `watch`; for a subresource, `get`. Mutating webhooks also need `create` and `update`.
- `*` in groups or resources is checked as `*`, so it needs an equivalent wildcard grant. The default `admin` role does not have one.
- `namespaces` is not checked; [other rules](webhook-call.md#namespace-objects) govern it.
- DNS is not consulted on write. A host name that resolves to a refused address is refused on each call.

A pause that is malformed or too far ahead is `422 Invalid`:
`metadata.annotations[admission.k8s.io/paused-until]: Invalid value: "...": must be an RFC 3339 time no more than 30 minutes in the future`

## Interaction with other admission

- Namespaced webhooks never see `admissionregistration.k8s.io` objects.
- Cluster-level webhooks and admission policies **do** apply to the new kinds. They are not added to the list of exempt configuration resources.
