# Contract: Webhooks, configuration and audit events

## Webhook event `service_desk_request`

- Header `X-Gitea-Event: service_desk_request`. It is selectable in the webhook settings as "Service Desk request".
- Actions: `created`, `replied`, `escalated`.

```json
{
  "action": "replied",
  "request": { "...": "ServiceDeskRequest, see api.md" },
  "comment": { "...": "Comment with internal=false (present for replied)" },
  "escalation": { "...": "present for escalated" },
  "repository": { "...": "Repository" },
  "sender": { "...": "User (agent, or the desk bot for customer messages)" }
}
```

- The existing `issues`, `issue_comment`, `issue_label` and `issue_assign` events also fire for desk requests.
- `issue.desk_request = true` and `comment.internal` mark the payloads.
- Gitea Actions workflows are **not** triggered by desk-request events (research R3.9).

## Configuration (`custom/conf/app.example.ini`)

```ini
[service_desk]
;; Enable Service Desk for this instance. Email intake also needs [email.incoming] ENABLED.
;ENABLED = false
;; How long a customer portal sign-in link stays valid.
;PORTAL_LINK_LIFETIME = 168h
```

- Existing settings it reuses: `[email.incoming]`, `[mailer]`, `[attachment]`, `[service] ENABLE_CAPTCHA`/`CAPTCHA_TYPE`, `[proxy]`, `[security] ALLOWED_HOST_LIST`/`EGRESS_MODE`.
- The cheat sheet gets a companion PR in the docs repository.

## Audit actions (`models/audit/action.go`, scope = desk repository)

| Action id | Message |
|---|---|
| `repository:service_desk:enable` | Enabled Service Desk for repository {scope}. |
| `repository:service_desk:disable` | Disabled Service Desk for repository {scope}. |
| `repository:service_desk:agent_team:add` | Added team {team} as Service Desk agents of repository {scope}. |
| `repository:service_desk:agent_team:remove` | Removed team {team} as Service Desk agents of repository {scope}. |
| `repository:service_desk:escalation_target:add` | Allowed escalation from {scope} to repository {target}. |
| `repository:service_desk:escalation_target:remove` | Removed escalation target {target} from {scope}. |
| `repository:service_desk:web_form` | Changed the Service Desk web form of {scope} to enabled={enabled}. |
| `repository:service_desk:address:regenerate` | Regenerated the Service Desk address of {scope}. |
