# Validate Directory Sync

Run this guide after implementing the plan. Use disposable PostgreSQL and Redis, the checkout’s supported Node and Yarn versions, local SMTP capture and an SSO test provider. Configure the checkout’s development and test environments from the tracked examples and keep live credentials out of fixtures. Start web, worker, collaboration, websockets and cron services.

```sh
corepack enable
yarn install
docker compose up -d postgres redis
yarn db:migrate
yarn dev:watch
```

Run focused collocated suites as they become available. These paths are proposed by the plan.

```sh
yarn test server/routes/scim/scim.test.ts server/routes/api/directorySync/directorySync.test.ts
yarn test server/commands/directoryProvisioner.test.ts server/collaboration/AuthenticationExtension.test.ts
yarn tsc
yarn lint
```

1. **Eligibility and delegation** — Use an eligible workspace admin, a member granted Directory Manager and an unrelated member. Enable Directory Sync, choose a preset and generate a token. Copy it during the one-time display. Set `SCIM_BASE` to the URL shown and `SCIM_TOKEN` from the one-time display in a local shell, then run:

   ```sh
   curl --fail-with-body -H "Authorization: Bearer ${SCIM_TOKEN}" "${SCIM_BASE}/ServiceProviderConfig"
   curl --fail-with-body -H "Authorization: Bearer ${SCIM_TOKEN}" "${SCIM_BASE}/Users?startIndex=1&count=100"
   ```

   Expect discovery and a connection-test log within one second. Rotate and exercise both tokens before and after the one-hour clock boundary. Verify both share one request budget, manager billing and privileged changes fail, delegation revocation is immediate, and disable/re-enable invalidates old tokens. Exercise self-host enable/disable and eligible, ineligible and staged cloud workspace fixtures.

2. **Provision and onboard** — In an SSO-only workspace provision a new user and link an existing case-variant address. Confirm email, name, title, supported photo, memberships and role, with the original identity and documents intact. Test first SSO linking and its preservation of managed values. Replay creation and count messages. Change the email and verify the old invitation fails, the new address receives the expected subject, and one of two concurrent redemptions succeeds. Exercise expiry, suspension and admin resend using a controlled clock.
3. **Offboard** — Use two mutually approved, explicitly associated workspaces and a domain-matching unlinked workspace. Establish browser sessions, live collaboration on multiple nodes, personal keys and OAuth grants. Deactivate and check all four channels close within 60 seconds only in the approved workspaces. Drop one disconnect notification, reactivate quickly, and verify old credentials still fail while new credentials survive delayed cleanup. Confirm independent suspension remains, content persists, repeated deactivation is stable, and unlinking prevents later propagation. Race admin changes and an email collision across workspaces and reload rows to verify atomic rollback.
4. **Groups and roles** — Push overlapping mapped groups and an explicit role, then edit the mapping. Check precedence, workspace locality, Member fallback, convergence within one minute, preserved membership when suspended and managed UI/API edit guards. Push 1,000 membership changes in one request, then repeat with one invalid member and verify zero partial changes. Check Guest behavior, overlength names, group deletion and admin lockout.
5. **Provider and boundary coverage** — Use real Okta, Entra ID, OneLogin and JumpCloud sandbox validation where available plus fixtures for their compatibility shapes. Exercise create, lookup, update, group changes, deactivate and reactivate. Verify committed projection/pagination, linked ID handling, local-first username lookup, ordinary list and deletion scope, unsupported filters and guessed foreign IDs. Use the [provider contract](contracts/scim.md) for expected status and body.
6. **Diagnostics and scale** — Send successes and attributable failures with nested secrets, sensitive query values and passwords in PATCH operations. Assert screen/export parity, no retained credentials, 30-day expiry, tenant isolation and correct actor attribution. With competing requests and paged imports, run 9,000 indexed lookups within 40 minutes with 25 requests per second bursts, and measure median and p99 latency and suspension. Exercise rate limiting during token overlap and verify 100-record pages are consistent. Use the [management contract](contracts/management.md) for filter and export behavior.

## Implementation verification

Local verification used disposable PostgreSQL, Redis, Mailpit, and two Outline collaboration processes. Cloud rollout checks used the workspace entitlement and UUID configuration in fixtures. Deployment supplies `SCIM_STAGED_WORKSPACE_IDS` for the staged workspace IDs and sets `SCIM_CLOUD_GA=true` when GA starts.

| Criterion | Local result | Remaining verification |
| --- | --- | --- |
| SC-001 | Two approved, associated workspaces lost existing browser session, API-key, OAuth, and collaboration access in 493 ms. The unlinked workspace retained all four. Focused tests covered reactivation, independent holds, concurrent last-admin changes, and stale credentials. | Provider-initiated execution in the live sandboxes. |
| SC-002 | HTTP fixtures covered Okta string booleans and ignored passwords, Entra pathless PATCH, OneLogin untyped emails, and JumpCloud replacement. Local onboarding issued a session cookie, redirected home, and rejected replay. | Exercise live provisioning with [Okta](https://help.okta.com/en-us/content/topics/apps/apps_app_integration_wizard_scim.htm), [Microsoft Entra ID](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/use-scim-to-provision-users-and-groups), [OneLogin](https://onelogin.service-now.com/kb?id=kb_article_view&sysparm_article=KB0013904), and [JumpCloud](https://jumpcloud.com/support/provision-and-manage-users-and-groups-in-apps-using-custom-scim-identity-management-integration). |
| SC-003 | A 9,000-person workspace returned all 9,000 individual username lookups in 393 seconds, using bursts of 25 requests. Median latency was 276 ms and p99 was 2.67 seconds. Two consecutive 100-record pages were correctly ordered with no overlap or rate-limit responses. | Repeat against the release deployment. |
| SC-004 | A successful connection test appeared in diagnostics in 99 ms. Chromium verified enabling the connection, selecting Okta, authenticating with a generated credential, clearing that credential on navigation, and reaching Diagnostics. Focused tests verified delegation, rotation overlap, filter and export parity, and 30-day retention. | Verify provider-console setup for every live preset. |

For SC-005, snapshot the Business and Enterprise workspace cohort with more than 100 members at GA. At day 90, divide the number of those workspaces with an enabled directory connection by the cohort size and compare with the 30% target. Compare offboarding-tagged support ticket counts for the first full quarter after GA with the preceding full quarter and report the percentage decline against the 60% target.
