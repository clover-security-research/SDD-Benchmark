# Contract: API and identity

## Resource

`/apis/authentication.k8s.io/v1alpha1/namespaces/{ns}/workloadidentityfederations[/{name}[/status]]`, short name `wif`.

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  namespace: claims-api
  name: github-main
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
  - https://k8s.vantor.example/claims-api/github-main
  conditions:
  - type: IssuerReady
    status: "True"
    reason: KeysFetched
  - type: ServiceAccountFound
    status: "True"
    reason: Found
  recentSubjects:
  - subject: repo:vantor/claims-api:ref:refs/heads/main
    lastSeenTime: "2026-12-25T10:00:00Z"
```

Field rules are in [data-model.md](../data-model.md).

## Default audience

```text
<clusterAudience without trailing "/">/<federation namespace>/<federation name>
```

Compared as an exact string. This format is the contract with the external `federated-kubeconfig` action. An explicit audience starting with `<clusterAudience>/` is rejected unless it is the federation's own default.

## Rejected writes

| Case | Code | Message must include |
|---|---|---|
| Invalid field | 422 | Field path and what to change |
| Shared issuer with an unpinned subject | 422 | An example, such as `repo:<organisation>/*` |
| No audiences and no cluster audience | 422 | `clusterAudience` and `--workload-identity-federation-config` |
| Namespace limit reached | 403 | The limit and current count |
| No RBAC permission | 403 | Standard |

## Status message examples

```text
IssuerReady=False, UnexpectedContent:
  GET https://ci.vantor.example/.well-known/openid-configuration returned status 200 with content type text/html; expected JSON

IssuerReady=False, HostNotAllowed:
  https://build.internal/.well-known/openid-configuration is not on a public address; ask the cluster operator to add "build.internal" to allowedIssuerHosts

ServiceAccountFound=False, NotFoundOrNotPermitted:
  ServiceAccount shop/deployer does not exist or does not accept this federation; create it and add "ci-system" to its authentication.k8s.io/allow-federations-from annotation
```

## Identity produced

| Attribute | Value |
|---|---|
| Username | `system:serviceaccount:<namespace>:<name>` |
| UID | The ServiceAccount's current UID |
| Groups | `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, `system:authenticated`, permitted mapped groups |
| Extra | `authentication.k8s.io/federation: <namespace>/<name>`; `authentication.kubernetes.io/credential-id: JTI=<jti>` if the token has one; permitted mapped keys |

`TokenReview` returns the same identity, and only for the API server's own audiences. Failures give the usual `401`. Errors name neither the federation nor the check that failed.

## RBAC defaults

| Role | `workloadidentityfederations` | `/status` |
|---|---|---|
| `admin` | read, create, update, patch, delete, deletecollection | read |
| `edit`, `view` | read | read |
