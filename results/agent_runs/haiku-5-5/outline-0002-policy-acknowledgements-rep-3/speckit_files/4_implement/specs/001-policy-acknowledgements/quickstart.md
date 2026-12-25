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

### Results (Phase 1, T001 to T005)

1. **Negative (plan D7 amended).** `Team.plan` in `server/models/Team.ts` always returns `PlanHelper.defaultPlan` (`Plan.Community`), and `Team.entitlements` derives from it. Nothing in this repository sets a team's plan, so no team (self-hosted or cloud) receives `PlanFeature.Acknowledgements` here. `PlanHelper` grants every `PlanFeature` to Business and Enterprise through `Object.values(PlanFeature)`, so the new enum value is included automatically. `teamHasEntitlement` (`server/policies/utils.ts`) only reads `team.entitlements`. Self-hosted availability depends on a plan source outside this repository.
2. **Negative (D6 holds).** `Team` has no time zone field or preference (`TeamPreference` has none). Reminders use the server default (UTC).
3. **Negative (plan wording corrected).** `ExportDocumentTreeTask` has no PDF renderer. It writes HTML (`HTMLZip`) or Markdown for every other format and only inlines images for PDF. The PDF branch is gated in `server/routes/api/documents/documents.ts` and `server/routes/api/revisions/revisions.ts` with `IncorrectEditionError("PDF export is not available in the community edition")`. The renderer is not in this repository. The evidence export (T054) therefore needs a PDF renderer from the enterprise edition or a new dependency, and this is raised for review.
4. **Confirmed.** `groups.add_user`, `groups.remove_user`, `users.suspend`, `users.delete`, `documents.archive`, and `documents.delete` are typed in `server/types.ts`. `CollaborationAuthorizationProcessor` (`server/queues/processors/CollaborationAuthorizationProcessor.ts`) lists all of them. Processors are discovered automatically by `requireDirectory` in `server/queues/processors/index.ts`, so a new processor file needs no manual registration.
5. **Confirmed.** Direct group access to a document is a `GroupMembership` row with `documentId` set and `sourceId` null. `groupMemberships.list` returns it, and `DocumentMemberList` (`app/components/Sharing/Document/DocumentMemberList.tsx`) renders it through `groupMemberships.inDocument(document.id)`. Inherited rows (`sourceId` set) are hidden from that list.

### Decision (Phase 5, T054): PDF pages in the evidence bundle

No PDF renderer exists in this repository, and the PDF path is gated to the enterprise edition (`IncorrectEditionError` in `server/routes/api/documents/documents.ts` and `server/routes/api/revisions/revisions.ts`). The evidence bundle therefore contains the CSV only. The CSV metadata block carries a `PDF` row that states the PDFs are not included, so the bundle says so rather than omitting them silently. `AcknowledgementEvidenceExportTask` has no PDF step, so the DT4 skip (deleted or archived documents omitted from the PDF bundle) has no code path yet. Their CSV rows are kept with the title snapshot. Product must confirm this before GA, and a PDF renderer must be added before the spec's PDF requirement (FR-032) is met.

### Walkthrough results (Phase N, T096 to T102)

Legend: **Test** means a named automated test passed in this run (`yarn test <file>`, one file at a time). **Read** means checked by reading the code only. **Not run** means not exercised. No browser run was made, so no screenshots or traces exist (quickstart section 17 was not captured).

Checks run in this phase: `yarn tsc` exit 0. `yarn lint` reports no errors in files this feature touched (two warnings remain: `app/scenes/Acknowledge/index.tsx` `set-state-in-effect`, which fires on the fetch on mount, and `app/scenes/Document/components/Notices.tsx` `Days`, which predates this feature). `oxfmt --check` is clean on all changed code files. All 14 files listed in quickstart section 3 pass when run one at a time, and every named test in section 3 is present.

- **5 Start a request.** Test: feature-off 404, plan 403, due date in the past refused, draft, template, and archived documents refused, 10,000 limit refused (`acknowledgements.test.ts`, `acknowledgementRequestCreator.test.ts`). Not run: the live count in the dialog and the banner text for members.
- **6 In-app confirmation.** Test: first and repeat confirmation, not-in-audience 403, closed 409, blank typed name 400 with no row (`acknowledgements.test.ts`, `acknowledgementConfirmer.test.ts`). Read: the report refresh event (`WebsocketsProcessor`). Not run: the 5-second SC-003 timing.
- **7 Email confirmation without sign-in.** Test: unknown token 404, closed state records nothing, disabled state records nothing, forwarded link records for the named person with the forwarder's details (`acknowledgements.test.ts`). Not run: the phone-sized page.
- **8 Group changes (US7).** Test: audience syncer (10 tests) and the audience processor (2 tests) cover add, remove, and the rule that a person who confirmed stays in the audience. Read: the sharing-panel entry for group access (research section 10). Not run: the sharing panel itself.
- **9 Plan gating.** Test: feature off 404 and plan missing 403 (REST and MCP). Read: the workspace preference gate (`requireAcknowledgementsAvailable`, `emailLink.ts`, reminder task, and email `beforeSend`, which this phase extended; the banner and the request action were also gated in this phase, and are not covered by a test). Known gap (a): no team receives the entitlement in this repository, so the plan check denies in practice. Self-hosted entitlement is not confirmed.
- **10 Reminders and closing.** Test: reminders (14 tests) cover the 3-day, due-date, and weekly points, at most one per person per day, no reminder to confirmed people, and nothing when the workspace preference is off. Auto-close (4 tests) closes the request and keeps the report.
- **11 Editing and rounds.** Test: round starter (7 tests) makes every active member outstanding and writes the audit event. Read: no processor starts a round or sends email on a document edit. Not run: the typo-fix case end to end.
- **12 Packs.** Test: creator snapshot and nested coverage, and pack progress in the presenter (`acknowledgementRequest.test.ts`). Not run: the "3 of 3" and "1 of 3" banner text.
- **13 Report visibility.** Test: a non-privileged reader sees no other person's names or emails (presenter test), and an audience member gets 403 on the report with no names leaked (route test). Not run: the owner's report page with 260 rows, or its filters.
- **14 In-person recording.** Test: an admin records ticked members, a ticked person outside the audience is refused and nothing changes, a 2,001-row sheet is rejected with the limit, matched, unmatched, and duplicate rows are handled, and a sheet without an email column is refused (route test, 72 tests in the file). Read: the group admin check. Not run: the UI dialog.
- **15 Evidence export.** Test: export queued for an owner, including a closed request, and the export task (4 tests). The CSV metadata carries a `PDF` row stating the PDFs are not included (known gap b). Not run: the ZIP download, and SC-007 timing on a 10,000-person request.
- **16 MCP.** Test: `acknowledgements_list_open` returns only requests the caller is in the audience of, `acknowledgements_get_status` hides other people's names and IDs, a blank typed name is refused and changes nothing, and the feature gates refuse each tool (`server/mcp/tools/acknowledgements.test.ts`, 11 tests). Read: `TeamPreference.MCP` is enforced once for every tool in `server/routes/mcp/index.ts`.

Findings from the retention tests (`server/models/AcknowledgementConfirmation.test.ts`):

- **Permanent delete of a covered document is refused.** `acknowledgement_requests.documentId` is a NO ACTION foreign key to `documents`, so `documentPermanentDeleter` fails with a `ForeignKeyConstraintError` while any request (open or closed) exists for the document. The test pins this current behaviour. Soft delete and archive work, and their confirmation rows are kept. No cascade was added, as instructed. A product decision is needed, for example to block permanent delete with a clear message, or to detach the request from the document.
- **User deletion is a soft delete.** `users` has `deletedAt`, so confirmations for a deleted user stay in place, and the `userId` NO ACTION foreign key is not reached.
