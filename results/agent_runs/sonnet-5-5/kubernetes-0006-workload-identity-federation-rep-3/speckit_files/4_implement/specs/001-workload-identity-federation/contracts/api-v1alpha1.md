# Contract: `authentication.k8s.io/v1alpha1` WorkloadIdentityFederation

Served only when feature gate `WorkloadIdentityFederation` is on. Types are defined in
`staging/src/k8s.io/api/authentication/v1alpha1/types.go`; Go shape below is the contract for review
(fields, tags and doc comments, not full code).

```go
type WorkloadIdentityFederation struct {
    metav1.TypeMeta; metav1.ObjectMeta
    Spec   WorkloadIdentityFederationSpec   `json:"spec"`
    Status WorkloadIdentityFederationStatus `json:"status,omitempty"`
}
type WorkloadIdentityFederationSpec struct {
    Issuer               FederationIssuer             `json:"issuer"`
    Audiences            []string                     `json:"audiences,omitempty"`
    Subjects             []string                     `json:"subjects,omitempty"`
    ServiceAccountRef    ServiceAccountReference      `json:"serviceAccountRef"`
    ClaimMappings        *FederationClaimMappings     `json:"claimMappings,omitempty"`
    ClaimValidationRules []FederationClaimValidationRule `json:"claimValidationRules,omitempty"`
}
type FederationIssuer struct { URL, DiscoveryURL, CertificateAuthority string }
type ServiceAccountReference struct { Name string; Namespace string /* optional */ }
type FederationClaimMappings struct { Groups PrefixedClaimOrExpression; Extra []ExtraMapping }
type WorkloadIdentityFederationStatus struct {
    Conditions        []metav1.Condition  // IssuerReady, ServiceAccountFound
    RecentSubjects    []SubjectSeen        // max 20
    FederationCreator *FederationCreator   // system-set, read-only to clients
}
```

## Endpoints

| Verb | Path | Notes |
|---|---|---|
| create/get/list/watch/update/patch/delete/deletecollection | `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations[/{name}]` | |
| get/update/patch | `.../{name}/status` | status strategy preserves spec and `federationCreator`; used by the in-apiserver status writer |

## Semantics

- **Create/Update errors**: `Invalid` (422) with field paths for validation failures (CEL compile errors
  verbatim); `Forbidden` (403) for missing consent, message form:
  `user "X" must be allowed to "federate" serviceaccounts/<name> in namespace "<ns>"; ask an admin of "<ns>" to create a RoleBinding granting it`;
  `Forbidden` for the per-namespace cap: `namespace "<ns>" already has <N> workloadidentityfederations (limit <N>)`.
- **Warnings**: empty `subjects` ⇒ `spec.subjects is empty: any subject from this issuer is accepted`.
- **Defaulting**: `serviceAccountRef.namespace` ← object namespace.
- **Immutability**: `status.federationCreator` ignored from clients on every verb.
- **Printer columns**: `ISSUER`, `SERVICEACCOUNT`, `READY` (IssuerReady), `AGE`.
- **RBAC** (bootstrap): `admin`: create/update/patch/delete + read verbs; `edit`, `view`: get/list/watch;
  `admin` additionally gets `federate` on core `serviceaccounts`; all gated (FR-026, R7).

## Authentication surface

- Identity produced: see `data-model.md` "Resulting user".
- `TokenReview` and `SelfSubjectReview` return the same identity; `status.user.extra` includes
  `authentication.k8s.io/federation`.
- The SA token authenticator never accepts tokens from federated issuers (R4).

## Compatibility

Alpha: may change incompatibly. Gate off: resource not served; stored objects retained, ignored.
