# Data Model: Namespaced Admission Webhooks

Field-level API contract: [contracts/api-types.md](./contracts/api-types.md). Operator file: [contracts/operator-config.md](./contracts/operator-config.md). Decisions referenced as R*n* are in [research.md](./research.md).

## Persisted API objects

Group/version `admissionregistration.k8s.io/v1alpha1`, both namespaced, both with a `/status` subresource. External types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, internal types in `pkg/apis/admissionregistration/types.go`.

### NamespacedValidatingWebhookConfiguration (`nvwc`)

| Field | Type | Notes |
|---|---|---|
| `metadata` | ObjectMeta | May carry `admission.k8s.io/paused-until`; server stamps `admission.k8s.io/paused-at` |
| `webhooks` | []NamespacedValidatingWebhook | 0–10, list-map keyed by `name` |
| `status` | NamespacedWebhookConfigurationStatus | Server-written |

### NamespacedMutatingWebhookConfiguration (`nmwc`)

Same as above with `webhooks []NamespacedMutatingWebhook`.

### NamespacedValidatingWebhook / NamespacedMutatingWebhook

| Field | Type | Default | Rule |
|---|---|---|---|
| `name` | string | — | Required, fully qualified, unique in the config |
| `clientConfig` | NamespacedWebhookClientConfig | — | Required |
| `rules` | []RuleWithOperations | — | Same validation as `v1` |
| `objectSelector` | *LabelSelector | match all | Same as `v1` |
| `matchConditions` | []MatchCondition | — | Same as `v1`, except `authorizer` is unavailable (R13) |
| `failurePolicy` | `Fail` \| `Ignore` | `Fail` | |
| `timeoutSeconds` | int32 | 10 | 1–30 |
| `sideEffects` | SideEffectClass | — | Required; `None` or `NoneOnDryRun`, as `v1` |
| `admissionReviewVersions` | []string | — | Required, as `v1` |
| `scope` | `Namespace` \| `Team` | `Namespace` | `Team` only in a designated home namespace |
| `reinvocationPolicy` | `Never` \| `IfNeeded` | `Never` | Mutating only |

There is no `namespaceSelector` and no `matchPolicy` (fixed to `Equivalent`).

### NamespacedWebhookClientConfig

| Field | Type | Rule |
|---|---|---|
| `url` | *string | Exactly one of `url`/`service`. `https` scheme, no userinfo, query or fragment (as `v1`) |
| `service` | *ServiceReference (`namespace`, `name`, `path`, `port`) | `namespace` defaults to the config's namespace; must be that namespace or a same-team, non-excluded namespace |
| `caBundle` | []byte | Optional; system roots when empty |
| `authSecretRef` | *WebhookAuthSecretReference | Optional |

### WebhookAuthSecretReference

| Field | Type | Rule |
|---|---|---|
| `namespace` | string | Defaults to the config's namespace. A different namespace requires a `url` webhook and a matching publication |
| `name` | string | Required, DNS subdomain |
| `key` | string | Required, valid Secret key |

### NamespacedWebhookConfigurationStatus

| Field | Type | Meaning |
|---|---|---|
| `coveredNamespaces` | int32 | Namespaces currently covered by at least one webhook of this config |
| `lastCallTime` | *Time | Last call of any webhook of this config, one-minute granularity |
| `lastError` | string | Last call-failure text exactly as shown to the requester; never contains Secret data |
| `conditions` | []Condition | `CoverageHonored` (False reasons: `NotTeamHome`, `TeamLabelMissing`, `NamespaceExcluded`) and `CredentialsHonored` (False reason: `SecretReferenceUnusable`) |

### Validation rules by requirement

| Rule | Where | Requirement |
|---|---|---|
| ≤ 10 webhooks; field rules above | `pkg/apis/admissionregistration/validation` | FR-002 to FR-004 |
| ≤ N configs per namespace, both kinds together (create only) | registry strategy via injected policy | FR-003 |
| `scope: Team` only in a designated home | registry strategy via injected policy | FR-008 |
| Service namespace in own namespace or team | same | FR-015 |
| `authSecretRef` permitted, host approved | same | FR-018 |
| `paused-until` RFC 3339 and ≤ now + 30 m, checked when added or changed | registry strategy | FR-030 |
| Status only through `/status`; spec changes ignored there | status strategy | FR-005 |

State-dependent rules ratchet (R12) and are all re-evaluated at call time.

## Annotations

| Key | On | Written by | Meaning |
|---|---|---|---|
| `admission.k8s.io/paused-until` | config | user with update | End of pause |
| `admission.k8s.io/paused-at` | config | API server | Server time when `paused-until` last changed |
| `admission.k8s.io/webhook-auth-namespaces` | Secret | Secret owner | Namespaces allowed to reference it |
| `admission.k8s.io/webhook-auth-teams` | Secret | Secret owner | Team values allowed to reference it (from a home namespace) |
| `admission.k8s.io/webhook-auth-hosts` | Secret | Secret owner | Exact `host[:port]` values the token may be sent to |

## Operator configuration (file, not an API object)

`NamespacedAdmissionWebhookConfiguration`, `apiserver.config.k8s.io/v1alpha1`.

| Field | Default |
|---|---|
| `teamLabelKey` | `team` |
| `excludedNamespaces` | `kube-system`, `kube-public`, `kube-node-lease` |
| `maxConfigurationsPerNamespace` | 10 |
| `requestBudgetSeconds` | 30 |
| `teamHomes[]` `{team, namespace, uid}` | none |
| `additionalProtectedResources[]` `{group, resource}` | none |
| `reservedNamespaceKeys[]` | none (built-ins always apply) |
| `internalCIDRs[]` | none (built-ins always apply) |
| `allowedInternalDestinations[]` `{cidr, ports[]}` | none |

## Derived, in-memory state

| Entity | Derived from | Used for |
|---|---|---|
| **Team** | Namespaces with the same non-empty `teamLabelKey` value, minus excluded | Coverage, service-reference check |
| **Honoured home** | `teamHomes` entry ∧ live Namespace with that name and UID ∧ its team label equals the entry's team | `Team` scope, team-published credentials |
| **Coverage index** | Config informers + Namespace informer + settings | namespace → ordered webhooks |
| **Compiled webhook** | One webhook entry at a given config resourceVersion: selectors, CEL matcher, HTTP client | Dispatch; cached per config UID + resourceVersion |
| **Secret cache entry** | Secret GET, 60 s TTL, including negative results | Bearer token and publication check |
| **Call outcome** | A dispatch result | Status controller, events, metrics, audit |

## State transitions

### Config coverage

```text
                 +-------------------------------+
   created  ---> | Namespace scope: own namespace|
                 +-------------------------------+
                       | webhook has scope: Team and namespace is an honoured home
                       v
                 +-------------------------------+
                 | Team scope: all team namespaces|
                 +-------------------------------+
                       | designation removed, UID mismatch, team label changed or removed
                       v
                 own namespace only, CoverageHonored=False (immediate)

   config namespace on excluded list  --->  inert, coveredNamespaces=0
```

### Pause

```text
   Active --(paused-until set, validated, paused-at stamped)--> Paused
   Paused --(now >= min(paused-until, paused-at+30m))--------> Active     no write needed
   Paused --(annotation removed or changed)------------------> Active | Paused
```

### One webhook call

```text
   covered & matched
        |-- config paused ------------------------> skipped (audit: SkippedPaused)
        |-- budget exhausted ---------------------> timeout -> failurePolicy
        |-- service/credential/destination refused -> call failure -> failurePolicy
        |-- response allowed ---------------------> Allowed (mutating: patch applied)
        |-- response denied ----------------------> Denied -> request rejected
        `-- HTTP error / bad response / timeout --> call failure -> failurePolicy

   Namespace objects: every non-Allowed outcome, and any patch outside the
   permitted label/annotation changes, ends as "request proceeds unmodified".
```
