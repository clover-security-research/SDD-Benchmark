# Contract: admission behaviour

What the `NamespacedAdmissionWebhook` plugin does to a request. `<id>` means `<config namespace>/<config name>/<webhook name>`.

## Position in the chain

```text
mutating phase:    ... in-tree mutators → MutatingAdmissionPolicy → MutatingAdmissionWebhook → NamespacedAdmissionWebhook
validating phase:  ... PodSecurity ... → ValidatingAdmissionPolicy → AuthorizationConditionsEnforcer
                   → ValidatingAdmissionWebhook → NamespacedAdmissionWebhook → ResourceQuota
```

- Cluster-level plugins are unchanged and unaware of this plugin. If any of them rejects, this plugin's validating step does not run.
- A team mutation sets the reinvocation flag, so in-tree mutators, admission policies and cluster-level `IfNeeded` webhooks are reinvoked as for any later mutation. Team webhooks with `reinvocationPolicy: IfNeeded` are reinvoked at most once.
- All validating controls, cluster-level and team, see the object after all mutation.

## Which requests are considered

Evaluated in this order; the first match ends processing with "allow, no calls".

| # | Condition | Phases |
|---|---|---|
| 1 | Feature gate off, or v1alpha1 resources not served | both |
| 2 | Resource on the API server's excluded virtual-resource list (reviews etc.) | both |
| 3 | Kind is one of this feature's four kinds, or a cluster-level admission configuration kind | both |
| 4 | Cluster-scoped resource other than `namespaces` | both |
| 5 | `namespaces`: any subresource, DELETE or CONNECT | both |
| 6 | `namespaces`: validating phase | validating |
| 7 | `namespaces`: Namespace key allowlist is empty | mutating |
| 8 | Target namespace is on the excluded list | both |
| 9 | No hook covers the target namespace (index lookup) | both |
| 10 | Resource is `roles` or `rolebindings` in `rbac.authorization.k8s.io` | mutating |
| 11 | Requester is in `mutationExempt` users/groups | mutating |

Before step 9, if the plugin's informers have not synced the request is refused with `403 not yet ready to handle request`, as other admission plugins do; it is never treated as uncovered.

Target namespace is the request namespace; for a Namespace object it is the object's name, with coverage on CREATE taken from the object's own team label and on UPDATE from the stored one.

Then, per remaining hook: skip if its config is paused; match `rules` (with `matchPolicy`), `objectSelector`, `matchConditions` (no authorizer; evaluation error fails closed as for cluster-level webhooks).

## The call

- Body: `admission.k8s.io/v1` `AdmissionReview` built by the existing request builder: `uid`, `kind`, `resource`, `subResource`, `requestKind`, `requestResource`, `name`, `namespace`, `operation`, `userInfo`, `object`, `oldObject`, `dryRun`, `options`.
- Dry-run requests are sent only to webhooks declaring `sideEffects: None` or `NoneOnDryRun`; otherwise the request is rejected as for cluster-level webhooks.
- Headers: `Content-Type: application/json`; `Authorization: Bearer <value>` only if `authSecretRef` is set and only on requests to the configured scheme, host and port. No other credential, client certificate or impersonation header is ever sent.
- TLS: always verified. Trust is `caBundle` if set, else system roots; for a cross-namespace credential, the grant's `caBundle` or system roots. Server name is the URL host or `<service>.<namespace>.svc`.
- Destination: refused before any byte is sent if the address to be dialled is not permitted (see [operator-configuration.md](./operator-configuration.md)). Checked for every new connection and every redirect hop.
- Redirects: followed only for 307/308, at most 3, `https` only, permitted destination, same trust roots. Service-targeted calls never follow redirects.
- Timeouts: `timeoutSeconds` per call; 30 s per phase across all namespaced hooks (5 s for Namespace objects); hooks not started within the budget count as timed out.
- Concurrency: at most `maxInFlightCallsPerNamespace` simultaneous calls on behalf of one owning namespace; excess calls fail immediately as `overloaded`.

## Outcomes

| Outcome | `Fail` | `Ignore` | Namespace object |
|---|---|---|---|
| `allowed: true`, no patch | continue | continue | continue |
| `allowed: true`, patch (mutating) | apply, default, mark for reinvocation | same | apply only if the result differs solely by allowlisted label/annotation keys added or changed; otherwise discard the whole response |
| `allowed: false` | reject with webhook's status code (min 400) | reject | ignored |
| Call failure (non-2xx, malformed, TLS, connect, refused destination/redirect, credential unavailable, timeout, budget, overloaded) | reject, HTTP 500 | continue, counted as fail-open | ignored |

For Namespace objects no outcome of a team webhook fails or delays the request beyond the 5 s budget.

## Error text

Shown to the requester and, for call failures, stored as `status.lastError.message`.

| Case | Message |
|---|---|
| Denied with message | `<id>: <webhook message>` |
| Denied without message | `<id>: denied the request without explanation` |
| Non-2xx | `<id>: failed calling webhook: HTTP <code> from <configured URL>: "<excerpt>"` |
| Non-2xx after redirect | `<id>: failed calling webhook: HTTP <code> from redirect target <host>` (no body) |
| Connection / TLS | `<id>: failed calling webhook: <Go error text, e.g. dial tcp 10.0.3.7:443: connect: connection refused / tls: failed to verify certificate: ...>` |
| Timeout | `<id>: failed calling webhook: timed out after <n>s` |
| Budget | `<id>: failed calling webhook: not called, the <n>s budget for namespaced webhooks on this request was already spent` |
| Refused destination | `<id>: failed calling webhook: destination <host> resolves to <ip>, which is <loopback\|link-local\|unspecified\|an API server address\|in reserved range <cidr>> and not allowed` |
| Refused redirect | `<id>: failed calling webhook: redirect to <scheme>://<host> refused: <reason>` |
| Credential | `<id>: failed calling webhook: credential secret "<ns>/<name>" key "<key>" <not found\|is not usable as a bearer token\|is not granted to namespace "<ns>" for host "<host>">` |
| Malformed response | `<id>: failed calling webhook: invalid AdmissionReview response: <reason>` |
| Overloaded | `<id>: failed calling webhook: too many calls in flight for namespace "<ns>" (limit <n>)` |

Excerpt rules: at most 1 KiB of the body from the configured endpoint; every occurrence of the bearer value removed before truncation; bytes that are not printable UTF-8 rendered as escapes; quoted. The same redaction is applied to all error text. Warnings returned by a webhook are passed to the requester prefixed with `<id>: `.

## Audit annotations

| Key | Level | Value |
|---|---|---|
| `namespacedwebhook.admission.k8s.io/round_<r>_index_<i>` | Metadata | JSON `{"type":"Mutating\|Validating","namespace":…,"configuration":…,"webhook":…,"allowed":bool,"mutated":bool,"failedOpen":bool,"annotations":{…}}`; `annotations` holds the webhook's own `auditAnnotations`, capped at 1 KiB |
| `patch.namespacedwebhook.admission.k8s.io/round_<r>_index_<i>` | Request | JSON `{"namespace":…,"configuration":…,"webhook":…,"patchType":"JSONPatch","patch":[…]}`; omitted when `auditPatches: false` |
| `paused.namespacedwebhook.admission.k8s.io/configurations` | Metadata | comma-separated `<type>:<namespace>/<name>` of paused configs whose rules matched this request |
| `namespacedwebhook.admission.k8s.io/pause-set` | Metadata | on writes that add or change the pause annotation: the new `paused-until` value |
| `namespacedwebhook.admission.k8s.io/namespace-response-discarded` | Metadata | `<id>: <reason>` |

The audit event's user is the requester; none of these alter it.

## Metrics (alpha)

| Name | Type | Labels |
|---|---|---|
| `apiserver_admission_namespaced_webhook_duration_seconds` | histogram | `type` (validating, mutating), `operation`, `rejected` |
| `apiserver_admission_namespaced_webhook_rejection_total` | counter | `type`, `reason` (`denied`, `call_error`, `timeout`, `destination_refused`, `credential_error`, `budget_exceeded`, `overloaded`, `internal_error`) |
| `apiserver_admission_namespaced_webhook_fail_open_total` | counter | `type` |
| `apiserver_admission_namespaced_webhook_paused_configurations` | gauge | `type` |
| `apiserver_admission_namespaced_webhook_namespace_response_discarded_total` | counter | — |
| `apiserver_admission_namespaced_webhook_ignored_configurations` | gauge | `type`, `reason` (cap and exclusion reasons) |

No label takes a value chosen by a tenant.

## Events

On the config object, component `namespaced-admission-webhook`, type Warning, at most one per config and reason per minute:

- `WebhookCallFailed`: `<webhook name>: <same text as the error, without the <id> prefix>`
- `WebhookTimeout`: `<webhook name>: timed out after <n>s`

## Guarantees that tests assert

1. With any namespaced configs and pauses present, the set and order of cluster-level webhook calls, and their request bodies in the validating phase given the same final object, are identical to a run without the feature.
2. A webhook server receives no request for a namespace outside its config's coverage.
3. A server at a refused destination receives no connection. A redirect target on another host receives no `Authorization` header.
4. The bearer value appears in no response, status, event, log line, metric or audit entry.
5. A Namespace CREATE/UPDATE/DELETE by platform automation succeeds with a team webhook that denies, hangs or returns a hostile patch, and the stored object differs from the submitted one at most by allowlisted keys.
