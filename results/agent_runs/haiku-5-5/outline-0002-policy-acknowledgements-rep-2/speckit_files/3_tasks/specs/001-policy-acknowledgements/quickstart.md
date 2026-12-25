# Quickstart: Policy Acknowledgements

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [acknowledgements-api.md](./contracts/acknowledgements-api.md), [acknowledgement-links.md](./contracts/acknowledgement-links.md)

This guide shows how to check that the feature works end to end. It covers the seven validation scenarios that matter most, in the order a reviewer should run them. Each scenario lists its prerequisites and the expected result. Implementation details live in the plan and in `tasks.md`.

## Prerequisites

- A checkout of this branch with dependencies installed: `yarn install`.
- Local PostgreSQL and Redis, as in the repository's development setup (`docs/` and the root `README`).
- Migrations applied: `yarn db:migrate`.
- Test fixtures: one workspace on the Business plan (or a self-hosted install), one published policy with two nested child documents, one team "Clinic Staff" with three members, one group manager who manages that team, and one signed-out phone browser or a private window.
- A mail sink for outgoing email. Outline's development setup can route SMTP to a local catcher. Open its web UI to read the emails.

For a full run against the real app with screenshots and traces, use the `verify-outline` skill. It starts an isolated instance from this checkout.

## Setup commands

```bash
yarn install
yarn db:migrate
yarn dev:watch     # backend rebuilds on change, plus the Vite frontend
```

`yarn dev` runs the last built server, so use `yarn build:server` first if you only want that. `yarn dev:watch` is the normal development loop.

Run the unit tests for the new code during development (one file at a time, as `AGENTS.md` prefers):

```bash
yarn test server/models/AcknowledgementResponse.test.ts
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgementResponses/acknowledgementResponses.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/ExportAcknowledgementTask.test.ts
yarn test server/policies/acknowledgementRequest.test.ts
yarn test app/scenes/Document/components/AcknowledgementBanner.test.tsx
yarn test app/stores/AcknowledgementRequestsStore.test.ts
```

Before finishing, run the repository checks:

```bash
yarn lint
yarn format
yarn tsc
```

## Scenario 1: Owner starts a request for one team (User Story 1)

**Prerequisites**: a published document, a user with edit access who is not an admin, and "Clinic Staff" as the audience.

1. Open the document and choose **Request acknowledgement** from the document menu.
2. Pick "Clinic Staff" as the audience, set the due date 14 days away, and send.

**Expected**

- The dialog shows the live audience count before sending (FR-002).
- Each of the three members receives one request email, containing the owner's message, the due date, the first 600 characters of the policy, **Open policy** and **Acknowledge** (FR-015).
- A second request on the same document is refused (FR-005).
- Database: one `acknowledgement_requests` row with `status = open` and `round = 1`, and three `acknowledgement_audience_members` rows.

## Scenario 2: Signed-in member confirms in the app (User Story 1)

1. Sign in as a team member and open the document. The banner shows the request and **I've read and understood**.
2. Press the button, then press it again.

**Expected**

- The banner changes to show the confirmation date (FR-011).
- The owner's progress count updates within 5 seconds, without a reload (SC-005).
- The second press records nothing new and shows the existing confirmation (FR-012).
- Database: one `acknowledgement_responses` row with `method = app`, the `revisionId` of the current revision, and the IP address and user agent. It has no typed name because the request does not require one.

## Scenario 3: Signed-out frontline staff confirm from the email on a phone (User Story 2)

1. In a signed-out private window sized like a phone, open the **Acknowledge** link from the email.
2. Read the policy text, then press **I've read and understood**.
3. Open the same link again.

**Expected**

- The page shows the policy text and the person's first name before anything is recorded (Decision 3).
- After the button press, a confirmation page shows the date and the policy text (FR-017).
- The second visit shows the existing confirmation and records nothing new (User Story 2, scenario 2).
- Database: one response with `method = email`.
- Timing: the flow takes under one minute with no sign-in or password step (SC-002).

**Negative checks**

- Open a link whose token has been changed by one character. The page says "link not valid" and reveals nothing else. Nothing is written (FR-019).
- Close the request, then open a link. The page says the request is no longer open and still shows the policy. Nothing is written (FR-018).
- Ask everyone again, then open a link from the earlier round. The page asks for the most recent email. Nothing is written (A4).
- Send a link through a mail scanner or a `HEAD` request. Nothing is written, because only the confirm POST records (A5).

## Scenario 4: Owner tracks progress and the report respects privacy (User Story 3)

1. As the owner, open the **Report** tab with five audience members: two confirmed, three outstanding.
2. Apply the **Outstanding** filter, then press **Nudge**.
3. As a regular team member who is not an owner, open the document.

**Expected**

- The owner sees five rows, each with status, response time, method, recorded by, typed name, IP and browser (FR-028).
- The filter shows only outstanding people (FR-029).
- The nudge reaches only the three outstanding people. Confirmed people receive nothing (User Story 3, scenario 3). Check the mail sink.
- The regular member sees only their own status and the aggregate count, for example "2 of 5 confirmed". No names, methods or device details appear in the page, the network response, or the websocket payload (FR-030, SC-006).

## Scenario 5: Group manager records briefings in person (User Story 4)

1. Sign in as the group manager. Record two outstanding members with the tick list.
2. Upload a CSV sign-in sheet with one matching email, one unknown email, and an optional date column.
3. Sign in as a regular member and try the same action.

**Expected**

- Two in-person records with `recorded_by` set to the manager and `briefing_date` set (FR-023).
- The sign-in sheet records the matching row with the date from the sheet, and lists the unknown email as unmatched and skipped (FR-022).
- A sheet with 2,001 rows is refused with a message stating the 2,000-row limit, and nothing is recorded (User Story 4, scenario 4).
- The regular member is refused, and nothing is recorded (User Story 4, scenario 3).

## Scenario 6: Evidence export (User Story 5)

1. As the owner, start an export for the request.
2. Wait for the download email, then open the ZIP.

**Expected**

- The export runs in the background and the email arrives with a download link (FR-035).
- The CSV has one row per audience member of the current round, with the document title and last-updated date in the header (FR-036).
- The PDF matches the policy text at export time (SC-008).
- Archive the document, then export again. The PDF shows the latest revision each person confirmed, and the CSV states that the document is no longer available (FR-037, A11).
- The export completes within 10 minutes for 1,000 people (SC-007). Run this on a seeded audience of 1,000 as a load check, not as part of the unit suite.

## Scenario 7: Reminders, rounds and closing (User Story 6 and 8)

1. Set the due date to three days ahead, run the reminder task (`yarn` cron entry, or call the cron endpoint with `period=daily` using `UTILS_SECRET`).
2. Confirm one member, then run the task again.
3. Edit the document typo. Confirm that no email is sent and no confirmation changes.
4. Press **Ask everyone again**. Confirm that all members are outstanding again, that earlier confirmations appear under "Earlier rounds", and that each member gets one new email.
5. Press **Close request**, then run the auto-close check with a due date 31 days in the past.

**Expected**

- Only outstanding members receive the 3-day reminder. The confirmed member receives none (User Story 6, scenario 3).
- Running the task twice on the same day sends no second reminder to anyone (User Story 6, scenario 5, SC-004).
- The document edit starts no round and sends no email (FR-024).
- After closing, banners and reminders stop and the report and export stay available (FR-033).
- Withdrawing a request removes it from banners, the "To confirm" list and the report, its links stop recording, and an audit entry exists (FR-034, User Story 8).

## Workspace controls and plan gating

- Turn the feature off in workspace settings. Banners disappear and reminders stop, but the data is still in the database (FR-039).
- On a Free plan, the request dialog is not offered (Business and Enterprise only, A16). Self-hosted installs have it on.

## Pass criteria

The feature is ready for review when:

- All seven scenarios behave as described, with screenshots or traces attached for scenarios 1 to 3.
- `yarn lint`, `yarn format` and `yarn tsc` pass.
- The unit tests above pass.
- Database checks confirm: no response row is ever updated or deleted, the partial unique index rejects a second open request, and each response is unique per round.
