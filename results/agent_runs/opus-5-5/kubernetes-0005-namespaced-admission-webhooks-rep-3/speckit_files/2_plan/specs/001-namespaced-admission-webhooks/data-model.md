# Data Model: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-12

This file describes the entities, fields, validation rules and state transitions. The exact Go type shapes are in [contracts/api-types.md](./contracts/api-types.md). Design decisions are referenced as R-numbers from [research.md](./research.md).

## Entity overview

```text
Namespace (core/v1) ──label <teamLabelKey>──► Team (derived, not stored)
   │ 1
   │ contains 0..maxConfigurationsPerNamespace (default 10) of each kind
   ▼
NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration
   ├── metadata.annotations["admission.k8s.io/paused-until"]  ──► Pause (derived)
   ├── webhooks[0..10]  ── NamespacedValidatingWebhook / NamespacedMutatingWebhook
   │        └── clientConfig.authSecretRef ──► Secret (core/v1), same ns or Shared webhook credential
   └── status (system-written): lastSpecAuthor, coveredNamespaces, webhooks[], conditions
```

## 1. NamespacedValidatingWebhookConfiguration

| Field | Type | Required | Notes |
|---|---|---|---|
| `metadata` | ObjectMeta | yes | Namespaced. Name is a DNS subdomain. |
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC3339 string | no | See Pause. |
| `webhooks` | []NamespacedValidatingWebhook | no | 0–10 entries (FR-003). Unique `name`, map-list keyed by `name`, patch strategy merge. |
| `status` | NamespacedWebhookConfigurationStatus | — | Status subresource. Written only by the system (FR-005). |

Resource `namespacedvalidatingwebhookconfigurations`, short name `nvwc`, group `admissionregistration.k8s.io`, version `v1alpha1`, subresource `status`.

## 2. NamespacedMutatingWebhookConfiguration

Same as above with `webhooks []NamespacedMutatingWebhook`. Resource `namespacedmutatingwebhookconfigurations`, short name `nmwc`.

## 3. Webhook entry (NamespacedValidatingWebhook / NamespacedMutatingWebhook)

| Field | Type | Default | Validation |
|---|---|---|---|
| `name` | string | — | Required. Qualified name with at least 3 segments (same rule as the cluster-level kinds). Unique within the config. |
| `scope` | `Namespace` \| `Team` | `Namespace` | Enum (FR-007, FR-008). |
| `clientConfig` | NamespacedWebhookClientConfig | — | Required. See §4. |
| `rules` | []RuleWithOperations (v1) | — | Same validation as the cluster-level kinds. `scope` in rules is allowed (`*`, `Namespaced`, `Cluster`). Cluster-scoped resources other than `namespaces` never match, because their request namespace is empty. |
| `matchPolicy` | `Exact` \| `Equivalent` | `Equivalent` | Same as the cluster-level kinds. |
| `objectSelector` | LabelSelector | `{}` | Same as the cluster-level kinds. |
| `matchConditions` | []MatchCondition | — | ≤ 64. CEL compiled with the same environment as the cluster-level kinds. |
| `failurePolicy` | `Fail` \| `Ignore` | `Fail` | FR-003. |
| `timeoutSeconds` | int32 | 10 | 1–30 (FR-003). |
| `sideEffects` | `None` \| `NoneOnDryRun` | — | Required. `Some`/`Unknown` rejected (same as admissionregistration v1). |
| `admissionReviewVersions` | []string | — | Required. Must include `v1` (FR-025). |
| `reinvocationPolicy` (mutating only) | `Never` \| `IfNeeded` | `Never` | |
| ~~`namespaceSelector`~~ | — | — | Not part of the type (FR-002, R21). |

## 4. NamespacedWebhookClientConfig

| Field | Type | Validation |
|---|---|---|
| `url` | *string | Exactly one of `url`/`service`. `https` scheme only. No userinfo, no fragment, no query. Host must be a DNS name or IP literal. A literal in a built-in denied range is rejected at write time (FR-022, early feedback). The authoritative check is at connect time. |
| `service` | *NamespacedServiceReference | `namespace` defaults to the config's namespace. A different namespace must have the same non-empty team label value as the config's namespace (FR-021, checked by the guard, R6). `name` required. `path` optional and must start with `/`. `port` 1–65535, default 443. |
| `caBundle` | []byte | Optional PEM. When empty, system roots are used (FR-021). |
| `authSecretRef` | *WebhookSecretKeyReference | Optional (R14). |

### WebhookSecretKeyReference

| Field | Type | Validation |
|---|---|---|
| `namespace` | string | Defaults to the config's namespace. |
| `name` | string | Required DNS subdomain. |
| `key` | string | Required Secret data key format. |

Write-time rules (guard, R6/R14): if `namespace` ≠ the config namespace, the Secret must exist, carry the shared label, list the config's namespace or team among its consumers, and list the webhook's `url` host among its allowed hosts. `authSecretRef` together with `service` and a cross-namespace Secret is rejected, because a service hostname cannot be on a vendor allow-list. A same-namespace Secret with `service` is allowed. Rejection messages name the failed condition and the reference, never the value.

## 5. NamespacedWebhookConfigurationStatus (system-written)

| Field | Type | Writer | Notes |
|---|---|---|---|
| `lastSpecAuthor` | UserInfo {username, uid, groups, extra} | Main-resource strategy (on create / spec change) | Ignored on input, preserved by the status strategy (FR-006, R7). |
| `observedGeneration` | int64 | Status recorder | |
| `coveredNamespaces` | int32 | Status recorder | Count only (Assumption: covered namespaces as a count). |
| `pausedUntil` | *Time | Status recorder | Effective pause, mirrored for `describe`. |
| `webhooks` | []NamespacedWebhookStatus | Status recorder | Map-list keyed by `name`. |
| `conditions` | []metav1.Condition | Status recorder | `TeamScopeDegraded` (config namespace has no team label value), `WebhooksSkipped` (limit/budget). |

### NamespacedWebhookStatus

| Field | Type | Notes |
|---|---|---|
| `name` | string | Webhook name. |
| `lastCallTime` | *Time | Last attempted call, from any apiserver (newest wins). |
| `lastErrorTime` | *Time | |
| `lastError` | string | ≤ 1536 bytes: identity prefix + category + 1 KiB excerpt, redacted (FR-029, R15). |
| `skipped` | *SkipNotice {reason: `Limit`\|`Budget`\|`AuthorCannotRead`, time, message} | FR-014, R12. |

## 6. Team (derived)

- Definition: the set of non-excluded namespaces whose label `<teamLabelKey>` (default `team`) equals a given non-empty value.
- Not stored. Computed from the namespace informer index `byTeamLabel`. For per-request coverage of a single namespace, the namespace's own labels come from the lister with a live-GET fallback (R8).
- A config's team = the current team value of the config's namespace.

## 7. Shared webhook credential (Secret markings)

| Marker | Kind | Value |
|---|---|---|
| `admission.k8s.io/shared-webhook-credential` | label | `"true"` |
| `admission.k8s.io/webhook-credential-consumers` | annotation | Comma-separated `namespace:<ns>` and/or `team:<value>` |
| `admission.k8s.io/webhook-credential-hosts` | annotation | Comma-separated lowercase hostnames, exact match |

These markers are evaluated at config write time and again at call time (TTL cache ≤ 5 min).

## 8. Pause (derived from annotation)

- Key `admission.k8s.io/paused-until`, an RFC3339 timestamp.
- Write validation: `now < t ≤ now + 30m (+60 s skew)`. Removal is always allowed.
- Effect: while `now < t`, no namespaced webhook of either type, from any config, is called for requests in any namespace that this config covers (FR-026). Cluster-level admission is unaffected.

State transitions:

```text
          set annotation (t ≤ now+30m)               now ≥ t
Active ───────────────────────────────► Paused ───────────────► Active (annotation stale; ignored)
  ▲                                       │
  └──────── remove annotation ────────────┘
Paused ── set annotation again (t' ≤ now+30m) ──► Paused (renewed; each renewal is an audited write)
```

## 9. Configuration lifecycle

```text
(absent) ─create (gate on, guard passes)─► Stored+Active
Stored+Active ─update spec─► guard re-run (FR-009 etc.), lastSpecAuthor updated
Stored+Active ─update metadata only (e.g. pause)─► no FR-009 re-check, lastSpecAuthor unchanged
Stored+Active ─config ns loses team label─► Team hooks cover own ns only; condition TeamScopeDegraded=True
any ─gate turned off─► Stored+Inert (not called; API not served; data kept in etcd)
Stored+Inert ─gate turned on─► Stored+Active
any ─delete─► (absent)   (never blocked by namespaced webhooks, FR-013(a))
```

## 10. Operator configuration (NamespacedWebhookAdmissionConfiguration)

See [contracts/plugin-config.md](./contracts/plugin-config.md). Fields: `teamLabelKey`, `excludedNamespaces`, `maxConfigurationsPerNamespace`, `reservedNamespaceKeys`, `deniedDestinationCIDRs`, `allowedDestinationCIDRs`, `podCIDRs`.

## 11. Fixed limits (not configurable in alpha)

| Limit | Value | Source |
|---|---|---|
| Webhooks per config | 10 | FR-003 |
| Namespaced hooks evaluated per type per request | 20 | FR-014 |
| Total namespaced time per phase per request | 30 s | FR-017 |
| Redirect hops | 3 | FR-023 |
| Response body excerpt | 1 KiB | FR-029 |
| Max pause length | 30 min | FR-026 |
| Credential cache TTL | 5 min | US6-4 |
| Status flush interval per config | ≥ 10 s | R15 |
