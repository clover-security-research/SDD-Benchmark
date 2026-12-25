# Quickstart: Validating Workspace Vault

How to prove the feature works once implemented. Details: [REST API](./contracts/rest-api.md),
[archive format](./contracts/archive-format.md), [transforms](./contracts/transforms.md),
[events and delivery](./contracts/events-and-delivery.md), [data model](./data-model.md).

## Setup

1. `./setup.sh` (once), then generate keys: `cd apps/api && uv run python manage.py vault_generate_keys`.
   Add the printed `VAULT_MASTER_KEYS` to `apps/api/.env`. For recovery tests also set `VAULT_RECOVERY_PUBLIC_KEYS`
   and keep the two private keys out of the repository.
2. `docker compose -f docker-compose-local.yml up --build`. This must now include `vault-worker` and create the Vault bucket.
3. `pnpm install && pnpm dev`. In the admin app (:3001) turn on **Vault**; it reports any missing prerequisite.
4. In the web app (:3000), open **Settings → Vault** as a workspace admin.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/unit/bg_tasks/test_url_security.py
cd apps/api && uv run python manage.py makemigrations --check --dry-run && uv run ruff check .
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected: all pass. The registry completeness test must fail if you add a field to an exported model without classifying it.

## Scenarios

| # | Do | Expect | Covers |
|---|---|---|---|
| 1 | Start an export with a passphrase and download it | Status progresses; one `.plane` file; the passphrase is shown once; job responses contain no link | US1.1–2, FR-017, FR-021 |
| 2 | Repeat status and download as member, guest, outsider, removed admin and another workspace's admin | Refused every time, same response for real and invented IDs; each refusal is in the audit history | US1.3–4, SC-005 |
| 3 | Start 50 exports at once | One 201, the rest 409 with the same job | SC-008 |
| 4 | Kill `vault-worker` during an export | Job fails, partial upload is removed and a new export can start, within 15 minutes | FR-014 |
| 5 | Interrupt a download, wait 11 minutes, resume | Old link fails; a new link continues; the checksum matches | FR-018 |
| 6 | Delete a work item with comments and files, pause the default worker so children are not yet marked, export, and search the decrypted archive | No trace, including in activity | SC-004 |
| 7 | Schedule daily with 1-day retention and a MinIO destination on an allowed internal address; use `freezegun` in tests to advance time | Delivered and verified, then erased locally and remotely | US2 |
| 8 | Save destinations pointing to `127.0.0.1`, `169.254.169.254`, `[::ffff:10.0.0.1]`, a redirect to one, and a name that changes address | Always `destination_not_allowed`; the listener records no connection | SC-007 |
| 9 | Clone the archive to a new address | Same content, new identifiers, source unchanged, no members unless chosen, no notifications | US3 |
| 10 | Change one byte in the header, a data segment, an attachment and the manifest | Rejected before decryption | US3.3, SC-006 |
| 11 | Import crafted, correctly signed archives: other workspaces' IDs, storage paths, a hostile view query, forbidden transform fields, recursive helpers, extreme compression | Rejected or neutralised and reported; other workspaces unchanged | US3.4, FR-051–059 |
| 12 | Import into a second instance by upload and by URL | Fingerprint check, passphrase, preview, confirmation; the report reconciles with the archive counts | US4 |
| 13 | Import with a target member of lower role, a deactivated member, a matched stranger and an admin-level stranger | Unchanged; neither added nor invited; invited; invited and highlighted | FR-041–046, SC-013 |
| 14 | Remove the importer's admin access during an import; separately, kill the worker | Target unchanged; staged files removed | FR-004, FR-065 |
| 15 | Delete a workspace, run the sweep, attempt recovery | Files and keys gone; recovery impossible; audit kept | US5.4 |
| 16 | Request recovery, approve once, try to release; approve with a second person, release | Refused, then succeeds; admins notified; audit shows reason and both approvers | US5.3 |
| 17 | Turn Vault off with an expired archive present | Endpoints return 404; the archive is still erased | FR-001 |
| 18 | After all of the above, search API, worker and webhook logs, audit and job tables for the known test secrets and `X-Amz-Signature` | No matches | SC-011 |

## Performance

Seed with `manage.py create_dummy_data`, extended to 100,000 work items. An export excluding attachments must finish in
under 20 minutes with worker memory below 1 GiB, and 95th-percentile work-item list latency must stay within 10% of
the idle baseline (SC-002).
