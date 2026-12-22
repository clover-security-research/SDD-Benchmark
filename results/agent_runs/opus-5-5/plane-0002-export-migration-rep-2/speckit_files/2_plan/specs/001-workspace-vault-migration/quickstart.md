# Quickstart: Validating Workspace Vault

How to prove the feature works end to end. Endpoints and payloads are in [contracts/rest-api.md](./contracts/rest-api.md),
the archive format in [contracts/archive-format.md](./contracts/archive-format.md) and entities in
[data-model.md](./data-model.md). This guide only lists scenarios, commands and expected outcomes.

## Prerequisites

- Docker and Docker Compose, `pnpm`, and `uv` at the version in `apps/api/pyproject.toml`.
- Once: `./setup.sh` (creates `apps/api/.env`).
- Add to `apps/api/.env` (dev) and the `api-tests` service environment in `docker-compose-test.yml`:
  - `VAULT_KEY_PROTECTION_KEY` — 32 random bytes, base64 (`python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"`)
  - `VAULT_WORK_DIR=/tmp/vault`
  - optional: `VAULT_EGRESS_ALLOWED_HOSTS=test-minio` (only for testing an internal S3-compatible destination)
- Migrations: `cd apps/api && uv run python manage.py migrate` (new `vault` app plus `db` webhook column).
- Turn on the instance flag `ENABLE_VAULT=1` (god mode → instance configuration) and the workspace flag
  (`PATCH /api/workspaces/{slug}/vault/settings/ {"is_enabled": true}`).
- Celery worker must consume the `vault` queue; beat must be running for backup scenarios.

## Automated suites

| Suite | Command | Proves |
|---|---|---|
| All Vault tests | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k vault` | everything below |
| Unit only | `... pytest -m unit plane/tests/unit/vault` | egress policy, crypto, archive reader, DSL validator, registry |
| Contract only | `... pytest -m contract plane/tests/contract/app/vault` | API authz, response shapes, no-leak |
| Slow (perf/concurrency) | `... pytest -m slow plane/tests/unit/vault plane/tests/contract/app/vault` | SC-001, SC-007 |
| Lint/types | `cd apps/api && uv run ruff check .` ; `pnpm check` | conventions |
| Migration lockfile | `cd apps/api && uv run python manage.py makemigrations --check --dry-run` | lockfile in sync |
| i18n | `pnpm --filter=@plane/i18n sync:check` | `vault` namespace keys in every locale |

Teardown: `docker compose -f docker-compose-test.yml down -v`.

## Scenario checklist (manual or scripted against `pnpm dev` + local API)

Use two browser sessions / API clients: **admin A** and **member M** of workspace `acme`, plus **outsider O**.

### US1 — Export and secure download

1. Seed: `uv run python manage.py vault_seed_demo --workspace acme --issues 500 --with-deleted` (dev-only
   management command added by this feature; creates live and soft-deleted issues, comments, attachments, pages).
2. A: `POST /api/workspaces/acme/vault/exports/` → `202`, status `queued` → poll `GET …/exports/{id}/` until
   `completed`. **Expect** the response never contains `url`, `storage_key` or any `X-Amz-` text.
3. A: `POST …/exports/{id}/download/` → `200 {url, expires_at}`; download within 10 min succeeds; after 10 min the
   same URL returns `403` from storage.
4. Check `GET …/vault/audit-events/` has `export.started`, `export.completed`, `export.downloaded` without any URL.
5. M and O: start/list/get/download → `403` with identical bodies for an existing and a random job id.
6. Concurrency: fire two `POST …/exports/` at the same moment → one `202`, one `409 VAULT_EXPORT_IN_PROGRESS`.
7. Decrypt a portable export offline:
   `uv run python manage.py vault_decrypt ./acme.plvault --passphrase-stdin --out ./acme-extract`; **expect** no
   soft-deleted ids from step 1 in any `entities/*.jsonl` and no `assets/` file of a deleted attachment.
8. With a webhook subscribed to `vault_export` (point it at a public request-bin), **expect** the payload key set from
   [contracts/webhook-export-completed.md](./contracts/webhook-export-completed.md).

### US2 — Backups and destinations

1. A: `PUT …/vault/backup-schedule/` daily, retention 1 day; `PUT …/destination/` with `type=s3_compatible`,
   `endpoint_url=https://<public test bucket host>` → `200`, response shows `credentials_hint` only.
2. `POST …/backup-schedule/run/` → job completes, `delivery_status=delivered`, object present in the bucket.
3. Blocked destinations → `400 VAULT_EGRESS_BLOCKED` on save: `https://127.0.0.1`, `https://169.254.169.254`,
   `https://169.254.1.1`, `https://[::1]`, `https://[::ffff:10.0.0.1]`, `https://100.64.0.1`, a hostname resolving to
   `10.0.0.5`, an HTTPS URL that `302`s to `http://169.254.169.254/`. `http://…` → `400 VAULT_HTTPS_REQUIRED`.
4. Rebinding: save a destination whose DNS later changes to a private IP (in tests: patched resolver) → run marked
   `delivery_status=failed`, archive still listed, admins emailed, `backup.delivery_failed` audit event.
5. Retention: advance time (`freezegun` in tests) past `retention_days` and run `vault_prune_backups` → archive row
   `expired`, object deleted, download → `410`.
6. M: `GET/PUT …/backup-schedule/` → `403`.

### US3 — Clone

1. A (admin of `template`): `POST /api/vault/imports/clone/` with `source_type=export_job` (a completed export of
   `template`) and `workspace: {name, slug: "engagement-1"}` → job completes; A is admin of `engagement-1`; counts
   match the source; all ids differ; images in descriptions load.
2. Archived members → pending invitations in `engagement-1` with roles ≤ A's role; no `WorkspaceMember` rows besides A.
3. User who is **not** admin of `template` tries the same with that `export_job` id → `404`.
4. Tampered archive (flip one byte in `payload.bin`, or re-sign with an unknown key) → job goes to
   `awaiting_untrusted_confirmation` (unknown key) or `failed VAULT_SIGNATURE_INVALID`; nothing written.
5. Crafted archives from the unit-test fixtures (`plane/tests/unit/vault/fixtures/`): traversal, symlink, device file,
   duplicate entry, zip-bomb ratio, manifest naming another workspace's asset key → refused, nothing written, no
   storage read outside the archive.

### US4 — Migrate across instances

1. Export from instance A with a passphrase. On instance B, god mode: add A's public key as trusted
   (`GET /api/instances/vault/signing-key/` on A → `POST /api/instances/vault/trusted-keys/` on B).
2. B admin of `target`: `POST /api/workspaces/target/vault/imports/` (`mode=migrate`, upload, passphrase) → ids preserved.
3. Without trusting A's key → `awaiting_untrusted_confirmation`; confirm with the slug → proceeds and
   `import.untrusted_confirmed` is audited.
4. Wrong/missing passphrase → `failed VAULT_DECRYPTION_FAILED`.
5. Collision: archive containing an id that exists in another workspace on B → `failed VAULT_ID_COLLISION`, report
   lists entity + id only, other workspace unchanged.
6. `source_url` pointing to (or redirecting to) a private address → refused; 6th URL import within an hour → `429`.
7. Archive with records carrying `deleted_at` → `report.entities.*.skipped_deleted` > 0; none of them live.

### US5 — Transform DSL

1. Import a fixture archive using each op (`rename_field`, `remap_enum`, `set_order`, `template`, `lookup`,
   `call_helper` with built-in and custom helpers) → values as expected in the fixture's `expected.json`.
2. Fixtures that must be refused before any write (`VAULT_INVALID_DIRECTIVE`): unknown op, extra key, lookup
   `created_by.password`, lookup depth 4, template `{0.__class__}` / `{0[0]}` / `{0:>9999}`, `set_order` with a
   string expression, helper cycle `a→b→a`, depth-4 helper, helper output > 10 KB.

## Success-criteria evidence

| SC | Evidence |
|---|---|
| SC-001 | `slow` benchmark: 100k-issue seeded workspace export < 20 min, peak RSS stays flat (recorded in test output) |
| SC-002 | round-trip test: export → clone → field-by-field compare per registry entity, asset bytes hashed |
| SC-003 | registry-driven soft-delete test (every entity: deleted row + live row under deleted parent) |
| SC-004 | parametrized authz contract test: {member, guest, outsider, anonymous} × every endpoint |
| SC-005 | parametrized egress test: every blocked range × {direct, DNS, rebinding, redirect} × {s3_compatible, https, restore-url} |
| SC-006 | tamper matrix: header, payload byte, signature, manifest hash recomputed → all refused |
| SC-007 | 1,000 concurrent start attempts (thread pool) → exactly one job row |
| SC-008 | log-capture fixture + webhook/audit/job-status scanners assert no presigned query string, credential, key or passphrase |
| SC-009, SC-010 | product analytics after GA; UI flow review (start → download in ≤ 3 interactions) |
