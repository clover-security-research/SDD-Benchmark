# Data Model: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Wire-level field definitions (Go types, JSON names, tags) are in
[contracts/api-types.md](./contracts/api-types.md). This document describes entities, relationships,
validation rules and state.

## Entity overview

```text
Namespace (core/v1, existing)
  └─ labels[<teamLabel>] = team value ─────────────┐
                                                   │ defines
NamespacedValidatingWebhookConfiguration (ns)       ▼
NamespacedMutatingWebhookConfiguration   (ns)    Team (virtual: set of non-excluded namespaces
  ├─ metadata.annotations[admission.k8s.io/paused-until] → Pause      sharing one team value)
  ├─ webhooks[0..10] : NamespacedWebhook                                ▲
  │     ├─ clientConfig : url | service(ns,name,path,port), caBundle    │ authorized by
  │     │     └─ authSecretRef → Secret(ns,name).data[key]  (Credential reference)
  │     ├─ scope : Namespace | Team ─────────────────────────────────── Team-scope grant
  │     └─ rules, objectSelector, matchConditions, failurePolicy,        (RBAC: register on
  │        timeoutSeconds, sideEffects, admissionReviewVersions,          webhookteams/<team>)
  │        reinvocationPolicy (mutating only)
  └─ status : recordedTeam, coveredNamespaces, lastCallTime, lastError, conditions
```

## 1. NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration

Namespaced, group `admissionregistration.k8s.io`, version `v1alpha1`, resources
`namespacedvalidatingwebhookconfigurations` / `namespacedmutatingwebhookconfigurations`, short names
`nvwc` / `nmwc`, subresource `status`.

| Field | Type | Notes |
|---|---|---|
| `metadata` | ObjectMeta | `name` DNS subdomain; annotation `admission.k8s.io/paused-until` (see Pause) |
| `webhooks` | []NamespacedValidatingWebhook / []NamespacedMutatingWebhook | 1..10 entries, `listType=map`, `listMapKey=name` |
| `status` | NamespacedWebhookConfigurationStatus | server-owned |

**Validation (strategy + `pkg/apis/admissionregistration/validation`)**
- `len(webhooks)` in [1, 10]; webhook names unique within the config; each name a DNS subdomain with at
  least three segments (same rule as cluster webhooks).
- Create rejected if the namespace already holds `maxConfigsPerNamespace` configs (both kinds combined).
- Create/update rejected if the config's namespace is in the excluded list **and** any webhook has
  `scope: Team` (configs in excluded namespaces may exist but never cover other namespaces — Edge
  "Excluded namespaces"; `Namespace` scope configs there are accepted but inert, reported via
  condition `ConfigNamespaceExcluded`).
- Authorization checks (Team grant, Secret `get`) — see sections 4 and 5.

**Relationships**: belongs to one Namespace; references 0..n Secrets; targets Services in its own
namespace or same-team namespaces.

## 2. NamespacedWebhook (validating / mutating item)

| Field | Type | Default | Rules |
|---|---|---|---|
| `name` | string | — | required, DNS subdomain ≥3 segments, unique in config |
| `clientConfig` | NamespacedWebhookClientConfig | — | required, see 2a |
| `rules` | []RuleWithOperations | — | same validation as v1; operations ⊆ {CREATE, UPDATE, DELETE, CONNECT, *}; `scope` field of a rule may be `Namespaced` or `*` (cluster-scoped matches only `namespaces`) |
| `objectSelector` | *LabelSelector | `{}` | same as v1 |
| `matchConditions` | []MatchCondition | — | ≤64, CEL compiled with the same env as v1 |
| `failurePolicy` | `Fail`\|`Ignore` | `Fail` | |
| `timeoutSeconds` | int32 | 10 | 1..30 |
| `sideEffects` | `None`\|`NoneOnDryRun` | — | required (as v1) |
| `admissionReviewVersions` | []string | — | required, must include `v1` |
| `scope` | `Namespace`\|`Team` | `Namespace` | |
| `reinvocationPolicy` (mutating) | `Never`\|`IfNeeded` | `Never` | |
| ~~`namespaceSelector`~~ | — | — | not in schema (FR-002) |
| ~~`matchPolicy`~~ | — | — | not in schema; behaves as `Equivalent` |

### 2a. NamespacedWebhookClientConfig

| Field | Type | Rules |
|---|---|---|
| `url` | *string | exactly one of `url`/`service`; scheme `https`; no user info, fragment or query; host must not be `localhost` or a literal IP in the denied set (FR-005) |
| `service` | *ServiceReference `{namespace,name,path,port}` | `namespace` must be the config's namespace, or a non-excluded namespace whose team label equals the config namespace's team label (checked via namespace GET at write time) (FR-004); port 1–65535, default 443 |
| `caBundle` | []byte | optional; when empty, system roots are used (FR-003) |
| `authSecretRef` | *SecretKeyReference `{namespace,name,key}` | optional; `namespace` defaults to config namespace; `name` DNS subdomain; `key` valid Secret key |

## 3. NamespacedWebhookConfigurationStatus

| Field | Type | Writer | Meaning |
|---|---|---|---|
| `recordedTeam` | string | main-resource strategy only | team value authorized at last write; empty if no `Team` webhooks |
| `coveredNamespaces` | int32 | plugin status writer | count of namespaces currently covered (own ns + team members) |
| `lastCallTime` | *metav1.Time | status writer | last call to any webhook in this config (any API server) |
| `lastError` | *WebhookCallError | status writer | most recent failed call; **no response-body text** (FR-025) |
| `conditions` | []metav1.Condition | status writer | type `Ready`; reasons below |
| `observedGeneration` | int64 | status writer | generation the status reflects |

`WebhookCallError`: `webhook` (`<ns>/<config>/<webhook>`), `class` (enum, research R10), `httpStatus`
(int32, 0 if none), `time`.

`Ready` condition reasons: `InEffect` (True), `Paused`, `TeamLabelMismatch`, `ConfigNamespaceExcluded`,
`SkippedByRequestLimit`, `FeatureDisabled` (False). `SkippedByRequestLimit` is set when the config was
skipped by the per-request cap within the last 10 minutes; it does not mean the config never runs.

## 4. Team / Team-scope grant (virtual)

- **Team** = `{ns ∈ Namespaces | ns ∉ excluded ∧ ns.labels[teamLabel] == value}`. Not stored.
- **Grant** = authorization decision for `register` on `admissionregistration.k8s.io/webhookteams`,
  resourceName `<value>`, cluster scope.
- Checked when: create with any `Team` webhook; update where the old config had no `Team` webhook and
  the new one does; update where the config namespace's current team label ≠ `status.recordedTeam`
  and the new config has `Team` webhooks. Config namespace with no team label + any `Team` webhook →
  rejected naming the expected label key.
- Max 10 configs with any `Team` webhook per team value (cluster-wide); create beyond that rejected.

## 5. Credential reference

- Write-time: `get` on `secrets/<name>` in `<namespace>` for the request user when the ref is new or
  changed.
- Call-time: value of `Secret.data[key]` (bytes, trimmed of one trailing newline) sent as
  `Authorization: Bearer <value>`; cached ≤60 s per `(namespace,name,key)`.
- Never copied into any object, error, event, metric, log, or audit annotation.

## 6. Pause — state transitions

```text
          set annotation (now < t ≤ now+30m)
 Active ───────────────────────────────────▶ Paused(until=t)
   ▲                                            │
   │  annotation removed / t reached (no write) │
   └────────────────────────────────────────────┘
   Paused ──set new t (validated again)──▶ Paused(until=t')
```

- Writes adding/changing the annotation with an unparseable value, a time ≤ now, or > now+30m are
  rejected.
- An unchanged, already-expired value is accepted on unrelated updates and treated as Active.
- Pause affects only this config's webhooks.

## 7. Coverage snapshot (in-memory, per API server)

| Element | Content |
|---|---|
| `byNamespace[ns]` | entries for `Namespace`-scope webhooks of configs in `ns`, plus demoted `Team` entries |
| `byTeam[value]` | entries for `Team`-scope webhooks whose config namespace still carries `value` |
| entry | config ref (kind, ns, name, uid, generation), webhook accessors, `pausedUntil`, sort key `<ns>/<name>` |

Request resolution: labels = (Namespace CREATE) new labels; (Namespace UPDATE) old ∪ new team values;
otherwise namespace lister → live GET on NotFound. Applicable entries = `byNamespace[ns]` ∪
`byTeam[v]` for each team value `v`, minus paused, then the per-request cap (research R8).

## 8. Operator settings (kube-apiserver)

`teamLabel` (default `team`), `excludedNamespaces` (default `kube-system,kube-public,kube-node-lease`),
`maxConfigsPerNamespace` (default 10, ≥1), `deniedCIDRs` (default empty; loopback, link-local,
unspecified and the API server's own addresses are always denied). Shared by registry and plugins.
