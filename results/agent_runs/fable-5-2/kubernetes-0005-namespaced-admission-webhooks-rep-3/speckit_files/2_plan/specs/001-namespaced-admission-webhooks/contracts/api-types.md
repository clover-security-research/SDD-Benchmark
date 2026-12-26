# Contract: API types

Group/version `admissionregistration.k8s.io/v1alpha1`. Served only when that version is enabled in `--runtime-config`; dispatched only when the `NamespacedAdmissionWebhooks` gate is on.

## Resources

| Kind | Resource | Short name | Scope | Subresources | Verbs |
|---|---|---|---|---|---|
| `NamespacedValidatingWebhookConfiguration` | `namespacedvalidatingwebhookconfigurations` | `nvwc` | Namespaced | `status` | create, delete, deletecollection, get, list, patch, update, watch |
| `NamespacedMutatingWebhookConfiguration` | `namespacedmutatingwebhookconfigurations` | `nmwc` | Namespaced | `status` | same |

Category: `api-extensions` (as the cluster-level kinds).

## Object shape

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: NamespacedMutatingWebhookConfiguration   # or NamespacedValidatingWebhookConfiguration
metadata:
  name: payments-defaults
  namespace: payments-prod
  annotations:
    admission.k8s.io/paused-until: "2026-12-26T03:15:00Z"   # optional
webhooks:
- name: sidecar.payments.example.com
  scope: Namespace                 # Namespace (default) | Team
  clientConfig:
    url: https://policy.vendor.example/admit      # exactly one of url | service
    # service: {namespace: payments-policy, name: policy, path: /admit, port: 443}
    caBundle: <base64 PEM>          # optional; system roots when omitted
    authSecretRef:                  # optional
      namespace: platform-policy    # default: metadata.namespace
      name: vendor-token
      key: token
  rules:
  - operations: ["CREATE", "UPDATE"]
    apiGroups: [""]
    apiVersions: ["v1"]
    resources: ["pods"]
  objectSelector: {}
  matchConditions: []
  failurePolicy: Fail              # Fail (default) | Ignore
  timeoutSeconds: 10               # 1..30, default 10
  sideEffects: None                # None | NoneOnDryRun
  admissionReviewVersions: ["v1"]  # must include v1
  reinvocationPolicy: Never        # mutating only; Never (default) | IfNeeded
status:                            # read-only for clients
  coveredNamespaces: 3
  lastCallTime: "2026-12-26T02:58:11Z"
  lastError: 'payments-prod/payments-defaults/sidecar.payments.example.com: failed calling webhook: HTTP 401: {"error":"token expired"}'
  lastWriter:
    username: system:serviceaccount:payments-ci:gitops
    groups: ["system:serviceaccounts", "system:serviceaccounts:payments-ci", "system:authenticated"]
```

## Write rejections

All are HTTP 422 (`Invalid`) unless noted. Messages name the field and, for permission failures, the missing permission.

| Condition | Status | Message contains |
|---|---|---|
| More than 10 webhooks | 422 | `must have at most 10 items` |
| Would exceed per-namespace config limit | 403 | `namespace "<ns>" already has <n> namespaced webhook configurations; limit is <n>` |
| `namespaceSelector` set | 422 | `namespaceSelector is not supported; coverage is set by scope` |
| Both or neither of `url` / `service` | 422 | `exactly one of url or service is required` |
| `url` not `https://` | 422 | `must use https` |
| `timeoutSeconds` outside 1–30 | 422 | `must be between 1 and 30 seconds` |
| `admissionReviewVersions` lacks `v1` | 422 | `must include v1` |
| Match condition uses `authorizer` | 422 | CEL compile error naming `authorizer` |
| `scope: Team` when Team scope is off | 403 | `Team scope is not enabled on this cluster` |
| `scope: Team`, writer cannot write configs in a covered namespace | 403 | `user "<u>" cannot <verb> <resource> in namespace "<ns>", which scope Team would cover` |
| `service.namespace` not writable by the writer | 403 | `user "<u>" cannot <verb> <resource> in namespace "<ns>" of the referenced service` |
| Same-namespace `authSecretRef`, writer cannot `get` the Secret | 403 | `user "<u>" cannot get secret "<ns>/<name>"` |
| Cross-namespace `authSecretRef` with `service` | 422 | `a secret in another namespace may only be used with url` |
| Cross-namespace `authSecretRef` not usable (absent, unpublished, wrong namespace or host, excluded source) | 403 | `secret "<ns>/<name>" is not published to namespace "<home>" for host "<host>"` (one text for every cause) |
| `paused-until` unparsable or more than 30 min ahead | 422 | `must be an RFC 3339 time no more than 30m after the server time (<now>)` |
| Status write by anyone but the API server | 403 | `status is written only by the API server` |

Checks run on create and on every update of the main resource, against the identity making that write.

## Call contract

- Request: `POST` of `admission.k8s.io/v1` `AdmissionReview`, same content as cluster-level webhooks receive.
- Headers: `Content-Type: application/json`; `Authorization: Bearer <secret value>` only when `authSecretRef` is set. No other credential, no client certificate.
- Response: `admission.k8s.io/v1` `AdmissionReview` with matching `uid`. `patchType: JSONPatch` for mutations. `warnings` are relayed to the requester. `auditAnnotations` are ignored.
- Redirects: at most 3, status 307 or 308 only, `https` only, to the original host or a subdomain of it.
- Refused destinations: any address that resolves to loopback, link-local, unspecified, or an operator-denied range, for the first hop and each redirect.
- Deadline: `timeoutSeconds` for the whole exchange.

## Coverage contract

A webhook entry is called for a request when all hold:

1. Gate on; home namespace and request namespace not excluded.
2. Request namespace is the home namespace, or the entry is `Team`, Team scope is enabled, and both namespaces carry the same non-empty team label value.
3. The config is not paused.
4. The request is namespaced, or (mutating only) is CREATE/UPDATE of a covered Namespace object itself.
5. The request is not on a webhook configuration or admission policy kind, nor on an authentication/authorization review resource.
6. `rules`, `objectSelector` and `matchConditions` match.

The requester's identity is never part of the decision.

Call order: home namespace, config name, entry position. Mutating entries are called one after another; validating entries concurrently with results evaluated in that order.
