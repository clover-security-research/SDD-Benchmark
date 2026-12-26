# Contract: kubectl

## `kubectl create workloadidentityfederation`

```text
kubectl create workloadidentityfederation NAME
    --issuer=URL|github|gitlab
    --service-account=NAME
    --subject=SUBJECT [--subject=SUBJECT ...]
    [--audience=AUDIENCE ...]
    [--dry-run=server|client|none] [-o FORMAT] [--validate=...] [--field-manager=...]
```

Alias: `wif`.

| Flag | Required | Notes |
|---|---|---|
| `--issuer` | yes | `github` → `https://token.actions.githubusercontent.com`; `gitlab` → `https://gitlab.com`; anything else is used as the URL |
| `--service-account` | yes | ServiceAccount in the namespace of the command |
| `--subject` | yes, ≥ 1 | exact value, or prefix ending in `*`. Help text shows prefixes ending on a delimiter (`repo:vantor/claims-api:*`, not `repo:vantor/claims-api*`) |
| `--audience` | no | repeatable; omitted means the cluster federation audience |

Errors (client side, before any request): missing `NAME`, `--issuer`, `--service-account` or
`--subject`. Everything else is validated by the server, and server warnings are printed.

The created object equals the hand-written manifest with the same values. Cross-namespace references,
CA bundles, discovery URLs, claim mappings and validation rules are not available as flags in alpha.

## `kubectl get wif`

Columns: `NAME`, `ISSUER`, `SERVICEACCOUNT` (`name` or `namespace/name`), `ACCEPTED`, `ISSUERREADY`,
`AGE`.

## `kubectl describe wif NAME`

```text
Name:             github-main
Namespace:        claims-api
Issuer:
  URL:            https://token.actions.githubusercontent.com
  Discovery URL:  <none>
  CA:             <none>
Audiences:        https://api.prod-eu.example.com (cluster default)
Subjects:
  repo:vantor/claims-api:ref:refs/heads/main
Service Account:  claims-api/deployer
Claim Mappings:   <none>
Validation Rules: <none>
Conditions:
  Type                 Status  Reason      Message
  Accepted             True    Accepted
  IssuerReady          True    KeysLoaded
  ServiceAccountFound  True    Found
Recent Subjects:
  Subject                                      Last Seen
  repo:vantor/claims-api:ref:refs/heads/main   2m
Events:           <none>
```

The CA bundle is summarised (certificate count), not printed.

## `kubectl auth whoami`

No change to the command. For a federated caller the output includes
`Extra: authentication.k8s.io/federation  [claims-api/github-main]`.
