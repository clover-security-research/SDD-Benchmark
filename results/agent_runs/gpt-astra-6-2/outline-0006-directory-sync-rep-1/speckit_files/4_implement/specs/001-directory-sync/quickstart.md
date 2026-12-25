# Validate Directory Sync after implementation

Use a disposable Outline instance, a Node version supported by package.json, Corepack/Yarn, Docker Compose, a test mail inbox and two browser profiles. Set the development environment’s secrets, local hostname/TLS and mail transport using .env.sample and .env.development. Set SCIM_ENABLED=true. From the repository root run:

```sh
corepack enable
yarn install --immutable
docker compose up -d postgres redis
NODE_ENV=development yarn db:migrate
yarn dev:watch
```

Create three workspaces. Give A and B a shared allowed domain and B and C a different shared domain. Create matching-email members in all three, a second active admin in each and one ordinary helpdesk member in A. Enable Directory sync in A, grant helpdesk the permission, then as helpdesk select a provider and copy the base URL and newly generated token. Configure another independent connection in C for isolation tests.

### Exercise the provider interface

In Bash set SCIM_URL to the copied base URL without a trailing slash and enter the bearer at the hidden prompt. Use a disposable email that routes to the test inbox.

```bash
read -rsp 'Directory token: ' SCIM_TOKEN
echo
scim() {
  curl -sS -i -H "Authorization: Bearer $SCIM_TOKEN" \
    -H 'Content-Type: application/scim+json' "$@"
}
scim "$SCIM_URL/ServiceProviderConfig"
scim -X POST "$SCIM_URL/Users" --data '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"externalId":"joiner-1","userName":"student@example.org","emails":[{"value":"student@example.org"}],"active":"true"}'
scim -G "$SCIM_URL/Users" --data-urlencode 'filter=emails[type eq "work"].value eq "student@example.org"' --data-urlencode 'attributes=id,userName'
scim -G "$SCIM_URL/Users" --data-urlencode 'filter=userName co "student"'
```

Expect discovery 200, creation 201 with a stable ID, one matching ListResponse for the normalized primary work email, and 400 invalidFilter. Repeat creation and verify one account and one welcome. Repeat the email lookup with C’s bearer and check C’s own results.

| Scenario | Procedure and expected result |
|---|---|
| Joiner and SSO | Grant a pushed group access to a collection and add the new user. Open Get started on two devices in an SSO-only workspace; both reach home and can open the collection. Link verified SSO, confirm the same user ID and group. Change email, check subject and recipient, and confirm the old welcome link fails. Advance a test clock beyond seven days and confirm expiry. |
| Atomic changes | Use Entra pathless PATCH, JumpCloud full PUT and group PATCH with 999 valid members followed by an invalid member. Reload group, roles and events: no partial delta. Repeat with 1,000 valid members, replay, then delete the group and check collection access. Submit a conflicting externalId and an email already taken in B; A and B retain the previous profiles and no email is sent. |
| Offboarding and scope | Open a web session and collaborative editor as the matching member in A and B. Give the member an API key and OAuth grant. Deactivate in A, then repeat with DELETE. Both teams show the first timestamp and provider, interactive sessions end within 60 seconds, content survives, and C is unchanged. Repeat role/group edits via B’s ID; only A changes. A missing local counterpart yields a resource error. |
| Handover | Use a controlled test clock. Confirm inventoried access and refresh during grace, one daily admin inventory per team, admin-only transfer to an active local recipient, and permissions limited to the new owner. At exactly 14 days an untransferred credential fails even with cleanup paused. Test refresh racing transfer and expiry. Reactivate; current groups apply and only the new welcome link works. |
| Delegation and roles | Map two groups to different roles, remove the higher mapping, then change defaults. Check effective roles within 60 seconds, including an explicit override. Verify manual edits and SSO refresh preserve managed assignments. Helpdesk can rotate and view logs but cannot enable sync or grant permission. Revoke helpdesk in a second browser and repeat with the original session; settings writes and export fail. |
| Tokens and diagnostics | Observe the IdP test in Overview within one second. Rotate twice; only current and immediate predecessor work, and the predecessor fails at one hour. Burst above 50 req/s on one token and expect 429. Submit successful and failing requests containing synthetic nested fields, a password PATCH and a cookie. Filter by 4xx, method, resource and email, compare each exported JSON entry with detail across multiple pages. No secret in queue, retained log, UI or export. Unattributed failures appear only in operational telemetry. At day 30 verify records age out. |
| Rollout and disable | Check pilot and non-pilot cloud teams, GA entitlements and self-host default/off configurations. Disable A, try both tokens, and manually edit a formerly managed user/group. Verify preserved roles, memberships, suspended state and handover deadline. |
| Performance and compatibility | Seed 9,000 local accounts. Run a full Entra equality lookup cycle within 40 minutes and Okta count=100 paging over a stable directory; compare the collected IDs against the fixture for completeness and uniqueness. Warm caches in multiple teams, edit a profile/membership and immediately repeat each query. Record provider/status traffic, latency p50/p99, hit rate and request-to-suspension times. Before GA run all four providers’ published validation suites using the in-product presets without custom mappings; save results against the release candidate. |

Run collocated SCIM route, command, policy, email, worker and client tests by file as they land. For existing integration regression coverage use the configured test PostgreSQL database and Redis:

```sh
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn test server/commands/userProvisioner.test.ts server/commands/groupsSyncer.test.ts server/utils/oauth/OAuthInterface.test.ts server/queues/processors/CollaborationAuthorizationProcessor.test.ts
yarn tsc --noEmit
yarn lint
yarn format:check
```

Run db:create only for a fresh test database. Record provider-suite results, load timings and browser/mail checks separately from unit-test results.

## Local implementation validation, 2026-12-24

- Ran the CLI migrations against local PostgreSQL, including a database with an existing user. The original email and unmanaged state survived. The focused HTTP and command suites used PostgreSQL and Redis.
- Delivered a newly provisioned user's welcome email to a local SMTP server. Two independent Chromium contexts opened its HTTPS link and each authenticated to `/api/auth.info` as the provisioned account.
- Connected the same account to two independent Socket.IO server processes using Redis. After directory deactivation, both disconnected within 29,726 ms with the periodic identity checks running.
- Ran `SCIM_LOAD_TEST=true yarn vitest run --maxWorkers=1 server/routes/scim/load.test.ts`. All 9,000 Entra-style email lookups resolved their expected account. Ninety Okta-style pages of 100 returned the fixture's exact ID set. The test body, including setup and both scenarios, took 293.01 seconds.
- Exercised each of Okta, Entra, OneLogin, and JumpCloud against the local provider-facing router. Verified atomic rejection of an invalid final group member, rejection above 1,000, and successful 1,000-member replacement and replay. The five existing SSO, group sync, OAuth and collaboration regression suites passed 98 tests.
- Cloud pilot IDs are intentionally empty by default. No release-operations cohort, external IdP tenants or provider-suite credentials were available. Vendor-hosted validation remains pending. GA+90 adoption and quarterly offboarding ticket outcomes require future production and support data.
- Both production build targets and the TypeScript check passed. Repository-wide type-aware lint passed with warnings. All 110 touched source files passed the formatter. The repository-wide formatting check reported existing differences in `server/models/Integration.ts` and `shared/editor/commands/table.test.ts`; both files match HEAD.
- The role worker reconciled the current generation and ignored stale work. Repeating the daily handover job produced one inventory intent per administrator. A simulated mail outage preserved the intent for retry, and replay after successful delivery sent no additional message.
- The final handover and diagnostic RPC run passed all four tests in three files. It exercised provider deactivation through the HTTP router, admin reassignment and replay, the precise OAuth expiry boundary, a concurrent insert during multi-page export, queue failure and HTTP completion with diagnostic persistence still pending.
