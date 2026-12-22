# Contract: kubectl surface (FR-032, FR-033)

## `kubectl create workloadidentityfederation NAME`

Aliases: `kubectl create wif NAME`. Lives in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`. Supports the standard create flags (`--dry-run`, `-o`, `--field-manager`, `--save-config`, `--validate`, `-n`).

| Flag | Req | Repeatable | Meaning |
|------|-----|-----------|---------|
| `--issuer` | ✔ | | `github` → `https://token.actions.githubusercontent.com`. `gitlab` → `https://gitlab.com`. Otherwise must be an `https://` URL |
| `--service-account` | ✔ | | `NAME` or `NAMESPACE/NAME` |
| `--subject` | ✔ (≥1) | ✔ | Exact `sub` or `prefix*` |
| `--audience` | | ✔ | Omitted → default audience applies |

Errors:

```text
$ kubectl create wif github-main --issuer=github --service-account=deployer
error: at least one --subject is required, for example:
  --subject='repo:<org>/<repo>:ref:refs/heads/main'

$ kubectl create wif x --issuer=http://example.com --service-account=d --subject=a
error: --issuer must be "github", "gitlab", or an https:// URL, got "http://example.com"
```

Equivalence: `kubectl create wif github-main --issuer=github --service-account=deployer --subject=repo:vantor/claims-api:ref:refs/heads/main -n claims-api` produces:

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

Server warnings (e.g. the subject delimiter warning) are printed to stderr by the existing warning handler.

## `kubectl get wif`

Server-side columns: `NAME  ISSUER  SERVICE ACCOUNT  ISSUER READY  SA FOUND  AGE` (wide adds `AUDIENCES  SUBJECTS`).

`kubectl get wifgrant`: `NAME  SERVICE ACCOUNT  FEDERATIONS  AGE`.

## `kubectl describe wif NAME`

```text
Name:             github-main
Namespace:        claims-api
Issuer:
  URL:            https://token.actions.githubusercontent.com
  Discovery URL:  <none>
  CA:             <system roots>
  Configuration:  3f9a1c0d2b7e (shared by 4 federations on this cluster)
Audiences:        kubernetes.io/workload-identity (default)
Subjects:         repo:vantor/claims-api:ref:refs/heads/main
Service Account:  claims-api/deployer
Claim Mappings:   <none>
Conditions:
  Type                   Status  Reason                 Last Transition  Message
  IssuerReady            True    FetchSucceeded         5m               ...
  ServiceAccountFound    True    ServiceAccountExists   1h
  ServiceAccountAllowed  True    SameNamespace          1h
Recent Subjects:
  Subject                                       Last Seen
  repo:vantor/claims-api:ref:refs/heads/main    40s ago
Events:           <none>
```

## `kubectl auth whoami` (unchanged code, contract asserted by test)

```text
ATTRIBUTE                                  VALUE
Username                                   system:serviceaccount:claims-api:deployer
UID                                        6d2b...
Groups                                     [system:serviceaccounts system:serviceaccounts:claims-api system:authenticated]
Extra: authentication.k8s.io/federation    [claims-api/github-main]
Extra: authentication.kubernetes.io/credential-id  [JTI=...]
```
