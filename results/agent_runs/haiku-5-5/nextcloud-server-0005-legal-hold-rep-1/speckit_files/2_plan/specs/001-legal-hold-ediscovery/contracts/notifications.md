# Contract: notices, acknowledgements and reminders

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (D-6)

Notices are sent to notified custodians only (FR-010 to FR-012). Silent custodians receive nothing from the app: no notification, email or reminder, and no notice row is ever created for them (SC-005).

## When a notice is sent

| Trigger | Recipient | Channel | Timing |
|---------|-----------|---------|--------|
| A notified custodian is added to a case | The custodian | Nextcloud notification and email | Queued at once; target within 1 minute (SC-001) |
| A custodian's hold type changes from `silent` to `notified` | The custodian | Notification and email | Queued at once |
| Acknowledgement not received 14 days after the notice | The custodian | Notification and email (reminder) | Daily job at the scheduled time |
| Acknowledged, 90 days after the last acknowledgement | The custodian | Notification and email (reminder) | Daily job at the scheduled time |

A custodian on two notified cases receives one notice per case (FR-016). Each notice names its own case.

## Notification content

Nextcloud notification (`legal_hold` notifier):

- Subject: `You have been placed on a legal hold`
- Message: case name and matter number
- Primary action: `Acknowledge`, a link to the acknowledgement endpoint for this custodian and case (see [rest-api.md](./rest-api.md))
- Secondary action: none

Email (`IEMailTemplate` with the instance's mail settings, subject `Legal hold notice: <case name> (<matter number>)`):

1. Greeting with the custodian's display name.
2. The case name and matter number.
3. The hold notice text written by the case team for this case (FR-010). It is shown as written; the app adds nothing that could reveal other cases.
4. The Acknowledge link, which requires the custodian to be signed in or to confirm their identity through the normal Nextcloud login.
5. A line stating that the notice is sent to the custodian's account email address on record.

The notice text is stored in `legal_hold_notices.notice_text` at send time (see [../data-model.md](../data-model.md)), so the exact content can be proven later.

## Acknowledgement

- The custodian clicks Acknowledge in the notification or email link. The endpoint records `acknowledged_at` and writes `notice_acknowledged` to the case log.
- Only the custodian can acknowledge their own notice for that case. Any other caller gets the same `404` as for a missing case (FR-007).
- Acknowledging a silent custodian's case is refused, because silent custodians have no notice.

## Reminders

- Interval for unacknowledged notices: every 14 days (FR-011).
- Interval for acknowledged notices: every 90 days (FR-011).
- Reminders are sent on schedule regardless of out-of-office status. This follows the spec Assumptions (PRD open question 1) and is recorded as a deliberate decision; the reminder interval is admin-configurable (FR-044).
- Each reminder is recorded in the case log as `notice_sent` with `details.reminder = true`.

## Silent holds

- No notice, email, reminder or notification row is created for a silent custodian (FR-012, SC-005).
- The custodian sees no hold indication in Files, Deleted files, the notification area or any email. The hold indicator is the restricted system tag, which the custodian cannot see (research D-5).
- The case log still records the hold placement and release (US7 scenario 5).
- Tests assert, for each path above, that a silent custodian produces zero notices, zero emails and zero reminders.

## Failure handling

- If the mail server rejects an email, the notification is still created and the email is retried by the queued mail job; the failure is logged to the server log, not to the custodian.
- A failed notice never blocks adding the custodian or placing the hold. The hold is placed first, in the same transaction as the custodian row, and the notice is queued after it.
