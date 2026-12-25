# Contract: Webhook event `desk_request`

**Feature**: `001-service-desk` | **Traces**: FR-039, FR-040

## Event

Event name: `desk_request` (new `HookEventType` in `modules/webhook/type.go`, added to `AllEvents()` and to the webhook settings form).

Fires when:

| `action` | When |
|---|---|
| `created` | A request is created from email or the web form (FR-002, FR-023). |
| `replied` | A public reply is added, by an agent or by a customer. |
| `escalated` | A request is escalated to an issue (FR-016). |

Existing `issues` and `issue_comment` events fire for desk requests as for any issue (FR-040). The `desk_request` event is additional.

## Payload

Follows the existing issue payload shape. The new fields are:

```json
{
  "action": "created | replied | escalated",
  "source": "email | web",
  "issue": { "...": "standard issue payload" },
  "repository": { "...": "standard repository payload" },
  "reporter": { "email": "string", "name": "string", "user": "user payload or null" },
  "escalation": { "repository": "owner/repo", "issue_index": 0, "issue_url": "string" }
}
```

- `escalation` is present only for `action = escalated`.
- `reporter.user` is present only when the reporter is a registered account (FR-004).
- Internal notes never appear in `replied` payloads; `replied` is for public replies only (FR-025).

## Compatibility

Adding an event does not change existing payloads. Webhooks not subscribed to `desk_request` are unaffected.
