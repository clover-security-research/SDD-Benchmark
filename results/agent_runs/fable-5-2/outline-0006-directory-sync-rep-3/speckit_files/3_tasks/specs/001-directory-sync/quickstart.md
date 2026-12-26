# Quickstart: validating Directory Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works end to end once it is implemented. Interface details are in [contracts/scim-api.md](./contracts/scim-api.md) and [contracts/management-api.md](./contracts/management-api.md). Stored fields are in [data-model.md](./data-model.md).

## Prerequisites

- Node and yarn as required by `package.json`, PostgreSQL and Redis running (`docker-compose.yml`).
- `yarn install`, then `yarn db:migrate`.
- `DIRECTORY_SYNC_AVAILABILITY` unset or `all`.
- A development workspace with one admin, one ordinary member, and email delivery visible (development logs emails to the console).

## Automated checks

Run the specific files, not the whole suite:

```bash
yarn test server/routes/scim/users.test.ts
yarn test server/routes/scim/groups.test.ts
yarn test server/routes/scim/discovery.test.ts
yarn test server/routes/scim/middlewares/scimAuth.test.ts
yarn test server/routes/api/directorySync/directorySync.test.ts
yarn test server/commands/directoryUserProvisioner.test.ts
yarn test server/commands/directoryUserSuspender.test.ts
yarn test server/utils/DirectoryRoleResolver.test.ts
yarn test server/utils/DirectorySyncRedactor.test.ts
yarn test server/queues/tasks/DirectoryRoleSyncTask.test.ts
yarn test server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts
yarn tsc
yarn lint
```

Expected: all pass.

## Manual scenarios

Set these once the token exists:

```bash
export SCIM=http://localhost:3000/scim/v2
export TOKEN=ol_scim_…
```

### 1. Connect a directory (Story 3)

1. As the admin, open Settings → Authentication and turn on **Directory sync**.
2. Open Settings → Directory sync → Setup, choose an IdP, click **Generate token**. Copy the token and the provisioning address.
3. Reload the page. **Expected**: the token is not shown anywhere, only its last four characters.
4. `curl -s -H "Authorization: Bearer $TOKEN" $SCIM/ServiceProviderConfig` → `200`.
5. `curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer wrong" $SCIM/Users` → `401`, and no new entry in the log.
6. Use the token against `/api/auth.info`. **Expected**: refused.

### 2. Joiner (Story 2)

1. `POST $SCIM/Users` with a new `userName` and matching `emails`, a `name`, a `title` and `"password": "hunter2"`.
   **Expected**: `201`, the person appears in the member list with "Managed by {IdP}", a welcome email is logged with a **Get started** link to the workspace URL and no token in it.
2. Repeat the `POST` with the member's existing email in different letter case.
   **Expected**: `201` with the existing account's id, no second account.
3. `POST` with a `userName` that differs from the email. **Expected**: `400 invalidValue`.
4. `PATCH` the new person's email.
   **Expected**: `200`, notices to both the old and the new address, neither contains a sign-in link.

### 3. Leaver (Story 1)

1. Sign in as the ordinary member in a second browser. Create an API key and note it. Link the member with a `PUT` by id.
2. `PATCH $SCIM/Users/{id}` with `{"Operations":[{"op":"Replace","value":{"active":"False"}}]}` (Entra shape).
   **Expected**: `200` with `active: false`. In the second browser the next request is refused and the editor disconnects. A request with the API key is refused. The member list shows "Suspended by {IdP}" with the time. Admins receive the "integrations stopped" email naming the API key without its secret.
3. `DELETE $SCIM/Users/{id}`. **Expected**: `204`, the account and its documents still exist.
4. `PATCH` with `active: true`.
   **Expected**: the person can sign in again. The old browser session and the old API key remain refused.
5. As the admin, suspend the person in Outline, then send `active: true`.
   **Expected**: `200` with `active: false`, still suspended.
6. Try to deactivate the only admin. **Expected**: `400`, unchanged.

### 4. Groups and roles (Story 4)

1. Create an Outline group called `Contractors` by hand. `POST $SCIM/Groups` with `displayName: "Contractors"` and two members.
   **Expected**: `201`, two groups with that name exist, the pushed one is labelled as managed and cannot be renamed or have members edited in Outline.
2. In Roles, map the pushed group to Viewer. **Expected**: within one minute both people are Viewers.
3. Remove one member with a `PATCH`. **Expected**: when the answer arrives that person is back on the default role.
4. As a directory manager, try to map a group to Admin. **Expected**: refused.
5. As the admin, leave "Allow the directory to grant the Admin role" off and send the extension `role: "admin"` for a person.
   **Expected**: the person does not become an admin and the log entry is flagged.
6. With the switch still off, link an existing admin by id and send a different email for them.
   **Expected**: `400 mutability`, email unchanged.

### 5. Sync log (Story 5)

1. Open the Log tab. **Expected**: the requests above are listed with method, path, status and duration.
2. Filter by 4xx, then by the email used in scenario 2. **Expected**: only matching entries.
3. Open the entry for the `POST` that carried a password, then **Download**.
   **Expected**: `Authorization` and `password` show `[REDACTED]` on screen and in the file. Search the file and the `directory_sync_logs` table for the token and for `hunter2`: no occurrence.

### 6. Helpdesk (Story 6)

1. As the admin, choose **Allow managing directory sync** for a member and confirm.
2. Sign in as that member.
   **Expected**: Directory sync is the only workspace-administration entry visible. Token generation, default role, non-admin mappings and the log work. The Admin switch and Admin mappings are refused.
3. Remove the permission. **Expected**: the page is gone and its API routes refuse.
4. Rotate the token as the admin. **Expected**: the old token works, **Revoke now** stops it at once, the audit trail shows who did it and admins are emailed.

### 7. Isolation (SC-005)

1. Create a second workspace with its own connection and token.
2. With workspace A's token, request a person id and a group id of workspace B, filter by an email that exists only in B, and add a B person to an A group.
   **Expected**: `404`, an empty list, and `400 invalidValue` respectively, identical to the answers for ids that never existed.

### 8. Turning it off

1. Turn Directory sync off.
   **Expected**: the token is refused, people and groups keep their state and become editable.
2. Turn it on, generate a token and repeat a `POST` for a previously linked person. **Expected**: re-linked, no duplicate.
3. Start the server with `DIRECTORY_SYNC_AVAILABILITY=off`. **Expected**: the settings entries are hidden and `$SCIM/Users` answers `404`.

## IdP validation suites (SC-003)

Before general availability, run against a deployed instance reachable from the IdP: the Okta SCIM 2.0 Runscope specification tests, the Microsoft Entra SCIM validator, and the JumpCloud and OneLogin connector tests. Each must pass with no custom configuration. These are outside the automated suite.

## Load check (SC-001, SC-004)

Seed 9,000 linked people and replay a full check cycle (one filtered `GET` per person plus paged group reads) at 50 requests per second.
**Expected**: no `429` or `5xx`. Deactivation requests measured through `scim.deactivation.duration` have a median under 5 seconds and a 99th percentile under 60 seconds.
