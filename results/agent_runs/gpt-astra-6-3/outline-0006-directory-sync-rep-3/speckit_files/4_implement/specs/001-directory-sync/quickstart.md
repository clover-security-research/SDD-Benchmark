# Validation after implementation

Use a disposable development database, separate test database, Redis, captured SMTP and a local TLS proxy. Configure repository development and test environments with distinct secrets and database URLs. Use a supported Node version and the repository Yarn release. From the repository root run

```bash
yarn install --immutable
yarn db:create
yarn db:migrate
NODE_ENV=test yarn db:create
NODE_ENV=test yarn db:migrate
yarn dev:watch
```

Skip database creation for existing disposable databases. In a second terminal run the planned collocated suites and static checks.

```bash
yarn test server/routes/scim server/routes/api/directorySync server/commands/userProvisioner.test.ts server/commands/groupsSyncer.test.ts
yarn tsc
yarn lint
```

## Live smoke test

1. Use an admin, a separate delegate and an ordinary member. Enable sync in Authentication and delegate in Members. As delegate select Other, generate a token and copy the base URL. Verify billing, security and authentication remain restricted.
2. In Bash use the copied values. Keep shell tracing disabled.

```bash
read -rp 'Base URL ' base
read -rsp 'Bearer ' bearer
printf '\n'
scim_request() {
  printf 'Authorization: Bearer %s\n' "$bearer" | curl -sS -i -H @- -H 'Content-Type: application/scim+json' "$@"
}
scim_request "$base/ServiceProviderConfig"
scim_request "$base/Users" --data '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"userName":"joiner@example.org","emails":[{"value":"joiner@example.org","primary":true}],"name":{"formatted":"Test Joiner"},"active":true}'
scim_request -G "$base/Users" --data-urlencode 'filter=userName eq "JOINER@example.org"'
scim_request -G "$base/Users" --data-urlencode 'filter=userName co "joiner@example.org"'
unset bearer
```

3. Expect 200 discovery, 201 creation, one matching UUID and 400 invalidFilter. Check the probe appears within one second. Filter Log by method, 4xx and email. Compare exported entries with all pages and confirm no bearer is present. Revoke delegation with the page open and confirm the next edit and download fail.

## Acceptance matrix

Use [provider requests](contracts/scim.md), [management operations](contracts/management.md) and [state invariants](data-model.md) with seeded fixtures and controlled time.

- Exercise pilot and GA boundaries, unrelated plans and self-hosted default and false. Rotate twice, check only the latest pair before one hour and only current at expiry. Disable during mapping work, confirm local editing and require fresh credentials on re-enable.
- Race two assignments against a case variant and an existing SSO account. Check one UUID per team, preserved documents, one new-account message and no effects on conflict. Open welcome on two devices in SSO-only mode, then link SSO. Change email and verify old link rejection and new link expiry at seven days.
- Seed A sharing separate domains with B and C, D sharing only with B. Verify local-first search and deterministic fallback, remote ID limits and atomic rollback on C email collision. Suspend from A with live editors and sessions. Verify A/B/C disconnect, D unchanged, memberships preserved and no cross-team role change. Repeat on a single-team installation.
- Reassign one of two integrations, verify scope limits and daily reminders, replay suspension and advance 14 days. Check expiry including OAuth refresh, earlier revocation and retained transferred access. Restore after membership removal and verify fresh welcome, old links denied and independent suspension preserved.
- Push 1,000 members with one invalid ID and verify zero persisted changes. Correct and replay, combine Guest and Admin, override then clear, remove Admin and check immediate reads. Change default and mappings and time all accounts. Delete group and verify grants gone and content retained.
- Test malformed and nested secret-bearing exchanges, combined filters, pagination and nightly purge after 30 days. Check anonymous failures only in operational telemetry. Run 9,000 seeded users through 90 pages of 100 and 40-minute lookup cycles at 25/s bursts. Compare unique IDs, verify request 51 in one second receives 429 and measure plan latency targets.
- Before GA run Okta Runscope, Entra SCIM validation and JumpCloud and OneLogin provisioning trials with standard presets. Record provider results and delegated setup and two-device acceptance outcomes.

## Local implementation evidence — 2026-12-25

The disposable environment used Node 22.20.0, Yarn 4.18.0 with the immutable lockfile, separate development and test PostgreSQL databases, local Redis, a captured SMTP listener and a localhost TLS proxy. HTTP contract tests used the in-process test server. Both databases accepted the additive migrations. The server compiler, TypeScript checks, changed-file lint and Vite production build succeeded. The combined regression run passed 273 tests with four skipped. The two opt-in load cases ran separately.

| Check | Local evidence |
| --- | --- |
| SC-002 | Across 100 DELETE requests the median response took 46 ms and the nearest-rank p99 took 612 ms. This measures the HTTP round trip through commit. No distributed client disconnect measurement was made. |
| SC-004 | No vendor tenants, Runscope results or Entra validation credentials were supplied. Okta, Entra, JumpCloud and OneLogin live trials remain release gates. |
| SC-005 | A disposable workspace with 9,000 accounts returned exactly 9,000 distinct IDs over 90 pages in 16.93 s. The lookup cycle took 427.165 s in batches of 25 with a minimum interval of 1.02 s. Run the opt-in load suite with `SCIM_LOAD=1 yarn test server/routes/scim/load.test.ts`. |
| SC-006 | Local API tests exercised manager grant, rotation and revocation, rule changes, matching exports and two independent welcome-link sessions reading assigned content with email sign-in disabled. External delegated onboarding and real-device access to assigned content still need acceptance trials. |
| Group push | One invalid ID rolled back the group creation. A valid 1,000-member push took 5.147 s and replay succeeded. |
| Rate and probe | Of 51 simultaneous requests, 50 succeeded and one received 429 with Retry-After. The discovery probe appeared within the one-second test deadline. |

## Rollout decision and follow-up

Keep cloud rollout closed. Supply SCIM_PILOT_IDS as comma-separated immutable workspace UUIDs only after verifying Halvorsen, Arcadia and Pinecrest. Supply SCIM_ENTITLEMENTS from a trusted server-side feed using comma-separated UUID=business or UUID=enterprise entries. Never use customer-supplied display names. Confirm domain ownership for every direct domain relationship before enabling propagation. Missing metadata denies access. The pilot date is March 15, 2027 UTC and the earliest GA date is June 1, 2027 UTC.

Deploy schema first, then readers, deadline enforcement and workers before allowing ingress. Rehearse disabling the connection during a role job and verify its generation is fenced. Retain pending handover deadlines, existing suspensions and log cleanup during rollback. Do not remove additive columns until the obligations have ended. No production deployment or external validation was performed.

- SC-001 — On June 1, 2027 freeze the Business and Enterprise cohort with more than 100 members. On August 30, 2027 compare connected workspaces against that cohort with a 30% target.
- SC-003 — Count offboarding support tickets for April–June 2027 and July–September 2027 using the same classification and workspace population. Review October 1, 2027 against a 60% reduction target. Shift these dates if GA moves.
