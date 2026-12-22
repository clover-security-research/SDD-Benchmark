# Validation quickstart — Policy acknowledgements

Run these scenarios after implementation in a local development workspace. Use the repository's supported Node version, Yarn, Docker, a local SMTP capture service, the planned Chromium worker runtime and a mobile browser or responsive viewport. Configure `.env` using `.env.sample` for app URL, secrets, local PostgreSQL/Redis, private storage and SMTP capture. Use local HTTPS for capability cookies.

From the repository root:

~~~sh
corepack enable
yarn install
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
~~~

Create an admin, policy editor, group manager, active member, viewer, guest and unrelated reader. Seed an eligible group, two overlapping recipients, a published root and chapter, and an inaccessible published document. Use [planned interfaces](contracts/interfaces.md) for direct concurrency checks and [data-model invariants](data-model.md) for persisted outcomes.

| Scenario | Procedure and expected result |
| --- | --- |
| Enrollment and overlap | Preview the group plus a direct member and guest. Count distinct people and default due date to 14 days. Submit with an inaccessible chapter and an editor lacking sharing authority. Confirm no partial grants, request or email. Grant authority and retry. Run concurrent creates sharing a covered document and verify only one opens. |
| App and signed-out email | Edit the live chapter after issue. Open its email action signed out at phone width and confirm the issued text is shown. Run GET-only previews and verify zero evidence. Submit a blank then valid typed name. Race an app submission for the same chapter and verify both valid submissions resolve to one first response. Verify pack progress and next chapter, complete the pack, and verify To confirm clears. Revoke an outstanding invitation and confirm generic failure and successful fresh replacement. |
| Audience and pause | Add an accessible group member and an inaccessible member without grant authority. Verify one initial email for the eligible addition and a named owner issue for the blocked addition. Remove overlapping sources one at a time, suspend a user, and verify counts and email eligibility. Pause the workspace and verify prompt and delivery suspension, available authorized history and independent expiry. Resume and verify missed slots are not replayed. |
| Schedule and retry | Control the test clock across before-due, due and weekly dates, including workspace midnight and a daylight saving transition. Race manual and scheduled attempts across workers and verify one SMTP handoff per recipient/request/day. Simulate a known pre-handoff failure and an ambiguous handoff. Verify eventual eligible dispatch for the first and no replay for the second. Complete, close or withdraw and verify no later reminders. |
| Briefing import | Submit eligible IDs and CSV rows with duplicates, unknown and ambiguous email, out-of-group users and invalid dates. Verify row outcomes and retained version, recorder and briefing date attribution. Test 2,000 rows and reject 2,001 before evidence is written. Test 10,000 recipients and reject overflow without partial initial enrollment. |
| Live progress and history | Observe updates without reloading. Verify reader aggregates, recipient own evidence, manager roster and owner/admin report visibility in app and API. Check MCP authorization and stale version handling. Reissue after an edit and use the old link, then close or withdraw and delete the source. Depart a confirmed user. Verify historical statuses, responses and version references survive. |
| Export and recovery | Request ZIP and retrieve via the email link. Check CSV references and PDF text/metadata against retained versions, including non-Latin content, unconfirmed issued rows and single-version naming. Revoke report access before opening the download link and verify denial. Restore a backing database and private storage snapshot and verify evidence remains retrievable. |
| Rollout and pilot | Exercise self-hosted, eligible cloud, ineligible cloud, gated and workspace-disabled configurations. Verify audit events for all required mutations and export. Time signed-out confirmation from the email action after reading and evaluate SC-001 and SC-005 with pilot results and auditor review. |

Run the new collocated suites and static checks after implementation. The feature suite filename below is planned.

~~~sh
yarn test server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts
yarn tsc --noEmit
yarn lint
yarn format:check
~~~

## Implementation verification

The local acceptance environment used Node 22.23.5, Yarn 4.18.0, PostgreSQL, Redis, Mailpit, and a local HTTPS certificate. Both migrations applied in development and test and passed a rollback and reapply.

- Enrollment accepted 10,000 distinct recipients and rejected the next recipient without reserving coverage. Concurrent requests for the same source produced one open request. Slug input persisted the canonical document ID.
- Concurrent confirmation attempts reused the first evidence. Reissue rejected the old round and retained its evidence. Group reconciliation handled additions, removal, revoked invitations, and rejoining. Expiry finalized elapsed rounds during a workspace pause.
- Briefing tests accepted 2,000 CSV rows, rejected overflow, and exercised ordered recorded, duplicate, invalid, and ineligible outcomes. Manual and scheduled reminders shared one calendar-day slot across a daylight saving boundary.
- The built web service and queue worker sent one initial message to Mailpit. Over HTTPS, a passive visit recorded no evidence and the deliberate signed-out form submission recorded a confirmation. The retained confirmation page rendered at 390 × 844 in Chromium.
- The authorized private ZIP contained an issued PDF and its CSV reference after source deletion. A different workspace admin could not download the requester’s file. Chromium produced extractable Arabic and Japanese text. Retained attachment bytes survived deletion independently of the source attachment. A PostgreSQL dump restored retained response and version records into a separate database.

The browser binary requires a Linux worker runtime that supports Chromium’s sandbox. Local PDF verification ran Debian Chromium and Noto fonts in a disposable sandbox-capable container with networking disabled. `CHROMIUM_PATH` can select the executable in a worker deployment.

The checkout’s Slack integration delivers collection-channel posts. Policy acknowledgement notifications use transactional email and the recipient’s in-app inbox.

Build, TypeScript, and lint completed. Formatting passed for the changed files. The repository-wide formatter reported existing formatting differences in `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`.

SC-001 pilot timing and SC-005 adoption, design-partner completion, and auditor acceptance require external participants.
