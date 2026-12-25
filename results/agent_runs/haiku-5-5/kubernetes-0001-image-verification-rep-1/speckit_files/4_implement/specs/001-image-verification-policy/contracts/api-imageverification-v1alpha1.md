# Contract: `imageverification.k8s.io/v1alpha1` API

**Feature**: `001-image-verification-policy` | **Gate**: `ImageVerificationPolicy` (Alpha, v1.38, default off)

This is the external interface operators and namespace owners use. The Go types, OpenAPI schema, and protobuf are generated from `staging/src/k8s.io/api/imageverification/v1alpha1/` by `make update`. This document states the observable contract. It does not restate the implementation.

## Serving

- Served only when the `ImageVerificationPolicy` gate is enabled on kube-apiserver. With the gate off, requests to `/apis/imageverification.k8s.io/...` return `404` (FR-039).
- Resources:

| Resource | Scope | Verbs | Who writes |
|---|---|---|---|
| `imageverificationpolicies` | cluster | get, list, watch, create, update, patch, delete | Cluster admins only (FR-003) |
| `clusterimagetrustbundles` | cluster | get, list, watch, create, update, patch, delete | Cluster admins only (FR-014) |
| `imageverificationbindings` | namespaced | get, list, watch, create, update, patch, delete | Namespace owners with write access in that namespace (FR-003) |
| `imagetrustbundles` | namespaced | get, list, watch, create, update, patch, delete | Namespace owners, keys only (FR-014) |

## Validation contract

Each of the following is rejected at create or update with a message that names the field.

| Rule | Field | Requirement |
|---|---|---|
| Malformed image pattern | `spec.matchImages[]` | Must parse as an image reference pattern (FR-007). |
| Expression does not compile | `spec.attestations[].expressions[]`, `spec.matchConstraints` | Must compile with the VAP CEL environment (FR-007, FR-018). |
| Empty actions | `spec.validationActions` | At least one of `Enforce`, `Warn`, `Audit` (FR-028). |
| Unknown failure policy | `spec.failurePolicy` | `Fail` or `Ignore` (FR-020). |
| No trust source | `spec.trust` | At least one of `keys` or `keyless` (FR-007). |
| Namespace trust root | `ImageTrustBundle.spec.trustRoot` | Not allowed on namespaced bundles (FR-014). |
| Namespaced trust root reference | `spec.trust.keyless.trustRootRef` | Must reference a `ClusterImageTrustBundle` (FR-014). |
| Binding overrides policy fields | `ImageVerificationBinding` | No fields for image patterns, attestations, actions, or failure policy exist (FR-004). |

## Behavior contract (summary)

- A binding that names a missing or inactive policy has no effect (spec Edge Cases).
- A binding `paramRef` that names a missing object follows `paramNotFoundAction`: `Deny` rejects matching Pods, `Allow` runs the policy without that parameter.
- A namespace-supplied key is used only when the policy sets `trust.allowNamespaceKeys: true`. Otherwise it is ignored and recorded in the audit annotation.
- Deleting a policy or binding does not re-verify or evict running Pods (spec Assumptions).

## Namespace skip

- The annotation `image-verification.k8s.io/skip: "true"` on a `Namespace` object puts that namespace out of scope for all policies (FR-030).
- The same annotation on a Pod has no effect (FR-031).

## Stability

Alpha. Field names, defaults, and validation messages may change between Alpha releases. Breaking changes are documented in the release notes and in the KEP.
