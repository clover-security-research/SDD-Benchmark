# Contract: `policy.k8s.io/v1alpha1` image verification resources

Served only when feature gate `ImageVerificationPolicy=true` **and** `--runtime-config=policy.k8s.io/v1alpha1=true`.
Structure and semantics: [../data-model.md](../data-model.md). This file fixes the wire shape, defaults and the exact
validation error contract that tests assert on.

## Resources

| Kind | Resource (plural) | Scope | Short names | Verbs |
|------|-------------------|-------|-------------|-------|
| `ImageVerificationPolicy` | `imageverificationpolicies` | Cluster | `ivp` | standard CRUD, watch, list, patch, apply |
| `ClusterImageVerificationPolicyBinding` | `clusterimageverificationpolicybindings` | Cluster | `civpb` | same |
| `ImageVerificationPolicyBinding` | `imageverificationpolicybindings` | Namespaced | `ivpb` | same |
| `ClusterImageVerificationTrust` | `clusterimageverificationtrusts` | Cluster | `civt` | same |
| `ImageVerificationKeySet` | `imageverificationkeysets` | Namespaced | `ivks` | same |

No status subresource in Alpha. All support server-side apply (generated applyconfigurations).

## Go type sketch (external, `staging/src/k8s.io/api/policy/v1alpha1/types.go`)

Shape only — final names/tags follow API conventions and API review; generated code via `make update`.

```go
type ImageVerificationPolicySpec struct {
    MatchImages            []string                                       `json:"matchImages"`
    AllowRegistryWideScope *bool                                          `json:"allowRegistryWideScope,omitempty"`
    Trust                  ImageTrust                                     `json:"trust"`
    Attestations           []AttestationRequirement                       `json:"attestations,omitempty"`
    ValidationActions      []ImageValidationAction                        `json:"validationActions"` // Enforce|Warn|Audit
    FailurePolicy          *admissionregistrationv1.FailurePolicyType     `json:"failurePolicy,omitempty"` // default Fail
    MatchConstraints       *admissionregistrationv1.MatchResources        `json:"matchConstraints,omitempty"`
    ParamKind              *admissionregistrationv1.ParamKind             `json:"paramKind,omitempty"`
    AllowNamespaceKeys     *bool                                          `json:"allowNamespaceKeys,omitempty"`
}
type ImageTrust struct {
    Keys    *KeyTrust     `json:"keys,omitempty"`
    Keyless *KeylessTrust `json:"keyless,omitempty"`
}
type KeyTrust struct {
    PublicKeys      []PublicKey            `json:"publicKeys,omitempty"`
    TransparencyLog *TransparencyLogMode   `json:"transparencyLog,omitempty"` // Required|Skip, default Skip
    TrustRootRef    string                 `json:"trustRootRef,omitempty"`
}
type KeylessTrust struct {
    TrustRootRef string            `json:"trustRootRef,omitempty"` // default from admission config
    Identities   []KeylessIdentity `json:"identities"`
}
type KeylessIdentity struct { Issuer string `json:"issuer"`; SubjectPattern string `json:"subjectPattern"` }
type PublicKey       struct { Name string `json:"name"`; PEM string `json:"pem"` }
type AttestationRequirement struct {
    Name string `json:"name"`; PredicateType string `json:"predicateType"`; Condition string `json:"condition,omitempty"`
}

type ImageVerificationPolicyBindingSpec struct {           // used by both binding kinds
    PolicyName     string                                   `json:"policyName"`
    ParamRef       *admissionregistrationv1.ParamRef        `json:"paramRef,omitempty"`
    MatchResources *admissionregistrationv1.MatchResources  `json:"matchResources,omitempty"`
}

type ClusterImageVerificationTrustSpec struct {
    PublicKeys []PublicKey         `json:"publicKeys,omitempty"`
    Sigstore   *SigstoreTrustRoot  `json:"sigstore,omitempty"`
}
type SigstoreTrustRoot struct {
    TrustedRootJSON string     `json:"trustedRootJSON,omitempty"`
    TUF             *TUFSource `json:"tuf,omitempty"`
}
type TUFSource struct { Mirror string `json:"mirror"`; RootJSON string `json:"rootJSON"` }

type ImageVerificationKeySetSpec struct { PublicKeys []PublicKey `json:"publicKeys"` }
```

Reusing `admissionregistration/v1` `MatchResources`, `ParamKind`, `ParamRef`, `FailurePolicyType` keeps the generic
matcher and `CollectParams` usable unchanged.

## Defaults (`pkg/apis/policy/v1alpha1/defaults.go`)

| Field | Default |
|-------|---------|
| `failurePolicy` | `Fail` |
| `allowRegistryWideScope`, `allowNamespaceKeys` | `false` |
| `trust.keys.transparencyLog` | `Skip` |
| `matchConstraints` (nil) | `{resourceRules: [{apiGroups:[""], apiVersions:["v1"], resources:["pods"], operations:[CREATE,UPDATE]}, {… resources:["pods/ephemeralcontainers"], operations:[UPDATE]}], namespaceSelector:{}, objectSelector:{}, matchPolicy: Equivalent}` |
| `paramRef.parameterNotFoundAction` | `Deny` |

`keyless.trustRootRef` is **not** defaulted in storage; empty resolves at runtime to the admission-config
`defaultTrustRoot`, so operators can change the default without rewriting objects.

## Validation contract (`pkg/apis/policy/validation/imageverification.go`)

Errors are `field.ErrorList` with these paths and messages (tests assert substrings):

| Condition | Path | Type | Message substring |
|-----------|------|------|-------------------|
| `matchImages` empty | `spec.matchImages` | Required | `at least one image pattern is required` |
| wildcard host / bare `**` w/o ack | `spec.matchImages[i]` | Invalid | `matches every registry; set spec.allowRegistryWideScope=true to acknowledge` |
| `*` adjacent to non-`/` with `**` (e.g. `a**`) | `spec.matchImages[i]` | Invalid | `"**" must be a whole path segment` |
| both/neither of keys, keyless | `spec.trust` | Invalid | `exactly one of keys or keyless must be set` |
| keys empty and no paramKind | `spec.trust.keys.publicKeys` | Required | `no public keys: set publicKeys or spec.paramKind` |
| PEM unparseable / unsupported | `spec.trust.keys.publicKeys[i].pem` | Invalid | `not a PEM-encoded PUBLIC KEY` / `unsupported key type` |
| `transparencyLog: Required` without trustRootRef | `spec.trust.keys.trustRootRef` | Required | `required when transparencyLog is Required` |
| keyless identities empty | `spec.trust.keyless.identities` | Required | `at least one identity is required` |
| issuer empty / not https | `spec.trust.keyless.identities[i].issuer` | Required/Invalid | `must be an exact https URL` |
| subjectPattern empty / `**` / regex metachar | `…identities[i].subjectPattern` | Required/Invalid | `only "*" wildcards are supported and they do not cross "/", "@" or ":"` |
| CEL compile error | `spec.attestations[i].condition` | Invalid | `compilation failed: …` |
| CEL cost too high | `spec.attestations[i].condition` | Forbidden | `estimated cost exceeds budget` |
| condition not bool | `spec.attestations[i].condition` | Invalid | `must evaluate to bool` |
| Enforce+Warn | `spec.validationActions` | Invalid | `Enforce and Warn are mutually exclusive` |
| resourceRules other than pods / ephemeralcontainers | `spec.matchConstraints.resourceRules[i]` | NotSupported | `only pods (CREATE, UPDATE) and pods/ephemeralcontainers (UPDATE)` |
| paramKind not one of the two kinds | `spec.paramKind` | NotSupported | `ClusterImageVerificationTrust, ImageVerificationKeySet` |
| paramKind KeySet without allowNamespaceKeys | `spec.allowNamespaceKeys` | Invalid | `must be true when paramKind is ImageVerificationKeySet` |
| allowNamespaceKeys with keyless | `spec.allowNamespaceKeys` | Invalid | `only valid with spec.trust.keys` |
| binding resourceRules set | `spec.matchResources.resourceRules` | Forbidden | `bindings may only narrow by namespaceSelector and objectSelector` |
| namespaced binding cross-namespace param | `spec.paramRef.namespace` | Invalid | `namespaced bindings may only reference params in their own namespace` |
| namespaced binding namespaceSelector | `spec.matchResources.namespaceSelector` | Forbidden | `namespaced bindings apply only to their own namespace` |
| binding paramRef but policy has no paramKind (policy exists) | `spec.paramRef` | Invalid | `policy "<p>" does not declare spec.paramKind` |
| trust with neither keys nor sigstore | `spec` | Required | `set publicKeys or sigstore` |
| trust named `sigstore-public` | `metadata.name` | Invalid | `reserved for the built-in public Sigstore trust root` |
| non-https URL in trusted root / TUF mirror | `spec.sigstore…` | Invalid | `must use https` |

Update validation: same rules (ratcheting per `ValidationOptions` for fields unchanged from old object).

## Write-time authorization (bindings)

Creating/updating a binding with `paramRef` requires the requester to be authorized for `get` (named) or `list`
(selector) on the param resource in the resolved namespace — identical to
`pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`. Denied → `Forbidden` naming the verb,
resource and namespace.

## Default RBAC

- `admin` (aggregated): `imageverificationpolicybindings`, `imageverificationkeysets` — all verbs.
- `view`, `edit`: none. Cluster-scoped kinds: `cluster-admin` only.
