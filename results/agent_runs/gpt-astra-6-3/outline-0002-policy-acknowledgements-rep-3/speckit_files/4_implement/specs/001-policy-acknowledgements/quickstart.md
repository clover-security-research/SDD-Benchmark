# Validation after implementation

Use a disposable checkout with supported Node 22, Corepack, Docker Compose, PostgreSQL, Redis, private file storage, a test SMTP inbox and a mobile browser. Check .env.development and .env.test against local ports. Configure development authentication and SMTP to the capture service. On a fresh database run from repository root:

```sh
corepack enable
yarn install --immutable
docker compose up -d --wait postgres redis
NODE_ENV=development yarn db:migrate
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn test server/routes/api/acknowledgements/acknowledgements.test.ts
yarn test server/mcp/tools/acknowledgements.test.ts
yarn tsc
yarn lint
yarn format:check
yarn dev:watch
```

The two test paths are planned collocated suites. Run with cron, worker and WebSockets enabled. Use controlled time in tests and reload persisted rows from separate transactions. Compare [RPC results](contracts/rpc.md) with [storage invariants](data-model.md).

1. Create an admin, non-admin editor, group manager, viewer and guest. Publish a root and child, leave another child draft. Target the group plus its guest. Verify preview deduplication, restricted child rejection with zero writes, then permit sharing and race two sends. Expect one pack, one invitation each and no draft access. Independently grant access to one person, change group membership and remove overlapping reasons one at a time. Verify only campaign access expires. Exercise 10,000 users and reject 10,001 atomically. Check blocked joins and repair.
2. Preview a captured link and forward it to another browser. Verify no receipt or restricted page before proof. Complete mailbox verification on a signed-out phone. Reject blank required names. Edit between review and submit, review again and race email, app and explicit MCP confirmation. Expect one immutable response. Finish chapter two on a tablet and verify live totals, receipt date and sidebar removal. Inspect reader, guest, public share, assistant and socket payloads for other people’s details.
3. Advance across reminder dates, local midnight and daylight saving. Race Nudge with cron, change due date, disable and re-enable. Check daily cap, skipped slots, mandatory mail despite preferences, and no delivery after completion. Test self-hosting, both eligible cloud tiers, excluded tiers and rollout cohorts.
4. Import 2,000 rows including duplicate, mixed-case, unknown, out-of-group and invalid dates. Revoke manager rights after preview. Verify every outcome, recorder device attribution and zero unauthorized writes. Try 2,001 rows and verify no changes. Repeat manual selection for Everyone.
5. Confirm around an edit, start another round and replay old links. Check reset and frozen results. Withdraw one pack, manually close another and advance a disabled third past due + 30 days. Verify restricted history, audit actors, no prompts or mail and no further writes.
6. Archive or delete a covered document and remove a signer. Export each round as admin, simulate storage failure and retry, then revoke requester rights before download. Verify denial. With an authorized export run `unzip -t evidence.zip` and compare every CSV reference with the labeled PDFs and saved text. Check device exclusion. Restore backups with keys at seven years and require 100% sample matches.
7. Verify all five aggregate metrics against fixture counts without identity, content or device data. Require Tallis auditor acceptance without rework, three of four partner cycles completed and zero open P1 defects. Measure at least 90% of pilot phone confirmations under one minute without login and at least 40% frontline email share. Record pilot outcomes separately from automated tests.

## Local verification on 2026-12-24

Used disposable PostgreSQL, Redis, local storage and an SMTP capture service. Mail assertions intercepted the application mailer. Kept service overrides local to avoid changing default developer and test connections. The migration was exercised in development and test. TypeScript, lint, formatting, server compilation and the Vite production build passed. Lint still reports warnings.

### Automated evidence and outstanding acceptance checks

- SC-01 remains unmeasured. No partner cycle results or P1 inventory were supplied.
- SC-02 remains open. Nine local ZIPs passed CRC checks and all eight populated CSV version references resolved to PDF files. Snapshot immutability and retained-key reads passed separately. These checks do not establish text equivalence after a seven-year restore or Tallis acceptance.
- SC-03 remains unmeasured. The HTTP test verified signed-out mailbox proof, browser binding and explicit confirmation. No phone timing or frontline channel share was collected.
- SC-04 has partial evidence. Creation succeeded at 10,000 participants and rejected 10,001. Separate tests checked overlapping selection, suspension, rejoin and delivery claims. Full-scale mail delivery, operator usability and resource profiling remain unverified.
- SC-05 has partial evidence. The parser accepted 2,000 rows and rejected 2,001. Separate RPC tests checked manager scope, duplicate attendance, invalid dates and revocation. A full 2,000-row manager session remains unverified.

Keep cloud rollout closed. The repository does not provide the production cloud plan feed, historical backups, pilot results or auditor decisions. Physical mobile, keyboard and screen reader exercises remain outstanding. Do not infer pilot acceptance from automated results.

### Integration notes

The report shows temporary grant history alongside responses and links to document history when revision access permits. The audience suite exercised overlapping reasons, suspension, socket invalidation, blocked re-entry and repair. Dedicated restricted-child and independent-share regression cases remain outstanding. Mandatory mail and preference-aware inbox delivery are implemented. The installed Slack processor publishes collection changes to shared channels and has no recipient-specific request subscription. No private campaign content is sent to a collection webhook.
