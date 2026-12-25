# Alpha API and admission contract

Serve standard Kubernetes create, get, list, watch, update, patch and delete under /apis/policy.k8s.io/v1alpha1 for imageverificationpolicies and namespaces/{namespace}/imageverificationpolicybindings. See [field definitions](../data-model.md). Return field-specific Invalid errors on bad writes and Forbidden for unauthorized access. No implicit namespace bindings.

Example spec fields for a cluster policy and a namespaced binding respectively

```yaml
imagePatterns: ["registry.example/team/**"]
trust:
  key:
    delegatedKeys: true
paramKind:
  apiVersion: v1
  kind: ConfigMap
  scope: Namespaced
  allowedFields: [publicKeys]
attestations:
- predicateType: https://slsa.dev/provenance/v1
  expression: "predicate.runDetails.builder.id == 'approved'"
validationActions: [Enforce, Audit]
failurePolicy: Fail
---
policyName: release
paramRef:
  name: team-keys
  parameterNotFoundAction: Deny
```

## Operator configuration

ImageVerificationPolicy defaults off. Validate positive --image-verification-timeout (10s), --image-verification-cache-ttl (5m) and nonempty --image-verification-default-trust-root (sigstore-public or named ClusterTrustBundle). Use AdmissionConfiguration plugin config for HTTPS destination allowlists and instance Docker credential file. Validate destinations at every dial, redirect and token challenge including resolved addresses. Permit private addresses only by explicit configuration. Never forward credentials across origins or repository scopes. Try matching Pod then ServiceAccount pull secrets in the Pod namespace then instance credentials until authenticated. Keep trust traffic credential-free of registry secrets. Private roots never fall back to public services.

## Observable decisions

Only namespace annotation `image-verification.k8s.io/skip: "true"` exempts a namespace. Missing evidence, invalid proof, unauthorized access and rule failures are definitive. Unreachable services and timeouts become failures under Fail or recorded exceptions under Ignore (default). Enforce denies failed checks, Warn emits distinct warnings per request and Audit alone is silent. Reject Warn with Enforce. Any enforcing denial wins.

Attach one JSON value at `image-verification.k8s.io/decision` with disposition and ordered checks containing policy, binding, container path, submitted reference, digest or explicit unresolved marker, action, outcome and sanitized reason including rule. Record no-match and exemption reasons even without checks. Return image and unmet requirement for warnings and denials. Keep successful digests audit-only. Exclude credentials and raw evidence.

Register imageverification_decisions_total{policy,action,result} per check/action, imageverification_failopen_total{policy} per ignored outage, imageverification_cache_hits_total and imageverification_cache_misses_total per lookup and imageverification_verify_duration_seconds as a histogram per verification request. Avoid image or tenant labels.
