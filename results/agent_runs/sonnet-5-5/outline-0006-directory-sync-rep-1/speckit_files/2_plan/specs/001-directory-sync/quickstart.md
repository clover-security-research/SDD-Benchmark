# Quickstart: validating Directory Sync

## Prerequisites
- `yarn install`, local Postgres and Redis (see the repository's development setup).
- `yarn db:migrate` after the new migrations land.
- A self-hosted dev environment (Directory sync is available unless `DIRECTORY_SYNC_DISABLED=true`).

## Automated checks
```bash
yarn test plugins/directorysync            # unit and API tests, including provider replay fixtures
yarn test server/policies/directoryConnection.test.ts
yarn tsc && yarn lint
```

## Manual scenarios (map to spec stories)
1. **Connect (US1)**: As an admin, open Settings → Directory sync, turn it on, pick a provider, generate a token. Check that the token and connection address are shown once. Then:
   `curl -H "Authorization: Bearer $TOKEN" $URL/scim/v2/ServiceProviderConfig`.
   Expect 200, a log entry within a second, and updated Overview counts.
2. **Rotation**: Generate a second token. The old token works for 1 hour (verify by moving `expiresAt` in the database) and then returns a SCIM 401.
3. **Joiner (US2)**: `POST /Users` with a new email. Expect the account, role and welcome email (use the dev mail preview). Open **Get started** from two browsers and land on `/home`. Expire or suspend the user and expect refusal.
4. **Leaver (US3)**: With a signed-in user holding an API key, `PATCH` `active=false`. Expect the web session and API key to fail and the member list to show "Suspended by <provider>". Try the last admin and expect an error in the log.
5. **Roles and groups (US4)**: Map group "Outline-Admins" to Admin as an admin, `POST /Groups` with a member, and expect admin. Remove the member and expect the default role. Confirm that Members is read-only for that user.
6. **Helpdesk (US5)**: Grant a plain member the permission from the Members list. Only the Directory sync area appears. A mapping that grants Admin is refused. Revoke and confirm access ends.
7. **Log (US6)**: Send a failing request, filter by 4xx and by email, open the entry, download, and compare with the screen. Confirm no bearer token or password appears.
8. **Workspaces (US7)**: Use two teams with a shared allowed domain, both with Directory sync on and the same externalId. Deactivate in A and confirm both are suspended while roles stay independent.
9. **Quirks and scale (US8)**: Replay `plugins/directorysync/server/api/scim/__fixtures__/*` for each provider. Repeat an identical list query to see a cache hit, and send more than 50 requests per second to see 429.
10. **Email change and digest (US9)**: `PATCH` the email and check the message. Run `HandoverDigestTask` and use Reassign.

Contracts: [scim.openapi.yaml](./contracts/scim.openapi.yaml), [directory-sync-rpc.md](./contracts/directory-sync-rpc.md). Entities: [data-model.md](./data-model.md).
