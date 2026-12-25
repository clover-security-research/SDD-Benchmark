# Contract: API objects

Field rules are in [data-model.md](../data-model.md). Examples are normative for field names.

## Cluster-wide key-based policy

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: company-signed
spec:
  images: ["registry.helios.internal/*"]
  trust:
    publicKeys:
      keys:
      - name: release-2026
        pem: |
          -----BEGIN PUBLIC KEY-----
          ...
          -----END PUBLIC KEY-----
  validationActions: [Warn]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata:
  name: company-signed
spec:
  policyName: company-signed
```

## Keyless, with provenance

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: ci-built
spec:
  images: ["ghcr.io/acme/**"]
  trust:
    keyless:
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/acme/*
      trustRoot:
        name: private-sigstore      # optional; ClusterImageTrustBundle
  attestations:
  - name: provenance
    predicateType: https://slsa.dev/provenance/v1
    expression: predicate.runDetails.builder.id == "https://github.com/acme/builder"
    message: Build this image with the shared builder.
  validationActions: [Enforce, Audit]
  failurePolicy: Fail
```

## Delegated trust

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata:
  name: team-signed
spec:
  images: ["registry.umbra.example/teams/**"]
  paramKind: {apiVersion: policy.k8s.io/v1alpha1, kind: TrustBundle}
  trust:
    fromParams: {}
  validationActions: [Enforce]
  failurePolicy: Fail
---
apiVersion: policy.k8s.io/v1alpha1
kind: TrustBundle
metadata: {name: keys, namespace: team-a}
spec:
  publicKeys:
  - {name: current, pem: "..."}
---
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata: {name: team-signed, namespace: team-a}
spec:
  policyName: team-signed
  paramRef: {name: keys, parameterNotFoundAction: Deny}
```

## Expressions

Expressions use the API server's standard CEL environment for the cluster's compatibility version, with strict cost limits. They evaluate to `bool`.

| Variable | Type | Content |
|---|---|---|
| `predicate` | dyn | Parsed predicate of one trusted attestation of the declared type |
| `image.repository` | string | Normalized repository, e.g. `docker.io/library/nginx` |
| `image.digest` | string | `sha256:...` |
| `image.reference` | string | `repository@digest`; never includes a tag |
| `params` | dyn | The bound parameter. Declared only when `paramKind` is set |

`object`, `request`, `namespaceObject` and `authorizer` are not declared, so using them is a compile error at write time. The expression runs once per candidate attestation; one `true` satisfies the requirement. An evaluation error counts as `false`.

## Authorization

| Action | Requirement |
|---|---|
| Write policies, cluster bindings, `ClusterImageTrustBundle` | Cluster-scoped permission. In no default role other than `cluster-admin` |
| Write `imageverificationpolicybindings`, `trustbundles` | Added to `admin`. Not added to `edit` |
| Read those two resources | Added to `view`, and so to `edit` and `admin` |
| Set `image-verification.k8s.io/skip: "true"` on a namespace | `use` on `imageverificationexemptions.policy.k8s.io`, name = the namespace, through a ClusterRoleBinding |

Role additions are made only when the feature gate is on. The `edit` role can already write ConfigMaps, so delegating trust to ConfigMaps gives `edit` holders control of keys.
