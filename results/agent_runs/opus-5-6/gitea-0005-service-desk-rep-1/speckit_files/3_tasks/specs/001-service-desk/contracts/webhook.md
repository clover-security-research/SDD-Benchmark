# Contract: Webhooks

## Event `desk_request`

Listed as **Service Desk request** in the webhook form, for repository, organization, user and system webhooks. Off by default, and **not** included in "All events". In the API it is the event name `desk_request`.

| `action` | Sent when |
|----------|-----------|
| `created` | A request is created |
| `replied` | A public message is added, by a participant or an agent |
| `escalated` | A request is escalated |

```json
{
  "action": "replied",
  "issue": { "number": 412, "title": "Update stalls at 80%", "desk_request": true },
  "comment": { "body": "It works again, thank you." },
  "source": "email",
  "repository": { "full_name": "halvard/support" },
  "sender": { "login": "halvard-desk" }
}
```

- `issue`, `comment`, `repository` and `sender` are the existing payload objects, shortened here.
- `comment` is present only for `replied`.
- `source` is the source of the message for `created` and `replied`; agents' replies use `agent`.
- `escalated` adds `escalation` with `repository`, `number` and `public`.

## Existing events

For a request, `issues`, `issue_assign`, `issue_label`, `issue_milestone` and `issue_comment` are sent only to a webhook that has that event **and** `desk_request` selected. A webhook set to "All events" gets none of them.

For ordinary issues nothing changes. An escalated issue is an ordinary issue of its own repository.

## Never in a payload

- Internal notes, including mirrored comments, and their edits or deletion. They cause no delivery.
- Reporter and CC addresses, and the reporter's name as a separate field. A verified author's user object uses the account's no-reply address.
- Reply addresses.

Text that a customer writes in a message is part of the message and is delivered. The webhook form says so next to the event.

Chat formats (Slack, Discord, Telegram, Teams, Matrix, Feishu, DingTalk, WeCom) send a one-line summary with title and link, without message text. Packagist ignores the event.
