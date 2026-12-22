# Quickstart: Validating Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Plan**: [plan.md](./plan.md)

This guide lists runnable scenarios that prove the feature works end to end. It does not contain implementation code.
Endpoint shapes are in [contracts/api.md](./contracts/api.md) and [contracts/email-link.md](./contracts/email-link.md),
entities in [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as pinned in `package.json`, plus Docker for Postgres and Redis (or local services).
- `yarn install` (the new dependency `pdfkit` is added in this feature).
- `.env` with `SECRET_KEY`, `URL`, SMTP settings (or the development mail catcher) and `POLICY_ACKNOWLEDGEMENTS_ENABLED=true` (the default).
- `yarn db:migrate` to apply the new `acknowledgement_*` migrations and the `notifications.acknowledgementRequestId` column.

## Automated checks

Run the focused test files (`AGENTS.md`: prefer single files):

```bash
yarn test server/models/AcknowledgementResponse.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/routes/api/acknowledgementLinks/acknowledgementLinks.test.ts
yarn test server/utils/AcknowledgementLinkHelper.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts
yarn test server/queues/processors/AcknowledgementAudienceProcessor.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test shared/utils/csv.test.ts
yarn tsc && yarn lint
```

Expected: all pass. Each scenario below maps to at least one test case named after its scenario id.

## Scenarios

Set up a workspace with an admin **Priya** (owner), members **Ana** and **Ben**, a guest **Gus**, a group **Clinic A**
with **Mia** as *Group admin* and Ana and Ben as members, and a published document **Information Security Policy** (ISP)
in a collection everyone can read except Gus.

| # | Steps | Expected outcome | Spec |
|---|---|---|---|
| Q1 | As Priya open ISP → **Request acknowledgement** → audience: Clinic A + Ben, due default, send | The dialog showed "2 people" before sending (Ben is counted once). The request is created. Ana and Ben see the banner. Progress shows "0 of 2 confirmed" | US1-1, FR-003/004 |
| Q2 | Try to request on a draft, a template and an archived document, and as a read-only user. Call `acknowledgementRequests.create` directly | The action is hidden. The API returns 400/403 | US1-2, FR-001 |
| Q3 | Fire two concurrent `create` calls on ISP | Exactly one succeeds. The other returns 400 with `existingRequestId` | US1-3, FR-002 |
| Q4 | As Ana press **I've read and understood** | One response with method `in_app`, IP, user agent and a version snapshot whose fingerprint matches the loaded one. The banner reads "You confirmed on <date>". Priya's progress becomes "1 of 2" live in under 5 s | US1-6, FR-014, SC-007 |
| Q5 | As Ben, load ISP. Priya edits a word and the edit is saved. Ben confirms | 409 `version_changed`. No response. The banner asks Ben to review, and confirming again succeeds against the new fingerprint | US1-7, FR-015 |
| Q6 | As Ana, confirm again from a second tab | `created: false`. Still one row | US1-8, FR-017 |
| Q7 | As Ben, call `acknowledgementRequests.info`, `.list`, `.report` and listen on the socket | Only progress and Ben's own status. `.report` returns 403. Socket payloads contain no user ids, names or methods | US1-9, US3-2/3, FR-038/039 |
| Q8 | Call `acknowledgements.confirm` with an API key and through MCP | 401. There is no MCP confirm tool | FR-016 |
| Q9 | Open the Acknowledge link from Ben's email (mail catcher) in a private window. Issue a plain `curl` GET of the link | The GET records nothing. The page says "You are confirming as Ben …". Pressing **Confirm** records a response with method `email` | US2-1/2/3, SC-005 |
| Q10 | Tamper with one character of the token. Use an old-round link after **Ask everyone again**. Use a link after Ben is removed, after close and after withdraw. Turn the feature off | Every case shows the identical "This link is no longer valid" page with **Open policy** and no policy text | US2-5/6, FR-023 |
| Q11 | Hit `acknowledgementLinks.info` 40 times in 1 minute | 429 after the limit | FR-025 |
| Q12 | Run `AcknowledgementRemindersTask` with the clock at due−3, due, due+7 and twice on the same day, and **Nudge** on a reminder day | Exactly one email per slot. Never two reminder or nudge emails to one person on one day. None after confirming | US2-7, FR-027, SC-006 |
| Q13 | As Mia, open **Record in person**. The picker lists Ana and Ben (if outstanding) but not Mia. Record Ana. Upload a CSV with valid, unknown, out-of-group, already-confirmed, future-date, duplicate and own rows | Ana gets method `in_person` with recorder Mia. Each invalid row is reported with its reason. Upload a 2,001-row CSV or another user's attachment → rejected, nothing recorded | US4, FR-031–034 |
| Q14 | As Ben (a regular group member), call `acknowledgements.recordInPerson` | 403 | US4-6 |
| Q15 | Add Gus as owner Priya (who can manage sharing). Repeat as an editor without sharing rights | Priya: the dialog says "1 person will be given view access (1 guest)", Gus gets a Read membership attributed to Priya in the sharing panel, and no "shared with you" email. Editor: sending is blocked and lists Gus | US7-1/2, FR-010/011 |
| Q16 | Withdraw the request | Banners and links stop. Gus's request-only membership is removed (unless it was changed through sharing). Responses remain and the request is visible to Priya as Withdrawn | US5-6, US7-4, FR-012/046 |
| Q17 | **Ask everyone again** | Round 2. Everyone is outstanding and gets a new email. Round 1 rows appear under "Earlier rounds". Round 1 links are invalid | US5-2, FR-036 |
| Q18 | Add a user to Clinic A while the request is open, then remove an unconfirmed and a confirmed member from the group | The new member is added and emailed. The unconfirmed person leaves the audience. The confirmed person stays Confirmed | US5-4, FR-007 |
| Q19 | Suspend Ben | Report shows "Left the workspace". Ben is excluded from the denominator and his link is invalid | US3-4, FR-023 |
| Q20 | Archive ISP during an open request. Separately, run auto-close at due+31 days | The request closes (`document_archived` / `expired`) and responses are kept | US5-5/7, FR-030 |
| Q21 | Request with **cover nested documents** on a handbook with two children. Confirm one child | Banner "1 of 3 documents confirmed" with a link to the next. The person is still Outstanding until all three are confirmed. A child added later is not covered | US6, FR-008 |
| Q22 | **Export evidence** after responses on two different versions, with a user named `=HYPERLINK(...)` | An email with a sign-in-protected link. The ZIP has `acknowledgements.csv` (the name is neutralised with a leading `'`), one PDF per referenced version plus `current/` PDFs, and each row's `version_file` exists in the ZIP | US3-6/7/8, FR-040–043 |
| Q23 | As a reader without `manage`, try to download the evidence FileOperation | 403 | FR-040 |
| Q24 | Seed a 10,000-member request (script in the test factory) and export | Completes in ≤ 10 min. Memory stays flat because the export streams | SC-008 |
| Q25 | Try to update or destroy a response through the model, and permanently delete the document and the user | Model hooks throw. After the deletes the responses still exist with name and email snapshots and the version snapshot | FR-044/045, SC-004 |
| Q26 | Admin turns off **Policy acknowledgements** in Settings → Details | Banners, To confirm entries, reminders and links stop, and actions return 403. Turning it back on restores everything | FR-048 |
| Q27 | Check the admin audit log | Events for create, update, confirm (with method), record in person (with count), new round, close, withdraw and export | FR-047 |

## Manual UI check (optional)

Use the `verify-outline` skill to launch an isolated instance and drive Q1, Q4, Q9 and Q22 in a headless browser, capturing
screenshots of the banner, the Report tab and the public confirmation page on a mobile viewport (SC-001).
