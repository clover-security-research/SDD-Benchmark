# Data Model: Namespaced Admission Webhooks

## Namespaced webhook configuration

Two namespace-scoped resources share the same configuration envelope:

- `NamespacedValidatingWebhookConfiguration`
- `NamespacedMutatingWebhookConfiguration`

Each object is stored in a namespace and has normal Kubernetes `ObjectMeta`. Its namespace is the owner scope for configuration RBAC, same-namespace Secret defaults, and namespace-scoped coverage. A configuration's `spec.scope` applies to each webhook in the configuration. The API group/version is `admissionregistration.k8s.io/v1alpha1`.

### Spec fields

| Field | Type / shape | Validation and behavior |
|---|---|---|
| `webhooks` | list of `NamespacedWebhook` | Required, 1–10 items, unique webhook names. Evaluated by configuration name and then webhook list order. |
| `scope` | `Namespace` or `Team` | Required. `Namespace` covers only the object's namespace. `Team` covers namespaces whose platform-authorized configured team-label value equals `team`. |
| `team` | string | Required for `Team`, forbidden for `Namespace`; one value per configuration. |
| `clientConfig` | HTTPS URL or `ServiceReference` plus optional `caBundle` | Exactly one URL or Service. Service namespace may differ from configuration namespace. URL must be HTTPS. |
| `credentialRef` | optional Secret namespace/name/key reference | Namespace defaults to configuration namespace. Referencing user needs `use` authorization. Value is only read by apiserver and sent as a bearer credential over HTTPS. |
| `rules` | standard `RuleWithOperations` list | Resource and operation matching follows admissionregistration webhook rule semantics, including Namespace resources. |
| `objectSelector` | optional `LabelSelector` | Evaluated against the admission object using existing webhook semantics. |
| `matchConditions` | optional list of standard webhook match conditions | Evaluated by existing CEL webhook condition machinery. |
| `failurePolicy` | `Fail` or `Ignore` | Defaults to `Fail`. |
| `timeoutSeconds` | integer | 1–30; defaults to 10. |
| `sideEffects` | standard webhook side-effect declaration | Required and enforced for dry-run requests using existing webhook rules. |
| `admissionReviewVersions` | list of supported versions | Required; negotiates standard AdmissionReview request/response versions. |
| `reinvocationPolicy` | mutating resource only | Uses standard mutating-webhook reinvocation behavior. |

The API rejects `namespaceSelector` and any unsupported cluster-scoped matching fields. Operator-level configuration supplies the team label key (default `team`), excluded namespaces (defaults `kube-system`, `kube-public`, `kube-node-lease`), and per-namespace configuration limit (default 10).

### Status fields

| Field | Type | Behavior |
|---|---|---|
| `coveredNamespaces` | non-negative integer | Count of authorized namespaces currently covered; names are not listed. |
| `lastCallTime` | timestamp | Most recent namespaced webhook call for the configuration. |
| `lastFailure` | bounded diagnostic record | Most recent sanitized failure time, webhook name, and useful error detail; no token, Secret value, or unbounded response body. |

Status is written through a status subresource and updated asynchronously with coalescing so admission requests do not wait for etcd status writes. Repeated failures/timeouts generate aggregated events.

## Namespaced webhook

Each webhook has a unique DNS-style name and the endpoint, rules, filters, failure behavior, timeout, side effects, review versions, and mutation reinvocation fields above. The validating and mutating resources expose only the applicable fields for their kind. Webhook matching is independent of requester identity, so controller and GitOps requests use the same match path as user requests.

## Team namespace coverage

Coverage is a dynamic set derived from namespaces that:

1. Are not excluded by operator configuration.
2. Have the operator-selected team label key with the configuration's `team` value.
3. Have that ownership value authorized by existing platform namespace controls.

The namespace informer/lister is the read path. Namespace create/update matching reads the candidate object only after platform ownership controls in the existing admission chain have established or validated its team label. A client-supplied label alone does not authorize coverage. Namespace-scoped configurations ignore team labels.

## Credential reference

`credentialRef` identifies one Secret key, not the credential value. Authorization for `use` is checked when the reference is configured. The apiserver resolves the key for the call; missing Secret or key is a webhook call failure and follows `failurePolicy`. Credentials are omitted from config output, status, events, audit annotations, and user-facing errors. On redirect, authorization is never forwarded to a different HTTPS authority.

## Pause window

The pause state is the `admissionregistration.k8s.io/namespaced-webhook-pause-until` annotation on either resource. Its value is an RFC3339 timestamp. It is valid only when later than the current time and no more than 30 minutes ahead. During the interval, all namespaced webhook calls for requests covered by that configuration are skipped; platform admission continues. After expiry, evaluation resumes without a controller update.

## Admission decision record

An evaluation records the request namespace, configuration, webhook, allow/reject result, and whether mutation occurred. Request identity stays in the ordinary audit user field. Mutation patches, response bodies, and credentials are not included in central audit annotations.
