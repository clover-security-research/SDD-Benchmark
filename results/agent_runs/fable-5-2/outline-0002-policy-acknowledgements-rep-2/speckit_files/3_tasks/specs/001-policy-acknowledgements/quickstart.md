# Quickstart: Validating Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide lists the runs that prove the feature works end to end. It is a validation guide. Shapes and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md) and are not repeated here.

## Prerequisites

- Node.js as required by `package.json` `engines`, Yarn, Docker.
- A `.env` based on `.env.sample`, with SMTP pointed at a local mail catcher so emails can be read.
- `ACKNOWLEDGEMENTS_ENABLED` unset or `true`.

## Setup

```bash
make up                 # Postgres and Redis through docker-compose, then the dev servers
# or, step by step:
yarn install
yarn db:migrate
yarn dev:watch
```

Seed a workspace with:

- an admin (**Admin**),
- a member who can edit the policy's collection but is not an admin (**Owner**),
- three members (**Ana**, **Ben**, **Cy**) and a guest (**Gus**),
- a group **Ward 4** containing Ana, Ben and Cy, with Ana as group admin,
- a published document **Code of Conduct** in a collection that Ana, Ben and Cy can read and Gus cannot,
- a published document **Handbook** with three published nested documents.

## Automated checks

Run the specific files for the area you changed. Do not run the whole suite.

```bash
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/acknowledge.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/models/AcknowledgementResponse.test.ts
yarn test server/commands/acknowledgementConfirmer.test.ts
yarn test server/commands/acknowledgementInPersonRecorder.test.ts
yarn test server/queues/tasks/AcknowledgementReminderTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts
yarn test server/queues/processors/AcknowledgementAudienceProcessor.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test app/stores/AcknowledgementRequestsStore.test.ts

yarn tsc
yarn lint
yarn format
```

Expected: all pass, with no type or lint errors.

## Scenario 1: Request and confirm in the app (story 1, MVP)

1. As **Owner**, open Code of Conduct → **Request acknowledgement**. Pick Ward 4, keep the default due date, add a message, send.
2. The dialog showed "3 people" and "0 will be given access" before sending.
3. As **Ana**, open the document. The banner names Owner, shows the message and due date and **I’ve read and understood**. The sidebar shows **To confirm** with 1.
4. Press the button.

**Expected**: the banner shows the time Ana confirmed. To confirm disappears. Progress reads "1 of 3 confirmed". As Ben, the banner still asks. A second press by Ana (or a repeated API call) records nothing new. As a member outside Ward 4, the banner shows progress and no button, and `acknowledgementRequests.confirm` returns `403`.

Also check: Request acknowledgement is unavailable on a draft, a template, an archived document and a document that already has an open request, and `acknowledgementRequests.create` refuses each with the code in [contracts/api.md](./contracts/api.md#acknowledgementrequestscreate-w).

## Scenario 2: Report and privacy (story 2)

1. As **Owner**, open the **Report** tab. Three rows: Ana confirmed with method, time and device, Ben and Cy outstanding.
2. As **Ben**, call each of: `acknowledgementRequests.info`, `.list` with `documentId`, `.responses`, `.recordable`, the MCP tools, and watch the websocket while Cy confirms in another browser.

**Expected**: Ben receives counts and his own status only. `.responses` returns `403`. No websocket frame contains Cy's id, name or response. The count in Ben's banner changes within 5 seconds without a reload. Owner's Report shows Cy's new row without a reload.

3. Suspend Ben as **Admin**. In the Report Ben shows as **Left the workspace** and the outstanding count drops by one.
4. As **Owner**, press **Nudge** twice.

**Expected**: each outstanding active person gets one reminder. The second press reports everyone as skipped.

## Scenario 3: Acknowledge from the email (story 3)

1. Open the request email sent to **Cy** in the mail catcher. It has the message, due date, an excerpt of at most 600 characters, **Open policy**, **Acknowledge**, and the sentence that the link is personal.
2. Fetch the Acknowledge link with `curl` ten times, and with `curl -I`.

**Expected**: no response row exists for Cy. No `Set-Cookie` header. Headers match [contracts/acknowledge-page.md](./contracts/acknowledge-page.md#headers-on-every-response).

3. Open the link in a private browser window. The page says whose acknowledgement it is and shows the full text. Press the button.

**Expected**: "Thanks, Cy. Your acknowledgement was recorded." The Report shows Cy confirmed with method Email. Reloading the link shows the confirmed page and records nothing.

4. Change one character of the token, and separately use a random token.

**Expected**: both return the same inactive page, byte for byte (`diff` of the two bodies is empty).

5. Close the request, then open Ana's link. Reopen a new request, suspend a recipient, and open their link.

**Expected**: the same inactive page each time, with no policy text.

6. Edit the document after loading the page and before pressing the button.

**Expected**: the page reloads with the current text and a note. Nothing is recorded until the person confirms the current text.

## Scenario 4: Evidence export (story 4)

1. Start a request for Ana and Ben. Ana confirms. Edit the document. Ben confirms.
2. As **Owner**, choose **Export evidence**. Wait for the email and download.

**Expected**: the ZIP matches [contracts/export.md](./contracts/export.md). Ana's and Ben's rows have different `version_id` values, and `versions/` holds both texts. `policy.pdf` opens and shows the current text.

3. As **Admin**, and as another editor, request the same download URL.

**Expected**: refused. Remove Owner's edit access and retry as Owner: refused.

4. Permanently delete the document as **Admin**, then read the request's report as Admin and fetch a version as Ana.

**Expected**: all responses are present and unchanged. Ana can still read the text she acknowledged.

## Scenario 5: In-person recording (story 5)

1. As **Ana** (group admin of Ward 4), open the request → **Record in person**. The list shows Ben and Cy only, with their status. Tick Ben, save.

**Expected**: Ben is "In person, recorded by Ana Ruiz" with today's date. Ben receives a notification and an email saying who recorded it.

2. Call `record_in_person` as Ana with: her own id, a member outside Ward 4, a date tomorrow, a date before the round started.

**Expected**: each is skipped with the reason in the contract. Nothing is recorded for them.

3. Upload a CSV with a header `email,date`, Cy's address, an unknown address and an address of a member outside Ward 4.

**Expected**: Cy is recorded. The other two rows are skipped with the same reason, `not_recordable`, and their row numbers.

4. Upload a CSV of 2,001 rows, a CSV without an `email` column, and reference an attachment uploaded by someone else.

**Expected**: each is rejected as a whole. No responses are created.

5. Repeat step 1 on a request sent to **Everyone**.

**Expected**: Ana still sees and can record only Ward 4 members.

## Scenario 6: Access rules (FR-008 to FR-013)

1. As **Owner** (who can manage sharing on Code of Conduct), start a request that includes **Gus**. The dialog says 1 person will be given access.

**Expected**: after sending, Gus has a view-only share visible in the document's sharing panel, attributed to Owner. Gus cannot edit.

2. Withdraw the request before anyone responds.

**Expected**: Gus's share is gone. The request is gone.

3. As an editor who can edit the document but cannot manage its sharing, try the same request.

**Expected**: the dialog shows that 1 person cannot open the document and offers to send only to people who already can, or cancel. No share is created in either case. Calling `create` with `accessMode: "grant"` returns `403 cannot_grant_access`.

4. Repeat step 3 with a pack whose nested documents the editor cannot share.

**Expected**: no share is created on any covered document.

## Scenario 7: Lifecycle (story 6)

| Action | Expected |
|---|---|
| Edit the document while a request is open | No new round, no response changes |
| **Ask everyone again**, twice quickly | Exactly one new round. Everyone outstanding. First email re-sent once. Earlier responses under **Earlier rounds** |
| Add a person to Ward 4 | They join the audience and get the first email |
| Remove an unresponded person from Ward 4 | They leave the audience. A responded person stays in the report |
| **Close request** | Banner and To confirm gone, links inactive, report and export still available, a new request can be started |
| Set the due date 31 days in the past in the database and run the auto-close task | Request closed with reason expired |
| Archive the document | Request closed |
| Withdraw a request that has responses | Gone from banner, lists and document report history. Admin finds it with `list` and `state: "withdrawn"`, responses intact |
| `UPDATE` or `DELETE` a response through the model, and `UPDATE` in SQL | All refused |

## Scenario 8: Policy pack (story 7)

1. Start a request on **Handbook** with nested documents covered. The dialog states 4 documents.
2. As Ana, confirm two documents.

**Expected**: each banner shows "2 of 4 documents confirmed" and links to the next. Ana is outstanding overall. After the fourth, she is confirmed. The Report shows per-document status.

3. Archive one nested document mid-round, and add a new nested document.

**Expected**: the archived one stops being required and keeps its responses. The new one is not required until **Ask everyone again**.

## Scenario 9: Workspace controls and assistants (story 8)

1. As **Admin**, turn the feature off in Settings → Security.

**Expected**: banners and To confirm hidden, create and confirm refused, links inactive, no reminders sent by the reminder task. Owner can still open the Report and export. No rows are removed.

2. Turn it on again.

**Expected**: everything returns. Reminder slots that passed while it was off are not sent.

3. Start the server with `ACKNOWLEDGEMENTS_ENABLED=false`.

**Expected**: no acknowledgement UI, and every `acknowledgementRequests.*` route returns `403`.

4. Open Settings → Audit log.

**Expected**: an entry for each of start, update, confirm (with method), record in person, ask again, close, withdraw, export. No entry contains policy text or a link.

5. As **Admin**, open the report of a request on a document in a private collection the admin cannot read.

**Expected**: the report and close/withdraw work. The document text, excerpt, versions and export are refused.

6. With an MCP client connected as Ben: list, get, then confirm.

**Expected**: the same data Ben sees in the app. The response shows method Integration in the Report and export.

## Scale checks

| Check | How | Target |
|---|---|---|
| Large audience | Seed 10,000 users, send to Everyone | Request created, audience synced in batches, 10,001 refused |
| Live progress | Confirm as several users while a reader watches | Count updates within 5 seconds (SC-009) |
| Export | Export the 10,000-person request | Email within 10 minutes (SC-011) |
| Link scanning | Fetch every link in 1,000 generated request emails | Zero responses recorded (SC-004) |
| Email limit | Run the reminder task and Nudge repeatedly within one day | At most one email per person per request (SC-010) |
