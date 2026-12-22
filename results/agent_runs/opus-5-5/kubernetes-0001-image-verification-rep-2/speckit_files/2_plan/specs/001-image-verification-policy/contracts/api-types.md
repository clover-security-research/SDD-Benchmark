# Contract: API Types (`admissionregistration.k8s.io/v1alpha1`)

**Feature**: `001-image-verification-policy` | Entities and validation: [../data-model.md](../data-model.md)

Served only when feature gate `ImageVerificationPolicy=true` **and** `--runtime-config=admissionregistration.k8s.io/v1alpha1=true`.

| Kind | Resource (plural) | Scope | Short name | Verbs |
|---|---|---|---|---|
| `ImageVerificationPolicy` | `imageverificationpolicies` | Cluster | – | create, delete, deletecollection, get, list, patch, update, watch |
| `ImageVerificationPolicyBinding` | `imageverificationpolicybindings` | Cluster | – | same |
| `LocalImageVerificationPolicyBinding` | `localimageverificationpolicybindings` | Namespaced | – | same |
| `ClusterImageTrustBundle` | `clusterimagetrustbundles` | Cluster | – | same |
| `ImageTrustBundle` | `imagetrustbundles` | Namespaced | – | same |

Go types are added to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go` (with `+genclient`, `+k8s:prerelease-lifecycle-gen:introduced=1.37`, protobuf tags) and mirrored in `pkg/apis/admissionregistration/types.go`. All generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, applyconfigurations, clientsets, listers, informers, OpenAPI) come from `make update`.

RBAC: the namespaced kinds (`LocalImageVerificationPolicyBinding`, `ImageTrustBundle`) are added to the default `admin` and `edit` aggregated ClusterRoles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` (read-only for `view`), so namespace owners can self-serve (US3). Cluster-scoped kinds get no new default grants; `cluster-admin` already covers them. Bootstrap-policy test fixtures (`testdata/cluster-roles.yaml`) are regenerated.

## Go shape (v1alpha1, abridged — doc comments and tags elided)

```go
type ImageVerificationPolicy struct {
    metav1.TypeMeta
    metav1.ObjectMeta
    Spec   ImageVerificationPolicySpec
    Status ImageVerificationPolicyStatus
}

type ImageVerificationPolicySpec struct {
    ImagePatterns                []string                   // +listType=set, required
    Trust                        ImageTrust                 // required
    Attestations                 []RequiredAttestation      // +listType=map +listMapKey=predicateType
    Rules                        []ImageRule                // +listType=map +listMapKey=name
    ValidationActions            []ImageValidationAction    // +listType=set, required
    FailurePolicy                *FailurePolicyType         // reuse existing enum; default Fail
    MatchConstraints             *ImageMatchConstraints
    ExcludedNamespaces           []string                   // +listType=set
    TenantTrust                  *TenantTrustPolicy         // Forbid (default) | Allow
    HonorNamespaceSkipAnnotation *bool                      // default false
}

type ImageMatchConstraints struct {
    NamespaceSelector *metav1.LabelSelector
    ObjectSelector    *metav1.LabelSelector
}

type ImageTrust struct {
    Keys       []PublicKey     // +listType=map +listMapKey=name
    Keyless    *KeylessTrust
    FromBundle *BundleTrustMode // None (default) | Additional | Required
}

type KeylessTrust struct {
    Identities     []KeylessIdentity // +listType=atomic
    TrustedRootRef *LocalObjectName  // name of a ClusterImageTrustBundle
}

type KeylessIdentity struct {
    Issuer  string // exact match
    Subject string // anchored pattern, see research R7
}

type PublicKey struct {
    Name         string
    PublicKeyPEM string
}

type RequiredAttestation struct { PredicateType string }

type ImageRule struct {
    Name              string
    Expression        string
    Message           string
    MessageExpression string
}

type ImageValidationAction string // "Enforce" | "Warn" | "Audit"
type TenantTrustPolicy string     // "Forbid" | "Allow"
type BundleTrustMode string       // "None" | "Additional" | "Required"

type ImageVerificationPolicyBinding struct {
    metav1.TypeMeta
    metav1.ObjectMeta
    Spec ImageVerificationPolicyBindingSpec
}
type ImageVerificationPolicyBindingSpec struct {
    PolicyName     string
    MatchResources *ImageMatchConstraints
    TrustBundleRef *TrustBundleReference
}
type TrustBundleReference struct {
    Kind           string // "ClusterImageTrustBundle" | "ImageTrustBundle"
    Namespace      string // required iff Kind == ImageTrustBundle
    Name           string
    NotFoundAction *TrustBundleNotFoundAction // Deny (default) | Allow
}

type LocalImageVerificationPolicyBinding struct {
    metav1.TypeMeta
    metav1.ObjectMeta
    Spec LocalImageVerificationPolicyBindingSpec
}
type LocalImageVerificationPolicyBindingSpec struct {
    PolicyName     string
    MatchResources *LocalImageMatchResources // ObjectSelector only
    TrustBundleRef *LocalTrustBundleReference // Name + NotFoundAction; always same-namespace ImageTrustBundle
}

type ClusterImageTrustBundle struct { metav1.TypeMeta; metav1.ObjectMeta; Spec ImageTrustBundleSpec }
type ImageTrustBundle        struct { metav1.TypeMeta; metav1.ObjectMeta; Spec ImageTrustBundleSpec }
type ImageTrustBundleSpec struct {
    Keys        []PublicKey       // +listType=map +listMapKey=name
    Identities  []KeylessIdentity // +listType=atomic
    TrustedRoot *TrustedRootSource
}
type TrustedRootSource struct {
    Inline string // Sigstore TrustedRoot JSON
    URL    string // https only
}
```

## Validation error contract (FR-008)

Implemented in `pkg/apis/admissionregistration/validation/validation.go` (new `ValidateImageVerificationPolicy*`, `ValidateImageTrustBundle*` functions) using `field.ErrorList`. Representative messages (field path + reason are the contract; exact wording may be refined):

| Input | Error |
|---|---|
| `imagePatterns: ["*"]` | `spec.imagePatterns[0]: Invalid value: "*": pattern must name a registry host; a bare wildcard matches every image` |
| `imagePatterns: ["reg.io/app:v1"]` | `spec.imagePatterns[0]: Invalid value: "reg.io/app:v1": patterns match repositories; remove the tag or digest` |
| `keyless.identities[0].subject: "*"` | `spec.trust.keyless.identities[0].subject: Invalid value: "*": subject must contain a literal component; wildcard-only subjects match any identity` |
| `keyless.identities[0].issuer: "http://…"` | `spec.trust.keyless.identities[0].issuer: Invalid value: "http://…": issuer must be an https URL` |
| unparsable key | `spec.trust.keys[0].publicKeyPEM: Invalid value: "<redacted>": not a PEM-encoded ECDSA P-256/P-384, Ed25519, or RSA (>=2048 bit) public key` |
| keys and keyless both set | `spec.trust: Invalid value: …: exactly one of keys or keyless may be set` |
| rule fails to compile | `spec.rules[0].expression: Invalid value: "...": compilation failed: ERROR: <input>:1:12: undeclared reference to 'atestations'` |
| `trustedRoot.url: "http://…"` | `spec.trustedRoot.url: Invalid value: "http://…": must be an https URL without user info` |
| both inline and url | `spec.trustedRoot: Invalid value: …: inline and url are mutually exclusive` |
| `validationActions: [Enforce, Warn]` | `spec.validationActions: Invalid value: …: Enforce and Warn are mutually exclusive; use Enforce alone or Warn with Audit` |
| local binding + Forbid policy + bundle ref | `spec.trustBundleRef: Forbidden: policy "team-signed" does not permit namespace-supplied trust (spec.tenantTrust=Forbid)` |

## Example manifests

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: helios-build-signed}
spec:
  imagePatterns: ["registry.helios.internal/**"]
  trust:
    keys:
    - name: build-2026
      publicKeyPEM: |
        -----BEGIN PUBLIC KEY-----
        ...
        -----END PUBLIC KEY-----
  attestations:
  - predicateType: https://slsa.dev/provenance/v1
  rules:
  - name: trusted-builder
    expression: >-
      attestations['https://slsa.dev/provenance/v1'].exists(p,
        p.runDetails.builder.id == 'https://ci.helios.internal/builder')
    message: provenance must come from the Helios CI builder
  validationActions: [Enforce]
  excludedNamespaces: [kube-system]
---
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata: {name: helios-build-signed-all}
spec:
  policyName: helios-build-signed
---
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: team-signed}
spec:
  imagePatterns: ["registry.research.example/**"]
  trust: {keys: [], fromBundle: Required}
  validationActions: [Enforce]
  tenantTrust: Allow
---
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageTrustBundle
metadata: {name: team-key, namespace: lab-a}
spec:
  keys:
  - name: lab-a-2026
    publicKeyPEM: |
      -----BEGIN PUBLIC KEY-----
      ...
      -----END PUBLIC KEY-----
---
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: LocalImageVerificationPolicyBinding
metadata: {name: team-signed, namespace: lab-a}
spec:
  policyName: team-signed
  trustBundleRef: {name: team-key}
---
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: ci-keyless}
spec:
  imagePatterns: ["ghcr.io/acme/**"]
  trust:
    keyless:
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/acme/**
  validationActions: [Warn, Audit]
```
