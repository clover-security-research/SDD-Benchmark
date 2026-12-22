# Contract: Notifications, email, case log actions, admin audit

## In-app notification (notified holds only)

- `app`: `legal_hold`. `object`: `custodian` / `<custodianId>`. `user`: custodian uid.
- Subjects: `hold_notice`, `hold_reminder`.
- Parameters: `caseName`, `matterNumber`, `noticeText`. Nothing else, so no other case's data or dates can leak (FR-023).
- Rich subject: "Legal hold notice: {case} ({matter})". The message is the notice text (plain).
- Action: **Acknowledge**, primary, `POST` `/ocs/v2.php/apps/legal_hold/api/v1/notices/{custodianId}/acknowledge`.
- The `Notifier` throws `UnknownNotificationException` when the row is released, silent or already acknowledged (for `hold_notice`), so stale notifications disappear. Acknowledging marks the custodian's notifications for that object as processed (`IManager::markProcessed`).
- On release or a switch to silent, the notifications for the object are removed.

## Email

Sent with `IMailer::createEMailTemplate('legal_hold.Notice')`. It has a heading, the case name, the matter number, the notice text (escaped) and an "Acknowledge" button that links to `/apps/legal_hold/notices/{custodianId}`, a small page that shows the notice and performs the acknowledge `POST` for the logged-in custodian. Accounts without an email address get only the in-app notification, and `notice_error = no_email` is recorded so the team can see it.

## Case log `action` values (FR-044)

`case_opened, case_updated, member_added, member_removed, ownership_handed_over, custodian_added, custodian_removed, hold_type_changed, notice_sent, notice_reminded, notice_acknowledged, notice_failed, search_run, result_set_deleted, item_opened, item_downloaded, tag_created, tag_deleted, tag_applied, tag_removed, export_created, export_downloaded, export_expired, destination_added, destination_changed, destination_removed, connection_tested, delivery_started, delivery_succeeded, delivery_failed, case_closed`

## Admin audit (FR-045)

Dispatched as `OCP\Log\Audit\CriticalActionPerformedEvent` and logged by `admin_audit`:

| Event | Message template | Params |
|---|---|---|
| case opened | `Legal hold case "%s" (%s, id %s) opened by %s` | name, matter, id, actor |
| case closed | `Legal hold case id %s closed by %s` | id, actor |
| case deleted | `Legal hold case id %s ("%s", %s) deleted by %s` | id, name, matter, actor |
| hand-over | `Legal hold case id %s handed over from %s to %s by %s` | id, from, to, actor |
| custodian added / removed | `Custodian %s added to / removed from legal hold case id %s by %s` | uid, id, actor |
| hold placed / released | `Legal hold placed on / released from account %s (case id %s)` | uid, id |
| export created | `Legal hold export id %s created in case id %s by %s (%s items)` | export, id, actor, count |
| delivery | `Legal hold export id %s delivery to destination id %s: %s` | export, dest, status |
