# Webhook contract

New event `desk_request` (`HookEventDeskRequest`), selectable in webhook settings of the desk repository. Fires on `created`, `replied`, `escalated`.

```json
{
  "action": "created | replied | escalated",
  "request": {"index": 12, "title": "...", "state": "open", "source": "email", "html_url": "..."},
  "repository": {"...": "standard repository payload"},
  "sender": {"...": "agent or desk identity"},
  "escalation": {"repository": "owner/eng", "issue_index": 7}
}
```

Rules: `replied` includes public replies only. Internal notes never appear in any payload. Reporter name and address appear only for repository webhooks (configured by agents/admins); existing issue and issue_comment events on desk repositories follow the visibility policy.
