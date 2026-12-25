# Quickstart: Workspace Vault — Validation Guide

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [vault-api.md](./contracts/vault-api.md), [archive-format.md](./contracts/archive-format.md), [webhook-export-completed.md](./contracts/webhook-export-completed.md)

This guide runs the feature end to end and points at the checks that prove each user story. It is a run-and-verify guide; implementation details live in `tasks.md` and the code.

## 0. Prerequisites

- Docker and Docker Compose, the repository checked out at this feature's worktree.
- `uv` at the exact version in `apps/api/pyproject.toml` (`required-version = "==0.12.21"`).
- The repository's dev stack (`pnpm dev` starts the web apps; the API runs in Docker via `docker-compose-local.yml` on :8000).
- One-time setup for tests: `./setup.sh` (generates `apps/api/.env`).

### Instance settings used by Vault

| Setting | Default | Purpose |
|---------|---------|---------|
| `VAULT_ENABLED` | `0` | Feature flag (FR-044). Set to `1` to enable. |
| `VAULT_KEK` | none | 32-byte base64 platform key-encryption key for workspace data keys |
| `VAULT_RECOVERY_KEK` | none | 32-byte base64 recovery KEK (operator-only; FR-007) |
| `VAULT_PRIVATE_DESTINATION_ALLOWLIST` | empty | Comma-separated hostnames allowed to resolve to private addresses (FR-025). Operator-set only. |
| `VAULT_RETENTION_DAYS_MIN` / `_MAX` | `1` / `365` | Bounds for the admin's retention choice (default 30) |
| `VAULT_RESTORE_MAX_BYTES` | `FILE_SIZE_LIMIT` | Maximum archive size for restore-from-URL |

Generate test keys with `python -c "import base64,os;print(base64.b64encode(os.urandom(32)).decode())"` and place them in `apps/api/.env`. Never commit them.

## 1. Bring up the stack and enable the flag

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d
```

Set `VAULT_ENABLED=1` and the two KEKs in `apps/api/.env`, restart the API and Celery worker, and confirm the Vault routes exist:

```bash
curl -s -o /dev/null -w "%{http_code}\n" -H "Cookie: <admin session>" \
  http://localhost:8000/api/workspaces/<slug>/vault/exports/
# expected: 200 (empty list) when enabled
```

With `VAULT_ENABLED=0` the same request returns `404` (FR-044). Verify both.

## 2. Export and download (User Story 1)

1. As a workspace admin, start an export:
   ```bash
   curl -s -X POST -H "Cookie: <admin session>" -H "Content-Type: application/json" \
     -d '{}' http://localhost:8000/api/workspaces/<slug>/vault/exports/
   ```
   Expected: `201` with `status: queued`.
2. Start a second manual export immediately. Expected: `409 export_in_progress` (FR-004).
3. Poll status until `completed`:
   ```bash
   curl -s -H "Cookie: <admin session>" \
     http://localhost:8000/api/workspaces/<slug>/vault/exports/<job_id>/
   ```
   Expected: `size_bytes` and `checksum_sha256` set; **no** `url`, `storage_key`, or presigned value anywhere in the body (FR-011).
4. Download as admin: `POST .../exports/<job_id>/download/`. Expected: `200` with a presigned `url` and `expires_at` no more than 10 minutes ahead (FR-010). Fetch the URL and confirm it returns the archive.
5. Repeat step 4 as a non-admin member and as a non-member. Expected for both: `404 {"code": "not_found"}`, identical body (FR-009). Check the audit list shows `download_refused` and no `download_granted` for those calls (SC-004).
6. Confirm the audit list entries contain no `X-Amz-` or `Signature=` substrings (SC-009).

### Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest -m "unit" plane/tests/unit/vault -q
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest -m "contract" plane/tests/contract/app -k vault -q
```

These cover: soft-deleted issues, comments, attachments and pages are absent from the archive (SC-003); two concurrent starts produce exactly one job (SC-005); the status response key set has no link fields (FR-011).

## 3. Consistency and scale (SC-001, FR-003, FR-005)

Use a seeded workspace with about 100,000 issues (the seed tooling is `apps/api/plane/seeds`):

1. Start an export. While it runs, edit and delete issues in the same workspace.
2. Confirm the archive reflects the state at `snapshot_at`, not the edits made during the run. Edits appear in the next export (spec edge case).
3. Record start and finish times. Target: under 20 minutes (SC-001). Record it in the PR.
4. While the export runs, the status endpoint must respond promptly without waiting on the job (SC-001).
5. Interrupt the worker mid-export (`docker compose stop <celery-worker>`). Expected: the job is `failed` after the worker restarts or the reaper runs, the multipart upload is aborted, and no archive is downloadable (FR-005, spec edge case).
6. During a large export, check PostgreSQL dead-tuple growth and replica lag (research R-02 trade-off):
   ```sql
   SELECT relname, n_dead_tup FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10;
   ```

## 4. Backups and destinations (User Story 2)

1. Set a schedule with no destination; expect platform-managed storage and 30-day retention default (FR-014, FR-015).
2. Add a destination with an HTTPS endpoint that resolves to a private address, for example `https://10.0.0.5/`. Expected: `400 destination_invalid` with `host_resolves_to_private_address`, and nothing stored (FR-017, spec US2 scenario 5).
3. Add a valid destination. Confirm the response contains only `credential_hint`, never the secret (FR-016).
4. Advance the schedule one cycle (`celery -A plane.celery call plane.bgtasks.vault_backup_task.dispatch_due_backup_runs`) and confirm a `VaultBackupRun` is created and the archive arrives at the destination.
5. Force a failure (wrong credentials). Expected: three attempts with backoff, an admin notification, and a `failed` run with a reason in history (FR-018).
6. Advance time past retention (adjust `retention_expires_at` in a test database) and run the sweep (`plane.bgtasks.vault_retention_task.sweep_expired_backups`). Expected: the platform object and destination object are removed and `backup_expired` is audited (FR-019).

## 5. Clone a template (User Story 3)

1. Export a template workspace (section 2).
2. As a user allowed to create workspaces, `POST /api/vault/imports/clone/` with the archive. Expected: `202`, then `completed`.
3. Confirm the new workspace has the same issues, pages, comments and roles with new identifiers, the caller is its admin, and the source is unchanged (SC-002 with identifiers excluded).
4. Corrupt one byte in the archive and retry. Expected: `failed` with `archive_integrity_failed`, no workspace created, no rows written (FR-037, SC-006).
5. Add an unknown directive op to the manifest in a test archive. Expected: rejected before any write, naming the op (FR-027).
6. Open the report. Expected: counts per entity type, skipped items with reasons, reduced grants and renamed roles (FR-040).

## 6. Migrate into an existing workspace (User Story 4)

1. As a non-admin of the target, start a migrate. Expected: `403`; no content read (spec US4 scenario 2).
2. As an admin of a non-empty target, start a migrate. Expected: `409 target_not_empty` with the conflicting entity types (FR-036).
3. As an admin of an empty target, migrate. Expected: record identifiers are preserved (SC-002 with identifiers included), matching members are added with capped grants (FR-031), unknown members receive invitations and no account is created (FR-032).

## 7. Restore from URL (User Story 5)

1. Host a valid archive at a public HTTPS URL. Start restore-url. Expected: fetched, verified, imported with the same outcome as migrate (US5 scenario 1).
2. Use an `http://` URL. Expected: `400 url_not_https` before any network request (FR-024). Confirm in logs that no outbound connection was attempted.
3. Use a URL that resolves to `169.254.169.254`, `127.0.0.1`, or a private address. Expected: `400 url_blocked_address` (FR-021). Repeat with a redirect to such an address (FR-022).
4. Start six restores in 24 hours for one workspace. Expected: the sixth returns `429` with `resets_at` (FR-042).
5. Import a cross-instance archive with a `key` supplied. Confirm the key does not appear in the database, logs, or audit rows (FR-043).

### SSRF automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/unit/vault/test_destinations_ssrf.py -q
```

Covers: IPv4 private and metadata addresses; IPv6 mapped and NAT64 forms; redirect hops; DNS answers that change between validation and connection (pinning, SC-007).

## 8. Feature flag off (FR-044)

With `VAULT_ENABLED=0`, confirm:

- every Vault route returns `404`;
- `dispatch_due_backup_runs` and `sweep_expired_backups` return without work (check Celery logs);
- no Vault row is created by any request.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/contract/app/test_vault_flag_off.py -q
```

## 9. Full validation before review

```bash
pnpm check:lint
cd apps/api && uv run ruff check .
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
```

Also run `uv run python manage.py makemigrations --check --dry-run` in `apps/api` and confirm `migrations_lockfile.txt` matches the migration graph (`migration-check.yml`).

## Production readiness notes (not part of this validation)

- KEK and recovery-KEK storage should move to a KMS or the platform secret manager; the plan keeps them in instance configuration (research R-04).
- The recovery key governance review is required before GA (spec Assumptions).
- Destination uploads are capped at 5 GiB per object (research R-12-a).
- Grants-model custom roles remain unavailable until the sibling PRD lands (research R-10).
