# Contract: Change Sources Provisioning File

**Location**: `<paths.provisioning>/changesources/*.yaml` (default `conf/provisioning/changesources/`).
Loaded at startup by `pkg/services/provisioning/changesources/` when the `changeEvents` toggle is on.
Environment interpolation uses the existing provisioning `values` package (`$VAR`, `${VAR}`, `$__env{VAR}`, `$__file{path}`).

```yaml
apiVersion: 1

deleteSources:
  - orgId: 3
    name: old-ci

sources:
  - orgId: 3                      # required, owner org
    name: payments-ci             # required, unique in org; identifies the source across restarts
    uid: payments-ci              # optional, stable UID
    type: github                  # github | gitlab | argocd | generic
    formats: [github, argocd]     # optional, default [type]
    secret: $__env{PAYMENTS_CI_SECRET}   # required, ≥ 32 chars
    enrichmentToken: $__file{/run/secrets/gh_token}  # optional
    enrichmentHosts: [https://github.com, https://ghe.kestrel.example]
    defaultLabels:
      - {name: env, value: prod}
      - {name: team, value: payments, locked: true}
    linkedDashboards: [payments-overview]
    linkedFolders: [payments]
    quietDuringDeploys: {enabled: true, window: 15m}   # 1m – 2h
    alsoPostTo:
      - orgId: 4
        allowSilences: true
    disabled: false
```

Semantics:

- Matched by `(orgId, name)`. Existing API-created sources with the same name are taken over and marked provisioned.
- Provisioned sources are read-only in the UI and API (`403`), including rotation; rotate by changing the file.
  When the file's secret changes, the previous one stays valid for 24 h (FR-004).
- `alsoPostTo` links are created as `accepted` with the declared `allowSilences` (US9-2). Links removed from the file are deleted.
- `ingestId` is generated on first load and kept; it is shown in the UI and API for the provisioned source.
- Invalid entries fail provisioning with an error naming the file and source, as other provisioners do.
- Org IDs that do not exist fail provisioning for that source.
