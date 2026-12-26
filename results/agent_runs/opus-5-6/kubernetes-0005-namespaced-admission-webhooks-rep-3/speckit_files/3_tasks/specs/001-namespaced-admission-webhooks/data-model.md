# Data Model: Namespaced Admission Webhooks

Phase 1 output. Wire format, refusal messages and permissions are in the [API contract](contracts/admissionregistration-api.md).

## Persisted entities

### NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration

Namespaced, `admissionregistration.k8s.io/v1alpha1`, with a `/status` subresource.

| Field | Type | Rules |
|---|---|---|
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC 3339 time | Optional. At most 30 minutes ahead when set or changed |
| `webhooks` | list, map key `name` | 0–10 entries |
| `status` | object | Written only by the API server |

`metadata.generation` increases when `webhooks` changes.

### Webhook entry

| Field | Default | Rules |
|---|---|---|
| `name` | none | Required, fully qualified, unique in the config |
| `scope` | `Namespace` | `Namespace` or `Team` |
| `clientConfig` | none | Required, see below |
| `rules` | none | As cluster-level. Refused if a rule names only protected resources |
| `failurePolicy` | `Fail` | `Fail` or `Ignore` |
| `matchPolicy` | `Equivalent` | `Exact` or `Equivalent` |
| `namespaceSelector` | none | Must be absent. The field exists so that it is refused rather than silently dropped |
| `objectSelector` | empty | As cluster-level |
| `sideEffects` | none | Required: `None` or `NoneOnDryRun` |
| `timeoutSeconds` | 10 | 1–30 |
| `admissionReviewVersions` | none | Required, must include `v1` |
| `matchConditions` | none | As cluster-level, up to 64 |
| `reinvocationPolicy` (mutating only) | `Never` | Only `Never` is accepted |

### Client configuration

| Field | Rules |
|---|---|
| `url` | Exactly one of `url` and `service`. `https://` only; no user info, query or fragment |
| `service` | `namespace`, `name`, `path`, `port` (default 443) |
| `caBundle` | Optional PEM. Refused with a Secret from another namespace |
| `authSecretRef.name` | Required if `authSecretRef` is set |
| `authSecretRef.namespace` | Defaults to the config's namespace when read; not written back to the object |
| `authSecretRef.key` | Default `token` |

### Configuration status

| Field | Type | Meaning |
|---|---|---|
| `observedGeneration` | int64 | Generation that `conditions` and `coveredNamespaces` describe |
| `coveredNamespaces` | int32 | Namespaces currently covered by at least one webhook of the config |
| `lastCallTime` | time | Last call, accurate to about 5 minutes |
| `lastFailure` | object | `webhook`, `category`, `httpStatusCode` (if any), `time` |
| `conditions` | list, map key `type` | One type, `Effective` |

`Effective` reasons:

| Status | Reason | Meaning |
|---|---|---|
| True | `Effective` | All webhooks can be called |
| False | `TeamHomeNotRegistered` | `Team` webhooks are not called; `Namespace` ones are unaffected |
| False | `NamespaceExcluded` | The operator excluded this namespace |
| False | `LimitExceeded` | Too many configs in the namespace; the oldest take effect |
| False | `PredatesNamespace` | The config is older than its namespace |

Pausing does not change `Effective`. It is visible in the annotation, in `kubectl describe` and in metrics.

### AdmissionWebhookTeam

Cluster-scoped, `admissionregistration.k8s.io/v1alpha1`. No status.

| Field | Rules |
|---|---|
| `spec.team` | Required, non-empty, valid label value |
| `spec.homeNamespaces` | 1–32 entries, map key `name` |
| `spec.homeNamespaces[].name` | Required, valid namespace name. The namespace need not exist yet |
| `spec.homeNamespaces[].uid` | Optional. If set, only the namespace with this UID qualifies |

Several objects may name the same team. Its homes are the union.

### Annotations on existing objects

| Object | Annotation | Meaning |
|---|---|---|
| Secret | `admission.k8s.io/webhook-allowed-hosts` | Hosts the token may be sent to |
| Secret | `admission.k8s.io/webhook-allowed-namespaces` | Config namespaces that may use it |
| Secret | `admission.k8s.io/webhook-ca-key` | Data key with the CA for those hosts |
| Service | `admission.k8s.io/webhook-allowed-namespaces` | Config namespaces that may call it |

A malformed value grants nothing.

## Operator configuration

`NamespacedWebhookConfiguration` in `namespacedwebhook.admission.k8s.io/v1alpha1`, read at startup from the admission configuration file. See the [operator contract](contracts/operator-configuration.md).

## In-memory state (per API server)

| Entity | Key | Content | Lifetime |
|---|---|---|---|
| Config index entry | config namespace | Compiled webhooks of its effective configs, sorted | Rebuilt when a config, its namespace or the limit order changes |
| Home index | team value | Registered home names and UIDs | Rebuilt when a registration changes |
| Credential cache | Secret namespace and name | Secret data and publication annotations | 60 s; misses 10 s |
| Transport cache | config UID, client configuration, target host | HTTP transport, never the credential | LRU; dropped when the refused address set changes |
| Refused address set | none | Prefixes and addresses, with a version | Refreshed every minute and on relevant informer events |
| In-flight count | config namespace | Number of active calls | Removed at zero |
| Call results | config UID | Last call, last failure, recent failure count | Until the config is deleted |

## Relationships

```text
AdmissionWebhookTeam ──spec.team──────────► team label value ◄──label── Namespace (covered)
        │                                                                   ▲
        └─spec.homeNamespaces──► Namespace (home) ──contains──► configuration ──► webhook (scope: Team)
                                                                                      │
                                              Service (same team, or opted in) ◄──────┤
                                              Secret (own namespace, or published) ◄──┘
```

The label only makes a namespace covered. The registration is what lets one cover others.

## Derived rules

**Home**: namespace `N` is a home for team `v` if a registration for `v` lists `N` (with a matching UID, if given), `N` carries team label `v`, and `N` is not excluded.

**Covered**: webhook `W` of config `C` in namespace `N` covers a request in namespace `R` if `C` is effective, `R` is not excluded, the resource is not protected, and:

- `W.scope = Namespace` and `R = N`; or
- `W.scope = Team`, `N` is a home for `v`, and `R` carries team label `v`. For an UPDATE of Namespace `R`, either the old or the new label may match.

**Service usable** from config namespace `N`: the Service is in `N`; or `N` is a home for `v` and the Service's namespace carries team label `v`; or the Service lists `N`. Never `default/kubernetes`, and never type `ExternalName`.

**Credential usable** for host `H`: the Secret is in `N` and `H` is the configured host or listed by the Secret; or the Secret is elsewhere and lists both `N` and `H`.

## State transitions

### Pause

| From | Event | To |
|---|---|---|
| Active | annotation set, up to 30 minutes ahead | Paused |
| Paused | time passes, or annotation removed | Active |
| Paused | annotation moved later, up to 30 minutes from now | Paused |

### Outcome of one matching webhook

| Situation | `Fail` | `Ignore` | On a Namespace object |
|---|---|---|---|
| Allowed | continue | continue | continue |
| Denied | reject (403) | reject (403) | warn, continue |
| Call failed | reject (500) | continue, recorded as failed open | warn, continue |
| Match condition error | reject (403), as cluster-level | skip the webhook, as cluster-level | warn, continue |
| Patch returned without an object, or not applicable | reject (500), as cluster-level | reject (500), as cluster-level | warn, continue |
| Paused | skip, recorded | skip, recorded | skip, recorded |
| Request itself cancelled or timed out | request times out | request times out | request times out |
