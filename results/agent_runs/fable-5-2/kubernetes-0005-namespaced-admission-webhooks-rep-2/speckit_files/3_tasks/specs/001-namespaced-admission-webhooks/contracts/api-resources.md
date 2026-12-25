# Contract: API resources

Group/version: `admissionregistration.k8s.io/v1alpha1`. Served only when that version is enabled in `--runtime-config`. Field-level rules are in [../data-model.md](../data-model.md); this file fixes the externally visible surface.

## Resources

| Resource | Kind | Scope | Short | Verbs | Subresources |
|---|---|---|---|---|---|
| `namespacedvalidatingwebhookconfigurations` | `NamespacedValidatingWebhookConfiguration` | Namespaced | `nvwc` | create, get, list, watch, update, patch, delete, deletecollection | `status` (get, update, patch) |
| `namespacedmutatingwebhookconfigurations` | `NamespacedMutatingWebhookConfiguration` | Namespaced | `nmwc` | same | `status` |
| `webhookcredentialgrants` | `WebhookCredentialGrant` | Namespaced | `wcg` | create, get, list, watch, update, patch, delete, deletecollection | — |
| `namespacedwebhookcoverages` | `NamespacedWebhookCoverage` | Namespaced | `nwcov` | get, list | — |

Virtual resource used only for authorization (never served): `namespaceteams.admissionregistration.k8s.io`, cluster-scoped, verb `assign`, `resourceName` = team value.

## Examples

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: pci
  namespace: payments-prod
webhooks:
- name: check.pci.payments.example
  scope: Namespace                    # default
  clientConfig:
    service: {name: pci-policy, port: 443, path: /validate}   # namespace defaults to payments-prod
    caBundle: <PEM>
  rules:
  - apiGroups: [""]
    apiVersions: ["v1"]
    operations: ["CREATE", "UPDATE"]
    resources: ["pods"]
  sideEffects: None
  admissionReviewVersions: ["v1"]
  # failurePolicy: Fail, timeoutSeconds: 10, matchPolicy: Equivalent by default
status:
  coveredNamespaces: 1
  lastCallTime: "2026-12-25T10:14:00Z"
  lastError:
    time: "2026-12-25T10:13:41Z"
    webhook: check.pci.payments.example
    message: 'failed calling webhook: HTTP 404 from https://pci-policy.payments-prod.svc:443/validate: "404 page not found\n"'
```

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedMutatingWebhookConfiguration
metadata:
  name: vendor-defaults
  namespace: claims-prod
webhooks:
- name: defaults.vendor.claims.example
  scope: Team
  clientConfig:
    url: https://policy.vendor.example/v1/admit
    authSecretRef: {namespace: platform-credentials, name: vendor-token, key: token}
  rules: [{apiGroups: [""], apiVersions: ["v1"], operations: ["CREATE"], resources: ["pods"]}]
  sideEffects: None
  admissionReviewVersions: ["v1"]
  reinvocationPolicy: Never
```

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: WebhookCredentialGrant
metadata:
  name: vendor-token-for-claims
  namespace: platform-credentials
spec:
  secretName: vendor-token
  keys: ["token"]
  from:
  - namespace: claims-prod
  - team: claims
  hosts: ["policy.vendor.example"]
```

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedWebhookCoverage
metadata: {name: current, namespace: claims-dev}
team: claims
teamScopingEnabled: true
configurations:
- type: Mutating
  namespace: claims-prod
  name: vendor-defaults
  webhooks: [{name: defaults.vendor.claims.example, scope: Team}]
  pausedUntil: "2026-12-25T03:15:00Z"
```

## Default RBAC (only when the feature gate is on)

| Aggregated into | Rule |
|---|---|
| `view` (hence `edit`, `admin`) | get, list, watch on `namespacedvalidatingwebhookconfigurations`, `namespacedmutatingwebhookconfigurations`, their `/status`, `webhookcredentialgrants`, `namespacedwebhookcoverages` |
| `admin` | create, update, patch, delete, deletecollection on the two config resources and `webhookcredentialgrants` |
| nobody | update/patch on `*/status`; `assign` on `namespaceteams` |

`cluster-admin` holds everything through its wildcard rule. `edit` cannot write configs, so it cannot pause.

## Write-time rejections

All are `422 Invalid` or `403 Forbidden` with the field path and a message that states the rule and, for limits, the limit.

| Condition | Response |
|---|---|
| More than 10 webhooks | Invalid `webhooks`: `must have at most 10 items` |
| Would exceed per-namespace cap | Forbidden: `namespace "<ns>" already has <n> <kind> objects; the limit is <n>` |
| Namespace is excluded | Forbidden: `namespaced webhook configurations cannot be created in excluded namespace "<ns>"` |
| `namespaceSelector` set | Forbidden `webhooks[i].namespaceSelector`: `not supported; coverage is set by scope` |
| `scope: Team`, no team label configured | Forbidden `webhooks[i].scope`: `Team scope is not enabled on this cluster` |
| `timeoutSeconds` outside 1–30, bad `failurePolicy`, missing `v1` in `admissionReviewVersions` | Invalid on the field |
| `matchConditions` uses `authorizer` | Invalid: CEL compile error naming the undeclared reference |
| Both or neither of `url` / `service`; non-https URL; URL host is the API server, `localhost` or a never-allowed IP literal | Invalid `webhooks[i].clientConfig...` |
| `service` is `default/kubernetes`, or its namespace is neither the config's nor a same-team, non-excluded namespace | Forbidden `webhooks[i].clientConfig.service` |
| Same-namespace `authSecretRef`, writer cannot `get` the Secret; applies when the webhook is new or its `clientConfig` changed | Forbidden: `user "<u>" must have "get" permission on secret "<ns>/<name>" to reference it` |
| Cross-namespace `authSecretRef` with `service`, with `caBundle`, or with no grant matching namespace/team, key and URL host | Forbidden `webhooks[i].clientConfig.authSecretRef`: names the missing element, never the Secret's contents |
| Pause annotation added/changed and unparsable, not in the future, or more than 30 minutes ahead | Invalid `metadata.annotations[admission.k8s.io/paused-until]` |
| Update of main resource changes `status`; update of `/status` changes anything else | Change is dropped (standard status-strategy behaviour) |
| `WebhookCredentialGrant` with wildcard or IP host, empty `from`, entry with both `namespace` and `team` | Invalid on the field |

## Namespace label rule (team scoping on)

A Namespace CREATE or UPDATE (including subresources) whose team label value differs from the stored one is `403 Forbidden` unless the requester may `assign` each non-empty value involved:

`namespace "<name>": user "<u>" is not allowed to assign team "<value>" (requires verb "assign" on namespaceteams.admissionregistration.k8s.io "<value>")`

## Compatibility

Alpha: fields may change without conversion, no storage migration, objects may need deleting before upgrade. Lifecycle tags and the feature gate carry the tree's version at merge (see research Decision 17).
