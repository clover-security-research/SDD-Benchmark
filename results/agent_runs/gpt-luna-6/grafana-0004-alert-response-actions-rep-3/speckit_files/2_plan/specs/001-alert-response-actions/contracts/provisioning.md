# Provisioning Contract: Alert Response Actions

Provisioning is declarative and idempotent. It uses Grafana's alerting provisioning lifecycle and provenance protections. The OpenAPI endpoints remain the runtime management contract; provisioned resources cannot be edited through a conflicting management surface.

## Action library definition

The initial file-based format extends `conf/provisioning/alerting` with an `actions` provider file. Action UIDs are stable keys across updates. Protected values are references to deployment-provided secrets and are resolved by the server; plaintext protected values are not accepted in the file.

```yaml
apiVersion: 1
actions:
  - uid: create-maintenance-window
    name: Create maintenance window
    description: Open a scoped maintenance window in the operations service
    type: http
    inputs:
      - name: duration
        type: string
        required: true
        default: 1h
    settings:
      method: POST
      url: https://ops.example.net/api/windows
      timeoutSeconds: 10
      acceptedStatus: ['2xx']
      body: '{"alert":"{{ .RuleTitle }}","duration":"{{ .Inputs.duration }}"}'
      headers:
        Content-Type: application/json
    protectedHeaders:
      - name: Authorization
        secureValueRef: env:OPS_MAINTENANCE_TOKEN
    approval:
      required: true
      quorum: 2
```

`secureValueRef` is resolved only on the server and stored using GSM. Missing references fail provisioning with a resource-specific error. Provisioning status never includes the secret value. Updates create a new action revision; deleting an action still attached to a rule is rejected.

## Grafana-managed rule attachment

Rule definitions may declare attachment metadata. The configuration is rejected for data-source-managed rules, missing actions, invalid input values, or unsupported action types.

```yaml
responseActions:
  - actionUid: create-maintenance-window
    mode: manual
    runOnResolve: false
    inputs:
      duration: 4h
```

The same fields are carried through the alert-rule provisioning HTTP API and rule export/import. Updates reconcile by `(org, rule UID, attachment action UID)`; removal from declared configuration detaches the action. Provisioning cannot set a runtime requester, approval decision, run outcome, or response-link nonce.

## Notification template helpers

Notification rendering exposes a link helper that creates a signed capability from the alert context and fixed operation parameters. The exact Go-template helper signature is part of notifier implementation, with these required semantics:

- `grafanaResponseLink "acknowledge"` binds the current alert instance and optional comment.
- `grafanaResponseLink "silence" "duration" "4h"` binds the current alert instance by default; `scope` may be `instance`, `rule`, or `matchers`, and explicit matchers/comment may be supplied only during rendering.
- Silence durations omitted from the template default to one hour. Built-in notification choices include one, four, and twenty-four hours.
- Each helper returns a URL only. The destination page requires an explicit confirmation POST. Template values are canonicalized and signed; editing a URL cannot alter the operation.
- Manual action links are rendered from the rule's Manual attachments and require Grafana sign-in to request a run. Approval links require Grafana sign-in and approval access.

