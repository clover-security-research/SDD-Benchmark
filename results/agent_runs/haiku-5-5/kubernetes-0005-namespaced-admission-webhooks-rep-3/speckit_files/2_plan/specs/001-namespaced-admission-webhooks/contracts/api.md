# Contract: API Surface

**Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This is the user-facing contract for the alpha API: the kinds, the write validation a client receives, the RBAC roles, and the feature gate.

## Group, version, kinds

- Group/version: `admissionregistration.k8s.io/v1alpha1` (FR-001).
- Kinds: `NamespacedValidatingWebhookConfiguration` (short name `nvwc`), `NamespacedMutatingWebhookConfiguration` (short name `nmwc`).
- Resources: `namespacedvalidatingwebhookconfigurations`, `namespacedmutatingwebhookconfigurations`, each with a `status` subresource.
- Scope: namespaced.
- Served only when the `NamespacedAdmissionWebhooks` gate is on. With the gate off, the resources are not served (FR-032 keeps stored objects, which become readable again when the gate is re-enabled).

## Example

The kinds are top-level (`webhooks`, no `spec`), matching the cluster-level `ValidatingWebhookConfiguration`.

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedValidatingWebhookConfiguration
metadata:
  name: payments-guardrails
  namespace: payments-prod
webhooks:
- name: pods
  scope: Team
  clientConfig:
    url: https://policy.vendor.example/v1/admit
  credentialRef:
    name: vendor-policy-token
    namespace: platform-policy   # allowed only if that Secret is shared with payments-prod
    key: token
  rules:
  - apiGroups: [""]
    apiVersions: ["v1"]
    operations: ["CREATE", "UPDATE"]
    resources: ["pods"]
  failurePolicy: Fail
  timeoutSeconds: 10
  sideEffects: None
  admissionReviewVersions: ["v1"]
```

## Write validation (FR-003, FR-004, FR-021, FR-014)

Each rejection names the field and the reason. Messages below are the contract; the exact wording may be adjusted in review, but the field path and the reason must be present.

| Condition | Rejected with |
|---|---|
| Unknown field | Decoder error naming the field (existing behaviour) |
| `scope` not `Namespace` or `Team` | `webhooks[i].scope: unsupported scope "X": must be Namespace or Team` |
| Both `url` and `service`, or neither | `webhooks[i].clientConfig: exactly one of url or service is required` |
| `url` not HTTPS | `webhooks[i].clientConfig.url: must use https` |
| `timeoutSeconds` outside 1 to 30 | `webhooks[i].timeoutSeconds: must be between 1 and 30, got N` |
| More than 10 webhooks | `webhooks: at most 10 webhooks per configuration, got N` |
| More than 10 configurations in the namespace | `namespace NS: at most 10 namespaced configurations, current count N` |
| Credential Secret missing, or not shared with the namespace | `webhooks[i].credentialRef: Secret NS/NAME is not available to this namespace (missing, or not shared with it)` |
| Credential key missing in an accessible Secret | `webhooks[i].credentialRef.key: key "K" not found in Secret NS/NAME` |
| Pause annotation not RFC 3339 | `metadata.annotations[admissionregistration.k8s.io/paused-until]: not a valid RFC 3339 time: <parse error>` |
| Pause in the past | `...paused-until: must be in the future` |
| Pause more than 30 minutes ahead | `...paused-until: must be no more than 30 minutes ahead (until HH:MM:SSZ)` |

A `namespaceSelector` (or any coverage selector by labels) is an unknown field and is rejected (FR-001).

## Status (FR-034, FR-038)

```yaml
status:
  coveredNamespaces: 40
  lastCallTime: "2026-12-24T10:00:00Z"
  lastError: 'payments-prod/payments-guardrails/pods: HTTP 401: token expired'
```

Status never contains namespace names, credential values, or patch content.

## RBAC (FR-027, FR-028)

| Role | Verbs on both kinds (and `status`) |
|---|---|
| `admin` | create, get, list, watch, update, patch, delete |
| `view` | get, list, watch |
| `edit` | unchanged (no access, per spec assumption) |
| `cluster-admin` | all, through the existing wildcard |

No new cluster-level permission is required by team admins (FR-027). Namespace labels (team membership) are changed only by a principal with cluster-level update on `namespaces` (spec, Assumptions).

## Feature gate

- Name: `NamespacedAdmissionWebhooks`.
- Stage: alpha, version 1.38, default `false`.
- Gate off: the kinds are not served, the two plugins do nothing, and no namespaced webhook calls are made (FR-032).
- Gate on without any configuration: no behaviour change for requests (SC-002, SC-003).
