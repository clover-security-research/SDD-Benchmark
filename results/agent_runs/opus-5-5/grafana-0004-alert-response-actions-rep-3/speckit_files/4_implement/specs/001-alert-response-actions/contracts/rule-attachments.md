# Contract: Response actions on alert rules

Covers FR-010, FR-011, FR-015 and US6. Attachments are part of the rule wherever a rule is represented. Field rules: [data-model.md → Action attachment](../data-model.md#action-attachment-part-of-the-rule).

## Ruler API (`/api/ruler/grafana/api/v1/rules/...`)

`PostableGrafanaRule` and `GettableGrafanaRule` (`definitions/cortex-ruler.go`) gain the following field:

```json
"grafana_alert": {
  "title": "Ingestion lag > 5m",
  "...": "...",
  "response_actions": [
    {
      "action_uid": "restart-ingest",
      "mode": "automatic",
      "run_on_resolve": false,
      "inputs": {"job_template_id": "42"}
    }
  ]
}
```

Rules:

- An omitted or `null` field means "no attachments". Clients that don't know the field drop it on update, which matches the existing behaviour for `notification_settings`.
- Validation errors return `400` with the messages:
  - `response action <uid> not found`
  - `response action <uid>: missing required input <name>`
  - `response action <uid>: unknown input <name>`
  - `response actions are not allowed on recording rules`
  - `response action <uid> attached more than once`
  - `at most 10 response actions per rule`
- To attach, the user needs `alert.actions:read` in addition to rule write, so that they can see what they attach. Attaching does not require `alert.actions:write`.

## Provisioning API (`/api/v1/provisioning/alert-rules`) and export

- `ProvisionedAlertRule` gains `responseActions` (JSON) with the same element shape, in camelCase: `actionUID`, `mode`, `runOnResolve`, `inputs`.
- `AlertRuleExport` gains the following in YAML, JSON and HCL:

  ```yaml
  responseActions:
    - actionUID: restart-ingest
      mode: automatic
      runOnResolve: false
      inputs:
        job_template_id: "42"
  ```

  In HCL it is a `response_action { action_uid = ..., mode = ..., run_on_resolve = ..., inputs = {...} }` block per attachment. Export never includes action definitions or secrets (US6-AS4).

## File provisioning (`provisioning/alerting/*.yaml`, `AlertRuleV1`)

- Uses the same `responseActions` list. Provisioning applies the same validation and fails the provisioning run with the validation message if an action is missing.
- Actions themselves are not file-provisioned in this release. Assumption: the PRD lists Terraform for actions, and that is delivered by the Terraform team on top of the REST API in [actions-api.md](./actions-api.md).

## Kubernetes resource `rules.alerting.grafana.app` (`AlertRule`, v0alpha1 and v1beta1)

CUE, added identically to both versions to keep the memory layout of the list conversion:

```cue
#ResponseAction: {
	actionUID:     string
	mode:          "automatic" | "manual"
	runOnResolve?: bool | *false
	inputs?: [string]: string
}
#AlertRuleSpec: {
	...
	responseActions?: [...#ResponseAction]
}
```

- Conversion lives in `pkg/registry/apps/alerting/rules/alertrule/compat.go` (both directions).
- It is regenerated with `make gen-apps`, which also updates `packages/grafana-api-clients` and the OpenAPI.

## Response action listing per rule (UI convenience)

`GET /api/v1/alerting/response-actions/rules/{ruleUID}/latest-runs` (see [runs-api.md](./runs-api.md)) returns one entry per attachment.

## Rule change detection

`schedule/registry.go` `ruleWithFolder.Fingerprint()` includes `ResponseActions`, so the rule's evaluation routine picks up attachment changes.
