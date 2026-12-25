# Contract: admissionregistration.k8s.io/v1alpha1 image verification kinds

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: D2, D9

This is the external API contract for operators and namespace owners. Field-level rules are in data-model.md and are not repeated here.

## Availability

- Served only when feature gate `ImageVerificationPolicy` is enabled and `admissionregistration.k8s.io/v1alpha1` is enabled (`--runtime-config`).
- When the gate is off, the kinds are not installed and requests return `404 NotFound`.

## Kinds and scopes

| Kind | Scope | Written by | Resource name (plural) |
|---|---|---|---|
| `ImageVerificationPolicy` | Cluster | Cluster administrators | `imageverificationpolicies` |
| `ImageVerificationPolicyBinding` | Namespace | Namespace owners (own namespace), cluster administrators | `imageverificationpolicybindings` |
| `ImageTrustBundle` | Namespace | Namespace owners (own namespace) | `imagetrustbundles` |
| `ClusterImageTrustBundle` | Cluster | Cluster administrators | `clusterimagetrustbundles` |

Standard verbs (get, list, watch, create, update, patch, delete). Status subresource on the policy and binding kinds: `status`.

## Authorization contract (FR-023, SC-007)

- A subject with only namespace-scoped permissions in namespace T can create or change `ImageVerificationPolicyBinding` and `ImageTrustBundle` only in T.
- Any change to `ImageVerificationPolicy` or `ClusterImageTrustBundle` requires cluster-scoped permission.
- Any write outside a subject's own namespace is denied by the standard RBAC check before validation runs.

## Validation contract

Rejected at write time with HTTP `422 Invalid`. Each error names the field and the cause:

- Keys that do not parse as PEM public keys: `spec.publicKeys[i]: not a PEM public key`.
- Keyless identity with an empty subject pattern.
- A `spec.attestations[i].expression` that does not type-check: the CEL compile error with its position.
- `validationActions` empty.
- A binding whose `spec.trustBundleName` references a policy that has `namespaceTrust: Forbidden`: accepted, but `status.conditions` reports `NamespaceTrustRefused` and the reason. (This is status, not a write error, because the policy may change later.)

## Status contract (FR-033)

`status.conditions` on bindings always reports these types:

| Type | Meaning |
|---|---|
| `PolicyFound` | The named policy exists |
| `PolicyActive` | The policy applies to this namespace (`Cluster`, or a binding exists) |
| `ParameterFound` | The referenced `ImageTrustBundle` exists, when one is referenced |
| `NamespaceTrustAccepted` | Namespace-supplied trust is used, or refused with a reason |

Each condition has `reason` and `message`. A missing parameter under `parameterNotFound: Deny` produces `ParameterFound=False` with `reason: ParameterNotFound`.

## Compatibility

- Alpha. Fields and kinds may change without conversion. Breaking changes are announced in release notes.
- No conversion between versions is defined because there is only `v1alpha1`.
