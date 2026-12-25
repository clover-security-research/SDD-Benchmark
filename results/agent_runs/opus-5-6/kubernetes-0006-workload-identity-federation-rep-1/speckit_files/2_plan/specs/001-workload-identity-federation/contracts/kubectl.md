# Contract: kubectl

## Create

```text
kubectl create workloadidentityfederation NAME --issuer=URL|github|gitlab
    --service-account=[NAMESPACE/]NAME --subject=SUBJECT [--subject=...]
    [--audience=AUDIENCE ...] [--dry-run=server|client|none]
```

Alias: `wif`. `github` expands to `https://token.actions.githubusercontent.com`, `gitlab` to `https://gitlab.com`. `--issuer`, `--service-account` and at least one `--subject` are required. `--subject` and `--audience` do not split on commas, since subjects may contain them. The output is the same object as the equivalent manifest.

## Get

Columns: `NAME`, `ISSUER`, `SERVICEACCOUNT`, `READY`, `AGE`. `READY` is the `IssuerReady` status.

## Describe

Shows the issuer, subjects, ServiceAccount, claim mappings and rules, effective audiences, conditions with messages, and recent subjects with last-seen times. A CA bundle is shown as present or absent. Subjects are printed with control characters escaped, since the token's issuer chooses them.

## Whoami

`kubectl auth whoami` already prints every `extra` key, so it shows `authentication.k8s.io/federation` with no change. Covered by a test.
