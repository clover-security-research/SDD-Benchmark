# Contract: kubectl

## Create

```text
kubectl create workloadidentityfederation NAME --issuer=ISSUER --service-account=[NAMESPACE/]NAME
    --subject=SUBJECT [--subject=...] [--audience=AUDIENCE ...] [--dry-run=server|client|none]
```

Alias: `wif`.

| Flag | Rules |
|---|---|
| `--issuer` | Required. `github` means `https://token.actions.githubusercontent.com`; `gitlab` means `https://gitlab.com`; anything else is used unchanged |
| `--service-account` | Required. Without a namespace, the federation's own |
| `--subject` | Required, repeatable. Commas are not separators, because subjects may contain them |
| `--audience` | Optional, repeatable. Commas are not separators |

The usual create flags (`-o`, `--field-manager`, `--validate`) apply. Server warnings are printed as usual.

## Describe

`kubectl describe wif NAME` shows, in order: name, namespace, labels, annotations, issuer (URL, discovery URL, whether a custom CA is set), ServiceAccount, subjects, claim validation rules, claim mappings, allowed groups, accepted audiences, conditions with reason and message, and recent subjects with last-seen times.

`kubectl describe serviceaccount` also shows accepted federations, if any.

## Get

Columns: `NAME`, `ISSUER`, `SERVICEACCOUNT`, `READY` (the `IssuerReady` status), `AGE`.

## Who am I

`kubectl auth whoami` already prints extra attributes, so it needs no change.
