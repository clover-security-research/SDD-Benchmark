# Contract: Events, Notifications, Audit Log and Queue Payloads

**Feature**: `001-history-import-existing-org` | **Plan**: [../plan.md](../plan.md)

## 1. Real-time event `history_import`

Defined in `zerver/lib/event_types.py` (Pydantic `BaseEvent` subclass),
checked in `zerver/lib/event_schema.py`, documented under `/events` in
`zerver/openapi/zulip.yaml`, and handled in
`web/src/server_events_dispatch.js`.

```json
{"type": "history_import", "op": "update", "history_import": { "...": "serialized HistoryImport without archive_url, preview, summary" }}
```

- **Sent when**: Every status transition, plus throttled progress updates
  while `running` (≤ 1 every 5 s).
- **Recipients**: Active owners, plus active non-guest members (recursive) of
  `realm.can_import_history_group`, computed at send time. Sent with
  `send_event_on_commit`.
- **Clients**: Clients refetch `GET /realm/history_imports/{id}` when they
  need the preview or summary.
- **After `completed`**: A `web_reload_client` event
  (`immediate=False`) goes to all realm users, so open clients pick up
  history that was inserted without message events (research R5).

## 2. Notification Bot direct messages

All DMs are sent with `internal_send_private_message(sender=get_system_bot(settings.NOTIFICATION_BOT, realm.id), recipient_user=…)`,
each one rendered in the recipient's `default_language` with
`override_language`. They **never** include archive links, credentials or
full email addresses (FR-008, FR-009). Links point at
`/#organization/history-imports/<id>`.

| Trigger | Recipients | Content (English source strings, translatable) |
|---|---|---|
| Preview ready | Creator | "The preview for your {source} history import is ready. [Review import]({link})" |
| Preview failed | Creator | "Your {source} history import couldn't be previewed: {reason}. [View import]({link})" |
| Submitted by non-owner (FR-014) | Every active owner | "@_**{creator}** wants to import history from {source} into this organization. **Preview**: {channels_created} new channels, {channels_merged} merged into existing channels, {people_matched} people matched, {people_new} new accounts, {role_changes} role changes, about {messages} messages from {start} to {end}. [Review and approve]({link})" |
| Approved / declined | Creator | "@_**{owner}** approved your {source} history import. It will start {when}." / "…declined your {source} history import." |
| Fingerprint mismatch at run start | Creator + active owners | "Your {source} history import didn't start because the archive is different from the one that was previewed. It needs a new preview and approval. [View import]({link})" |
| Completed (FR-037) | Creator + every active owner at send time | "Your {source} history import is complete: {channels_created} channels created, {channels_merged} merged; {accounts_created} accounts created, {accounts_matched} matched; {role_changes} role changes; {messages} messages and {files} files imported. {files_failed} files couldn't be downloaded. [View details]({link})" |
| Failed | Creator + every active owner | "Your {source} history import failed: {reason}. [View import]({link})" |

## 3. Audit log entries (FR-038)

`RealmAuditLog(realm=…, event_type=AuditLogEventType.HISTORY_IMPORT_*, acting_user=…, event_time=…, extra_data=…)`

| Event type | `acting_user` | `extra_data` |
|---|---|---|
| `HISTORY_IMPORT_CREATED` | creator | `{"history_import_id", "source", "archive_type"}` |
| `HISTORY_IMPORT_SUBMITTED` | submitter | `{"history_import_id", "start_mode", "scheduled_start_time"}` |
| `HISTORY_IMPORT_APPROVED` | owner | `{"history_import_id", "auto_approved": bool}` |
| `HISTORY_IMPORT_DECLINED` | owner | `{"history_import_id"}` |
| `HISTORY_IMPORT_STARTED` | `None` | `{"history_import_id", "run_attempt"}` |
| `HISTORY_IMPORT_COMPLETED` | `None` | `{"history_import_id", ...summary counts (no file list)}` |
| `HISTORY_IMPORT_FAILED` | `None` | `{"history_import_id", "failure_code"}` |
| `HISTORY_IMPORT_CANCELLED` | canceller | `{"history_import_id"}` |

Account creation and role changes write their usual `USER_CREATED`,
`USER_DEACTIVATED` and `USER_ROLE_CHANGED` entries through
`do_create_user`, `do_deactivate_user` and `do_change_user_role`. Channel
creation and subscriptions write `CHANNEL_CREATED` and
`SUBSCRIPTION_CREATED`. None of these entries include archive URLs or
credentials.

## 4. Queue payloads

Payloads contain **IDs only**, never secrets.

| Queue | Payload | Consumer |
|---|---|---|
| `deferred_work_high_latency` (or `deferred_work` when the dedicated queue isn't configured, through `high_latency_queue_name()`) | `{"type": "history_import_preview", "history_import_id": 12}` | `zerver.lib.history_import.preview.run_preview` |
| `history_import` (new) | `{"history_import_id": 12, "run_attempt": 3}` | `HistoryImportWorker` → `zerver.lib.history_import.run.run_history_import` |

The worker drops the event (logged at info level) if the row's `run_attempt`
differs or its status isn't `queued`/`running`.

## 5. Logging

Logger `zulip.history_import`. Lines always include `history_import_id` and
`realm.string_id`. URLs appear only as `archive_url_redacted` or
`url_redacted`. Tests assert that the token and the full signed URL don't
appear in captured log output.
