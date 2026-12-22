# Contract: Events, Notification Bot DMs, and audit log

**Feature**: `001-history-import` | **Covers**: FR-008, FR-012, FR-018, FR-030, FR-034 to FR-036

## Real-time events (`GET /events`)

These will be documented in `zerver/openapi/zulip.yaml`, with schemas in
`zerver/lib/event_types.py`, and checked by `zerver/tests/test_events.py`.
The pattern follows `realm_export` (`zerver/actions/realm_export.py`).

### `history_import`

Sent to all owners and members of `can_import_history_group`, computed
when the event is sent. The event is sent on commit with
`send_event_on_commit`.

```json
{"type": "history_import", "op": "add",    "history_import": HistoryImportObject}
{"type": "history_import", "op": "update", "history_import_id": 17, "data": {<changed fields of HistoryImportObject>}}
```

- `add`: sent when an import is created.
- `update`: sent on every status change, schedule or link change,
  exclusion change, and preview completion. Progress updates during a run
  are sent at most once every 10 seconds per import (FR-034).
- There is no `remove` op. Imports are never deleted through the API.

### `realm` / `update_dict`

`can_import_history_group` changes use the existing group-setting
`realm update_dict` event, with nothing special about this setting.

### Events caused by a run

Events are not sent for imported messages (FR-028, research R9). A run
sends the normal events for objects it creates or changes:

- `realm_user` / `add` for new accounts;
- `realm_user` / `update` for role changes, from `do_change_user_role`;
- `stream` / `create` for new channels;
- `subscription` / `add` and `peer_add` from `bulk_add_subscriptions`;
- `realm_emoji` / `update` if emoji were added.

None of these sends email, push notifications or Notification Bot
messages to the affected users.

## Notification Bot direct messages

The sender is `get_system_bot(settings.NOTIFICATION_BOT, realm.id)`,
through `internal_send_private_message`. Each message is translated into
the recipient's `default_language`. Every message links to
`/#organization/import-history/<id>`. No message contains credentials or
the archive URL.

| Trigger | Recipients | Content (summary) |
|---------|-----------|-------------------|
| Preview ready | creator | "The preview for your {source} import is ready," plus link. |
| Preview failed | creator | Failure reason, plus link. |
| Submitted by a non-owner (FR-012) | every active owner | Who submitted it, the source, schedule, and the preview summary: channels created and merged (with the "→" list, capped at 20), channels not merged and why, matched and new accounts, **every role raise by name** (capped at 20, then "and N more"), estimated messages, files, date range, warnings. Ends with "Review and approve or decline: link". |
| Approved | creator | Who approved it, and when it will start. |
| Declined | creator | Who declined it. |
| Cancelled | creator and all owners | Who cancelled it, or "automatically" with a reason (creator lost permission or was deactivated). |
| Link updated, archive changed | creator and all owners | "Approval was reset because the new link points to a different archive." |
| Failed (FR-018, US7 scenario 3, US8 scenario 3) | creator and all owners | Failure reason, for example "The archive no longer matches the preview", "The archive link has expired; use **Update link**", or "Messages dated after submission". |
| Completed (FR-035) | creator and all owners (one DM each, deduplicated if the creator is an owner) | Channels created and merged, accounts created and matched, roles raised (capped list), messages and files imported, number of files not downloaded (with the first 20 URLs and reasons, then a link to the full list). |

## Audit log (`RealmAuditLog`, FR-036)

| `event_type` | `acting_user` | `extra_data` |
|--------------|---------------|--------------|
| `HISTORY_IMPORT_CREATED` | creator | `{history_import_id, source, archive_kind}` |
| `HISTORY_IMPORT_SUBMITTED` | creator | `{history_import_id, preview_counts}` |
| `HISTORY_IMPORT_APPROVED` | approving owner (the creator for owner submissions) | `{history_import_id}` |
| `HISTORY_IMPORT_DECLINED` | declining owner | `{history_import_id}` |
| `HISTORY_IMPORT_LINK_UPDATED` | actor | `{history_import_id, archive_unchanged: bool}` |
| `HISTORY_IMPORT_SCHEDULE_CHANGED` | actor | `{history_import_id, old_value, new_value}` |
| `HISTORY_IMPORT_STARTED` | `null` (system) | `{history_import_id}` |
| `HISTORY_IMPORT_COMPLETED` | `null` | `{history_import_id, summary_counts}` |
| `HISTORY_IMPORT_FAILED` | `null` | `{history_import_id, failure_reason}` |
| `HISTORY_IMPORT_CANCELLED` | actor, or `null` if automatic | `{history_import_id, reason}` |

`USER_CREATED`, `USER_ROLE_CHANGED`, `CHANNEL_CREATED`,
`SUBSCRIPTION_CREATED` and `REALM_EMOJI_ADDED` entries written during a run
carry `extra_data.history_import_id` (FR-030).
