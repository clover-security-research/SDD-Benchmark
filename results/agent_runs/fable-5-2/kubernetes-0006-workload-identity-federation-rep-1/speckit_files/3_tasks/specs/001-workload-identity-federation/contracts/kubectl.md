# Contract: kubectl

## `kubectl create workloadidentityfederation`

```text
kubectl create workloadidentityfederation NAME
    --issuer=URL|github|gitlab
    --service-account=NAME
    --subject=SUBJECT [--subject=...]
    [--audience=AUDIENCE ...]
    [--dry-run=server|client|none] [-o ...] [--field-manager=...] [--validate=...]
```

| Flag | Required | Notes |
|---|---|---|
| `--issuer` | yes | `github` → `https://token.actions.githubusercontent.com`; `gitlab` → `https://gitlab.com`; anything else is used as the URL |
| `--service-account` | yes | ServiceAccount in the federation's namespace |
| `--subject` | yes, ≥ 1 | repeatable |
| `--audience` | no | repeatable; omitted means the server-derived default |

Errors before any request is sent:

- no `--subject`: `at least one --subject is required; use --subject='*' to accept every subject of the issuer`
- no `--issuer` or no `--service-account`: the flag is named in the error.

The object created equals the manifest with the same values (US8 scenario 2). Server warnings (for
example for `*`) are printed as usual. Other spec fields are set with a manifest.

## `kubectl describe workloadidentityfederation`

Sections, in order: name, namespace, labels, annotations, creation time; issuer URL, discovery URL,
whether a certificate authority is set (the PEM is not printed); subjects; service account
(`namespace/name`); configured audiences; accepted audiences; claim mappings and validation rules;
conditions (type, status, reason, message, last transition); recent subjects with last-seen times;
events.

## `kubectl get wif`

Server-side columns `NAME`, `ISSUER`, `SERVICEACCOUNT`, `READY`, `AGE`. `READY` is `True` only when
both conditions are `True`.

## `kubectl auth whoami`

No change to the command. For a federated caller it prints the ServiceAccount identity and the extra
attributes in [token-authentication.md](./token-authentication.md).
