# Contract: Notices, case log and admin audit

## Hold notice and reminders (FR-011–014)

**Recipient**: the custodian, only when `hold_type = notified` and the case is open. Silent custodians receive nothing, from any channel (FR-013).

### Nextcloud notification (`INotification`)

| Field | Value |
|---|---|
| app | `legal_hold` |
| object | `custodian` / `<custodianId>` |
| subject | `hold_notice` or `hold_reminder` |
| subject params | `caseName`, `matterNumber`, `heldSince` (this custodian row's `added_at`) |
| message params | `noticeText` (plain text, never parsed as markup) |
| action | primary **Acknowledge**: `POST /ocs/v2.php/apps/legal_hold/api/v1/notices/<custodianId>/acknowledge` |
| link | `/apps/legal_hold/notice/<custodianId>` |

Rendered subject: "Legal hold notice: {caseName} ({matterNumber})". The message is the notice text followed by "You have been on hold for this case since {heldSince}." No other case is mentioned or counted (FR-014).

`Notifier::prepare()` throws `UnknownNotificationException` if the custodian row no longer exists, is silent, or the case is closed. Stale notifications are dismissed (`markProcessed`) when a custodian is removed, switched to silent, or the case closes.

### Email (`IMailer` + `IEMailTemplate`)

Subject: "Legal hold notice: {caseName} ({matterNumber})". Body: the heading, the case name, the matter number, the notice text added with `addBodyText()` (escaped plain text), and the held-since date. One button, **Acknowledge**, links to `/apps/legal_hold/notice/<custodianId>`. That page shows the notice and an Acknowledge button, and only works for the custodian themselves.

A send failure, a disabled account or a missing email address results in `notice_status = not_deliverable` and the case-log entry `notice.not_deliverable`. The custodian addition still succeeds.

### Schedule

- The first notice goes out synchronously after the custodian is added, or when the hold type changes from silent to notified (SC-002: under 1 minute).
- Reminders run hourly in `SendReminders`: every `reminder_interval_unack_days` (default 14) while unacknowledged, and every `reminder_interval_ack_days` (default 90) after acknowledgement, measured from the later of notice and last reminder.
- Out-of-office status is ignored.

## Case log actions (FR-042)

`lh_case_log.action` values. Subject type and subject in parentheses.

| Area | Actions |
|---|---|
| Case | `case.opened`, `case.updated`, `case.closed`, `case.handed_over` (user: new owner; details: previous owner) |
| Team | `member.added`, `member.removed` (user) |
| Custodians | `custodian.added`, `custodian.removed`, `custodian.hold_type_changed` (user; details: from/to) |
| Notices | `notice.sent`, `notice.not_deliverable`, `notice.reminded`, `notice.acknowledged` (user) |
| Search | `search.created`, `search.rerun`, `search.completed`, `search.deleted` (search) |
| Items | `item.opened`, `item.downloaded`, `item.unavailable`, `item.access_refused` (item ref, raw) |
| Tags | `tag.created`, `tag.deleted`, `item.tagged`, `item.untagged` (item ref; details: tag) |
| Exports | `export.created`, `export.completed`, `export.failed`, `export.downloaded`, `export.expired` (export) |
| Destinations | `destination.added`, `destination.changed`, `destination.removed`, `destination.tested` (destination; details: HTTP status, refused). Credentials are never included. |
| Delivery | `delivery.requested`, `delivery.attempted`, `delivery.succeeded`, `delivery.failed` (delivery; details: export, destination, status) |

The actor is the session user, or `system` for background jobs. Case deletion is not a case-log entry, because the case log is archived and removed (see below).

## Admin audit log (FR-043)

Each entry is emitted as `OCP\Log\Audit\CriticalActionPerformedEvent($message, $params, false, $operation)`:

| Operation | When | Params |
|---|---|---|
| `legal_hold.case.opened` | case opened | caseId, name, matterNumber, actor |
| `legal_hold.case.closed` | case closed | caseId, actor |
| `legal_hold.case.handed_over` | owner changed | caseId, from, to, actor |
| `legal_hold.case.deleted` | case deleted (after archive) | caseId, name, matterNumber, actor |
| `legal_hold.caselog.archived` | one per case-log row at deletion | caseId, time, actor, action, subjectType, subject |
| `legal_hold.custodian.added` | | caseId, uid, holdType, actor |
| `legal_hold.custodian.removed` | | caseId, uid, actor |
| `legal_hold.hold.placed` | account becomes held (first open case) | uid |
| `legal_hold.hold.released` | account no longer held by any open case | uid |
| `legal_hold.export.created` | | caseId, exportId, origin, actor |
| `legal_hold.delivery.succeeded` | | caseId, exportId, destinationId, destinationName, actor, time |
| `legal_hold.onprem_hosts.changed` | approved list changed | old, new, actor |
| `legal_hold.preservation.failed` | fail-closed block (FR-021) | uid, path, reason |

The audit messages include case names and user IDs. They are visible only to those with access to the audit log (instance admins).
