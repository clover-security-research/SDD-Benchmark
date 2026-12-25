# Contract: Events, Initial State and Push

## `held_messages` (sender only)

| `op` | Fields |
|---|---|
| `add`, `update` | `held_message`: the sender view from [api.md](api.md#sender) |
| `remove` | `held_message_id`, `reason`: `approved`, `withdrawn` or `dismissed` |

On approval the ordinary `message` event is sent in the same commit. Rejection and expiry are an `update`.

## `review_queue` (people with current access)

| `op` | Fields |
|---|---|
| `add`, `update` | `held_message_id`, `version`, `is_awaiting` |
| `remove` | `held_message_id` |

There is deliberately no content, sender, channel or topic. Clients fetch the item. When access ends for one person, such as the previous claimer after a hand-off, only that person gets `remove`. `is_awaiting` is false for a recipient who cannot decide on the item.

## `POST /register`

| Key | Content |
|---|---|
| `held_messages` | As `GET /held_messages` |
| `review_queue` | `is_reviewer`, `items`: list of `{held_message_id, version, is_awaiting}` |
| `max_pending_held_messages` | Server limit |
| `show_message_review_suggestion` | For the administrator banner |

`is_reviewer` is true if the user reviews a channel whose policy is on or that has pending messages, or holds a claim. The sidebar count is the number of items with `is_awaiting`.

Clients refetch the `review_queue` state after changes to their own role, group membership or subscriptions, or to a channel's privacy or review settings.

## Mobile push

```json
{
  "type": "review_queue", "realm_url": "https://example.zulipchat.com", "user_id": 11,
  "pending_count": 3, "channels": [{"name": "help", "count": 3}]
}
```

No message content, topic or sender. Sent at most once every 10 minutes per reviewer.
