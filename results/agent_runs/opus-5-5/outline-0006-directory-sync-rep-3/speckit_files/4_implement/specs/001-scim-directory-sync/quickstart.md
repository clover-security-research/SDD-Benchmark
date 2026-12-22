# Quickstart: Validating Directory Sync (SCIM 2.0)

**Feature**: `001-scim-directory-sync` | **Contracts**: [scim-api.md](./contracts/scim-api.md), [rpc-api.md](./contracts/rpc-api.md), [welcome-link-and-emails.md](./contracts/welcome-link-and-emails.md), [ui.md](./contracts/ui.md) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not describe the implementation.

## Prerequisites

- A local Outline development setup with Postgres and Redis, as documented for the repository. `URL` is set, for example `http://localhost:3000`.
- `DIRECTORY_SYNC_ENABLED` unset or `true` (self-hosted default).
- `RATE_LIMITER_ENABLED=true` for the rate-limit scenario.
- `SMTP_*` configured, or the development mail log used, to read welcome emails.
- `curl` and `jq`.

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

Optionally, use the `verify-outline` skill to start an isolated instance with a headless browser for the UI scenarios.

## Automated checks

```bash
# Unit: filter parser, PATCH applier, coercion, redaction, role resolution
yarn test server/utils/scim
yarn test shared/utils/DirectoryRoleHelper.test.ts

# SCIM routes (Users, Groups, discovery, auth, errors, scoping, atomicity, cache, log)
yarn test server/routes/scim

# RPC routes and policies
yarn test server/routes/api/directorySync
yarn test server/routes/api/teamLinks
yarn test server/routes/api/users/users.test.ts
yarn test server/policies

# Tasks and commands
yarn test server/queues/tasks/DirectoryRoleEvaluationTask.test.ts
yarn test server/queues/tasks/PropagateDirectoryUserChangeTask.test.ts
yarn test server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts
yarn test server/commands/directory

# Static checks
yarn tsc && yarn lint
```

Expected: all pass. The IdP fixture tests replay recorded Okta, Entra, JumpCloud and OneLogin request sequences.

## Manual end-to-end scenarios

Set these after generating a token in step 1:

```bash
export BASE=http://localhost:3000/scim/v2
export TOKEN=ol_scim_...        # shown once in Settings → Directory sync → Token
export H=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/scim+json")
```

### 1. Connect (User Story 2)

1. As an admin, open **Settings → Authentication** and turn on **Directory sync**. Open **Settings → Directory sync**, choose **Okta**, then **Token → Generate token**.
   - Expected: the token and base URL are shown once with copy buttons. After a reload only `ol_scim_…last4` is visible.
2. Run `curl -s "${H[@]}" "$BASE/ServiceProviderConfig" | jq .patch`.
   - Expected: `{"supported": true}`.
3. Run `curl -s -o /dev/null -w '%{http_code}' "$BASE/Users"` with no token, then with `Bearer wrong`.
   - Expected: `401`, with a SCIM error body.
4. Open **Log**.
   - Expected: the authenticated discovery request is listed within a second.

### 2. Provision and link a person (User Story 2, FR-014/FR-015)

1. `POST $BASE/Users` with `userName` and primary email `new.person@example.com`, `name.formatted`, `title`, `externalId: "ext-1"`, and `"password": "secret"`.
   - Expected: `201`, `active: true`.
   - **Settings → Members** shows the person with "Managed by Okta".
   - The role is Member (the default).
   - The log entry shows `"password": "[Filtered]"` and `Authorization: [Filtered]`.
2. `POST` a person whose email is a case variant of an existing member, for example `Existing@Example.com`.
   - Expected: success, with the **existing** user id returned. No second account is created.
3. `POST` with `userName` different from the primary email.
   - Expected: `400 invalidValue`.
4. `POST` again with `externalId: "ext-1"` for a different email.
   - Expected: `409 uniqueness`.
5. `GET "$BASE/Users?filter=userName%20eq%20%22new.person@example.com%22"`.
   - Expected: one result.
   - Repeat with `filter=name.familyName co "x"`. Expected: `400 invalidFilter`.

### 3. Deprovision (User Story 1, SC-001)

1. Sign in as the provisioned person (use the welcome link from scenario 5) in two browsers, open a document in one of them, and create an API key.
2. `PATCH $BASE/Users/<id>` with `{"Operations":[{"op":"replace","value":{"active":"false"}}]}` (Entra style, string boolean).
   - Expected:
     - The response shows `active: false`.
     - Both browsers are signed out on their next request, and the editor disconnects.
     - `curl -H "Authorization: Bearer <api key>" -X POST $URL/api/auth.info` returns `403`.
     - Admins receive the integrations-affected email.
     - **Members** shows "Suspended by Okta" with the time.
     - Documents remain.
3. `DELETE $BASE/Users/<id>` on another person.
   - Expected: `204`, the account is suspended and not deleted.
4. `PUT` a full replacement with `active: false` (JumpCloud style).
   - Expected: the same outcome as step 2.

### 4. Groups and roles (User Story 4, FR-026–FR-028)

1. `POST $BASE/Groups` with `displayName` `Outline-Admins` and two members.
   - Expected: the group appears in **Settings → Groups** with source "Okta". Renaming, deleting and editing members are disabled in the UI and refused by the API.
2. `POST` a group whose `displayName` is 300 characters.
   - Expected: the group name is truncated to 255. The log shows the full name.
3. `PATCH` the group to add 1,000 members in one request, using seeded users.
   - Expected: one response listing the final membership. Introducing a failure (for example a DB constraint in a test) leaves membership unchanged.
4. As a **directory manager**, open **Roles** and map `Outline-Admins` to Admin.
   - Expected: Admin is disabled, because "Directory may assign the Admin role" is off.
5. As an admin, turn that setting on and map the group to Admin.
   - Expected: within one minute both members are Admins. The role control in **Members** is read-only with "Managed by Okta".
6. Remove a member from the group through SCIM.
   - Expected: that person falls back to the default role.
7. Try to demote the last active Admin through SCIM.
   - Expected: `400` "At least one active Admin is required." Nothing changes.

### 5. Welcome link (User Story 3)

1. Turn off email sign-in (SSO-only) and provision a new person.
   - Expected: a welcome email with **Get started** arrives.
2. Open the link in two different browsers.
   - Expected: both land on the home page while signed in.
3. Suspend the person and reactivate them through SCIM, then open the old link.
   - Expected: it redirects to sign-in with "This link is no longer valid." The new welcome email's link works if the person has never signed in through SSO.
4. Sign in once through SSO (or set `lastSignedInAt` in a test), then open the link.
   - Expected: it redirects to the sign-in page.
5. In tests, advance the clock 7 days and 1 minute.
   - Expected: the link is refused.

### 6. Directory managers (User Story 5)

1. As an admin, in **Members → ⋯** on a Member, choose **Allow managing directory sync**.
2. Sign in as that member.
   - Expected:
     - **Settings → Directory sync** is visible and the Token, Roles and Log tabs work.
     - The Authentication, Security and Billing pages are absent.
     - `directorySync.update {enabled:false}` returns `403`.
3. Suspend the directory manager.
   - Expected: SCIM requests with the token they generated still succeed.

### 7. Log, filters and download (User Story 6)

1. Send an invalid request containing `new.person@example.com`.
2. In **Log**, filter by **4xx** and search for `new.person@example.com`.
   - Expected: only matching entries are shown.
3. Click **Download**.
   - Expected: the JSON array equals the entries shown.
4. In tests, create an entry 31 days old and run `CleanupDirectorySyncLogsTask`.
   - Expected: the entry is removed.

### 8. Linked workspaces (User Story 7, FR-033–FR-035)

1. Create workspaces A, B and C. All three list `example.com` in allowed domains, and each has an account for `ada@example.com`.
2. An admin of A links to B. An admin of B confirms. C is not linked.
3. Deactivate Ada through A's token.
   - Expected: Ada is suspended in A and in B (signed out), and unchanged in C.
4. Change Ada's role or groups through A's token.
   - Expected: B is unchanged.
5. In A, `GET $BASE/Users/<B's user id>` and filter by `userName`.
   - Expected: 404 or zero results for B's account. Only A's account is returned.

### 9. Cache and rate limits (FR-011, FR-042, SC-003)

1. Repeat an identical `GET /Users?filter=…` 20 times.
   - Expected: the `scim.list_cache.hit` metric increments.
2. Change the person's name in the app (admin action) or through SSO sign-in, then repeat the query.
   - Expected: the response reflects the change immediately.
3. Run `for i in $(seq 1 80); do curl -s -o /dev/null -w '%{http_code}\n' "${H[@]}" "$BASE/Users?count=1" & done; wait | sort | uniq -c`.
   - Expected: some `429` responses with `Retry-After`, and none for a second token or for normal app traffic.

### 10. Turning it off (FR-005)

1. Turn Directory sync off in **Settings → Authentication**.
   - Expected:
     - SCIM requests return `401` immediately.
     - "Managed by" badges disappear.
     - Name, email and role become editable.
     - No account changes state.
2. Re-enable it.
   - Expected: a new token is required. Mappings and settings are retained.

## Sign-off before GA (SC-002)

Run each IdP's published SCIM validator (Okta SCIM test app (Runscope/Spec tests), Microsoft Entra SCIM Validator, JumpCloud and OneLogin connector tests) against a staging workspace. Expected: all pass with no custom configuration.
