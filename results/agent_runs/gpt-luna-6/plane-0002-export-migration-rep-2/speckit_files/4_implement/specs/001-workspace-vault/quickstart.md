# Workspace Vault Quickstart

This guide validates the Vault API and browser workflow after implementation. API shapes and authorization rules are defined in [contracts/vault-api.md](contracts/vault-api.md); archive entities and integrity rules are in [data-model.md](data-model.md).

## Prerequisites

- A local Plane environment with PostgreSQL, Redis, the API, Celery worker, and Celery Beat running. Use the repository setup guide (`./setup.sh`) if this is a fresh checkout, then follow the root `pnpm dev` and API/Docker instructions in `AGENTS.md`.
- Run database migrations in the API environment with `uv run python manage.py migrate` from `apps/api`.
- Configure private S3-compatible object storage and protected runtime settings for Vault workspace/recovery keys. Enable a test workspace webhook endpoint if validating notifications.
- Configure `VAULT_RECOVERY_KEYS` and `VAULT_ACTIVE_RECOVERY_KEY_ID` as protected runtime secrets on the API and worker. Retain old recovery key IDs until all archives wrapped with them have expired. See [the API runtime notes](../../apps/api/README.md#workspace-vault) for rotation and destination credential-key settings.
- One test workspace with an admin account, a second active member, and an account with no membership. Include representative issues, pages, comments, members/roles, and uploaded attachments; also include soft-deleted records and a soft-deleted asset.
- An HTTPS test receiver on an allowed public test domain for destination delivery/remote archive scenarios. Use a controlled DNS record for private/reserved address rejection checks.

## Start and inspect a full export

Set `API_BASE`, `WORKSPACE_SLUG`, and an authenticated session/token accepted by the local API, then request an export as workspace admin:

```sh
curl -sS -X POST "$API_BASE/api/workspaces/$WORKSPACE_SLUG/vault/exports/" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H 'Content-Type: application/json' -d '{}'
```

Poll the returned `status_url` until `completed`. Confirm the response includes a download-link route and no object key or stored signed URL. A second manual export request while the first is queued/processing returns `409 export_in_progress`.

Request a download link as either active workspace member:

```sh
curl -sS -X POST "$API_BASE/api/workspaces/$WORKSPACE_SLUG/vault/exports/$EXPORT_ID/download-link/" \
  -H "Authorization: Bearer $MEMBER_TOKEN"
```

Confirm the link expires within 600 seconds and can be reused with a range request while valid. Confirm an anonymous client and a non-member receive denial. Confirm export status and download-link issuance have Vault audit events and the configured webhook receives `workspace.export.completed` without a download URL.

Decrypt/inspect the downloaded archive using the service's test key adapter. Confirm live supported records and attachment bytes are present, their declared digests match, and deleted records/assets are absent.

## Schedule and delivery

As admin, create a daily UTC schedule with 30-day retention and a test destination using [the destination and schedule schemas](contracts/vault-api.md#backup-destinations-and-schedules). Advance the schedule clock in a test or wait until its due time. Confirm the dispatcher enqueues exactly one scheduled job for that occurrence even when a manual export is active; confirm the job reaches `completed`, destination delivery succeeds, and expiry is set from the schedule's retention period.

Repeat with rejected credentials and a disallowed private/loopback/link-local destination. Confirm the run reports a delivery failure or rejects the unsafe destination without logging credentials or marking delivery successful. Create an HTTPS endpoint pointing to an allowed address that redirects to a disallowed address; confirm the redirect is rejected before the private target is reached.

## Import, clone, and migration

Use a completed archive as the source. Submit an HTTPS source as an admin of the target workspace, or initialize an upload import, upload the encrypted archive to its short-lived private staging URL, and call the completion route. Poll the import job to completion.

- For clone mode, confirm a new workspace is created, the requester is admin, all imported UUIDs and references are consistently remapped, and the source workspace is unchanged.
- For migration mode, confirm IDs are preserved, target-scoped records are restored/updated, target-only records remain, and an ID conflict belonging to another workspace fails safely.
- Confirm matching users by normalized email/external identity receive supported archived grants; unmatched users become invitations; deleted records are restored active; assets and role/grant definitions are available in the target.
- Attempt import as a non-admin of the target (including a source workspace admin who is not target admin); confirm denial.
- Tamper with an archive entry, encrypted bytes, schema version, and transform instruction in separate cases. Confirm integrity/compatibility failures occur before restore writes and return `failed` with stable error codes. Try an HTTPS remote URL that redirects to a private address and an HTTP URL; both are rejected.

## Automated validation

From `apps/api`, run the feature-focused pytest suites added during implementation:

```sh
uv run pytest plane/tests/unit/test_vault_primitives.py plane/tests/unit/test_vault_export.py plane/tests/unit/test_vault_backups.py plane/tests/unit/test_vault_import.py plane/tests/unit/test_vault_remote_import.py
uv run pytest plane/tests/contract/app/test_vault_exports.py plane/tests/contract/app/test_vault_backups.py plane/tests/contract/app/test_vault_imports.py plane/tests/contract/app/test_vault_remote_import.py
```

From the repository root, run the web/API checks selected for the changed packages, then run the full repository checks if the change set permits:

```sh
pnpm check:types
pnpm check:lint
```

Expected result: all focused archive/job/security and HTTP authorization tests pass; the web client accepts the new job/schedule/destination response types; full validation reports no type or lint errors.
