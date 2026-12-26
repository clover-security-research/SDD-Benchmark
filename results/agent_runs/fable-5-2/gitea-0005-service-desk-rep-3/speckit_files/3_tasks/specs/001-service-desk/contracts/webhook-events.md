# Contract: Webhook events

## New event `desk` (FR-024, US9-8)

Selectable on repository, organization and system webhooks. Delivered with header `X-Gitea-Event: desk`. Not available as an Actions workflow trigger in 1.27.

```text
DeskPayload {
  action      string        // "request_created" | "request_replied" | "request_escalated"
  number      int64         // request number
  request     *Issue        // existing issue representation
  source      string        // "email" | "web_form"
  comment     *Comment      // request_replied only: the public reply
  escalation  *DeskEscalation // request_escalated only; see rest-api.md
  repository  *Repository
  sender      *User         // the account that acted, or the desk identity for unconfirmed customers
}
```

- `request_replied` fires for every public reply, from an agent or a customer.
- The payload carries no participant names or addresses; an integration that needs them reads them through the participants API as an agent (FR-021).
- Internal notes never produce a `desk` event.

## Existing events on requests

| Event | Requests |
|---|---|
| `issues`, `issue_assign`, `issue_label`, `issue_milestone` | Fire as for any issue of the repository |
| `issue_comment` | Fires for public replies. Never fires for internal notes: created, edited or deleted |
| Actions workflows on `issues` / `issue_comment` | Same rule as the webhooks above |

Request and reply content therefore reaches whatever a repository admin has subscribed to these events; the desk settings page says so next to the enable switch.
