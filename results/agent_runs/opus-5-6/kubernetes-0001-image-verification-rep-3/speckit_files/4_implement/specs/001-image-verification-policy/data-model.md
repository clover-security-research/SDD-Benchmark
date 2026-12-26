# Phase 1 Data Model

Go types live in `staging/src/k8s.io/api/imageverification/v1alpha1`; group `policy.k8s.io`. Examples and wire format: [contracts/api.md](./contracts/api.md). Every validation error names its field path (FR-011). Simple rules use declarative `+k8s:` tags; cross-field and semantic rules are hand-written in `pkg/apis/imageverification/validation`.

## Persisted objects

None has a `status` in Alpha: no controller exists to maintain one. `metadata.generation` is incremented on spec changes.

### ImageVerificationPolicy (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.images` | []string | Required, 1–64, unique. Grammar in the API contract. Warn on a pattern ending in a single `/*` |
| `spec.trust` | union | Exactly one of `keys`, `keyless` |
| `spec.trust.keys.publicKeys` | []string | ≤16 entries, one PEM `PUBLIC KEY` each: ECDSA P-256/384/521, RSA ≥2048, Ed25519 |
| `spec.trust.keys.clusterTrustBundleName` | string | Name of a `ClusterImageTrustBundle` with `publicKeys` |
| `spec.trust.keys.delegation` | `None` \| `Namespace` | Default `None`. `Namespace` excludes the two fields above; `None` requires exactly one of them |
| `spec.trust.keyless.identities` | []{`issuer`,`subject`} | Required, 1–32. `issuer` exact https URL. `subject` per FR-021 |
| `spec.trust.keyless.trustRootName` | string | Optional. Empty means the operator default |
| `spec.attestations` | []{`predicateType`,`expression`} | ≤16, unique `predicateType`. `expression` required, ≤4096 characters, compiles to bool. The cosign sign predicate is rejected |
| `spec.validationActions` | set of `Enforce`,`Warn`,`Audit` | Required, non-empty. `Enforce`+`Warn` rejected |
| `spec.failurePolicy` | `Fail` \| `Ignore` | Default `Ignore`. Warn when combined with `Enforce` |
| `spec.matchConstraints.namespaceSelector` | LabelSelector | Optional, default all |

### ImageVerificationPolicyBinding (namespaced)

| Field | Type | Rules |
|---|---|---|
| `spec.policyName` | string | Required, immutable. Warn if the policy does not exist |
| `spec.podSelector` | LabelSelector | Optional, default all Pods in this namespace |
| `spec.paramRef` | ParamRef | Optional. Warn if the policy does not delegate keys: the object is then visible to expressions only, its keys are not trusted |

### ClusterImageVerificationPolicyBinding (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.policyName` | string | Required, immutable |
| `spec.namespaces` | []string | Exactly one of this and `namespaceSelector`. ≤256 |
| `spec.namespaceSelector` | LabelSelector | `{}` means all. Warn that system namespaces are not included |
| `spec.paramRef` | ParamRef | Optional. `namespace` must be empty; resolved in each Pod's namespace |

**ParamRef**: `kind` (`ConfigMap` \| `ImageTrustBundle`, any other value including `Secret` rejected), `name` (required), `namespace` (empty, or equal to the binding's own).

### ImageTrustBundle (namespaced), ClusterImageTrustBundle (cluster-scoped)

Both use the same spec shape.

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys` | []string | As above. Required for `ImageTrustBundle` |
| `spec.trustRoot` | object | Forbidden in `ImageTrustBundle`. A cluster bundle has exactly one of `publicKeys`, `trustRoot` |
| `spec.trustRoot.certificateAuthorities` | []{`certificates`,`validFrom`,`validUntil`,`url`} | 1–16. PEM chain ending in a self-signed CA |
| `spec.trustRoot.transparencyLogs` | []{`publicKey`,`validFrom`,`validUntil`,`url`} | 1–16. Log ID is derived: SHA-256 of the DER key |

`url` is optional, https, no user info, query or fragment. `validFrom ≤ validUntil`. Validity windows are compared to the signing time.

### Existing objects used

- `Namespace`: labels for selectors; annotation `image-verification.k8s.io/skip`, honored only when exactly `"true"`.
- `ConfigMap`: PEM keys under `data["keys.pem"]`.
- `Secret` (docker config types), `ServiceAccount.imagePullSecrets`.

## In-memory objects

### ImageReference
`{asSubmitted, host, repository, tag, digest}`, normalized per [R9](./research.md#r9-image-reference-normalization). The digest governs when both are present.

### Evaluation
One in-scope image × one (policy, binding). A Pod's result is the conjunction of all its evaluations.

### Evidence
`{source, kind: Signature|Attestation, envelope, payload, certificate?, chain?, logEntry?}`. Untrusted until verification yields an `AcceptedSignature` or `AcceptedAttestation{predicateType, predicate}`. Expressions can only be handed the accepted types, enforced by the Go function signature.

### Verdict

| Key field | Why |
|---|---|
| repository, digest | Same digest elsewhere has its own evidence |
| policy UID, generation | Any policy edit |
| key bundle or trust root UID, generation (or none) | Rotation, recreation |
| resolved trust root name | Changed operator default |
| param kind, UID, resourceVersion (or none) | Key and parameter changes. Includes the namespace implicitly |
| namespace (failing verdicts only) | FR-029 |

Value: `{passed, reason, detail, usedAPIServerCredentials, expiry}`. `usedAPIServerCredentials` keeps messages restricted on cache hits (FR-039).

### Result states

```text
                 ┌─ Pass ───────────────────────────► admit                 (cached: ttl)
evaluate image ──┼─ Fail(reason) ─► Enforce: deny; Warn/Audit: admit+report (cached: ≤30s, if a completed verdict)
                 └─ Outage ─► failurePolicy Fail: as Fail
                              failurePolicy Ignore: admit + fail-open record  (never cached)
```

Reasons (closed set, also the audit vocabulary): `Verified`, `UnpinnedReference`, `InvalidReference`, `UnsupportedDigest`, `ImageNotFound`, `NoTrustedSignature`, `MissingAttestation`, `ExpressionFalse`, `ExpressionError`, `NoKeys`, `ParameterNotFound`, `TrustRootNotFound`, `UnsupportedEvidence`, `LimitExceeded`, `BudgetExceeded`, `RegistryAccessDenied`, `RegistryError`, `DestinationBlocked`, `RegistryUnavailable`, `Overloaded`, `InternalError`, `NamespaceExempt`.

Only `RegistryUnavailable` is an `Outage`. Cacheable failures: `ImageNotFound`, `NoTrustedSignature`, `MissingAttestation`, `ExpressionFalse`, `ExpressionError`, `NoKeys`, `UnsupportedEvidence`, `LimitExceeded` (evidence limits only).

### DecisionRecord
Serialized audit annotation; see [contracts/admission.md](./contracts/admission.md#audit-annotation).

## Relationships

```text
ClusterImageVerificationPolicyBinding ─┐                        ┌─► ClusterImageTrustBundle (keys | trustRoot)
                                       ├─► ImageVerificationPolicy
ImageVerificationPolicyBinding ────────┘
        └─ paramRef ─► ConfigMap | ImageTrustBundle (always the Pod's namespace)
```

References are by name and may dangle. A binding to a missing policy activates nothing and warns on creation. A missing trust bundle or parameter denies.
