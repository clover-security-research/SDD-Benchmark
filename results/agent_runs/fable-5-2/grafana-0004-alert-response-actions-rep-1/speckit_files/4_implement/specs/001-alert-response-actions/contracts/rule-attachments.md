# Contract: Attachments on Alert Rules

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md#attachment--element-of-alert_ruleresponse_actions)

Covers FR-015 to FR-017 and FR-022: the `responseActions` field wherever rules are read and written.

## Attachment object

| Field | Type | Required | Notes |
|---|---|---|---|
| `actionUid` | string | yes | An action in the rule's org |
| `mode` | `automatic` \| `manual` | yes | |
| `runOnResolve` | bool | no | Default `false` |
| `inputs` | object | no | Input name → value |
| `attachedBy` | string | read-only | Set by the server; ignored on write |

## Where the field appears

| Interface | Field name | Notes |
|---|---|---|
| Ruler API, `grafana_alert` object (`/api/ruler/grafana/api/v1/rules/...`) | `response_actions` | Snake case like the other fields of that object; attachment fields as above |
| Provisioning API, alert rule (`/api/v1/provisioning/alert-rules`) | `responseActions` | |
| File provisioning (`provisioning/alerting/*.yaml`), rule | `responseActions` | |
| Export (JSON, YAML, HCL) | `responseActions` / `response_actions` block | `attachedBy` is not exported |
| App-platform rule kind (`rules.alerting.grafana.app`, AlertRule) | `spec.responseActions` | Not on RecordingRule |
| Rule version history and restore | included | Restoring a version restores its attachments and re-validates them |

An omitted field on update through the ruler and provisioning APIs keeps the stored attachments, like `notification_settings`; an explicit empty list removes them.

Example (file provisioning):

```yaml
groups:
  - orgId: 1
    name: ingest
    folder: Platform
    interval: 1m
    rules:
      - uid: ingest-lag
        title: Ingest lag
        condition: C
        data: []            # queries omitted
        responseActions:
          - actionUid: restart-ingest
            mode: automatic
            runOnResolve: false
            inputs:
              queue: priority
```

## Validation on every write path

One shared function applies these rules; a failure rejects the whole rule write with `400` (or `403` for the permission cases).

1. The feature is enabled; otherwise a non-empty field is rejected with a message naming the toggle. Rules that already carry attachments keep them untouched while the feature is off, and nothing runs.
2. The rule is a Grafana-managed alert rule, not a recording rule.
3. At most 10 attachments, and no two with the same `actionUid`.
4. Each `actionUid` exists in the org (FR-016).
5. The writer can edit the rule and holds `alert.actions:read`. File provisioning is trusted.
6. `inputs` names only inputs defined by the action, with values of the right type.
7. `automatic` attachments have a value or default for every required input. `manual` attachments may leave inputs open.
8. For built-in Grafana actions, the target stays within the rule, its instances and its folder, or the writer is permitted to perform the operation on the wider target (FR-012).

On a successful write the server sets `attachedBy` for new attachments and for attachments whose `actionUid`, `mode` or `inputs` changed, and cancels pending runs of attachments whose inputs changed or that were removed.

## Effects

- `automatic`: one run per instance per firing episode; with `runOnResolve`, one more when the instance returns to normal.
- `manual`: listed in the **Run action** menu and as a **Run** button in notifications; with `runOnResolve`, also one automatic run on resolve.
- Deleting a rule removes its attachments. Its runs stay visible until retention.
- An action cannot be deleted while any rule attaches it.

## Terraform

The provider's `grafana_alerting_response_action` resource uses the library API in [http-api.md](./http-api.md); `response_actions` on `grafana_rule_group` uses the provisioning API field above. Both are delivered in the provider's repository.
