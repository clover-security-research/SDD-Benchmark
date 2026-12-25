# Contract: Events, Notifications, Queue Events, Audit Log

## Server event `history_import`

Sent with `send_event_on_commit` to owners and members of `can_import_history_group` (same recipient helper pattern as `notify_realm_export`). Schema added to `zerver/lib/event_types.py` and `web/src/state_data.ts`/`server_events_dispatch.js` (zod).

```json
{"type": "history_import", "op": "update", "history_import": {<Import object, no preview unless changed>}}
```
`op`: `add | update | remove`. Initial state is included in `/register` as `history_imports` for qualifying users only (`fetch_event_types=["history_import"]`). Progress updates are throttled to ≤1/s per import.

Completion additionally sends `{"type": "realm", "op": "reload_hint"}`-style behavior via the existing client "reload" mechanism: web clients show the standard "reload to see imported history" banner (exact mechanism confirmed in implementation; no new event type if an existing one suffices).

## Notification Bot DMs (`internal_send_private_message`, translated with `override_language(realm.default_language)`)

| Trigger | Recipients | Content |
|---|---|---|
| Preview ready | import manager | link to the import page + one-line preview summary |
| Submit by non-owner | every **active** owner | preview summary (channels created/merged, people, estimated messages/files/date range), explicit list of role promotions and new owners/admins, **Approve / Decline** link `/#organization/history-import/<id>` (opens page; link changes nothing) |
| Approval arrives after scheduled time | import manager | explains it did not start; choose new time or start now |
| Decision | manager | approved/declined, by whom |
| Completed | manager + all owners | summary (channels created/merged, accounts created/matched, messages and files imported, files not downloaded) |
| Failed | manager + all owners | sanitized failure reason, what was already written, retry instructions |
| Expired (30 days) | manager | import cancelled and data deleted |

Message bodies never contain credentials or archive-link query strings.

## Queue events (RabbitMQ, queue `history_import`)

```json
{"type": "history_import_preview", "history_import_id": 12}
{"type": "history_import_run", "history_import_id": 12}
```
Events carry ids only (no secrets). Handlers are idempotent: preview recomputation is harmless; `run` re-reads status/checkpoint under `SELECT … FOR UPDATE` and ignores redeliveries for terminal imports (same defence as `import_slack_data`).

## Audit log (`RealmAuditLog`)

`HISTORY_IMPORT_{CREATED,SUBMITTED,APPROVED,DECLINED,STARTED,COMPLETED,FAILED,CANCELLED}` with `extra_data = {"history_import_id", …}`; `acting_user` = actor (None for scheduler/system). Approved/declined include approver. Completed/failed include summary counts. Account creation, role change and subscription rows written by the run use existing event types, `acting_user=None`, `extra_data["history_import_id"]`.

## Run logs

Logger `zulip.history_import`: phase start/end timings, converter warnings, per-file failures (`url without query`, reason). A redaction filter strips `Authorization` values, tokens, and `?query` from any logged URL.

## Analytics

`LoggingCountStat`s (`analytics/lib/counts.py`): `history_imports_started::day`, `history_imports_completed::day`, `history_import_messages::day` (RealmCount). Duration and failure reason are read from `RealmHistoryImport` (`date_started`, `date_completed`, `failure_reason`).
