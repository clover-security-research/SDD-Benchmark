# Validate directory sync after implementation

Use a disposable checkout configured for local Outline development, a supported Node runtime from package.json, Corepack/Yarn, Docker, curl, jq, a working test SSO identity provider and an inspectable SMTP inbox. Configure the normal local .env with a reachable URL, generated application secrets, PostgreSQL, Redis, a sign-in provider and SMTP. Use the same development database/Redis settings as docker-compose.yml. Start from the repository root.

```sh
corepack yarn install --immutable
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Create workspace A with two active admins, an ordinary helpdesk member and a contractor; create B and C with an allowed domain also present in A and a matching contractor account in each. Give A two domains so B and C can exercise independent overlaps. Add D sharing a different domain only with B. Include an unrelated workspace with its own token. Configure a collection accessible through a pushed group, and seed a contractor-owned API key and OAuth grant. Keep these checks on disposable data.

## Connect and exercise the wire contract

In A’s Settings → Authentication enable sync. Grant the helpdesk member directory-manager access in Members. As that member choose Okta, copy the base URL and generate a token. Set SCIM_BASE to the copied URL and SCIM_TOKEN to the one-time value in a private shell. Run:

```sh
scim() {
  curl --silent --show-error --fail-with-body \
    -H "Authorization: Bearer $SCIM_TOKEN" \
    -H 'Content-Type: application/scim+json' "$@"
}
scim "$SCIM_BASE/ServiceProviderConfig" | jq -e '.patch.supported'
person=$(scim -X POST "$SCIM_BASE/Users" --data '{
  "schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],
  "externalId":"onboarding-1","userName":"hire@example.org",
  "emails":[{"value":"hire@example.org","type":"work","primary":true}],
  "name":{"formatted":"New Hire"},"active":"true"
}')
id=$(jq -er '.id' <<<"$person")
scim -G "$SCIM_BASE/Users" --data-urlencode 'filter=userName eq "HIRE@example.org"' \
  --data-urlencode 'attributes=id,userName' | jq -e --arg id "$id" '.Resources[0].id == $id'
scim -G "$SCIM_BASE/Users" --data-urlencode 'count=0' | jq -e '.Resources == []'
```

Repeat the POST. Expect the same account and one welcome message. Repeat with an existing mixed-case address and verify its UUID and documents survive. Exercise the remaining [wire operations](contracts/scim.md) including discovery by ID, group replacement and invalidFilter. Rotate twice; verify only current and immediate previous work and the overlap ends at one hour. On a controlled test clock send 51 requests inside one second with one token; expect throttling and verify a different token retains its own allowance.

## Acceptance runs

| Run | Pass condition |
| --- | --- |
| Welcome and SSO | Open Get started in two clean browser profiles in an SSO-only workspace. Both land on the workspace home with expected role and collection access. First verified SSO sign-in yields the same UUID. Change email; check the new address, exact heading and new link. Verify the old link fails after an address reversal, at day seven, and after suspension/reactivation. |
| Role and group authority | Push Admin and Guest mappings and add one person to both. Remove Admin and observe Guest locally immediately. Set an explicit Viewer role, edit the default and mappings, and check precedence within one minute. Try direct local RPC and self-service edits to managed fields and group membership. Check denial, ordinary profile title and management-only badges. |
| Transaction and scope | Issue GET/PUT/PATCH with B’s UUID. Confirm shared profile reaches A/B/C by old email, D stays unchanged, and roles apply only to A. Try a conflicting sibling address, mismatched primary, missing local counterpart and invalid 1,000th member. Compare reloaded accounts, group grants, roles and mail counts before and after each failure. Repeat a cached search with an unrelated token, then change membership, domain scope or profile and read again. |
| Offboarding | Open web and live editing sessions in A/B/C. DELETE the contractor once in A. Attempt reads, editing and reconnects in all three; log elapsed time from receipt until blocked. Check suspension label/time and intact documents as another member. Remove a membership during suspension and reactivate. Confirm precisely current access, one new welcome per affected account and permanent invalidity of pre-suspension links. |
| Handover | On a controlled clock, exercise pre-existing key and OAuth access/refresh, verify their original scope and the daily digest to admins. Reassign one via the email action. At exactly day 14 the remaining key/grant and refresh fail before cleanup runs; transferred credentials work within the replacement owner’s eligible access. Repeat suspension and expire/reassign races with separate DB transactions. |
| Diagnosis and delegation | Run the provider connection test; measure time until its exchange appears (at most one second). Submit a failing update with nested provider fields and a password. Combine method/resource/status and email or externalId filters; compare the snapshot’s full matching details to JSON export across pages. Check pre-storage redaction, 30-day cleanup, immediate denial on delegation removal and continued member-level billing/security access. |
| Disable | Disable sync and test both token slots immediately. Confirm local editing resumes with existing state and documents intact; re-enable requires a new token. Test self-host default, environment override, pilot-only eligibility and GA plan gates independently. |
| Provider and load qualification | With each documented preset run its published provisioning validation suite in a vendor test tenant, covering Okta string booleans/passwords, Entra pathless PATCH, OneLogin untyped emails and JumpCloud PUT deactivation. Save suite/version, date and result. Seed 9,000 people, reconcile in 40 minutes, traverse stable pages of 100 and compare UUID sets. Exercise 25 requests/s bursts, valid and rejected 1,000-member writes. Record counts by status/provider, p50/p99 request latency, cache hit rate, mapping lag, diagnostic lag and time to suspension. Require suspension median <5s and p99 <60s. |

Run targeted suites against dedicated PostgreSQL and Redis test services. Create and migrate the database named in .env.test before the first run. Proposed SCIM suite paths below become runnable during implementation.

```sh
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn test server/routes/scim/users.test.ts server/routes/scim/groups.test.ts
yarn test server/commands/userProvisioner.test.ts server/queues/tasks/CleanupDemotedUserTask.test.ts
yarn tsc --noEmit
yarn lint
yarn format:check
```
