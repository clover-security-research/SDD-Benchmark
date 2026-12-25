# Validation after implementation

Use an isolated development workspace, supported Node and Yarn, PostgreSQL, Redis, private local storage and a mail catcher. Configure development and test environments from .env.sample with separate databases, secrets, URL and SMTP. Start dependencies first. Run from repository root on fresh databases.

```bash
yarn install
yarn db:create
yarn db:migrate
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn dev:watch
```

In another terminal run the planned collocated suites and static checks.

```bash
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/queues/tasks/AcknowledgementDeliveryTask.test.ts
yarn test server/queues/tasks/AcknowledgementExportTask.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn test app/stores/AcknowledgementsStore.test.ts
yarn tsc
yarn lint
yarn format:check
```

Use [RPC expectations](contracts/rpc.md) and [database invariants](data-model.md). Reload persisted records after writes. Use separate transactions for races and fake time for schedules.

1. Create an admin, editor with sharing rights, viewer, guest and two shift groups with separate managers. Publish a root and child alongside a draft. Select both recipients directly and through a group. Expect two people, two chapters, exclusions, previewed shares and one invitation each. Race overlapping sends and inject a failed grant. Only one pack commits and failed sends leave no grants or mail. Verify no access to a newly added child.
2. Require a name. Reject whitespace. Confirm one chapter and follow the next link. Race app and MCP retries. Expect one receipt and one progress increment. Edit before another submission and require refresh. Verify a second reader confirms the new version. Watch aggregate and owner results in separate browsers. Revoke owner rights and verify cached reports clear and old downloads fail.
3. Open captured mail signed out on a phone. Preview, forward and try invalid or reused codes. Expect no disclosure or automatic response. Verify by mailbox, explicitly confirm, revisit the first invitation and check receipt text and date. Race nudge and scheduled send, complete before queued dispatch and inspect captured mail. Verify one daily maximum and no late dispatch across deadline changes, DST, disable and restore.
4. On a separate unnamed request record one briefing and upload a CSV with email and date columns containing duplicates, mixed case, unknown, other-shift, future and malformed dates. Check counts, generic skips, recorder and preserved first receipts. Reject missing email header and 2,001 rows without writes. Repeat with 2,000 eligible rows and verify exactly 2,000 receipts.
5. Add and remove group sources, suspend a member, upgrade one grant and revoke another. Check pending alerts, removed work, retained completed leavers and preserved independent access. Reask with future deadline while submitting an old review. Verify frozen prior totals and zero new responses. Test manual close, withdrawal, archive, deletion and day-30 expiry while disabled on separate packs. Check stale links and permission cleanup.
6. Export both rounds, simulate a storage failure and retry. Delete originals and a participant, then use admin history. Unzip offline, match each receipt to its titled version and distinguish reference copies and absences. Check device details are absent. Advance to just before seven years after termination, run cleanup and repeat. After the boundary verify workspace retention. Inspect audit events and metric denominators.
7. Exercise cloud tier/cohort combinations and self-hosted defaults. Send, monitor and export as a non-admin with 10,000 recipients. Reject 10,001 and verify subsequent group overflow waits for capacity. Measure worker memory, query counts and queue recovery. Require zero unauthorized reports, duplicate counts and reminders after completion.

Before general availability record partner evidence separately. Require three of four completed cycles, zero open P1 defects, Tallis auditor acceptance without rework, 90% of signed-out mobile testers finishing within 60 seconds and at least 40% email share among frontline confirmations.
