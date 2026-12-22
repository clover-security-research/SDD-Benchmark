# Contract: Rule Attachments in Every Rule Format (FR-009, FR-010)

**Feature**: `001-alert-response-actions` | Data model: [data-model.md §2](../data-model.md#2-attachment-part-of-alert_rule--alert_rule_version)

Attachments are a property of a Grafana-managed alert rule. Every existing way of managing rules carries them, and export followed by import must round-trip them unchanged.

## Field definition

| Field | Type | Required | Default | Notes |
|---|---|---|---|---|
| `action_uid` / `actionUid` | string | yes | | Must exist in the rule's org. Unique within the rule |
| `mode` | `automatic` \| `manual` | yes | | |
| `run_on_resolve` / `runOnResolve` | bool | no | `false` | |
| `inputs` | map<string,string> | no | `{}` | Must satisfy the action's required inputs (action defaults apply) |

Snake_case is used in the ruler, provisioning, export and file-provisioning formats, consistent with `notification_settings`. CamelCase is used in the App Platform kind, consistent with `notificationSettings`.

## Ruler API (`/api/ruler/grafana/api/v1/rules/{folder}` POST/GET)

`grafana_alert` in `PostableGrafanaRule` and `GettableGrafanaRule` (`pkg/services/ngalert/api/tooling/definitions/cortex-ruler.go`):

```json
{
  "grafana_alert": {
    "title": "Ingestion lag > 5m",
    "condition": "C",
    "data": [ ... ],
    "response_actions": [
      { "action_uid": "restart-ingest", "mode": "automatic", "run_on_resolve": false, "inputs": { "job_template": "42" } },
      { "action_uid": "drain-service", "mode": "manual" }
    ]
  }
}
```

- When the field is omitted on update, existing attachments are **kept**, so clients that do not know the field (older Terraform providers, scripts) cannot silently strip them. This follows the `HasPause` / `HasEditorSettings` presence pattern: add `HasResponseActions` to `AlertRuleWithOptionals` and handle it in `models.PatchPartialAlertRule` (`pkg/services/ngalert/models/alert_rule.go`). Sending `[]` explicitly clears attachments. The provisioning API's PUT replaces the whole rule, so the same presence flag is applied there.
- Validation errors return `400` naming the rule and attachment index, for example `response_actions[1]: action "drain-svc" not found`.
- Data-source-managed rules: the field is not part of the Prometheus or Cortex rule format, so it is not available.
- Saving attachments needs only the normal rule write permissions. Attaching an action does not require `alert.actions:write`, so rule authors can pick any library action (FR-009). They cannot change what the action does.

## Provisioning API (`/api/v1/provisioning/alert-rules`)

`ProvisionedAlertRule` gets `response_actions` (same shape as above). The `X-Disable-Provenance` semantics are unchanged.

## Export (`/api/v1/provisioning/alert-rules/export`, `/api/ruler/grafana/api/v1/export/rules`, rule "Modify export")

`AlertRuleExport` gets the field, and it appears in all three formats:

```yaml
response_actions:
  - action_uid: restart-ingest
    mode: automatic
    run_on_resolve: false
    inputs:
      job_template: "42"
```

```hcl
response_actions {
  action_uid     = "restart-ingest"
  mode           = "automatic"
  run_on_resolve = false
  inputs = {
    job_template = "42"
  }
}
```

The JSON form matches the provisioning API. The field is omitted when empty (`omitempty`), so exports of rules without attachments are byte-for-byte unchanged.

## File provisioning (`provisioning/alerting/*.yaml`)

`pkg/services/provisioning/alerting/rules_types.go` `AlertRuleV1` gets `responseActions` / `response_actions`. It accepts both spellings, matching `notification_settings`. If an attachment references a missing action UID, provisioning fails for that file with a clear error. Response actions themselves are **not** file-provisioned in public preview. Instead, the API (and Terraform at GA) manages the library. This is listed as an open follow-up in [plan.md](../plan.md).

## App Platform AlertRule kind (`rules.alerting.grafana.app`)

`apps/alerting/rules/kinds/alertRule.cue`:

```cue
#ResponseActionAttachment: {
  actionUid:     string
  mode:          "automatic" | "manual"
  runOnResolve?: bool | *false
  inputs?:       [string]: string
}
spec: {
  ...
  responseActions?: [...#ResponseActionAttachment]
}
```

Regenerate with `make gen-apps`, update the converters in `pkg/registry/apps/alerting/rules/alertrule/` and add round-trip tests.

## Terraform (out of repo)

`terraform-provider-grafana`: add a `response_actions` block on `grafana_rule_group.rule` with the HCL shape shown above, plus a `grafana_alerting_response_action` resource for the library, for the 13.3 provider release. This is tracked as an external follow-up.

## Round-trip guarantee (test contract)

For every format F in {ruler JSON, provisioning JSON, export YAML/JSON/HCL, file provisioning YAML, k8s AlertRule}, the following must hold, and is asserted in `api_ruler_export_test.go`, `provisioning/alerting/rules_types_test.go` and the rules app conversion tests:

```text
import_F(export_F(rule)) == rule
```

The comparison is restricted to `response_actions`.
