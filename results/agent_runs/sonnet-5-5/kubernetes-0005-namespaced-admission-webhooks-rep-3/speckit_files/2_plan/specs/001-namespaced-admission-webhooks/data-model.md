# Data Model: Namespaced Admission Webhooks

Group/version: `admissionregistration.k8s.io/v1alpha1`. Both kinds are namespaced, have a `/status` subresource, and carry the same webhook entry shape apart from `reinvocationPolicy`.

## NamespacedValidatingWebhookConfiguration (`nvwc`) / NamespacedMutatingWebhookConfiguration (`nmwc`)

| Field | Type | Rules |
|---|---|---|
| `metadata.name`, `metadata.namespace` | | DNS subdomain name, required namespace |
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC3339 | Optional. On write, must be in the future and ≤ 30 min ahead (FR-024). Revalidated only when changed |
| `webhooks[]` | []NamespacedValidatingWebhook / NamespacedMutatingWebhook | 1..10 entries (FR-003), unique `name` |
| `status` | NamespacedWebhookConfigurationStatus | Written only by the API server through `/status` |

### Webhook entry

| Field | Type | Rules |
|---|---|---|
| `name` | string | Required, qualified name, unique within the config |
| `clientConfig` | NamespacedWebhookClientConfig | See below |
| `rules` | []RuleWithOperations | Same validation as v1. Wildcard on resources is permitted but cluster-scoped kinds other than `namespaces` never match (spec Assumptions) |
| `objectSelector` | LabelSelector | Optional |
| `matchConditions` | []MatchCondition | Optional, max 64, same CEL validation as v1 |
| `failurePolicy` | `Fail` \| `Ignore` | Default `Fail` |
| `timeoutSeconds` | int32 | 1..30, default 10 |
| `sideEffects` | `None` \| `NoneOnDryRun` | Same as v1 (`Some`/`Unknown` rejected, as in v1) |
| `admissionReviewVersions` | []string | Must include `v1` |
| `reinvocationPolicy` | `Never` \| `IfNeeded` | Mutating only. Default `Never` |
| `scope` | `Namespace` \| `Team` | Default `Namespace` (FR-005) |
| `matchPolicy` | `Exact` \| `Equivalent` | Kept from v1, default `Equivalent` |
| ~~`namespaceSelector`~~ | | **Absent.** Unknown field is rejected by strict decoding (FR-001) |

`namespaceSelector` is deliberately not a field. `scope` is the only coverage control.

### NamespacedWebhookClientConfig

| Field | Type | Rules |
|---|---|---|
| `url` | string | Exactly one of `url`/`service`. Must be `https://`, with a host and no userinfo, query or fragment |
| `service` | {namespace, name, path, port} | Same rules as v1. Service namespace need not equal the config namespace (as in v1) |
| `caBundle` | []byte | Optional. System roots when empty (FR-002) |
| `bearerTokenSecretRef` | {name, key, namespace?} | Optional. `name` and `key` required. `namespace` defaults to the config's namespace. A cross-namespace reference is accepted at write time only if the Secret's grant passes (see Sharing grant) |

### NamespacedWebhookConfigurationStatus

| Field | Type | Notes |
|---|---|---|
| `coveredNamespaces` | int32 | Count of namespaces currently covered (1 for Namespace scope, number of labelled namespaces minus exclusions for Team scope; 0 when the Team claim is not established, FR-008) |
| `lastCallTime` | metav1.Time | Last call to any webhook in the config |
| `lastError` | string | Same text as the user-visible error (FR-022), redacted, ≤ 1 KiB body excerpt plus prefix. Empty after a successful call |
| `conditions` | []metav1.Condition | `TeamClaimEstablished` (Team scope only), `Paused` |

Status updates are coalesced to at most one per config per 30 s.

## Sharing grant (annotation on a Secret, not a new type)

Key: `namespaced-webhook.admission.k8s.io/share`. Value is JSON:

```json
[{"namespaces": ["payments"], "teams": ["nordvik"], "destinations": ["policy.vendor.example", "svc:platform/opa"]}]
```

- An entry authorises a referencing config if its namespace is in `namespaces`, OR the namespace's team label value is in `teams`. AND the call destination is in `destinations` (exact host, or `*.suffix`, or `svc:<ns>/<name>`).
- Empty `destinations` grants nothing. There is no wildcard-all.
- Malformed JSON grants nothing and is reported in the refusal message.
- Same-namespace references need no grant.

## Derived (in-memory) entities

| Entity | Contents | Lifecycle |
|---|---|---|
| `coverageIndex` | `byNamespace`, `byTeam`, ordered hook accessors | Rebuilt on config or Namespace informer events, swapped atomically |
| `namespacedAccessor` | webhook entry + config ns/name/UID/generation, scope, pausedUntil, secret ref | One per entry per index build |
| `credentialCache` | (secret ns/name/key) → value, expiry | TTL 60 s, never logged or exported |
| `statusWriter` queue | per-config pending status | Coalescing, 30 s |

## State transitions

- **Pause**: `not paused → paused (annotation set, ≤30 min) → expired (time passes; no write needed)`. Setting a new value re-enters `paused`. Removing the annotation ends the pause.
- **Team claim**: `unclaimed → established` when the config's namespace gets `<teamLabelKey>=<own name>`. It reverts when the label changes. Effective on the next request.
- **Feature gate**: on → objects served and hooks called. Off → hooks not called and API not served. Objects stay in etcd.
