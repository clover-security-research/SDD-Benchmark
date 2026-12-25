# Quickstart: Validating Policy Acknowledgements

## Prerequisites

- `yarn install`; Postgres and Redis running as for normal development (see repository docs).
- `yarn db:migrate` to apply the new acknowledgements migration.
- A workspace with: an editor (owner), an admin, two members in a group (one a group admin), a viewer, and a guest (needs a plan with guests, or self-hosted).
- Feature available: self-hosted, or Business/Enterprise; `POLICY_ACKNOWLEDGEMENTS_ENABLED` not set to `false`.

## Automated checks

```bash
yarn test server/routes/api/acknowledgementRequests/acknowledgementRequests.test.ts
yarn test server/routes/api/acknowledgementConfirmations
yarn test server/models/Acknowledgement.test.ts
yarn test server/queues/tasks/AcknowledgementRemindersTask.test.ts
yarn test server/queues/tasks/AcknowledgementExportTask.test.ts
yarn test server/queues/processors/AcknowledgementsProcessor.test.ts
yarn test shared/utils/acknowledgements.test.ts
yarn tsc && yarn lint
```

Expected: all pass; tests assert uniqueness under concurrent confirms, no per-person data for non-managers, GET never records, and reminders once per slot.

## Manual end-to-end scenarios (use the `verify-outline` skill for a real instance)

1. **Core loop (US1)**: As the editor, open a published document, choose *Request acknowledgement*, pick two users, due date default 14 days; the dialog shows the live count and the access notice. Sign in as one user: banner and *To confirm* entry appear; confirm; banner shows the time and the entry disappears. Confirm again via API: same response returned.
2. **Email (US2)**: Open the Acknowledge link from the captured email in a private window. Page loads, shows name and policy, nothing recorded (check report). Press confirm; report shows method `email`. Alter one character of the token: nothing revealed.
3. **Report and export (US3)**: As owner, open the *Report* tab, filter by status/group/method, press *Nudge*, then *Export evidence*; download the ZIP from the email and compare CSV rows with the report; a name starting `=` appears prefixed with `'`. A non-owner sees only own status and aggregate progress, and no IP/browser in network responses or websocket frames.
4. **In person (US4)**: As group admin, record three members; upload a CSV with one unknown email and one over-limit file (>2,000 rows rejected, nothing recorded).
5. **Audience changes (US5)**: Add a user to the audience group mid-request: banner, access and first email. Edit the document: no one is reset. *Ask everyone again*: new round, earlier rounds collapsed in the report.
6. **Reminders (US6)**: Run the cron task twice for the reminder window (`yarn test` task spec or call `/api/cron.hourly`): exactly one reminder per outstanding person.
7. **Withdraw (US7)**: Withdraw: banners and report rows vanish, only request-created access is revoked, admin `retrieve` still returns confirmations, old email link records nothing.
8. **Admin (US8)**: Turn the workspace preference off in Settings → Security: banners vanish, links refuse; turn on: data intact.

See [contracts/](./contracts/) for payload details and [data-model.md](./data-model.md) for entities.
