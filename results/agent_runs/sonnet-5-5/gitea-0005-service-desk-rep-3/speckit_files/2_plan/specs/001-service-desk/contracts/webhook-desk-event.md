# Contract: Webhooks

- New event `service_desk` (HookEventServiceDesk), selectable in repository webhook settings. Actions: `created`, `replied` (public replies only), `escalated`.
- Payload (all payload types get the general JSON form; chat integrations get a one-line summary):

```json
{
  "action": "created",
  "repository": { "...": "standard repo object" },
  "sender": { "...": "user or service identity" },
  "request": { "index": 12, "title": "...", "url": "...", "channel": "email", "reporter": {"name": "...", "email": "..."} },
  "escalation": { "repository": "owner/eng", "index": 7, "url": "..." }
}
```

- Generic `issues` and `issue_comment` events fire for desk requests but are never fired for internal notes (including mirrored escalation notes). Internal-note text never appears in any generic payload.
