# Quickstart: Validating Workspace Vault

A validation guide. Contracts: [contracts/vault-api.yaml](./contracts/vault-api.yaml), [contracts/archive-format.md](./contracts/archive-format.md). Entities: [data-model.md](./data-model.md).

## Prerequisites
- `./setup.sh` has been run (generates `apps/api/.env`).
- Backend tests run in Docker: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/vault`
- For manual runs: the API stack via `docker-compose-local.yml` (:8000), `pnpm dev` for the web app, and `VAULT_ENABLED=1` in `apps/api/.env`.
- Migration: `cd apps/api && uv run python manage.py makemigrations db -n vault_models` (this also rewrites `migrations_lockfile.txt`).

## Scenarios

1. **Flag off**: every `/api/workspaces/<slug>/vault/...` route returns 404. Expected: no Vault UI, and no beat work.
2. **Key setup (Phase 0/1)**: register a workspace X25519 public key (CLI helper in `plane/vault/crypto.py`, run through `manage.py`). Expected: `POST …/exports/` returns 412 before a key exists, and 202 after.
3. **Export and secure download (US1)**:
   - As an admin, `POST …/exports/` returns 202. Polling `GET …/exports/{id}/` shows status and progress, and its JSON has no `url` or `key`.
   - A second concurrent `POST` returns 409 (also under two simultaneous requests: `pytest -k concurrent_manual_export`).
   - `POST …/download/` returns a link with `expires_at` ≤ 10 min, and a second call returns a different link.
   - A member, a guest, a non-member and an anonymous caller all get 403/404 with no location in the body.
   - The audit trail shows start, download and denied entries without any query string.
   - Decrypt the archive with the private key (`manage.py vault_decrypt`). Expected: soft-deleted seed records are absent (SC-004).
4. **Backups (US2)**: create a schedule (`*/5 * * * *`; the default minimum interval is one hour, so set `VAULT_MIN_SCHEDULE_INTERVAL_SECONDS=300` first) with an S3-compatible MinIO destination (compose MinIO is already available locally). Expected: an object appears in the bucket and the run is listed as success. Destination endpoints of `127.0.0.1`, `169.254.169.254`, `[::1]`, `[::ffff:10.0.0.1]` and a rebinding-DNS test double are rejected, with no socket opened (egress tests). Setting `VAULT_EGRESS_ALLOWED_CIDRS` to the MinIO range makes the MinIO destination valid. Retention: age an archive past `retention_days` and run the maintenance task, and it is removed.
5. **Migrate and clone (US3)**: export workspace A, then clone into slug `a-copy` and verify new ids, references intact and the caller as admin. Migrate into workspace B as its admin (works) and as a non-admin (403 before the archive is read). Forged archives (colliding ids, escalated roles, unverified emails) produce 0 writes outside the target and no privilege escalation (`pytest plane/tests/contract/app/vault -k security`).
6. **Transforms and integrity (US4)**: valid directives apply in order. Malformed directives, a modified data file, a recomputed hash without the signing key, `{0.__class__}` templates, helper recursion and traversal asset paths are all rejected with nothing written.
7. **Restore from URL (US5)**: a public https archive restores. `http://`, private/metadata hosts, redirects to them, oversized archives and compression bombs are refused. The 6th attempt in an hour returns 429.
8. **Compliance (US6)**: inspect audit records and the `vault.export.completed` webhook payload. Expected: job id and metadata only, with no links or keys.
9. **Round trip (SC-007)**: `pytest plane/tests/contract/app/vault/test_round_trip.py` compares all live entity types after export, then import.

## Lint and checks
`cd apps/api && uv run ruff check .`, `pnpm check` for the frontend, `pnpm --filter=@plane/i18n sync:check` for locales.

## Additional notes (implementation)

- **Webhook opt-in**: the export-completed webhook is sent only to active workspace webhooks that have the new `vault` option enabled.
- **Memory bound / 100k work items**: `unit/vault/test_memory_bound.py` checks that export memory does not grow with the record count. For the timing check, seed 100k work items (for example with a management shell loop using `bulk_create`), start an export, and compare the job's `created_at` and `finished_at`. Peak memory should stay flat; watch the worker RSS while the job runs.
- **GCS destinations** use the S3-interoperability endpoint with HMAC keys (`access_key_id`, `secret_access_key`); native GCS auth is not implemented.
