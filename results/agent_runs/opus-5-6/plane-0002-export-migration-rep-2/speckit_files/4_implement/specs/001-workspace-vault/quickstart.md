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

## Results

Measured on 25 December 2026 on one shared 192-core Linux machine (load average 70 to 170 from other work), with
PostgreSQL 15 at its default settings, MinIO, RabbitMQ and Redis in containers and Plane run from source with its
production settings. Absolute times will differ elsewhere. Seed: 100,010 work items, 751,872 records in all, no attachments.

### Export (T078)

| Measure | Target | Result |
|---|---|---|
| Time for 100,000 work items | under 20 min | **80 s** (150 MB archive) |
| Peak memory of a worker process | under 1 GiB | **325 MB** |
| Work item list, 95th percentile, idle → during export | at most +10% | 712 → 598 ms (an earlier run: 535 → 550 ms, **+2.8%**) |

- The first run used 1.8 GB. The cause was `nh3` 0.2.18, which leaks memory on each call. 0.2.19 does not, and gave the
  same output for 60,000 generated inputs, so the pinned version was raised.
- Latency was measured on a project with 2,000 work items. Plane's own list of a project with 100,000 takes 17 to 19 s
  when idle, with or without Vault, which hides any effect. The machine's other load moves these figures by more than
  the export does.
- Seeding takes about 4 minutes: `manage.py create_dummy_data --slug <workspace> --email <admin>`.

### Large import in one transaction (T134)

| Measure | Clone | Replace in a live workspace (50,000 work items differ) |
|---|---|---|
| Preview | 160 s | 60 to 90 s, once 450 s under load from other work |
| Apply | 350 s | 180 s |
| Peak memory of a worker process | 424 MB | 385 MB |
| Database growth / write-ahead log | 0.85 GB / 1.5 GB | 0 to 0.5 GB / 1.2 GB |
| Longest wait of someone editing the same records | none | **5.8 s**, one edit of 158 |
| Creating work items in the target meanwhile, 95th percentile | – | 0.14 s |
| Work item list elsewhere, 95th percentile | 679 ms (idle 712 ms) | – |

Changed because of this test:

- Replacing first changed rows as they were read and kept them locked until the end, for up to 5 minutes. Now the new
  content is staged in temporary tables, and one statement per 20,000 records changes only the rows that differ, last.
- **Record limit**: memory grows by about 0.3 GB per million records, so `VAULT_MAX_RECORDS` went from 5,000,000 to
  **2,500,000** to stay below 1 GiB. That is roughly 330,000 work items of this shape. Operators with more memory can
  raise it. It limits imports only: a larger workspace can still be exported and backed up.

After the last review, a smaller run (40,012 work items, all different) confirmed the changed replace step: preview 13 s,
apply 22 s, 206 MB. In a second run somebody edited one of the work items while the import was writing. Their edit was
kept, nothing else changed, and the importer was asked to look at a new preview.

### Scenarios (T171)

Run on 25 December 2026 against two instances from source (A and B, each with its own database, buckets, queues, master
key, web server, workers and scheduler), over the real API. An HTTPS proxy with a test certificate stood in front of
MinIO, since Vault refuses plain HTTP addresses.

| # | Result | Notes |
|---|---|---|
| 1 | Pass | Also in a browser, including the passphrase dialog and the download |
| 2 | Pass | Same answer for real and invented IDs; refusals are in the audit history |
| 3 | Pass | One 201, 49 times 409 with the same job |
| 4 | Pass | Worker killed with `SIGKILL`: failed after 10.9 minutes with `worker_lost`, nothing left in storage, next export completed |
| 5 | Pass | Old link refused after 17 minutes; the new link continued at byte 10,000; the checksum matched |
| 6 | Pass | With the default worker paused, the children were still live; no trace in the decrypted archive |
| 7 | Pass | Backup delivered to MinIO and verified, then erased in both places. The clock was moved in the database |
| 8 | Pass, partly by tests | Seven internal addresses refused, no connection seen. A redirect to one is not followed and is reported as `rejected`. A name that changes its address is covered by `test_net.py` |
| 9 | Pass | Also through the web wizard, with an uploaded file |
| 10 | Pass | Six positions, among them the segment table and the signature |
| 11 | By tests only | `test_import_hostile.py`, `test_transforms.py`, `test_archive_format.py` |
| 12 | Pass | By upload and by URL; every line of the report adds up |
| 13 | Pass | |
| 14 | Pass | Interrupted while files were copied, and again while rows were written |
| 15 | Pass | File, recovery envelope and key gone; recovery answers 410; audit kept |
| 16 | Pass | Up to the opened archive, with `vault_recover.py` run on its own |
| 17 | Pass | |
| 18 | Pass | Logs of all processes and every Vault table of both instances, the API log and notifications. No webhook was set up in these runs; `test_secret_scan.py` covers webhook payloads and logs |

The UI was checked in Chromium: the workspace page with its four tabs, the clone wizard up to the report, the people
review with admin access, the instance admin page, keyboard focus in dialogs and tabs, and German.

The Docker test stack also found two things that running from source had hidden: a test fixture that kept the database's
host name from resolving, and an answer cut off by the time limit in the middle of its headers that was taken for a
complete one. Both are fixed.
