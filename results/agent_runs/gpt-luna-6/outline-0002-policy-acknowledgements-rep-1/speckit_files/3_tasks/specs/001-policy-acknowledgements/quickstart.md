# Quickstart: Policy Acknowledgements

This guide describes validation after implementation. It assumes the repository's normal development setup with Node.js in the supported range, Yarn, PostgreSQL, Redis, and the app/server environment configured. The data shape and API boundaries are defined in [data-model.md](data-model.md) and [contracts/acknowledgements-api.md](contracts/acknowledgements-api.md).

## Prepare the application

1. Start the local PostgreSQL and Redis services using the repository's development setup.
2. Apply the acknowledgement migrations with `yarn db:migrate`.
3. Start the server and web client using the repository's documented development commands.
4. Use a Business/Enterprise cloud test workspace or self-hosted test instance with the feature staged on and enabled. Create a published document, a nested child document, two groups, an owner, a group admin, and recipient accounts.

## Validate request and access behavior

Run the focused server route, command, policy, and model tests added for the feature, for example:

```bash
yarn test server/commands/acknowledgementRequester.test.ts
yarn test server/policies/acknowledgement.test.ts
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
```

Expected outcomes:

- A user who can edit an eligible published document can preview and create a request; draft, template, archived, and non-editable documents are rejected.
- The audience count is deduplicated across direct users/groups/Everyone. A 10,001-person audience fails without creating a partial request.
- The nested policy documents appear in the coverage list and become readable to active recipients only for the request's active period.
- One open request per root document is enforced even for concurrent creates.
- Group join/leave events add/remove eligibility for open requests without erasing prior responses; Everyone remains a creation-time snapshot.

## Validate acknowledgement and privacy behavior

Use a request with two covered documents and one required typed name. As a recipient, confirm one document in Outline, then the other from a fresh email link. Repeat each submission and try simultaneous submissions for one document.

Expected outcomes:

- Missing required typed name creates no response. Valid confirmation records the person, round, covered document, current revision, time, method, and available request metadata.
- Repeated/concurrent confirmation returns one immutable response. Pack status is partial until both documents are confirmed.
- A forwarded email link records the audience member named by the link. Invalid and closed links do not create responses.
- A recipient can see their own state and aggregate totals but cannot fetch other audience rows. Owners/admins can see individual report details.
- Request and reminder emails are sent regardless of in-app notification preference; in-app notifications honor that preference.

## Validate manager recording and imports

Run the focused manager/import command tests and import a sheet containing an eligible outstanding address, a duplicate, an unknown address, a non-audience address, and a row with no briefing date.

Expected outcomes:

- A group admin can record only for eligible members of a managed group, including when Everyone is selected. Other users are denied.
- Valid outstanding rows create at most one response each; invalid/duplicate rows are reported as skipped; omitted briefing dates use the current date.
- A 2,001-row import is rejected before any response is written.

## Validate report, lifecycle, reminders, and export

Advance the test clock through three days before due date, due date, weekly intervals, and 30 days after the due date. In the report, include confirmed, outstanding, overdue, removed, suspended, and deleted users. Request an export and wait for the background task.

Expected outcomes:

- One reminder per outstanding person per day is sent on the configured schedule; closed requests stop reminders and banners.
- Removed/suspended/deleted audience members do not count as outstanding. Their historic audience and response entries remain visible as appropriate.
- Updating request settings updates active audience/access; explicitly starting a new round creates a fresh outstanding set and preserves old-round responses.
- Withdrawal succeeds only before the first response; otherwise only closure is available.
- The owner receives an export-ready notification. The private ZIP contains the round's audience/response CSV and a PDF of current policy content; unauthorized users cannot read report rows or download it.
- Disabling acknowledgements hides banners and pauses reminders, while authorized owners/admins can still retrieve existing records and exports.

## Focused test commands

After the feature's collocated test files exist, run them individually with Vitest through the repository script, then run type and lint checks if required by the implementation workflow:

```bash
yarn test server/models/AcknowledgementRequest.test.ts
yarn test server/queues/tasks/AcknowledgementReminderTask.test.ts
yarn test app/scenes/Document/components/AcknowledgementBanner.test.tsx
```
