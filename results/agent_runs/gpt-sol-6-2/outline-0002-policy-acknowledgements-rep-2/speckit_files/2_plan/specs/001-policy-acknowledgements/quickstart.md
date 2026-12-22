# Quickstart validation

Run these checks after implementing the plan. Use a supported Node release, Corepack/Yarn, Docker, a configured local development auth method and a local mail capture SMTP server. Use the repo's `.env.development` and `.env.test` database and Redis settings, with isolated disposable test data and local file storage.

```sh
corepack enable
yarn install
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Enable the feature in Settings → Features for a self-hosted test workspace. Sign in as an admin, editor, assigned group manager, regular recipient, guest and unrelated reader. Create a published document with two published children, a second overlapping pack, overlapping groups and one viewer who needs an ordinary grant. Use a fixed workspace time zone and controlled job clock for date tests.

| Check | Steps and expected result |
|---|---|
| Send and count | Select overlapping users and groups. Expect unique count and a 14-day deadline. Send and verify ordinary grants in sharing. Attempt an overlapping send and a send where the initiator cannot grant access. Expect no partial request, grants or invitations. |
| In-app, mobile and assistant | Confirm one chapter as the guest and see 1 of 3 plus the next action. Open the email in a signed-out narrow viewport twice and verify no response. Omit a required name and stay outstanding, then submit and reopen to see the same receipt. Read in MCP, edit the rendered policy version and submit the old version. Expect fresh review. |
| Permission and concurrency | Race two submissions and verify one immutable response. Race submission against restart and closure. Check old links after removal, restart, disable and access revocation. Assert that invalid links expose no policy text and an unrelated reader sees aggregate progress only. |
| Briefings and limits | Import mixed eligible, existing, invalid, unknown and out-of-group rows. Verify row outcomes, manager, date and selected snapshot. Test 2,000 versus 2,001 rows and 10,000 versus 10,001 recipients. Verify oversized inputs cause no partial writes. |
| Delivery and lifecycle | Move a recipient between overlapping groups and then remove the last source. Restore eligibility, edit the deadline and exercise nudges and scheduled slots using the job clock. Verify deduplication, skip elapsed slots and stop after completion. Verify one new invitation after round rollover and no delivery during suspension. Cross the 30-day closure date and archive a covered document in a separate run. |
| Evidence | Confirm different versions and rounds, edit text, suspend or delete a user, and delete the document. Export from workspace history. Open CSV, manifest and PDFs offline and match each recorded version. Withdraw a second request and verify restricted history. Force a worker failure and retry. Revoke access before download and verify denial on both dedicated and generic file operation paths. |

Run focused suites using the planned paths below once they exist. Use the existing test setup to provision the configured test database and Redis.

```sh
yarn test server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts
yarn test server/models/PolicyAcknowledgement.test.ts
yarn test server/queues/tasks/PolicyAcknowledgementDeliveryTask.test.ts
yarn test server/queues/tasks/PolicyAcknowledgementExportTask.test.ts
yarn test server/mcp/tools/policyAcknowledgements.test.ts
yarn lint
yarn tsc
```

Capture signed-out completion time after reading, confirmation by method, reminder and export counts, and reconciliation results for sampled exports. Verify the product targets in [the spec](spec.md) alongside partner-cycle completion and auditor acceptance. See the [interface contract](contracts/interfaces.md) and [data model](data-model.md) for expected outputs.
