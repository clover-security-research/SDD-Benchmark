# Quickstart: Validate Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Plan**: [plan.md](./plan.md) | **Contract**: [contracts/acknowledgement-requests-api.md](./contracts/acknowledgement-requests-api.md) | **Data model**: [data-model.md](./data-model.md)

This guide shows how to run the checks that prove the feature works, end to end, once it is implemented. It does not describe implementation.

## Prerequisites

- Node.js and Yarn as pinned by the repository. Use Yarn for all dependency commands.
- PostgreSQL and Redis running for the test and development environments, as configured in the repository's `.env` example.
- Dependencies installed: `yarn install`.
- Database migrated: `yarn db:migrate`, including the acknowledgement migration.
- For the evidence export: a PDF renderer available in the build (research R9). Without it, the export scenario below is expected to fail with the documented message.

## 1. Static checks

```bash
yarn tsc          # types, strict mode
yarn lint         # Oxlint
yarn format       # oxfmt; review the diff, do not commit unrelated changes
```

Expected: no type errors, no lint errors in new or changed files.

## 2. Focused unit and route tests

Run the feature's specs by file, which is preferred over running suites:

```bash
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/commands/acknowledgementAudienceResolver.test.ts
yarn test server/commands/acknowledgementRequestStarter.test.ts
yarn test server/commands/acknowledgementConfirmer.test.ts
yarn test server/commands/acknowledgementSignInSheetImporter.test.ts
yarn test server/queues/tasks/AcknowledgementRequestsCronTask.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/emails/templates/AcknowledgementRequestEmail.test.tsx
yarn test app/scenes/Document/components/AcknowledgementBanner.test.tsx
```

Expected outcomes that must hold, mapped to the spec:

| Check | Expected |
|-------|----------|
| Audience of two groups sharing one member | Count is distinct (acceptance 1.2) |
| Audience above 10,000 | Refused before any write (FR-041) |
| Start with no audience | 400, nothing created (acceptance 1.3) |
| Second request on the same document or a covered nested document | 409 naming the conflicting document (FR-004, FR-022) |
| Confirm without a required typed name | Refused, nothing recorded (FR-012) |
| Confirm twice in one round | One record; second call returns the existing one (FR-011) |
| Update or delete on an `acknowledgements` row, using the model and raw SQL | Rejected by the trigger; row unchanged (FR-033, SC-005) |
| Unknown or altered link token | Generic `link not valid`; no record; no request details (FR-013) |
| Link token after close | No record; page reports the request is closed (acceptance 3.6) |
| Cron run at 3 days before due, on due, and weekly | Each outstanding person receives one reminder per day at most; confirmed people receive none (FR-029, FR-030, SC-004) |
| Nudge on a day already reminded | That person is skipped; the count is returned (FR-029) |
| Cron past due plus 30 days | Request closes; reminders stop (FR-021) |
| Withdraw with one confirmation | 409 `close the request instead` (FR-020) |
| Report read by a regular member | 403; their own status only through `info` (FR-026) |
| Member removed from a group after confirming | Confirmation kept in the report (acceptance 10.2) |

## 3. Route checks against a running server

With the API running locally, the RPC endpoints can be exercised with an authenticated session as described in the repository's developer docs. The checks below use the contract names.

1. Sign in as a user with edit access to a published, non-template document who is not a workspace admin.
2. `acknowledgementRequests.audienceCount` with one group: expect the group's distinct member count.
3. `acknowledgementRequests.create` with that group, a due date, a message and `requireTypedName: true`: expect a request with `currentRound: 1` and `state: open`.
4. Sign in as a group member and call `acknowledgementRequests.info` for the document: expect the banner data and no other people's statuses.
5. Call `acknowledgementRequests.confirm` without a typed name: expect 400. With the name: expect `method: "app"` and `documentRevisionId` set.
6. Call `acknowledgementRequests.report` as the owner: expect one row per audience member, with `progress` such as `1 of N confirmed`.
7. Call `acknowledgementRequests.report` as a regular member: expect 403.
8. Call `acknowledgementRequests.askAgain`: expect `currentRound: 2`, every member outstanding, and round 1 confirmations still present in `previousRounds`.

## 4. Email link flow (no sign-in)

1. From the first email for a recipient, copy the `/acknowledge/<token>` link.
2. Open it in a private window on a phone-sized viewport. Expected: the landing page shows the first name, the owner message, the due date, and the full policy text read-only (FR-014).
3. Press Acknowledge. Expected: a confirmation with `method: "email"` is recorded for that recipient (FR-010), and the page reads that it was recorded.
4. Press the link again. Expected: `status: existing`, no new row.
5. Forward the link to another person and press Acknowledge. Expected: the record is still for the original recipient, method `email` (acceptance 3.8).
6. Alter one character of the token. Expected: generic `link not valid` with no request details (FR-013).

## 5. In-person and sign-in sheet

1. As a group manager of a group in the audience, record two people using the in-person action. Expected: method `in_person`, `recordedBy` set to the manager, `briefingDate` today (FR-017).
2. Upload a CSV with the header `email,date` and these rows: one valid member, one unknown email, one duplicate of the valid member, and one row for a workspace member outside the audience. Expected: one record, and skipped rows reported with reasons `no workspace member`, `duplicate email`, and `not in audience` (FR-016, edge case).
3. Upload a 2,001-row file. Expected: refused with a message about the 2,000-row limit (acceptance 6.4).

## 6. Realtime progress

1. Open the document as the owner, with the Report tab visible, and as a second member with the document open.
2. Confirm as a third person in another session.
3. Expected within 5 seconds (SC-003): progress updates on both screens without a reload. The second member sees only the counts, never names or statuses (FR-038).

## 7. Reminders and auto-close (time-controlled run)

The reminder rules run in the daily cron task. Advance the clock in the test environment rather than waiting for real days:

1. Create a request with a due date 3 days ahead. Run the cron task for each simulated day: `-3`, `0`, `+7`, `+14`.
2. Confirm one member after the first run. Expected: that member receives no further reminders; others receive one per day at most (SC-004).
3. Run the cron task at due date plus 30 days. Expected: the request is closed, the report and export remain available, and no reminders are sent (FR-021, acceptance 4.5).

## 8. Evidence export

1. As the owner, start `acknowledgementRequests.exportEvidence`. Expected: a `FileOperation` in `creating` state.
2. When the task completes, the owner receives an email with a download link.
3. Download the ZIP. Expected: `acknowledgements.csv` with one row per audience member of the current round and a header containing the document title and last-updated date; `policy.pdf` showing the document as it reads at export time (FR-027).
4. Edit the document, export again, and compare the PDF. Expected: the second PDF reflects the edit, and the earlier confirmations still show their original revision (acceptance 8.3, 7.5).
5. Without a PDF renderer in the build: expected 422 with the documented message at step 1, and no ZIP is produced.

## 9. Admin switch and plan gating

1. As a workspace admin, turn the acknowledgement preference off. Expected: banners hidden, link confirmation refused with a closed-feature message, reminders stop; report and export still work for owners and admins (FR-040).
2. On cloud, with a team without the Business or Enterprise entitlement: expected the action is refused. On self-hosted: expected the feature is available (FR-039).

## 10. Browser verification

For a full visual pass, use the `verify-outline` skill to launch an isolated instance, then drive the flows in sections 3 to 6 in a headless browser. Attach screenshots and traces as evidence.

## Completion criteria

The feature is ready for review when sections 1 and 2 pass, sections 3 to 7 pass in the test environment, and sections 8 and 9 pass or are explicitly reported as blocked by the PDF renderer (research R9).
