# Event Contract: Notifications, Activity and Audit

**Feature**: 001-access-requests | **Date**: 2026-12-24 | **Spec**: FR-016, FR-020, FR-024, FR-028, FR-033, FR-036

Each event is recorded in both the user-facing Activity feed (owner and deciders) and the admin audit
log. Audit entries use `CriticalActionPerformedEvent` with an operation id of the form
`app.entity.action` (verified in `lib/public/Log/Audit/CriticalActionPerformedEvent.php`).

## Events

| Event | Audit operation | Activity recipients | Notification / email | Recorded fields |
|---|---|---|---|---|
| Request created | `files_sharing.access_request.created` | Owner and deciders | Each decider: notification and email (FR-016) | requester type, identifier, file, requested level |
| Request superseded | `files_sharing.access_request.superseded` | Owner and deciders | None (deciders see only the new request, spec edge case) | requester, file |
| Approved by decider | `files_sharing.access_request.approved` | Owner and deciders | Requester: notification (local) or email (other) (FR-024) | requester, file, level decided, decider, resulting share |
| Declined by decider | `files_sharing.access_request.declined` | Owner and deciders | Requester: as above | requester, file, decider, note presence |
| Approved automatically | `files_sharing.access_request.auto_approved` | Owner and deciders; text "approved automatically (rule by [creator])" (FR-028) | Public requester: email with link (FR-029) | requester, file, rule creator, resulting share |
| Withdrawn | `files_sharing.access_request.withdrawn` | Owner and deciders | Deciders' open notifications dismissed (FR-033) | requester, file |
| Expired | `files_sharing.access_request.expired` | Owner and deciders | Requester: email (FR-032) | requester, file |
| Declined automatically (no decider, A-9) | `files_sharing.access_request.declined` with reason `no_decider` | Owner | Requester: email | requester, file |
| Rule added | `files_sharing.access_request.rule_added` | Folder deciders | None | folder, kind, value, creator |
| Rule removed | `files_sharing.access_request.rule_removed` | Folder deciders | None | folder, kind, value, remover |
| Share creation refused | `files_sharing.access_request.approval_refused` | Decider who tried | Decider: message with reason (FR-023) | request, reason |
| Admin settings changed | `files_sharing.access_request.settings_changed` | None (admin audit log only) | None | admin UID, changed keys |

Operation ids use only lower-case letters, digits and underscores, as the event constructor requires.

## Notifications (deciders)

- Notifier id: `files_sharing_access_request` (new `INotifier`).
- Subjects: `access_request_new`, `access_request_answered` (dismissal on decision or withdrawal, FR-020, FR-033).
- Parameters: requester name and avatar, message, requested level, item name and link. The link is the
  decider's signed link (R6) for email and the sidebar entry for the signed-in view.

## Email templates

- To deciders: new request, with three buttons: "Approve ({requested level})", "Approve (View)",
  "Decline". Each opens the confirmation page (R14). Shows requester name, avatar, message and level (FR-016).
- To the requester (email requesters): confirmation with the status link (US3 scenario 2), the decision
  with the share link (FR-024, US3 scenario 4), expiry notice (FR-032), auto-approval with the share
  link (FR-029).
- Email text is translatable. Templates are plain HTML plus text fallback, following
  `ShareByMailProvider::sendEmail`.

## Event listeners consumed

- Decider notification dismissal: the notifier subscribes to the decision and withdrawal events it
  emits itself, so no other app is affected.
- Share events (`ShareCreatedEvent`, `ShareDeletedEvent`): the feature does not consume them to change
  request state. A share deleted later does not reopen a request.

## Frontend consumers

AGENTS.md requires that every consumer of a component handles the events it emits. For this feature:

- The sidebar Requests section listens to decision and withdrawal changes and refreshes the pending list.
- The Files not-found view mounts the request card. After a successful request it shows the pending
  state (US1 scenario 2).
- The public request page does not subscribe to events; it reloads from the server after submission.
