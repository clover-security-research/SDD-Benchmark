# Directory Sync Validation Quickstart

This guide describes the end-to-end checks for the implementation phase. SCIM shapes and responses are in [contracts/scim.yaml](contracts/scim.yaml); entities and lifecycle rules are in [data-model.md](data-model.md).

## Prerequisites

- A working Outline development environment with PostgreSQL, Redis, and queue workers configured.
- Dependencies installed with `yarn install` and the feature migrations applied with `yarn db:migrate`.
- Configure the identity provider's SCIM base URL as `https://<workspace-host>/scim/v2`. The public `/scim/v2` router is mounted before the frontend catch-all and does not use the signed-in `/api/` RPC routes.
- Cloud deployments must set `DIRECTORY_SYNC_ENABLED=true` for rollout and use a Business or Enterprise workspace. Self-hosted deployments show Directory Sync by default; set `DIRECTORY_SYNC_HIDDEN=true` to hide it. The server checks the same eligibility before management and provisioning actions.
- An eligible cloud workspace with the rollout enabled, or a self-hosted workspace with Directory Sync enabled.
- A workspace admin account for connection setup and a separate member account for delegated directory-manager checks.
- A SCIM bearer credential generated in Directory Sync settings. Treat the value as a secret; the settings screen should not reveal it again after leaving the rotation response.

## Validate SCIM discovery and access

1. Configure the identity-provider base URL from the Directory Sync settings screen and use its bearer credential.
2. Request `GET /scim/v2/ServiceProviderConfig`, `/ResourceTypes`, and `/Schemas` with the credential. Confirm the responses advertise User and Group resources, PATCH/filter/pagination support, and do not claim unsupported capabilities.
3. Repeat a discovery request with an invalid credential and with the feature disabled. Confirm both fail with a SCIM authentication/availability error and no provisioning record exposes the credential.
4. Rotate the credential. Confirm the returned value differs, is shown once, both current and previous values authenticate during the one-hour grace period, and the old one is rejected after expiry. Disable the connection and confirm both stop authenticating.

## Validate provisioning lifecycle

1. `POST /Users` for a user whose email matches an existing account with different casing. Confirm the existing account is linked and no second account is created.
2. `POST /Users` for a new user with username/primary email, formatted or given/family name, title, photo, role, and groups. Confirm an Outline account and group membership exist and the welcome link signs in directly on a second device.
3. `PUT` the same resource with changed profile values; then `PATCH` active state and selected fields using both canonical and supported provider variation shapes. Confirm profile updates, email-change mail, password ignoring, and no duplicate records on retries.
4. Deactivate and delete the user. Confirm web sessions and collaboration access stop, content remains, API keys and connected app authorizations follow the handover deadline, and the welcome link cannot bypass suspension.
5. Reactivate the user before sending new membership data. Confirm the last directory membership snapshot is restored; then send updated memberships and confirm only the new set remains.
6. Create, replace, patch, and delete a group with members. Confirm its directory identity remains stable when a long display name is truncated, and local group rename/membership edits are blocked while managed.
7. Search users and groups by each supported equality field and page results with `startIndex` and `count`. Send an unsupported filter and confirm a clear `invalidFilter` response with no data mutation.

## Validate role and workspace behavior

1. Provision a user with an explicit role and multiple mapped groups. Confirm explicit role wins, then remove it and verify the highest mapped role wins; remove mappings and verify the default role applies.
2. Change a group mapping and measure completion of affected-user role recalculation. Confirm completion within one minute and verify roles/groups change only in the connected workspace.
3. Use a directory identity that resolves through another workspace with a shared allowed domain. Change email, profile, and active state; confirm the old email is used to identify related accounts and only profile/active state propagates.
4. Suspend a managed account and confirm its content and directory identity remain. Disable Directory Sync and confirm provisioning stops, existing state remains, and the managed fields become editable locally.

## Validate management, diagnostics, and scale

1. Enable Directory Sync and grant a member the directory-manager permission. Confirm that member can rotate credentials, edit role mappings, and inspect/export logs without gaining workspace admin or unrelated settings access. Revoke the grant and confirm access ends.
2. Confirm cloud plans and rollout settings gate enablement server-side, while self-hosted defaults and hide configuration behave as specified.
3. Generate successful and failing requests with sensitive values. Filter log results by status, method, resource, email, and external ID; export the same filtered set as JSON. Confirm credentials and passwords are redacted in both view and export and records older than 30 days are removed.
4. Run a 9,000-person import/lookup workload with repeated filtered, paginated requests at approximately 3.75 requests per second. Confirm stable response time and that admins can still load connection status and diagnostics.
5. Deactivate a user with API keys and connected app authorizations. Confirm the daily admin handover notice lists reassignment actions during the 14-day window and that credentials are rejected after the deadline.

## Focused implementation checks

Run the focused protocol, provisioning, authorization, diagnostics, handover, model, and UI tests from the repository root:

```bash
corepack yarn test server/routes/scim/index.test.ts server/routes/scim/groups.test.ts server/routes/scim/providers.test.ts
corepack yarn test server/commands/directoryProvisioner.test.ts server/commands/directoryGroupProvisioner.test.ts server/commands/directoryRoleRecalculator.test.ts server/commands/directoryProvisioningLogger.test.ts server/commands/directoryCredentialHandover.test.ts
corepack yarn test server/models/DirectoryConnection.test.ts server/models/DirectoryUser.test.ts server/models/DirectoryGroupUser.test.ts server/models/DirectoryRoleRule.test.ts server/models/DirectoryProvisioningRecord.test.ts
corepack yarn test server/routes/api/directory/directory.test.ts server/routes/api/directory/logs.test.ts server/policies/DirectoryManagerPolicy.test.ts server/queues/tasks/directoryProvisioningRecordDeleter.test.ts server/queues/tasks/directoryCredentialHandover.test.ts
corepack yarn test server/routes/api/users/users.test.ts
corepack yarn test server/middlewares/authentication.test.ts server/routes/api/groups/groups.test.ts
corepack yarn test app/scenes/Settings/DirectorySync.test.tsx app/scenes/Settings/DirectorySyncLogs.test.tsx app/scenes/Settings/Users.test.tsx
corepack yarn tsc
git ls-files -m -o --exclude-standard | rg '\.(ts|tsx|js)$' | xargs -r corepack yarn oxlint --type-aware
```

The 9,000-person benchmark tests are opt-in and can be run separately with `RUN_DIRECTORY_PERFORMANCE=true corepack yarn test server/commands/directoryProvisioner.performance.test.ts` and `RUN_DIRECTORY_PERFORMANCE=true corepack yarn test server/commands/directoryRoleRecalculator.performance.test.ts`. For deployment acceptance, run the scenarios above in order: enable and rotate the connection, check SCIM discovery, provision and update a person, synchronize groups and role rules, verify diagnostic filters and export, then exercise handover before and after expiry. Provider acceptance should include the published provisioning validation scenarios for Okta, Microsoft Entra ID, JumpCloud, and OneLogin before general release.
