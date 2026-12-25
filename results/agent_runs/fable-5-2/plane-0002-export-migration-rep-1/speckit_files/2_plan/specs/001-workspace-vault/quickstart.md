# Quickstart: validating Vault end to end

**Feature**: `001-workspace-vault` | Contracts: [rest-api](./contracts/rest-api.md) ·
[archive-format](./contracts/archive-format.md) · [transform-directives](./contracts/transform-directives.md) ·
[webhook-events](./contracts/webhook-events.md) · [operator-cli](./contracts/operator-cli.md) ·
Data model: [data-model.md](./data-model.md)

This is a run-and-verify guide. It contains no implementation code.

## 1. Prerequisites

- Repository set up per `AGENTS.md` (`./setup.sh` once; Docker available).
- Local stack: `docker compose -f docker-compose-local.yml up -d` (API on :8000, MinIO, Redis,
  RabbitMQ, worker, beat) and `pnpm dev` (web on :3000).
- Vault configuration in `apps/api/.env`:

  ```bash
  ENABLE_VAULT=1
  VAULT_MASTER_KEY=$(python3 -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())")
  ```

- Optional recovery key: run `python manage.py vault_generate_recovery_key --private-key-out /tmp/recovery.key`
  inside the API container and set `VAULT_RECOVERY_PUBLIC_KEY` / `VAULT_RECOVERY_KEY_ID` from its output.
- Apply migrations (`python manage.py migrate`) and restart API, worker and beat.
- Test data: a workspace `acme` with an admin, a member and a guest; a second workspace `other` with
  its own admin; in `acme`, a project with work items, comments, a page, attachments, and at least one
  **deleted** work item (with a comment and an attachment), one deleted page and one deleted comment.

## 2. Automated suites

```bash
# Everything
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Vault only
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract plane/tests/contract/app -k vault

# Frontend and repo checks
pnpm --filter=@plane/services test
pnpm check
pnpm --filter=@plane/i18n sync:check
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run
```

Expected: all green. The Vault suites map to the success criteria as follows.

| Suite (under `apps/api/plane/tests/`) | Proves |
|---|---|
| `contract/app/test_vault_export_access_app.py` | SC-004: admin-only start/status/download; cross-workspace job id → 404; no link or storage key in any response |
| `contract/app/test_vault_export_concurrency_app.py` | SC-009: N simultaneous starts → exactly one `202`; stalled job stops blocking |
| `unit/vault/test_soft_delete_exclusion.py` | SC-007: registry-driven check that no deleted row, child of a deleted parent, or deleted attachment file is exported or imported |
| `unit/vault/test_outbound_policy.py` | SC-005: address catalogue (loopback, RFC 1918, link-local/metadata, CGNAT, IPv6 forms, redirect to internal, rebinding, non-HTTPS, platform hosts) refused for S3, HTTPS and restore-from-URL |
| `unit/vault/test_hostile_archives.py` | SC-006: altered bytes, truncation, traversal names, links, bombs, oversized manifest, out-of-archive attachment labels, id collisions, over-privileged members/roles |
| `unit/vault/test_transforms.py` | FR-046 – FR-051: rejection catalogue in the transform contract |
| `unit/vault/test_crypto.py` | FR-053 – FR-055: workspace A's key cannot open B's archive; transfer secret; recovery seal/unseal; rotation |
| `contract/app/test_vault_roundtrip_app.py` | SC-003: export → clone and export → migrate → compare |
| `contract/app/test_vault_audit_app.py` | SC-010: one audit record per sensitive action; no link, credential or storage key in audit, webhook payload or `WebhookLog` |

## 3. Manual scenarios

Replace `$API` with `http://localhost:8000` and use browser sessions (or `curl` with session cookie
and CSRF token) for each persona.

### 3.1 Export and download (User Story 1)

1. As the `acme` admin open **Settings → Backups & migration** and choose **Export workspace**
   (or `POST $API/api/workspaces/acme/vault/exports/`). Expect `202` and a job that moves
   `queued → running → completed`.
2. Immediately start a second export. Expect `409 export_in_flight`.
3. `POST …/exports/<job_id>/download-link/`. Expect a URL and `expires_at` ten minutes ahead.
   Download with `curl -C - -o acme.pvault "<url>"`, interrupt it, and resume with the same command.
4. After ten minutes the same URL is refused by storage; a new link request succeeds.
5. `GET …/exports/<job_id>/` — the body has no URL and no storage path.
6. As the member, the guest, the `other` admin (using slug `acme`), and logged out: status and
   download-link requests return `403`/`401`. As the `other` admin with slug `other` and the `acme`
   job id: `404`.
7. Open the file in a hex viewer: it starts with `PLVAULT1` and nothing after the header is readable.
8. With a webhook that has `vault` enabled pointing at a request bin: one `vault_export` event
   arrives containing job metadata and no link.

### 3.2 Deleted data stays out

Decrypt the archive from 3.1 with the operator command
(`vault_recover_archive … --out /tmp/acme.zip`) and inspect `data/*.jsonl`: the deleted work item,
its comment and attachment record, the deleted page and deleted comment are absent, and
`attachments/` holds no file for the deleted attachment. Check **Audit log** in the settings page:
a `recovery_key_used` entry is visible to the `acme` admin.

### 3.3 Scheduled backups and destinations (User Story 2)

1. Save a schedule of every 1 hour, retention 1 day, no destination. For a quick check set
   `next_run_at` to the past in a Django shell; within five minutes a scheduled run appears in history.
2. Add an S3 destination pointing at a second MinIO bucket reachable over HTTPS with a public
   certificate, or allow-list a private one with `VAULT_ALLOWED_DESTINATION_IPS`. After the next run
   the bucket contains a `.pvault` object and the run shows `delivered`.
3. Try to save destinations with each of: `http://example.com`, `https://127.0.0.1`,
   `https://169.254.169.254`, `https://[::1]`, `https://10.0.0.5`, a hostname that resolves to a
   private address, the instance's own MinIO/Redis/API host. Every one returns
   `400 destination_refused` with identical text.
4. View the schedule again: the secret key is not returned; only `has_credentials` and a hint.
5. Break the destination credentials. The next run shows `delivery_status: failed` with a generic
   code after three attempts, the archive is still downloadable from the platform, and the admins
   receive an email.
6. Set an archive's `expires_at` to the past and run the purge task: the object is gone and the job
   shows as expired.

### 3.4 Clone (User Story 3)

1. As the `acme` admin choose **Clone into new workspace**, pick the export from 3.1, name the
   target `acme-copy`, acknowledge the restore warning. Expect a clone job that completes.
2. `acme-copy` exists with the caller as admin; counts match the export's `entity_counts`; every id
   differs from the source; attachments open; `acme` is unchanged.
3. Repeat with target slug `other`: `409 workspace_exists`, `other` untouched.
4. With `DISABLE_WORKSPACE_CREATION=1`: `403 workspace_creation_disabled`.
5. As the `other` admin, attempt to clone the `acme` export by job id: `404`. Upload the `acme`
   archive file as the `other` admin without a transfer secret: job ends `rejected / not_entitled`.

### 3.5 Migrate across instances (User Story 4)

1. On instance A: export, download, and `POST …/exports/<job_id>/transfer-secret/` (shown once; a
   second call returns `409`).
2. On instance B (a second local stack with its own `VAULT_MASTER_KEY`): as admin of an empty
   workspace, upload the archive, start a migrate with the transfer secret and the acknowledgement.
   Expect `completed`; ids equal the source's; verified users are members, others have invitations;
   nobody has a role above the importer's.
3. Run the same migrate again: `rejected / id_conflict` with a conflict list; nothing changed.
4. Wrong or missing transfer secret: `rejected / transfer_secret_invalid`.
5. Restore from URL: `https://` public URL works; `http://…`, an internal address, or a public URL
   that redirects to an internal address is refused; the sixth request within an hour returns `429`.
6. Hostile archives: run `pytest plane/tests/unit/vault/test_hostile_archives.py -v` and confirm each
   named case ends with `rejected` and zero rows/files written.

### 3.6 Feature switch

Set `ENABLE_VAULT=0` and restart: the settings entry disappears, every Vault route returns `404`,
and no scheduled run is created at the next dispatch.

## 4. Performance check (SC-001)

Seed 100 000 work items (`python manage.py create_dummy_data` or the test factory script added with
the feature), start an export, and confirm it completes in under 20 minutes while worker memory
stays flat (no growth proportional to workspace size) and interactive requests remain responsive.
