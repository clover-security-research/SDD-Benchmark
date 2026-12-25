# Contract: API resources (`policy.k8s.io/v1alpha1`)

Served only when the `ImageVerificationPolicy` feature gate is on **and** `--runtime-config=policy.k8s.io/v1alpha1=true`. Field-level rules are in [../data-model.md](../data-model.md); this file fixes the wire surface, verbs and authorization.

## Resources

| Resource | Kind | Scope | Verbs | Subresources |
|---|---|---|---|---|
| `imageverificationpolicies` | `ImageVerificationPolicy` | Cluster | create get list watch update patch delete deletecollection | none |
| `clusterimageverificationpolicybindings` | `ClusterImageVerificationPolicyBinding` | Cluster | same | none |
| `imageverificationpolicybindings` | `ImageVerificationPolicyBinding` | Namespaced | same | none |
| `clusterimagetrustbundles` | `ClusterImageTrustBundle` | Cluster | same | none |
| `trustbundles` | `TrustBundle` | Namespaced | same | none |

## Authorization

- Cluster-scoped resources: no default role grants write. Operators bind their own ClusterRole.
- Namespaced resources: write aggregated to the built-in `admin` role only; read aggregated to `view` (and therefore `edit`, `admin`). **`edit` does not get write.**
- Creating or updating either binding kind with a `paramRef` additionally requires `get` on the referenced object for the requesting user; otherwise the write fails with a field error on `spec.paramRef`.

## Shapes (illustrative, not exhaustive)

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: internal-images-signed
spec:
  images:
    - registry.example/**
  trust:
    publicKeys:
      - name: release-2026
        pem: |
          -----BEGIN PUBLIC KEY-----
          ...
          -----END PUBLIC KEY-----
  attestations:
    - name: provenance
      predicateType: https://slsa.dev/provenance/v1
      rule: attestation.predicate.runDetails.builder.id == "https://ci.example/acme/release"
  validationActions: [Enforce]
  failurePolicy: Fail            # default
  tagPolicy: Reject              # default
  namespaceTrust: Forbidden      # default
```

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: built-by-our-ci
spec:
  images: ["ghcr.example/acme/**"]
  trust:
    keyless:
      identities:
        - issuer: https://token.ci.example
          subject: https://ci.example/acme/*/.workflows/release.yaml@refs/tags/*
      trustRootRef:
        name: corp-sigstore      # omit to use the instance default trust root
  validationActions: [Warn, Audit]
```

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata:
  name: internal-images-signed-everywhere
spec:
  policyName: internal-images-signed
  # namespaceSelector omitted: all namespaces within the policy's scope
```

```yaml
# Operator mandates verification, each namespace supplies keys.
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata:
  name: team-keys-required
spec:
  policyName: team-signed          # trust.keysFromParams: {}, namespaceTrust: Allowed
  paramRef:
    kind: TrustBundle
    name: team-keys                # resolved in the Pod's namespace
  paramNotFoundAction: Deny        # default
```

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata:
  namespace: team-a
  name: team-a-keys
spec:
  policyName: team-signed
  podSelector: {}
  paramRef:
    kind: TrustBundle
    name: team-keys
---
apiVersion: policy.k8s.io/v1alpha1
kind: TrustBundle
metadata:
  namespace: team-a
  name: team-keys
spec:
  publicKeys:
    - pem: |
        -----BEGIN PUBLIC KEY-----
        ...
        -----END PUBLIC KEY-----
```

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageTrustBundle
metadata:
  name: corp-sigstore
spec:
  keylessTrustRoot:
    certificateAuthorities:
      - certificateChain: |
          -----BEGIN CERTIFICATE-----
          ...
        validFrom: "2026-01-01T00:00:00Z"
    transparencyLogs:
      - publicKey: |
          -----BEGIN PUBLIC KEY-----
          ...
        validFrom: "2026-01-01T00:00:00Z"
```

## Write-time validation errors (representative)

Messages name the field and the fix (FR-005).

| Input | Field | Message shape |
|---|---|---|
| pattern `registry.example/*/` | `spec.images[0]` | `invalid image pattern: empty path segment; use "registry.example/*" for one level or "registry.example/**" for all` |
| pattern `regis*.example/app` | `spec.images[0]` | `invalid image pattern: wildcards in the registry host are only allowed as a leading "*." label` |
| two trust members set | `spec.trust` | `exactly one of publicKeys, keysFromParams, keyless must be set` |
| identity without issuer | `spec.trust.keyless.identities[0].issuer` | `Required value: an identity must name the exact issuer URL` |
| subject `*` | `spec.trust.keyless.identities[0].subject` | `subject pattern matches every identity; name at least a fixed prefix` |
| CEL syntax error | `spec.attestations[0].rule` | `compilation failed: ERROR: <input>:1:23: ...` |
| `[Enforce, Warn]` | `spec.validationActions` | `Enforce and Warn cannot be combined` |
| RSA-1024 key | `spec.trust.publicKeys[0].pem` | `RSA keys must be at least 2048 bits` |
| `namespaceTrust: Allowed` with inline keys | `spec.namespaceTrust` | `Allowed requires trust.keysFromParams` |
| namespaced binding → `TrustBundle`, policy forbids | `spec.paramRef` | `policy "p" does not permit namespace-supplied trust (spec.namespaceTrust is Forbidden); ask a cluster operator or remove paramRef` |
| binding author cannot read param | `spec.paramRef` | `Forbidden: user "u" must have "get" permission on trustbundles "team-keys" in namespace "team-a"` |

## Write-time warnings

- Binding names a policy that does not exist: `policy "p" not found; this binding has no effect until it exists`.
- Binding `paramRef.kind: ConfigMap`: `ConfigMaps are writable by the "edit" role; prefer TrustBundle so workload authors cannot change trusted keys`.
- Policy `failurePolicy: Ignore` with `Enforce`: `images are admitted unverified whenever the registry is unreachable; each such admission is audited and counted`.
- Policy `tagPolicy: ResolveAtAdmission`: `tags can be repointed after admission; verification holds only at admission time`.

## Compatibility

Alpha: no compatibility guarantee; no conversion webhooks; single storage version `v1alpha1`. Disabling the gate leaves stored objects inert.
