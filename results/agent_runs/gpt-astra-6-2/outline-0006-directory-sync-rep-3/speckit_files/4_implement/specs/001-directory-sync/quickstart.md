# Validate Directory Sync in a development checkout

Run after the feature has been implemented. Use a disposable installation, a supported Node version from package.json, Corepack/Yarn, Docker Compose, curl, jq, a browser and a local SMTP capture service configured for Outline. Live provider validation additionally requires test tenants and a reachable HTTPS deployment.

## Start the stack

From the repository root, use the development database and Redis settings from .env.development. Configure the local SMTP host/port and sender, use the development URL and enable Directory Sync. For a fresh database:

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
yarn install-local-ssl
NODE_ENV=development yarn db:migrate
SCIM_ENABLED=true yarn dev:watch
```

Create workspaces A and B with one shared allowed domain and reciprocal admin approvals. Keep C unapproved with the same domain. Use two active admins per participating workspace so suspension can preserve Outline's last-admin invariant. Seed a matching existing SSO person in each team and a local manual group. Enable A and B in Authentication. Delegate a member in A, then use that account to select a preset and generate a credential. Set SCIM_BASE to the copied base URL and SCIM_TOKEN to the display-once value in a private shell.

```sh
curl -fsS -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/ServiceProviderConfig" | jq -e '.patch.supported'
person=$(curl -fsS -X POST "$SCIM_BASE/Users" \
  -H "Authorization: Bearer $SCIM_TOKEN" -H 'Content-Type: application/scim+json' \
  -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"externalId":"joiner-01","userName":"joiner@example.test","name":{"formatted":"Test Joiner"},"active":true}')
person_id=$(jq -er '.id' <<< "$person")
curl -fsSG "$SCIM_BASE/Users" -H "Authorization: Bearer $SCIM_TOKEN" \
  --data-urlencode 'filter=userName eq "JOINER@example.test"' | jq -e --arg id "$person_id" '.totalResults == 1 and .Resources[0].id == $id'
```

## Acceptance runs

| Exercise | Observable result |
| --- | --- |
| Welcome | With ordinary email login disabled, open Get started on two devices, then sign in via verified SSO. All sessions use the returned ID and assigned collections. Repeat assignment of an existing mixed-case address and check one binding, retained SSO/content and no duplicate welcome. Rename, try both links, advance the clock seven days. Only the current, unexpired link signs in. |
| Offboard | Open A/B/C web and collaborative editor sessions for the matching person. Deactivate by sibling ID from A and repeat. Measure from receipt until existing sockets close and protected HTTP, editor writes and fresh login fail in A/B. C continues. Reload users, memberships and documents. Reactivate after changing a pushed group while suspended. Verify current role/access and one welcome per reactivated account. |
| Handover | Exercise an existing API key and OAuth access/refresh grant before and during suspension. Advance a test clock by one day and run the reminder worker twice. Each admin gets one notice. Reassign one item and exercise both old-owner-only and new-owner-only resource boundaries. Original expiry/revocation, scopes and permission ceiling hold. Leave another item unresolved and advance to exactly day 14 with cron stopped. Use fails immediately. |
| Delegation | Member can copy URL/token, see a real request within one second, rotate and map roles. Direct admin toggle/grant, peer approval, billing and security operations fail. Revoke their grant while Logs is open and try export directly. An admin disables sync during rotation. Both tokens fail immediately, values survive and local edits work. Reconnect and use only a fresh credential. |
| Group and role integrity | Push two overlapping groups mapped to admin and viewer. Toggle explicit guest, remove the override, then remove the admin membership. Check guest → admin → viewer. Change default/mappings and measure all affected users within 60s. Reject local rename/member edits. Replace 1,000 members including one invalid ID, then repeat with valid IDs. Reload group, roles and collection grants after each. Failure changes nothing, retry creates no duplicates. A 256-character name returns field-specific invalidValue. |
| Workspace isolation | Run identical lists and email lookups first with A, then C tokens. Change email in B and repeat from A. Withdraw a peer approval and retry the formerly valid ID and cached email filter. Verify fresh results, 404 for out-of-scope IDs and no sibling-created accounts. Race rename with an existing email or conflicting externalId and verify all teams roll back. |
| Diagnostics | Submit a failed PATCH with an unknown attribute, a password operation and a cookie. Combine 4xx + PATCH + Users + email filters, compare detail and every JSON export row. Retained headers/body, response, timing and unknown shapes agree, credential material is absent throughout queues/storage/logs. An unattributable request produces only sanitized operational evidence. Simulate 30 days and run nightly purge. Expired rows disappear before physical deletion. |
| Provider and scale gates | Run Okta Runscope, Entra validator and JumpCloud/OneLogin provisioning flows against their presets without custom mappings. Verify create/link, group push, rename, suspend and welcome in each. Load 9,000 distinct accounts, run one equality search per person within 40 minutes including 25/s bursts, then enumerate pages of 100 unique IDs. Exceed 50/s on one token and check 429 without throttling a separate token. Collect p50/p99 suspension (<5s/<60s), maximum disconnect delay (≤60s), request latency and cache hits. |
| Availability | Exercise the rollout dates with test clocks, the three configured pilot IDs, another eligible paid team, a noneligible team and a self-hosted instance. Set SCIM_ENABLED=false and restart services. Settings disappear and direct provisioning is denied. |

## Automated regression checks

Use new collocated tests in the proposed server/routes/scim directory plus the existing sign-in, group-sync and websocket suites. Use a fresh test database configured via .env.test. Create the test database once, then migrate and run focused files:

```sh
NODE_ENV=test yarn sequelize db:create
NODE_ENV=test yarn sequelize db:migrate
yarn test server/routes/scim/users.test.ts server/routes/scim/groups.test.ts
yarn test server/commands/userProvisioner.test.ts server/commands/groupsSyncer.test.ts server/queues/processors/WebsocketsProcessor.test.ts
yarn tsc --noEmit
yarn lint
```

Use separate committed transactions for race tests and reload persisted rows. Exercise simultaneous assignment, disable vs. write, peer withdrawal vs. rename, mapping vs. membership, suspension vs. token refresh and reassignment vs. expiry. Simulate missed disconnect notifications and worker retries. Compare results with the [resource contract](contracts/scim.md), [operator actions](contracts/management.md) and [data invariants](data-model.md).

## Release measurements

The release calendar in `measurements.ics` uses UTC. Record each observation with the cohort extract time and source report identifier.

| Date | Measure | Definition |
| --- | --- | --- |
| 2027-08-30 | SC-001, GA + 90 days | At the snapshot, count distinct live Business/Enterprise workspaces with more than 100 active members. Use this count as the denominator. The numerator is workspaces in the same cohort with an enabled directory connection. Report both counts and the percentage against 30%. |
| 2027-10-01 | SC-003, first full quarter after GA | Count distinct offboarding support tickets opened from July 1 through September 30 UTC and compare with April 1 through June 30 UTC. Apply the same support taxonomy and deduplication to both quarters. Report both counts and 100 × (baseline − observed) / baseline against 60%. A zero baseline makes the percentage undefined. |

Both production observations are pending their scheduled dates.

## Local release evidence

On December 26, 2026, the opt-in HTTP scale gate completed 9,000 distinct equality lookups in bursts of 25 and verified all 9,001 workspace IDs (including the administrator) using 100-row pages. The test body, including setup and pagination, took 428.99 seconds against the local test services. A separate two-credential test verified that the 51st request received 429 and the other live credential still received 200.

The disposable workspace suites also exercised pilot/GA clock boundaries, delegated setup, disable/reconnect, welcome before SSO, concurrent account linking and OAuth refresh, and a 1,000-member replacement with rollback and idempotent replay. Live pilot rollback and provider-owned Okta, Entra ID, JumpCloud and OneLogin acceptance runs require their tenant environments.

With live notifications suppressed, one authenticated Socket.IO connection closed after 29,943 ms and one Hocuspocus editor connection after 29,946 ms. The old HTTP session was denied after 68 ms and a fresh welcome exchange after 84 ms. Across 100 separate accounts the receipt-to-confirmed HTTP denial was 52 ms at p50, 262 ms at p99 and 289 ms maximum. Run `DIRECTORY_LIVE_TEST=true yarn test server/routes/scim/offboarding.test.ts` to repeat. Set `DIRECTORY_MEASUREMENT_PATH` to a local file to append the numeric results.

The server and web production builds, TypeScript check and repository lint passed. The combined focused run passed 127 tests in 16 files. Its two opt-in live tests passed in the separate timed run above. Subsequent focused runs also covered simultaneous refresh and suspension, the day-14 transfer race, the last-admin configuration guard and role reconciliation.

Handover currently checks saved resource and operation permissions for document and collection integrations. Routes outside the implemented ceiling are denied. Full compatibility with all previously authorized integration operations remains open under T014.
