# Data Model: Namespaced Admission Webhooks

**Feature**: `001-namespaced-admission-webhooks` | **Date**: 2026-12-26

Field-level API contract: [contracts/api-types.md](./contracts/api-types.md). Decisions referenced as R*n* are in [research.md](./research.md).

## Entities

### NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration

API objects, `admissionregistration.k8s.io/v1alpha1`, namespaced, stored in etcd. Short names `nvwc`, `nmwc`.

| Field | Type | Notes |
|---|---|---|
| `metadata` | ObjectMeta | `generation` bumps only when `webhooks` changes. Annotation `admission.k8s.io/paused-until` is the pause. |
| `webhooks` | list of webhook entry, map-keyed by `name` | 0–10 entries, unique names. |
| `status` | config status | Written only by the API server. |

Relationships: lives in one **home namespace**; covers that namespace and, for Team-scoped entries, the home namespace's team.

### Webhook entry (`NamespacedValidatingWebhook`, `NamespacedMutatingWebhook`)

| Field | Type | Default | Validation |
|---|---|---|---|
| `name` | string | required | Qualified name, unique in the config. |
| `clientConfig` | client config | required | See below. |
| `rules` | `[]RuleWithOperations` (v1 type) | | As v1. `scope` in a rule is accepted; cluster-scoped matches are never dispatched except Namespace objects (mutating). |
| `objectSelector` | LabelSelector | match all | As v1. |
| `matchConditions` | `[]MatchCondition` | | As v1, at most 64, compiled without `authorizer` (R20). |
| `failurePolicy` | `Fail` \| `Ignore` | `Fail` | |
| `timeoutSeconds` | int32 | 10 | 1–30. |
| `sideEffects` | `None` \| `NoneOnDryRun` | required | As v1. |
| `admissionReviewVersions` | []string | required | Must include `v1`. |
| `scope` | `Namespace` \| `Team` | `Namespace` | `Team` rejected at write unless Team scope is enabled. |
| `reinvocationPolicy` | `Never` \| `IfNeeded` | `Never` | Mutating only. |
| `namespaceSelector` | LabelSelector | | Declared only so it can be rejected: must be nil. |

### Client config (`NamespacedWebhookClientConfig`)

| Field | Type | Validation |
|---|---|---|
| `url` | *string | Exactly one of `url` / `service`. `https` only; no user info, query or fragment. |
| `service` | *ServiceReference (`namespace`, `name`, `path`, `port`) | `namespace` defaults to the home namespace; `port` defaults to 443. Other namespaces need writer authorization (FR-021). |
| `caBundle` | []byte | Optional PEM; system roots when empty. |
| `authSecretRef` | *credential reference | Optional. |

### Credential reference (`SecretKeyReference`)

| Field | Type | Validation |
|---|---|---|
| `namespace` | string | Defaults to the home namespace. A different namespace requires `url` and a matching publication. |
| `name` | string | Required, DNS subdomain. |
| `key` | string | Required, valid Secret key. |

### Config status (`NamespacedWebhookConfigurationStatus`)

| Field | Type | Notes |
|---|---|---|
| `coveredNamespaces` | int32 | Count of namespaces currently covered by at least one entry; 0 when the home namespace is excluded. |
| `lastCallTime` | *Time | Most recent call of any entry, as seen by any API server. |
| `lastError` | string | Text of the most recent failed call (FR-039), at most ~1.5 KiB including prefix. Not cleared by later successes; events on the config carry the timestamps. |
| `lastWriter` | `UserInfo` (`username`, `uid`, `groups`, `extra`) | Set by the server on create and each non-status update (R13). |

### Team

Not stored. The set of namespaces whose label `<teamLabelKey>` has the same non-empty value. A namespace is in at most one team. Derived from the Namespace informer.

### Secret publication

Not a new object: two annotations on a `v1/Secret`, set by whoever may update it. See [contracts/secret-publication.md](./contracts/secret-publication.md).

| Annotation | Value |
|---|---|
| `admission.k8s.io/webhook-allowed-namespaces` | Comma-separated namespace names, or `*`. |
| `admission.k8s.io/webhook-allowed-hosts` | Comma-separated exact host names, lower case, no ports or wildcards. |

### Operator configuration (`NamespacedAdmissionWebhookConfiguration`)

File-based, `apiserver.config.k8s.io/v1alpha1`, read at start-up. See [contracts/operator-config.md](./contracts/operator-config.md).

| Field | Default |
|---|---|
| `teamLabelKey` | `team` |
| `enableTeamScope` | `false` |
| `excludedNamespaces` | `kube-system`, `kube-public`, `kube-node-lease` |
| `maxConfigurationsPerNamespace` | `10` |
| `additionalProtectedNamespaceKeys` | empty |
| `deniedDestinationCIDRs` | empty (loopback, link-local and unspecified are always denied) |

## In-memory structures (per API server, per plugin)

| Structure | Key | Value | Invalidation |
|---|---|---|---|
| Compiled hook cache | config UID + generation + index | parsed selectors, compiled match conditions, HTTP client | Config deleted or generation changed. |
| Coverage snapshot | namespace name | ordered hook list | Any config event; Namespace add/delete/team-label change. Rebuilt lazily. |
| Credential cache | Secret ref + home namespace + host | token, expiry | 5 min TTL (10 s for failures). |
| Call observations | config key | last call time, last error, consecutive failures per webhook | Flushed to status and events by the reporter. |

## Validation rules by requirement

| Rule | Where | Requirement |
|---|---|---|
| Field shapes, defaults, 10-webhook limit, `namespaceSelector` forbidden, `https` URL | `pkg/apis/admissionregistration/validation` | FR-002–FR-005 |
| Per-namespace config limit across both kinds | registry create path | FR-005 |
| Team scope enabled; writer may write configs in every covered namespace | registry `authz.go` | FR-011, FR-012 |
| Writer may write configs in the Service's namespace | registry `authz.go` | FR-021 |
| Writer may `get` same-namespace Secret; cross-namespace Secret is published for namespace and host, with `url` only, from a non-excluded namespace | registry `authz.go` | FR-027, FR-028 |
| `paused-until` is RFC 3339 and at most 30 min ahead | strategy validation | FR-035 |
| Status writable only by `system:apiserver` | status strategy | FR-006 |

## State transitions

### Config effectiveness (per request, per config)

```text
                       gate off / home ns excluded
   stored ───────────────────────────────────────────► ignored
     │
     │ gate on, home ns not excluded
     ▼
   active ──── paused-until in (now, now+30m] ───► paused ── time passes ──► active
     │                                              │
     │ deleted                                      │ deleted
     ▼                                              ▼
   gone                                           gone
```

`paused` affects only that config's entries. No state of a config changes how cluster-level admission behaves.

### One team webhook call

```text
covered? ─no─► skip
   │yes
paused? ─yes─► skip + audit "paused"
   │no
rules / objectSelector / matchConditions match? ─no─► skip
   │yes
dry-run and sideEffects != None(OnDryRun)? ─yes─► reject request (as cluster-level)
   │no
resolve credential (if any) ─fail─► failed call
   │ok
resolve + filter destination ─denied─► failed call
   │ok
POST AdmissionReview (≤3 same-host https redirects, one deadline) ─error / non-2xx / malformed─► failed call
   │response
allowed=false ─► denial
   │allowed
(mutating) apply patch; Namespace object: verify only unprotected labels/annotations changed ─no─► failed call, patch dropped
   │ok
record audit + metrics; mutated ─► request reinvocation

failed call:  Namespace object ─► record, continue
              failurePolicy=Ignore ─► record, continue
              failurePolicy=Fail ─► reject request
denial:       Namespace object ─► record, continue
              otherwise ─► reject request with prefixed message
```
