# Quickstart: Validating Policy Acknowledgements

This guide shows that the feature works end to end. Field and endpoint details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

- The repository dependencies are installed (`yarn install`), and Postgres and Redis are running as for normal development.
- Migrations have been applied with `yarn db:migrate`. The new tables are listed in data-model.md.
- `POLICY_ACKNOWLEDGEMENTS_ENABLED` is unset or set to `true`, and SMTP is configured or the development mail log is used.
- The workspace has these test accounts:
  - **Owner**: a member who can edit the document but is not an admin.
  - **Admin**
  - **Reader A** and **Reader B**, both members of group **Nurses**.
  - **Manager M**: an admin of group **Nurses**.
  - **Outsider**: has read access to the document but is not in the audience.
  - **Guest G**

## Automated checks (run per file)

```bash
yarn test server/models/Acknowledgement.test.ts                  # immutability, unique per round
yarn test server/models/helpers/AcknowledgementTokenHelper.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/commands/acknowledgementRequestCreator.test.ts
yarn test server/commands/acknowledgementCreator.test.ts          # concurrency, version mismatch, typed name
yarn test server/commands/acknowledgementSheetImporter.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts
yarn test server/queues/processors/AcknowledgementsProcessor.test.ts
yarn test server/queues/processors/WebsocketsProcessor.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn tsc && yarn lint
```

**Expected**: every test passes. The privacy tests show that non-owner responses and websocket payloads contain no other person's data (SC-005).

## Manual scenarios

Start the app with `yarn dev:watch`, or use the `verify-outline` skill for an isolated instance.

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | As Owner, open a published document and choose ⋯ → **Request acknowledgement**. Pick group Nurses, keep the default due date, tick "Require typed name" and send. | The dialog shows a live count of 2. The banner appears for Reader A and B but not for Outsider, and both readers have a **To confirm** entry. The audit log has `acknowledgement_requests.create`. |
| 2 | US1-3 | Try to start a second request on the same document. | `409` and a link to the existing request. |
| 3 | US1-4/8 | As Reader A, press **I've read and understood** with an empty name, then type a name. In a second tab, as Owner, edit the text, then confirm again in Reader A's first tab. | The empty name is refused. After the Owner's edit, Reader A sees "policy changed — review"; after reviewing, the confirmation records the method In Outline and the new version hash. |
| 4 | US1-6, US3-2 | As Outsider, call `acknowledgementRequests.info` with the documentId, and watch the websocket frames while Reader A confirms. | Only aggregates are returned and no names appear. The progress count updates within 5 s. |
| 5 | US2 | Copy the **Acknowledge** URL for Reader B from the mail log. `curl` it with no cookies, then open it in a private browser window. | `curl` records nothing (check the `acknowledgements` table). The page shows the masked identity, the policy and Confirm. Confirming records the method From email. Opening the link again shows "You confirmed on…". |
| 6 | US2-5 | Change one character of the token. Use an earlier-round link after **Ask everyone again**. Turn the feature off and open a link. | Each case shows the same neutral "This link is no longer valid" message and no policy text. After about 20 bad attempts a 429 is returned. |
| 7 | US2-8 | Run the reminders task twice for the same slot, either through the `cron` API endpoint or by calling the task directly. | One delivery row per person and slot, at most one per day, and no email to anyone who has confirmed. |
| 8 | US3 | As Owner, open the **Report** tab, filter Method = From email and press **Export evidence**. | The rows match. An email arrives with a download link. The ZIP contains `evidence.csv`, the version files and `manifest.json`, as described in contracts/evidence-export.md. Reader A cannot download the file operation (403). |
| 9 | US3-6 | Set Reader A's typed name to `=HYPERLINK("x")` and export. | The CSV cell starts with `'`. |
| 10 | US4 | Run **Ask everyone again**, then **Close**. On a new request, choose **Withdraw**. | The round goes to 2 and round 1 appears under "Earlier rounds". Closing stops the banners. After withdrawal, the request is hidden from Owner, Admin still sees it with its confirmations, and access the request granted is revoked. |
| 11 | US5 | As Manager M, use **Record in person** for Reader A, for themselves, and for Outsider. Upload a CSV with valid, unknown, duplicate and future-date rows, then one with 2,001 rows. | Reader A's record is In person and recorded by Manager M. Recording for themselves gives `self`, and Outsider gives `out_of_scope`. Each CSV row is reported back. The 2,001-row sheet is rejected and nothing is recorded. |
| 12 | US6 | Add a new user to Nurses. Create a pack request on a parent document with 2 children and confirm 1 of them. | The new user joins the audience and gets a single email. The banner shows "1 of 3 documents confirmed" with a link to the next document. |
| 13 | US7 | As Admin, turn off Settings → General → Features → Policy acknowledgements, then turn it on again. Then, using the MCP `acknowledge_document` tool as Guest G (in the audience), confirm. | While off, banners, links and reminders stop. Turning it back on restores them unchanged. The MCP confirmation records the method Via integration. |
| 14 | Edge | Delete the document permanently, then export as Admin. Delete Reader A. | The acknowledgements and versions are still there. The export uses the stored versions. Reader A is shown as "Left the workspace" with their confirmation kept. |

## Done criteria

- Every scenario above gives the expected outcome.
- The automated checks pass.
- `SELECT … FROM acknowledgements` shows no row was updated: the trigger raises on any `UPDATE` attempt.
