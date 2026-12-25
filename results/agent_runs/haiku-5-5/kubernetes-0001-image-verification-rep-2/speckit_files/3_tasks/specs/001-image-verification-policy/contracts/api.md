# Contract: imageverification.k8s.io/v1alpha1 API

**Feature**: `001-image-verification-policy` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

This contract covers what operators and the kube-apiserver rely on. It is not a copy of the Go types. The generated OpenAPI and `zz_generated` files are the source for the exact schema.

## Served resources

| Resource | Scope | Kind | Served when |
|---|---|---|---|
| `imageverificationpolicies` | Cluster | `ImageVerificationPolicy` | Gate `ImageVerificationPolicy` on |
| `imageverificationpolicybindings` | Namespaced | `ImageVerificationPolicyBinding` | Gate on |
| `trustbundles` | Cluster and namespaced | `TrustBundle` | Gate on |

With the gate off, none of these paths is registered (FR-041). Requests return `404`, as for any unknown resource.

## Feature gate

- Name: `ImageVerificationPolicy`
- Alpha, default `false`, in the first release where it appears (1.38 by the repo's current version; confirm in the KEP).
- Turning it on also enables the admission plugin `ImageVerificationPolicy`. The plugin is a no-op when the gate is off (defense in depth).

## Flags (kube-apiserver, read at start)

| Flag | Default | Requirement |
|---|---|---|
| `--image-verification-timeout` | `10s` | FR-026, FR-042 |
| `--image-verification-cache-ttl` | `5m` | FR-028, FR-042 |
| `--image-verification-default-trust-root` | `sigstore-public` | FR-013, FR-042 |

Flag names are proposals for the implementation PR and the KEP.

## Create-time validation errors

Errors use `field.Invalid` / `field.Required` and carry the field path and reason (FR-009). Examples:

| Input | Error (field: message) |
|---|---|
| `spec.validationActions: []` | `spec.validationActions: Required value: at least one of Enforce, Warn, Audit must be set` |
| `spec.validationActions: [Block]` | `spec.validationActions[0]: Unsupported value: "Block": supported values: "Enforce", "Warn", "Audit"` |
| `spec.trust.keyless.identities[0].subject: "*"` | `spec.trust.keyless.identities[0].subject: Invalid value: "*": a bare wildcard would match every identity` |
| `spec.attestations[0].expressions[0]` does not compile | `spec.attestations[0].expressions[0]: Invalid value: "<expr>": <CEL compile error>` |
| Binding `spec.paramRef.namespace: other-ns` (binding in `payments`) | `spec.paramRef.namespace: Forbidden: a binding can only reference params in its own namespace or at cluster scope` |
| Binding supplies keys, policy has `allowBindingKeys: false` | `spec.paramRef: Forbidden: policy "<name>" does not accept binding-supplied keys` |
| Namespace-scoped TrustBundle sets `spec.trustRoot` | `spec.trustRoot: Forbidden: trust root endpoints and certificates can only be set on a cluster-scoped TrustBundle` |
| Binding sets `failurePolicy` or `validationActions` | `spec: Forbidden: validation actions and failure policy can only be set on the policy` (FR-027) |

Errors name the offending field and the reason, and never echo credential material.

## Binding behavior that is not a validation error

- Binding referencing a missing or inactive policy: accepted. The create response carries a warning: `ImageVerificationPolicy "<name>" not found; this binding has no effect`.
- Binding with a missing param: applies `parameterNotFoundAction` (default `Deny`). The denial message names the binding and the param.

## Admission outcome contract (Pod create and update)

| Situation | Outcome |
|---|---|
| No active policy covers any image | Admitted, no verification step (FR-006) |
| Namespace has the skip annotation on the Namespace object | Admitted, skip recorded in audit (FR-038) |
| `Enforce`, all in-scope images allowed under every applicable policy | Admitted |
| `Enforce`, any in-scope image denied | Rejected, `403 Forbidden`-style admission error. Message names the policy and the image (User Story 1, scenario 1) |
| `Enforce`, indeterminate with `failurePolicy: Fail` | Rejected. Message states that verification could not complete and names the policy and image (FR-025) |
| `Enforce`, indeterminate with `failurePolicy: Ignore` | Admitted, fail-open audit record and metric (FR-025, FR-036) |
| `Warn` (with or without `Enforce`) and deny | Client warning with the decision content (FR-023, FR-035). Admitted unless `Enforce` is also set. |
| `Audit` only | Audit annotation only (FR-023) |

Multiple applicable policies combine with AND: any failing `Enforce` denial rejects the Pod (spec Assumptions, FR-005).

## Invariants

- The API never changes Pod fields. Only the audit annotation is added (FR-043).
- Bindings never exempt a Pod (FR-004).
- A namespace owner with only namespace-scoped write cannot create or edit a policy, cannot set trust root endpoints in a TrustBundle, and can create a binding only in their own namespace (SC-007, spec Assumptions).
- Control-plane namespaces, including `kube-system`, have no active bindings by default (FR-040). This is enforced by RBAC and by the absence of default bindings, not by a hard-coded exception.
