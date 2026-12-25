# Validate policy acknowledgements

Run these scenarios after implementation on a disposable self-hosted workspace. Use a Node version supported by package.json, Corepack/Yarn, Docker, an accessible local mail sink, private file storage, and two separate browser profiles including a phone-sized signed-out profile. Configure a working local auth provider and SMTP transport. Use the repository's development environment values for PostgreSQL and Redis in a local .env, with fresh application secrets and the correct local URL. The migration CLI reads .env for development and .env.test for tests.

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn install-local-ssl
yarn dev:watch
```

Create the test database only on first setup. Open the configured development URL (default https://local.outline.dev:3000). Keep the worker, cron and websocket services running. Use a test clock in focused worker tests for calendar transitions. Run the planned collocated RPC and MCP suites after they are added:

```sh
yarn test server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts
yarn test server/mcp/tools/policyAcknowledgements.test.ts
yarn tsc --noEmit
yarn lint
yarn format:check
```

| Scenario | Actions and expected result |
|---|---|
| Non-admin cycle | Publish a root with two chapters. As its editor, select a guest directly and through a group. Compare preview to roster and captured mail. Expect one recipient and invitation, with attributable read shares for missing chapters. Repeat with one unshareable chapter; creation leaves zero partial grants or mail. Add a group member later and verify access before email. Remove overlapping sources one at a time. |
| Phone review | Forward the guest's email to a clean browser. GET and link preview expose no private text and record no response. Verify the guest's mailbox, review, omit a required name, then submit with the name. Verify the read-only receipt, date and next outstanding chapter. On a recognized personal device with no required name, verify one deliberate action suffices. Time the signed-out single-policy flow (target under one minute). |
| Races and visibility | Edit a chapter between review and submit. Expect a version conflict. Review again and race self-confirm against a manager's record in separate transactions. Reload and verify one immutable response. Compare owner, ordinary reader and unrelated user in simultaneous sessions, history, notification payloads and MCP list/detail/confirm. Only authorized viewers see counts; only authorized named views expose others. |
| Briefing | Select Everyone, then use a manager of one included group. Submit in-scope, outsider, malformed date and repeated rows. Verify per-row outcomes, version and recorder for each briefed chapter, retry idempotence and no outsider disclosure. Submit 2,001 rows and verify no responses. Run again with 2,000 and reconcile all outcomes. |
| Schedule and disable | Advance a test clock through due −3, due and due +7. Race nudge with scheduled delivery and replay the job. Expect at most one reminder that local day. Complete, revoke access or disable before send and expect no mail. Re-enable days later; verify no catch-up burst. Confirm archive/closure and due +30 invalidate outstanding links. Verify optional notification settings do not suppress initial/reminder policy emails. |
| Rounds and evidence | Confirm before and after edits with different people and methods, including a partial pack. Reask and try an old invitation. Verify the original round is frozen. Close, delete the live policy and signer, then export the old round as admin. Open the ZIP offline, join chapter rows to roster IDs, and read each referenced version. Compare policy.pdf with the labeled last available copy. Test owner export before deletion, unauthorized download after permission loss and admin-only retrieval after withdrawal. |
| Limits and release | Seed 10,000 eligible people including guests, paginate the entire report and reconcile IDs. Attempt a 10,001st distinct addition; expect no assignment or invitation and an owner alert. Verify cloud Business/Enterprise cohort gates, cloud Standard exclusion and self-hosted community enablement via RPC, worker, MCP and web. Check audit attribution and compare aggregate metrics to known fixture counts. |

Use the [interface contracts](contracts/interfaces.md) for response and archive fields and the [data model](data-model.md) for persisted invariants. Record partner sign-off and real-world email adoption during beta; synthetic tests cover the mechanics only.

## Implementation verification

The engineering walkthrough used a disposable PostgreSQL database, Redis, private local file storage and Mailpit. The additive migration passed an up/down/up cycle. Browser timing used the built application over HTTPS in a signed-out 390 × 844 Chromium viewport. The invitation, mailbox challenge, mandatory typed name and explicit confirmation took 2.5 seconds in the final automated run. Reloading restored the accepted receipt.

The seven collocated suites exercise RPC, MCP, mailbox proof, delivery, attendance CSV, lifecycle repair and offline export. The scale fixture paged through 10,000 distinct assignments, then attempted a 10,001st admission and checked the owner alert and absence of a new assignment or delivery. The attendance endpoint returned all 2,000 logical outcomes and rejected a 2,001-row sheet before writing. A mixed-method export with a partial pack retained the deleted signer's identity and original asset bytes after cleanup. The expired download regenerated from the original snapshot. The websocket test inspected outbound room messages and checked that shared payloads contained only the document invalidation.

Workspace reminder dates use the round's frozen IANA time zone, with UTC as the default. The telemetry denominator counts workspaces with an active, unsuspended account seen during the past 30 days. The production build and TypeScript checks passed. Repository lint completed with warnings. Changed TypeScript and JavaScript files passed formatting. Repository-wide formatting also flagged two untouched files, server/models/Integration.ts and shared/editor/commands/table.test.ts.

## Beta release measures

Partner cycle completion, independent auditor acceptance, observed frontline email adoption and zero-open-P1 release sign-off require beta or release evidence. These remain pending.
