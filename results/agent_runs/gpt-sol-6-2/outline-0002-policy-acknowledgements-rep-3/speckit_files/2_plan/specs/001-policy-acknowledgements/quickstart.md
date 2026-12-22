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
