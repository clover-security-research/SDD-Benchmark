# Data Model: Namespaced Admission Webhooks

Field-level contract: [contracts/api.md](./contracts/api.md). Decisions: [research.md](./research.md).

## Persisted

### NamespacedValidatingWebhookConfiguration / NamespacedMutatingWebhookConfiguration

Namespaced, `admissionregistration.k8s.io/v1alpha1`, stored in etcd.

| Field | Type | Set by | Rules |
|---|---|---|---|
| `metadata` | ObjectMeta | user | name is a DNS subdomain |
| `metadata.annotations["admission.k8s.io/paused-until"]` | RFC 3339 | user | when added or changed: well formed, at most 30 min ahead; past values accepted |
| `webhooks` | list, map key `name` | user | at most 10, unique names |
| `authorizedTeam` | string | system | user input overwritten; see transitions |
| `status` | below | system | `/status` only; cleared on create, preserved on main-resource update |

`generation` increases only when `webhooks` changes. `/status` updates preserve everything except `status`.

A namespace holds at most `maxConfigurationsPerNamespace` configs across both kinds, checked on create.

### Webhook entry

Fields of the `v1` `ValidatingWebhook` / `MutatingWebhook`, with the same defaults and validation, except:

| Field | Difference |
|---|---|
| `scope` | new; `Namespace` (default) or `Team` |
| `namespaceSelector` | always refused; message points to `scope` |
| `clientConfig.authSecretRef` | new; `namespace` (default: home), `name`, `key` (default `token`) |
| `clientConfig.service` | `default/kubernetes` refused |
| `clientConfig.url` | known-forbidden literal IPs and API server names refused at write; checked again at call |
| `admissionReviewVersions` | must include `v1` |

Cross-field: an `authSecretRef` in another namespace requires `url` and forbids `caBundle`.

### Status

| Field | Meaning |
|---|---|
| `observedGeneration` | generation the count refers to |
| `coveredNamespaces` | count of namespaces any webhook in the config covers |
| `lastCallTime` | most recent call by any API server |
| `lastError` | `time`, `webhook`, `category`, `httpStatus`; never remote text |

`category` values: `Timeout`, `BudgetExhausted`, `ConnectionFailed`, `TLSFailed`, `HTTPStatus`, `InvalidResponse`, `RedirectRefused`, `DestinationRefused`, `CredentialUnavailable`, `MatchConditionFailed`, `InvalidMutation`.

### Shared credential

An ordinary Secret with the `admission.k8s.io/webhook-credential-policy` annotation. See [contracts/access.md](./contracts/access.md).

## Derived at run time

- **Team**: namespaces whose `teamLabelKey` value is equal and non-empty. Membership only, never authority.
- **Coverage**: request namespace `N`, webhook `W` in home namespace `H`:

```text
N in excludedNamespaces                                    -> not covered
W.scope == Namespace                                       -> N == H
W.scope == Team  -> authorizedTeam != ""
                    and label(H) == authorizedTeam
                    and label(N) == authorizedTeam
```

- **Request state**: time used, audit sequence, attempt number. One per HTTP request.

## Transitions

### `authorizedTeam`

`P(x)` means the requester may `cover` `webhookteams/x`; `L` is the home namespace's current label.

| Write | Result |
|---|---|
| Create, or `webhooks` changed; `L` non-empty and `P(L)` | `L` |
| Create, or `webhooks` changed; otherwise, no `scope: Team` | `""` |
| Create, or `webhooks` changed; otherwise, has `scope: Team` | refused |
| Nothing changed; `L` non-empty and `P(L)` | `L` |
| Nothing changed; otherwise | unchanged |
| Metadata only, or `/status` | unchanged |

Relabelling the home namespace does not rewrite the field; coverage simply stops while they differ.

### Pause

`active -> paused` when the annotation is in the future; `paused -> active` when it passes or is removed. Evaluated per request against the API server's clock; no controller involved. At evaluation, a value more than 31 minutes ahead is ignored.

### Outcome of a matching webhook

| Condition, first match wins | Outcome | Blocks |
|---|---|---|
| Config paused | `Paused` | no |
| Mutating, and protected type or exempt requester | `MutationWithheld` | no |
| Denial, failure or invalid change on Namespace, ResourceQuota, LimitRange | `NotEnforced` | no |
| Webhook denies | `Denied` | yes |
| Call fails, `failurePolicy: Fail` | `FailedClosed` | yes |
| Call fails, `failurePolicy: Ignore` | `FailedOpen` | no |
| Otherwise | `Allowed` | no |

An undecodable or inapplicable patch is a call failure. A patch on DELETE is a call failure.

## Operator settings

`NamespacedAdmissionWebhookConfiguration`; see [contracts/operator-config.md](./contracts/operator-config.md).
