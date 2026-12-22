# Contract: kubectl

## `kubectl create workloadidentityfederation NAME` (alias `wif`)

| Flag | Repeatable | Required | Meaning |
|---|---|---|---|
| `--issuer` | no | yes | `https` URL, or `github` → `https://token.actions.githubusercontent.com`, `gitlab` → `https://gitlab.com` |
| `--service-account` | no | yes | `spec.serviceAccountRef.name` |
| `--service-account-namespace` | no | no | `spec.serviceAccountRef.namespace` (omitted → server default) |
| `--subject` | yes | yes (≥ 1) | `spec.subjects` |
| `--audience` | yes | no | `spec.audiences` |
| standard create flags | | | `--dry-run`, `-o`, `--save-config`, `--field-manager`, `--validate`, `-n` |

Errors:

- no `--subject`: `error: at least one --subject is required; accepting any subject would let any repository using this issuer authenticate`
- bad `--issuer`: `error: --issuer must be an https URL or one of: github, gitlab`

Example and the object it creates:

```console
kubectl create wif github-main -n claims-api --issuer=github --service-account=deployer \
  --subject=repo:vantor/claims-api:ref:refs/heads/main
```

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
```

## `kubectl get wif`

Columns: `NAME  ISSUER  SERVICE ACCOUNT  READY  AGE`. `SERVICE ACCOUNT` is `ns/name`. `READY` is `True` when both `IssuerReady` and `ServiceAccountFound` are True and `Ambiguous` isn't True.

## `kubectl describe wif NAME`

```text
Name:             github-main
Namespace:        claims-api
Issuer:
  URL:            https://token.actions.githubusercontent.com
  Discovery URL:  <none>
  CA:             <none>
Audiences:        <default: kubernetes.io/workload-identity>
Subjects:         repo:vantor/claims-api:ref:refs/heads/main
Service Account:  claims-api/deployer
Claim Validation Rules: <none>
Claim Mappings:   <none>
Conditions:
  Type                 Status  Reason      Last Transition       Message
  IssuerReady          False   KeySetFailed  2027-01-10T10:00:00Z  GET https://.../jwks: HTTP 200, content-type text/html, 5120 bytes: response is not a JSON key set
  ServiceAccountFound  True    Found       ...
Recent Subjects:
  Subject                                         Last Seen
  repo:vantor/claims-api:ref:refs/heads/main      2027-01-10T09:58:31Z
Events:           <none>
```

`kubectl auth whoami` needs no change: it already prints extra values, so it shows `authentication.k8s.io/federation`.
