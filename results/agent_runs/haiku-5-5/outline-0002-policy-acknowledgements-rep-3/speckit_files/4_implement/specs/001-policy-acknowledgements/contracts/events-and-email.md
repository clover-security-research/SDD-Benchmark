# Contract: audit events, realtime updates, notifications, and email

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **REST contract**: [rest-api.md](./rest-api.md)

## Audit events (FR-038)

Written to the `events` table (the workspace audit log) by the commands, with `name`, `teamId`, `actorId`, `modelId` (request id), and `data` (changed fields or counts; never typed names, IP addresses, or email addresses in `data`).

| Event name | Written by | When |
|---|---|---|
| `acknowledgements.create` | creator | Request started; data includes audience count by source |
| `acknowledgements.update` | updater | Audience, due date, or message changed; data lists changed fields |
| `acknowledgements.confirm` | confirmer | Each confirmation; data includes `method`, `roundId`, `documentId` |
| `acknowledgements.record_in_person` | confirmer | In-person recording; data includes count and briefing date |
| `acknowledgements.new_round` | round starter | New round started |
| `acknowledgements.nudge` | reminder/nudge command | Nudge sent; data includes recipient count |
| `acknowledgements.reminder` | reminders task | Each reminder batch; data includes count and schedule point |
| `acknowledgements.close` | closer | Owner close or auto-close (data `auto: true` when automatic) |
| `acknowledgements.withdraw` | closer | Withdrawal; data includes audience count and retained response count |
| `acknowledgements.export` | export starter | Export requested; data includes file operation id |
| `acknowledgements.audience_sync` | audience syncer | Member added or removed by group or user change |

The names are added to the `Event` union in `server/types.ts`. Each event name is a literal, typed as the `Event` union requires.

## Realtime updates (SC-003)

Processed by `server/queues/processors/WebsocketsProcessor.ts` and emitted to the document channel for the affected document, and to the team channel for "To confirm" lists.

| Realtime event | Channel | Payload (entities) |
|---|---|---|
| `acknowledgements.create`, `.update`, `.close`, `.withdraw`, `.new_round` | document, team | Presented request (viewer-neutral fields only) |
| `acknowledgements.confirm` | document | `{ requestId, documentId, progress }` without names. Named rows go only to privileged clients (see below) |
| `acknowledgements.report_row` | privileged clients on that request | Updated report row (owners and admins) |

Clients that are not privileged never receive names, emails, or per-person statuses (FR-030, SC-006). The server emits the privileged row event to a separate room joined only by owners and workspace admins on request. Progress counts are sent to all document viewers.

Frontend stores update in place from these events and do not reload the page (US3 scenario 2).

## Notifications

- **Type**: new `NotificationEventType` value `acknowledgements.request` in `shared/types/notifications.ts`.
- **Created for**: each outstanding audience member on request start, when they are added to an open request, and on a new round.
- **Delivery**: in-app notification follows the user's in-app and chat notification settings via `NotificationSettingsHelper` (spec assumption). The email is always sent (FR-043) and is not controlled by those settings.
- **Creation**: through the existing notification path after commit, non-fatal (AGENTS.md rule for afterCommit scheduling).

## Email templates

### AcknowledgementRequestEmail

Used for the first email (FR-015), reminders (FR-022), nudges (FR-024), and new-round emails (FR-020). Same template and link for all of them (FR-015).

- **Contents**: owner's message (if any), due date, short excerpt of the policy (first lines of the document text in the document's language, per spec assumption), "Open policy" action (`/doc/<slug>`), and "Acknowledge" action (`/acknowledge/<token>`).
- **Language**: the document's language, no localisation in this release (spec assumption). Email chrome strings use the recipient's language through the existing `BaseEmail` translation.
- **Guard (`beforeSend`)**: reloads the request and the audience row. Returns false, and the mailer is not called, when the request is closed or withdrawn, the person is removed from the audience, the person is suspended or deleted, or the person has already confirmed in the current round. Tests call the template's send path directly and assert the mailer is not called for an unsubscribed or confirmed recipient (AGENTS.md rule).
- **Link safety**: the token is random and single-purpose; the page shows only the recipient's first name and the policy (FR-013, FR-014).

### Existing emails reused

- **ExportSuccessEmail** and **ExportFailureEmail** (`server/emails/templates/`) notify the owner when an evidence export is ready or failed (FR-032).

## Email page contract (public route)

- Route `/acknowledge/:token` in `app/`, outside authentication, lazy loaded.
- Calls `acknowledgements.emailLink.info`, then `acknowledgements.emailLink.confirm` on the "Acknowledge" button.
- Shows first name, confirmation message, read-only policy text rendered with the shared renderer, and a notice when no response is needed or the feature is off.
- Never shows other people's data.
