# Data Model: Namespaced Admission Webhooks

Group/version: `admissionregistration.k8s.io/v1alpha1`. Fields and examples are in [contracts/api.md](contracts/api.md); reasons are in [research.md](research.md).

## NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration

Both are namespaced and have a `status` subresource.

| Field | Type | Rules |
|---|---|---|
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC 3339 time | If changed: valid, and at most 30 minutes ahead |
| `webhooks` | list, map key `name` | At most 10. Names unique and fully qualified |
| `status` | see below | Written only by the API server |

`metadata.generation` increases only when `webhooks` changes.

### Webhook entry

| Field | Default | Rules |
|---|---|---|
| `name`, `rules`, `objectSelector`, `matchConditions` | – | Same validation as cluster-level v1, plus the rule restrictions below |
| `clientConfig.url` / `clientConfig.service` | – | Exactly one. URL is HTTPS with no user info, query or fragment. Service must not be `default/kubernetes` |
| `clientConfig.service.namespace` | config's namespace | Another namespace requires `create` on `services/proxy` there |
| `clientConfig.caBundle` | system roots | Valid PEM. Not allowed with a Secret from another namespace |
| `clientConfig.authSecretRef` | none | `name` and `key` required; `namespace` defaults to the config's |
| `scope` | `Namespace` | `Namespace` or `Team` |
| `failurePolicy` | `Fail` | `Fail` or `Ignore` |
| `timeoutSeconds` | 10 | 1–30 |
| `sideEffects` | – | `None` or `NoneOnDryRun` |
| `admissionReviewVersions` | – | Must include `v1` |
| `reinvocationPolicy` (mutating only) | `Never` | `Never` or `IfNeeded` |

`namespaceSelector` and `matchPolicy` do not exist on these kinds.

### Rule restrictions

- Reject rules that name a protected resource or one of its subresources, including under a wildcard group.
- Reject rules whose group is `admissionregistration.k8s.io`, `authentication.k8s.io`, `authorization.k8s.io` or `rbac.authorization.k8s.io`.
- Reject `scope: Cluster`, except in a rule for `namespaces`.
- Reject mutating rules naming a `status` subresource.
- A rule naming `namespaces` must be in a mutating config, name nothing else, use only `CREATE` and `UPDATE`, and the approved label list must not be empty.
- Other wildcard rules are accepted, but never match protected resources, Namespace objects or, for mutating, status subresources.

### Status

| Field | Meaning |
|---|---|
| `authorizedTeam` | Team value authorized at the last accepted write. Empty when no webhook has `scope: Team`. Preserved by the status endpoint |
| `coveredNamespaces` | Count of the union across webhooks |
| `lastCallTime` | Most recent call, updated at most once a minute |
| `lastError` | `webhook`, `category`, `httpStatus`, `message` (connection or TLS text only), `time` |

## Write-time authorization

Evaluated against the writer, on create and whenever `webhooks` changes. All must pass.

| Check | Verb and resource | Namespace |
|---|---|---|
| Each resource in `rules` (FR-014) | `get`; mutating also `create` and `update` | config's |
| `scope: Team` (FR-008) | `cover` on `webhookteams.admissionregistration.k8s.io/<team>` | cluster-scoped |
| Service in another namespace (FR-029) | `create` on `services/proxy`, named Service | Service's |
| Secret in the config's namespace (FR-039) | `get` on that Secret | config's |

Wildcards are checked as wildcards. `namespaces` rules are exempt from the first check.

## Team coverage

```text
            create or webhooks change, authorized for the current label
                                   │
                                   ▼
   ┌──────────── ACTIVE: authorizedTeam == namespace's current label
   │                               ▲
   │ namespace relabelled          │ label restored, or an update by a writer
   ▼                               │ who passes every check for the new team
INACTIVE: authorizedTeam != label ─┘
```

A webhook covers a request when all of these hold:

1. The request's namespace and the config's namespace are not excluded.
2. For `scope: Namespace`, the two namespaces are the same. For `scope: Team`, the config is ACTIVE and the request's namespace has the same non-empty team value.
3. The resource is not protected, is not cluster-scoped (other than an eligible Namespace object), and is not a deletion in a terminating namespace.
4. For mutation, the requester is not mutation-exempt.

## Pause

`not paused` → (valid annotation written) → `paused` → (time passes or annotation removed) → `not paused`. A paused config is still matched, so the skip can be audited.

## Shared credential

A Secret plus its owner's annotations: allowed namespaces, allowed destinations and an optional CA. Rules by location:

| Secret location | Consumer check | Destination check |
|---|---|---|
| Config's namespace | Writer could `get` it at write time | None for the configured target; declaration needed for a redirect to another host or port |
| Another namespace | Declaration, on every call | Declaration, on every call and redirect |

## Call outcome

Used for errors, status, audit and metrics.

| Category | Cause |
|---|---|
| `Rejected` | Webhook denied the request |
| `Timeout` | `timeoutSeconds` or the 30-second total reached |
| `ConnectionFailed` / `TLSFailed` | Network or certificate error |
| `HTTPError` | Non-2xx status |
| `InvalidResponse` | Malformed review, oversized body or undecodable patch |
| `RedirectRejected` | More than 3 redirects, not HTTPS, or not 307/308 |
| `DestinationNotAllowed` | Address blocked or unverifiable |
| `CredentialUnavailable` | Secret missing, unusable, not shared, or destination not approved |
| `PatchNotAllowed` | A mutation limit was violated |
| `Overloaded` | Per-team concurrency limit reached |

Everything except `Rejected` follows `failurePolicy`. On Namespace objects, no category blocks the request.
