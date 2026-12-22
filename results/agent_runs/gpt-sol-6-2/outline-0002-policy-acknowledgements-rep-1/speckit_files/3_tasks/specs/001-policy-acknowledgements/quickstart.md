# Validation quickstart

Run these checks after implementation from the repository root. Use a supported Node.js version, Yarn, a development PostgreSQL database, Redis, private file storage and a test mailbox or SMTP capture. Configure development and test environments from the repository env files and service documentation. Enable the worker, cron and WebSocket services through the development command. Install the Chromium runtime and bundled fonts required by the export worker before exercising PDF generation.

```sh
yarn install
yarn db:migrate
yarn dev:watch
```

Run `yarn test <path>` for each collocated feature suite added during implementation. Cover lifecycle and version races with separate database transactions, plus signed-out route, attendance, reminder, export and authorization tests. Run `yarn tsc`, `yarn lint` and `yarn format:check` after implementation.

| Scenario | Exercise | Expected outcome |
| --- | --- | --- |
| Request and access | As a non-admin editor, select overlapping users and groups for a published root with eligible descendants. Include a guest who needs a direct share. Repeat with an inaccessible chapter the editor cannot share. | Count is distinct, due date defaults to 14 days, normal read shares appear in sharing UI, and the inaccessible pack is rejected before invitations. |
| Signed-out and concurrent confirmation | Open an invitation on a signed-out phone and as a link preview. With typed name enabled, submit blank, then valid name twice concurrently. Confirm partner chapters separately. | GET and blank submission create no response. One stored response survives replay. The pack remains pending until complete. Reader sockets refresh safe totals while owners see authorized details. |
| Membership and lifecycle | Remove one of two qualifying sources, then all sources. Restore the assignment, suspend the user, reask, disable and re-enable the feature, and close or withdraw. | Eligibility survives one source loss. Stale links reveal no text. Restoration uses a fresh link. Historical responses survive and active totals omit departed users. Disabled, closed and withdrawn requests suppress active views and delivery. |
| Reminders | Use a test clock across due-date changes, due-minus-three, due day, subsequent weekly slots and due-plus-30. Race manual and scheduled sends and confirm before worker dispatch. | Local-day cap holds across send types and rounds. Only outstanding eligible recipients receive new reminders. Closure clears pending surfaces. Disablement does not replay missed slots. |
| Briefing | As a participating manager, use both picker and CSV for selected chapters. Include duplicate, unknown, out-of-group, malformed-date and valid rows. Try Everyone. | Picker remains scoped to managed users. Valid rows record one response with recorder, briefing day and capture time. Skipped rows return reasons. |
| Evidence | Confirm displayed version A, edit to B and confirm another recipient. Start a new round, withdraw, delete the document and remove a user. Export earlier rounds as an admin and try the link as another user. | CSV version mapping and PDFs reproduce the correct documents and preserve status and identity context. Download authorization rejects unrelated users. Audit events capture methods and lifecycle actions. |
| Assistant, limits and rollout | Exercise assistant read/confirm with assigned and unassigned users. Seed 10,000 recipients and 2,000 attendance data rows. Try an additional group join and ineligible cloud team. | Assistant disclosures match RPC. The cap surfaces pending additions, report pages stay bounded and CSV returns skipped outcomes. The feature is available only under the configured rollout and edition rules. |

Use the [interface contracts](contracts/interfaces.md) for expected response and export fields and the [data model](data-model.md) for lifecycle and evidence invariants. Measure pilot completion time and email adoption against the specification after release to the pilot cohort.
