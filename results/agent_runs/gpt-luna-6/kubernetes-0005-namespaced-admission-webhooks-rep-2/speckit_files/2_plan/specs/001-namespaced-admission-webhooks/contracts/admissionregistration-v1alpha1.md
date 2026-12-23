# API Contract: Namespaced Admission Webhooks

## Resources

API group/version: `admissionregistration.k8s.io/v1alpha1`

| Kind | Plural | Scope |
|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | Namespaced |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | Namespaced |

Both resources support standard create, get, list, watch, update, patch, delete, and describe behavior through the Kubernetes API and kubectl. Status is exposed using the standard `/status` subresource. Namespace RBAC governs configuration operations and status reads. The resource count per namespace defaults to 10, configurable by the cluster operator; each configuration accepts at most 10 webhooks.

## Spec contract

- `scope: Namespace` limits coverage to the configuration namespace.
- `scope: Team` plus one `team` value covers authorized namespaces carrying the operator-configured team label (default key `team`). Coverage is dynamic. Default exclusions are `kube-system`, `kube-public`, and `kube-node-lease`; operators may add exclusions.
- The same scope applies to every webhook in a configuration. For a namespace-scoped configuration, `team` must be absent. For a team-scoped configuration, `team` is required.
- Each webhook includes a name, client configuration, resource/operation rules, optional object selector and match conditions, failure policy, timeout, side-effects declaration, and AdmissionReview versions. Mutating webhook entries also include standard reinvocation policy.
- `namespaceSelector` is rejected. Scope is expressed with the explicit `scope` and `team` fields.
- Client configuration contains exactly one HTTPS URL or service reference. Service references may name a service namespace different from the configuration namespace. Custom CA data is optional; absent custom data uses system roots. HTTPS follows at most three redirects and never downgrades to HTTP.
- An optional credential reference identifies a Secret namespace/name/key; namespace defaults to the configuration namespace. The configuring user requires `use` authorization on the referenced Secret. The value is sent as a bearer credential over HTTPS, excluded from every API response/status/event/error/audit record, and stripped on cross-authority redirects.
- `timeoutSeconds` is 1–30 and defaults to 10. `failurePolicy` is `Fail` or `Ignore` and defaults to `Fail`.
- AdmissionReview includes the standard request identity, object, old object when applicable, options, and dry-run state. Matching does not exclude automated identities.

## Pause contract

Annotation key: `admissionregistration.k8s.io/namespaced-webhook-pause-until`

The value must be RFC3339, in the future, and at most 30 minutes ahead. The server rejects malformed, past, and overlong values with a field-specific validation message. While a paused configuration covers the request, all namespaced webhook calls affecting that request are skipped. Cluster webhooks, admission policies, and Pod Security Admission continue normally. Calls resume after expiry without clearing the annotation.

Kubectl command:

```text
kubectl admission pause (namespacedvalidatingwebhookconfiguration|namespacedmutatingwebhookconfiguration) NAME --duration=5m -n NAMESPACE
```

The command validates a positive duration of at most 30 minutes, converts it to an RFC3339 expiry, and patches only the pause annotation. The apiserver remains authoritative for timestamp and feature-gate validation. Reapplying the command replaces the previous expiry.

## Failure and status contract

- A rejection identifies request namespace, configuration name, webhook name, and the webhook's reason.
- Reported HTTP failures include the status and no more than the first 1 KiB of response body. Connection and TLS failures include actionable error details.
- Status contains `coveredNamespaces`, `lastCallTime`, and the most recent sanitized failure. It never exposes credential values.
- Repeated failures/timeouts emit aggregated events.
- Audit annotations identify namespace, configuration, webhook, allow/reject, and mutation occurrence. Requester remains the audit user; mutation payloads are omitted.

## Feature gate contract

`NamespacedAdmissionWebhooks` is an alpha feature gate, disabled by default. When disabled, namespaced webhook resources are not evaluated and stored objects are retained for a later re-enable. API serving follows feature-gated resource registration.
