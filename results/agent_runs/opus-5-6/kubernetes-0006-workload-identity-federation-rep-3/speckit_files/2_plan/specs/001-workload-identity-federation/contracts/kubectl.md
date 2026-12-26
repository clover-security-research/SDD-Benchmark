# Contract: kubectl

## create

```text
kubectl create workloadidentityfederation NAME --issuer=ISSUER --serviceaccount=[NAMESPACE:]NAME
    --subject=SUBJECT [--subject=SUBJECT...] [--audience=AUDIENCE...]
    [--dry-run=server|client|none] [-o ...]
```

Alias: `wif`.

| Flag | Rules |
|---|---|
| `--issuer` | Required. `github` becomes `https://token.actions.githubusercontent.com`; `gitlab` becomes `https://gitlab.com`; anything else is sent unchanged |
| `--serviceaccount` | Required. More than one `:` is an error |
| `--subject` | Required, repeatable. Commas are kept as part of the value |
| `--audience` | Optional, repeatable |

Missing flags fail before any request, naming the flag. Other validation is left to the server.

```text
$ kubectl create wif deployer -n claims-api --issuer=github --serviceaccount=deployer \
    --subject=repo:vantor/claims-api:ref:refs/heads/main
workloadidentityfederation.authentication.k8s.io/deployer created
```

## get

Columns: `NAME`, `ISSUER`, `SERVICEACCOUNT`, `READY`, `AGE`. Wide adds `AUDIENCES`. `READY` is `True` only if all three conditions are true, `False` if any is false, otherwise `Unknown`.

## describe

```text
Name:              deployer
Namespace:         claims-api
Issuer:
  URL:                    https://token.actions.githubusercontent.com
  Discovery URL:          <none>
  Certificate Authority:  <none>
Service Account:   claims-api/deployer
Subjects:
  repo:vantor/claims-api:ref:refs/heads/main
Audiences:         <derived>
Effective Audiences:
  https://api.prod.example.com/namespaces/claims-api/workloadidentityfederations/deployer
Claim Validation Rules:  <none>
Claim Mappings:          <none>
Conditions:
  Type                 Status  Reason       Message
  ----                 ------  ------       -------
  Accepted             True    Accepted     ...
  IssuerReady          True    KeysFetched  ...
  ServiceAccountFound  True    Found        ...
Recent Subjects:
  Last Seen  Subject
  ---------  -------
  2m         repo:vantor/claims-api:ref:refs/heads/main
```

Subjects come from external tokens, so terminal control characters are escaped. A configured CA is shown as `<set>` with its certificate count. Before the first status write, effective audiences show `<pending>`.

## auth whoami

No code change. The output lists `Extra: authentication.k8s.io/federation   [claims-api/deployer]`.
