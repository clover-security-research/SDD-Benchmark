# Contract: Attachments on Alert Rules

The same data under each API's naming convention.

| Surface | Field | Item fields |
|---|---|---|
| Ruler API, `grafana_alert` | `response_actions` | `action_uid`, `mode`, `on_resolve`, `inputs` |
| Provisioning API, Terraform, file provisioning | `response_actions` | same |
| `rules.alerting.grafana.app` `v0alpha1` and `v1beta1`, `spec` | `responseActions` | `actionUID`, `mode`, `onResolve`, `inputs` |
| YAML, JSON and HCL export | `response_actions` | same as provisioning |

```json
"response_actions": [
  {
    "action_uid": "restart-ingest",
    "mode": "automatic",
    "on_resolve": false,
    "inputs": { "target_host": "{{ .Labels.host }}" }
  }
]
```

`mode` is `automatic` or `manual`. `on_resolve` defaults to `false`.

## Write behavior

| Sent value | Ruler, provisioning API, Kubernetes-style API | File provisioning |
|---|---|---|
| Field absent or `null` | Keep the current attachments | No attachments |
| `[]` | Remove all | Remove all |
| List | Replace | Replace |

- The Kubernetes-style API returns a warning when it keeps attachments that were not sent.
- Attaching needs the normal rule edit permission and `alert.actions:read`. Unchanged attachments are not checked again for permission.
- Validation runs in one place, used by all routes: limits, uniqueness, existing action, inputs. A failure is a normal rule validation error naming the action and input.
- Restoring a version whose action was deleted fails validation and names the missing action.
- Recording rules and data-source-managed rules refuse the field.
- When the feature is off, stored attachments are still returned and preserved, but new or changed ones are refused.

## Internal guarantees

- Attachments are not part of the scheduler's rule fingerprint: changing them never resets alert state.
- An attachment change creates a rule version and appears in the version comparison.
- Duplicating a rule copies its attachments.

## File provisioning

`apiVersion: 1` files gain two lists. Actions are applied before rules; deletions happen after rules, so references are gone first.

```yaml
apiVersion: 1
responseActions:
  - orgId: 1
    uid: restart-ingest
    name: Restart ingest worker
    type: http
    settings:
      method: POST
      url: https://awx.example.com/api/v2/job_templates/42/launch/
      headers:
        - name: Authorization
          value: Bearer $AWX_TOKEN
          secure: true
      body: '{"limit": "{{ .Inputs.target_host }}"}'
    inputs:
      - name: target_host
        type: string
        required: true
deleteResponseActions:
  - orgId: 1
    uid: old-action
```

Environment variables are expanded as in other provisioning files. File provisioning acts as the operator, so the admin-only and approval checks do not apply; all other validation does.
