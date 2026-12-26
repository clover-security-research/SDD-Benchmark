# Quickstart: Validate Directory Sync

Scenarios that show the feature works end to end. Formats are in [contracts/](./contracts/), rules in [data-model.md](./data-model.md).

## Setup

Requires Docker and Node (see `engines` in `package.json`).

```bash
yarn install
yarn db:migrate
yarn tsc && yarn lint
```

Set `SCIM_ENABLED=true` in the server environment until the default changes (see [Delivery Order](./plan.md#delivery-order)).

For a running instance, use the repository's `verify-outline` skill:

```bash
.claude/skills/verify-outline/scripts/verify-outline.sh up directory-sync
```

Create the workspace, turn on Settings → Authentication → Directory Sync, generate a token, then:

```bash
export SCIM="http://localhost:<port>/scim/v2" TOKEN="ol_scim_…"
scim() { curl -sS -i -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/scim+json" "$@"; }
```

A self-hosted instance has one workspace. Linking (scenario 7) and plan checks are covered by automated tests, which create several workspaces. Email scenarios need an SMTP catcher; without one, check that Overview shows the email warning.

## Automated tests

Run files individually, as `AGENTS.md` asks:

```bash
yarn test server/routes/scim/users.test.ts
yarn test server/routes/scim/groups.test.ts
yarn test server/routes/scim/authentication.test.ts
yarn test server/routes/scim/compatibility.test.ts
yarn test server/utils/scim/redact.test.ts
yarn test server/commands/directoryLinkApplier.test.ts
yarn test server/routes/api/directorySync/directorySync.test.ts
yarn test server/routes/auth/welcome.test.ts
```

Existing suites that must still pass: `users`, `groups`, `events`, `groupsSyncer`, `userProvisioner`, `email`, `authentication`, `rateLimiter`.

## Scenarios

### 1. Connect (Story 1)

```bash
scim "$SCIM/ServiceProviderConfig"
scim --get "$SCIM/Users" --data-urlencode 'filter=userName eq "nobody@example.com"'
curl -sS -i "$SCIM/Users"
```

Expect 200, 200 with `totalResults: 0`, and 401. The first two appear in Log within one second; the third does not. Generate a second token: both work. Revoke the previous one: the first returns 401 at once. Use a SCIM token on `/api/auth.info` and an API key on `/scim/v2/Users`: both are refused.

### 2. New joiner (Story 2)

```bash
scim -X POST "$SCIM/Users" -d '{
  "schemas":["urn:ietf:params:scim:schemas:core:2.0:User"],
  "externalId":"ext-1","userName":"ada@example.com",
  "name":{"givenName":"Ada","familyName":"Lovelace"},"title":"Engineer",
  "emails":[{"value":"ada@example.com","type":"work","primary":true}],
  "active":"true","password":"not-stored-1"}'
```

Expect 201, role `member`, one welcome email. Repeat it: 409 and still one account. Open the link in two browsers: the first signs in after **Continue**; the second asks for the emailed code. Fetch the link with `curl`: no session, and first use is not spent.

### 3. Leaver (Story 3)

Sign in as Ada, open a document, create an API key, authorize an app. Then:

```bash
scim -X PATCH "$SCIM/Users/<id>" -d '{"schemas":["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations":[{"op":"Replace","value":{"active":"False"}}]}'
```

Expect `active: false`. The session, editor connection, key and app stop within 60 seconds, and Users shows "Suspended by <IdP>". Reactivate: the old session cookie and app token still fail. Suspend Ada as an admin, then send `active: true`: the response says `active: false`. Deactivate the only admin: 400 and no change.

### 4. Roles and groups (Story 4)

Create an Outline group "Executives" by hand, then push a group with that name: two groups exist and the first is unchanged. Map `Contractors` to Guest and add Ada: her role is Guest, a repeated request leaves it Guest, and `GET /Groups/<id>` still lists her. Change the mapping to Viewer: her role changes within one minute. Turn on admin control, map `Outline-Admins` to Admin, and move a person in and out.

### 5. Directory manager (Story 5)

Allow a Member to manage Directory Sync. They can open the page, generate a token and edit non-Admin mappings. They cannot map to Admin, change admin control, link workspaces or grant the permission. With their token, `role: "admin"` returns 403. Change them to Viewer and back to Member: access does not return, and admins are asked to replace the token.

### 6. Log (Story 6)

Send an invalid `PATCH` with `{"op":"replace","path":"password","value":"SECRET-1"}` and an unknown attribute. Find it by email, open it and download it: the unknown attribute is there, `SECRET-1` is not. Then check storage and server output:

```sql
SELECT count(*) FROM directory_sync_logs
WHERE concat("requestHeaders", "requestBody", "responseBody", query) ~ 'SECRET-1|ol_scim_[A-Za-z0-9]';
```

Expect 0, and no match for either value in the server log.

### 7. Linked workspaces (Story 7, automated)

With A linked to B but not C, and one person in all three: deactivation suspends A and B only; B's ID works with A's token and C's returns 404; a last admin in B produces a reported failure while A succeeds; removing the link makes B's ID return 404 on the next request; updating B's ID for someone with no account in A creates one in A.

### 8. Handover (Story 8)

After scenario 3, run the daily task. Admins get one email listing the key and app, with no secret. Reassign the key: the colleague is emailed, the item disappears, and the old key fails even after reactivation.

## Performance checks

| Check                                                                       | Target                                |
| --------------------------------------------------------------------------- | ------------------------------------- |
| `PUT` a group with 1,000 new members                                        | Under 10 seconds, one transaction     |
| Change a mapping affecting 9,000 people                                     | All roles correct within 60 seconds   |
| 5 reads per second for 10 minutes with 9,000 people and 10 million log rows | No 429; p95 under 200 ms              |
| Deactivate one person with an open editor                                   | Closed within 5 seconds at the median |

## Before general availability

Run the Okta and Microsoft Entra SCIM test suites, and a manual connection for JumpCloud and OneLogin, against a deployed instance. These need IdP accounts and cannot run in this repository.
