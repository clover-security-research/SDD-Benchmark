# Contract: Sent-time message order

Public API changes, documented in `zerver/openapi/zulip.yaml` with a `ZF-` changelog fragment. They ship before the import itself. Rationale: [research R1](../research.md).

## `POST /register`

- `realm_has_imported_history` (boolean): whether the organization contains imported messages, so that message ID order may differ from sent-time order.
- Sent as a `realm`/`update` event when it changes. It only changes from `false` to `true`.

## `GET /messages`

| Parameter | Values | Default |
|---|---|---|
| `message_order` | `"id"`, `"sent_time"` | `"id"` |

With `sent_time`:

- Messages are ordered by `(date_sent_us, id)` ascending. `num_before`, `num_after`, `found_oldest`, `found_newest`, `history_limited`, `oldest`, `newest`, `first_unread` and `date` all refer to that order.
- A numeric `anchor` is still a message ID. If the caller can access that message, its position is used. Otherwise the position is that of the newest accessible, non-imported message with a lower ID. The response does not reveal that an inaccessible message exists or when it was sent.
- In an organization without imported history, the server may use ID order.

The response adds `message_order`, the order actually used. Clients must not merge pages fetched in different orders.

## Message objects

All message objects, including `message` events, gain `date_sent_us`: sent time in microseconds since the epoch (integer). `timestamp` is unchanged.

## Topics and recent direct messages

`GET /users/me/{stream_id}/topics` and `recent_private_conversations` in `/register`:

- In an organization with imported history, `max_id` / `max_message_id` is the ID of the latest message *by sent time*, and entries are listed most recent first.
- Clients should use list order and must not sort by these IDs when `realm_has_imported_history` is true.

## Moving messages

`propagate_mode=change_later` applies to messages later than the given one by sent time when the organization has imported history.

## Compatibility

- Clients that do not send `message_order` get correct and complete results in ID order, so imported messages appear after existing ones. Mobile and terminal clients need to adopt the parameter.
- Message IDs never change. Links and stored IDs remain valid.
