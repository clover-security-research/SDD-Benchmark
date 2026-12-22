# Contract: File provisioning, instance configuration, feature flag, metrics

**Feature**: `001-change-events` | Related: [research.md](../research.md) R2, R12, R17, R18

## Feature flag (FR-041)

Registered in `pkg/services/featuremgmt/registry.go`:

```go
{
    Name:        "grafana.changeEvents",
    Description: "Ingest deploy and change events from CI/CD tools as annotations, with optional deploy-time silences",
    Stage:       FeatureStagePublicPreview,
    Generate:    Generate{Go: true, React: true},
    Owner:       <owning squad>,
    Expression:  "false",
}
```

Enable it with:

```ini
[feature_toggles]
grafana.changeEvents = true
```

When the flag is off:
- The API group is not installed and ingest returns `404`.
- The admin nav item, drawer button, rule panel and built-in Changes query are hidden.
- Existing change annotations stay visible as ordinary annotations.

## Instance settings (FR-007, FR-014, FR-039, FR-030)

Additions to `conf/defaults.ini` and `conf/sample.ini`:

```ini
#################################### Change events ##########################
[change_events]
# Maximum deliveries per minute accepted for a single change source, per Grafana instance.
max_deliveries_per_minute_per_source = 600
# Maximum change sources per organization. 0 means unlimited.
max_sources_per_org = 100
# Days a deleted change source stays in Recently deleted before it is purged.
deleted_retention_days = 30
# Fetch commit and pull request details from GitHub/GitLab for change events.
enrichment_enabled = true
```

Parsed into `cfg.ChangeEvents` (`pkg/setting/setting_change_events.go`). Invalid values (negative, or zero where a positive value is required) fall back to the defaults with a warning log.

## Provisioning file (FR-002, Story 7)

**Location**: `<paths.provisioning>/changesources/*.yaml`. A sample goes in `conf/provisioning/changesources/sample.yaml`.

```yaml
apiVersion: 1

changeSources:
  - orgId: 3                     # required; org must exist
    name: payments-ci            # metadata.name; stable key for updates
    title: payments-ci
    type: github                 # github | gitlab | argocd | generic
    state: active                # active | disabled
    signingSecret: $__env{PAYMENTS_CI_SECRET}   # required, >= 32 chars
    enrichmentToken: $__env{GH_TOKEN}           # optional
    defaultLabels:
      env: prod
      team: payments
    linkedDashboards: [payments-overview]
    linkedFolders: []
    allowUnsignedArgoCD: false
    quietDuringDeploys:
      enabled: true
      windowMinutes: 15
    enrichment:
      hosts: [github.kestrel.internal]
    alsoPostTo: [4, 5]           # accepted without per-user checks (server admin action)

deleteChangeSources:
  - orgId: 3
    name: old-ci                 # moved to Recently deleted (not purged)
```

**Semantics**:
- Applied at startup, after datasources and before alerting, as the service identity.
- Applying is idempotent: create if missing, update if changed. The secret is updated only when the value differs.
- Provisioned objects get `grafana.app/managedBy=classic-file-provisioning` and `grafana.app/managerId=changesources`. They are read-only for users (`403` on write).
- A source that was provisioned earlier but is no longer in any file stays unchanged; remove sources explicitly with `deleteChangeSources`. This matches datasource provisioning.
- Validation errors are logged and fail provisioning for that file only. They do not block other provisioners, which matches the alerting file provisioning behaviour.

## Metrics (FR-042)

Registered with `promauto.With(reg)` on the injected registerer; see [research.md](../research.md) R17 for the table. Labels are bounded enums with no source, org or user identifiers.

## Logs

The logger `change-events.ingest` writes one `Info` line per delivery:

```text
level=info logger=change-events.ingest msg="Delivery processed" namespace=default sourceUID=6b1e… format=github result=accepted eventId=01JF…
```

Bodies, headers, secrets and tokens are never logged. Enrichment errors are logged at `Debug` and already redacted.
