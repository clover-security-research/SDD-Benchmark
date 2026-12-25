# Validation after implementation

Use a disposable checkout environment with a supported Node version, Yarn, Docker Compose, local mail capture and browser sessions. Match .env.development and .env.test to local PostgreSQL and Redis. Create the test database once on a fresh stack.

```sh
yarn install
docker compose up -d postgres redis
docker compose exec -T postgres createdb -U user outline-test
NODE_ENV=development yarn db:migrate
NODE_ENV=test yarn db:migrate
yarn tsc --noEmit
yarn lint
yarn test server/routes/scim/scim.test.ts server/routes/api/directorySync/directorySync.test.ts
yarn test server/commands/userProvisioner.test.ts server/commands/groupsSyncer.test.ts
yarn dev:watch
```

The first test pair is planned coverage. Use collocated Vitest cases, isolated files for module mocks, fake clocks for boundaries and separate transactions for races. Reload persisted records after assertions on responses.

1. Create admin, member and recipient accounts. Test rollout immediately before and at both UTC dates with pilot and plan fixtures, plus self-hosted enabled and disabled environments. Verify hidden controls and denied routes when unavailable. Enable in Authentication, delegate in Members and generate an Entra token as the member. Verify separate copy controls, no secret on refresh and denied admin actions. In Bash use the displayed address and secret.

```sh
read -r -p 'SCIM address ' base
read -rs -p 'Token ' token
curl -i -H "Authorization: Bearer $token" "$base/ServiceProviderConfig"
curl -i -H "Authorization: Bearer $token" "$base/Users?startIndex=1&count=100&attributes=id,userName"
unset token
```

2. Expect 200 and a log within one second. Exercise [SCIM](contracts/scim.md) discovery, projections, CRUD and errors. Verify rotation at 59 and 60 minutes, second rotation, 51st request in one second, disable and fresh enable. Confirm local editing resumes without data loss.
3. In SSO-only mode assign new and mixed-case existing accounts via OneLogin. Check two-device home and collection access, first SSO linking, title/photo, exact seven-day rejection, address-change subject and stale link rejection. Retry equivalent updates and count delivered messages. Force a sibling email conflict and verify rollback including mail.
4. Give A domains x and y, B x and z, C y, D z only. Seed matching accounts in all four. Test sibling IDs and local-first searches from A. Suspend via Okta with browsers and live editors open. Time A/B/C disconnects and verify D unchanged. Check content, denied sign-in, duplicate suspension, daily reminder, one key transfer, recipient limits and untransferred OAuth expiry at day 14. Repeat with early reactivation, removed memberships and manual suspension. Verify [states](data-model.md).
5. Push Guest and Admin groups, override to Viewer, clear override and remove mappings. Measure fallback to Member within 60s. Test local and sign-in edit guards, 256-character rejection, deletion and immediate grant removal. Compare 1,000 valid changes with one invalid reference and verify zero partial writes. Warm identical lists across teams and race writes against cache fills.
6. Mix errors and successes with synthetic secret fields and unusual nested values. Compare combined filters and every page to [JSON export](contracts/management.md). Check storage for masking, access after delegation revocation, cutoff at 30 days, nightly purge and continued provisioning during log failure.
7. Replay four provider fixtures including JumpCloud PUT and Entra pathless PATCH. Run Okta Runscope, Entra validator and JumpCloud and OneLogin provisioning checks against disposable HTTPS staging. Have a delegate complete setup, mapping and failure export unaided. Page 9,000 unchanged people in 90 pages per 40-minute cycle with 25 requests/s bursts. Compare UUID sets and counts, cache reuse and suspension timings against [plan budgets](plan.md).
