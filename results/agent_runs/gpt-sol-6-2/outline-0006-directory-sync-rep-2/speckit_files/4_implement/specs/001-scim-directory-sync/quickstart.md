# Validate Directory Sync

Run this guide after implementation. Use the Node version from the root package manifest, Yarn through Corepack, local PostgreSQL and Redis, and a test SMTP inbox. For provider validation, use an HTTPS-accessible test instance and a sandbox in each named IdP. Cross-workspace validation also needs control of a DNS test domain.

## Start Outline

From the repository root:

```sh
yarn install
docker compose up -d postgres redis
docker compose exec postgres createdb -U user outline-test
yarn db:migrate
NODE_ENV=test yarn db:migrate
yarn build
yarn dev
```

Create the test database once and use the repository’s development host configuration. Configure the test SMTP inbox and a working SSO provider for the manual sign-in scenario. Seed three workspaces, an admin in each, an active helpdesk member and an ordinary member. Enable Directory Sync on the first two and set up reciprocal domain approvals via settings. Keep the third unrelated.

After implementation, run the proposed collocated suites with the test database and Redis running:

```sh
yarn test server/routes/scim/scim.test.ts
yarn test server/routes/api/directorySync/directorySync.test.ts
yarn test server/routes/auth/directory.test.ts
yarn tsc
```

Use a real test limiter or explicit test configuration for throttle cases, since the default test environment disables Outline’s generic limiter.

## Acceptance scenarios

| Scenario | Run | Expected |
|---|---|---|
| Connect and delegate | Grant management, sign in as the delegate, pick a preset and copy the connection URL/token. Call discovery with `curl -i -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/ServiceProviderConfig"`. Rotate and test both tokens, advance the test clock one hour and retest. Revoke delegation and disable sync while testing a fresh overlap. | Test appears within one second. Delegate can rotate but cannot configure availability, delegation, billing or security. Previous token expires and disablement immediately revokes both. Local fields become editable and account suspension state is preserved. |
| Preprovision and sign in | Push a new user and mapped group into an SSO-only workspace. Redeem Get started, retry the same link and then sign in via SSO. Repeat with changed email, replacement and expiry. | Workspace home and collection access are available before SSO. SSO resolves the same UUID. Old/used/expired links fail, replacement arrives at the current address, and a suspended user cannot redeem. |
| Cross-workspace offboarding | Resolve a linked alias using old email, update email, then deactivate an account with live web and collaboration connections, API key and OAuth grant in both workspaces. Race a competing role write and an OAuth refresh in separate transactions. Reactivate after a group push while suspended. Remove one approval and repeat a lookup. | Both participating accounts lose access within 60 seconds, documents stay accessible to colleagues, and the third workspace is unchanged. Current group assignments resume with fresh welcome mail and old credentials stay revoked. Revoked approval removes alias access. Test p50 under five seconds and p99 under 60 seconds over repeated runs. |
| Group and role atomicity | Push 1,000 members, inject an invalid member into a multi-operation PATCH, remove the explicit role from a user with overlapping mapped roles, then update a mapping and attempt final-admin demotion. | Changes are visible on success and invalid operations leave prior membership intact. Explicit role wins, then the highest mapped role, then default. Deferred mapping completes within one minute and surfaces final-admin conflicts. |
| Logs and rate | Send invalid, attributed updates with nested credential fixtures and searchable identifiers, burst past 50 requests per second across two valid tokens, then filter and export. Repeat after advancing beyond retention. | Redaction covers every recorded field. Screen and export match, unauthorized users are denied, expired entries are unavailable, and unassociated auth failures appear only in operational telemetry. |
| Scale and cache freshness | Page through 9,000 users, run provider-style equality lookups, repeat requests for cache reuse, then update linked profiles and remove participation during lookups. | Every expected account appears once in a stable dataset and the lookup cycle completes within 40 minutes. Fresh requests after acknowledged writes or scope changes reflect the new state. |
| Availability and compatibility | Exercise the self-host opt-out, cloud design-partner flag and GA plan gate. For Okta, Entra ID, JumpCloud and OneLogin run the published validation suite where available and use each setup guide to run create, lookup, update, group push, deactivate and reactivate. | Gates are enforced in the UI and server, and every named provider completes the lifecycle through the documented standard setup. |

Use the [contracts](contracts/directory-sync.md) for request shapes and the [data model](data-model.md) for transaction and state assertions. Record provider test run results and deployment metrics separately from this planning artifact.

## Rollout reporting

- Compare `directory_sync.rollout.connected_workspaces` with `directory_sync.rollout.eligible_workspaces` 90 days after GA. Use the same UTC reporting date for both metrics and report against the 30% adoption target.
- In the support reporting system, tag workspace offboarding tickets consistently across the pre-GA quarter and first full post-GA quarter. Compare both the number of tickets and the rate per 100 eligible workspaces. Record both quarters and the taxonomy used.
- Query the p50 and p99 of `directory_sync.suspension_commit_ms` by provider and compare with 5,000 ms and 60,000 ms respectively. During sandbox runs, measure existing web, collaboration, notification, API and OAuth access separately from database commit and record the time when each stops accepting requests.
- Monitor `directory_sync.requests` and `directory_sync.request_duration_ms` by provider and HTTP status.

## Implementation validation

- The local environment used Node 22.23.5, Yarn 4.18.0, PostgreSQL, Redis and an SMTP test inbox. Directory Sync migrations completed on a fresh database.
- The SCIM tests exercised the four provider-specific payload conventions, rotation and throttling, atomic writes, cache freshness across 9,000 paged accounts, a 1,000-member group push, reciprocal offboarding and local workspace isolation. Management and sign-in tests exercised delegation, diagnostic filtering and export, retention, CSRF, and concurrent grant redemption.
- In a two-process run with a shared database and Redis, concurrent provisioning converged on one user and one grant. The worker delivered the welcome email to the SMTP inbox. An offboarding request sent to one process disconnected existing notification and collaboration sockets on the other process and invalidated the existing web session in 104 ms. This is one local measurement.
- Live Okta, Entra ID, JumpCloud and OneLogin sandbox validation remains pending. This environment did not have tenant access or an HTTPS instance reachable by those providers. The automated payload fixtures cover the provider-specific inputs locally.
