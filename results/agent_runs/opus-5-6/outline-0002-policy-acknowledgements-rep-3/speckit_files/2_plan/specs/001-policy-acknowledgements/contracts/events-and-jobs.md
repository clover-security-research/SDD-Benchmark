# Contract: Events, live updates, jobs and emails

## Audit events

Added to `server/types.ts` and `EventHelper.AUDIT_EVENTS`. **Not** added to `ACTIVITY_EVENTS`.

| Event | Data |
|---|---|
| `acknowledgementRequests.create`, `.update` | Changed settings |
| `acknowledgementRequests.start_round` | `round` |
| `acknowledgementRequests.nudge` | `reminded` |
| `acknowledgementRequests.close`, `.withdraw` | `automatic` |
| `acknowledgementRequests.export` | `round` |
| `acknowledgements.create` | `method`, `requestId`, `round` |
| `acknowledgements.record_briefing` | `processed`, `requestId`, `round`, `briefingDate` |

All have `documentId`, `collectionId` and the actor. The actor is empty for automatic closing. `linkSecret`, typed names and message text are never included. Webhooks never deliver these events, also with a `*` subscription.

## Websocket event

```json
{ "event": "acknowledgementRequests.update",
  "id": "…", "documentIds": ["…"], "state": "open", "round": 1,
  "progress": { "confirmed": 213, "total": 260 } }
```

- Sent to the channels of every covered document (`getDocumentEventChannels`) when a request, its audience or its records change.
- It has no person in it. The actor is left out as well.
- It is also sent to `user-<id>` of the person concerned, so their banner and To confirm list update in other tabs.
- Clients refetch the request for their own status. An open report refetches at most every 2 seconds.

## Processor and tasks

| Name | Runs | Does |
|---|---|---|
| `AcknowledgementsProcessor` | `groups.add_user`, `groups.remove_user`, `groups.delete`, `users.create`, `users.invite`, `users.activate`, `users.suspend`, `users.delete`, `documents.add_user`, `documents.add_group`, `documents.move`, `documents.permanent_delete` | Finds affected open requests and schedules a reconcile. Updates `collectionId` and `documentTitle` |
| `ReconcileAcknowledgementAudienceTask` | After create, update, start round, and the events above | `audienceReconciler`, access in batches of 100 |
| `SendAcknowledgementEmailsTask` | From reconcile, nudge and reminders | Inserts deliveries and queues emails in batches of 100 |
| `ReconcileAcknowledgementsTask` | Hourly cron | Reconciles every open request, so access gained by any route is noticed within an hour |
| `ProcessAcknowledgementRequestsTask` | Hourly cron | Reminders, automatic closing, requeue of deliveries never queued |
| `CleanupAcknowledgementVersionsTask` | Daily cron | Deletes unused versions after 7 days |
| `ExportAcknowledgementsTask` | `createExport` | Builds the ZIP |

- Tasks take ids, not rows, and can be repeated without effect.
- Automatic closing runs for every workspace. Reminders and reconciling run only where the feature is available and the request is not paused.
- FR-010 needs the hourly schedule. The built-in cron service has it. An install that calls only the daily cron URL gets daily checks.

## Emails

| Template | To | Rule |
|---|---|---|
| `AcknowledgementRequestedEmail` | Recipients | Once per person and round |
| `AcknowledgementReminderEmail` | Outstanding recipients | Reminders and nudges, at most one per request and day |
| `AcknowledgementExportEmail` | Person who asked for the export | Ready or failed. Always sent |

- **Subject**: "Please confirm: {{title}} (due {{date}})". Reminders start with "Reminder:".
- **Body**: requester, message, due date, first 600 characters of the policy as plain text, **Open policy**, **Acknowledge**. The excerpt is left out when `PreviewsInEmails` is off.
- **`beforeSend`** returns `false` unless the delivery is unsent, the feature is available, the request is open and not paused, the round is current, and the person is a recipient who can open the documents. Reminders also need the person to be unconfirmed.
- There is no unsubscribe link, as these emails ignore personal settings (FR-038).
- A failed address does not stop others.

## In-app notifications

New `NotificationEventType` values `acknowledgements.requested` and `acknowledgements.reminder`, on by default. They respect personal settings, and `EmailsProcessor` ignores them because the emails above are separate. They are created together with the delivery, and archived when the person confirms or the request ends.

## Metrics

FR-051 is measured from stored data: requests per workspace and time to 90% from `acknowledgement_requests`, `_rounds` and `_recipients`; method share from `acknowledgements`; reminders per confirmation from `acknowledgement_deliveries`; exports from `file_operations`. `Metrics.increment` also counts created requests, confirmations by method, reminders and exports.
