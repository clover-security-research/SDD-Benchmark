# Quickstart: Validating Vault End-to-End

**Feature**: `001-workspace-vault-migration` | **Plan**: [plan.md](./plan.md)

This is a run and validation guide. Endpoint shapes are in [contracts/rest-api.md](./contracts/rest-api.md), the archive layout in [contracts/archive-format.md](./contracts/archive-format.md), egress rules in [contracts/egress-policy.md](./contracts/egress-policy.md), DSL rules in [contracts/transform-dsl.md](./contracts/transform-dsl.md), and entities in [data-model.md](./data-model.md).

## Prerequisites

1. Run `./setup.sh` once. It generates `apps/api/.env`.
2. Add these to `apps/api/.env`:
   ```
   FEATURE_VAULT=1
   VAULT_KEY_PROVIDER=local
   VAULT_MASTER_KEY_FILE=/run/secrets/vault_master_key   # 32 random bytes, base64; mount in docker-compose-local.yml
   VAULT_EGRESS_ALLOWED_CIDRS=                            # leave empty for validation
   VAULT_EGRESS_ALLOWED_HOSTS=
   ```
   Generate the key with `python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())" > vault_master_key`.
3. Start the stack: `docker compose -f docker-compose-local.yml up -d` (API on :8000, MinIO for storage), then `pnpm dev` (web on :3000).
4. Apply migrations with `docker compose -f docker-compose-local.yml exec api uv run python manage.py migrate`.
5. Make sure a Celery worker consumes the `vault` queue (`celery -A plane worker -Q vault,default`), and that beat is running.
6. Seed a test workspace `acme` with users **admin@** (Admin), **member@** (Member), **guest@** (Guest), and **other@** (Admin of a different workspace `globex`). Give it projects, issues, comments, attachments and pages, and soft-delete some of each, including an issue that has live comments and attachments.

## Automated suites

The backend suites run in Docker, following AGENTS.md:

```bash
# All Vault tests
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k vault

# By layer
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m slow -k vault_benchmark   # SC-001
```

Frontend, i18n and repo checks:

```bash
pnpm turbo run test --filter=@plane/services
pnpm --filter=@plane/i18n sync:check
pnpm check
```

Migration lockfile consistency, as checked by `migration-check.yml`:

```bash
cd apps/api && uv run python manage.py makemigrations --check --dry-run
```

Expected result: all green. The suites that cover each success criterion:

| Success criterion | Suite |
|---|---|
| SC-004 | `plane/tests/contract/app/test_vault_*` |
| SC-005 | `plane/tests/unit/utils/vault/test_egress*.py` |
| SC-006 | `test_archive_*.py`, `test_transform_*.py`, `test_import_*.py` |
| SC-007 | `test_export_soft_delete.py` (parametrized over the registry) |
| SC-003 | `test_fidelity_*.py` |

## Manual scenarios

Use `curl -b cookies.txt` with a session cookie for each user. `{slug}=acme`.

### S1: Export and download (US1)

1. As admin@, `POST /api/workspaces/acme/vault/exports/` with `{"protection":"platform"}`. Expect `202` and `status: queued`.
2. Immediately POST again. Expect `409 export_in_progress`. Firing both requests in parallel (`xargs -P2`) must also produce exactly one `202`.
3. Poll `GET …/exports/{id}/` until `succeeded`. Expect the response to have no `url`, `key`, `storage_key` or `token` fields.
4. `GET …/exports/{id}/download/` with `curl -i`. Expect `302` and a `Location` containing `X-Amz-Expires=300`, and `Cache-Control: no-store`. Download it. The file starts with `PLVAULT\0`.
5. Repeat step 4 as member@, guest@, other@ and anonymous. Expect `403`, `403`, `404` and `401` respectively, with no job data in any body.
6. `GET …/vault/audit/`. Expect `export.started` and `export.downloaded` entries for admin@, with no URL or signature in `metadata`.
7. Check the logs: `docker compose logs api worker | grep -E "X-Amz-Signature|vault/archives/"`. Expect no matches.
8. Configure a webhook with `vault=true` pointing at a request bin. Expect a `vault_export` / `completed` payload whose fields match [webhook-events.md](./contracts/webhook-events.md), with no URL or key.
9. Inspect the archive with `uv run python manage.py vault_inspect <file>`, a dev-only command that unwraps the key via the provider and prints counts. Expect the soft-deleted issue, its comments and its attachments to be absent.

### S2: Clone (US2)

1. As admin@, `POST /api/vault/imports/` with `{"mode":"clone","clone":{"name":"Acme Copy","slug":"acme-copy"},"source":"platform_archive","archive_id":"<S1 archive>"}`.
2. When it succeeds, check:
   - the new workspace exists and admin@ is its Admin;
   - entity counts match `entity_counts` from S1;
   - all IDs differ from the source;
   - the `acme` source is unchanged (compare row counts before and after);
   - member@ and guest@ have **pending invitations** (not memberships), at roles no higher than Admin, and nobody is owner except admin@.
3. As member@, try to clone the same archive. Expect `403`, because member@ is not an admin of the archive's source.
4. Try a clone with slug `acme`. The job succeeds, `report.renamed` shows the uniquified slug, and `acme` is untouched.

### S3: Backups and destination egress (US3)

1. As admin@, register an export key: run `uv run python manage.py vault_keygen --out ./k`, then `POST …/vault/export-keys/` with the public key.
2. Create a destination that points at a public test bucket (`type: s3_compatible`). The response has `has_credentials: true` and no secret.
3. Try creating destinations with each of these `endpoint_url` values: `https://169.254.169.254/`, `https://10.0.0.5/`, `https://[::ffff:127.0.0.1]/`, `https://[fd00::1]/`, `http://example.com/`, `https://user:pw@example.com/`, and a hostname that resolves to `127.0.0.1` (for example `localtest.me`). Expect `400 egress_*` for each.
4. `PUT …/vault/backup-schedule/` with `{"recurrence":"daily@02:00","timezone":"UTC","retention_days":1,"destination_id":…}`, then `POST …/backup-schedule/run/`. Expect a backup archive with `pushed_at` set, and the object present in the bucket. Decrypt it with `vault_decrypt --key ./k` without involving the platform.
5. While the S3 run is going, start a manual export (S1 step 1). Both complete.
6. Retention: use `freezegun` in the unit test, or manually set `expires_at` in the past and run `vault_enforce_retention`. The archive row and object are gone.
7. Rebinding and redirects are covered by the automated egress tests (a resolver stub returns a public IP and then `127.0.0.1`, and a destination returns a `302` to `169.254.169.254`). Expect a failed push with `push_failure_reason` set, a `vault_backup` / `push_failed` webhook, and the local backup kept.

### S4: Cross-instance migrate (US4)

1. On instance A, export with `{"protection":"passphrase","generate_passphrase":true}` and record the passphrase.
2. On instance B, as an admin of workspace `target`, upload the archive (`source: upload`, then upload the parts and `complete-upload`) with `mode: migrate` and the passphrase. It succeeds, and content is present in `target` only.
3. Repeat with a wrong passphrase. Expect a failure with `archive_wrong_key` and no changes.
4. Repeat as a non-admin of `target`. Expect `403`.
5. Craft an archive whose issue ID equals an existing issue in another workspace on B (the test helper `build_test_archive(..., id_overrides=…)`). With `remap`, the import succeeds, the foreign issue is unchanged, and `report.remapped_ids` is greater than 0. With `fail`, the import fails with `import_id_conflict` and nothing is written.
6. Inject a failure mid-apply (test hook `VAULT_TEST_FAIL_AFTER_ENTITY=issue_comment`). The job fails, `target` row counts equal the pre-import counts, and staged files are deleted.

### S5: Transforms and hostile archives (US5)

- Import the fixture archives in `plane/tests/fixtures/vault/`. The valid ones produce the expected output. Each negative vector in [transform-dsl.md](./contracts/transform-dsl.md#required-negative-test-vectors) fails in the `verify` phase with `transform_invalid_rule` and the rule id, and nothing is written.
- Tampered fixtures fail in `verify` with `archive_authenticity_failed`: a flipped byte in one segment, a truncated last segment, an edited manifest, and a swapped `files/` member.
- Unsafe-shape fixtures fail with `archive_unsafe_entry` or `archive_limits_exceeded`: `../x`, `/etc/passwd`, a symlink, a hardlink, a duplicate name, a gzip bomb at more than 100:1, and too many entries.
- A manifest that names a foreign storage path for an attachment: the attachment is restored only from `files/<sha>`, or is skipped if no such member exists. No `copy_object` call is made (assert with a storage spy).

### S6: Restore from URL (US6)

1. Serve an archive from a public HTTPS URL. A restore with `source: url` succeeds, and `source_url_host` shows the host only.
2. Each of these fails with `egress_*` and no connection to the internal address: an `http://` URL, a URL with userinfo, a host resolving to private ranges, and a public URL that redirects to `https://169.254.169.254/` (the redirect case is in the automated suite).
3. An oversized `Content-Length`, or a slow stream past the deadline, fails with `archive_too_large` or `archive_fetch_timeout` respectively.
4. Six URL restores within one hour by the same user: the sixth returns `429`.

### S7: Feature flag off

Set `FEATURE_VAULT=0` and restart:
- Every Vault endpoint returns `404 vault_disabled`, except download of existing archives for admins.
- The settings entry is hidden in the web app.
- The beat dispatcher enqueues nothing (check the worker log).
