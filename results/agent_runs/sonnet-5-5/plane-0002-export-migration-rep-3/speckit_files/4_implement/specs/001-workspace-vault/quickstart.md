# Quickstart: Validating Workspace Vault

Prereqs: `./setup.sh` (creates `apps/api/.env`), set `VAULT_ENABLED=1` and `VAULT_MASTER_SECRET=<random 32+ bytes>` in the test env. Endpoint shapes: [contracts/vault-api.openapi.yaml](./contracts/vault-api.openapi.yaml). Entities: [data-model.md](./data-model.md).

## Automated
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/vault
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check
```
Expected: all pass; the registry test fails if any exporter lacks a soft-delete regression test.

## Manual scenarios (dev stack, `pnpm dev` + API on :8000)
1. **Export/download (US1)**: as admin POST `/vault/exports/`, poll `/vault/exports/{id}/` until `completed`; verify the body has no URL/key; POST `.../download/` twice and confirm two different links that each expire after 10 min. Repeat as member, other-workspace admin, anonymous: expect denied with no metadata; via other workspace slug: 404. Fire two starts concurrently: exactly one 202, one 409.
2. **Backups (US2)**: create schedule with MinIO destination (allow-list `VAULT_EGRESS_ALLOWLIST=minio`), trigger dispatcher, check object arrives and run is recorded; try `http://169.254.169.254`, `[::ffff:127.0.0.1]`, a redirecting host: all rejected. Read config back: no secrets.
3. **Clone (US3)**: clone an export to a new workspace; compare counts, check assets live under the new workspace prefix.
4. **Migrate (US4)**: import into an empty target as target-admin; as non-admin expect denial; archive with a verified-email collision/unverified collision checks invite vs link; archive granting roles above importer is reduced and reported.
5. **Restore URL (US5)**: public HTTPS archive works; internal/redirect/rebinding fixtures rejected; 6th request in an hour refused.
6. **Hostile archives (US6/SC-008)**: run fixtures (tampered chunk, forged hash without key, `../` names, symlink, zip-bomb ratio, foreign asset path, custom helper, `__class__` lookup): all rejected, no rows written.
7. Flag off: every `/vault/` route returns 404.

## Performance note (SC-001)

A 100k-issue export was **not** run during implementation: no seeded dataset of that size or production-like infrastructure was available in the build environment. What was verified instead:

- Memory is bounded by design: entities are spooled through disk-backed temp files, rows are iterated in fixed-size batches, and the AES-256-GCM stream works in `VAULT_CHUNK_SIZE` chunks, so no step holds a whole entity set or archive in memory. The chunk-boundary tests (`test_keys_stream.py`, `test_export_service.py`) cover multi-chunk archives.
- Throughput and the < 20 minute target are **unmeasured**. To close this, seed 100k issues, run an export with `VAULT_ENABLED=1`, and record wall time and peak RSS of the Celery worker here.
