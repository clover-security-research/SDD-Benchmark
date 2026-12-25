# Contract: policy.k8s.io/v1alpha1 resources

| Kind | Scope | Resource |
|------|-------|----------|
| ImageVerificationPolicy | cluster | `imageverificationpolicies` |
| ImageVerificationPolicyBinding | namespaced | `imageverificationpolicybindings` |
| ClusterImageVerificationPolicyBinding | cluster | `clusterimageverificationpolicybindings` |
| ClusterImageTrustBundle | cluster | `clusterimagetrustbundles` |
| ImageTrustBundle | namespaced | `imagetrustbundles` |

All served only when feature gate `ImageVerificationPolicy` is enabled and `policy.k8s.io/v1alpha1=true`. Field lists are in [data-model.md](../data-model.md). Example policy:

```yaml
apiVersion: policy.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: helios-signed}
spec:
  matchImages: ["registry.helios.internal/*"]
  trust:
    keyless:
      identities:
      - issuer: https://token.actions.githubusercontent.com
        subject: https://github.com/helios/*/.github/workflows/build.yml@refs/heads/main
  attestations:
  - name: provenance
    predicateType: https://slsa.dev/provenance/v1
    expression: attestations.predicate.buildDefinition.buildType == "https://example/build"
  validationActions: [Enforce]
  failurePolicy: Fail
```

Invariants:
- Bindings have no `validationActions`/`failurePolicy` fields.
- Trust endpoint and root fields exist only on `ClusterImageTrustBundle`.
- Namespaced binding `paramRef` can only name an `ImageTrustBundle` in its namespace.
- Validation errors name the field and the fix (FR-026).
- Standard discovery, RBAC verbs, `status` subresource on policy and bindings.
