# Contract: Kubernetes API

Field rules, limits and conditions are in [data-model.md](../data-model.md).

## Example

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: github
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  subjects:
  - repo:vantor/claims-api:ref:refs/heads/main
  serviceAccountRef:
    name: deployer
status:
  observedGeneration: 1
  audiences:
  - https://api.prod.vantor.example/federations/claims-api/github
  conditions:
  - type: IssuerReady
    status: "True"
    reason: KeysFetched
  - type: ServiceAccountFound
    status: "True"
    reason: Found
  recentSubjects:
  - subject: repo:vantor/claims-api:ref:refs/heads/main
    lastAuthenticationTime: "2027-01-12T09:14:00Z"
```

Consent for a federation in another namespace:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: deployer
  namespace: shop
acceptedFederations:
- ci-system/github-shop
```

Optional groups mapping:

```yaml
spec:
  claimMappings:
    groups:
      claim: groups
      prefix: "oidc:"
  allowedGroups:
  - oidc:claims-deployers
```

## Availability

Served only when both are set: `--feature-gates=WorkloadIdentityFederation=true` and `--runtime-config=authentication.k8s.io/v1alpha1=true`.

## Default permissions

| Role | Federations | Federation status |
|---|---|---|
| `view`, `edit` | get, list, watch | none |
| `admin` | get, list, watch, create, update, patch, delete, deletecollection | none |

These rules exist only while the gate is on.

## Extra permission needed to write

| Write | Permission |
|---|---|
| Create, or change the spec of, a federation with `allowedGroups` | `impersonate` on `groups` for each listed name |
| Create, or change the spec of, a federation with `claimMappings.extra` | `impersonate` on `userextras/<key>` in `authentication.k8s.io`, not limited by resource name |
| Set or change `acceptedFederations` on a ServiceAccount | `create` on `serviceaccounts/token` for it |

## Responses

| Case | Result |
|---|---|
| Invalid field | `422`, naming the field and the fix |
| Missing extra permission | `403`, naming the permission |
| Namespace at its limit | `403`, naming the limit |
| Lone `*` with an issuer not known to be shared | Success, with a `Warning` header |
