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
