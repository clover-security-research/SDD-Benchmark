# Contract: API types

Shape of the public Go types in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`. Semantics and
validation are in [../data-model.md](../data-model.md). Names are final unless API review changes them.

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: require-signed}
spec:
  matchImages: ["registry.example/**"]
  matchConstraints:
    namespaceSelector: {matchExpressions: [{key: kubernetes.io/metadata.name, operator: NotIn, values: [kube-system]}]}
  trust:
    keys:
      inline: ["-----BEGIN PUBLIC KEY-----..."]
      parameterKeys: Deny          # Allow = binding's KeyBundle keys are also trusted
  attestations:
  - name: slsa
    predicateType: https://slsa.dev/provenance/v1
    expression: "attestations.slsa.predicate.runDetails.builder.id == 'https://ci.example/builder'"
  validationActions: [Enforce]
  failurePolicy: Fail
  activation: Cluster
---
kind: ImageVerificationPolicyBinding
metadata: {name: team-a, namespace: team-a}
spec:
  policyName: require-signed
  paramRef: {name: team-a-keys, parameterNotFoundAction: Deny}
---
kind: ImageVerificationKeyBundle          # namespaced, keys only
metadata: {name: team-a-keys, namespace: team-a}
spec: {publicKeys: ["-----BEGIN PUBLIC KEY-----..."]}
---
kind: ImageVerificationTrustBundle        # cluster only
metadata: {name: private-sigstore}
spec:
  publicKeys: []
  sigstore: {fulcioURL: https://fulcio.internal, rekorURL: https://rekor.internal, tufMirrorURL: https://tuf.internal, rootCertificates: ["-----BEGIN CERTIFICATE-----..."]}
```

Keyless trust replaces `trust.keys` with:

```yaml
  trust:
    keyless:
      identities: [{issuer: https://token.actions.githubusercontent.com, subject: "https://github.com/acme/*"}]
      trustBundleName: ""          # empty = cluster default root
```

Common to all four types: standard `metadata`, `status` with `conditions` (policy/binding only, for
reporting missing policy, uncompilable CEL, unreadable keys), `+k8s:` tags for deepcopy, conversion and
defaults, listed as `v1alpha1` only. Resources: `imageverificationpolicies`, `imageverificationpolicybindings`,
`imageverificationtrustbundles`, `imageverificationkeybundles`. Served only when the gate is on.

RBAC: bootstrap roles grant nothing on these resources by default; `admin`/`edit` aggregate gets
`imageverificationpolicybindings` and `imageverificationkeybundles` in-namespace; `view` gets read.
