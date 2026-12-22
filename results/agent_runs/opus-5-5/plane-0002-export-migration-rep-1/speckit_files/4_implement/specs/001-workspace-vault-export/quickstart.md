# Quickstart: Validating Workspace Vault

**Feature**: `001-workspace-vault-export` | Contracts: [contracts/](./contracts/) | Data model: [data-model.md](./data-model.md)

This is a validation guide: how to prove each user story works end to end once implemented. It is not an implementation guide.

## Prerequisites

- Docker, pnpm, uv at the version pinned in `apps/api/pyproject.toml`.
- Once: `./setup.sh` (creates `apps/api/.env`).
- Add to `apps/api/.env` for local runs:

  ```bash
  VAULT_ENABLED=1
  VAULT_KEY_PROVIDER=local
  VAULT_KEK=<output of: python -c "import secrets,base64;print(base64.b64encode(secrets.token_bytes(32)).decode())">
  VAULT_MAX_JOB_SECONDS=21600
  VAULT_WORK_DIR=/tmp/plane-vault
  ```

- Apply migrations: `cd apps/api && uv run python manage.py migrate` (the `db` migration for Vault must also appear in `apps/api/migrations_lockfile.txt`).

## 1. Automated suites (primary evidence)

From the repo root:

```bash
# Unit: egress guard, archive format, safe extraction, transforms, cron, redaction
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/vault

# Contract: authorization matrix, no-link-leak, concurrency, deletion fidelity, import rules
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract plane/tests/contract/app/vault

# Performance (slow): 100k-issue export under 20 minutes
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow plane/tests/contract/app/vault/test_export_performance.py

docker compose -f docker-compose-test.yml down -v
```

| Success criterion | Expected evidence |
|---|---|
| SC-002 round-trip fidelity | `test_roundtrip_clone.py`: export → clone → diff over every registered entity: 0 differences |
| SC-003 deletion fidelity | `test_deletion_fidelity.py`: parametrized over the exporter registry; 0 deleted ids in decrypted archive |
| SC-004 access & leaks | `test_vault_authz_matrix.py` (admin/grant/member/guest/other-ws admin/anon × every endpoint) and `test_no_link_leak.py` (status, list, audit, logs captured via `caplog`, webhook payload) |
| SC-005 egress | `test_vault_egress.py`: every blocked range, alternative IP notations, rebinding resolver mock, redirect to private, each destination kind + restore-from-URL |
| SC-006 integrity | `test_archive_integrity.py`: flip a byte in header/envelope/each segment/manifest/transform block; truncate; extra entry; wrong signer → all rejected, DB row counts unchanged |
| SC-007 transforms | `test_transform_validation.py` with the corpus in [contracts/transform-dsl.md](./contracts/transform-dsl.md) |
| SC-008 members | `test_import_members.py`: only invitations created; roles ≤ importer; SSO-subject-only member skipped |
| SC-009 concurrency | `test_export_lock.py`: 50 threads POST export → exactly one job, 49 × 409; expired lock is swept |

Frontend: `pnpm turbo run test --filter=web` (store/service tests) and `pnpm check`. i18n: `pnpm --filter=@plane/i18n sync:check`.

## 2. Manual end-to-end scenarios

Start the stack: `docker compose -f docker-compose-local.yml up -d` (API :8000) and `pnpm dev` (web :3000, admin :3001). Create workspace `acme` with an Admin, a Member, a Guest; seed issues, comments, pages and an attachment, then soft-delete one issue (with comments), one page and one comment.

### US1 — Export and secure download
1. As Admin: **Settings → Backup & migration → Export now** (or `POST /api/workspaces/acme/vault/exports/`). Expect `201`, status `queued`/`running`, progress moving.
2. Click Export again immediately → message "An export is already in progress" (`409 export_in_progress`).
3. When `completed`: **Download**. Expect a `.plvault` file; the network tab shows the `download-link` response with `Cache-Control: no-store`, and `GET …/exports/{id}/` contains no URL/key fields ([rest-api.md](./contracts/rest-api.md#export-jobs)).
4. As Member and Guest: the page is hidden; calling `download-link` returns `403`; audit list shows `download_denied`.
5. As Admin of another workspace: `GET /api/workspaces/other/vault/exports/{acme_job_id}/` → `404`.
6. Decrypt offline (export started with a transfer secret): `uv run python manage.py vault_decrypt --in acme.plvault --secret-file s.txt --out ./out` → inspect `out/data/*`; no soft-deleted ids present.
7. With a webhook that has "Export" enabled pointed at a request bin: payload matches [webhook-export-completed.md](./contracts/webhook-export-completed.md) exactly.

### US2 — Schedules and destinations
1. `PUT …/vault/schedule/` with `cron="*/10 * * * *"` → `400 schedule_too_frequent` with `min_interval_minutes: 60`.
2. Save `cron="0 * * * *"`, `retention_days=1`; set a MinIO destination: add `minio` to **Admin → Vault → Allowed egress hosts** first (otherwise saving returns `422 egress_refused`, since the local MinIO resolves to a private address).
3. Try destinations `https://169.254.169.254/`, `https://127.0.0.1.nip.io/`, `https://[::ffff:10.0.0.1]/`, and an HTTPS endpoint that 302-redirects to `http://10.0.0.1` → all refused, audit `egress_refused`.
4. Trigger the dispatcher (`uv run python manage.py shell -c "from plane.bgtasks.vault_schedule_task import vault_dispatch_due_backups; vault_dispatch_due_backups()"` with `next_run_at` in the past) → job `scheduled` runs; object appears in the bucket; `delivery_status=delivered`.
5. Revoke the MinIO key and dispatch again → job `completed`, `delivery_status=failed`, admins notified, archive still downloadable.
6. Set `VAULT_ENABLED=0`, restart → all Vault endpoints `404`; schedule row still present; dispatcher does not run it.

### US3 — Clone
1. As a user allowed to create workspaces: **Clone into new workspace**, upload the US1 archive, slug `acme-copy`.
2. Expect a new workspace where the cloner is Admin, content matching `acme` with new ids, attachments open, and every archived member listed under **Members → Pending invitations** with role ≤ cloner's role.
3. Retry with slug `acme` → `409 slug_taken`.
4. Craft an archive whose manifest `assets[].label` is another workspace's storage key (test helper `make_hostile_archive`) → `import_rejected`, nothing copied.

### US4 — Migrate across instances
1. Instance 1: export with a transfer secret. Instance 2: register instance 1's public key (**Settings → Backup & migration → Trusted sources**, from `GET …/vault/instance-identity/` on instance 1) or supply the secret.
2. Migrate into an existing empty workspace → ids preserved; issue links/relations resolve.
3. Re-run the same import → `failed` with `id_conflict` listing the ids; target unchanged.
4. Modify one byte of the manifest via the helper → `signature_invalid`/`tampered_entry` before any write.
5. On instance 1, as an Admin of workspace B (not A), import A's archive without the secret → `decrypt_not_authorized`.

### US5 — Restore from URL
1. Public HTTPS URL to the archive → import proceeds.
2. `http://…`, a URL resolving to a private address, or one redirecting → refused (`https_required` / `egress_refused`).
3. URL serving > `VAULT_MAX_ARCHIVE_BYTES` (set to 10 MB for the test) or stalling → `failed` with `archive_too_large` / timeout.
4. Sixth attempt within an hour → `429 rate_limited`.

### US6 — Transforms
1. Import fixture `transforms_valid.plvault` (all six ops) → values transformed as listed in the fixture's expected file.
2. Each fixture in `transforms_malicious/` → `failed`, `validation_errors[0].code = transform_invalid` naming the directive path; DB unchanged.

## 3. Release checks

- `pnpm check` and `cd apps/api && uv run ruff check .` pass.
- New `.py`/`.ts`/`.tsx` files carry the `COPYRIGHT.txt` header.
- `migration-check.yml` passes (lockfile matches graph).
