# Policy Acknowledgements Validation Guide

This guide is for validating the implemented feature end to end. Run it against a disposable Outline workspace with a configured PostgreSQL database, Redis/Bull workers, email test delivery, and private file storage. Use a cloud Business/Enterprise workspace or a self-hosted workspace to exercise plan access.

## Prerequisites

1. Install repository dependencies with `yarn install`.
2. Configure the local environment for PostgreSQL, Redis, email capture, and file storage using the repository's existing development setup.
3. Apply migrations with `yarn db:migrate`.
4. Start the backend, frontend, cron, and worker services with `yarn dev:watch`.
5. Create a workspace with an administrator, a policy editor, two audience members, and a group manager. Create an active group, add one audience member, and create a published, non-template policy with one published nested document.

## Validate request setup and audience access

1. As the policy editor, open the policy action menu and configure an acknowledgement request for one user, one group, and Everyone. Enable nested document coverage, set a due date and message, and require a typed name.
2. Preview the audience and verify overlapping membership is counted once. Confirm that a selection over 10,000 is rejected before creation.
3. Submit the request. Verify the owner sees the audience count and an open request, and the request covers the root and nested document.
4. Sign in as a recipient who previously lacked access. Open both covered documents and verify the request appears, aggregate progress is visible, and the recipient sees only their own response status.
5. Attempt creation for a draft, template, archived document, and a document the requester cannot edit. Verify each attempt fails without creating a request. Attempt a second open request for a covered document and verify the existing open workflow remains unique.

## Validate app, email, and in-person responses

1. As an audience member, confirm the root document in Outline. Verify the recorded time, method, policy revision/version and content hash, and current progress update.
2. Submit again and verify the original response remains unchanged. Confirm the nested document separately and verify pack completion changes only after all covered documents have a response.
3. Open the emailed acknowledgement link in a signed-out browser. Verify the page GET does not record a response, then submit the required typed name and confirm. Reopen the link and verify the existing response is shown without mutation.
4. As a group manager, record an in-person response for an eligible group member and verify recorder and briefing date. Verify a manager outside the included group cannot record it. For an Everyone request, verify the manager can record only workspace users they are authorized to manage.
5. Import a sign-in sheet up to 2,000 rows. Include repeated emails, malformed rows, unknown users, and users outside the audience; verify each row result and that only eligible users receive one response. Verify a file over 2,000 rows is rejected before writes.

## Validate reporting, privacy, and lifecycle

1. As a normal audience member, open progress and verify it contains aggregates and the caller's own status but no other person's identity, method, or response time.
2. As the owner and as a workspace administrator, open current and previous round reports. Filter by status, group, and method, and verify the response details and per-document progress.
3. Change the audience, due date, and message. Add and remove group members and verify current-round membership reconciliation: new members are notified, unconfirmed leavers stop counting as outstanding, and confirmed leavers retain their response history.
4. Start a new round and verify prior responses remain in history while the full current audience becomes outstanding for the new round. Edit the policy without re-asking and verify responses do not reset.
5. Nudge outstanding recipients and verify confirmed and left recipients receive nothing. Close a request and verify no new response can be recorded and reminders/banners stop. Verify automatic closure 30 days after due date with controlled test time.
6. Attempt withdrawal before any responses and verify it leaves the active workflow. Attempt withdrawal after a response and verify the request is unchanged and remains closable.
7. Suspend or delete a recipient and archive or delete a covered document. Verify the recipient is marked as having left, is excluded from outstanding counts, and the report still contains response identity snapshots and policy version evidence.

## Validate reminders, settings, and exports

1. With controlled test time, verify reminder eligibility three days before the due date, on the due date, and every seven days afterward. Retry a queued delivery and verify the idempotency record prevents a second email on the same scheduled day.
2. Disable the workspace feature. Verify banners and reminder sends stop, existing requests and reports remain available to authorized users, and no request can be created or changed. Re-enable it and verify normal workflow resumes.
3. Request an evidence export. Verify the operation starts asynchronously, the requester receives a ready notification, and the downloadable ZIP contains an acknowledgement CSV with a row for each audience member in the selected round plus a policy PDF rendered at export time.
4. Compare CSV response details to the owner report. Verify each response row identifies the acknowledged version and that an unauthorized user cannot download the export.

## Focused automated validation

After implementation adds the collocated tests, run the relevant feature tests rather than the full monorepo suite:

```bash
yarn test server/commands/acknowledgementCreator.test.ts server/commands/acknowledgementResponder.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/queues/tasks/AcknowledgementReminderTask.test.ts server/queues/tasks/AcknowledgementEvidenceExportTask.test.ts
yarn test app/scenes/Acknowledgements/Acknowledgements.test.tsx
```

Expected result: all focused tests pass, including uniqueness and transaction cases, privacy/authorization boundaries, email-link idempotency, group reconciliation, reminder rechecks, row limits, and export contents. Test filenames above identify planned validation targets and are added during implementation; this planning step does not create test files or run commands.
