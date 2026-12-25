# Quickstart: Validating Vault

**Feature**: `001-vault-export-migration` | **Plan**: [plan.md](plan.md) | **Contract**: [contracts/vault-api.yaml](contracts/vault-api.yaml) | **Data model**: [data-model.md](data-model.md)

This guide lists runnable checks that show each user story works end to end. It does not repeat the endpoint shapes or the model fields; those are in the contract and the data model.

## Prerequisites

1. Repository set up as in `AGENTS.md`. Run `./setup.sh` once to create `apps/api/.env`.
2. Two keys in `apps/api/.env`. Generate each as 32 random bytes, base64-encoded:

   ```bash
   python3 -c "import base64,os; print(base64.b64encode(os.urandom(32)).decode())"
   ```

   Set them as `VAULT_MASTER_KEY` and `VAULT_RECOVERY_KEY`.
3. Turn the feature on: `FEATURE_VAULT=1`.
4. Start the stack: `pnpm dev` (web, admin, space, live) with the API in Docker through `docker-compose-local.yml`.
5. Seed two workspaces with `apps/api/plane/tests` fixtures or the dev seed command. Each needs live issues, pages, comments, an attachment and a custom member. Make one of them soft-delete a comment and an attachment, so Scenario 1 can check exclusion.
6. Prepare users: `admin_a` (admin of workspace A), `member_a` (member of A), `outsider` (member of no workspace A), and `admin_b` (admin of workspace B).

## Scenario 1: Export, download, and access control (User Story 1, P1)

```bash
# As admin_a
curl -s -X POST "$BASE/api/workspaces/a/vault/exports/" -H "Cookie: $ADMIN_A"
# Expect 202 with status "running"

# Second request while the first runs (FR-006)
curl -s -X POST "$BASE/api/workspaces/a/vault/exports/" -H "Cookie: $ADMIN_A"
# Expect 409, code "export_already_running"

# Poll until completed
curl -s "$BASE/api/workspaces/a/vault/exports/$JOB/" -H "Cookie: $ADMIN_A"
# Expect status "completed", download.available true, and a link while valid

# Download as admin: expect 302 to a presigned link valid for 10 minutes
curl -sI "$BASE/api/workspaces/a/vault/exports/$JOB/download/" -H "Cookie: $ADMIN_A"

# Refusals (SC-002): expect 403 with no storage key, bucket or path in the body
curl -s "$BASE/api/workspaces/a/vault/exports/$JOB/download/" -H "Cookie: $MEMBER_A"
curl -s "$BASE/api/workspaces/a/vault/exports/$JOB/download/" -H "Cookie: $OUTSIDER"
curl -s "$BASE/api/workspaces/a/vault/exports/$JOB/download/"            # no cookie: 401
```

Then check the output:

- Decrypt the archive with the workspace DEK and confirm: the soft-deleted comment and attachment are absent (SC-005), and the live counts match the seed.
- Check `VaultAuditEvent` has one `download_requested` row for each request above, including the refused ones, and no `path` value contains `X-Amz-` or `?`. This is FR-014 and FR-015.
- Check the `export.completed` webhook body (if a webhook is configured) has `job_id`, `workspace_id`, `completed_at` and `archive_size_bytes`, and no `storage_key` or URL (A-6).

Re-request the status within 10 minutes: the same link should come back (FR-013). After 10 minutes, a new link should come back.

## Scenario 2: Scheduled backup with retention (User Story 2, P2)

```bash
# Create a schedule every night at 02:00 UTC, 30-day retention, platform storage
curl -s -X POST "$BASE/api/workspaces/a/vault/backup-schedules/" -H "Cookie: $ADMIN_A" \
  -H "Content-Type: application/json" \
  -d '{"cron_expression":"0 2 * * *","retention_days":30}'

# Confirm a periodic task was created (it should show in the django_celery_beat tables)
```

To avoid waiting for 02:00, trigger a run directly with the Celery shell:

```bash
# From apps/api
uv run python -m celery -A plane.celery call plane.bgtasks.vault_backup_task.run_schedule --args='["<schedule-id>"]'
```

Expect: a `VaultBackupRun` with `outcome=succeeded` and an archive, visible in the run history.

HTTPS destination guard (FR-040, FR-041):

```bash
# Each must be refused at save time with 400 and "outbound_target_refused" or "validation_error"; no request is sent
for url in http://example.com/hook https://169.254.169.254/ https://127.0.0.1/ https://10.0.0.5/
do
  curl -s -X POST "$BASE/api/workspaces/a/vault/destinations/" -H "Cookie: $ADMIN_A" \
    -H "Content-Type: application/json" -d "{\"type\":\"https\",\"endpoint\":\"$url\"}"
done
```

Retention (FR-021): create an archive, then set its `retention_expires_at` into the past. Run the retention task:

```bash
uv run python -m celery -A plane.celery call plane.bgtasks.vault_retention_task.purge_expired_archives
```

Expect the archive removed from platform storage, and a newer archive kept. An HTTPS-delivered archive should produce an `archive_delete_skipped` audit event, not a deletion claim.

Credential masking (FR-024): create an S3 destination with a secret, then `GET` it. Expect `credentials_mask` only, with no secret in the body.

## Scenario 3: Clone a template into a new workspace (User Story 3, P3)

```bash
# Export template workspace A (as in Scenario 1) and keep the archive file
curl -s -X POST "$BASE/api/workspaces/a/vault/imports/" -H "Cookie: $NEW_ADMIN" \
  -F mode=clone -F new_workspace_name="Clone of A" -F archive=@template.zip
# Expect 202; poll GET /imports/{id}/
```

Expect counts that match the source for live records (SC-004), and new IDs for all records.

Tampering (SC-006, FR-033): flip one byte in an `entities/*.enc` chunk and re-run the import. Expect `rejected` with `rejection_reason` naming the hash check, and no new rows in the database. Then flip one byte in `manifest.json` and expect the same outcome from the HMAC check.

Unknown transform (FR-032): edit the manifest transform list to use an unknown operation name and re-sign with a fake HMAC. Expect rejection at validation.

## Scenario 4: Migrate into an existing workspace (User Story 4, P4)

```bash
# As admin of target workspace B: migrate keeps IDs
curl -s -X POST "$BASE/api/workspaces/b/vault/imports/" -H "Cookie: $ADMIN_B" \
  -F mode=migrate -F target_slug=b -F archive=@template.zip

# As a member of B (not admin): expect 403 and nothing written (US4 scenario 2)
curl -s -X POST "$BASE/api/workspaces/b/vault/imports/" -H "Cookie: $MEMBER_B" \
  -F mode=migrate -F target_slug=b -F archive=@template.zip
```

Check: matched users are added with the archived role, clamped to the importer's role (FR-029). Unmatched emails receive invitations and no account is created (FR-030, A-19). Live ID clashes are reported as conflicts and not overwritten (FR-027, A-7).

**Expected gap**: custom roles from the archive are reported as skipped with a warning until the Grants/roles PRD lands (R17, US4 scenario 5).

## Scenario 5: Restore from URL, and the outbound guard (User Story 5, P5)

Allowed URL (US5 scenario 1):

```bash
curl -s -X POST "$BASE/api/workspaces/b/vault/imports/" -H "Cookie: $ADMIN_B" \
  -H "Content-Type: application/json" \
  -d '{"mode":"clone","source_url":"https://archives.example.com/export.zip"}'
```

Refused URLs (SC-003): each of the following must be refused before any connection. Verify by checking that the test server saw no request.

- `http://archives.example.com/export.zip` (plain HTTP)
- `https://127.0.0.1/export.zip` (loopback)
- `https://169.254.169.254/latest/meta-data/` (metadata)
- `https://10.0.0.5/export.zip` (private)
- An HTTPS URL that redirects to `https://127.0.0.1/` (redirect to private, US5 scenario 3)

Rate limit (FR-070, A-14): a sixth restore start within one hour returns 429 with `restore_rate_limited`.

Cross-instance key (US5 scenario 4):

```bash
# Archive from another instance, with no key: expect 422 and "key_unavailable" with no key material
# With the source key supplied as source_data_key: expect 202
```

## Scenario 6: Recovery key (FR-051 to FR-053, SC-010)

From a Django shell as a member of the `vault-support` group, with a ticket reference:

```bash
uv run python manage.py vault_recover --archive <archive-id> --ticket SUP-1234 --out /tmp/dek.bin
```

Expect: the key recovered, a `recovery_key_used` audit event with the archive id and `SUP-1234`, and an error with no recovery for a hard-deleted workspace (FR-053).

Without the group, expect refusal, and no audit event for the attempted use.

## Regression: the legacy exporter is untouched

```bash
curl -s "$BASE/api/workspaces/a/export-issues/" -H "Cookie: $MEMBER_A"
```

The existing member-accessible issue exporter should behave exactly as it did before this change.

## Automated checks

```bash
# Unit: crypto, manifest, DSL, outbound guard, claim
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k vault

# Contract: endpoints and access control
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k vault

# Full suite before merge
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
```

Teardown: `docker compose -f docker-compose-test.yml down -v`.

## Pass criteria

| Check | Pass when |
|---|---|
| Scenario 1 | Refusals return 403 or 401 with no location, and the audit log has one row per request. |
| Scenario 2 | Retention removes old archives and keeps new ones. Credentials are masked. Refused HTTPS targets send no request. |
| Scenario 3 | Tampered archives are rejected with 0 rows written. |
| Scenario 4 | Non-admin imports write nothing. Role clamping holds. |
| Scenario 5 | Each refused URL is refused before connection. |
| Scenario 6 | Recovery use is always audited, and refused without the group. |
| Regression | The legacy exporter is unchanged. |
