# Quickstart: Policy Acknowledgements validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [rest-api.md](./contracts/rest-api.md), [mcp-tools.md](./contracts/mcp-tools.md), [events-and-email.md](./contracts/events-and-email.md) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It lists runnable checks and expected outcomes. Implementation details belong in `tasks.md`.

## Prerequisites

- Node.js and Yarn as declared in `package.json`. Dependencies installed with `yarn install`.
- PostgreSQL and Redis running locally (`docker compose` services from the repository, or the equivalents in the development docs).
- Environment: `ACKNOWLEDGEMENTS_ENABLED=true` (server setting, FR-041). Workspace preference "acknowledgements" on (default).
- A workspace with a Business or Enterprise entitlement for plan-gated checks. Self-hosted check is listed in step 9.
- Seed data: one published document with two nested child documents; three users (owner, member A, member B); one group containing A and B, with a group admin for the group in step 7.

## 1. Install and migrate

```bash
yarn install
yarn db:migrate
```

Expected: migration creates `acknowledgement_requests`, `acknowledgement_request_documents`, `acknowledgement_rounds`, `acknowledgement_audience_members`, and `acknowledgement_confirmations`, with the indexes listed in `data-model.md`. Running `yarn db:migrate` a second time changes nothing.

## 2. Type, lint, and format checks

```bash
yarn tsc
yarn lint
yarn format
```

Expected: no type errors; no lint errors; formatting unchanged.

## 3. Unit and integration tests

Run the test files the plan lists, one at a time (repository rule: avoid running all tests):

```bash
yarn test server/commands/acknowledgementRequestCreator.test.ts
yarn test server/commands/acknowledgementConfirmer.test.ts
yarn test server/commands/acknowledgementRequestUpdater.test.ts
yarn test server/commands/acknowledgementRoundStarter.test.ts
yarn test server/commands/acknowledgementRequestCloser.test.ts
yarn test server/commands/acknowledgementAudienceSyncer.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/AcknowledgementAutoCloseTask.test.ts
yarn test server/queues/tasks/AcknowledgementEvidenceExportTask.test.ts
yarn test server/emails/templates/AcknowledgementRequestEmail.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test shared/utils/csv.test.ts
```

Expected: all pass. The following must be covered by named tests (not only by the file list above):

- Two concurrent confirmations for the same person, document, and round produce exactly one row, and both calls return the same result (SC-004).
- A second confirmation returns the existing row and creates no new record (US1 scenario 4).
- Confirmation with a typed name that is blank or spaces is refused and leaves the request and confirmations unchanged (FR-045).
- Starting a second open request for a document is refused, and two concurrent starts yield one open request.
- Reminder task sends at most one reminder per person per day, sends none to confirmed people, and sends at the 3-day, due-date, and weekly points (FR-022, FR-023).
- Email template `beforeSend` returns false and does not call the mailer for a confirmed, removed, or closed-request recipient.
- Presenter for a non-privileged reader contains no other people's names or statuses (SC-006).
- Sign-in sheet with 2,001 rows is rejected with a message stating the limit (US6 scenario 3).
- Withdrawn confirmations are excluded from every report, banner, and count (FR-031).

## 4. Database checks

After step 1, against the local database:

```sql
-- Partial unique index: only one open request per document
\d acknowledgement_requests
-- Unique confirmation per person, document, and round
\d acknowledgement_confirmations
```

Expected: `acknowledgement_requests` has a partial unique index on `documentId` where `status = 'open'`. `acknowledgement_confirmations` has a unique index on `(roundId, documentId, userId)`, and no foreign key cascades to `documents` or `users`.

## 5. Start a request (US1 scenario 1; SC-001)

1. Sign in as the owner. Open the published document.
2. Choose the request action. Select member A and the group that contains B. The live count shows 2.
3. Keep the default due date (14 days). Add a message. Save.

Expected: the banner appears for A and B with the due date and message. Each sees the request in "To confirm". The owner's report shows 2 outstanding. Audit log contains `acknowledgements.create`. Time taken is under 2 minutes (SC-001).

Negative checks:

- Due date in the past is refused with a message, and no request is created (FR-044).
- A draft, a template, and an archived document refuse requests with a clear message (edge case).
- An audience over 10,000 is refused with a message stating the limit (edge case).

## 6. In-app confirmation (US1 scenario 2)

1. Sign in as member A. Open the document.
2. Press "I've read and understood".

Expected: confirmation recorded with method "in app", time, latest revision id, IP address, and user agent. The banner shows the confirmation date. Owner's report updates within 5 seconds without a reload (SC-003).

## 7. Email confirmation without sign-in (US2; SC-002)

1. Trigger the first email (from step 5) and open the link on a signed-out phone-sized browser.
2. Tap "Acknowledge".

Expected: the page shows member B's first name and full policy text. The confirmation is recorded with method "email" for B only. Repeat tap returns the existing record. The email link works from a forwarded copy too, recording for B with the forwarding browser's IP address and user agent (US2 scenario 6).

Inert-link checks: after closing the request, the same link shows the "no response needed" notice with the policy and records nothing (US2 scenario 5).

## 8. Group changes and audience (US7)

1. Add a new member C to the group. Expected: C joins the audience, receives the first email, and can open the covered document (access visible in the sharing panel).
2. Remove member B (who has not confirmed) from the group. Expected: B is removed from the audience and no longer receives reminders.
3. Remove A after A has confirmed. Expected: A stays in the audience and the confirmation stays on record.

## 9. Plan gating and rollout

- With the feature disabled by `ACKNOWLEDGEMENTS_ENABLED=false`: no banner, no reminders, email links show the feature-off notice and record nothing, and all data remains (FR-040, FR-041).
- With the workspace preference turned off: same behavior as above for that workspace.
- Plan check: a workspace without the entitlement sees the feature refused (`403`). Self-hosted check: confirm the self-hosted edition receives the entitlement (plan D7). Record the result against plan decision D7 before tasks are written.

## 10. Reminders and closing (US4; US7 scenario 5)

Run the cron task against seeded data (test helper, not production scheduling):

- Set `dueAt` so that the 3-day point is today. Run the reminder task. Expected: each outstanding person gets one reminder; confirmed people get none.
- Run the task a second time the same day. Expected: no second reminder to the same person (FR-023).
- Set `dueAt` to 31 days ago and run the auto-close task. Expected: request closes; banners and reminders stop; report and export remain (FR-025).

## 11. Editing and rounds (US4 scenarios 3 and 4)

1. Edit the covered document (typo fix). Expected: no new round, no emails, existing confirmations unchanged (SC-009).
2. Press "Ask everyone again". Expected: new round, every audience member outstanding, first email sent again, earlier responses under "Earlier rounds".

## 12. Packs (US5)

1. Start a request with "covers nested documents" on the parent with two children (three documents total).
2. Confirm all three as member A. Expected: the banner shows "3 of 3 documents confirmed" on each covered document, and the report shows A as confirmed.
3. Confirm only the parent as member B. Expected: banner shows "1 of 3", and B is not confirmed overall; the report shows per-document status (FR-035).

## 13. Report visibility (US3 scenario 3; SC-006)

- As member A (not owner or admin), open the document and the report URL. Expected: only A's status and the overall progress count are visible. Names and other statuses are absent, in the UI and in the API response.
- As the owner, open the report. Expected: 260-person style list (use a seeded list) shows "N of M confirmed", one row per person per document, with status, response time, method, recorded-by, typed name, IP, and browser. Filters for status, group, and method show only matching rows.

## 14. In-person recording (US6)

1. As a group admin of a group in the audience, tick two audience members and save. Expected: both recorded with method "in person", recorded-by set to the admin, briefing date today.
2. Upload a sign-in sheet CSV with one valid email, one unknown email, and one duplicate. Expected: valid row recorded, unknown row reported and skipped, duplicate recorded once.
3. As a user who is not a group admin of a group in the audience, try to record. Expected: refused.

## 15. Evidence export (US3 scenario 5; SC-008)

1. As the owner, choose "Export evidence". Expected: request returns quickly; owner receives the notification with a download link when ready.
2. Download the ZIP. Expected: CSV with leading rows for document title and last-updated date, then one row per audience member per covered document with revision confirmed; PDF per covered document as it reads at the time of export.
3. Verify that each confirmation row's revision matches a revision of the document in the database (SC-008).

Expected limit check: a 10,000-person request exports within 15 minutes (SC-007). Measure on a staging instance; record the time.

## 16. MCP (FR-042)

With an MCP client connected and `TeamPreference.MCP` on:

- `acknowledgements_list_open` returns only requests where the user is in the audience.
- `acknowledgements_get_status` returns only the caller's status and progress.
- `acknowledgements_confirm` with a blank typed name where required is refused and changes nothing.

## 17. Browser proof (optional, recommended)

Use the repository's `verify-outline` skill to start an isolated instance and capture screenshots and traces for steps 5 to 8. Attach the artifacts to the implementation review.

## 18. Verification items to close before tasks are written

These come from the plan's decisions and must be checked against the code (not assumed):

1. How self-hosted editions receive `PlanFeature.Acknowledgements` (plan D7). Read `shared/utils/PlanHelper.ts` and the team entitlement computation.
2. Whether the team model exposes a time zone for reminder timing (plan D6). If not, use the server default.
3. The exact PDF rendering function used by `ExportDocumentTreeTask` for `FileOperationFormat.PDF` (research §3).
4. The exact event and processor registration points for `groups.add_user`, `groups.remove_user`, `users.suspend`, `users.delete`, and `documents.archive` / `documents.delete`.
5. Whether the document membership path (research §10) creates a sharing-panel entry that the sharing panel displays for group-sourced access.

Record each result in the implementation notes. Any negative result changes the plan and is re-reviewed before tasks.
