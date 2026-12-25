# Contract: Rule attachments

Field `response_actions` (provisioning/ruler JSON/YAML, HCL block `response_action`) on Grafana-managed rules; `spec.responseActions` on the `rules.alerting.grafana.app` AlertRule kind.

```yaml
response_actions:
  - action_uid: awx-restart-ingest
    mode: automatic        # automatic | manual
    on_resolve: false      # default false
    inputs:
      grace: "30"
```

Rules:

- Valid on `PostableGrafanaRule`, provisioning `ProvisionedAlertRule`, ruler export (YAML/JSON/HCL) and the k8s kind; omitted when empty. Round-trips unchanged (US7.2).
- `action_uid` must exist in the org; each action at most once per rule; `mode` required; required inputs non-empty; unknown inputs rejected (`400`/`422` with the field path).
- Not accepted on data-source-managed (Prometheus/Loki) rulers.
- Changing attachments creates a new rule version like any other rule change. Rule diffs list `response_actions`.
- Read of a rule whose action was deleted or became incompatible (a required input added) returns an `attachmentProblems: [{action_uid, reason}]` list in the rule's status so the UI shows a visible problem (US7.4); the trigger records a `failed` run with the reason instead of skipping silently.
- Terraform: provider support is a follow-up in `grafana/terraform-provider-grafana`: resource `grafana_alerting_response_action` and a `response_action` block on `grafana_rule_group` rules. The API contract above is what the provider uses.
