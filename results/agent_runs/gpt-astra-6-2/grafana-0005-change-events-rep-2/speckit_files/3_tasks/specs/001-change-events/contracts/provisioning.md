# Declarative source contract

Load `conf/provisioning/changesources/*.yaml` (relative to Grafana's configured provisioning root use `changesources/*.yaml`). Reconcile at startup through the domain service. Reject invalid entries before applying their source or destination settings. Example desired document:

```yaml
apiVersion: 1
sources:
  - orgId: 1
    uid: payments-ci
    name: payments-ci
    type: github
    defaultLabels: {service: payments, env: prod}
    enabled: true
    state: present
    quietDuringDeploys: false
    additionalOrgIds: []
```

Use the HTTP source field vocabulary for optional links, origins and window duration. Resolve secret inputs via provisioning's secret interpolation conventions. Omitted secrets survive reapply. Stable orgId/uid identifies an upsert. State deleted starts retention once, present restores a tombstone before reconciling explicit settings, and omission leaves the source alone. Enforce the same grant checks and account for server-admin authority in each selected org.

The proposed Grafana Terraform resource `grafana_change_source` maps these fields to provider snake_case. Import by org ID and UID, refresh from management GET, compare version on update, suppress ordering drift on destination sets and mask credential inputs. Prefer write-only secret inputs and separate revision triggers for replacement. Never place returned generated credentials in ordinary computed attributes. Destroy soft-deletes. Import or apply the same UID before expiry to restore. Publish API examples, schema and lifecycle fixtures in this repository. Run the same cases against the separately versioned Grafana provider before claiming Terraform support.
