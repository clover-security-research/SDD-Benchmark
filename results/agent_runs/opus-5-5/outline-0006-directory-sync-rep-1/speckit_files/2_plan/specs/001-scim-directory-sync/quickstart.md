# Quickstart: Validating Directory Sync

This guide shows how to prove the feature works end to end. Contracts: [scim-api.md](./contracts/scim-api.md), [internal-api.md](./contracts/internal-api.md), [ui.md](./contracts/ui.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn versions from `package.json`. PostgreSQL and Redis running as in the normal development setup (`.env` from `.env.sample`).
- `yarn install`, then `yarn db:migrate` (applies the new migrations: `directory_connections`, `directory_sync_logs`, the `users`/`groups`/`external_groups` columns, and the concurrent `users ("teamId", lower(email))` index).
- `DIRECTORY_SYNC_ENABLED` unset (defaults to `true`). Cloud mode (`env.isCloudHosted`) is derived from `URL`, so plan-gating checks are covered by unit tests that stub `env.isCloudHosted` and the team plan rather than by a manual run.
- `yarn dev` (or the `verify-outline` skill for an isolated production build).

## 1. Automated tests (primary validation)

Run the collocated specs one file at a time (preferred over full suites):

```bash
yarn test server/utils/scim/filter.test.ts          # FR-002 grammar, invalidFilter
yarn test server/utils/scim/redact.test.ts          # FR-037, SC-007 (headers, nested password, PatchOp password, raw text)
yarn test server/utils/directorySync.test.ts        # role resolution order, guest fallback, entitlement
yarn test server/routes/scim/users.test.ts          # US1, US2, US6, IdP quirks, cross-workspace
yarn test server/routes/scim/groups.test.ts         # US3, 1,000-member atomic PATCH, truncation
yarn test server/routes/scim/auth.test.ts           # 401/403/429, token rotation and revoke
yarn test server/routes/scim/log.test.ts            # log written for 401(known conn)/429/400, redaction persisted
yarn test server/routes/api/directoryConnections/directoryConnections.test.ts   # US4 permissions
yarn test server/routes/api/directorySyncLogs/directorySyncLogs.test.ts         # US5 filters, export parity
yarn test server/queues/tasks/DirectoryRoleReconcileTask.test.ts                # FR-021
yarn test server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts              # FR-040
yarn test server/routes/auth/directoryWelcome.test.ts                           # FR-028/029
```

Expected: all pass. Then run `yarn tsc` and `yarn lint` with no new errors.

Scenarios the tests must include (each maps to spec acceptance scenarios):

| Scenario | Expected outcome |
|---|---|
| PATCH `active:"False"`, PUT `active:false`, DELETE on an active managed user who has a session JWT, an API key and an OAuth authentication | 200/200/204. The next `/api/auth.info` with each credential returns 401/403 (suspended). `users.suspend` event with `actorId` null, `data.source = "scim"`. Documents unchanged. Admins receive the access-revoked email listing the key and app. |
| `active:true` on a directory suspension vs. an admin suspension | Unsuspended vs. unchanged with response `active:false`. |
| POST `/Users` new email, then the same email in different case | 201 created + welcome email queued; 201 linking the same id, no second row. |
| `userName` ≠ email; duplicate `externalId`; email change to a taken email | 400 `invalidValue`; 409 `uniqueness`; 409 `uniqueness`. Reloaded rows unchanged. |
| Okta `password` attribute on POST/PUT/PATCH | Success. No `password` in DB columns or `directory_sync_logs` (search the raw JSON). |
| Two concurrent POSTs for the same email (separate connections/transactions) | Exactly one user row. |
| Token of workspace A used with user/group ids, filters and member ids of workspace B | 404 / empty ListResponse / 400. Workspace B rows unchanged. |
| Group POST with 1,000 members; PATCH adding 1,000 where one id is unknown | All added; none added and 400. |
| Group displayName 300 characters | 201. `groups.name` is 255 characters. `displayName eq` on the full name finds it. |
| `manageAdmins` off: extension role `admin`, mapping that resolves to Admin, PATCH on an existing admin | 403 with explanation. Nothing changed. |
| Suspend/demote the last active admin with `manageAdmins` on | SCIM 400 `mutability`. Admin unchanged. |
| Mapping change for 9,000 managed users (seeded) | Reconcile task finishes in under 60 seconds in the test environment. Roles updated. |
| 51 requests within one second with the same token | At least one 429 with `Retry-After`. No writes from rejected requests. |
| Directory manager (non-admin) calls `directoryConnections.update` with an Admin mapping, `enabled:false`, `manageAdmins:true`, or `users.updateDirectoryManager` | 403 each. Calls to `teams.update`, `authenticationProviders.update` and `apiKeys.list` (admin-scoped) are also refused. |
| `generateToken` twice | The first token works for 1 hour (fake timers), then 401. `revokeTokens` → both 401 immediately. |
| Log filters by `4xx`, `method`, `resource`, email / externalId; export | Only matching rows. Export JSON deep-equals the list rows. |
| Welcome link: valid, after 7 days, after suspension, on another workspace host | 302 to `/login?email=…` with no `Set-Cookie` session; 302 to `notice=welcome-expired` for the other three. |

## 2. Manual end-to-end check with curl

1. As an admin, open **Settings → Authentication** and turn on **Directory sync**. Open **Settings → Directory sync → Setup**, choose **Okta**, click **Generate token**, and copy the base URL and token.
2. Export them: `BASE=http://localhost:3000/scim/v2`, `TOKEN=ol_scim_…`.
3. Discovery: `curl -s -H "Authorization: Bearer $TOKEN" $BASE/ServiceProviderConfig`. Expect `200` and `"patch":{"supported":true}`.
4. Create a user:
   ```bash
   curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/scim+json" \
     -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"userName":"ada@example.com","externalId":"00u1","name":{"givenName":"Ada","familyName":"Lovelace"},"title":"Engineer","emails":[{"value":"ada@example.com","primary":true}],"password":"hunter2","active":true}' \
     $BASE/Users
   ```
   Expect `201` with `id`. **Settings → Members** shows Ada with **Managed by Okta**, and the role, name and email are read-only. The welcome email appears in the development mail log.
5. Lookup: `curl -s -H "Authorization: Bearer $TOKEN" "$BASE/Users?filter=userName%20eq%20%22ADA@example.com%22"`. Expect `totalResults: 1`.
6. Unsupported filter: `…?filter=name.familyName%20sw%20%22A%22`. Expect `400` with `scimType: invalidFilter`.
7. Deactivate: PATCH `{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"Replace","value":{"active":"False"}}]}` to `$BASE/Users/<id>`. Expect `active:false`. The member list shows "Suspended by Okta" with the time.
8. Open **Directory sync → Log**, filter **4xx**, and open the `invalidFilter` entry. `Authorization` shows `[REDACTED]`. Open the create entry: `password` shows `[REDACTED]`. Click **Download** and confirm the JSON matches the list.
9. **Overview** shows 1 person provisioned, the last request time and 1 error in the last 24 hours.
10. Click **Revoke now** and repeat step 3. Expect `401`.

## 3. Directory manager check (US4)

As an admin, in **Settings → Members**, choose **Allow managing directory sync** for a member. Sign in as that member:
- **Settings → Directory sync** is visible. Billing, Security, Authentication and API settings are not.
- The Admin option is disabled in **Default role** and in mappings. **Allow the directory to manage admins** is hidden.
- As the admin, remove the permission. The member's next navigation to the page shows no access.

## 4. Hide switch

Set `DIRECTORY_SYNC_ENABLED=false` and restart. The settings entry and the Authentication toggle are gone, `$BASE/ServiceProviderConfig` returns `404`, and `directoryConnections.info` returns `404`.
