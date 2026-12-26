# Quickstart: Validating Vault

Shows that the feature works end to end. Endpoint details: [contracts/api.md](./contracts/api.md). Settings: [contracts/operator-configuration.md](./contracts/operator-configuration.md).

## Setup

```bash
./setup.sh                                                  # once, creates .env files
docker compose -f docker-compose-local.yml up --build -d    # includes the vault worker
pnpm install && pnpm dev
```

Generate keys and put the **public** recovery keys and the master key in `apps/api/.env`:

```bash
docker compose -f docker-compose-local.yml exec api python manage.py vault_generate_master_key
docker compose -f docker-compose-local.yml exec api python manage.py vault_generate_recovery_key   # twice: groups A and B
docker compose -f docker-compose-local.yml up -d            # restart with the new settings
docker compose -f docker-compose-local.yml exec api python manage.py vault_check
```

`vault_check` must report every item as passed. Then turn on Vault in instance admin → Workspaces.

Generating recovery keys on a service machine is acceptable for local testing only.

You need two workspaces with different admins, plus a member, a guest and a second instance admin.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/vault plane/tests/contract/app/vault plane/tests/contract/api/vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest     # whole suite
docker compose -f docker-compose-test.yml down -v
pnpm check
pnpm --filter=@plane/i18n sync:check
```

| Test area | Must prove |
|---|---|
| Registry completeness | Every model and field is exported or excluded with a reason |
| Deleted data | For **each** exported type: a deleted record, and a live record under a deleted parent, are absent |
| Secrets | Known secret values planted in every excluded model appear nowhere in a decrypted archive |
| Access matrix | Every route × member, guest, non-member, former admin, admin of another workspace, signed out, token |
| Concurrency | Simultaneous starts give one job; an outdated worker cannot finish or release a job |
| Tampering | A changed bit in each section, truncation, reordering, extra data and swapped slots are all rejected |
| Hostile archives | Correctly signed archives with unsafe entries, excessive expansion, foreign ids, forged roles, stored queries, script in HTML |
| Outbound | Every destination type and import addresses: private, loopback, link-local, metadata, IPv6 forms, changed DNS answers, redirects |
| Round trip | Clone and Migrate reproduce all types, with dates and authors |
| Rollback | A failure at each stage leaves no records or files |
| Logs | Links, keys, credentials and full addresses are absent from logs, activity logs and broker messages |

## Scenarios

**1. Export and download (Story 1).** As admin, open Settings → Vault → Exports, accept the notice and start. Progress appears, then *Completed*. Download: the file begins with `PLANEVLT`. After 10 minutes the same link fails; a new one works, and an interrupted download can be resumed with it:

```bash
curl -C - -o workspace.plane "$NEW_LINK"
```

**2. Refusals (Story 1).** As member, guest and admin of the other workspace, request the status and a download: 403. As the other admin, use the export id under their own workspace: 404. Demote the admin who started the export: 403 from then on. Each refusal appears in History.

**3. Two clicks (Story 1).** Start an export from two browsers together. Both show the same job.

**4. Crash (Story 1).** During an export run `docker compose -f docker-compose-local.yml kill vault-worker`. The job fails within an hour with *worker stopped*, a new export can start, and no partial file remains after the sweep.

**5. Backup and delivery (Story 2).** Create an hourly schedule with a test bucket. The archive arrives, and history shows the delivery. Then try to save destinations pointing at `127.0.0.1`, `169.254.169.254`, `[::ffff:10.0.0.1]` and a name resolving to `10.0.0.5`: all refused with the same message. Demote the confirming admin: the next backup is taken but held.

**6. Clone (Story 3).** Issue a transfer key, then use *Create from archive*. Compare counts with the report. Check mentions, embedded images and original authors. No one but you is a member, and no webhook or notification was sent. Private pages of others are not visible.

**7. Invitation (Stories 3, 4).** Invite one person. The invitation list shows no link or token. Register that address with a password without confirming it and try to accept from the invitations page: refused. Accept through the email: access granted, and their private pages appear for them.

**8. Restore (Story 4).** Back up, edit one work item, delete another, restore. The preview shows one conflict and one since-deleted item. With default choices, neither changes. With *replace* and *restore deleted*, both return, with the same links.

**9. Move (Story 5).** Export on one instance and import on another with only the file and transfer key. Repeat with a wrong key and with one byte changed: both give the same refusal.

**10. Scale (SC-002).** Fill a workspace with 100,000 work items, using the existing `create_dummy_data` command as a starting point. Record export time (target: under 20 minutes), worker memory, and response times of the work-item list with and without an export running.

**11. Deletion (Story 6).** Expire an archive by changing `expires_at` in the database and run the sweep: 410, and the object is gone from storage. Delete a workspace: no object remains under its Vault prefix.

**12. Recovery (Story 6).** Request, confirm as workspace admin, approve as two instance admins. Run `vault_open_recovery_share` once per custodian, submit both, and import with the new transfer key. Approving twice as the same person is refused. All workspace admins are notified.

**13. Switch off.** Turn Vault off. Routes answer `vault_unavailable`, schedules do not run, and the sweep still removes expired archives. The existing CSV, Excel and JSON export still works.
