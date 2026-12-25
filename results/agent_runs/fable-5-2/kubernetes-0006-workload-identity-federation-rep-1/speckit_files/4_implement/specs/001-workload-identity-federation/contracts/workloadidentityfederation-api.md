# Contract: `WorkloadIdentityFederation` REST API

Group/version `authentication.k8s.io/v1alpha1`, kind `WorkloadIdentityFederation`, resource
`workloadidentityfederations`, short name `wif`, namespaced. Field rules and bounds:
[data-model.md](../data-model.md).

## Availability

Served only when the `WorkloadIdentityFederation` feature gate is on **and**
`--runtime-config=authentication.k8s.io/v1alpha1=true` (alpha API versions are off by default).
Otherwise the resource is absent from discovery and requests return 404 (FR-001, FR-038).

## Shape

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: github-main
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
    # discoveryURL: https://...            optional
    # certificateAuthority: |              optional, PEM
  subjects:
    - repo:acme/claims-api:ref:refs/heads/main
  # audiences: []                          optional; empty = the derived default
  serviceAccountRef:
    name: deployer
    # namespace: team-a                    optional; needs the opt-in annotation there
  # claimMappings:
  #   groups: {claim: groups, prefix: ""}  or {expression: "claims.groups"}
  #   extra:
  #     - key: example.com/run
  #       valueExpression: claims.run_id
  # claimValidationRules:
  #   - expression: claims.repository_owner == "acme"
  #     message: wrong owner
status:
  acceptedAudiences:
    - https://api.prod.example.com/namespaces/claims-api/workloadidentityfederations/github-main
  conditions:
    - type: IssuerReady
      status: "True"
      reason: KeysFetched
    - type: ServiceAccountFound
      status: "True"
      reason: Found
  recentSubjects:
    - subject: repo:acme/claims-api:ref:refs/heads/main
      lastSeenTime: "2026-12-25T10:00:00Z"
```

## Verbs

| Endpoint | Verbs |
|---|---|
| `.../namespaces/{ns}/workloadidentityfederations` | create, list, watch, deletecollection |
| `.../workloadidentityfederations/{name}` | get, update, patch, delete |
| `.../workloadidentityfederations/{name}/status` | get, update, patch |
| `/apis/authentication.k8s.io/v1alpha1/workloadidentityfederations` | list, watch |

Server-side apply and table output are supported. Table columns: `NAME`, `ISSUER`,
`SERVICEACCOUNT`, `READY`, `AGE`.

## Create and update behaviour

| Case | Response |
|---|---|
| `subjects` missing or empty | 422; message says subjects must be listed, or `*` given explicitly to accept every subject of the issuer |
| `*` anywhere but the end of a subject | 422 |
| Expression does not compile | 422 with the compile error on that field |
| Any bound exceeded | 422 naming the bound |
| Custom audience under `<cluster-audience>/namespaces/` | 422 |
| Namespace already holds the maximum | 403 `Forbidden`; message states the limit |
| Subject `*` | accepted, with a warning header |
| Issuer currently reserved | accepted, with a warning header; status reports `IssuerReserved` |
| `status` supplied on the main endpoint | ignored |
| Spec fields supplied on `/status` | ignored |

## Default RBAC (only when the gate is on)

| ClusterRole | `workloadidentityfederations` | `workloadidentityfederations/status` |
|---|---|---|
| `admin` | get, list, watch, create, update, patch, delete | none |
| `edit` | get, list, watch | none |
| `view` | get, list, watch | none |

`deletecollection` is not granted. No other default role changes. Field documentation states that
write access to federations in a namespace equals the ability to act as any ServiceAccount in that
namespace (FR-035).

## Cross-namespace opt-in

Set by the ServiceAccount's owners on the ServiceAccount:

```yaml
metadata:
  annotations:
    authentication.k8s.io/allowed-federation-namespaces: ci-system
```

Comma-separated for several namespaces. Removing the annotation or the entry withdraws consent.
