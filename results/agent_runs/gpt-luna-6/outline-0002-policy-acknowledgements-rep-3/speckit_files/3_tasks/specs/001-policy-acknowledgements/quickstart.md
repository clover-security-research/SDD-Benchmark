# Quickstart: Policy Acknowledgements

## Prerequisites

- A local Outline development environment with PostgreSQL, Redis, the API, worker/cron services, and web client running.
- A workspace configured as Business or Enterprise in hosted mode, or any self-hosted edition.
- Active workspace users with member, viewer, or guest roles; at least one published, non-archived document.
- A mail capture/test configuration for request/reminder messages and export-ready notification.

## Validation scenarios

### Create request and grant read access

1. Sign in as a user with edit access to a published document.
2. Select users, groups, and/or everyone. Check the preview count before submitting.
3. Create a request without a due date; verify the displayed due date is 14 calendar days later.
4. Include nested documents and a recipient who cannot otherwise read one covered document.
5. Verify one request and its captured document scope, deduplicated recipient count, and read-only grants exist; draft/template/archived documents and non-editors are rejected; a second open request for a covered document is rejected.

### Confirm in app and by email

1. Open the To confirm view and a covered document as an outstanding recipient.
2. Confirm a request with and without typed-name requirement.
3. Open the email action as a recipient; load the link first with GET and verify no response is created. Submit confirmation and verify the page shows covered policy content.
4. Submit again, use a closed link, and use an old-round link after starting a new round. Verify idempotency, closed-request rejection, and current-round behavior.
5. Verify each response identifies recipient, covered document, round, revision ID, timestamp, method, and typed name when required.

### Group updates and in-person records

1. Add a member to an included group while the request is open; verify access, recipient projection, and initial email.
2. Remove an unconfirmed member and a confirmed member; verify only the former is removed from current eligibility and the latter remains reportable.
3. Record in-person responses for eligible group members as their manager. Import a sheet with valid, duplicate, unmatched, invalid-date, and over-limit rows; verify valid entries and per-row skipped/error results.

### Progress, privacy, reminders, and lifecycle

1. Open report as owner/admin and as an audience member. Verify owner/admin detail access and member-only own status plus aggregate counts.
2. Confirm while another client is viewing the report/document; verify websocket progress changes without reload.
3. Exercise filters and Nudge. Run the reminder task at before-due, due-date, weekly-overdue, and same-day duplicate times; verify confirmed/closed members do not receive reminders and max one reminder per recipient/request/day.
4. Close, automatically close, withdraw, disable, and re-enable requests. Verify closed reports remain accessible, withdrawal removes the request/evidence, and disabling only suppresses banners/reminders.

### Export and audit

1. Request an evidence export. Verify the owner sees a preparing state, then receives a download link after the background task completes.
2. Inspect ZIP contents: CSV fields, current audience row count/statuses, title and last-updated date, and a PDF for each covered policy rendered at export time.
3. Verify file download is private and authorized, failed export state is visible, and the closed request can generate a fresh export after a prior download expires.
4. Query workspace audit history for create/update/round/confirm/in-person/close/withdraw/export events. Verify audit payloads contain no capability token.

## Focused test commands

Run these after implementation; paths are expected feature test locations:

```bash
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/commands/acknowledgementCreator.test.ts
yarn test server/commands/acknowledgementResponder.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/AcknowledgementExportTask.test.ts
yarn test app/stores/AcknowledgementsStore.test.ts
```

Expected result: API and command tests pass against PostgreSQL fixtures, task tests prove worker idempotency and state rechecks, and store tests cover realtime update application and role-appropriate data presentation.
