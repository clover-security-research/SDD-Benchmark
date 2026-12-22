# Alpha interface contracts

## Kubernetes API and CLI

- Group/version is `admissionregistration.k8s.io/v1alpha1`. Namespaced resources are `namespacedvalidatingwebhookconfigurations` (`nvwc`) and `namespacedmutatingwebhookconfigurations` (`nmwc`). Serve standard CRUD/list/watch and `/status` for each. Gate-off overrides explicit runtime enablement. Gate-on enables these resources by default, subject to explicit per-resource disablement.
- Webhooks use `scope: Namespace|Team` (default Namespace), and optional `clientConfig.authSecretRef` with namespace, name and key. Omitted Secret namespace means the configuration namespace. Exactly one of HTTPS URL or Service reference is required. Service references use existing defaults. Timeout defaults to 10 seconds, range 1–30, and failure policy defaults to Fail.
- Aggregate admin receives scoped read/write and aggregate view receives scoped read and status read. Status mutation is reserved for authorized status writers. Expose discovery aliases and typed describe with coverage count, last call time and last safe error.
- Support create from a manifest and a resource-specific create command for each alias. Resource-specific creation takes a manifest for the webhook list and uses standard namespace and dry-run handling.
- `kubectl admission pause -n <ns> <config> --for=15m` resolves the configuration by name and patches only the pause annotation. If both kinds have the same name, require `nvwc/<config>` or `nmwc/<config>`. Removing the annotation resumes calls. Independent rules still apply to workloads during the pause.

## Operator controls

The alpha gate is `NamespacedAdmissionWebhooks`, default false. Flags are `--namespaced-webhook-team-label=team`, `--namespaced-webhook-excluded-namespaces=kube-system,kube-public,kube-node-lease` and `--namespaced-webhook-max-per-namespace=10`. A gate-off interval retains configurations and shared count state. Namespace membership assignment uses the authorizer verb `assign` on `namespaces/team-membership`, with the namespace name as the resource name. Check nonempty initial assignments and changes including removal, using the original requester. Apply the check again before validation if a later platform mutator changes membership.

A versioned admission plugin configuration defines protected label keys and prefixes and points to a platform-managed grant file. Each rule identifies the authorized team or unlabeled namespace, an exact HTTPS URL or normalized Service namespace/name/port/path, and optionally one or more Secret namespace/name/key tuples. The server checks current policy when dispatching and on every redirect. Use an explicit TLS policy and the configured CA bundle or system roots, with destination-specific TLS identity. Do not forward Authorization between hops. Support HTTPS 307 and 308 with the original POST and reject other redirects as call failures. Fail closed on missing policy, missing or unauthorized Secret, unready authority or unauthorized destination.

## Review and observation

Send standard `admission.k8s.io/v1` reviews and verify response version and UID. Match ordinary namespaced resources and Namespace CREATE/UPDATE only. Eligible failures follow the entry policy. Report rejection and call errors with `<namespace>/<config>/<webhook>`, safe category, and HTTP status if available. Limit diagnostics to 1 KiB. Recognized rejection text comes from a fixed whitelist, with a generic reason for other values. Error bodies, review payloads and credential values are excluded from diagnostics.

Record one audit annotation per invocation with prefix `namespaced-webhook.admission.k8s.io/` and qualified-name-safe suffix derived from the identity and request-local invocation ordinal. Include full namespace/config/webhook identity and the ordinal in the structured value along with allow, failure and applied mutation outcomes, omitting patches. Keep the original audit requester. Repeated failures produce coalesced `WebhookCallFailed` or `WebhookTimeout` events on the configuration.

Expose metrics under `apiserver_admission_namespaced_webhook_`:

| Suffix | Type | Labels |
|---|---|---|
| `admission_duration_seconds` | Histogram | namespace, config, webhook, type, rejected |
| `rejection_count` | Counter | namespace, config, reason |
| `paused` | Gauge | namespace, config |

Use the configuration namespace for metric identity. Clear stale pause series on removal and track expiration without requiring an admission request.
