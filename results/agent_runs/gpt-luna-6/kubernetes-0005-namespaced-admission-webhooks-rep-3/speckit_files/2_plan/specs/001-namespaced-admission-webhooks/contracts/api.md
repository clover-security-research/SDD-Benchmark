# API Contract: Namespaced Admission Webhooks

## Discovery and resource paths

API group/version: `admissionregistration.k8s.io/v1alpha1`.

| Kind | Plural resource | Short name | Scope |
|---|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | `nvwc` | Namespaced |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | `nmwc` | Namespaced |

Each resource supports normal Kubernetes create, get, list, watch, update, patch, and delete operations at `/apis/admissionregistration.k8s.io/v1alpha1/namespaces/{namespace}/{plural}`. Status updates use `/{name}/status`. Standard Kubernetes content negotiation, resource versions, field management, and watch semantics apply.

## Object contract

Both kinds contain `metadata`, `spec`, and `status`. `spec.scope` is configuration-level and accepts `Namespace` or `Team`; it applies to all entries in `spec.webhooks`. Scope defaults to `Namespace`. The list may contain up to 10 standard validating or mutating webhook definitions. Each definition supports existing admissionregistration request rules, object selector and match conditions, service or HTTPS client configuration, timeout, and failure policy. Timeout defaults to 10 seconds and accepts 1–30 seconds; failure policy defaults to `Fail` and accepts `Fail` or `Ignore`. Mutating definitions retain reinvocation policy. Namespace selectors are rejected.

Webhook destinations are in-cluster services or HTTPS URLs. HTTPS uses the configured CA bundle, or system trust roots when no bundle is supplied. External HTTPS destinations may follow at most three redirects; plain HTTP URLs are rejected.

Each definition may set `credentialSecretRef: {namespace?, name, key}`. An omitted namespace means the configuration namespace. For a cross-namespace reference, the configuration namespace and Secret namespace must share the same non-empty value for the operator-configured team-label key. The secret value is injected as a bearer credential only when dispatching. It is never serialized in the API object, status, event, audit annotation, or error output. HTTPS redirects may not forward bearer credentials to a different origin.

`spec.pausedUntil` is an optional RFC 3339 timestamp. A value must be later than the current time and no more than 30 minutes ahead. During the interval, webhook calls for namespaces covered by that configuration are skipped. Expiry requires no API write.

The read-only status reports `coveredNamespaceCount`, aggregate `lastCallTime`, and sanitized `latestError`. It does not expose covered namespace names or credential values.

## Matching and ordering contract

- Namespace scope matches only the configuration namespace.
- Team scope matches namespaces with the same non-empty value for the operator-configured team label key. The default key is `team`.
- The operator-configured excluded namespace set is never covered. Defaults: `kube-system`, `kube-public`, `kube-node-lease`.
- For Namespace create/update requests, matching uses the request object's name and labels. For other requests it uses the request namespace and current namespace labels.
- Matching webhook calls apply to human and automated request identities. Webhook request bodies use the standard AdmissionReview context.
- Namespaced mutation follows cluster mutating admission policies and cluster mutating webhooks. Namespaced validation evaluates after cluster validating webhooks, validating admission policies, and pod security enforcement. Platform decisions cannot be changed or disabled by these resources, including for cluster-admin requests.
- Within matching configurations, configurations are evaluated by name, with namespace as a deterministic tie-breaker for identical names. A request covered by both namespace and team scope runs every matching, unpaused configuration.

## Limits and authorization

The feature is available only when the cluster operator enables the disabled-by-default `NamespacedAdmissionWebhook` feature gate. When disabled, objects remain stored and are not dispatched. The API server rejects creation beyond 10 configuration objects per namespace across both kinds and beyond 10 webhook entries in one configuration.

Normal namespaced RBAC applies: a namespace Role/RoleBinding can grant create, update, patch, delete, get, list, and watch on the corresponding resource. The API server's internal status updater is privileged. Secret resolution is performed by a server-side reader and does not require the configuration author to have Secret read permission.

## Error, status, and audit contract

Admission rejection details identify the request namespace, configuration, and webhook and include the webhook's reason. A failed call identifies the webhook and includes HTTP status plus at most the first 1 KiB of response body, or a sanitized connection/TLS error. Failure policy `Fail` rejects; `Ignore` allows and records the failure in status.

Status tracks covered count, last call time, and the latest sanitized error. Repeated failures produce a warning event associated with the configuration using rate-limited reporting. Each webhook call contributes an allow/reject and mutated/not-mutated outcome to the API audit record, retaining the authenticated requester identity and excluding mutation patch contents.

## Example configuration shape

The following is illustrative; service destination and webhook rule details use the existing admissionregistration schema.

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: team-guardrails
  namespace: payments
spec:
  scope: Team
  pausedUntil: null
  webhooks:
  - name: policy.payments.example.com
    clientConfig:
      service:
        namespace: policy-system
        name: policy
        path: /validate
    credentialSecretRef:
      name: policy-credentials
      key: token
```
