# Directory Sync validation guide

Run after implementation. Use a disposable instance, test identities, PostgreSQL and Redis, the repository-supported Node and Yarn from package.json, and an SMTP capture service. Configure `.env` from `.env.sample` with the instance URL, generated secrets and local service endpoints. Configure a public HTTPS test origin if running provider validators.

```bash
yarn install
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Directory Sync uses a nonunique case-insensitive email index for historical accounts. The directory reports ambiguous normalized local matches as conflicts and leaves the accounts untouched. The disposable PostgreSQL baseline had no duplicate normalized local addresses before feature data was loaded.

The first handover integration is Linear workspace embedding. Selecting a successor preserves the embed configuration. The successor must reauthorize the original Linear workspace before ownership can change.

Run targeted Vitest files after they are added alongside the code. The planned entry point for protocol tests is `server/routes/scim/scim.test.ts`.

```bash
yarn test server/routes/scim/scim.test.ts
yarn tsc
yarn lint
DIRECTORY_SYNC_LOAD_TEST=1 yarn test server/routes/scim/load.test.ts
```

## Provisioning and delegation

1. Create three workspaces sharing a verified allowed domain, with two active administrators in each affected workspace. Enable Directory Sync in the origin and delegate to an active member. In that member's session, open Directory sync, choose a preset and issue a test token. Verify access to the Directory sync surface and denial of unrelated admin RPCs and delegation controls.
2. Copy the endpoint and token. Run the following smoke requests. Expect discovery 200, user creation 201 and an immediate filtered list containing that user. Check the connection test log within one second.

```bash
read -rsp 'Test SCIM token: ' SCIM_TOKEN
export SCIM_BASE=http://localhost:3000/scim/v2
curl -fsS -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/ServiceProviderConfig"
curl -fsS -H "Authorization: Bearer $SCIM_TOKEN" -H 'Content-Type: application/scim+json' \
  -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"externalId":"joiner-1","userName":"joiner@example.test","name":{"formatted":"Test Joiner"},"active":true}' \
  "$SCIM_BASE/Users"
curl -fsSG -H "Authorization: Bearer $SCIM_TOKEN" \
  --data-urlencode 'filter=userName eq "joiner@example.test"' "$SCIM_BASE/Users"
unset SCIM_TOKEN
```

3. Provision over an existing differently cased email and verify the original ID and documents. Exercise conflicting external ID/email, cross-team ID, and rollback on invalid mixed PATCH. Verify persisted resources after each call. On an SSO-only workspace, open the captured welcome link in two clean browser sessions and verify first SSO sign-in resolves the same account. Verify link rejection after expiry, email change and suspension.
4. Rotate the token, verify both work during the hour, and advance a controlled test clock to verify expiry. Revoke delegation and verify APP denial. Disable sync and verify provisioning denial and local edits to formerly managed fields. Test self-host opt-out and the cloud preview and GA eligibility matrix using deployment fixtures.

## Scope, roles and lifecycle

1. Approve a link on both sides between two workspaces only. Verify a one-sided or revoked link cannot authorize alternate IDs. In the approved state use a linked account ID for GET and PATCH and confirm prior-email matching on address changes. Assert the third workspace remains untouched. Attempt edits where target email ownership conflicts and verify the entire write rolls back.
2. Push groups with competing Admin and Guest mappings, assign an explicit role, then remove it and the memberships. Verify Admin wins the mappings, explicit overrides it and removal falls back to the default. Confirm default and mapping changes settle within one minute, bulk writes apply 1,000 members together, and invalid references or overlong names leave the prior group intact. Verify managed-field edits through both UI and direct application RPCs are rejected.
3. Before offboarding, establish web sessions, collaboration and websocket connections, API keys and OAuth access and refresh grants in both linked workspaces. PATCH inactive, verify all access stops within 60 seconds and content remains, then repeat the update. Verify one handover window, daily reminders and expiry with a controlled clock. Transfer an eligible integration to an active member, then reactivate from SCIM. Verify current group membership, fresh welcome, independent suspension preserved, and previously revoked credentials still rejected.

## Diagnostics, load and provider acceptance

1. Send success, conflict, invalid filter, oversized input and rate-limit cases. Assert a consistent SCIM error envelope. Verify combined filters yield identical viewed and downloaded entries at a fixed cutoff. Include nested secrets and sensitive PATCH values and confirm none are stored or exported. Backdate rows around the retention boundary. Check connection isolation and no workspace log for unresolved credentials.
2. Seed 9,000 managed users and page an unchanged data set, verifying each ID appears once. Run an Entra lookup cycle within 40 minutes and burst 25 requests per second with no throttles. Verify enforcement at more than 50 requests per second per token, audit attribution and provider/status latency metrics. Measure request receipt through effective cutoff to confirm median under five seconds and p99 under 60 seconds.
3. Run Okta, Entra, JumpCloud and OneLogin validators or equivalent create, lookup, update, deactivation and group acceptance flows using the corresponding setup preset. Include request fixtures for the four normalization rules in the [SCIM contract](contracts/scim-v2.txt).


## Rollout measurement

- SC-001 uses the daily outline.directory.adoption.eligible and outline.directory.adoption.connected gauges for entitled cloud workspaces with more than 100 active members. Record both values at GA and compare connected divided by eligible on day 90 against 30%.
- SC-003 uses the support system's quarterly count of tickets tagged offboarding. Use the complete quarter before GA as the initial comparison period. Compare each complete post-GA quarter against its preceding quarter and track the percentage decrease against 60%. This checkout contains no production entitlement or support ticket data, so both production baselines await the corresponding rollout and support exports.
