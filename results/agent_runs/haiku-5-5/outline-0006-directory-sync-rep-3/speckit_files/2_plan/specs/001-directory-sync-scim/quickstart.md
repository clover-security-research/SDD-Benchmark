# Quickstart: Directory Sync (SCIM 2.0 Provisioning)

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [scim-v2.yaml](./contracts/scim-v2.yaml), [directory-sync-api.yaml](./contracts/directory-sync-api.yaml) | **Data**: [data-model.md](./data-model.md)

This guide validates the feature end to end on a local build. It is a run book, not an implementation guide. Implementation detail belongs in `tasks.md`.

## Prerequisites

- Node.js 22.23.5 or later in the 22 line, or a later supported line as listed in `package.json` `engines`.
- Yarn, as the repository requires.
- Docker, for the PostgreSQL and Redis services in `docker-compose.yml`.
- A working checkout of this branch, with dependencies installed.

Set these variables in the shell used for the steps below. Use a local workspace URL and never a production token.

```bash
export OUTLINE_URL="http://localhost:3000"
export SCIM_BASE="$OUTLINE_URL/scim/v2"
export DIRECTORY_SYNC_ENABLED=true
```

## 1. Start the services and migrate

```bash
docker compose up -d redis postgres
yarn install
yarn db:migrate
yarn dev:watch
```

Expected: migrations for `directory_connections`, `directory_sync_logs`, and the new `users` and `groups` columns apply without error. The `CONCURRENTLY` index migrations complete, and a second start does not re-run them.

## 2. Turn Directory Sync on and capture the token

As a workspace admin, open **Settings → Directory sync**, choose the IdP type, and select **Turn on**. Copy the token and the base address from the dialog. The token is shown once.

API equivalent, using an admin API key:

```bash
curl -sS -X POST "$OUTLINE_URL/api/directorySync.create" \
  -H "Authorization: Bearer $OUTLINE_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"idpType":"okta"}'
```

Expected: `data.token` starts with `ol_scim_`, and `data.baseUrl` equals `$SCIM_BASE`. A second call returns `409`. Store the token in the shell as `SCIM_TOKEN`:

```bash
export SCIM_TOKEN="<token from the response>"
```

## 3. Confirm the IdP setup endpoints (FR-001, FR-002)

```bash
curl -sS "$SCIM_BASE/ServiceProviderConfig" -H "Authorization: Bearer $SCIM_TOKEN"
curl -sS "$SCIM_BASE/ResourceTypes" -H "Authorization: Bearer $SCIM_TOKEN"
curl -sS "$SCIM_BASE/Schemas" -H "Authorization: Bearer $SCIM_TOKEN"
```

Expected: `200` with `application/scim+json`. A request without a token returns `401` with a SCIM error body (FR-003, FR-006). An unsupported filter returns `400` with `scimType` `invalidFilter`:

```bash
curl -sS "$SCIM_BASE/Users?filter=name.familyName%20sw%20%22A%22" \
  -H "Authorization: Bearer $SCIM_TOKEN"
```

## 4. Joiner: create a person and get a welcome email (User Story 1)

```bash
curl -sS -X POST "$SCIM_BASE/Users" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{
    "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
    "externalId": "00u-quickstart-1",
    "userName": "ada.quickstart@example.com",
    "name": {"givenName": "Ada", "familyName": "Quickstart"},
    "title": "Analyst",
    "emails": [{"value": "ada.quickstart@example.com", "primary": true}],
    "active": "true",
    "password": "not-stored-123"
  }'
```

Expected:

- `201` with the Outline `id` and `externalId` `00u-quickstart-1` (FR-020).
- The account exists with the default role `member` (FR-022).
- The request body's `password` value does not appear in the sync log (FR-048, research §5).
- One welcome email arrives, with a **Get started** button (FR-028). If email is not configured, the request still succeeds and the send is recorded as failed (edge case).

Create the same email with different letter case, and confirm the existing account is linked and no second account is created (FR-013).

## 5. Get started signs in without a password (FR-029, FR-031)

Open the **Get started** link from the welcome email in a private window. Expected: the person is signed in and lands on the workspace home page. Open the same link a second time in another browser. Expected: it also signs in (multi-use within 7 days).

Confirm the link is refused when altered by changing one character of the token. Expected: the person is not signed in and sees an expired-or-invalid message with a way to sign in another way.

Confirm this also works where email sign-in is disabled (SSO-only workspace). Expected: the link still signs in (SC-003).

## 6. Group push and role mapping (User Story 3)

Create a role mapping in the UI, or through the API:

```bash
curl -sS -X POST "$OUTLINE_URL/api/directorySync.update" \
  -H "Authorization: Bearer $OUTLINE_ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"roleMappings":[{"groupName":"Outline-Admins","role":"admin"}]}'
```

Push a group with the person as a member:

```bash
curl -sS -X POST "$SCIM_BASE/Groups" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{
    "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
    "externalId": "00g-quickstart-admins",
    "displayName": "Outline-Admins",
    "members": [{"value": "00u-quickstart-1"}]
  }'
```

Expected within one minute: the person's role is `admin` (User Story 3, scenario 1). Open that person in **Settings → Members** and confirm name, email and role are read-only, with **Managed by** and the IdP name shown (FR-024). Try renaming the group in Outline and confirm it is refused (FR-026).

Push a second group that maps to a lower role and confirm the highest mapped role applies (scenario 2).

## 7. Explicit role beats mapping (scenario 3)

```bash
curl -sS -X PATCH "$SCIM_BASE/Users/<id-from-step-4>" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{
    "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
    "Operations": [{"op": "replace", "value": {
      "urn:ietf:params:scim:schemas:extension:outline:2.0:User": {"role": "viewer"}
    }}]
  }'
```

Expected: role `viewer`. The explicit role is used even though the person is in `Outline-Admins`.

## 8. Leaver: suspend, end sessions and collaboration (User Story 2)

With the person signed in on one browser and a document open in another, deactivate them:

```bash
curl -sS -X PATCH "$SCIM_BASE/Users/<id-from-step-4>" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{
    "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
    "Operations": [{"op": "replace", "value": {"active": false}}]
  }'
```

Expected:

- The signed-in browser's next request is refused, and the open editing connection closes (FR-019).
- **Settings → Members** shows **Suspended by Okta** (or the chosen IdP) with the time (FR-018).
- The same person in a second workspace of the same company is suspended too (User Story 2, scenario 3).
- Measure the time from the request to the first refused call. The median should be under 5 seconds and the 99th percentile under 60 seconds (SC-001).

Reactivate with `active: true`. Expected: the account is active again and can sign in.

Send a `DELETE /Users/<id>`. Expected: `204`, the account is suspended and not deleted, and its documents remain (FR-004).

## 9. Handover window for API keys (User Story 7)

Create an API key as the person before step 8. After the suspension:

- A request with that key within 14 days succeeds.
- Confirm the daily digest lists the key with a **Reassign** action, and that reassigning it to an admin keeps it working under the new owner.
- Set the clock past 14 days (or run the cleanup task with a shifted clock in a test environment). Expected: the same request is refused as for any suspended person.

## 10. Email change (User Story 6)

```bash
curl -sS -X PATCH "$SCIM_BASE/Users/<id-from-step-4>" \
  -H "Authorization: Bearer $SCIM_TOKEN" \
  -H "Content-Type: application/scim+json" \
  -d '{
    "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
    "Operations": [{"op": "replace", "value": {
      "userName": "ada.new@example.com",
      "emails": [{"value": "ada.new@example.com", "primary": true}]
    }}]
  }'
```

Expected: the account email is updated immediately. The old address no longer signs in. A message titled **Your Outline sign-in email changed** arrives at the new address with a working **Get started** button (FR-030).

Attempt a change to an email already used by another account in the workspace. Expected: `409` with a `detail` the IdP can show, and no account changed (User Story 6, scenario 4).

## 11. Token rotation and disable (FR-007, FR-010)

Rotate the token from **Settings → Directory sync** or:

```bash
curl -sS -X POST "$OUTLINE_URL/api/directorySync.rotateToken" \
  -H "Authorization: Bearer $OUTLINE_ADMIN_API_KEY" -H "Content-Type: application/json" -d '{}'
```

Expected: a new token is shown once. The old token still works for one hour, then returns `401`.

Turn Directory Sync off. Expected: the token is revoked and SCIM requests are refused. Existing accounts keep their state and become editable in Settings → Members.

## 12. Sync log (User Story 5)

Open **Settings → Directory sync → Sync log**. Filter by status `4xx-5xx`, then by the email from step 4. Expected:

- Each entry shows time, method, path, status, duration, headers and both bodies (FR-043).
- The `Authorization` header is masked (FR-048).
- Filtering by email matches anywhere in the request (FR-044).
- **Download** produces a JSON file containing exactly the filtered entries in the same structure (FR-045).

Confirm an entry older than 30 days is absent after the cleanup task runs (FR-046).

## 13. Helpdesk permission (User Story 4)

As an admin, grant **Manage directory sync** to a member in **Settings → Members**. Sign in as that member.

Expected: they can open **Settings → Directory sync**, rotate the token, edit roles and mapping, and read and download the log. Opening billing, security, sign-in provider or other admin settings is denied (SC-005). Remove the permission as admin. Expected: the member's next request to Directory sync is denied at once, and their own role is unchanged (FR-051).

## 14. Automated checks

Run the tests for the areas this feature touches. Use the single-file form first:

```bash
yarn test server/commands/directory/directoryRoleResolver.test.ts
yarn test server/routes/scim
yarn test server/routes/api/directorySync
yarn test server/middlewares/authentication.test.ts
yarn test app/scenes/Settings
```

Then run the static checks:

```bash
yarn tsc
yarn lint:changed
yarn format:check
```

Expected: all pass. The role resolver test covers every ordering rule in FR-021 and the default role in FR-022.

## 15. Browser evidence

For a screenshot and trace proof of the Settings screens and the Get started flow, use the `verify-outline` skill. It starts an isolated instance from this checkout and drives it in a headless browser.

## Troubleshooting

- **`401` on every SCIM call**: check the token is the one from the latest response, and that the connection is enabled.
- **`404` on `/scim/v2`**: check `DIRECTORY_SYNC_ENABLED` is not `false` and the workspace has the `DirectorySync` preference enabled.
- **No welcome email**: check the workspace's email sender configuration. The provisioning response still succeeds; the sync log records the failure.
- **Role not updated after a group push**: role re-evaluation runs in the worker. Check that the `worker` service is running (`yarn dev` includes it).
