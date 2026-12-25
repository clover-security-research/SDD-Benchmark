# Quickstart: Validating Directory Sync

Prerequisites: `yarn install`; local Postgres and Redis per `.env`; `yarn db:migrate`; `DIRECTORY_SYNC_ENABLED` unset or `true`. Contract references: [SCIM API](./contracts/scim-api.md), [directory RPC](./contracts/directory-api.md), [events/emails](./contracts/events-and-emails.md). Entities: [data-model.md](./data-model.md).

## 1. Automated checks

```bash
yarn test server/commands/directory
yarn test server/routes/scim
yarn test server/routes/api/directory
yarn test server/queues/tasks/DirectoryRoleReevaluationTask.test.ts
yarn tsc && yarn lint
```

Expected: all pass; includes cross-workspace isolation, redaction, last-admin and 60-second revocation tests.

## 2. Manual end-to-end (verify-outline skill or local dev: `yarn dev:watch`)

1. As an admin: **Settings → Directory sync** → turn on, choose IdP, **Generate token**; copy token and base URL (token shown once).
2. Connection test:
   ```bash
   curl -s -H "Authorization: Bearer $TOKEN" $BASE/scim/v2/ServiceProviderConfig
   ```
   Expect 200 and the request in the **Log** tab within 1 s.
3. Provision: `POST $BASE/Users` with `userName`, `emails`, `name`, `externalId`, `password` → 201, `active: true`; welcome email delivered (check mail catcher); password absent from log.
4. Get started: open the email link in a private window with only SSO enabled → lands on `/home`; opening again works; after suspension it is rejected.
5. Role/group: `POST $BASE/Groups` with `Outline-Admins` + member; map it to Admin as admin → user becomes Admin; Members screen shows "Managed by …" and role read-only.
6. Leaver: create an API key and authorize a connected app for the user, then `PATCH` `active: "False"` → within seconds the session, websocket, API key and app token fail; documents remain; admins get the revoked list email.
7. Delegation: grant a Member **directory manager**; as that member generate a token and view the log; confirm other settings pages and admin-role mapping are denied.
8. Last admin: attempt to deactivate the only admin → 400 with clear detail, account unchanged.
9. Rotation: generate a new token; old one works for 1 h then returns 401.
10. Log: filter 4xx, search by email, open an entry, **Download** and compare with screen; confirm no token/cookie/password in the file.
11. Disable Directory sync → token returns 401 immediately; fields editable again in Members.

## 3. IdP and load validation

- Run the Okta SCIM 2.0 test suite, Microsoft Entra provisioning "test connection" and validator, JumpCloud and OneLogin connectors against a staging instance.
- Replay a 9,000-user polling workload (GET `/Users?filter=…` and `/Users?startIndex=…&count=100`, 40-minute cycles); confirm p95 < 1 s for repeats and no workspace slowdown; exceed 50 req/s once and observe `429`.
