# Contract: API

## Resources

| Kind | Resource | Short name |
|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | `nvwc` |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | `nmwc` |

Group/version `admissionregistration.k8s.io/v1alpha1`; namespaced; `/status` subresource; category `api-extensions`. Verbs: create, get, list, watch, update, patch, delete, deletecollection.

## Example

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedMutatingWebhookConfiguration
metadata:
  name: sidecar
  namespace: payments-policy
  annotations:
    admission.k8s.io/paused-until: "2026-12-25T03:15:00Z"   # optional
webhooks:
- name: inject.payments.example.com
  scope: Team                       # Namespace (default) | Team
  clientConfig:
    url: https://policy.vendor.example/v1/mutate            # or service: {...}
    authSecretRef:
      namespace: platform-policy    # default: this namespace
      name: vendor-token
      key: token                    # default: token
  rules:
  - apiGroups: [""]
    apiVersions: ["v1"]
    operations: ["CREATE"]
    resources: ["pods"]
  admissionReviewVersions: ["v1"]
  sideEffects: None
  timeoutSeconds: 10                # default 10
  failurePolicy: Fail               # default Fail
  reinvocationPolicy: Never         # mutating only
authorizedTeam: payments            # system-set, read-only
status:                             # system-set
  observedGeneration: 1
  coveredNamespaces: 14
  lastCallTime: "2026-12-25T02:58:10Z"
  lastError:
    time: "2026-12-25T02:58:10Z"
    webhook: inject.payments.example.com
    category: HTTPStatus
    httpStatus: 503
```

## Refusals (422 unless noted)

| Case | Field | Message must include |
|---|---|---|
| `namespaceSelector` set | `webhooks[i].namespaceSelector` | use `scope` |
| Missing team permission | `webhooks[i].scope` | `cover`, `webhookteams`, the team value |
| Home namespace has no team label | `webhooks[i].scope` | the label key |
| Service elsewhere, no permission | `...clientConfig.service` | `create services/proxy`, the Service |
| Local Secret not readable | `...authSecretRef` | `get secrets` |
| Shared Secret absent **or** unapproved | `...authSecretRef` | one fixed message for both |
| API server or forbidden address | `...url` / `...service` | the rule broken |
| Pause malformed or too far ahead | `metadata.annotations[...]` | 30 minutes |
| Over the config limit | none; 403 | the limit |

## Compatibility

Additive. Existing kinds, their dispatch, and `IsExemptAdmissionConfigurationResource` do not change. With the gate off the resources are not served and stored objects are retained.
