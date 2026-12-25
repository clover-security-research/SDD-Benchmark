# Data Model: Image Signature & Attestation Verification Policy

**Feature**: `001-image-verification-policy` | **Date**: 2026-12-24

Persistent entities are Kubernetes API objects in `policy.k8s.io/v1alpha1`. Everything else is in-memory state inside one `kube-apiserver` process. Field-level schemas are in [contracts/api-resources.md](./contracts/api-resources.md); this document covers entities, relationships, validation rules and lifecycles. Decisions referenced as `R<n>` are in [research.md](./research.md).

## Entity overview

```text
ImageVerificationPolicy (cluster) ◄── policyName ── ClusterImageVerificationPolicyBinding (cluster, operator)
        │   ▲                                                  │ paramRef
        │   └────────── policyName ── ImageVerificationPolicyBinding (namespaced, tenant)
        │                                                      │ paramRef (own namespace only)
        │ trust.keyless.trustRootRef                           ▼
        ▼                                           TrustBundle (namespaced) | ConfigMap (namespaced)
ClusterImageTrustBundle (cluster) ◄───────────────── paramRef from cluster bindings only
        │ trustRoot
        ▼
   Trust root  ◄── --image-verification-default-trust-root / plugin configuration / built-in sigstore-public
```

## Persistent entities

### ImageVerificationPolicy (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.matchImages` | list of pattern strings | Required, 1–64 items. Each parses as a repository pattern (R9); anchored whole-string match; `*` within a segment, `**` across segments. |
| `spec.trust` | union | Exactly one of `keys`, `keyless`. |
| `spec.trust.keys.publicKeys` | list of PEM strings | 0–32. Each must parse to ECDSA P-256/384/521, Ed25519 or RSA ≥ 2048. May be empty only if `spec.paramKind` is set. |
| `spec.trust.keyless.identities` | list of `{issuer, subject}` | 1–32 unless `allowParamIdentities` is true and `paramKind` is set. `issuer` non-empty absolute `https` URL, matched exactly. `subject` non-empty, must contain at least one non-wildcard character; anchored, case-sensitive, `*` matches any run of characters only where written. |
| `spec.trust.keyless.trustRootRef` | optional name | Name of a `ClusterImageTrustBundle` that has a `trustRoot`. Empty → default trust root. |
| `spec.trust.keyless.allowParamIdentities` | bool, default false | Requires `spec.paramKind`. |
| `spec.attestations` | list of `{name, predicateType, expression, message?}` | 0–16. `name` unique DNS label. `predicateType` non-empty URI. `expression` compiles to CEL `bool` against `predicate`, `statement`, `image`. |
| `spec.validationActions` | set of `Enforce` \| `Warn` \| `Audit` | Required, non-empty, no duplicates. (`Enforce` with `Warn` is allowed; a failing image is denied and warned.) |
| `spec.failurePolicy` | `Fail` \| `Ignore` | Defaulted to `Fail`. |
| `spec.matchConstraints` | `{namespaceSelector?, objectSelector?}` | Standard label selectors; empty selects everything. Resource is fixed to Pods. |
| `spec.paramKind` | optional `{apiVersion, kind}` | One of `policy.k8s.io/v1alpha1 TrustBundle`, `v1 ConfigMap`, `policy.k8s.io/v1alpha1 ClusterImageTrustBundle`. |

No status in Alpha. Identity for caching: `UID` + `metadata.generation`.

### ImageVerificationPolicyBinding (namespace-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.policyName` | string | Required; valid object name. Immutable. |
| `spec.matchResources` | `{objectSelector?}` | Selects Pods **within the binding's namespace only**. There is no namespace selector on this kind. |
| `spec.paramRef` | optional `{name, namespace?, parameterNotFoundAction?}` | `name` required when `paramRef` is set. `namespace` must be empty or equal `metadata.namespace` (write-time rejection). `parameterNotFoundAction`: `Deny` (default) \| `Skip`. Admission-time: allowed only if the policy's `paramKind` is namespaced. |

Carries no actions, failure policy, patterns or trust material (FR-006).

### ClusterImageVerificationPolicyBinding (cluster-scoped, operator)

| Field | Type | Rules |
|---|---|---|
| `spec.policyName` | string | Required; immutable. |
| `spec.matchResources` | `{namespaceSelector?, objectSelector?}` | Empty selects all non-exempt namespaces. |
| `spec.paramRef` | optional `{name, namespace?, parameterNotFoundAction?}` | For a cluster-scoped `paramKind`, `namespace` must be empty. For a namespaced `paramKind`, empty `namespace` means the Pod's namespace. `parameterNotFoundAction` defaults to `Deny`. |

### TrustBundle (namespace-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys` | list of PEM strings | 0–32, same key rules as the policy. |
| `spec.identities` | list of `{issuer, subject}` | 0–32, same rules as the policy. Honoured only if the policy sets `allowParamIdentities`. |

At least one of the two lists must be non-empty. There are no endpoint or certificate fields on this kind (R4).

### ClusterImageTrustBundle (cluster-scoped)

| Field | Type | Rules |
|---|---|---|
| `spec.publicKeys`, `spec.identities` | as `TrustBundle` | Same rules. |
| `spec.trustRoot` | optional object | See below. |
| `spec.trustRoot.certificateAuthorities` | list of `{certificates (PEM chain), url?}` | ≥ 1 when `trustRoot` set. Each PEM block parses as a CA certificate. `url` is an `https` URL without userinfo. |
| `spec.trustRoot.transparencyLogs` | list of `{publicKey (PEM), url?}` | ≥ 1 when `trustRoot` set. |
| `spec.trustRoot.metadataMirrorURL` | optional `https` URL | Stored and validated; not contacted in Alpha (R8). |

At least one of `publicKeys`, `identities`, `trustRoot` must be set.

### Parameter object

Not a new kind: a `TrustBundle`, a `ClusterImageTrustBundle`, or a `v1 ConfigMap` in the strict format of R5 (`data.publicKeys`, `data.identities`, nothing else). Yields *trust material* = `{keys, identities}`. Identity for caching: kind + `UID` + `resourceVersion`.

### Namespace exemption

Annotation `image-verification.k8s.io/skip: "true"` on a `v1 Namespace`. Any other value is "not exempt". Changing the value in any direction requires verb `exempt` on `imageverificationexemptions.policy.k8s.io` named after the namespace (R15).

## In-memory entities

### Policy snapshot

Immutable value rebuilt whenever a policy, binding or trust bundle informer event arrives; a request takes one pointer at the start and uses it throughout.

- compiled policies: parsed patterns, parsed keys, compiled identity matchers, compiled CEL programs, selectors;
- bindings indexed by namespace (namespaced) and as a list (cluster);
- trust bundles by name / namespace+name, with parse errors retained (a bundle that fails to parse is "malformed", not absent).

### Trust root (resolved)

`{name, source (builtin | config | ClusterImageTrustBundle), CA pool, transparency-log keys, endpoint URLs, contentHash}`. `contentHash` goes into the cache key.

### Image under evaluation

`{original string, canonical reference, registry host, repository, tag?, digest?, containers[] (names, for messages)}`. De-duplicated per request by canonical reference.

### Evaluation unit

One `(policy, binding, resolved parameters, resolved trust root, image)`. Each unit yields exactly one verification decision; units are independent (FR-007).

### Verification decision

| Field | Values |
|---|---|
| `result` | `pass` \| `fail` \| `unavailable` |
| `reason` | stable code, e.g. `Verified`, `NoSignature`, `UntrustedSignature`, `DigestMismatch`, `DigestRequired`, `InvalidReference`, `NoTransparencyEvidence`, `IdentityMismatch`, `AttestationMissing`, `AttestationRejected`, `ExpressionError`, `ParamNotFound`, `ParamInvalid`, `NoTrustMaterial`, `BindingInvalid`, `AccessDenied`, `DestinationRefused`, `LimitExceeded`, `MalformedMaterial`, `RegistryUnavailable`, `Timeout` |
| `message` | human-readable, sanitised (FR-030) |
| `digest` | verified digest (resolved digest for tags under Warn/Audit) |
| `cacheable` | true only for `pass` and definitive `fail` |

### Request outcome (per evaluation unit, after applying the policy)

```text
decision.result   failurePolicy   →  outcome
pass              any                allow
fail              any                violation
unavailable       Fail               violation (reason says "could not be completed")
unavailable       Ignore             fail-open  (admit + warning + annotation + failopen metric; never cached)

violation + Enforce in validationActions → request denied
violation + Warn                         → client warning
violation + Audit (or any action)        → recorded in the audit annotation as result "deny", enforced true/false
```

A Pod is admitted iff no evaluation unit ends in an enforced violation. Namespace exemption short-circuits before any unit is built and is recorded as `exempted`.

### Verification-result cache entry

Key (R11): `sha256(repository | digest | policyUID/gen | bindingKind/UID/gen | paramKind/UID/RV | trustRootHash | credentialScope)`. Value: the decision. Lifetime: `--image-verification-cache-ttl`. Bounded LRU. Never holds `unavailable`.

## Lifecycles

**Policy rollout**: created with `[Warn, Audit]` → observed → edited to `[Enforce]`. The edit bumps `generation`, so no earlier cache entry matches.

**Binding**: created (write-time checks; warning if the policy is absent) → active as soon as the informer delivers it → deleted. An operator binding is unaffected by any namespaced binding's existence.

**Parameter rotation**: param object edited → new `resourceVersion` → cache miss on next request → only the new keys count.

**Evaluation of one Pod request**:

```text
gate off ─► return
not Pod create/update (or not "" / ephemeralcontainers) ─► return
images to check = new images not present in old object; none ─► return
namespace exempt ─► annotate "exempted", count, return
snapshot := current; bindings := cluster bindings matching ns+pod  ∪  namespaced bindings in pod.ns matching pod
none, or no image matches any bound policy ─► return           (no I/O has happened yet)
for each evaluation unit: resolve params → cache lookup → (miss) credentials → fetch → verify → attest → cache store
aggregate → annotation, warnings, metrics → admit or deny
```

**Readiness**: until all informers have synced, Pod create/update requests that reach the plugin with the gate on are rejected with a retryable error rather than admitted unchecked.
