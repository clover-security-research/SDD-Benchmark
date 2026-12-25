# Contract: kubectl

## `kubectl create workloadidentityfederation`

```text
kubectl create workloadidentityfederation NAME
    --issuer=github|gitlab|https://...
    --service-account=[NAMESPACE/]NAME
    --subject=SUBJECT [--subject=...]
    [--audience=AUDIENCE ...]
    [--dry-run=server|client|none] [-o FORMAT] [--field-manager=...] [--validate=...]
```

Alias: `kubectl create wif`.

| Flag | Required | Maps to |
|---|---|---|
| `--issuer` | yes | `spec.issuer.url`; `github` → `https://token.actions.githubusercontent.com`, `gitlab` → `https://gitlab.com`; any other value must start with `https://` |
| `--service-account` | yes | `spec.serviceAccountRef.name` (and `.namespace` when given as `ns/name`) |
| `--subject` | yes, repeatable | `spec.subjects` |
| `--audience` | no, repeatable | `spec.audiences` |

Errors (exit code 1, nothing sent to the server):

| Case | Message |
|---|---|
| no `--subject` | `required flag(s) "subject" not set` |
| no `--issuer` / `--service-account` | `required flag(s) "issuer" not set` / `... "service-account" not set` |
| unknown issuer shortcut or non-https | `--issuer must be "github", "gitlab" or an https:// URL, got "<v>"` |
| `--service-account` with more than one `/` | `--service-account must be NAME or NAMESPACE/NAME, got "<v>"` |

Success prints `workloadidentityfederation.authentication.k8s.io/NAME created`. Server warnings are shown as for any create. The object equals what the equivalent manifest would create (User Story 1, scenario 6).

## `kubectl describe workloadidentityfederation`

```text
Name:             github-main
Namespace:        claims-api
Labels:           <none>
Annotations:      <none>
Issuer:
  URL:            https://token.actions.githubusercontent.com
  Discovery URL:  <none>
  CA:             <none> | <N certificates>
Service Account:  claims-api/deployer
Subjects:
  repo:vantor/claims-api:ref:refs/heads/main
Audiences (effective):
  https://api.prod.example/claims-api
Claim Mappings:
  Groups:         claim "groups" -> federation:claims-api:<group>
  Extra:          example.com/run-id = claims.run_id
Validation Rules: 1
Conditions:
  Type                 Status  Reason       Message
  IssuerReady          True    KeysFetched  Fetched 4 keys from "https://…/jwks"
  ServiceAccountFound  True    Found
Recent Subjects:
  Subject                                      Last Seen
  repo:vantor/claims-api:ref:refs/heads/main   2m ago
API Servers:
  ID               Issuer Ready  Reason       Observed
  apiserver-b7k2…  True          KeysFetched  4m ago
Events:           <none>
```

The certificate authority is summarised, never printed.

## `kubectl auth whoami`

No code change. For a federated caller the existing output includes:

```text
Username  system:serviceaccount:claims-api:deployer
Extra: authentication.k8s.io/federation            [claims-api/github-main]
Extra: authentication.kubernetes.io/credential-id  [JTI=…]
```
