# Data Model: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-24

Source of truth: [spec.md](./spec.md) (Key Entities, FR-001 to FR-044) and [research.md](./research.md). The wire shapes are in [contracts/api.md](./contracts/api.md).

## Entities

### NamespacedValidatingWebhookConfiguration

Stored in one namespace (the **owner namespace**). Served as `admissionregistration.k8s.io/v1alpha1`, namespace-scoped, with a `status` subresource.

| Field | Type | Rule |
|---|---|---|
| `metadata.name` | string | Standard name rules |
| `metadata.namespace` | string | The owner namespace. Must not be in the excluded list (A-11, FR-011) |
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC 3339 time, optional | At most `now + 30m` at write time (FR-029, R-7) |
| `webhooks[]` | `NamespacedValidatingWebhook`, 1 to 10 entries | Maximum 10 per configuration (FR-005) |
| `status` | `NamespacedWebhookConfigurationStatus` | Written by the API server only (R-8) |

Per-namespace limit: at most 10 configurations per owner namespace, operator-configurable (FR-005, R-12).

### NamespacedMutatingWebhookConfiguration

Same shape as above, with `webhooks[]` of `NamespacedMutatingWebhook`. Each entry also has `reinvocationPolicy` (`Never` or `IfNeeded`, default `Never`), as the cluster-level kind does (FR-002).

### NamespacedValidatingWebhook / NamespacedMutatingWebhook (webhook entry)

| Field | Type | Required | Default | Rule |
|---|---|---|---|---|
| `name` | string | yes | | Unique within the configuration. Used in error text (FR-025) |
| `scope` | `Namespace` \| `Team` | no | `Namespace` | Any other value is rejected, naming the field (FR-006, FR-007) |
| `clientConfig.url` | string | one of url or service | | `https://` only (FR-006) |
| `clientConfig.service` | `{namespace, name, path, port}` | one of url or service | | Namespace may differ from the owner (FR-003) |
| `clientConfig.caBundle` | bytes | no | system roots | (FR-003) |
| `credentialRef` | `{secretName, key, namespace}` | no | | `namespace` defaults to the owner namespace. Cross-namespace requires the shareable marker (FR-015, FR-016, R-5) |
| `rules` | `[]RuleWithOperations` | no | | Same as cluster-level |
| `objectSelector` | LabelSelector | no | | Same as cluster-level |
| `matchConditions` | `[]MatchCondition` | no | | Same as cluster-level |
| `failurePolicy` | `Fail` \| `Ignore` | no | `Fail` | (FR-004, A-12) |
| `timeoutSeconds` | int32 | no | 10 | 1 to 30 (FR-004) |
| `sideEffects` | string | no | | Same as cluster-level |
| `admissionReviewVersions` | `[]string` | yes | | Must include `v1` (FR-014) |

**Not accepted**: `namespaceSelector` (FR-002, FR-006). Rejected at create and update with an error naming the field.

**Not included in alpha**: `matchPolicy`. FR-002 does not list it, so it is left out until beta (flagged in research for review).

### NamespacedWebhookConfigurationStatus

| Field | Type | Meaning |
|---|---|---|
| `coveredNamespaces` | int32 | Count of namespaces covered by the configuration's webhooks (A-3, FR-027) |
| `lastCallTime` | time | Time of the most recent webhook call attempt |
| `lastError` | string | Last error in the FR-025 / FR-026 form, length-capped |
| `teamLabelMissing` | bool | True when a `Team`-scoped webhook is in a namespace without the team label (edge case) |

Written by the API server through the status subresource, throttled per R-8.

### Namespace (existing core object, read only)

Not changed by this feature. Its team label value is read from the informer cache, or from the incoming object for `namespaces` requests (R-11). The label key is configurable (R-13).

### Secret (existing core object, read only)

Its shareable marker is the annotation `admission.k8s.io/shareable: "true"` (R-5). The value is read through the API server's client and cached for at most 5 minutes. It is never written to any object the team can read.

## Derived state (not stored)

### Coverage

For a request in namespace `N`, the set of namespaced webhooks that apply:

```text
covering(N) =
    { w in configs(N) }                                          -- Namespace or Team scope
  ∪ { w in configs(M) : w.scope == Team, M not excluded,
                        teamValue(M) == teamValue(N), teamValue(N) != "" }
```

Any namespace in the excluded list is never covered, and this is checked first (FR-011). A namespace without a team label is covered only by its own configurations (edge case).

The coverage index in R-3 keeps this computable in O(1) for a namespace with no covering configuration.

### Pause state

```text
paused(config, now) = config.annotation["admission.k8s.io/paused-until"] parses AND now < pausedUntil
```

A paused configuration's webhooks are skipped for its covered namespaces only (FR-030). Cluster-level plugins are not affected (FR-031).

### Credential cache entry (in memory)

| Key | Value | Expiry |
|---|---|---|
| `(namespace, secretName, key)` | bearer value | `min(readTime + 5m, secret resourceVersion change if observed)` |

The cache is not persisted and not exposed through any API (FR-017, FR-020).

## Validation rules (summary)

| Rule | Source | Where enforced |
|---|---|---|
| Webhook `url` is `https://` | FR-006 | Validation (create, update) |
| Exactly one of `url` or `service` | FR-003 | Validation |
| `timeoutSeconds` in 1 to 30, default 10 | FR-004 | Defaulting and validation |
| `failurePolicy` is `Fail` or `Ignore` | FR-004 | Validation |
| `scope` is `Namespace` or `Team` | FR-007 | Validation |
| No `namespaceSelector` | FR-002, FR-006 | Validation |
| At most 10 webhooks per configuration | FR-005 | Validation |
| At most 10 configurations per owner namespace (configurable) | FR-005, FR-043 | REST strategy on create (best-effort, R-12) |
| Owner namespace not excluded | FR-011, A-11 | REST strategy on create |
| Cross-namespace Secret has the shareable marker | FR-016 | REST strategy on create and update, and re-checked at call time |
| Pause time is RFC 3339, in the future, at most `now + 30m` | FR-029 | Validation (create, update) |
| Error names the field for each rejection | FR-006 | Validation messages |

## State transitions

**Configuration lifecycle**

```text
Created ──(gate on)──> Active
Active  ──(pause annotation set, now < t <= now+30m)──> Paused
Paused  ──(t passes, or annotation cleared)──> Active
Active/Paused ──(gate off)──> Ignored (stored, never called; FR-041)
Ignored ──(gate on)──> Active
```

**Webhook call outcome** (per matching webhook, per request)

```text
Skipped:  not covered | rule or selector no match | match conditions false | paused | gate off
Called:   allowed | denied (FR-025 error) | mutated (patch applied)
Failed:   non-2xx | malformed AdmissionReview | TLS | dial | timeout | missing credential | redirect refused (FR-026)
```

`Failed` becomes an admission error under `failurePolicy: Fail`, and is ignored under `Ignore`. Each attempt emits one audit annotation (R-9) and updates the status subject to throttling (R-8).

## Relationships

- A **configuration** owns 1 to 10 **webhook entries**.
- A **webhook entry** may reference one **Secret key**, in its owner namespace or, with the marker, in another namespace.
- A **configuration** covers zero or more **namespaces**, by its own namespace (`Namespace`) or by team label (`Team`).
- A **namespace** is covered by zero or more **configurations**. Its team label links it to other namespaces of the same team.
