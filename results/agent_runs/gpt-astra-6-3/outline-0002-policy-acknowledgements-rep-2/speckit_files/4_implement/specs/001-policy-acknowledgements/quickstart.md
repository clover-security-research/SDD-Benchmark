# Validation quickstart

Run after implementation from the repository root. Use a supported Node version from [the plan](plan.md), Corepack, disposable PostgreSQL and Redis, configured development and test environments, private storage and a local SMTP capture service. Set DATABASE_URL, REDIS_URL, URL, secrets and SMTP settings using the repository environment sample. Use separate test and development databases.

```sh
corepack enable
yarn install --immutable
yarn db:create
yarn db:migrate
yarn dev:watch
```

Skip database creation for an existing development database. In another terminal with test configuration pointing to the disposable test database run the planned focused suites.

```sh
NODE_ENV=test yarn db:migrate
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/commands/acknowledgementConfirm.test.ts
yarn test server/queues/tasks/AcknowledgementReminderTask.test.ts
yarn test server/queues/tasks/AcknowledgementExportTask.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn tsc
yarn lint
```

Use [interface contracts](contracts/acknowledgements.md) for payloads and [model rules](data-model.md) for persisted assertions. Reload records after commits. Use fake clocks for calendar transitions and independent transactions for races.

1. Create two teams, an admin, non-admin editor, manager, viewer and guest. Publish a root and child. Select overlapping groups and the guest. Verify distinct preview, default deadline and grants. Restrict child sharing and verify zero writes/mail on send failure. Restore permission and race root and child sends. Only one wins. Verify no access to later or moved children and independent shares survive removal.
2. Join and leave overlapping groups. Verify one invitation, last-source removal, partial history and completed leaver totals. Suspend a user and revoke another’s access. Verify owner alerts and no delivery or automatic restoration. Generate 10,000 distinct users with server test factories, compare unique assignments and invitations, then add one more and verify blocked growth.
3. Inspect captured subject, excerpt and links. Preview and forward to a clean browser. Expect no text or response before original-mailbox proof. Verify code, change text before submitting and require fresh intent. Confirm one chapter, revisit receipt and complete another in Outline after testing blank name rejection. Check two live reader windows and owner report for correct totals and privacy.
4. Race app, email, MCP and manager submissions. Verify one immutable winner. Check assistant listing and refusal without explicit intent. Import 2,000 valid managed attendees and verify exactly 2,000 responses. Reject 2,001 before writes. Mix duplicates, strangers, invalid dates and removed members. Verify safe reasons, actual recorder and no invented name.
5. Advance across due minus three, due, plus seven and DST. Race nudges and retries. Verify one reminder per local day, none after completion. Move due date, disable and resume, checking no backlog. Verify Standard cloud exclusion, Business cohort access, self-hosted default and admin-only toggle.
6. Edit between responses, restart and try old links. Check frozen earlier results and combined filters. Exercise manual closure, disabled automatic closure at day 30, withdrawal and chapter deletion on separate requests. Verify audit, visibility and rejected writes for each.
7. Remove a respondent and delete the policy. Export as admin, simulate failed upload and retry. Deny another user and a demoted requester. Unzip offline, match every sampled row to dated text and actor, inspect multilingual PDFs and confirm no device fields. Restore a backup and simulate cleanup just before seven years. All evidence must remain.
8. Before general availability verify three of four partners complete a cycle, zero open P1 defects, Tallis auditor acceptance without rework and 100% sample matches. Measure at least 90% mobile completions under one minute and at least 40% frontline email share. Require zero unauthorized disclosures and post-completion reminders.

## Local acceptance record, 2026-12-23

Applied both additive migrations to disposable PostgreSQL databases before starting the application and workers. Run `yarn db:migrate` before deployment. Verify the cloud plan source supplies the effective Business or Enterprise plan. Set comma-separated workspace UUIDs in `ACKNOWLEDGEMENT_INTERNAL_TEAMS` for immediate access and `ACKNOWLEDGEMENT_PARTNER_TEAMS` for access from 2027-02-18 UTC. Other eligible teams start 2027-04-06 UTC. Tests cover cohort dates, plan exclusions and the self-hosted default. To roll back availability, disable the workspace preference and keep the schema and closure worker running. Disabled-workspace tests verify automatic closure continues. Never roll back evidence tables.

| Criterion | Local result and remaining release gate |
| --- | --- |
| SC-001 | Assignment through receipt and export exercised locally. Partner cycles and the P1 defect review remain pending. |
| SC-002 | Opened the generated ZIP in tests and checked version references, PDF output, CSV escaping and privacy. Simulated a failed upload and successful retry. Tallis must independently review and match every sampled receipt before acceptance. |
| SC-003 | Completed the keyboard email flow in a 375-pixel Chromium window using local SMTP. The second window had no verified access. No frontline cohort timing or channel-share data is available yet. |
| SC-004 | Passed with 10,000 unique assignments and 2,000 recorded attendees. Rejected the over-limit cases without extra assignments or responses. |
| SC-005 | Lifecycle and privacy tests passed. A restored database matched all three sampled closed receipts to retained versions. A deletion attempt immediately before the seven-year boundary failed. This simulates retention and does not replace ongoing restore drills. |

The focused and regression run passed 193 tests in 18 files. TypeScript and client and server builds passed. Lint completed with warnings. Local trials used synthetic data and captured mail only. No partner, auditor or external chat delivery was exercised.
