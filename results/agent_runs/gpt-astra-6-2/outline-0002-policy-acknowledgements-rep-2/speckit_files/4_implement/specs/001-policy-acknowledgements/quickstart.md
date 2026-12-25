# Validate Policy Acknowledgements

Run this guide against the feature implementation. The [interface contracts](contracts/interfaces.md) define action names, payloads and archive entries. The [data model](data-model.md) defines the invariants to inspect after concurrent requests.

## Prepare the checkout

Use Node from `.nvmrc`, the Yarn version in `package.json`, Docker Compose, a development workspace with sign-in enabled, private local or S3-compatible storage and a test SMTP inbox accessible on a phone. Run from the repository root. Configure local secrets, authentication and SMTP via the environment settings in `.env.sample`. Use separate dev and test databases.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
NODE_ENV=development yarn db:migrate
# On first use of the disposable test database
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn install-local-ssl
yarn dev:watch
```

Open the development URL in `.env.development`. Keep web, cron, worker and WebSocket services running. Use a test clock and mail transport for calendar and delivery cases. Proposed collocated suite paths for the implementation are shown below.

```sh
yarn test server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts
yarn test server/queues/tasks/PolicyAcknowledgementDeliveryTask.test.ts
yarn test server/queues/tasks/PolicyAcknowledgementExportTask.test.ts
yarn test server/mcp/tools/policyAcknowledgements.test.ts
yarn tsc --noEmit
yarn lint
yarn format:check
```

## Walk through one round

1. Create a published handbook with one published chapter and one draft. Give a non-admin editor authority to share both published documents. Put a guest in a managed group and select the group and that same guest. Preview shows two documents, one distinct person and each missing share. Newsletter opt-out on the guest must still allow one invitation. Send using the root slug and verify UUIDs in the records and read-only grants in ordinary sharing. Repeat with a chapter the editor cannot share and with 10,001 distinct people. Check the database and mail sink for zero partial writes in both failed launches.
2. As the guest, confirm the handbook, reopen it and check the date, “1 of 2 documents confirmed” and next chapter. Finish the chapter and verify To confirm empties. In a second browser as a reader, observe live completed/active totals. Inspect the RPC and socket payloads for other people's identities and device data. A direct named-report request must fail for this reader.
3. Review a revision, edit the text in another session, then submit from the original view. Match the receipt to the text displayed or observe an explicit re-review before acceptance. Confirm a later version as a second recipient. Race app, authenticated MCP, verified email and authorized briefing submissions on a separate assignment. Reload the report and counters. One first response and one completed chapter must survive all retries.
4. Open a forwarded email in a fresh signed-out browser. A GET, link preview and unsuccessful mailbox check must reveal no restricted text and create no response. On a signed-out phone, prove possession of the addressed mailbox, review and submit, then revisit with valid proof and compare the receipt. Time this flow against the one-minute target. Repeat with a blank required name and then a valid name. Check the excerpt against the first 600 original-language characters.
5. Add a member to the group, remove one of two overlapping sources, then remove the last. Check one first invitation and cessation of reminders only after the last source disappears. Repeat with Everyone, including a viewer and guest. When the owner loses sharing rights, adding a person who needs a share must leave no grant, assignment or invitation and produce an owner notification.
6. As the group manager import a sheet with an eligible email, duplicate, invalid date, unknown address and a different group’s member. Compare per-row outcomes with the picker and retry the sheet. Verify recorded chapters, briefing date, later recording time and recorder device. Repeat against Everyone, a request without that group selected, and a typed-name request. At 2,001 data rows verify zero writes even for a valid first row.
7. Advance the clock to due−3, due, due+7 and due+30 days. At each reminder boundary race a nudge and scheduler. Move the deadline or complete the pack before a pending job dispatches. Verify at most one reminder per person/request/local day, current content and deadline at delivery, no reminders after completion and automatic closure at +30. Repeat across a calendar offset change and a disabled interval. Re-enable after expiry and check closure with no catch-up mail.
8. Reissue a partial round and try the previous round’s email. Inspect the frozen roster and changed chapter list separately; withdraw the new round and try RPC, email, MCP and delayed jobs again. Confirm a workspace admin can still locate and export both rounds after root deletion, while a former editor and a user from another workspace cannot download the generated file. Disable the feature and repeat historical reads.
9. Download the selected round as an authorized owner/admin. Disconnect from Outline, unzip, inspect the reference PDF, and join every detail row to a roster key and every recorded snapshot ID to a readable revision. Include a removed and a departed person, a partial pack and different methods and revisions. Check all chapters in order, the deleted-content fallback label, CSV title and last-updated time, and multilingual text. Advance the retention clock to just before seven years after terminal time and regenerate from evidence after the original ZIP expires.

## Release checks

At 10,000 distinct recipients and 2,000 CSV rows, compare the expected union, invite count, stored roster, distinct responses and export summaries. Sample concurrent confirmations, delivery retries and queue outages between commit and enqueue. Record peak worker memory, transaction duration and indexed query plans for count, reminder and report paths. Check staged cloud access using Business, Enterprise and an ineligible plan, and check default-on behavior in a community self-host.

During beta, track whether three of four design partners complete a cycle, whether email accounts for at least 40% of frontline confirmations, and whether Tallis’s auditor accepts the offline package without rework. Verify the five operational measures in [research.md](research.md) against fixture counts, reconcile audit events with the recorded lifecycle, and require zero open P1 defects for GA.

## Implementation verification, 23 December 2026

Validation used Node 26.15.1, Yarn 4.18, PostgreSQL, Redis, private local storage and a local Mailpit inbox. The additive migration was applied to development and test databases and rolled back and reapplied on a disposable database.

| Release criterion | Observed in the fixture | Remaining release observation |
| --- | --- | --- |
| SC-001 | A non-admin editor launched, nudged, closed and exported a request through the authenticated API. A desktop Chromium walkthrough launched a typed-name request, accepted its preview and found the outstanding recipient in Report. | Track completed annual cycles for the four design partners during beta. The target is at least three. |
| SC-002 | A signed-out 390 × 844 Chromium session opened a delivered invitation, retrieved a mailbox code from Mailpit, reviewed the text, entered a name, submitted, saw the dated receipt and exited. Automated time from navigation to receipt was 606 ms on the local host and 701 ms on the final production build. | Measure human completion time and the email share of frontline confirmations in beta. The adoption target is at least 40%. |
| SC-003 | The protected archive reconciled two attested revisions of a deleted policy, including a departed participant. The tests opened the ZIP, checked the reference PDF, both CSVs, manifest and offline revision files, expired the original download, regenerated it before the retention boundary and compared the detail rows. | Obtain Tallis’s auditor’s acceptance without rework. |
| SC-004 | The load fixture reconciled 10,000 distinct recipients, 10,000 initial delivery intents, 2,000 briefing rows and 2,000 receipts. The captured export roster contained 10,000 unique people and 2,000 completed entries. A 10,001-person preview was rejected. The 2,001-row import test verified zero writes. | Compare deployment-specific throughput and memory to the fixture. |
| SC-005 | Production build, TypeScript and lint completed. The focused suite passed 56 tests across 13 suites, in addition to the opt-in load case and eight ordinary document-sharing regression tests. Changed source files passed formatting. The repository-wide format check also flagged two pre-existing files, `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`. | Track open P1 defects at the 18 February 2027 beta, 12 March feature freeze and 6 April release 1.15 GA. The GA gate is zero open P1 defects. |

Run the larger fixture separately with `POLICY_LOAD_TEST=1 yarn test server/routes/api/policyAcknowledgements/load.test.ts`. Launch took 3.471 seconds and briefing import took 128.905 seconds. Peak test-worker RSS was 768,580 KiB, including fixture generation and export roster reconciliation. PostgreSQL selected the round primary key for aggregate reads, the round/user unique index for paginated report rows and the partial pending-delivery index for the reminder drain.

The concurrency fixture submitted one reviewed chapter through the app, OAuth MCP, mailbox proof and manager briefing simultaneously. It checked one stored receipt, matching retry IDs and the dated mailbox response. Queue tests covered failed post-commit scheduling, retryable SMTP rejection, uncertain SMTP handoff, manual and scheduled reminder deduplication, deadline and timezone changes, disablement and automatic closure. Uncertain handoffs retain a stable delivery key for comparison with provider logs before any resend.

The historical tests checked disabled-workspace reporting, protected downloads, deletion of the live root, independent ZIP expiry and terminal evidence cleanup. Rollout fixtures exercised community self-hosting and the eligible and ineligible cloud plan/cohort combinations. The metrics task emitted the five aggregate measures without workspace, actor or document identifiers. Production adoption and auditor acceptance remain beta observations.
