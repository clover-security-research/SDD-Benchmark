# Quickstart: validating Directory Sync

A run guide that proves the feature works end to end. Interface details are in [contracts/scim-api.md](./contracts/scim-api.md) and [contracts/management-api.md](./contracts/management-api.md); storage in [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as required by `package.json`; PostgreSQL and Redis running (`docker-compose.yml`).
- `.env` with `DIRECTORY_SYNC_ENABLED=true` (the default) and SMTP settings, or development mode where emails are logged.
- Database migrated:

```bash
yarn install
yarn db:migrate
```

- App running (`yarn dev:watch`), signed in as a workspace admin.

## Automated checks

Run only the files touched; do not run the whole suite.

```bash
yarn test server/routes/scim
yarn test server/routes/api/directorySync
yarn test server/routes/auth/directory.test.ts
yarn test server/commands/directoryUserProvisioner.test.ts
yarn test server/commands/directoryGroupSyncer.test.ts
yarn test server/commands/directoryRoleEvaluator.test.ts
yarn test server/policies/directorySync.test.ts
yarn test server/queues/tasks/DirectoryRoleReevaluationTask.test.ts
yarn test server/queues/tasks/DirectoryHandoverSummaryTask.test.ts
yarn tsc
yarn lint
```

Expected: all pass.

## Manual scenarios

Set once per shell:

```bash
BASE=http://localhost:3000/scim/v2
TOKEN=ol_scim_...   # from scenario 1
H=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/scim+json")
```

### 1. Connect a directory (US1)

1. **Settings → Authentication**: turn **Directory sync** on. **Settings → Directory sync** appears.
2. **Setup** tab: choose an IdP, click **Generate token**, copy the token and the base URL. Reload the page: the token is not shown again.
3. `curl -s "${H[@]}" $BASE/ServiceProviderConfig` → `200`.
4. `curl -s "${H[@]}" "$BASE/Users?filter=userName%20eq%20%22nobody@example.com%22"` → `200`, `totalResults: 0`.
5. Same requests with no header, and with `Bearer wrong` → `401` in SCIM error format.
6. **Log** tab shows the two successful requests within a second; the `401`s are absent. **Overview** shows the last request time.

### 2. Joiner (US2, US7)

1. `POST $BASE/Users` with `userName` and a primary email of `new.hire@example.com`, a name, a title and an `externalId` → `201`.
2. **Settings → Members** shows the account with a "Managed by …" badge; name, email and role are read-only.
3. A welcome email is logged/sent. Open **Get started** in two different browsers: both land signed in on home.
4. `POST $BASE/Users` for the email of an existing member → `201`, same `id` as the existing account, no second account, no email.
5. `POST` with `userName` different from the primary email → `400 invalidValue`; nothing changes.
6. `PATCH` the title and name → the profile shows the new values immediately.

### 3. Leaver (US3)

1. Sign in as the person from scenario 2 in a browser, open a document, create an API key (enable "Members can create API keys" if needed).
2. `PATCH $BASE/Users/{id}` with `{"op":"replace","path":"active","value":"False"}` → `200`, `active: false`.
3. Within a few seconds: the browser session is signed out, the document stops syncing, a request with the API key returns a suspended error, the Get started link shows the sign-in page.
4. **Members** shows "Suspended by …" with the time. Documents created by the person remain.
5. `DELETE $BASE/Users/{id}` on another person → `204`; the account is suspended, not deleted.
6. Try to deactivate the only admin → `409`, visible in **Log**; the admin stays active.
7. Set `active` to `true` → the account is active again and a new welcome email is sent.

### 4. Groups and roles (US4)

1. `POST $BASE/Groups` with `displayName: "Outline-Admins"` and two members → `201`; the group appears in **Settings → Groups** with rename, delete and member controls unavailable.
2. **Roles** tab: map `Outline-Admins` to Admin. Within a minute both people are Admins.
3. `PATCH $BASE/Groups/{id}` removing one member → that person has the default role when the request returns.
4. Send an explicit role through the extension attribute → it wins over mapping; remove it → mapping applies again.
5. `POST $BASE/Groups` with the name of a hand-made group → `409`; the hand-made group is untouched.
6. `users.update_role` for a managed person through the API → refused.

### 5. Directory manager (US5)

1. As admin: **Members → ⋯ → Allow managing directory sync** for a member.
2. As that member: **Directory sync** is visible; generate a token, edit a mapping, open and download the log — all succeed.
3. As that member: **Authentication**, **Security**, member management, the Directory sync on/off switch, granting the permission and the **Handover** tab are unavailable, and the corresponding API calls are refused.
4. Remove the permission → the next Directory sync call is refused.

### 6. Sync log (US6)

1. Send one valid and one invalid request, plus a `POST /Users` containing `"password": "hunter2"`.
2. **Log**: all three appear with method, path, status and duration. Filter by `4xx` → only the invalid one. Search the email → entries that carried it.
3. Open the password entry: `authorization` and `password` show `[REDACTED]`; all other headers and attributes are as sent.
4. **Download** → the JSON file holds exactly the filtered entries.
5. Database check — expect zero rows:

```sql
SELECT count(*) FROM directory_sync_logs
WHERE "requestHeaders"::text LIKE '%ol_scim_%'
   OR "requestBody"::text LIKE '%hunter2%';
```

### 7. Token rotation and turning off (US1)

1. **Generate token** again: the old token still returns `200`. Generate once more with **End the previous token now**: the replaced token returns `401` at once.
2. Turn **Directory sync** off: every token returns `401`; managed people keep their state and are editable in **Members** again; previously directory-suspended people stay suspended.

### 8. Two workspaces (US9) — cloud-hosted mode or automated tests

With workspaces A and B both listing the same allowed domain, each with its own token:

1. With A's token, `GET`, `PATCH`, `PUT`, `DELETE` a user id and a group id of B → `404`.
2. With A's token, filter by the email or `externalId` of a person who exists only in B → `totalResults: 0`.
3. Reload B's rows: unchanged.

### 9. Handover (US8)

1. Deactivate a person who owns an API key (scenario 3).
2. Trigger the daily task in development (cron endpoint or by scheduling `DirectoryHandoverSummaryTask`): each admin receives one email listing the key.
3. **Directory sync → Handover → Reassign** to an active member: the key works again with that member's permissions; the audit trail (`events.list` with `auditLog: true`) has the reassignment.
4. Reactivate a person whose key was not reassigned: their key works again and leaves the list.

### 10. Limits and switches

1. Send more than 50 requests in one second → some return `429` with `Retry-After`.
2. Send 30 requests with a wrong token → later ones return `429`; a valid token from the same address still succeeds.
3. Restart with `DIRECTORY_SYNC_ENABLED=false` → no Directory sync settings anywhere; `$BASE/ServiceProviderConfig` returns `404`.

## IdP conformance (before general availability, SC-003)

Against a publicly reachable test instance:

- **Okta**: run the Okta SCIM 2.0 specification test suite (Runscope/BlazeMeter collection) with the base URL and token; then a real Okta app with import, push profile updates, deactivate, and push groups enabled.
- **Microsoft Entra ID**: run the Entra SCIM validator, then a non-gallery enterprise application with provisioning on demand for create, update, disable and group membership.
- **JumpCloud**, **OneLogin**: connection test, create, update, deactivate, group push.

Record for each: the suite result and any request in the sync log with a `4xx`/`5xx` status.

## Load check (SC-005)

Seed 9,000 users. Drive 4 requests per second of `GET /Users?filter=userName eq "…"` with bursts of 25 for 15 minutes. Expected: no `429` or `5xx`, p95 under 200 ms, and interactive page loads unaffected. If this fails, revisit research R16.
