# Contract: `WorkloadIdentityFederation` API resource

Field rules and limits are in [data-model.md](../data-model.md). This file fixes what clients see.

## Endpoints

Served only with feature gate `WorkloadIdentityFederation=true` and `--runtime-config=authentication.k8s.io/v1alpha1=true`.

```text
/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations
/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations/{name}
/apis/authentication.k8s.io/v1alpha1/namespaces/{namespace}/workloadidentityfederations/{name}/status
/apis/authentication.k8s.io/v1alpha1/workloadidentityfederations            (list/watch across namespaces)
```

Verbs: `create`, `get`, `list`, `watch`, `update`, `patch`, `delete`, `deletecollection`; `status`: `get`, `update`, `patch`. Short name `wif`. Kind `WorkloadIdentityFederation`. Writes to the main resource never change `status`; writes to `/status` never change `spec`.

## Example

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
    # certificateAuthority: |              optional PEM
  subjects:
  - repo:vantor/claims-api:ref:refs/heads/main
  # audiences:                             optional, in addition to the default
  # - https://api.prod.example/claims-api/deploy
  serviceAccountRef:
    name: deployer
    # namespace: payments                  optional; needs consent on the ServiceAccount
  claimMappings:
    groups:
      claim: groups
    extra:
    - key: example.com/run-id
      valueExpression: claims.run_id
  claimValidationRules:
  - expression: claims.repository_owner == "vantor"
    message: only the vantor organization
status:
  effectiveAudiences:
  - https://api.prod.example/claims-api
  conditions:
  - type: IssuerReady
    status: "True"
    reason: KeysFetched
    message: 'Fetched 4 keys from "https://token.actions.githubusercontent.com/.well-known/jwks"'
  - type: ServiceAccountFound
    status: "True"
    reason: Found
  recentSubjects:
  - subject: repo:vantor/claims-api:ref:refs/heads/main
    lastSeen: "2026-12-25T10:02:11Z"
  apiServers:
  - id: apiserver-b7k2…
    issuerReady: true
    reason: KeysFetched
    observedTime: "2026-12-25T10:00:03Z"
```

## Refusals (HTTP 422 unless noted)

| Condition | Field | Message (shape) |
|---|---|---|
| `subjects` empty or missing | `spec.subjects` | `Required value: list at least one subject; to trust every subject of this issuer write "*" explicitly` |
| `*` not last | `spec.subjects[i]` | `Invalid value: "*" may only appear as the last character` |
| bare `*` on a well-known public issuer | `spec.subjects[i]` | `Forbidden: "*" would trust every workload of the public issuer "<url>"; list subjects or prefixes` |
| issuer reserved | `spec.issuer.url` | `Invalid value: URL must not overlap with the API server's ServiceAccount issuers or issuers in the authentication configuration` |
| extra audience outside the namespace scope | `spec.audiences[i]` | `Invalid value: must start with "<cluster audience>/<namespace>/"` |
| extra audience, cluster audience unset | `spec.audiences` | `Forbidden: the cluster federation audience is not configured` |
| reserved extra key | `spec.claimMappings.extra[i].key` | `Invalid value: k8s.io, kubernetes.io and their subdomains are reserved for Kubernetes use` |
| size limits | the field | `Too many: N: must have at most M items` / `Too long: may not be more than M bytes` |
| namespace limit (HTTP 403) | — | `namespace "<ns>" already has <M> WorkloadIdentityFederations, the limit set by --workload-identity-federation-max-per-namespace` |
| issuer, mapping and rule errors | as in structured authentication configuration | same messages, field paths under `spec` |

## Warnings (request succeeds)

| Condition | Warning |
|---|---|
| prefix subject whose character before `*` is neither `:` nor `/` | `spec.subjects[i]: prefix "<p>" does not end at a ":" or "/" and also matches longer names such as "<p-without-star>-fork"` |
| bare `*` (non-public issuer) | `spec.subjects[i]: "*" trusts every subject issued by "<url>"` |
| cross-namespace `serviceAccountRef` | `spec.serviceAccountRef: ServiceAccount "<ns>/<name>" must list "<fed-ns>/<fed-name>" in annotation authentication.k8s.io/permitted-federations before tokens are accepted` |
| ServiceAccount annotation with malformed entries (on ServiceAccount writes) | `metadata.annotations[authentication.k8s.io/permitted-federations]: ignoring entry "<e>": expected <namespace>/<name>` |

## Built-in RBAC (only with the feature gate on)

| ClusterRole | `workloadidentityfederations` | `workloadidentityfederations/status` |
|---|---|---|
| `view`, `edit` | get, list, watch | — |
| `admin` | get, list, watch, create, update, patch, delete, deletecollection | — |

## Table output (`kubectl get wif`)

`NAME`, `ISSUER` (`spec.issuer.url`), `SERVICEACCOUNT` (`name` or `namespace/name`), `READY` (`IssuerReady` and `ServiceAccountFound` both True), `AGE`.
