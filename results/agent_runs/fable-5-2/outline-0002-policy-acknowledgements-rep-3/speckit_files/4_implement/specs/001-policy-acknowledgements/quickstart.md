# Quickstart: Validating Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide lists how to run the feature and the scenarios that prove it works end to end. It contains no implementation; shapes and rules are in the contracts and data model.

## Prerequisites

- Node.js in the range given in `package.json` `engines`, Yarn, PostgreSQL and Redis (for local development: `docker compose up -d`).
- A working `.env` for local development, with SMTP pointing at a local mail catcher (or `NODE_ENV=development`, where emails are logged) so request emails and their links can be read.
- The feature switches left at their defaults: `ACKNOWLEDGEMENTS_ENABLED` unset or `true`, workspace setting on.

## Setup

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

Seed data for manual checks, in one workspace:

- Users: an admin (**Admin**), an editor of the policy collection (**Priya**, the owner), two members (**Ana**, **Ben**), a viewer (**Vic**) and a guest (**Gus**).
- A group **Ward 3 nurses** with Ana as group admin (manager) and Ben as member.
- A published document **Hand hygiene policy** with two published nested documents, in a collection Priya can edit and manage. A second, private collection that Ben cannot read, with a published document **Lone working policy** that Priya can edit but not share.

## Automated checks

Run the specific files, not the whole suite.

```bash
# Models, immutability, status derivation
yarn test server/models/AcknowledgementRequest.test.ts
yarn test server/models/Acknowledgement.test.ts
yarn test server/models/helpers/AcknowledgementHelper.test.ts

# Policies and API
yarn test server/policies/acknowledgementRequest.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts

# Email link
yarn test server/routes/acknowledge.test.ts

# Background work
yarn test server/queues/processors/AcknowledgementsProcessor.test.ts
yarn test server/queues/tasks/AcknowledgementReminderTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts

# Integrations
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test server/queues/processors/WebsocketsProcessor.test.ts

# Static checks
yarn tsc
yarn lint
yarn format:check
```

Expected: all pass. The suites must include the security-relevant assertions listed under "Must-hold properties" below.

## Manual scenarios

Each scenario states the story it validates. For a browser-driven run against an isolated instance, the repository's `verify-outline` skill can be used instead of `yarn dev:watch`.

### 1. Request and confirm in the app (US1)

1. As Priya, open **Hand hygiene policy** → **Request acknowledgement**. Select Ana and Ben, keep the default due date, add a message, press **Send**.
2. As Ana, open the document.
   - Expected: banner with Priya's name, the message and the due date; the request appears under **To confirm** in the sidebar.
3. Press **I've read and understood**.
   - Expected: banner reads "You confirmed on {date}"; the To confirm entry disappears; Priya's Report shows Ana Confirmed (method App) and Ben Outstanding.
4. As Priya, try to start a second request on the same document.
   - Expected: refused, with a pointer to the existing request.
5. As Priya, try on a draft, a template and an archived document; as Vic, on any document.
   - Expected: the action is not offered, and `acknowledgementRequests.create` is refused.

### 2. Access granted with the request (US1, FR-005 to FR-007)

1. As Priya, start a request on a document Gus cannot open and select Gus.
   - Expected: the dialog shows "1 person, 1 guest, will gain view access" before sending. After sending, Gus appears in the sharing panel with view access, added by Priya, and cannot open nested documents that are not covered.
2. As Priya, start a request on **Lone working policy** for Ben.
   - Expected: refused; the dialog names Ben as unable to open the document.

### 3. Acknowledge from the email (US2, SC-006)

1. Read Ben's request email from the mail catcher.
   - Expected: message, due date, excerpt, **Open policy** and **Acknowledge**.
2. Fetch the Acknowledge URL with `curl -s -o /dev/null -w "%{http_code}"`, then check Ben's status.
   - Expected: `200`, and Ben is still Outstanding.
3. Open the URL in a private browser window.
   - Expected: the page names Ben, shows the policy and one confirm button; no sign-in.
4. Press confirm.
   - Expected: "Thanks, Ben. Your acknowledgement was recorded" above the policy; Report shows Ben Confirmed, method Email.
5. Change one character of the token and open it; then close the request and open the original link.
   - Expected: the same "This link is no longer valid" page and status code in both cases, with no policy text.
6. Inspect the response headers of step 3.
   - Expected: as listed in [contracts/email-link.md](./contracts/email-link.md).

### 4. Report, privacy and live progress (US3, SC-005, SC-008)

1. With a request where one person confirmed, open the document as Priya and as Ana in two browsers.
   - Expected: Priya sees the **Report** tab with every row; Ana sees "1 of 2 confirmed" and her own status only.
2. As Ana, call `acknowledgementRequests.info` and `acknowledgementRequests.members` with the browser's developer tools, and watch the WebSocket frames while Ben confirms.
   - Expected: `info` has counts and Ana's `viewer` block only; `members` is refused; the socket frame has counts only; Ana's count updates within 5 seconds.
3. As Admin, open the Report.
   - Expected: IP address and browser are shown. As Priya they are absent from the screen and from the response.
4. As Priya, press **Nudge** twice.
   - Expected: first "1 reminder sent"; second "0 sent, 1 skipped".

### 5. Evidence export (US4, SC-007)

1. Have Ana confirm, edit the document, have Ben confirm, then as Priya choose **Export evidence**.
   - Expected: an email with a download link arrives; the ZIP contains `acknowledgements.csv` with different version identifiers for Ana and Ben, both versions under `policy/versions/`, and the current policy.
2. Give a member the display name `=HYPERLINK("http://example.com")`, export, open the CSV in a spreadsheet.
   - Expected: shown as text.
3. Open the download link as Ana.
   - Expected: refused. As Admin: allowed.

### 6. In-person recording (US5)

1. As Ana (manager of Ward 3 nurses, which is in the audience), open **Record in person**.
   - Expected: Ben is listed with name and confirmed flag only; Ana herself and people outside the group are not listed.
2. Tick Ben and save.
   - Expected: Ben is Confirmed, "In person — recorded by Ana"; Ben gets a notification.
3. Upload a CSV with a valid email, an unknown email, a duplicate and a future date.
   - Expected: one recorded, three reported back with reasons. A file with 2,001 rows is rejected as a whole.
4. As Priya and as Admin (not group managers), look for **Record in person**.
   - Expected: not available; `acknowledgements.record` is refused.

### 7. Rounds, packs, withdrawal (US6, US7, US8)

1. Edit a document with confirmations.
   - Expected: no status changes, no email.
2. **Ask everyone again**.
   - Expected: everyone Outstanding, new email, earlier acknowledgements under "Earlier rounds".
3. Start a request covering the document and its two nested documents; confirm them one at a time as Ana.
   - Expected: "1 of 3 documents confirmed" with a link to the next; Ana is Confirmed only after the third.
4. Withdraw a request with no acknowledgements, then one with acknowledgements.
   - Expected: the first disappears everywhere and its granted access is removed; the second disappears for the audience, stays in the Report under "Withdrawn" for owners and admins, and can be exported. Both appear in the audit log.

### 8. Controls and automation (US9)

1. As Admin, turn **Policy acknowledgements** off in workspace settings.
   - Expected: banners and To confirm are gone; create, confirm, record, nudge and export are refused; the email link shows the neutral page; no reminder is sent. Turn it on again: everything is back, unchanged.
2. With an API key of Ana, call `acknowledgementRequests.list` and `acknowledgements.create`; connect an MCP client and list tools.
   - Expected: the list equals what Ana sees in the app; confirming is refused; only the two read tools exist.

### 9. Retention (SC-004)

1. After acknowledgements exist: archive the document, delete it, permanently delete it, suspend Ben, then delete Ben.
   - Expected after each step: as Admin, **Settings → Acknowledgements** still lists the request; the report and export still contain every acknowledgement with name, email, title and acknowledged text.
2. In `psql`, try to update and delete a row of `acknowledgements`.
   - Expected: both statements fail.

## Must-hold properties

The automated suites are complete only when they assert each of these:

| Property | Reference |
|----------|-----------|
| A non-owner receives exactly the summary key set on every route, MCP tool and socket message | FR-038, FR-040, FR-041, SC-005 |
| `GET /acknowledge/:token` never writes; every invalid case is byte-identical apart from the nonce | FR-020, FR-021, SC-006 |
| The link token is absent from API responses, socket payloads, events and logs | FR-019, FR-052 |
| Two simultaneous confirmations create one row; two simultaneous creates leave one open request | FR-002, FR-015 |
| Update and delete of acknowledgements fail through the model, bulk queries and raw SQL; they survive deletion of document and user | FR-016, FR-048 |
| A request grant is read-only, is not copied to nested documents, and is refused without `manageUsers` | FR-006 |
| The bulk access query agrees with `can(user, "read", document)` across the permission matrix | FR-005, FR-006 |
| A group manager cannot record themselves, people outside their groups, or people outside the audience | FR-026, FR-027 |
| Each reminder slot is sent once; one reminder per person per request per day including Nudge; none after confirming | FR-024, SC-009 |
| Every route, the link, tasks and emails refuse or skip when the feature is off or not entitled | FR-050 |
| `acknowledgements.create`, `.record` and `.import` are refused for API key, OAuth and MCP authentication | FR-051 |
| Requests, members and acknowledgements of another workspace are not found | FR-053 |
| An export of 10,000 members completes within 10 minutes | SC-010 |
