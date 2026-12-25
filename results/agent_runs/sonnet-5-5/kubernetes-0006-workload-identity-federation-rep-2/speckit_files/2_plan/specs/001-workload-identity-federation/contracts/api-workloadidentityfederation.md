# Contract: `WorkloadIdentityFederation` REST API

Group/version `authentication.k8s.io/v1alpha1`, resource `workloadidentityfederations`, kind `WorkloadIdentityFederation`, namespaced, short name `wif`, category none. Served only with gate `WorkloadIdentityFederation=true` and `authentication.k8s.io/v1alpha1=true` in `--runtime-config`.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata: {name: github-claims-api, namespace: claims-api}
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
    # discoveryURL: https://...        # optional
    # certificateAuthority: |-         # optional PEM
  audiences: []                        # empty => kubernetes.io/workload-identity
  subjects:
  - repo:acme/claims-api:ref:refs/heads/main
  - repo:acme/claims-api:environment:*   # trailing-* prefix; bare "*" = any
  serviceAccountRef: {name: deployer}  # namespace defaults to metadata.namespace
  claimMappings:
    groups: {claim: groups, prefix: "oidc:"}
    extra: [{key: example.com/team, valueExpression: claims.team}]
  claimValidationRules:
  - {expression: "claims.repository_owner == 'acme'", message: "wrong org"}
status:
  conditions: [{type: IssuerReady, status: "True", reason: Fetched}, ...]
  recentSubjects: [{subject: "...", lastSeen: "..."}]
```

## Operations

| Verb | Resource | Notes |
|------|----------|-------|
| create/update/patch/delete | `workloadidentityfederations` | validation per [data-model.md](../data-model.md); limit message: `namespace "X" already has 50 workloadidentityfederations (limit set by --workload-identity-federation-max-per-namespace)` |
| get/list/watch | `workloadidentityfederations` | |
| update/patch/get | `workloadidentityfederations/status` | status controller only; not granted to default roles except read |

## Validation error contract (examples, all `Invalid`/422)

- `spec.subjects[1]: Invalid value: "repo:a*:b": "*" is only allowed as the final character; use "repo:a:*" or list exact subjects`
- `spec.subjects: Required value: at least one subject; use "*" to accept every subject of a dedicated issuer`
- `spec.issuer.url: Invalid value: "http://...": must use https`
- `spec.claimMappings.groups: Forbidden: no group prefixes are allowed on this cluster (--workload-identity-federation-allowed-group-prefixes is empty)`
- `spec.claimMappings.groups.prefix: Invalid value: "system:": groups may not start with "system:"`

## Authentication contract

- Input: `Authorization: Bearer <JWT>`, tried only after all operator-configured authenticators return no opinion.
- Success: user per [data-model.md](../data-model.md) "Resulting identity". `TokenReview` and `SelfSubjectReview` return the same.
- Failure: `401`, with a generic message only (no federation details leaked to the caller); details are in `status.conditions`, metrics and API server logs at V(4).
- Never accepted by the built-in ServiceAccount authenticator (FR-017).

## Compatibility

Alpha: fields may change incompatibly. Gate off ⇒ the resource is not served, stored objects stay in etcd and are ignored.
