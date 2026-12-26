# Contract: Attachments on Alert Rules

Attachments are part of the alert rule and travel through the existing rule channels (FR-016, FR-017, FR-059). The same validation applies on every channel because it runs in the rule store ([research R14](../research.md)).

## Shape

```json
{
  "uid": "att_1",
  "actionUID": "ra_restart_ingest",
  "mode": "automatic",
  "runOnResolve": false,
  "inputs": { "service": "ingest" },
  "updatedBy": "…",
  "updated": "2026-12-26T10:00:00Z"
}
```

- `uid` is optional on write; the server creates one. Send the same `uid` again to keep an attachment's identity across updates.
- `mode` is `automatic` or `manual`.
- `updatedBy` and `updated` are returned only. They are ignored on write and set by the server when the attachment's content changes.

## Where the field appears

| Channel | Field |
|---|---|
| Ruler API (`/api/ruler/grafana/api/v1/rules/...`) | `grafana_alert.response_actions` |
| Provisioning API (`/api/v1/provisioning/alert-rules`) | `responseActions` |
| File provisioning (`provisioning/alerting/*.yaml`) | `responseActions` on a rule |
| Export (YAML, JSON, HCL) | `responseActions` / `response_action` blocks |
| Alert rule kind (`apps/alerting/rules/kinds/`) | `spec.responseActions` |
| Rule version history | part of each version; shown in the diff |

A request without the field leaves existing attachments unchanged on update. An empty list removes them.

## Validation

Rejected with `400` (or a provisioning error for files):

| Rule | Message names |
|---|---|
| The action must exist in the rule's org | the action UID |
| No undeclared inputs | the input name |
| Required inputs need a value or a default | the input name |
| Input values must match the declared type | the input name and type |
| `mode` must be `automatic` or `manual` | |
| At most 10 attachments per rule; `uid` unique within the rule | |
| Recording rules cannot have attachments | |
| When the feature is off, a non-empty list is rejected; stored attachments are kept and ignored | |

## Permissions

Adding, changing or removing an attachment needs permission to edit the rule and `alert.response-actions:read`. A caller without the read permission can still update a rule if the attachments are unchanged or omitted.

## Effects of a change

- Changing or removing an attachment cancels its runs that are waiting for approval.
- Editing a rule does not re-run automatic actions for instances that are already firing ([research R3](../research.md)).
- Adding an automatic attachment to a rule with firing instances does not run it for the current episode; it runs from the next episode on.
