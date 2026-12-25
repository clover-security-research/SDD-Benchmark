# Data Model: Namespaced Admission Webhooks

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Field names are the JSON names. Go types live in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` with internal counterparts in `pkg/apis/admissionregistration/types.go`. "W" marks rules enforced when the object is written (validation or registry); "C" marks rules enforced again when a webhook is about to be called. Anything safety-relevant is both.

## Persisted kinds

### NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration

Group/version `admissionregistration.k8s.io/v1alpha1`, namespaced, resources `namespacedvalidatingwebhookconfigurations` (`nvwc`) and `namespacedmutatingwebhookconfigurations` (`nmwc`), subresource `/status`.

| Field | Type | Notes |
|---|---|---|
| `metadata` | ObjectMeta | Annotation `admission.k8s.io/paused-until` carries the pause (see below). |
| `webhooks` | []Webhook, list-map on `name` | 0–10 entries (W). |
| `status` | Status | Written only through `/status`. |

#### Webhook entry

| Field | Type | Default | Rules |
|---|---|---|---|
| `name` | string | — | Required, unique in the config, fully qualified DNS name as for cluster-level webhooks (W). |
| `scope` | `Namespace` \| `Team` | `Namespace` | `Team` rejected when no team label is configured (W); ignored and treated as `Namespace` at run time in that case (C). |
| `clientConfig` | ClientConfig | — | Required. |
| `rules` | []RuleWithOperations | — | Same type and validation as `v1`. Rules can only ever match namespaced resources and `namespaces` (C). |
| `matchPolicy` | `Exact` \| `Equivalent` | `Equivalent` | As `v1`. |
| `objectSelector` | LabelSelector | match all | As `v1`. |
| `namespaceSelector` | LabelSelector | — | Reserved. Must be unset; any value is rejected with a message pointing at `scope` (W). |
| `matchConditions` | []MatchCondition | — | As `v1` (max 64), compiled without `authorizer` variables; an expression using them is a validation error (W) and cannot evaluate (C). |
| `failurePolicy` | `Fail` \| `Ignore` | `Fail` | Not honoured for Namespace objects, which never fail on a team webhook (C). |
| `timeoutSeconds` | int32 | `10` | 1–30 (W). |
| `sideEffects` | `None` \| `NoneOnDryRun` | — | Required, as `v1`. |
| `admissionReviewVersions` | []string | — | Required; must contain `v1` (W). `v1` is always sent. |
| `reinvocationPolicy` | `Never` \| `IfNeeded` | `Never` | Mutating kind only. |

#### ClientConfig

Exactly one of `url` or `service` (W).

| Field | Type | Rules |
|---|---|---|
| `url` | string | `https`, host required, no userinfo, query or fragment (W, existing `ValidateWebhookURL`). Host must not be `kubernetes`, `kubernetes.default[.svc[.<cluster domain>]]`, `localhost`, or an IP literal in a never-allowed class (W). The address actually dialled is checked on every connection and redirect hop (C). |
| `service.namespace` | string | Defaults to the config's namespace. Must be the config's namespace, or with team scoping on a non-excluded namespace with the same non-empty team value (W, C). |
| `service.name` | string | Required. `default/kubernetes` is never valid (W, C). At call time the Service must exist, not be ExternalName, and have a selector (C). |
| `service.path`, `service.port` | string, int32 | As `v1`; port default 443. |
| `caBundle` | []byte | Optional PEM. Empty means system roots. Must be empty when `authSecretRef` is cross-namespace (W). There is no way to skip verification. |
| `authSecretRef.namespace` | string | Defaults to the config's namespace. |
| `authSecretRef.name`, `.key` | string | Both required when the ref is set. Same namespace: writer must be authorized to `get` the Secret (W). Other namespace: a matching grant must exist, and `url` must be used (W, C). Secret and key must exist at call time (C). |

#### Status

| Field | Type | Meaning |
|---|---|---|
| `coveredNamespaces` | int32 | Number of namespaces currently covered by at least one webhook of this config. |
| `lastCallTime` | Time | Most recent call to any webhook of this config, coarsened to the minute. |
| `lastError` | `{time, webhook, message}` | Most recent call failure. `message` is the same sanitised, redacted text the requester saw (≤ 2 KiB). |
| `conditions` | []Condition | `Active` (False with reason `NamespaceConfigLimitExceeded`, `TeamConfigLimitExceeded`, `NamespaceExcluded` or `TeamScopeDisabled` and a message stating the limit); `NamespaceObjects` (reason `AllowlistEmpty` when rules match `namespaces` but nothing may be set; `ResponseDiscarded` with the reason for the last discarded response). |

#### Pause annotation

`admission.k8s.io/paused-until: <RFC 3339>`.

- W: when added or changed, must parse, be in the future and at most 30 minutes ahead of the API server clock. Unchanged values are not re-validated.
- C: honoured only if it parses, is in the future, and is no more than 30 minutes (plus one minute of clock-skew tolerance between API servers) ahead. Anything else means "not paused".
- Effect: this config's webhooks are skipped in every namespace it covers. Nothing else changes.

#### State

```text
            write config                 pause set (≤30m)
 (absent) ───────────────▶ Active ◀──────────────────────▶ Paused
                             │  ▲        pause expires / removed
        cap exceeded,        │  │
        ns excluded,         ▼  │ cause removed
        team scope off     Ignored (condition Active=False)
```

`Ignored` applies to the whole config for namespace cap and excluded namespace, and to its `Team` webhooks only for team cap and disabled team scope.

### WebhookCredentialGrant

Group/version `admissionregistration.k8s.io/v1alpha1`, namespaced (lives in the Secret's namespace), resource `webhookcredentialgrants` (`wcg`). No status.

| Field | Type | Rules |
|---|---|---|
| `spec.secretName` | string | Required. Secret in the grant's own namespace. Need not exist yet. |
| `spec.keys` | []string | Optional. Empty means any key. |
| `spec.from` | []`{namespace}` \| `{team}` | 1–64 entries; each sets exactly one of `namespace` (exact name) or `team` (exact value). `team` entries are honoured only while team scoping is on (C). |
| `spec.hosts` | []string | 1–16 exact lowercase DNS names, optional `:port` (default 443). No wildcards, no IP literals. |
| `spec.caBundle` | []byte | Optional PEM trust anchors for the listed hosts; otherwise system roots. |

A reference `(config namespace N, secret S/name/key, url host H)` is **granted** when a grant in namespace `S` names the Secret, permits the key, has a `from` entry matching `N` (by name, or by `N`'s current team value), and lists `H`.

## Computed kind (not persisted)

### NamespacedWebhookCoverage

Resource `namespacedwebhookcoverages`, namespaced, verbs `get`, `list` only. Exactly one object per namespace, named `current`.

| Field | Type | Meaning |
|---|---|---|
| `configurations[]` | list | One entry per config with at least one webhook covering this namespace. |
| `.type` | `Validating` \| `Mutating` | |
| `.namespace`, `.name` | string | Where the config lives. |
| `.webhooks[]` | `{name, scope}` | Covering webhooks, in dispatch order. No destination details. |
| `.pausedUntil` | Time | Set while a valid pause is in effect. |
| `teamScopingEnabled` | bool | Whether the operator has enabled `Team` scope. |
| `team` | string | This namespace's team value, when team scoping is on. |

## Operator settings

Kind `NamespacedAdmissionWebhookConfiguration`, `apiserver.config.k8s.io/v1alpha1`, read once at startup. See [contracts/operator-configuration.md](./contracts/operator-configuration.md) for the file format.

| Field | Default | Validation |
|---|---|---|
| `teamLabel` | unset (team scoping off) | Qualified label key. Must not start with `pod-security.kubernetes.io/` or be `kubernetes.io/metadata.name`. |
| `excludedNamespaces` | `kube-system`, `kube-public`, `kube-node-lease` | The three defaults are always included. |
| `maxConfigurationsPerNamespace` | 10 | 1–100, per kind. |
| `maxTeamConfigurationsPerTeam` | 10 | 1–100, per kind. |
| `maxInFlightCallsPerNamespace` | 50 | 1–1000. |
| `destinations.reservedCIDRs` | none (added to built-ins) | Valid CIDRs. |
| `destinations.allowedCIDRs`, `.allowedHosts` | none | Must not intersect never-allowed classes. |
| `destinations.apiServerAddresses` | none (added to detected ones) | IPs, CIDRs or hostnames always refused. |
| `namespaceObjects.allowedLabelKeys`, `.allowedAnnotationKeys` | empty | Exact keys. Must not contain `teamLabel` or any `pod-security.kubernetes.io/` key. |
| `mutationExempt.groups`, `.users` | groups: `system:masters` | — |
| `auditPatches` | `true` | — |

## In-memory derived state (the manager)

| Structure | Key → value | Rebuilt / expires |
|---|---|---|
| Coverage index | namespace → ordered validating hooks, ordered mutating hooks, each with owning config identity and parsed pause time | On change of any config, any Namespace's team label or existence |
| Ignored set | config → reason | With the index |
| Credential cache | (secret namespace, name, key) → value or "missing" | 60 s; 10 s for missing |
| Client cache | hash of (endpoint, trust source, has-credential) → REST client | LRU; never holds a credential value |
| In-flight counters | owning namespace → count | Per call |
| Status recorder | config → last call time, last error, conditions, dirty flag | Flushed ≤ once per 30 s per config |

## Relationships

```text
Namespace ──(team label, operator-designated)──▶ Team value
    │                                               │
    │ contains                                      │ same value ⇒ covered by Team-scoped hooks
    ▼                                               ▼
Namespaced*WebhookConfiguration ──webhooks[]──▶ Webhook ──clientConfig──▶ url | Service (own ns / same team)
                                                    │
                                                    └─authSecretRef──▶ Secret (same ns: writer can read)
                                                                        │
                                                                        └─(other ns) needs WebhookCredentialGrant
                                                                           {secretName, from, hosts, caBundle}
```

## Identities used in messages, audit and status

A webhook is always identified as `<config namespace>/<config name>/<webhook name>`. Within one namespace the same config name may exist once per kind; audit entries and coverage carry `type` to disambiguate.
