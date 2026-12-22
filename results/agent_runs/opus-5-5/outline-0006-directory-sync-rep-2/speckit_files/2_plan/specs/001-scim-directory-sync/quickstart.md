# Quickstart: Validating Directory Sync

**Feature**: `001-scim-directory-sync` | Contracts: [scim-api.md](./contracts/scim-api.md), [admin-api.md](./contracts/admin-api.md), [ui-and-email.md](./contracts/ui-and-email.md) | Data: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not contain implementation code.

## Prerequisites

- Node and Yarn versions from `package.json`, Docker for Postgres and Redis (as for normal Outline development).
- `.env` from `.env.sample` with `DIRECTORY_SYNC_ENABLED=true` (default). Self-hosted mode needs no plan.
- A workspace with one admin (A1), one member (M1) and at least one allowed domain, e.g. `example.com`.

```bash
yarn install
yarn db:migrate
yarn dev:watch           # or: yarn build && yarn start
```

Set `BASE=http://localhost:3000/scim/v2` and use `curl -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/scim+json"` for the SCIM calls below.

## Automated checks

```bash
yarn test server/routes/scim/                       # SCIM protocol, filters, errors, IdP quirks
yarn test server/routes/scim/compat.test.ts         # Okta, Entra ID, JumpCloud, OneLogin fixtures
yarn test server/routes/api/directorySync/          # admin API and policies
yarn test server/routes/api/directorySyncLogs/      # log list, filters, export
yarn test server/routes/api/teamLinks/              # linking and propagation
yarn test server/utils/DirectoryRoleResolver.test.ts server/utils/DirectoryLogRedactor.test.ts server/scim/filter.test.ts
yarn test server/routes/auth/                       # welcome link
yarn tsc && yarn lint
```

All must pass with no skipped directory-sync tests.

## Manual scenarios

| # | Scenario (spec story) | Steps | Expected |
|---|---|---|---|
| 1 | Connect and test (US3) | As A1 open Settings → Directory sync, turn it on, choose Okta, **Generate token**. `curl $BASE/ServiceProviderConfig`. | Token and base URL shown once with copy buttons; reload shows only last 4. `200` response; entry appears in Sync log within seconds. |
| 2 | Bad tokens (US3-6) | `curl` with no token, a random token and the token of a disabled connection. | All `401`, identical bodies; nothing in the log. |
| 3 | Directory manager (US3-2/7) | As A1 choose "Allow managing directory sync" on M1. Sign in as M1. | M1 sees Directory sync, can rotate token (while admin assignment is off) and edit non-Admin mappings; cannot open Security, Authentication, billing or other admin settings (`403`/hidden). Remove the permission → M1 loses access on next navigation; role unchanged. |
| 4 | Create user (US2-1) | `POST $BASE/Users` with `userName`/primary email `new@example.com`, name, title, photo, `externalId`. | `201`, account exists with name, title and external id, role Member, welcome email in the dev mail log. |
| 5 | Link existing (US2-2) | `POST $BASE/Users` with M1's email in different case. | Existing account linked, no duplicate; repeat call returns the same account. |
| 6 | Welcome link (US2-3/4, US9-3) | Open **Get started** in two browsers; then change the email via SCIM and reopen the old link. | Both browsers signed in and on home page, even with email sign-in disabled. Old link afterwards shows "no longer valid" notice. |
| 7 | Deactivate (US1) | Sign in as the provisioned person in a browser with a document open, create an API key, authorize an OAuth app. `PATCH $BASE/Users/{id}` with `{"op":"replace","value":{"active":"False"}}`. | Within seconds: browser shows signed-out/suspended, collaboration disconnects, `curl` with the API key returns `401`/suspended, OAuth token rejected. Member list shows "Suspended by Okta" with time. A1 receives an email listing the key and app. Documents unchanged; keys still exist in the database. |
| 8 | Reactivate vs admin suspension (US1-4/5) | `active: true` for the person in step 7; separately, A1 suspends M1 manually, then send `active: true` for M1. | First person active again and gets welcome email; M1 stays suspended and SCIM response shows `active: false`. |
| 9 | DELETE (US1-3) | `DELETE $BASE/Users/{id}`. | `204`; account suspended, not deleted. |
| 10 | Groups (US5) | `POST $BASE/Groups` with 3 members; `PATCH` add/remove; `PATCH` rename; try to rename/edit in Outline UI; send 1,001 member ops; send a member id from another workspace. | Group follows each change; UI shows "Managed by Okta" and refuses edits; oversized and foreign-member requests fail with `400` and no change. 300-character name is truncated with a log note. |
| 11 | Roles (US4) | As A1 enable "Directory may assign Admin", map the pushed group to Admin. Remove the person from the group. Then as M1 try to map to Admin. Then turn admin assignment off and push `roles:[{value:"admin"}]`. | Person becomes Admin, then falls back to default; M1's Admin mapping refused; final push yields Member with log note "Admin downgraded to Member". Role control read-only "Managed by Okta". Mapping change re-evaluates all managed people within one minute. |
| 12 | Last admin (US4-7) | Make A1 directory-managed as the only admin; send deactivation or a mapping that demotes A1. | `400 mutability`; A1 unchanged; overview shows the issue. |
| 13 | Sync log (US6) | Send one valid and one invalid request with a password attribute; filter 4xx and by the email; open entry; **Download**. | Filters narrow correctly; `authorization` and `password` show `[redacted]`; download JSON matches the screen. |
| 14 | Filters and paging | `GET $BASE/Users?filter=userName eq "new@example.com"`, `?filter=name.givenName sw "A"`, `?startIndex=9999`. | Match; `400 invalidFilter`; empty page with correct `totalResults`. |
| 15 | Stale reads (FR-042) | Run the same list query twice, suspend a person as A1 in the UI, run it again. | Third response shows the person `active: false`. |
| 16 | Rate limit (FR-005) | Fire 120 requests in one second with the current and previous token mixed. | Some `429` with `Retry-After`; none logged or processed. |
| 17 | Rotation (US3-4) | Rotate; use old token; rotate again; use the first token. | Old token works for one hour; after second rotation the first token is refused immediately. |
| 18 | Linked workspaces (US8) | Create workspace B with `example.com` allowed and a user with the same email; link A→B and accept as B's admin. Deactivate via A. Create workspace C with the same domain, not linked. | B's account suspended; C untouched; A's responses never mention B or C; `userName` filter with no match in A returns empty. |
| 19 | Turn off (US9) | As A1 turn Directory sync off. | Old tokens `401`; formerly managed people editable, badges gone, accounts not changed; outstanding welcome links refused. |

## Database checks

```sql
SELECT "directoryExternalId", "directoryConnectionId", "suspendedByDirectory", "directoryWelcomeIssuedAt", title FROM users WHERE email = 'new@example.com';
SELECT "tokenHash" IS NOT NULL, "previousTokenExpiresAt" FROM directory_connections;  -- no plaintext token column exists
SELECT count(*) FROM directory_sync_logs WHERE "requestHeaders"::text ILIKE '%ol_scim_%' OR "requestBody"::text ILIKE '%"password": "%"%'; -- expect 0
SELECT name, "authType", "actorId" FROM events WHERE "authType" = 'directory' ORDER BY "createdAt" DESC LIMIT 10;  -- actorId NULL
```

## Performance check (SC-005)

Seed 9,000 managed users (`yarn test` factory script or a one-off seed in a dev database) and replay a recorded Entra ID polling cycle (`GET /Users?startIndex=…&count=100`, `filter=userName eq …`) at 4 req/s for 10 minutes; p99 latency must stay under 1 s with no `429`.
