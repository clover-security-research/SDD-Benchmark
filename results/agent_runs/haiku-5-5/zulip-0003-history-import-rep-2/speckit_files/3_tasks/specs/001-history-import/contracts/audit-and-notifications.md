# Contract: Audit log entries and Notification Bot messages

## Audit log entries

Each entry is a `RealmAuditLog` row (`zerver/models/realm_audit_logs.py`) with
`realm`, `acting_user` (where a person acted), `event_time`, and
`extra_data` containing `history_import_id` and the summary counts (FR-043).

| Event type | When | Acting user | Extra data |
|------------|------|-------------|------------|
| `HISTORY_IMPORT_CREATED` | Import created | Creator | `history_import_id`, `source`, `archive_kind` |
| `HISTORY_IMPORT_SUBMITTED` | Submitted | Submitter | `history_import_id`, `excluded_channel_count`, `needs_approval` |
| `HISTORY_IMPORT_APPROVED` | Owner approves, or owner submits with no approval step | Approver (or creator for owner submission) | `history_import_id`, `scheduled_start` |
| `HISTORY_IMPORT_DECLINED` | Owner declines | Approver | `history_import_id` |
| `HISTORY_IMPORT_STARTED` | Run claims a slot | System (none) | `history_import_id` |
| `HISTORY_IMPORT_COMPLETED` | Run completes | System (none) | `history_import_id`, `channels_created`, `channels_merged`, `accounts_created`, `accounts_matched`, `messages_imported`, `files_imported`, `files_failed` |
| `HISTORY_IMPORT_FAILED` | Run fails | System (none) | `history_import_id`, `failure_reason` |
| `HISTORY_IMPORT_CANCELLED` | Owner cancels | Owner | `history_import_id` |

Event type values are added to `RealmAuditLog` after the current last value
(`REALM_DOMAIN_CHANGED = 219`); confirm the last value at implementation time.
No UI displays these in this feature; they appear in the existing audit log
views.

## Notification Bot direct messages

Sent with `internal_send_private_message` from the Notification Bot
(`get_system_bot` in `zerver/models/users.py`). Message text comes from a
translatable template in `zerver/actions/history_import.py`, with no
personal data in outbound content beyond the import summary.

| Recipient | Trigger | Content |
|-----------|---------|---------|
| Owners (all) | Non-owner submission | Preview summary, plus **Approve** and **Decline** links to the Import history page for this import (FR-010). |
| Import manager | Preview ready | Link to the Import history page (FR-007). |
| Import manager and all owners | Run completed | Channels created and merged; accounts created and matched; messages and files imported; files that could not be downloaded, listed (FR-041). |
| Import manager and all owners | Run failed | Failure statement and reason (FR-042). |

## Notes

- Approve and Decline links must require the owner to be logged in and to
  pass the approval check on the server (FR-010, FR-015). A link alone must not
  approve anything, so the links go to the page, not to a state-changing GET.
- The notification texts are not sent to the wider organization (spec
  Assumptions, open question 3).
- Notification messages must not appear in Mentions or create unread counts
  for anyone except the intended recipients. They are ordinary DMs from the
  system bot, so the existing rules apply. Tests cover the recipient list.
