# Quickstart: Validating Directory Sync

Links: [contracts/scim-api.md](./contracts/scim-api.md), [contracts/directory-settings-api.md](./contracts/directory-settings-api.md), [contracts/sync-log-format.md](./contracts/sync-log-format.md), [data-model.md](./data-model.md).

## Prerequisites

- `yarn install`, Postgres and Redis running (`docker compose up -d` as in the repo docs).
- `yarn db:migrate` to apply the Directory Sync migrations.
- `SCIM_ENABLED` unset or `true`. On cloud-like setups, enable the design-partner feature flag for the test workspace.

## 1. Automated checks

```bash
yarn test server/routes/scim
yarn test server/routes/api/directorySync
yarn test server/commands/scimUserProvisioner.test.ts server/commands/directoryRoleResolver.test.ts
yarn test server/queues/tasks/CleanupDirectorySyncLogsTask.test.ts
yarn tsc && yarn lint
```

Expected: all pass. Tests cover tenant isolation (SC-010), redaction (SC-011), and last-admin protection.

## 2. Connect (US2, SC-004)

1. Start the app (`yarn dev`) and sign in as a workspace admin.
2. **Settings → Directory sync**: enable, pick a provider, **Generate token**. Copy the token and base URL (shown once).
3. Call discovery:
   `curl -H "Authorization: Bearer $TOKEN" $URL/scim/v2/ServiceProviderConfig`
   Expected: `200`, and a log entry in **Log** within a second, and Overview counts update.
4. Call with a wrong token. Expected: `401` SCIM error with no workspace details.

## 3. Provision and welcome link (US3)

1. `POST $URL/scim/v2/Users` with `userName` and the primary email equal, `active: true`, and a `password`. Expected: `201`, role is the default, a welcome email is sent (check the dev mail log), and the password appears nowhere (log shows `[REDACTED]`).
2. Open **Get started** from the email. Expected: signed in and on home. Open it again from another browser: works until expiry.
3. Repeat the POST with the email in different case. Expected: same account returned, no duplicate, no second email.

## 4. Offboard (US1, SC-001)

1. With an active session, an API key and a collaboration connection open for the person, `PATCH` `active` to `"false"`.
2. Expected: session and realtime connection end at once, the API key is refused within 60 seconds, content untouched, Members shows "Suspended by <IdP>".
3. Deactivate the only admin. Expected: `400` and the account stays active.

## 5. Roles and groups (US4, SC-006)

1. Push group `Outline-Admins`, map it to Admin as an admin and add the person.
2. Expected: role becomes Admin. Remove them and it returns to Member within a minute. The role control in Members is read-only with a "Managed by" label.

## 6. Directory manager (US5)

Grant "Manage directory sync" to a Member. Expected: only Directory sync is visible in settings, setting the default role to Admin is refused, and withdrawal blocks the next action.

## 7. Log (US6)

Make a failing request, filter by `4xx` and by the email, open the entry, **Download**. Expected: the file holds exactly the filtered entries and no token. Run `CleanupDirectorySyncLogsTask` with an entry older than 30 days. Expected: removed.

## 8. Handover (US7) and several workspaces (US8)

- Reassign a disabled API key to another person. Expected: it works again under the new owner. The daily email lists the credentials only on days when some exist.
- Link two workspaces (both admins confirm). Deactivate a person with accounts in both. Expected: both suspended. An unlinked workspace with the same domain is untouched.

For a real-app check with screenshots, use the `verify-outline` skill.
