# Quickstart: validating Directory Sync

**Feature**: `001-scim-directory-sync` | **Date**: 2026-12-25

How to prove the feature works end to end once it is implemented. Interfaces are in [contracts/scim-api.md](./contracts/scim-api.md) and [contracts/management-api.md](./contracts/management-api.md); tables are in [data-model.md](./data-model.md).

## Prerequisites

- Node and yarn as required by `package.json`, PostgreSQL and Redis running (`docker-compose.yml`), `.env.development` in place.
- `yarn install`, then `yarn db:migrate`.
- `yarn dev:watch` for a local instance (web, worker, websockets, collaboration and cron services).
- SMTP configured, or read outgoing emails from the development log.
- `DIRECTORY_SYNC_ENABLED` unset or `true`.

## Automated checks

Run the specific files, not the whole suite:

```bash
yarn test server/routes/scim/users.test.ts
yarn test server/routes/scim/groups.test.ts
yarn test server/routes/scim/authentication.test.ts
yarn test server/routes/scim/isolation.test.ts
yarn test server/routes/scim/ScimFilter.test.ts server/routes/scim/ScimPatch.test.ts server/routes/scim/ScimRedactor.test.ts
yarn test server/routes/api/directorySync/directorySync.test.ts
yarn test server/commands/directoryUserSuspender.test.ts server/commands/directoryUserProvisioner.test.ts
yarn test server/utils/DirectoryRoleResolver.test.ts
yarn test server/policies/directorySync.test.ts server/policies/user.test.ts server/policies/group.test.ts
yarn test server/routes/auth/directoryWelcome.test.ts
yarn tsc && yarn lint
```

Expected: all pass.

## Manual scenarios

Set these once the token exists:

```bash
BASE=http://localhost:3000/scim/v2
TOKEN=ol_scim_…
H='Content-Type: application/scim+json'
```

### 1. Connect (US2, SC-004)

1. Sign in as an admin, open **Settings → Directory sync**, turn it on, choose an IdP, generate a token.
2. The token and the base URL are shown once with copy controls. Reload: only the last four characters, who generated it and when are shown.
3. `curl -s -H "Authorization: Bearer $TOKEN" $BASE/ServiceProviderConfig` returns 200.
4. The request appears in the sync log within one second, with `authorization` shown as `[REDACTED]`.
5. The same request with no token, with a changed character, and after turning Directory Sync off returns the identical 401 body each time.

### 2. Joiner (US3)

```bash
curl -s -X POST $BASE/Users -H "Authorization: Bearer $TOKEN" -H "$H" -d '{
  "schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],
  "userName":"new.hire@example.com","externalId":"00u1",
  "name":{"givenName":"New","familyName":"Hire"},
  "emails":[{"value":"new.hire@example.com"}],"password":"hunter2","active":true}'
```

Expected: 201; one account with the default role; a welcome email with **Get started**; the sync log entry shows `"password": "[REDACTED]"`; `hunter2` appears nowhere in the database or the logs. Repeating the request returns the same `id` and sends no second email. Sending `userName` different from the email returns 400.

Open the welcome link in a private window: first use signs in (workspace with email sign-in); second use opens the sign-in page with the email prefilled. With email sign-in off, every use opens the sign-in page.

### 3. Leaver (US1, SC-001)

1. Sign in as the new person in one browser, open a document, and create an API key.
2. `curl -s -X PATCH $BASE/Users/<id> -H "Authorization: Bearer $TOKEN" -H "$H" -d '{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"Replace","path":"active","value":"False"}]}'`
3. Expected: response has `"active": false`; the browser is signed out and the editing connection drops within seconds; a request with the API key is refused; **Settings → Members** shows "Suspended by <IdP>" with the time.
4. Send `"value":"True"`: the account is active, a welcome email is sent, the old browser session and the old API key are still refused.
5. Suspend the person as an admin, then send `"True"` again: the account stays suspended and the response has `"active": false`.
6. `DELETE $BASE/Users/<id>`: 204, the account is suspended, the account and its documents still exist.
7. Deactivate the only active admin: 400, recorded in the sync log.
8. Trigger the handover digest (`DirectoryHandoverDigestTask`) and check that the admin email lists the API key by name and last use.

### 4. Groups and roles (US4, US5, SC-011)

1. `POST $BASE/Groups` with `displayName: "Contractors"` and the person as a member: an Outline group exists when the response returns.
2. Create a hand-made group called "Design", then `POST $BASE/Groups` with `displayName: "Design"`: a second, separate group exists; the hand-made group's members and collection access are unchanged; `GET $BASE/Groups` never lists it.
3. In **Settings → Groups**, renaming a pushed group or editing its members is unavailable; `groups.update` and `groups.add_user` are refused.
4. Map "Contractors" to Viewer in **Directory sync → Roles**: within one minute the member is a Viewer. The role control in **Members** reads "Managed by <IdP>" and `users.update_role` is refused.
5. With **Allow the directory to assign the Admin role** off: Admin is not offered as a mapping target or default role, and a PATCH with the extension role `admin` returns 400.
6. PATCH a group with 1,000 `add` member operations where one id is unknown: 400 naming the id, and no member was added.

### 5. Directory manager (US6, SC-008)

1. As admin, choose **Allow managing directory sync** in a member's menu.
2. As that member: Directory sync is visible; token rotation, default role, mappings and the sync log work; turning the feature off, the Admin-assignment setting, links, Security, Authentication and every other admin-only page and endpoint are refused.
3. Call `directorySync.rotate_token` with an API key instead of a session: refused.
4. As admin, remove the permission: the member's next Directory sync request is refused, and admins receive the rotate-token email if that member generated the current token.

### 6. Sync log (US7)

Send a mix of successful and failing requests. Filter by 4xx, by method, by resource type, and by an email; open an entry; download. The download contains exactly the entries on screen in the same shape. Set an entry's `createdAt` back 31 days: it is no longer listed or downloadable before the clean-up runs, and is deleted after it.

### 7. Isolation and links (US9, SC-007)

Needs a multi-workspace (cloud-mode) development setup with workspaces A, B and C, all listing the same allowed domain, and one person present in all three.

1. With A's token, `GET $BASE/Users/<id of the person in B>` and `filter=userName eq "<their email>"`: 404, and only A's account, respectively.
2. Request a link from A to B, approve it as an admin of B.
3. Deactivate the person through A's token: the accounts in A and B are suspended; the account in C is untouched. `GET` with B's account id now returns it; C's id is still 404.
4. Remove the link from B: the next request with B's account id is 404.

### 8. IdP validators (SC-002)

Run each against a publicly reachable test instance with no custom configuration: Okta's SCIM 2.0 Runscope/CRUD test suite, the Microsoft Entra SCIM validator, JumpCloud's custom SCIM connection test and OneLogin's SCIM provisioning test. Expected: all pass.

### 9. Load (SC-005)

Seed 9,000 people. Replay a 40-minute cycle of `GET /Users?filter=userName eq …` and `GET /Users/{id}` with 25-per-second bursts for several cycles. Expected: no 429 responses and no failed cycles. Then exceed 50 requests per second sustained for one minute: 429 with `Retry-After`.
