# Data Model: Namespaced Admission Webhooks

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md) | **API contract**: [contracts/namespaced-webhook-api.md](./contracts/namespaced-webhook-api.md)

Types are in `admissionregistration.k8s.io/v1alpha1`. The internal types mirror them in `pkg/apis/admissionregistration/types.go`. Names below are the field names of the API.

## NamespacedValidatingWebhookConfiguration

Namespace-scoped. One object holds up to 10 webhooks.

| Field | Type | Rules |
|---|---|---|
| `metadata.name` | string | DNS subdomain. Unique within the namespace. |
| `metadata.namespace` | string | Owns the config. Must not be an excluded namespace (FR-019). |
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC 3339 time | Optional. Set or changed only to a time at most 30 minutes after the write (FR-033). |
| `webhooks` | list of NamespacedValidatingWebhook | 1 to 10 entries (FR-009). Names unique within the object. |
| `status` | NamespacedWebhookConfigurationStatus | Written by the apiserver only. |

## NamespacedMutatingWebhookConfiguration

Same shape as above, with `webhooks` of type NamespacedMutatingWebhook. Each entry also has `reinvocationPolicy`.

## NamespacedValidatingWebhook / NamespacedMutatingWebhook (webhook entry)

Mirrors the cluster-level entry, minus `namespaceSelector` (FR-002, FR-003).

| Field | Type | Rules |
|---|---|---|
| `name` | string | Unique within the config. A DNS-style name with at least three segments, as the cluster-level kinds require. |
| `scope` | `Namespace` \| `Team` | Default `Namespace` (FR-011). |
| `clientConfig` | NamespacedWebhookClientConfig | See below. |
| `rules` | list of RuleWithOperations | Same rules as cluster-level kinds. Used for matching (FR-016). |
| `objectSelector` | LabelSelector | Optional. Same as cluster-level. |
| `matchConditions` | list of MatchCondition | Optional, CEL. Same as cluster-level. |
| `failurePolicy` | `Fail` \| `Ignore` | Default `Fail` (FR-008). |
| `timeoutSeconds` | int32 | 1 to 30, default 10 (FR-007). |
| `sideEffects` | `None` \| `NoneOnDryRun` \| `Unknown` \| `Some` | Same as cluster-level. |
| `admissionReviewVersions` | list of string | Same as cluster-level. |
| `reinvocationPolicy` | `Never` \| `IfNeeded` | Mutating only. Default `Never`. |

## NamespacedWebhookClientConfig

| Field | Type | Rules |
|---|---|---|
| `url` | string | `https://` only (FR-004). Mutually exclusive with `service`. |
| `service` | ServiceReference | `namespace`, `name`, `path`, `port`. May name any namespace (FR-005). Mutually exclusive with `url`. |
| `caBundle` | bytes | Optional. Trusted roots are used when omitted (FR-006). |
| `authSecretRef` | NamespacedSecretKeyRef | Optional. Value is sent as bearer credential (FR-022). |

Exactly one of `url` and `service` must be set (FR-004).

## NamespacedSecretKeyRef

| Field | Type | Rules |
|---|---|---|
| `namespace` | string | Defaults to the config's namespace (FR-023). |
| `name` | string | Required. |
| `key` | string | Required. Names the key in the Secret's `data`. |

Write-time rule: the submitter must be able to `get` the referenced Secret (FR-024). The value is never stored in the config.

## NamespacedWebhookConfigurationStatus

Written by the apiserver. Read-only for users.

| Field | Type | Meaning |
|---|---|---|
| `coveredNamespaces` | int32 | Number of namespaces the config currently covers (FR-041). 0 when the team label is missing (FR-015). |
| `lastCallTime` | time | Time of the last call to any of the config's webhooks. |
| `lastError` | string | Text of the last error, using the same format as the user-visible error. Empty on success. Redacted (FR-040). |
| `paused` | bool | True while the pause annotation is in effect (FR-036). |
| `conditions` | list | Reports `TeamLabelMissing` when a `Team`-scoped config has no team label (FR-015). |

## Derived in-memory state (not stored)

**Coverage index** (plugin-side, from informers)
- `byNamespace`: namespace name → configs with `scope: Namespace` in that namespace.
- `byTeam`: team label value → configs with `scope: Team` whose own namespace has that value.
- Built without excluded namespaces. Rebuilt on informer events.

**Secret value cache**
- Key: `(namespace, name, key)`. Value: bytes, read time.
- Expires after 5 minutes (FR-025). Never serialized.

**Pause state**
- Derived from the annotation and the current time, on each request.
- An expired pause is no longer in effect, with no write needed (FR-035).

## Validation rules (write time)

| Rule | Source | Error names |
|---|---|---|
| Exactly one of `url`, `service` | FR-004 | field path |
| `url` is `https://` | Edge cases | field path |
| `timeoutSeconds` in 1 to 30 | FR-007 | field path and range |
| At most 10 webhooks | FR-009 | count and limit |
| At most 10 configs of each kind per namespace | FR-009 | limit and current count |
| Namespace not excluded | FR-019 | namespace name |
| `authSecretRef` readable by submitter | FR-024 | Secret name and that read access is missing |
| Pause annotation RFC 3339 | Edge cases | field path |
| Pause at most 30 minutes ahead | FR-033 | the 30-minute maximum |
| `namespace.config.webhook` fits 63 characters | Research R11 | the 63-character limit |
| `namespaceSelector` absent | FR-003 | field path |

## State transitions

**Config lifecycle**: created → (updated | paused | unpaused | deleted). Pausing only sets the annotation. The pause expires by time, so no write is needed to leave the paused state.

**Coverage lifecycle** for one namespace:
- Team label set to `X` → covered by `Team` configs whose namespace has `X`.
- Team label changed to `Y` → coverage moves within the informer delay (FR-020, SC-009).
- Team label removed → no `Team`-scope coverage.
- Namespace excluded → never covered (FR-019).

**Gate state**: gate on → kinds served and webhooks called. Gate off → kinds not served, nothing called, nothing deleted (FR-049).
