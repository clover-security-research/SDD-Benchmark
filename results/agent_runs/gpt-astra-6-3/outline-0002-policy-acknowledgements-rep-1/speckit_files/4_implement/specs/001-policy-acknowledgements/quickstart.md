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

## Implementation validation and rollout

Use Node 22.23.5 and Yarn 4.18.0. Apply the schema to PostgreSQL before deploying the API, worker, WebSocket service and client, in that order. The first migration includes evidence jobs and pending additions so that all compound references are created together. The next migrations add membership provenance and recipient-specific delivery reservations. Do not roll the schema back under running workers.

For cloud deployments, set ACKNOWLEDGEMENT_TEAMS to comma-separated workspace UUIDs on the API and worker processes. The allowlist is intersected with the plan entitlement. Self-hosted installations use the workspace preference directly. Set the optional acknowledgementZone preference to an IANA zone before sending. An absent zone selects UTC. Use HTTPS for mailbox verification. Keep Redis and the private object store available to workers.

For rollback, turn off policy acknowledgements under Settings → Features or remove the workspace from the cloud cohort. Keep the current API and cleanup workers running for authorized evidence access, expiration, temporary access cleanup and private file removal. Inspect uncertain mail reservations before manual intervention. Never replay a whole reminder day. Evidence is retained beyond the seven-year minimum when there is no applicable workspace deletion rule.

### Local results on 2026-12-23

- Both development and test databases migrated on PostgreSQL 16. Redis 7 handled challenge consumption. Tests used captured mail and private local storage.
- The scale fixture created 10,000 distinct assignments as a non-admin and rejected 10,001. It rejected 2,001 attendance rows without writes, persisted 2,000 valid receipts, loaded a paginated report and generated a private archive containing the 10,000-person manifest. The expanded scale test took 8.47 seconds on this host.
- One instrumented run through the assignment and import steps used 150 Sequelize queries and increased test-process RSS by 369,549,312 bytes. This is a combined fixture measurement, not a worker-only memory benchmark. The expanded scenario including report and export asserts fewer than 300 queries.
- Concurrent sends produced one success and one conflict. App and MCP submissions returned one persisted receipt. Concurrent code validation produced one session. Two nudges shared a daily reservation, duplicate worker calls handed off once, and completion before dispatch suppressed the pending reminder.
- The archive test opened the downloaded ZIP offline, joined the chapter row to its retained text, checked the PDF signature, withdrawal-capable manifest and formula escaping, and scanned the entries for fixture device details. A different requester could not download it.
- The signed-out API test used captured mail and a secure cookie, verified the absence of workspace login and confirmed that exit revokes the session. The simulated client test checked fragment removal, code-field focus, deliberate assent and text clearing. It ran in 127 ms with mocked network requests. This timing does not measure a human reading or retrieving email.
- Queue tests exercised duplicate attempts and completion before handoff. Live provider outages, a disconnected production worker and recovery after a full service restart still need staging validation.

### Release gate

Keep wider deployment disabled pending independent acceptance. The design-partner cycle count, open P1 defect count, Tallis auditor decision, observed mobile completion distribution and frontline email share have not been supplied. Record them before widening. Require three of four partner cycles, zero open P1 defects, auditor acceptance without rework, at least 90% mobile completion within 60 seconds and at least 40% frontline email confirmations. Also validate keyboard and screen-reader behavior on real mobile devices and inspect production-like worker memory before enabling more workspaces.
