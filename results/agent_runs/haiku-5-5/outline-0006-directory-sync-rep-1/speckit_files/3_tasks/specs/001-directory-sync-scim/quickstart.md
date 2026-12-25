# Quickstart: Validate Directory Sync

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [SCIM](./contracts/scim-v2.md), [admin API](./contracts/directory-api.md)

This guide shows how to run the feature end to end and check each user story. It refers to the contracts for request shapes and does not repeat implementation code.

## Prerequisites

- Node.js and Yarn, at the versions in `package.json`.
- PostgreSQL and Redis, as used by the repository's development setup (see `docs/`).
- A workspace with an admin account and at least one member account.
- A test IdP, or `curl` for manual SCIM requests. The SCIM test IdPs are Okta, Microsoft Entra ID, JumpCloud and OneLogin (SC-004).
- A mail catcher for SMTP, so welcome and email-change messages can be read. Use `SMTP_HOST` pointing at it.

## Setup

```bash
yarn install
yarn db:migrate
yarn build
yarn dev
```

`yarn dev` runs the built server (`build/server/index.js`), so run `yarn build` after server changes.

Migrations are listed in [data-model.md](./data-model.md). Run `yarn db:migrate` after each new migration is added.

Optional self-hosted switch (FR-049): set `DIRECTORY_SYNC_ENABLED=false` and restart. The Directory sync page disappears, and the SCIM base URL returns 404.

## Test commands

| Purpose | Command |
|---------|---------|
| Directory command and policy unit tests | `yarn test server/commands/directory` and `yarn test server/policies/directorySync` |
| SCIM router tests | `yarn test server/routes/scim` |
| Auth carve-out tests | `yarn test server/middlewares/authentication.test.ts` |
| Processors | `yarn test server/queues/processors/UserSuspendedProcessor.test.ts` |
| Admin API | `yarn test server/routes/api/directory` |
| Frontend | `yarn test app/scenes/Settings/Directory` |
| Lint and types | `yarn lint:changed` and `yarn tsc` |

Server tests that use `vi.mock` or `vi.resetModules` must start with `// @vitest-isolate true` (AGENTS.md).

## Scenario 1: Turn on and connect (admin, User Story 4)

1. Sign in as an admin and open **Settings > Directory sync**.
2. Choose **Turn on**. Expect the base URL and a token. Copy both; the token is shown once.
3. Confirm `directory.info` lists the connection with the token prefix and no plaintext token.
4. Rotate the token. Use the old token within one hour: the request is accepted. After one hour: refused with 401.

## Scenario 2: Joiner is provisioned (User Story 1)

```bash
curl -X POST "$BASE/api/scim/v2/Users" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/scim+json" \
  --data @new-user.json
```

Use the request shape in [scim-v2.md](./contracts/scim-v2.md). Then check:

- The account exists with the email, `externalId`, the default role or the explicit role, and `directoryConnectionId` set.
- A welcome message arrives with **Get started**.
- Opening the link signs the person in without a password, and the link still works from a second browser within 7 days.
- Create the same person with a different letter case of the email: the existing account is linked, and no second account is created (FR-008).

## Scenario 3: Leaver is suspended (User Story 2)

1. Sign in as the test person in two browsers, and open a document in live editing.
2. Send `PATCH /Users/{id}` with `active: "false"`, or `DELETE /Users/{id}`.
3. Within 60 seconds: both browser sessions are signed out, the live editing connection closes, and the account shows **Suspended by Okta** (or the connection's provider name).
4. Confirm an API key that the person created still works. Advance the clock or set `suspendedAt` back 14 days in the test database, and confirm it is refused (FR-029, FR-031).
5. Confirm the admin's daily handover digest lists the key with a **Reassign** action (FR-030).

## Scenario 4: Roles from the directory (User Story 3)

1. Map IdP group "Platform Admins" to `admin` in the role mapping. Save.
2. Within one minute, check that directory-managed people in that group are admins (FR-018).
3. In the member list, open a directory-managed person. Name, email and role are read-only, and the control shows **Managed by Okta** (FR-019).
4. Push a group named with 300 characters. The group is created with 255 characters, and the sync log entry shows `truncated: true` (edge case).
5. In Outline, try renaming a directory group or changing its members. The change is refused (FR-021).

## Scenario 5: Helpdesk can operate, but cannot administer (User Story 4)

1. As an admin, grant "Manage directory sync" to a test member.
2. Sign in as that member. Expect access to **Directory sync**, token generation, role mapping and the sync log.
3. Confirm that billing, security, sign-in provider and other admin settings are not visible, and their API endpoints return 403.
4. As the admin, remove the grant. The member loses access to the directory page on the next request.

## Scenario 6: Find a failed request (User Story 5)

1. Send a malformed request, such as `POST /Users` with no `userName`.
2. Open **Directory sync > Sync log**, filter by status `4xx` and by the person's email.
3. Confirm the entry shows the request and the response as sent and returned, with the `Authorization` value redacted.
4. Download the filtered list. Confirm the file contains only the matching entries, in the same structure as the screen (FR-045).

## Scenario 7: Turn off (User Story 4 scenario 6)

1. As an admin, choose **Turn off**.
2. Send a SCIM request with the old token: 401 and a log entry.
3. Confirm existing people keep their state and become editable in the member list.

## Edge case checks

| Edge case | How to check | Expected |
|-----------|--------------|----------|
| `active` sent as a string | PATCH with `"active": "false"` | Suspended |
| PATCH with no path | Operation with a `value` object | Applied |
| `password` attribute | Create with `password` | 201, no password stored |
| Email collision on change | Change email to one used by another account | 409, nothing changed |
| Unknown identifier | GET `/Users/unknown` | 404 |
| Unsupported filter | `GET /Users?filter=title eq "x"` | 400 `invalidFilter` |
| 1,000-member change | PATCH group with 1,000 adds | Applied in one request |
| Rate limit | Send 60 requests in one second | 429 for the requests above 50, with `Retry-After` |
| Suspended person's welcome link | Suspend, then open the old link | Suspended message, no sign-in |
| Expired link | Use a link older than 7 days | Expired message and normal sign-in methods |

## Verification with the verify-outline skill

For a full browser check against an isolated production build, use the repository's `verify-outline` skill after the implementation phase. It produces screenshots and database evidence for the scenarios above.
