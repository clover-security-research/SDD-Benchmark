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
