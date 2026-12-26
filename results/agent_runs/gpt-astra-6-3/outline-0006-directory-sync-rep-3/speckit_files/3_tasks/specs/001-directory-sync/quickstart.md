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
