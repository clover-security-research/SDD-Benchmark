# Quickstart: Validating Policy Acknowledgements

**Feature**: `001-policy-acknowledgements` | **Plan**: [plan.md](./plan.md)

This is a run guide for proving the feature works end to end. Shapes and rules are defined in [data-model.md](./data-model.md) and [contracts/](./contracts/). This guide doesn't repeat them.

## Prerequisites

- Node and Yarn as pinned in `package.json`, plus Docker for Postgres and Redis (the same setup as normal Outline development).
- `.env` with `SECRET_KEY`, `UTILS_SECRET`, `URL` and SMTP settings, or the development mail catcher. `POLICY_ACKNOWLEDGEMENTS_ENABLED` is unset or `true`.
- A workspace with at least the following accounts. Seeding is done through the UI or API in the scenarios below.
  - An **owner**: a member with edit access to a collection, not an admin.
  - An **admin**.
  - A **viewer** and a **guest** who can't see the collection.
  - A **reader**: a member who can read the document but isn't in the audience.
  - A **group G** with a **group manager** (`GroupPermission.Admin`) and two members.

## Setup

```bash
yarn install
yarn db:migrate          # applies the acknowledgement migrations
yarn dev:watch           # or use the verify-outline skill for an isolated production build
```

## Automated checks

Run only the feature's test files (AGENTS.md prefers individual files):

```bash
yarn test server/models/Acknowledgement.test.ts
yarn test server/models/AcknowledgementRequest.test.ts
yarn test server/commands/acknowledgementAudienceSyncer.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementEvidenceTask.test.ts
yarn test server/queues/processors/AcknowledgementAudienceProcessor.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test app/stores/AcknowledgementRequestsStore.test.ts
yarn tsc && yarn lint
```

**Expected**: all tests pass. The privacy tests show that readers, audience members, API keys and MCP tokens never receive per-person fields. The immutability tests show that UPDATE and DELETE on `acknowledgements` fail outside workspace deletion.

## End-to-end scenarios

Use the `verify-outline` skill to launch an isolated instance and drive it in a headless browser. Capture screenshots and query the DB for evidence.

| # | Scenario (spec reference) | Steps | Expected outcome |
|---|---|---|---|
| 1 | Core loop (US1) | As the owner, open a published document, choose **Request acknowledgement**, add the viewer and group G, keep the default due date and send. Sign in as the viewer and press **I've read and understood**. | The dialog shows a live audience count and grant counts. The viewer sees the banner, the request appears in Home → To confirm, and after confirming the banner reads "You confirmed on <date>". One `acknowledgements` row exists with `method = app` and a `versionId`. Progress reads "1 of 4 confirmed". |
| 2 | Ineligible documents (US1-AS3/AS4) | Try the action on a draft, a template, an archived document and a read-only document. Then try a second request on the document from scenario 1. | The action is hidden. Direct API calls return 403, and the second request returns 400 with `openRequestId`. |
| 3 | Version shown (US1-AS9) | Open the document as a group member in tab A. Edit it as the owner in tab B. Confirm in tab A. | 409 response, the UI asks the person to review the latest version, and confirming again records the new version. |
| 4 | Email confirm (US2) | In the mail catcher, open the group member's email. Fetch the Acknowledge URL with `curl`, then open it in a browser with no session and confirm, typing a name if required. | `curl` and the page load record nothing (DB row count unchanged). Confirming records `method = email` with the browser's IP and user agent. Reopening shows the existing confirmation. |
| 5 | Invalid links (US2-AS4) | Alter one character of the token. Use a round-1 link after **Ask everyone again**. Use a link after closing the request, after suspending the user, and after turning off the workspace preference. | Each shows a friendly explanation with no policy text, and nothing is recorded. |
| 6 | Reminders and cap (US2-AS6, SC-007) | Set the due date to 3 days ahead and run `AcknowledgementRemindersTask` with a mocked clock across due−3, the due date and +7 days. Press **Nudge** twice on one day. | Exactly one email per slot per outstanding person, at most one per person per day, and none after confirming. The second nudge reports `queued: 0`. |
| 7 | Privacy (US3-AS2, SC-004) | As the reader, call `acknowledgementRequests.info`, `.list` and `.report`, and watch websocket frames while someone confirms. | `info` and `list` return counts and `myStatus` only. `report` returns 403. Socket frames contain no names, IPs or user agents. |
| 8 | Report and export (US3) | As the owner, open the Report tab, filter by status, group and method, then choose **Export evidence**. Unzip the file from the emailed link. | Rows and statuses match the DB. The ZIP has `evidence.csv` laid out as in [contracts/evidence-export.md](./contracts/evidence-export.md), plus a PDF and HTML for every acknowledged version and the current one. Version IDs in the CSV match the files. |
| 9 | In person (US4) | As the group manager, record one member and import a CSV containing a valid row, an unknown email, a person outside the audience, a person outside the manager's group, a future date and a duplicate. Then upload a CSV with 2,001 rows. | The per-row results match each case, and records carry `method = in_person`, the recorder and the briefing date. The 2,001-row file is rejected and nothing is recorded. |
| 10 | Manage (US5) | Add and remove people, change the due date, use **Ask everyone again**, close the request, and on a separate request withdraw it after one confirmation. | New people are emailed and granted access. Removed people lose the banner, and their unconfirmed grants are revoked. Round 2 links work and round 1 links don't. Closing stops everything, and the report stays available. The withdrawn request is hidden from the owner but visible to the admin, and its acknowledgement still exists. |
| 11 | Group sync and access (US6) | Add a user who can't see the collection to G, then remove an unconfirmed member from G. Repeat with the guest while the workspace disallows guest sharing. | The joiner gets a grant shown in the sharing panel as "Added for acknowledgement request" and receives an email. The remover's grant is revoked. The guest is listed as unable to open the policy. |
| 12 | Pack (US7) | Request with nested documents covered. Confirm one document in the app, then confirm the rest through the email page. | The banner reads "1 of N documents confirmed" with a next link. The email page lists every document and records all of them. The overall status is Confirmed. |
| 13 | Retention (SC-005) | After acknowledgements exist: archive, trash and permanently delete the document, delete a user, and withdraw a request. | The `acknowledgements`, `acknowledged_versions` and audience snapshot rows are unchanged. The export still renders each version. |
| 14 | MCP (US8) | Through an MCP client, call `list_acknowledgement_requests` and `get_acknowledgement_request`. Try `acknowledgements.create` with an API key. | Results match the app's permissions. No confirm tool exists, and the API key gets 403. |
| 15 | Feature off (FR-041) | The admin turns the preference off. | Banners and To confirm disappear, the reminder task sends nothing, email links show the `disabled` reason, and the admin can still open the report and export. |

## Performance spot-checks (SC-006, SC-008)

- Seed 10,000 users with the existing test factories in a scratch DB and create an Everyone request. **Expected**: the request is created and first-email jobs are queued in under 5 minutes, and the evidence export finishes in under 15 minutes.
- With two browsers on a document, confirm in one. **Expected**: the progress count updates in the other in under 5 seconds.
