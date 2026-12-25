# Quickstart: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: `001-directory-sync-scim` | **Plan**: [plan.md](./plan.md) | **Contracts**: [SCIM](./contracts/scim-v2.openapi.yaml), [settings](./contracts/directory-sync-settings.openapi.yaml) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end on a local checkout. It is a run and validation guide. Implementation details are in `tasks.md` and the code.

## Prerequisites

- Node.js and Yarn as pinned by the repository.
- Docker, for the local PostgreSQL and Redis the repository's development setup uses.
- An admin account on a local workspace, and a second member account in the same workspace for the directory-manager check.
- Optional: a second workspace that shares an allowed domain with the first, for the multi-workspace checks.

## 1. Install and migrate

```bash
yarn install
yarn db:migrate
```

Expected: migrations for `directory_connections`, `directory_role_mappings`, `directory_sync_logs`, and the new columns on `users` and `groups` apply without error. The partial and concurrent indexes are created.

## 2. Start the app

```bash
yarn dev
```

Open the workspace in a browser and sign in as the admin.

## 3. Check the feature switch

- With `DIRECTORY_SYNC_ENABLED` unset or `true`, Settings lists **Directory sync** for admins.
- Restart with `DIRECTORY_SYNC_ENABLED=false`. Settings no longer lists the page, and the SCIM base path returns 404.

Expected: the setting hides the feature entirely (FR-035). Set it back to the default before continuing.

## 4. Connect a directory (User Story 1)

1. As admin, open **Settings → Directory sync** and turn it on.
2. Generate a token. Confirm the token and the SCIM base URL are each shown with a copy action, and the token is shown in full once. Reload the page and confirm the token is no longer shown.
3. Save the token in an environment variable for the checks below:

```bash
export SCIM_BASE="http://localhost:3000/scim/v2"
export SCIM_TOKEN="<token shown once>"
```

4. Call the discovery document:

```bash
curl -s -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/ServiceProviderConfig"
```

Expected: HTTP 200 with a SCIM ServiceProviderConfig body.

5. Call with an unknown token and confirm a refusal:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer not-a-real-token" "$SCIM_BASE/Users"
```

Expected: `401`. Open the sync log in Settings and confirm the refused request appears with status `401`, the token-presented marker, and no token value.

6. Rotate the token, then confirm the previous token still works for one hour and is refused afterwards (FR-031). The one-hour expiry can be checked by setting the connection's `previousTokenExpiresAt` in a test database.

## 5. Joiner readiness (User Story 2)

Create a person through the API:

```bash
curl -s -X POST "$SCIM_BASE/Users" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"userName":"new.hire@example.com","name":{"givenName":"New","familyName":"Hire"},"emails":[{"value":"new.hire@example.com","type":"work","primary":true}],"active":true}'
```

Expected:
- HTTP 201 with a `User` body whose `id` is a UUID and whose `active` is `true`.
- The account exists in Settings → Members with the default role Member and a **Managed by** label.
- A welcome email is sent to `new.hire@example.com` with a **Get started** button.

Repeat the request with the email in a different letter case, for example `New.Hire@Example.com`. Expected: `201` or `200`, linked to the existing account, and no second account (FR-006).

Open the welcome link in a private window and confirm the person lands on their home page signed in. Reuse the same link in a second window and confirm it still works (FR-017). Expected for a link older than seven days: not signed in, with a message to request a new link.

## 6. Leaver offboarding (User Story 3)

1. Sign in as the new hire in one browser and keep the session open.
2. Deactivate them through the API:

```bash
curl -s -X PATCH "$SCIM_BASE/Users/<user-id>" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"replace","value":{"active":"false"}}]}'
```

3. Within 60 seconds, the open session is signed out. A new sign-in is refused. The account shows **Suspended by <IdP>** in Settings → Members (SC-001).
4. Reactivate with `"active":"true"`. Expected: the account is active and the person can sign in again.
5. Confirm the handover window: create an API key for the person before deactivation. After deactivation, the key still works. Advance `directorySuspendedAt` by 14 days in a test database and confirm the key is refused (FR-020).

## 7. Roles from the directory (User Story 4)

1. In **Settings → Directory sync → Roles**, map the group `Outline-Admins` to `admin`, and set the default role to `member`.
2. Create a group through the API and add the new hire as a member. Expected: the group appears in Outline with the provider's display name, and the person's role changes to admin within one minute (SC-006).
3. Open **Settings → Members** for that person. Expected: the role control is read-only and shows **Managed by <IdP>**.
4. Try to rename the directory-managed group in Outline. Expected: refused with the reason shown.

Also check the explicit role path: send a `Users` request with the Outline extension schema and `role: "viewer"`, and confirm the role is viewer regardless of group mappings (FR-011).

## 8. Directory manager (User Story 5)

1. As admin, open **Settings → Members** and choose **Allow managing directory sync** for the second member account.
2. Sign in as that member. Expected: **Directory sync** opens, and the billing, security and sign-in provider settings pages are refused.
3. As that member, rotate the token. Expected: the new token works.
4. As admin, remove the permission. Reload the member's Directory sync page. Expected: refused.

## 9. Troubleshooting from the log (User Story 6)

1. Send a request that fails validation, for example a `POST /Users` with no `userName`.
2. In **Settings → Directory sync → Log**, filter by status `4xx`. Expected: only refused requests are listed.
3. Search by the email address that appeared in the request body, even when it is not a top-level field. Expected: the entry is found.
4. Click **Download**. Expected: a JSON file with exactly the filtered entries in the same shape as the screen (FR-026). Open it and confirm the token value never appears (FR-028):

```bash
grep -c "$SCIM_TOKEN" ~/Downloads/directory-sync-log-*.json
```

Expected output: `0`.

5. Find an entry older than 30 days in a test database and run the cleanup cron task. Expected: the entry is removed (FR-027).

## 10. Multi-workspace (User Story 7)

With two workspaces that share an allowed domain:

1. Change the person's name, title and email through the API in the connected workspace.
2. Check both workspaces. Expected: both accounts show the new name and email, and the new address receives the email-change message (FR-021).
3. Change the role in the connected workspace. Expected: only that workspace's role changes (FR-023).
4. Look up the person by their identifier from the other workspace. Expected: the account is returned (FR-022).

## 11. Rate limit

Send 60 requests in one second with the same token:

```bash
for i in $(seq 1 60); do curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $SCIM_TOKEN" "$SCIM_BASE/Users?count=1"; done | sort | uniq -c
```

Expected: about 50 responses with `200` and the rest with `429`, each `429` with a `Retry-After` header (FR-033).

## 12. Automated checks

```bash
yarn test server/routes/scim/scim.test.ts
yarn test server/commands/directory
yarn test plugins/directory-sync
yarn lint
yarn format
yarn tsc
```

Expected: all pass. The SCIM test file covers each provider's request shape from the spec's Assumptions.

## Success checklist

- [ ] Feature hidden by `DIRECTORY_SYNC_ENABLED=false` and visible by default.
- [ ] Token shown once; rotation keeps the previous token for one hour.
- [ ] Joiner created, linked case-insensitively, welcome link works on several devices within seven days.
- [ ] Deactivation ends an open session within 60 seconds and blocks sign-in.
- [ ] API keys work for 14 days after deactivation and stop afterwards.
- [ ] Explicit role, group mapping and default role applied in that order; mapping change applied within one minute.
- [ ] Directory manager sees only Directory sync.
- [ ] Log is searchable by email anywhere in the request, downloadable, and never contains the token.
- [ ] Multi-workspace profile and deactivation changes reach every company workspace; role changes do not.
- [ ] Rate limit returns 429 above 50 requests per second.
