# Contract: Webhook event `desk_request`

## Opt-in

A webhook receives anything about desk requests only when all of these hold:

1. It is a repository webhook of the desk repository. Organization, user, default and system webhooks never receive request content.
2. A repository admin switched on **Include Service Desk requests** for it (`desk_requests` in the stored event selection).

Then:

- the event `desk_request` is delivered if the webhook selects it or sends everything;
- the existing `issues`, `issue_comment`, `issue_assign`, `issue_label` and `issue_milestone` events are delivered for requests as for issues, with `is_desk_request: true` on the issue.

Internal notes are delivered only when **Include internal notes** (`desk_internal_notes`) is also on; their comment object has `internal: true`. Without it, a webhook gets no delivery for a note.

"Send everything" does not imply either switch. Workflows of Gitea Actions are never triggered by requests.

## Event

Header `X-Gitea-Event: desk_request` (and the compatible `X-Gogs-Event`, `X-GitHub-Event`).

```text
DeskRequestPayload {
  action      string        // "created" | "replied" | "escalated"
  request     DeskRequest   // see rest-api.md
  comment     Comment?      // "replied": the public message, from an agent or a participant
  from        string?       // "replied": "agent" | "customer"
  escalation  DeskEscalation? // "escalated"
  repository  Repository
  sender      User          // the agent, or the Service Desk identity for customer activity
}
```

- `created`: after intake by mail or form.
- `replied`: a public message was added. Internal notes do not raise this action; with the second switch they arrive as `issue_comment`.
- `escalated`: after an escalation was created.

## Chat-style webhook flavours

Slack, Discord, DingTalk, Telegram, Microsoft Teams, Feishu, Matrix and WeCom render one line and a link to the request for each action, for example "New desk request #412 in halvard/support". They include the title and no participant address. Packagist ignores the event.
