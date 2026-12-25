# Data Model: Namespaced Admission Webhooks

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Field names are the proposed JSON names in `admissionregistration.k8s.io/v1alpha1`. Types are defined in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, with the internal mirror in `pkg/apis/admissionregistration/types.go`.

## NamespacedValidatingWebhookConfiguration

Namespaced (`metadata.namespace` is the owner). Resource `namespacedvalidatingwebhookconfigurations`, status subresource present.

| Field | Type | Notes |
|---|---|---|
| `metadata` | ObjectMeta | `annotations` may carry `admissionregistration.k8s.io/paused-until` (see Pause). |
| `webhooks` | `[]NamespacedValidatingWebhook` | 1 to 10 entries (FR-003). |
| `status` | `NamespacedWebhookConfigurationStatus` | Written only by the apiserver's status worker. |

## NamespacedMutatingWebhookConfiguration

Same shape as above with `[]NamespacedMutatingWebhook`. Resource `namespacedmutatingwebhookconfigurations`.

## NamespacedValidatingWebhook / NamespacedMutatingWebhook (webhook entry)

Accepts the same fields as the cluster-level `ValidatingWebhook` and `MutatingWebhook` entries, plus the additions below. The mutating entry also has `reinvocationPolicy`.

| Field | Type | Required | Validation |
|---|---|---|---|
| `name` | string | yes | Unique within the configuration. Qualified-name style, as cluster-level webhooks. |
| `scope` | `Namespace` \| `Team` | no (default `Namespace`) | Any other value is rejected (FR-004). |
| `clientConfig` | `WebhookClientConfig` | yes | Exactly one of `url` (HTTPS) or `service` (namespace, name, path, port). Both or neither is rejected (FR-004). `caBundle` optional; system roots when omitted (FR-002). |
| `credentialRef` | `CredentialReference` | no | See below. |
| `rules` | `[]RuleWithOperations` | as cluster-level | Same rules as cluster-level webhooks. |
| `namespaceSelector` / coverage selector | n/a | - | Not accepted (FR-001). Unknown fields are rejected by the decoder. |
| `objectSelector` | LabelSelector | no | As cluster-level. |
| `matchConditions` | `[]MatchCondition` | no | As cluster-level (CEL). |
| `failurePolicy` | `Fail` \| `Ignore` | no (default `Fail`) | Other values rejected. |
| `timeoutSeconds` | int32 | no (default 10) | 1 to 30 inclusive (FR-003). |
| `sideEffects` | enum | yes | As cluster-level. |
| `admissionReviewVersions` | `[]string` | yes | As cluster-level; the only supported value is `v1` (FR-011). |
| `matchPolicy` | enum | no | As cluster-level. |

**Relationships**: A webhook entry belongs to exactly one configuration. A configuration belongs to exactly one namespace (its owner).

**Limits**: At most 10 namespaced configurations per namespace (`namespacedWebhookConfigsPerNamespace`, operator setting, default 10). At most 10 webhook entries per configuration. Writes beyond a limit are rejected with the limit and the current count in the message (FR-003).

## CredentialReference

| Field | Type | Notes |
|---|---|---|
| `namespace` | string | Optional. Defaults to the configuration's namespace (FR-012). |
| `name` | string | Secret name. Required. |
| `key` | string | Key inside the Secret. Required. Its value is sent as `Authorization: Bearer <value>`. |

**Resolution rule** (FR-014, decision D6, D7): Allowed when `namespace` equals the configuration's namespace, or the Secret carries `admissionregistration.k8s.io/shared-with-namespaces` and the configuration's namespace appears in its comma-separated list. Otherwise the reference is rejected at write time, or the call fails at call time, with the same generic "missing or not shared" message.

**Never present in**: configuration, status, events, errors, audit, or any object a team can read (FR-013, SC-008).

## Coverage (derived, not stored)

Not an API object. Computed per request (see plan Design Summary item 1 and research D3, D4).

| Input | Source |
|---|---|
| Request namespace N | `attr.GetNamespace()`, or `attr.GetName()` for the `namespaces` resource |
| Team label value of N | Namespace lister; incoming object labels for create/update of a Namespace |
| Team label key | Operator setting, default `team` (FR-006) |
| Excluded namespaces | Operator setting, default `kube-system`, `kube-public`, `kube-node-lease` (FR-009) |

**Covered when**: N is not excluded, and the configuration's scope is `Namespace` with owner == N, or `Team` with a non-empty team label on the owner equal to N's team label.

## NamespacedWebhookConfigurationStatus

| Field | Type | Notes |
|---|---|---|
| `coveredNamespaces` | int32 | Count only, never names (FR-038). Recomputed by the status worker. |
| `lastCallTime` | metav1.Time | Time of the most recent call to any webhook in the configuration (FR-034). |
| `lastError` | string | Text of the most recent call failure, same text as the developer's error, at most 1 KiB (FR-034). Cleared on a successful call. |

**State transitions** (status only, written asynchronously): a successful call updates `lastCallTime` and clears `lastError`. A failure updates both. Coverage count changes when namespaces change labels or are created or deleted.

## Pause (annotation, not a field)

Annotation on a configuration: `admissionregistration.k8s.io/paused-until`.

| State | Condition | Effect |
|---|---|---|
| Not set | Annotation absent or empty | Normal operation. |
| Active | Set, parses as RFC 3339, `now < paused-until` | Webhooks of this configuration are skipped for covered requests. Cluster-level webhooks and policies still run (FR-022). |
| Expired | Set, `now >= paused-until` | Same as not set. The annotation is left in place; it is harmless. |
| Cleared | Annotation removed or set to empty | Same as not set (FR-023). |

**Write-time validation** (decision D10): not RFC 3339 is rejected with the parse error; a time not after the write is rejected; a time more than 30 minutes after the write is rejected with the maximum allowed time (FR-021, edge cases).

## Secret sharing (annotation on a Secret, not a new object)

Annotation on a `Secret`: `admissionregistration.k8s.io/shared-with-namespaces`. Value: comma-separated namespace names; no wildcards. Written by whoever can write the Secret (its owner). Rotating the Secret's value takes effect within 60 seconds of the cache (decision D8), within FR-015's 5 minutes.

## Audit annotation (per call, not stored in etcd)

| Key | Value |
|---|---|
| `namespacedwebhook.admission.k8s.io/<namespace>.<configuration>.<webhook>` | `allowed=<bool>,mutated=<bool>` |

Written only for calls that reach a webhook. Contains no patch content and no response body (FR-037).

## Persistence and upgrade

- No storage migration (FR-033). New resource types are stored under the existing `admissionregistration.k8s.io` prefix.
- Feature gate off: stored objects remain, and the plugins do nothing (FR-032). Gate back on: stored configurations resume without action.
