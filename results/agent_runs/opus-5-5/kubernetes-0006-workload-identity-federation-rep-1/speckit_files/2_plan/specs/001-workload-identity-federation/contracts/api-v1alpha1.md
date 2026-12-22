# Contract: `authentication.k8s.io/v1alpha1` resources

Served only when the `WorkloadIdentityFederation` feature gate is enabled **and** `--runtime-config=authentication.k8s.io/v1alpha1=true` (alpha versions are disabled by default). Fields and types: [data-model.md](../data-model.md).

## Endpoints

| Resource | Scope | Verbs | Subresources | Short names |
|----------|-------|-------|--------------|-------------|
| `workloadidentityfederations` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection | `status` (get, update, patch) | `wif` |
| `workloadidentityfederationconsents` | Namespaced | create, get, list, watch, update, patch, delete, deletecollection | — | — |

Paths: `/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations[/{name}[/status]]`, likewise for consents. Server-side apply supported (generated applyconfigurations).

## Example objects

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: github-main
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  subjects:
  - repo:vantor/claims-api:ref:refs/heads/main
  serviceAccountRef:
    name: deployer
---
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederationConsent
metadata:
  name: allow-ci-system-github-vantor
  namespace: team-a
spec:
  federation:
    namespace: ci-system
    name: github-vantor
  serviceAccountName: deployer
```

## Validation errors (HTTP 422, `field.ErrorList`)

Each message names the field and the accepted form.

| Condition | Field path | Message (shape) |
|-----------|-----------|-----------------|
| non-https URL | `spec.issuer.url` / `spec.issuer.discoveryURL` | `Invalid value: "...": URL scheme must be https` |
| query/fragment/userinfo | `spec.issuer.url` | `Invalid value: "...": URL must not contain a query, fragment or user info` |
| bad PEM | `spec.issuer.certificateAuthority` | `Invalid value: "<omitted>": must contain at least one PEM-encoded certificate` |
| own SA issuer | `spec.issuer.url` | `Invalid value: "...": the cluster's own service account issuer cannot be federated; use a projected service account token or TokenRequest instead` |
| subjects empty | `spec.subjects` | `Required value: at least one subject is required; use a trailing "*" for a prefix` |
| bare `*` / inner `*` / empty | `spec.subjects[i]` | `Invalid value: "...": "*" is only allowed as the last character of a non-empty prefix` |
| > 64 subjects | `spec.subjects` | `Too many: N: must have at most 64 items` |
| SA name invalid | `spec.serviceAccountRef.name` | standard DNS subdomain message |
| reserved extra key | `spec.claimMappings.extra[i].key` | `Invalid value: "...": keys in the k8s.io and kubernetes.io domains are reserved` |
| CEL compile error | `spec.claimMappings.groups.expression` etc. | compiler error text (same as structured authn) |
| namespace limit | `metadata.namespace` | `Forbidden: namespace "x" already has 50 WorkloadIdentityFederations (limit 50, set by --workload-identity-federation-max-per-namespace)` |
| issuer limit | `spec.issuer.url` | `Forbidden: the cluster already trusts 500 distinct issuers (limit 500); reuse an existing issuer URL or ask the cluster operator to raise --workload-identity-federation-max-issuers` |
| consent self-namespace | `spec.federation.namespace` | `Invalid value: "...": consent is only needed for federations in other namespaces; omit it for same-namespace targets` |

Limits are enforced from the API server's informer cache and may be exceeded by a small number under concurrent creates.

## Update semantics

- Spec updates bump `metadata.generation`; the authenticator swaps the evaluator within informer latency (≪ 60 s).
- Main-resource updates ignore `status`; `/status` updates ignore `spec` and `metadata` except labels/annotations rules of the generic strategy.
- No immutable fields.

## RBAC (aggregated cluster roles)

| Role | federations | consents |
|------|-------------|----------|
| `admin` | create, update, patch, delete, deletecollection, get, list, watch | same |
| `edit` | get, list, watch | get, list, watch |
| `view` | get, list, watch | get, list, watch |

`status` is not granted to any default role; only kube-apiserver (loopback, `system:apiserver`) writes it.

## Gate-off / downgrade

Gate off: resources absent from discovery; requests return 404; stored objects remain in etcd untouched; no federated token is accepted. Re-enabling serves the stored objects unchanged.
