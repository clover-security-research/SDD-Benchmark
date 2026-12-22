# Data Model: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12

All API kinds are in `admissionregistration.k8s.io/v1alpha1`. They are served only when the `NamespacedAdmissionWebhooks` gate is on and the v1alpha1 group version (or these resources) is enabled through `--runtime-config`. Go types live in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` (external) and `pkg/apis/admissionregistration/types.go` (internal). Wire-level schemas are in [contracts/](./contracts/).

---

## 1. NamespacedValidatingWebhookConfiguration (`nvwc`)

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `metadata` | ObjectMeta | yes | — | Namespaced. Name is a DNS subdomain. Annotation `admission.k8s.io/paused-until` follows the Pause rules (§6). |
| `webhooks` | []NamespacedValidatingWebhook | no | — | ≤ 10 entries (FR-007). Names unique within the config. `listType=map`, `listMapKey=name`. |
| `status` | NamespacedWebhookConfigurationStatus | no | — | Written only by the API server (§5). |

### NamespacedValidatingWebhook

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `name` | string | yes | — | Fully qualified DNS subdomain, same as `v1.ValidatingWebhook.name`. |
| `clientConfig` | NamespacedWebhookClientConfig | yes | — | §3 |
| `rules` | []v1.RuleWithOperations | no | — | Same validation as the cluster-level type. Resources `namespaces` (incl. subresources) are allowed; any other cluster-scoped resource can be listed but never matches (FR-014). |
| `scope` | `Namespace` \| `Team` | no | `Namespace` | FR-006. `Team` requires the config namespace to have the team label (checked in admission, FR-008). |
| `failurePolicy` | `Fail` \| `Ignore` | no | `Fail` | FR-006 |
| `matchPolicy` | `Exact` \| `Equivalent` | no | `Equivalent` | Same as cluster-level. |
| `objectSelector` | LabelSelector | no | `{}` | Same as cluster-level. |
| `matchConditions` | []v1.MatchCondition | no | — | ≤ 64, CEL. Same validation as cluster-level. |
| `sideEffects` | `None` \| `NoneOnDryRun` \| `Some` \| `Unknown` | yes | — | Same semantics; dry-run requests are rejected for `Some`/`Unknown`. |
| `timeoutSeconds` | int32 | no | `10` | 1–30 (FR-006). |
| `admissionReviewVersions` | []string | yes | — | Must include `v1` (FR-024). |
| `namespaceSelector` | — | **not present** | — | The field doesn't exist on this type. Decoding a manifest that sets it fails strict field validation (`unknown field "namespaceSelector"`), which satisfies FR-002's "MUST be rejected". |

## 2. NamespacedMutatingWebhookConfiguration (`nmwc`)

Same as §1, with `webhooks: []NamespacedMutatingWebhook`. Each mutating webhook adds one field:

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `reinvocationPolicy` | `Never` \| `IfNeeded` | no | `Never` | Same semantics as cluster-level, across both sets (FR-022). |

Behavioural constraint: patches to `namespaces` objects are limited to non-protected labels and annotations (FR-021, research R16).

## 3. NamespacedWebhookClientConfig

| Field | Type | Required | Rules |
|---|---|---|---|
| `url` | string | one-of | Must be `https://`. No user info, query or fragment. Host must not be an IP literal in the always-denied set (loopback, link-local, unspecified). The full destination check runs at call time (FR-005). |
| `service` | NamespacedServiceReference | one-of | §3.1 |
| `caBundle` | []byte | no | PEM. If empty, system roots are used (FR-003). |
| `credential` | CredentialReference | no | §4 |

Exactly one of `url` / `service` must be set.

### 3.1 NamespacedServiceReference

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `namespace` | string | no | config namespace | Must be the config namespace, or a namespace whose team-label value equals the config namespace's. Must not be excluded (FR-004). Enforced in admission. |
| `name` | string | yes | — | DNS-1035 label. |
| `path` | string | no | — | Same rules as `v1.ServiceReference.path`. |
| `port` | int32 | no | `443` | 1–65535 |

## 4. CredentialReference

| Field | Type | Required | Default | Rules |
|---|---|---|---|---|
| `namespace` | string | no | config namespace | Must be the config namespace, or an operator-designated `sharedCredentialNamespaces` entry (FR-020). |
| `name` | string | yes | — | Secret name (DNS subdomain). |
| `key` | string | yes | — | Data key (config-map key format). |

**Opt-in on the referenced Secret** (only for Secrets in shared-credential namespaces; ignored on own-namespace Secrets except `allowed-hosts`):

| Annotation | Value | Meaning |
|---|---|---|
| `admission.k8s.io/namespaced-webhook-shared` | `"true"` | Required before any other namespace can reference the Secret. |
| `admission.k8s.io/namespaced-webhook-allowed-hosts` | comma-separated hosts | The token is only sent to these hosts. A config whose URL host isn't listed is rejected. |
| `admission.k8s.io/namespaced-webhook-allowed-teams` | comma-separated team values | Only configs whose namespace has one of these team values may reference it. |

When `allowed-hosts` is absent, the token's allowed-host set is the single configured host (research R8).

**Invariant**: the Secret value never appears in any object, status, event, error, metric, log or audit annotation.

## 5. NamespacedWebhookConfigurationStatus

| Field | Type | Description |
|---|---|---|
| `observedGeneration` | int64 | Generation the status reflects. |
| `coveredNamespaces` | int32 | Count of non-excluded namespaces covered by any webhook in the config (FR-017, FR-029). |
| `lastCallTime` | *metav1.Time | Time of the most recent call, successful or not, seen by the writing API server. |
| `lastError` | string | FR-028 text of the most recent failure. Cleared to `""` after a later success. ≤ 2 KiB. |
| `conditions` | []metav1.Condition | `CallsOmitted` (True when the per-request cap skipped this config in the last flush window; reason `PerRequestCapExceeded`). `listType=map`, `listMapKey=type`. |

Written via the `/status` subresource. Merge patch, at most once per config per 10 s per API server (research R15).

## 6. Pause (annotation on either config kind)

| Key | Value | Rules |
|---|---|---|
| `admission.k8s.io/paused-until` | RFC 3339 timestamp | On create, or when the value changes: must parse, be ≤ now+30m and ≥ now−60s (API server clock). Absent or past means not paused. |

State transitions per config:

```
Active ──set(t ≤ now+30m)──▶ Paused(t)
Paused(t) ──set(t' ≤ now+30m)──▶ Paused(t')        (extend / shorten)
Paused(t) ──annotation removed──▶ Active
Paused(t) ──clock passes t──▶ Active               (no write needed)
```

While a config is Paused: none of its webhooks are called, each skipped request gets an audit annotation, and the `paused` gauge is 1.

## 7. NamespacedWebhookCoverageReview (`namespacedwebhookcoveragereviews`, create-only, not persisted)

| Field | Type | Description |
|---|---|---|
| `metadata.namespace` | string | The namespace being asked about. |
| `spec` | `{}` | Empty, reserved. |
| `status.team` | string | Team value of the namespace (empty if none). |
| `status.excluded` | bool | True if the namespace is in the excluded list. When true, `configurations` is always empty. |
| `status.configurations[]` | CoveringConfiguration | Sorted in call order (namespace, name). |

**CoveringConfiguration**: `kind` (`NamespacedValidatingWebhookConfiguration` \| `NamespacedMutatingWebhookConfiguration`), `namespace`, `name`, `webhooks[]` (`name`, `scope`), `pausedUntil` (*Time).

## 8. Team (derived, not an object)

- **Membership**: `team(ns) = ns.labels[teamLabelKey]`. A namespace is a member of team T iff `team(ns) == T`, `T != ""` and ns isn't excluded.
- **Integrity**: changing `labels[teamLabelKey]` on a Namespace (add, change or remove) requires `assign` on `namespaceteams.admissionregistration.k8s.io/<value>` for each old and new value (FR-018, research R9).

## 9. NamespacedWebhookAdmissionConfiguration (operator file, `apiserver.config.k8s.io/v1alpha1`)

Loaded from `--namespaced-admission-webhook-config`. Types live in `staging/src/k8s.io/apiserver/pkg/apis/apiserver`.

| Field | Type | Default | Validation |
|---|---|---|---|
| `teamLabelKey` | string | `team` | Qualified label key. Must not have the `kubernetes.io`/`k8s.io` domain or the `pod-security.kubernetes.io/` prefix. |
| `excludedNamespaces` | []string | `[kube-system, kube-public, kube-node-lease]` | DNS-1123 labels. The defaults are always added to whatever list is given. |
| `maxConfigurationsPerNamespace` | int32 | `10` | 1–100 |
| `maxWebhooksPerRequest` | int32 | `50` | 1–500 |
| `sharedCredentialNamespaces` | []string | `[]` | DNS-1123 labels. Must not overlap `excludedNamespaces`. |
| `deniedDestinationCIDRs` | []string | `[]` | Valid CIDRs. Loopback, link-local and unspecified are always denied in addition. |
| `protectedNamespaceKeyPrefixes` | []string | `[]` | Label key prefixes. |

## 10. Relationships

```
Namespace ──(teamLabelKey value)──▶ Team (derived)
NVWC/NMWC ──stored in──▶ Namespace
NVWC/NMWC.webhook(scope=Namespace) ──covers──▶ its own Namespace
NVWC/NMWC.webhook(scope=Team) ──covers──▶ every non-excluded Namespace in the same Team
webhook.clientConfig.service ──▶ Service in own Namespace or same Team
webhook.clientConfig.credential ──▶ Secret in own Namespace or shared-credential Namespace (opted in)
NamespacedWebhookCoverageReview(ns) ──computes──▶ the set of configs covering ns
```
