# Data Model: Namespaced Admission Webhooks

Group/version: `admissionregistration.k8s.io/v1alpha1`. Both kinds are namespaced, have a `status` subresource, and are served only when `NamespacedAdmissionWebhooks` is on. Field names follow the cluster-level `ValidatingWebhook`/`MutatingWebhook` where they overlap.

## NamespacedValidatingWebhookConfiguration (`nvwc`) / NamespacedMutatingWebhookConfiguration (`nmwc`)

| Field | Type | Rules |
|-------|------|-------|
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC 3339 string | On write: parseable, not in the past, at most 30 min ahead (FR-017). Expired value is ignored at call time. |
| `spec.webhooks[]` | list of webhook | 1 to 10 entries (FR-004). Names unique within the config. |
| `status.coveredNamespaces` | int32 | Count only (Assumptions). Server-written. |
| `status.lastCallTime` | time | Server-written, rate-limited. |
| `status.lastError` | string | Server-written, sanitized, credential redacted, capped length. |

## Webhook entry (shared by both kinds)

| Field | Type | Rules |
|-------|------|-------|
| `name` | string | DNS-style, unique per config. |
| `scope` | `Namespace` \| `Team` | Default `Namespace`. `Team` needs the per-team authorization (FR-006). |
| `clientConfig.url` | string | `https` only; exactly one of `url`/`service` (FR-003); destination guard (FR-008b). |
| `clientConfig.service` | name, namespace (default: config namespace), path, port | Namespace must be own, same team, or allow-listed (FR-008a). |
| `clientConfig.caBundle` | bytes | Optional; system roots when empty. |
| `clientConfig.credentialRef` | `{namespace, name, key}` | `namespace` defaults to the config's. Cross-namespace requires Secret availability (FR-009). |
| `rules[]` | RuleWithOperations | As cluster-level. Cluster-scoped resources other than `namespaces` never match; config kinds never match (FR-007). |
| `objectSelector` | LabelSelector | As cluster-level. |
| `matchConditions[]` | CEL | As cluster-level, same limits. |
| `matchPolicy` | `Exact` \| `Equivalent` | Kept from cluster-level (assumed, see research R4). |
| `failurePolicy` | `Fail` \| `Ignore` | Default `Fail`. |
| `timeoutSeconds` | int32 | 1 to 30, default 10. |
| `sideEffects` | `None` \| `NoneOnDryRun` | As cluster-level. |
| `admissionReviewVersions` | []string | Must include `v1`. |
| `reinvocationPolicy` | `Never` \| `IfNeeded` | Mutating kind only. |
| `namespaceSelector` | n/a | Rejected if set (FR-002). Not present in the v1alpha1 Go type, so rejection is a strict-decoding / unknown-field error with a specific validation message for unstructured writers. |

## Derived and runtime entities (not persisted)

- **Team**: label value on a namespace under the operator-set key (default `team`). Team of a config = value on the config's namespace. A config in a namespace with no team label cannot use `scope: Team` (rejected on write).
- **Coverage index**: `map[namespace] -> ordered []webhook`, rebuilt from informers on config or namespace change. Order: config name, then namespace, then webhook list order (FR-016, edge case). Excluded namespaces never appear.
- **Credential cache entry**: `{secret ref, value, expiry <= 5 min}`. Never logged, never exposed.
- **Pause state**: derived from the annotation at call time.
- **Status aggregator**: per-config counters flushed at a bounded rate.

## Relationships

- Config -> Namespace (owner by placement), Config -> Team (via the namespace label), Config -> Secret (credentialRef, subject to availability), Config -> Service (clientConfig.service, subject to allow-list).
- Team scope authorization: SubjectAccessReview on `namespacedwebhookteams/<team>` verb `use` (assumed resource name; research R5).

## State transitions

- Pause: `unset -> set (<=30 min) -> expired (ignored) -> unset/replaced`. No controller cleanup.
- Gate: `off -> on` restores effect of stored configs; `on -> off` keeps stored data, kinds not served, plugins no-op.
- Namespace coverage: changes with the namespace's team label; evaluated against the request object's label for Namespace CREATE/UPDATE, stored label otherwise.
