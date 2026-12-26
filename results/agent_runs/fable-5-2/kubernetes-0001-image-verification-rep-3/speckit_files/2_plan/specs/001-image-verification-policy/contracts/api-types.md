# Contract: API Types (`admissionregistration.k8s.io/v1alpha1`)

All five resources are served only when the `ImageVerificationPolicy` feature gate is on and `admissionregistration.k8s.io/v1alpha1` is enabled. Standard verbs: `create`, `get`, `list`, `watch`, `update`, `patch`, `delete`, `deletecollection`. No status subresource at Alpha.

| Kind | Resource | Scope |
|---|---|---|
| `ImageVerificationPolicy` | `imageverificationpolicies` | Cluster |
| `ImageVerificationPolicyBinding` | `imageverificationpolicybindings` | Namespaced |
| `ClusterImageVerificationPolicyBinding` | `clusterimageverificationpolicybindings` | Cluster |
| `ImageTrustBundle` | `imagetrustbundles` | Namespaced |
| `ClusterImageTrustBundle` | `clusterimagetrustbundles` | Cluster |

## ImageVerificationPolicy

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: helios-signed
spec:
  matchImages:                       # required, 1..64
  - registry.helios.internal/*
  - registry.helios.internal/team/**:v*
  matchConstraints:                  # optional
    namespaceSelector: {}            # metav1.LabelSelector
    objectSelector: {}               # metav1.LabelSelector
  trust:                             # required; exactly one of keys | keyless
    keys:
      publicKeys:                    # 0..16; required non-empty if paramKind is unset
      - name: build-2026             # optional label, unique within the list
        pem: |
          -----BEGIN PUBLIC KEY-----
          ...
    # keyless:
    #   identities:                  # 1..64
    #   - issuer: https://token.actions.githubusercontent.com
    #     subject: https://github.com/acme/*
    #   trustRootRef:                # optional
    #     name: corp-sigstore        # ClusterImageTrustBundle
  attestations:                      # optional, 0..16, predicateType unique
  - predicateType: https://slsa.dev/provenance/v1
    conditions:                      # optional, 0..16
    - expression: attestation.predicate.runDetails.builder.id.startsWith("https://github.com/acme/")
      message: provenance builder is not an acme workflow    # optional, <= 256 chars
  validationActions: [Enforce]       # required; subset of Enforce, Warn, Audit
  failurePolicy: Ignore              # Fail | Ignore; default Ignore
  paramKind:                         # optional
    apiVersion: admissionregistration.k8s.io/v1alpha1
    kind: ImageTrustBundle
  namespacedBindingParams: Forbidden # Forbidden | Allowed; default Forbidden
```

### Defaults

| Field | Default |
|---|---|
| `spec.failurePolicy` | `Ignore` |
| `spec.namespacedBindingParams` | `Forbidden` |

### Validation (write time, FR-004)

Each rule produces a field error at the stated path. Messages are the detail text.

| Path | Rule | Message |
|---|---|---|
| `spec.matchImages` | 1..64 entries | `must contain between 1 and 64 image patterns` |
| `spec.matchImages[i]` | parses as `<repository-glob>[:<tag-glob>\|@<digest>]`; non-empty host segment; no scheme, whitespace or `***`; `**` only as a whole path segment | `invalid image pattern: <specific cause>, for example "registry.example.com/team/*"` |
| `spec.trust` | exactly one of `keys`, `keyless` | `exactly one of keys, keyless must be set` |
| `spec.trust.keys.publicKeys` | non-empty unless `spec.paramKind` set | `at least one public key is required when paramKind is not set` |
| `spec.trust.keys.publicKeys[i].pem` | one PEM `PUBLIC KEY` block; ECDSA P-256/384/521, RSA ≥ 2048 bits, or Ed25519 | `must be a PEM-encoded PKIX public key (ECDSA P-256/P-384/P-521, RSA >= 2048 bits, or Ed25519): <cause>` |
| `spec.trust.keyless.identities` | 1..64 entries | `at least one identity is required` |
| `...identities[i].issuer` | non-empty; absolute `https` URL; no `*` | `must be a non-empty https URL and is compared exactly; patterns are not allowed` |
| `...identities[i].subject` | non-empty; ≤ 1024 chars | `must be a non-empty pattern; "*" matches any run of characters` |
| `...keyless.trustRootRef.name` | valid object name | standard name message |
| `spec.attestations[i].predicateType` | non-empty; unique | `Required value` / `Duplicate value` |
| `...conditions[j].expression` | compiles in the base CEL environment with variables `attestation`, `image`, `params`; result type `bool`; within static cost limit | `compilation failed: <CEL error>` / `must evaluate to bool` |
| `spec.validationActions` | non-empty; known values; no duplicates; not both `Enforce` and `Warn` | `must not contain both Enforce and Warn` etc. |
| `spec.failurePolicy` | `Fail` or `Ignore` | `Unsupported value` |
| `spec.paramKind` | one of `admissionregistration.k8s.io/v1alpha1` `ClusterImageTrustBundle`, `ImageTrustBundle`; `v1` `ConfigMap` | `Unsupported value: supported parameter kinds are ...` |
| `spec.paramKind` | `ConfigMap` only with `trust.keys` | `ConfigMap parameters can supply keys only; use an ImageTrustBundle for keyless trust` |
| `spec.namespacedBindingParams` | `Allowed` requires `paramKind` | `paramKind must be set when namespacedBindingParams is Allowed` |

Write-time warnings (not errors): `matchConstraints.namespaceSelector` or any `objectSelector` set → `selection by labels can be bypassed by anyone able to change those labels`.

### CEL variables for `conditions[].expression`

| Variable | Type | Content |
|---|---|---|
| `attestation.predicateType` | string | From the verified in-toto statement |
| `attestation.predicate` | dyn | The statement's predicate |
| `attestation.subject` | list of `{name: string, digest: map<string,string>}` | |
| `image.reference` | string | Normalized reference as submitted |
| `image.repository` | string | |
| `image.digest` | string | Resolved digest |
| `params` | dyn or null | The resolved parameter object |

## ImageVerificationPolicyBinding

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  name: team-keys
  namespace: team-a
spec:
  policyName: team-signed            # required
  matchResources:                    # optional
    objectSelector: {}
  paramRef:                          # optional
    name: team-a-keys                # required within paramRef
    namespace: team-a                # optional; if set must equal metadata.namespace
    parameterNotFoundAction: Deny    # Deny | Allow; default Deny
```

| Path | Rule | Message |
|---|---|---|
| `spec.policyName` | required; valid object name | `Required value` |
| `spec.paramRef.name` | required when `paramRef` set | `Required value` |
| `spec.paramRef.namespace` | empty or equal to `metadata.namespace` | `must be empty or equal to the binding's namespace "<ns>"; a binding cannot use parameters from another namespace` |
| `spec.paramRef.parameterNotFoundAction` | `Deny` or `Allow` | `Unsupported value` |

Admission warnings on write: `policy "<name>" does not exist; this binding has no effect until it does`; `policy "<name>" does not accept parameters from namespaced bindings; Pods selected by this binding will fail verification`.

Semantics: affects only Pods in `metadata.namespace`. Additive: it can add a requirement, never remove one.

## ClusterImageVerificationPolicyBinding

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata:
  name: helios-signed-everywhere
spec:
  policyName: helios-signed          # required
  namespaces:                        # required; exactly one of all | names | selector
    all: true
    excludedNames: [sandbox]         # optional; only with all or selector; 0..256
    # names: [team-a, team-b]        # 1..256
    # selector: {}                   # metav1.LabelSelector
  matchResources:
    objectSelector: {}
  paramRef:
    name: org-keys
    namespace: platform-trust        # required at evaluation if the policy's paramKind is namespaced
    parameterNotFoundAction: Deny
```

| Path | Rule | Message |
|---|---|---|
| `spec.namespaces` | exactly one of `all: true`, `names`, `selector` | `exactly one of all, names, selector must be set` |
| `spec.namespaces.excludedNames` | not with `names` | `may only be used with all or selector` |
| `spec.namespaces.names[i]` | valid namespace name | standard message |

Write-time warning when `selector` is used: `namespaces selected by label can leave this binding if their labels are changed; use all or names for a binding namespace owners cannot affect`.

Semantics: namespaces in the plugin's `exemptNamespaces` are never selected, whatever this object says.

## ImageTrustBundle / ClusterImageTrustBundle

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageTrustBundle               # or ClusterImageTrustBundle (no namespace)
metadata:
  name: team-a-keys
  namespace: team-a
spec:
  publicKeys:                        # 0..16
  - name: k1
    pem: |
      -----BEGIN PUBLIC KEY-----
      ...
  trustRoot:                         # optional
    transparencyLogURL: https://rekor.corp.example
    certificateAuthorityURL: https://fulcio.corp.example
    metadataMirror:
      url: https://tuf.corp.example
      root: |                        # initial TUF root metadata (JSON)
        {...}
    rootCertificates: |              # PEM, one or more CERTIFICATE blocks
      -----BEGIN CERTIFICATE-----
      ...
    transparencyLogPublicKeys:       # 0..8 PEM public keys
    - |
      -----BEGIN PUBLIC KEY-----
      ...
```

| Path | Rule | Message |
|---|---|---|
| `spec` | at least one of `publicKeys`, `trustRoot` | `at least one of publicKeys, trustRoot must be set` |
| `spec.publicKeys[i].pem` | as for policy keys | same message |
| `spec.trustRoot.*URL`, `metadataMirror.url` | absolute URL, scheme `https`, host present, no user info, no query or fragment | `must be an https URL without credentials, query or fragment` |
| `spec.trustRoot.metadataMirror.root` | required with `url`; valid JSON ≤ 64 KiB | `Required value: the mirror's initial root metadata` |
| `spec.trustRoot.rootCertificates` | only `CERTIFICATE` PEM blocks; each parses; at least one CA certificate | `must contain only PEM-encoded CA certificates: <cause>` |
| `spec.trustRoot.transparencyLogPublicKeys[i]` | parses as PKIX public key | as for keys |
| `spec.trustRoot` | at least one source of certificates (`rootCertificates`, `certificateAuthorityURL` or `metadataMirror`) | `must provide rootCertificates, certificateAuthorityURL or metadataMirror` |
| whole object | total PEM ≤ 256 KiB | `Too long` |

Admission warning on write of a namespaced `ImageTrustBundle` whose `trustRoot` is not fully within the operator-approved endpoint set: `trustRoot will not be honoured: endpoint "<origin>" is not approved for namespace-scoped trust bundles; Pods verified with this bundle will fail`.

## ConfigMap as parameter

```yaml
apiVersion: v1
kind: ConfigMap
metadata: {name: team-a-keys, namespace: team-a}
data:
  publicKeys: |
    -----BEGIN PUBLIC KEY-----
    ...
```

Not validated at write time (it is an ordinary ConfigMap). At evaluation: missing key, no parsable key, or any unparsable block ⇒ verification failure `ParamsInvalid`.

## Namespace exemption annotation

`metadata.annotations["image-verification.k8s.io/skip"]`. Effective only when the value is exactly `true`. Changing the key's value in any way (add, modify, remove) on Namespace CREATE or UPDATE requires the permission in [authorization.md](./authorization.md).
