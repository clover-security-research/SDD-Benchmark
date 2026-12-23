# `kubectl create workloadidentityfederation` Contract

## Syntax

```text
kubectl create workloadidentityfederation NAME
  --issuer=URL|github|gitlab
  --service-account=NAME|NAMESPACE/NAME
  [--audience=VALUE ...]
  [--subject=EXACT|PREFIX* ...]
```

The command uses the current namespace unless `--namespace` is supplied. A service-account reference without a namespace defaults to the federation namespace. `github` resolves to `https://token.actions.githubusercontent.com`; `gitlab` resolves to `https://gitlab.com`. Any other issuer value is treated as an explicit URL and must pass server validation.

Repeated `--audience` and `--subject` options append list values. A subject ending in one `*` is a prefix rule; a subject with no wildcard is exact. Invalid wildcard placement, missing required inputs, malformed URLs, or invalid service-account references fail with an actionable error before the API request when determinable locally, and otherwise with the server validation error.

On success, the command creates the API object and prints the server response using the selected kubectl printer. It honors standard field manager, field validation, client/server dry-run, namespace, and output options. Creation fails clearly when the feature/API is unavailable or the caller lacks permission.

The command does not synthesize repository or branch subjects. Use explicit `--subject` values or a manifest for claim mappings and validation rules not represented by command-line flags.
