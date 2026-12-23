# Workspace Vault Validation Guide

This guide is for implementation validation once the feature is available. It covers the expected API and UI flow; schemas are in [contracts/vault-api.yaml](contracts/vault-api.yaml), and archive/job fields are in [data-model.md](data-model.md).

## Prerequisites

- Plane web/API development environment configured (`./setup.sh` once, then the repository's normal dev stack).
- Docker Compose v2 and the API test stack dependencies (PostgreSQL, Valkey/Redis, RabbitMQ, and MinIO).
- Two test accounts: a workspace administrator and an active workspace member; one non-member account; a second workspace for target authorization checks.
- A test workspace with live and soft-deleted records, several linked assets, multiple built-in member grants, and representative projects/issues/pages.
- For provider checks, test S3/GCS-compatible credentials or a controlled HTTPS endpoint with a public address. Use test-only credentials.

## Run focused API and frontend validation

From the repository root:

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k vault -vv
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract -k vault -vv
pnpm --filter=web test
pnpm --filter=web check:types
pnpm --filter=web check:lint
```

Expected result: the focused unit and contract tests pass, the API test stack reports no Vault migration/model errors, and web unit/type/lint checks pass. For the full backend suite, follow [`apps/api/tests/RUNNING_TESTS.md`](../../apps/api/tests/RUNNING_TESTS.md).

## Validate export, authorization, download, and resume

1. As the workspace admin, request an export using `POST /api/workspaces/{slug}/vault/exports`; poll `GET /api/workspaces/{slug}/vault/jobs` until the job is `completed`.
2. Confirm job status contains counts and safe progress only, with no signed URL, credentials, or archive contents. Check that records with `deleted_at` set and their deleted assets are absent from the manifest.
3. As an active non-admin member, read job status and call `POST /api/workspaces/{slug}/vault/jobs/{jobId}/download`. Confirm status is readable and the returned `expires_at` is no more than 600 seconds ahead. Download the archive, interrupt a range-capable client, resume with a byte-range request before expiry, and verify that both responses contain byte-identical ranges from the same object.
4. As an unauthenticated caller and as a user from another workspace, request status and a download link. Confirm requests are denied and return no archive identifier that is sufficient to fetch the object.
5. While an admin export is queued/running, request another manual export. Confirm it returns the already-running conflict and does not create another job. Trigger a scheduled backup concurrently and confirm it remains eligible.

Expected result: only active workspace members see job metadata or receive a short-lived download URL; only admins create exports; audit rows record each link issuance; the archive is encrypted, complete, resumable, and excludes soft-deleted data.

## Validate recurring backups and destinations

1. As admin, create a daily schedule in a non-UTC timezone with 30-day retention and an S3-compatible destination. Confirm secret values are write-only and not returned by destination reads, job status, errors, or audit payloads.
2. Advance the test clock or dispatcher schedule so the job becomes due. Confirm one backup job is enqueued, completes delivery, and records the destination outcome.
3. Repeat with GCS and an HTTPS test destination. For HTTPS, try a public endpoint and then invalid scheme, loopback/private/link-local DNS, mixed public/private DNS results, redirect-to-private, and DNS-rebinding test fixtures.
4. Age a successful archive beyond its retention deadline. Confirm new link issuance is denied and cleanup deletes the object after any active download/restore lease expires.
5. Make the destination unavailable during an upload and verify the job ends `failed` without reporting successful delivery. Verify previously configured credentials are not included in the failure detail.

Expected result: schedules dispatch once in the selected workspace timezone; S3, S3-compatible, GCS, and safe HTTPS delivery work; unsafe HTTPS destinations are blocked before contact; destination failure is visible and sanitized; retained archives are removed when safe.

## Validate restore, clone, and transformations

1. Upload a valid export to an existing target workspace as its admin using `POST /api/vault/imports` with `mode=restore` and `target_workspace_slug`. Confirm the job completes, source record identifiers are preserved, records are live, referenced assets are restored, matching members receive their archived grants, and unmatched users become invitations.
2. Start a `mode=clone` import as an authenticated user allowed to create a workspace, omitting `target_workspace_slug`. Poll `GET /api/vault/jobs/{jobId}` as the initiator. Confirm the new workspace is created only after preflight, the operator becomes its admin, and imported record identifiers are remapped while relationships remain valid.
3. Start a remote restore from a public HTTPS test archive using `POST /api/vault/imports`, `mode=remote_restore`, and an admin-owned `target_workspace_slug`. Confirm the remote job uses the same integrity and transform validation as the uploaded archive flow.
4. Try an altered/truncated archive, unsupported schema version, mismatched manifest digest, path traversal, unknown transform, invalid helper, out-of-bounds helper, unsupported role/grant, and an existing-target identifier collision. Confirm the job fails with an actionable safe report and target record counts are unchanged.
5. Exercise each supported transformation (`enum_map`, `rename_field`, `sort_array`, bounded string substitution, table lookup) and verify transformations run in declaration order. Confirm arbitrary expressions/code are rejected.

Expected result: valid archives restore deterministically under the selected identifier policy; malformed archives, unsafe remote URLs, and unsupported transformations fail before target record changes; failed staged object writes are cleaned up.
