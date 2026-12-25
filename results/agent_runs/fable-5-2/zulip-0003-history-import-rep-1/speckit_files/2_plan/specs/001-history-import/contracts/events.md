# Contract: Events and Notifications

**Feature**: `001-history-import`

## `history_import` event

Sent when an import's status, phase, progress or schedule changes.

```json
{"type": "history_import", "op": "update", "history_import": { … }}
```

- **Recipients**: active human owners and members of
  `can_import_history_group` (excluding guests and bots), computed when the
  event is sent. Nobody else receives it.
- **Payload**: the `history_import` object from
  [rest-api.md](./rest-api.md), serialised for a non-creator import manager
  (host only, no link), without the plan. Clients that need the plan or the
  full link fetch the detail endpoint.
- Progress updates during a run are rate-limited to one event every few
  seconds per import.
- The event is registered in `zerver/lib/event_types.py` and
  `zerver/lib/event_schema.py`, has no effect on register state in
  `zerver/lib/events.py` (imports are fetched on demand), and is covered in
  `zerver/tests/test_events.py`.

## Existing events produced by a run

Created accounts, created channels, subscriptions and approved role changes
produce the events those actions already send (`realm_user`, `stream`,
`subscription`, …). Imported messages, reactions and uploads produce **no**
events, notifications or unread changes.

## `realm` event

`can_import_history_group` changes are delivered in the existing
`realm` / `update_dict` event.

## Notification Bot direct messages

Sent with the existing internal direct-message helpers, in each recipient's
language. Archive-derived names appear only through the inert-text helper
(research R16); messages mostly carry counts.

| When | To | Contains |
|------|----|----------|
| Preview ready or failed | Creator | Link to the import's page; failure reason if any. |
| Submitted by a non-owner | Every active owner | Preview summary counts, number of sensitive changes awaiting a decision, link to the import's page. |
| Returned for approval (FR-026, FR-027) | Creator and owners | Which check failed, link. |
| Declined or cancelled | Creator | |
| Completed | Creator and owners | Channels created and merged, accounts created and matched, roles changed, messages and files imported, files not downloaded, people not subscribed under the access rules. |
| Failed | Creator and owners | Phase, coarse reason, what was already written, how to retry. |

The link is `/#organization/history-import/<id>`. It opens the settings
page; it performs no action.
