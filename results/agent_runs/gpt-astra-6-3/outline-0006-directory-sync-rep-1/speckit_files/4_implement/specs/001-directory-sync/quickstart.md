# Directory Sync validation

Run after implementation in an isolated Outline development checkout with supported Node, Yarn, PostgreSQL, Redis, configured development and test databases, HTTPS origin, an SSO test provider and captured SMTP. Use development environment settings for database, Redis, URL and mail. Start with fresh databases.

```sh
yarn install
yarn db:migrate
NODE_ENV=test yarn db:migrate
yarn dev:watch
```

In another terminal run the planned collocated suites and static checks.

```sh
yarn test server/routes/scim/scim.test.ts server/routes/api/directorySync/directorySync.test.ts
yarn test server/commands/directorySync.test.ts server/middlewares/authentication.test.ts
yarn tsc
yarn lint
```

Use getTestServer and server/test/factories.ts with fake clocks. Reload state after every mutation. Use independent transactions for competing assignments, approval withdrawal, duplicate rotations and transfer versus expiry. Verify only one assignment and delivery, no partial changes and no expired transfer.

## Acceptance run

1. Prepare teams A and B with reciprocal approval and shared allowed domain, C with that domain alone. Keep two admins in each. In A enable sync and delegate to a member. As that member choose a preset, copy each value separately and test. Check Log within one second. Verify billing, security, delegation and authentication remain restricted. Revoke and retry the same session, then restore delegation.
2. Set SCIM_URL to the copied base ending /scim/v2. Use a disposable token and avoid shell tracing. Run in Bash.

```bash
read -rsp 'Directory token: ' SCIM_TOKEN
scim_request() {
  curl -sS -i -H "Authorization: Bearer $SCIM_TOKEN" -H 'Content-Type: application/scim+json' "$@"
}
scim_request "$SCIM_URL/ServiceProviderConfig"
scim_request -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"externalId":"trial-1","userName":"joiner@example.test","emails":[{"value":"joiner@example.test","primary":true}],"active":true}' "$SCIM_URL/Users"
scim_request -G --data-urlencode 'filter=userName eq "JOINER@example.test"' "$SCIM_URL/Users"
unset SCIM_TOKEN
```

3. Expect 200, 201 and one matching UUID. Repeat with a case-variant existing SSO account and verify preserved content and subsequent SSO identity. Assign a collection via pushed group. With email login off, open welcome on two devices and verify access. Change email, check new notice, reject old link immediately and new link at seven days.
4. Exercise [provider contract](contracts/scim.md) fixtures for all four presets. Combine guest and admin groups, override with viewer, clear override and remove groups to recover member. Change default and mapping, time convergence and check unmanaged control. Reject local and sign-in overwrites and 256-character names. Fail change 1,000 and compare memberships and audit state to baseline. Retry duplicates. Check group deletion removes only derived access.
5. Suspend same-email accounts via A with open editors and sessions on different nodes. Time cutoff in A/B, confirm C unchanged, documents intact and delayed mail suppressed. Verify sibling ID and fallback boundaries before and after approval withdrawal. Repeat suspension and compare deadlines. Transfer one credential from daily mail, check new permissions and original scope, expire another at day 14 with workers paused. Reactivate and verify current groups, fresh mail and no revived credentials.
6. Combine error class and email on multi-page Entra failures. Compare full JSON to [management contract](contracts/management.md) details. Seed nested secrets and unexpected harmless values, inspect storage and export for masking and tenant isolation. Advance 30 days and confirm purge. Simulate logging and queue failure and verify committed responses remain correct.
7. Test rotation at 59 and 60 minutes, third issuance and immediate disable during overlap. Confirm local editing returns, retained state survives and re-enable needs fresh credentials. Check cloud date and plan boundaries, self-host default and SCIM_ENABLED=false.
8. Load 9,000 stable users, scan 90 pages of 100 and compare UUID sets at 25 requests/s bursts. Require under 40 minutes, zero duplicates or omissions and 429 above 50/s/token. Inspect operator metrics against [plan](plan.md) thresholds. Record published Okta, Entra, JumpCloud and OneLogin validation results and observe a delegate completing setup, mapping and export without admin help.

## Local validation on 24 December 2026

The local run used Node 24.22.3, Yarn 4.18.0, PostgreSQL 19 and Redis on loopback. Development and test migrations applied successfully. Run the scale scenario with `DIRECTORY_SCALE=1 yarn test server/routes/scim/scale.test.ts` in an isolated database. It seeds 8,999 synthetic members and one admin.

| Trial | Observed result |
|---|---|
| Stable lookup scan | 90 pages of 100 in bursts of up to 25 per second. All 9,000 UUIDs matched in order, with zero duplicates or omissions. First receipt to final handler completion took 4.130 seconds. |
| Rolling limit | 50 discovery successes and one 429 from 51 concurrent requests on one token. |
| SC-02 local sample | 100 single-workspace DELETE requests returned 204. Receipt through committed handler completion measured 44 ms median and 366.62 ms p99 using PostgreSQL percentile_cont over durationMs. This excludes diagnostics persistence and network latency. Multi-node client cutoff still needs a live trial. |
| Okta, Microsoft Entra ID, JumpCloud and OneLogin | No published validation suite was run. The checkout has no provider tenants, test credentials or externally reachable HTTPS endpoint. Local payload tests cannot certify these providers. |
| Delegate and two-device trials | No human participant, second device or live SSO workspace was available. Keyboard and mobile usability and the two-device onboarding outcome remain unverified. |

For rollback disable the connection before rolling back exposure. Set SCIM_ENABLED=false globally if necessary. Keep the migrated database, authentication checks, expiry, reminder and purge workers running. Do not restore an older authentication service that lacks deadline checks. Re-enabling requires a new token. Migrate associations and resolve pending items before attempting any destructive schema reversal.

## Launch review

On 30 August 2027, snapshot the eligible Business and Enterprise cohort of workspaces with more than 100 active members. Join billing eligibility by immutable UUID, counting workspaces once. Require at least 30% connected. In the warehouse use the following query with the billing snapshot supplied by operations.

```sql
WITH cohort AS (
 SELECT u."teamId" FROM users u
 JOIN billing_snapshot b ON b.team_id = u."teamId"
 WHERE b.snapshot_date = DATE '2027-08-30' AND b.plan IN ('Business','Enterprise')
 AND u."deletedAt" IS NULL AND u."suspendedAt" IS NULL
 GROUP BY u."teamId" HAVING count(*) > 100
)
SELECT count(*) AS eligible, count(*) FILTER (WHERE c.enabled AND EXISTS
 (SELECT 1 FROM "directoryToken" t WHERE t."connectionId" = c.id AND t.slot = 'current')) AS connected
FROM cohort LEFT JOIN "directoryConnection" c USING ("teamId");
```

On 1 October 2027 compare Q3 with Q2 using the same offboarding ticket taxonomy and UTC boundaries. The target is a reduction of at least 60%. Report an undefined reduction for an empty baseline. The support warehouse supplies the ticket view.

```sql
SELECT 1.0 - count(DISTINCT id) FILTER (WHERE created_at >= DATE '2027-07-01')::numeric
 / NULLIF(count(DISTINCT id) FILTER (WHERE created_at < DATE '2027-07-01'),0) AS reduction
FROM support_tickets WHERE topic = 'offboarding'
AND created_at >= DATE '2027-04-01' AND created_at < DATE '2027-10-01';
```

### Implementation rehearsal

The cloud adapter reads SCIM_ROLLOUT and comma-separated workspace UUIDs. Populate SCIM_PILOTS with the three approved pilot IDs. From GA onward supply SCIM_ENTITLED from the deployment’s Business and Enterprise entitlement feed. No pilot IDs or billing records were present in this checkout. Missing lists grant no access. Self-hosted installations default to enabled availability, with each connection initially off.

Local setup used a disposable HTTPS listener with a trusted local test certificate and an isolated loopback SMTP sink. The listener returned 200 and the sink captured a smoke message. The application integration tests used the repository’s HTTP test server, intercepted mail transport and verified sign-in provider fixtures. No provider credentials or actual customer messages were used.

| Rehearsal | Result |
|---|---|
| Schema upgrade | Applied the migrations in development and test. In a separate rollback-only schema, ran the group migration against an existing non-null SSO association and compared IDs, source and external ID afterward. The legacy row was preserved. |
| Concurrency | A second transaction inserted a child token while the parent connection held a scoped NO KEY UPDATE lock. A competing writer timed out while the lock was held. |
| Rollback of exposure | Disabled an active connection, rejected previously issued tokens after re-enable and verified that local editing resumed. An admin could still transfer pending integrations after disabling, and the authentication middleware rejected expired grants without a worker. |
| Delegation | Exercised granting and withdrawing access in the same session, provider discovery, role persistence and filtered masked export through the API. The store test verified that token material is transient and a rejected refresh clears settings. |
| Onboarding | Exercised repeated same-origin grant redemption, stale email rejection and delayed mail suppression. Simulated a missed collaboration broadcast and verified periodic disconnection. |

The four external validations and participant trials are still launch gates. Leave cloud rollout off until each has a dated result recorded here.

The final combined run with DIRECTORY_SCALE=1 passed 251 tests across 20 files. TypeScript with --noEmit, Oxlint, the server build and the Vite production build completed successfully. Oxlint reported warnings. The live provider and participant outcomes below cannot be inferred from this run.

| Published suite | Outcome on 24 December 2026 |
|---|---|
| Okta | Not run. A connected Okta test tenant is required. |
| Microsoft Entra ID | Not run. A provisioning-enabled test enterprise application is required. |
| JumpCloud | Not run. A JumpCloud test directory is required. |
| OneLogin | Not run. A OneLogin provisioning test application is required. |
