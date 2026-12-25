# Contract: WorkloadIdentityFederation API

Group/version `authentication.k8s.io/v1alpha1`, resource `workloadidentityfederations`, kind `WorkloadIdentityFederation`, namespaced, short name `wif`. The versioned type and generated files follow [data-model.md](../data-model.md).

## Endpoints

| Verb | Path |
|------|------|
| create, get, list, watch, update, patch, delete, deletecollection | `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations[/{name}]` |
| get, update, patch | `.../workloadidentityfederations/{name}/status` |

Served only when feature gate `WorkloadIdentityFederation=true` and `authentication.k8s.io/v1alpha1` is enabled.

## Example

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata: {name: github-main, namespace: claims-api}
spec:
  issuer: {url: https://token.actions.githubusercontent.com}
  subjects: ["repo:acme/claims:ref:refs/heads/main"]
  serviceAccountRef: {name: deployer}
```

## Validation errors (actionable text required)

- Empty `subjects` without `allowAnySubject`: `subjects: Required value: list at least one subject, or set allowAnySubject=true to accept every subject from this issuer`
- Limit: `Forbidden: namespace "x" already has 50 WorkloadIdentityFederations (--workload-identity-max-per-namespace)`
- Issuer URL not https, malformed wildcard, system: prefix in a literal group mapping, reserved extra key: field errors naming the field.

## Authentication behavior contract

1. Token arrives with `Authorization: Bearer`. The operator authenticators run first and their result is final.
2. Otherwise the unverified `iss` selects federations (none: not handled).
3. For each in creation order (ties by namespace, then name): verify signature, exp, nbf, iat (60 s skew), audience, subject, rules, mappings, ServiceAccount, consent. The first success wins; if none succeed the result is a failure (error when a federation matched the issuer, so the cause is audit-visible).
4. Result user as in [data-model.md](../data-model.md#federated-identity-runtime).
5. The token is never accepted by the ServiceAccount authenticator. It is accepted by `TokenReview` and shown by `SelfSubjectReview` (`extra` carries the federation key).

## Audit
Federated requests: user is the ServiceAccount; `user.extra` has `authentication.k8s.io/federation` and the credential ID. Object writes are audited like any resource.
