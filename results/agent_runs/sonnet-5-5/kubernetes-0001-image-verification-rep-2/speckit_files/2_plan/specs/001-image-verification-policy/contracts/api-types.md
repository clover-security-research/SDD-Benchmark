# Contract: REST API

Group/version: `admissionregistration.k8s.io/v1alpha1`. It is absent from discovery when the gate is off.

| Resource | Scope | Verbs |
|----------|-------|-------|
| `imageverificationpolicies` | Cluster | CRUD, watch, `status` |
| `imageverificationpolicybindings` | Namespaced | CRUD, watch |
| `clusterimageverificationpolicybindings` | Cluster | CRUD, watch |
| `imagetrustbundles` | Namespaced | CRUD, watch |
| `clusterimagetrustbundles` | Cluster | CRUD, watch |

## Example: policy (key-based, with attestation)

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicy
metadata: {name: signed-registry-example}
spec:
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["v1"]
      operations: [CREATE, UPDATE]
      resources: [pods, pods/ephemeralcontainers]
  imagePatterns: ["registry.example/*"]
  trust:
    allowNamespaceSuppliedTrust: false
    key: {inline: ["-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"]}
  attestations:
  - name: provenance
    predicateType: https://slsa.dev/provenance/v1
    expression: "attestation.predicate.runDetails.builder.id == 'https://ci.example/builder'"
  validationActions: [Enforce, Audit]
  failurePolicy: Fail
```

## Example: keyless

```yaml
  trust:
    keyless:
      identities:
      - {issuer: "https://token.actions.githubusercontent.com", subjectPattern: "https://github.com/acme/*"}
```

## Example: operator-wide activation

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ClusterImageVerificationPolicyBinding
metadata: {name: signed-registry-example-all}
spec:
  policyName: signed-registry-example
  matchResources:
    namespaceSelector: {}
```

## Example: tenant binding

```yaml
apiVersion: admissionregistration.k8s.io/v1alpha1
kind: ImageVerificationPolicyBinding
metadata: {name: team-keys, namespace: team-a}
spec:
  policyName: signed-registry-example
  paramRef: {name: team-a-keys, parameterNotFoundAction: Deny}
```

The binding is honored only if the policy sets `allowNamespaceSuppliedTrust: true`.

## Validation error contract

Errors are field-scoped and actionable, for example:
- `spec.trust.keyless.identities[0].subjectPattern: Invalid value: "*": pattern must contain a literal host`
- `spec.paramRef.namespace: Forbidden: namespaced bindings cannot reference parameters in another namespace`
