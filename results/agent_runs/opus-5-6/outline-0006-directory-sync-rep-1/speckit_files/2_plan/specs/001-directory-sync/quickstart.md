# Quickstart: Validating Directory Sync

Proves the feature works end to end. Details: [SCIM contract](./contracts/scim-api.md), [management contract](./contracts/management-api.md), [web and email contract](./contracts/web-and-email.md), [data model](./data-model.md).

## Setup

Needs a supported Node version (see `engines` in `package.json`), Postgres, Redis, and an SMTP catcher for the email scenarios.

```bash
yarn install
yarn db:migrate
yarn dev:watch
```

For an isolated production-like instance, use the `verify-outline` skill in `.claude/skills/`. Self-hosted instances need no extra configuration. On cloud, set the workspace's `directorySync` flag.

Then turn on **Settings → Authentication → Directory sync**, generate a token, and:

```bash
export BASE="http://localhost:3000/scim/v2"
export TOKEN="ol_scim_…"
scim() { curl -sS -i -X "$1" "$BASE$2" -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/scim+json" ${3:+-d "$3"}; }
```

## Automated checks

```bash
yarn test server/routes/scim
yarn test server/routes/api/directorySync
yarn test server/commands/directoryUserProvisioner.test.ts
yarn tsc && yarn lint
```

## Scenarios

### 1. Connect and provision (Story 1)

```bash
scim GET /ServiceProviderConfig
scim POST /Users '{"schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],"userName":"Ada@Example.com","externalId":"u1","displayName":"Ada","active":true}'
scim GET '/Users?filter=userName%20eq%20%22ada@example.com%22'
```

- 200, 201, then one result. All appear in the log within one second.
- Repeating the create returns 409 `uniqueness`.
- With an account that already exists under another letter case: matched, no second account.
- Change a name in Outline for an unmanaged person and repeat a list: the new name appears at once.
- With a second workspace's token, the same query never returns Ada.
- Rotate: the old token works, then stops after **End now**.

### 2. Remove a leaver (Story 2)

Sign Ada in on two browsers, open a document for editing, create an API key and authorize an app. Then:

```bash
scim PATCH "/Users/$ID" '{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],"Operations":[{"op":"Replace","value":{"active":"False"}}]}'
```

- Within 60 seconds: both sessions end, editing closes, and the key, access token and **token refresh** are refused.
- Documents remain. The badge says "Suspended by …".
- Reactivate: the key works again, but the **old browser sessions do not**.
- Suspend by hand, then send `active: true`: still suspended, and `active` is `false` in the response.
- Deactivate the only admin: 400 `mutability`, a log entry, and a banner.

### 3. Roles and groups (Story 3)

- Map a pushed group to Viewer, add Ada: Viewer. Remove her: default role.
- Map a group to **Guest** (if the plan allows): she stays a Guest after repeated updates, and the SCIM group still lists her.
- Push a group with the name of a hand-made group: two groups, no shared access.
- Try to change her name, email or role in the interface and with an API key: refused.
- Add 1,000 members including one unknown id: 400, and no member is added.

### 4. Directory manager (Story 4)

As a member with the permission: the page works; on/off, linking, granting and Admin mappings are refused through the API too. With their own unconfirmed token, try each route to Admin (explicit role, a group mapped to Admin, reactivating an Admin, changing an Admin's email): each returns 403 and is logged. After an admin confirms, they work.

### 5. Sync log (Story 5)

Using `hunter2` as the password, send a request with a `password` attribute, one with a PATCH path `password`, and one whose JSON is broken. Then check the page, the download and storage:

```bash
psql "$DATABASE_URL" -c "SELECT count(*) FROM directory_sync_logs l WHERE l::text LIKE '%ol_scim_%' OR l::text LIKE '%hunter2%'"
```

Expected: `0`, with the names still visible and values marked as redacted. The download matches the filter.

### 6. Welcome email (Story 6)

With email sign-in off: open the link without clicking (still valid), click **Get started** (signed in), open it elsewhere (offers a new link), use that link. Then link SSO and open the first link: normal sign-in page. Changing the email revokes earlier links and notifies the old address.

### 7. Linked workspaces (Story 7)

With three workspaces that share a domain, link two and deactivate someone present in all three: only the connected and linked accounts are suspended. Remove the shared domain: the link ends. Force an error in the linked workspace: the connected suspension stands, and the retry succeeds later. Needs a cloud-style setup with several workspaces; covered by automated tests.

### 8. Handover (Story 8)

Assign Ada's key to a colleague. Only the colleague sees the new secret, and the old one never works, even after Ada returns. Move `expiresAt` into the past and run the hourly cron: the rest are removed.

## Turn off

Turn sync off: requests return 401, people and groups become editable, and nobody is unsuspended. Turn it on again and send an update by id: the person is managed again. With `SCIM_ENABLED=false`: 404, and the settings disappear.

## Before general availability

| Check | Target |
|---|---|
| Okta, Entra ID, JumpCloud and OneLogin validation | Pass with no custom setup (SC-002) |
| 9,000 people checked every 40 minutes for 7 days | No failures caused by Outline (SC-005) |
| Mapping change with 9,000 people | Under one minute (SC-006) |
| 50 requests per second for 10 minutes | No 429 |
| Log with 10 million entries | Filters under one second; cleanup keeps up |
| Isolation and escalation tests | Zero findings (SC-007, SC-008) |
