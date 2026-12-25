# Quickstart: Validating Workspace Vault

Prereqs: `./setup.sh` (generates `apps/api/.env`); set `VAULT_ENABLED=1`, `VAULT_KEK` (local key
provider) and a signing key pair via `VAULT_SIGNING_PRIVATE_KEY` in `apps/api/.env`.

## Automated
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit/vault plane/tests/contract/app -k vault
docker compose -f docker-compose-test.yml down -v
```
Expected: all pass, including per-entity soft-delete, concurrent-export (SC-008), SSRF, tamper,
and secret-leak suites.

## Manual scenarios (map to spec stories)
1. **Export + download (US1)** — as admin `POST /api/workspaces/<slug>/vault/exports/`; poll status until `completed`; `POST .../download/` returns a link ≤10 min. Repeat as a guest/plain member: `403` and an audit record. Status JSON contains no URL/key.
2. **Concurrency** — fire two `POST exports/` at once: one `201`, one `409`.
3. **Backup (US2)** — create destination (local MinIO via `VAULT_ALLOWED_INTERNAL_HOSTS`) and a `* * * * *` schedule; confirm archive delivered. Try an endpoint resolving to `169.254.169.254`/`127.0.0.1`: `400 destination_blocked`.
4. **Clone/migrate (US3/4)** — clone seeded workspace; confirm new ids and caller as admin. Flip one byte of an archive and import: rejected before writes (`SC-005`).
5. **Transforms (US5)** — import with unknown op/helper: whole import rejected, zero rows written.
6. **Restore-from-URL (US6)** — public https archive imports; URL redirecting to `http://127.0.0.1` refused; 21st request in an hour `429`.
7. **Compliance (US7)** — soft-delete one of each entity type, export, grep decrypted manifest/data: none present.

Details: [contracts/api.md](./contracts/api.md), [data-model.md](./data-model.md).
