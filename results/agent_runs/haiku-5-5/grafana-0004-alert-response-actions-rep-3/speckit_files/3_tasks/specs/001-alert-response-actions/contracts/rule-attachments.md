# Contract: Rule Attachments

Covers FR-007, FR-010, FR-048 and the rule-related edge cases. Attachments are part of the Grafana-managed alert rule, so they are read and written through the same rule interfaces as other rule fields. This keeps file provisioning and infrastructure-as-code tools working (FR-048).

## Field on the rule

A rule gains a `responseActions` list. Each entry is an attachment:

```json
{
  "responseActions": [
    {
      "action": "act-restart-worker",
      "mode": "automatic",
      "runOnResolve": false,
      "inputs": {"reason": "high cpu"}
    },
    {
      "action": "act-rollback",
      "mode": "manual",
      "runOnResolve": false,
      "inputs": {}
    }
  ]
}
```

| Field | Required | Rules |
|-------|----------|-------|
| `action` | yes | Action UID in the caller's organisation. Any action is allowed regardless of folder or owner (FR-010). |
| `mode` | yes | `automatic` or `manual` (FR-007). |
| `runOnResolve` | no | Default `false` for every mode and action type (Assumptions, PRD open question 3). |
| `inputs` | no | Must match the action's inputs. Required inputs must be present. |

The attachment `uid` is assigned by the server and stable across rule edits (see data-model.md). Clients can send `uid` to keep an existing attachment, and omit it to create a new one.

## Ruler API (legacy, used by provisioning tools)

Rule groups are read and written with the existing ruler routes. The attachment list is part of each rule's `grafana_alert` block:

- `GET /api/ruler/grafana/api/v1/rules/{namespace}/{group}`: returns rules including `grafana_alert.response_actions`.
- `POST /api/ruler/grafana/api/v1/rules/{namespace}/{group}`: creates or replaces the group, including attachments.

Field name in the ruler JSON: `grafana_alert.response_actions` (snake case, matching the rest of the ruler's `grafana_alert` fields). Validation errors name the field and the action UID.

## Provisioning

Alert rule provisioning files (`apiVersion: 1`, `groups[].rules[]`) accept a `response_actions` list with the same fields. Provisioning writes are subject to the same validation. A provisioning file that references an unknown action fails the provisioning load with an error that names the action UID. The export endpoints include `response_actions` in their output.

## Grafana-managed rule resource (follow-up)

`apps/alerting/rules` will gain a `responseActions` field in its kind when the follow-up change lands. The field shape matches the list above. This follow-up is not part of the first PR set (plan.md, Structure Decision).

## Behaviour on rule and action lifecycle

| Event | Result |
|-------|--------|
| Rule edited, still exists | Attachments are kept by `uid`. Links and runs continue to target the current rule (edge case). |
| Rule deleted | Attachments are soft-deleted (`deleted_at`). Future runs stop. Existing run records are kept. Links show "no longer exists" (edge case). |
| Action deleted | Attachments are soft-deleted after confirmation (User Story 6 scenario 4). Pending runs fail with an explanation. |
| Requester loses folder access | Already-requested runs follow their normal flow. New runs need the permission again (edge case). |
| Two rules attach the same action with different inputs | Each run uses its own attachment's inputs (edge case). |

## Validation errors

| Condition | Error text |
|-----------|-----------|
| Unknown action | `response action "<uid>" not found` |
| Missing required input | `response action "<uid>" requires input "<name>"` |
| Invalid mode | `mode must be "automatic" or "manual"` |
| Attachment limit exceeded (organisation default 50 per rule) | `too many response actions on this rule` |

The attachment limit is a proposed guard against runaway rule definitions. It is not in the spec and can be removed if the reviewers disagree.
