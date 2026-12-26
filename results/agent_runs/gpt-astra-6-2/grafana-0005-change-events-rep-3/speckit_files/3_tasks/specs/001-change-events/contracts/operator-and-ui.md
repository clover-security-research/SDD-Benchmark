# Operator and user interface contracts

## Provisioning

Read versioned YAML from `conf/provisioning/changesources/` through `pkg/services/provisioning/`. A stable provisioning UID and owner org identify each entry. The server generates the source's public UID for interactive creates and supports a provisioner-assigned unique UID for idempotent reconciliation. Apply the HTTP settings validation, quota, encryption and lifecycle transitions through the same Go service. Repeated runs with unchanged files preserve credentials, grants and history. Removing a file entry alone leaves its source intact. An explicit deleted state soft-deletes, and a later present state restores a still-recoverable source.

```yaml
apiVersion: 1
changeSources:
  - orgId: 1
    uid: payments-ci
    state: present
    name: payments-ci
    type: github
    enabled: true
    defaultLabels:
      service: payments
      env: prod
    destinationOrgIds: [2]
    deployWindow:
      enabled: true
      durationMinutes: 15
incomingGrants:
  - orgId: 2
    sourceUid: payments-ci
    allowEvents: true
    allowSilences: true
```

Apply destination authorizations before activating routing. Use Grafana's provisioning value/secret handling for optional enrichment credentials. Restrict the provisioning directory to administrators. Reconciliation reports invalid entries and preserves the last valid configuration for those sources.

The external Terraform provider should expose a change source resource backed by the management API and a destination-scoped grant resource. Map source settings directly, import by org and UID, refresh through org-scoped reads, support disabled, deleted and restored desired states, and use soft-delete on destroy. Grant resources use credentials for their destination org. Use sensitive handling for any credential-bearing property, keep reveal-on-rotation an explicit operation and document state access risks. Provider delivery requires a separately versioned release and acceptance tests for create, refresh, update, delete, import and restore. Restore an already destroyed resource by importing its recoverable UID before applying the present state.

## Admin and investigation surfaces

| Surface | Observable behavior |
| --- | --- |
| Administration → Change events | Show org sources, status and Recently deleted with restore action inside retention. Source form exposes the fields defined in the HTTP contract. Gate edits, rotation and test submission on write permission. Gate URL and signing-secret reveal/copy on read permission. |
| Source setup | Select type-specific instructions. GitHub and GitLab settings select supported event types and set the source secret. Argo instructions supply the confidential endpoint and template fields. Generic instructions show exact body signing. A single endpoint accepts mixed providers. Send test event shows the real delivery result and links to the resulting event after publication. |
| Linked dashboards and folders | Enable the Changes annotation query automatically for linked dashboards and dashboards within linked folders. Editors can add Changes manually. New dashboards with a service variable enable it by default. Respect existing dashboard save permissions and keep organization annotation visibility independent of these links. |
| Dashboard and Explore | Place a keyboard-accessible timeline drawer control beside the time picker. Range, service and env constrain results. Provide text search, loading, empty and error states. Show marker summaries and open detail with author, commit, review title/number and diff size when available. Raw delivery opens a pretty-printed text view. Copy as curl appears only for authorized source readers. |
| Explore Annotations | Query organization annotations with tag `change`. Explore graph markers are opt-in. Preserve existing annotation query behavior and show the timeline drawer by default. |
| Alert rule details | Query change events for the rule service and preceding six hours. Apply existing org annotation visibility. |
| Grafana-managed Silences | Display `Created by change source <name> for deployment <id>` and a link to the initiating local event. Match all eligible merged labels by literal equality. Empty matcher sets and absent deployment IDs create no silence. |

## Server settings and rollout

Expose `changeEvents` with server-admin control. Default it off in 13.6 preview and on in 14.0. In `[change_events]` expose `max_deliveries_per_minute=600` per source, `max_sources_per_org=100` (0 unlimited), `deleted_retention_days=30` and `enrichment_enabled=true`. Disabled enrichment still records changes. Supply migration guidance to switch CI publishers to the native ingest URL, validate a sample marker with matching service/env labels, and then retire the old CI annotation step to avoid duplicate markers. Historical hand-built annotations remain queryable.
