# Contract: Response Action Attachments on Alert Rules

**Spec FRs**: FR-012, FR-013, FR-014 | **Data model**: [../data-model.md §2](../data-model.md#2-attachment-part-of-the-alert-rule-alert_ruleresponse_actions)

Attachments are a new optional field on Grafana-managed **alerting** rules. Recording rules reject it. Every rule management path carries the same shape. Each path converts with an existing compat helper, and validation is shared.

## Canonical JSON shape

```json
"responseActions": [
  { "actionUid": "restart-ingest", "mode": "automatic", "runOnResolve": false, "inputs": { "job_template": "42" } },
  { "actionUid": "rollback-payments", "mode": "manual", "inputs": {} }
]
```

- The field is optional. Leaving it out or sending `[]` means no attachments.
- On **update**, leaving the field out of a full-rule PUT clears the attachments, the same as other optional rule fields such as `notification_settings`.

## Per path

| Path | Field name / location | Files |
|---|---|---|
| Ruler API (`/api/ruler/grafana/api/v1/rules/...`) | `grafana_alert.response_actions` (snake_case, like `notification_settings`), with fields `action_uid`, `mode`, `run_on_resolve`, `inputs` | `api/tooling/definitions/cortex-ruler.go` (`PostableGrafanaRule`, `GettableGrafanaRule`), `api/validation/api_ruler_validation.go`, `api/api_ruler.go` (`toGettableExtendedRuleNode`) |
| Provisioning API (`/api/v1/provisioning/alert-rules`) | `responseActions` (camelCase), with `actionUid`, `mode`, `runOnResolve`, `inputs` | `definitions/provisioning_alert_rules.go` (`ProvisionedAlertRule`), `api/compat/compat.go` |
| Export (YAML/JSON/HCL) | YAML/JSON `responseActions`; HCL block `response_action { action_uid, mode, run_on_resolve, inputs = {} }`, which matches the Terraform `grafana_rule_group.rule.response_action` block | `definitions/provisioning_alert_rules.go` (`AlertRuleExport`, `hcl:` tags), `api/compat/compat.go` (`AlertRuleExportFromAlertRule`), `api/hcl/` |
| File provisioning (`provisioning/alerting/*.yaml`) | `responseActions` list under each rule, with the same keys as the provisioning API | `pkg/services/provisioning/alerting/rules_types.go` (`AlertRuleV1`) |
| Rules app kind (`rules.alerting.grafana.app` `AlertRule`) | `spec.responseActions?: [...#ResponseActionAttachment]` in both `v0alpha1` and `v1beta1` CUE | `apps/alerting/rules/kinds/{v0alpha1,v1beta1}/alertRule_spec.cue` → `make gen-apps`; conversion in `pkg/registry/apps/alerting/rules/alertrule/compat.go` |
| Frontend | `RulerGrafanaRuleDTO.grafana_alert.response_actions`; form field `RuleFormValues.responseActions` | `public/app/types/unified-alerting-dto.ts`, `utils/rule-form.ts`, `formValuesToAppPlatform.ts` |

## Validation (all paths)

| Condition | Error |
|---|---|
| `actionUid` does not exist in the org | `400` `alerting.responseActions.unknownAction` |
| duplicate `actionUid` within a rule | `400` `alerting.responseActions.duplicateAttachment` |
| `mode` not in `automatic`/`manual` | `400` |
| `runOnResolve: true` with `mode: manual` | `400` |
| unknown input key, or a required input without a default is missing | `400` `alerting.responseActions.missingInput` (FR, edge case "Required input missing") |
| input value is not a parseable template | `400` |
| more than 10 attachments | `400` |
| rule is a recording rule | `400` |
| the caller lacks `alert.actions:read` while **changing** attachments | `403` |

When the feature is **off**:
- The field is still accepted, stored and returned, so that configuration round-trips during preview and provisioning never fails.
- Action-existence validation is skipped.
- The attachments do nothing (story 7.3).
- File provisioning and Terraform behave the same way.

Rule versions (`alert_rule_version`) store the field, and the version-history diff shows it.
