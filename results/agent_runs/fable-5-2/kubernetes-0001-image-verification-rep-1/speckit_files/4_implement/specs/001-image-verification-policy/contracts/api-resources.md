# Contract: API resources (`policy.k8s.io/v1alpha1`)

Served only when feature gate `ImageVerificationPolicy` is on **and** `--runtime-config=policy.k8s.io/v1alpha1=true`. Validation rules are in [../data-model.md](../data-model.md); write-time rejections return `422 Invalid` with a field path and a specific message.

| Kind | Resource | Scope | Short name |
|---|---|---|---|
| `ImageVerificationPolicy` | `imageverificationpolicies` | Cluster | `ivp` |
| `ClusterImageVerificationPolicyBinding` | `clusterimageverificationpolicybindings` | Cluster | `civpb` |
| `ImageVerificationPolicyBinding` | `imageverificationpolicybindings` | Namespaced | `ivpb` |
| `ClusterImageTrustBundle` | `clusterimagetrustbundles` | Cluster | — |
| `TrustBundle` | `trustbundles` | Namespaced | — |

Verbs: standard (`create`, `get`, `list`, `watch`, `update`, `patch`, `delete`, `deletecollection`). No status subresource in Alpha.

## ImageVerificationPolicy

Key-based, enforcing:

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: helios-signed
spec:
  matchImages:
  - registry.helios.internal/**
  trust:
    keys:
      publicKeys:
      - |
        -----BEGIN PUBLIC KEY-----
        ...
        -----END PUBLIC KEY-----
  validationActions: [Enforce]
  failurePolicy: Fail            # default
  matchConstraints:
    namespaceSelector: {}        # optional
    objectSelector: {}           # optional
```

Keyless with a required attestation and a private trust root:

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: acme-ci-provenance
spec:
  matchImages:
  - ghcr.io/acme/*
  trust:
    keyless:
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/acme/*
      trustRootRef: helios-private-sigstore   # optional; ClusterImageTrustBundle name
      allowParamIdentities: false             # default
  attestations:
  - name: slsa-builder
    predicateType: https://slsa.dev/provenance/v1
    expression: predicate.runDetails.builder.id == "https://github.com/acme/ci/.github/workflows/build.yml@refs/heads/main"
    message: provenance must come from the organisation build workflow   # optional
  validationActions: [Warn, Audit]
```

Delegating keys to namespaces:

```yaml
spec:
  matchImages: ["registry.research.example/**"]
  trust:
    keys: {}                      # no inline keys; allowed because paramKind is set
  paramKind:
    apiVersion: policy.k8s.io/v1alpha1
    kind: TrustBundle             # or v1 ConfigMap, or ClusterImageTrustBundle
  validationActions: [Enforce]
```

Expression variables: `predicate` (dyn), `statement` (dyn), `image` (`{reference, registry, repository, digest}`). Result type must be `bool`.

## ClusterImageVerificationPolicyBinding

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata:
  name: helios-signed-everywhere
spec:
  policyName: helios-signed       # immutable
  matchResources:
    namespaceSelector: {}         # empty = all non-exempt namespaces
    objectSelector: {}
  paramRef:                       # optional
    name: team-keys
    namespace: ""                 # namespaced paramKind: empty = the Pod's namespace
    parameterNotFoundAction: Deny # default; or Skip
```

## ImageVerificationPolicyBinding

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  name: team-a-keys
  namespace: team-a
spec:
  policyName: research-signed     # immutable
  matchResources:
    objectSelector: {}            # Pods in team-a only; no namespaceSelector field exists
  paramRef:
    name: team-a-keys             # resolved in team-a, always
    # namespace: must be empty or "team-a"; anything else is rejected at write time
    parameterNotFoundAction: Deny
```

Guarantees:

- Affects Pods in `metadata.namespace` only.
- Is evaluated in addition to every cluster binding; it cannot remove, replace or re-parameterise one.
- `paramRef` is rejected at write time (by the admission plugin, with the reason) if the named policy exists and declares no namespaced `paramKind`. If the policy does not exist yet the binding is accepted with a warning and re-checked at Pod admission, where an inconsistent binding fails closed.

## TrustBundle

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: TrustBundle
metadata:
  name: team-a-keys
  namespace: team-a
spec:
  publicKeys:
  - |
    -----BEGIN PUBLIC KEY-----
    ...
  identities:                     # honoured only if the policy sets allowParamIdentities
  - issuer: https://issuer.example
    subject: https://ci.example/team-a/*
```

## ClusterImageTrustBundle

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageTrustBundle
metadata:
  name: helios-private-sigstore
spec:
  trustRoot:
    certificateAuthorities:
    - url: https://fulcio.helios.internal
      certificates: |
        -----BEGIN CERTIFICATE-----
        ...
    transparencyLogs:
    - url: https://rekor.helios.internal
      publicKey: |
        -----BEGIN PUBLIC KEY-----
        ...
    metadataMirrorURL: https://tuf.helios.internal   # optional; not contacted in Alpha
  publicKeys: []                  # optional
  identities: []                  # optional
```

## ConfigMap as parameter object

```yaml
apiVersion: v1
kind: ConfigMap
metadata: {name: team-a-keys, namespace: team-a}
data:
  publicKeys: |                   # concatenated PEM public keys
    -----BEGIN PUBLIC KEY-----
    ...
  identities: '[{"issuer":"https://issuer.example","subject":"https://ci.example/team-a/*"}]'   # optional
```

Any other key under `data` or `binaryData` makes the object malformed; a malformed parameter object fails verification for the binding (reason `ParamInvalid`).

## Namespace exemption

```yaml
metadata:
  annotations:
    image-verification.k8s.io/skip: "true"
```

Adding, changing or removing this annotation (create, update, patch, apply, any Namespace subresource) requires:

```yaml
apiGroups: ["policy.k8s.io"]
resources: ["imageverificationexemptions"]
verbs: ["exempt"]
resourceNames: ["<namespace>"]    # optional narrowing
```

Without it: `403 Forbidden`, message names the verb and resource. No built-in role except `cluster-admin` grants it.

## Default RBAC (gate on)

| Role | Added rules |
|---|---|
| `admin` (aggregated) | all verbs on `imageverificationpolicybindings`, `trustbundles` |
| `view` (aggregated) | read on the same |
| `edit` | none |

Cluster-scoped kinds are reachable only through explicitly granted ClusterRoles.
