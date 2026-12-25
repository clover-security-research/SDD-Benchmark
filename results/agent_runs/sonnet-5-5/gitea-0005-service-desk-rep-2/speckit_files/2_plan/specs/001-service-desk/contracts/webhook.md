# Contract: `desk_request` webhook

New event type `desk_request` (`modules/webhook`), subscribable per repository, organization and system webhook, as other events are. Actions: `created`, `replied`, `escalated`.

Payload:

```json
{
  "action": "created | replied | escalated",
  "request": { "index": 12, "title": "...", "state": "open", "source": "email", "labels": [] },
  "repository": { },
  "sender": { },
  "reply": { "id": 0, "body": "..." },
  "escalation": { "repository": "owner/repo", "index": 3 }
}
```

- `reply` is present only for `replied` and carries a public reply, never an internal note.
- Reporter name and email are not included.
- Standard `issues` and `issue_comment` events for desk requests are delivered only to repository-level hooks of the desk repository. They never include internal notes. Organization and system hooks do not receive them.
