# Contract: Message Order

Applies where `Realm.message_history_version > 0`. Elsewhere, `sent_time` and `message_id` both use today's ID ordering and queries. Rationale is in [research.md](../research.md#r1-showing-old-and-new-messages-in-sent-time-order-fr-034-sc-010).

## Order key

`(date_sent, id)`, ascending. Server code gets it only from `zerver/lib/message_order.py`; web code only from `web/src/message_order.ts`.

## API changes

| Where | Change |
|---|---|
| `GET /messages` | New `message_order`: `message_id` (default) or `sent_time` |
| `POST /messages/flags/narrow` | Same parameter |
| `GET /users/me/{stream_id}/topics` | Same parameter. With `sent_time`, topics are sorted by latest sent time, `max_id` is that message's ID, and `max_timestamp_us` is added |
| Message objects, including events | New `timestamp_us`, microseconds since the epoch. `timestamp` is unchanged |
| `POST /register` | New `realm_message_history_version`; `recent_private_conversations` entries gain `max_timestamp_us` |
| `realm` update event | `message_history_version` |

## `GET /messages` with `sent_time`

1. Messages are returned in ascending order key.
2. `num_before` and `num_after` count messages before and after the anchor in that order.
3. If the anchor message exists in the realm **and the user can access it**, its key is the anchor position. Otherwise the position is that of the accessible message with the nearest ID, so an inaccessible message's date is not revealed.
4. `oldest`, `newest` and `first_unread` mean first, last and first unread in that order. `date` means the first message at or after that time.
5. `found_oldest`, `found_newest`, `history_limited` and `include_anchor` keep their meaning in the new order.
6. Consecutive pages, each anchored on the previous page's last message with `include_anchor=false`, return every message exactly once, including messages with identical `date_sent`.
7. The history limit hides messages before the boundary key, not below a message ID.

Moving "this and later messages" (`change_later`) uses the order key in affected organizations, for all clients, so that the messages moved match what sent-time views show. Legacy clients should be tested for this.

## Web app

- Comparison: `timestamp_us`, then `id`. Locally echoed messages sort after all server messages until acknowledged, regardless of the local clock.
- `MessageListData` looks up a message's key by ID instead of comparing IDs. IDs remain the selection and DOM identity.
- Latest-message tracking for topics, direct messages, recent conversations and recent senders stores a key.
- Live messages may land slightly before the end of a list, so the interior insertion path must be correct.
- When `message_history_version` changes, the client reloads through the existing `reload` module, which staggers clients and preserves compose state.

## Compatibility

Clients that do not send the parameter keep consistent ID-ordered pages, with imported messages after existing ones. Mobile and terminal clients need their own releases.
