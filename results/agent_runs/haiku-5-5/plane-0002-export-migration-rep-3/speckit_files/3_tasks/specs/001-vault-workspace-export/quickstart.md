# Quickstart: Vault Validation Guide

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to run Vault end to end and check each user story. It covers setup, the commands to run, and the expected outcomes. It does not repeat the API shapes or implementation details; see the contracts for those.

## Prerequisites

- Docker and Docker Compose
- `uv` at the version in `apps/api/pyproject.toml` (`required-version`)
- Node and pnpm for the web app (`pnpm install` at the repo root)
- A local `.env` from `./setup.sh` (one time)

## Environment for Vault

Set these in `apps/api/.env` for local runs and in the test stack:

| Variable | Purpose | Test value |
|---|---|---|
| `VAULT_ENABLED` | Feature flag (R-06) | `1` |
| `VAULT_MASTER_KEY` | Wraps workspace KEKs and destination credentials (R-02) | Random 32-byte base64 |
| `VAULT_RECOVERY_KEY` | Platform recovery key (R-02) | Random 32-byte base64 |
| `VAULT_EGRESS_ALLOWLIST` | Operator-only exception for on-prem hosts (R-07) | Empty, or a test CIDR |

Generate keys with `python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"`.

Vault is disabled when `VAULT_ENABLED` is unset. In that state every Vault endpoint returns 404 and the scheduled tasks do nothing (FR-041).

## Setup

```bash
./setup.sh                                   # one time: generates apps/api/.env
cd apps/api && uv sync && cd -               # local Python env (optional when using Docker only)
cd apps/api && uv run python manage.py makemigrations db -n vault_initial && cd -   # after models exist
```

The `makemigrations` step rewrites `apps/api/migrations_lockfile.txt`. Commit it with the migration (AGENTS.md).

## Run the Vault test suites

Full API suite (Docker, isolated stack):

```bash
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
```

Only Vault tests, unit tier:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k vault
```

Contract tests (authorization matrix, download refusal, flag off):

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k vault
```

Teardown:

```bash
docker compose -f docker-compose-test.yml down -v
```

## Validation scenarios

Each scenario maps to a user story. "Expected" is the observable outcome the test suite and manual run must show.

### S1: Export and secure download (User Story 1)

1. As a workspace admin, start a manual export: `POST /api/workspaces/{slug}/vault/exports/`.
   - Expected: `202`, status `running`, and the request returns before the export finishes.
2. Start a second manual export while the first runs.
   - Expected: `409 export_already_running` (FR-003, US1 scenario 5).
3. Wait for completion; read status.
   - Expected: `completed`; the response contains no download link and no storage key (FR-007).
4. Mint a link as the admin: `POST .../exports/{id}/download-links/`.
   - Expected: `200` with a URL that expires in 10 minutes. Decrypt the archive with the workspace key; confirm all live issues, pages, comments, members, roles and attachments are present and no soft-deleted record appears (SC-003).
5. Mint a link as an ordinary member, then as a guest, then anonymously.
   - Expected: `403`, `403`, `401`. Neither body reveals the job's size or status (SC-002).
6. Check the activity log.
   - Expected: one `download_attempt` entry per attempt, including refusals, with no link in `detail` (FR-008).
7. Check the webhook.
   - Expected: an `export.completed` delivery with the payload in `contracts/webhook-events.md` and no link, key or credential (FR-009).
8. Interrupt a download, then mint a new link for the same completed job.
   - Expected: `200`, with no re-run of the export (US1 scenario 7).

### S2: Scheduled backups and destinations (User Story 2)

1. Create an HTTPS destination pointing at a private address (for example `https://10.0.0.5/`).
   - Expected: `400 egress_blocked`, with no connection attempt (US2 scenario 4, SC-005).
2. Create a destination with a public test endpoint and a credential.
   - Expected: `201`; the response shows `credential_set: true` and no credential (US2 scenario 5, FR-018).
3. Set a schedule `0 2 * * *`, retention 30, that destination.
   - Expected: `200`; the `django_celery_beat` `PeriodicTask` exists with the matching crontab (R-04).
4. Trigger the scheduled task manually with a second run already active.
   - Expected: the second run is `skipped` and logged (FR-021, edge case).
5. Simulate a delivery failure.
   - Expected: up to 3 attempts at 0, 30 and 90 minutes; the admin is notified on the third failure; the run shows `failed` with a reason and no credential (FR-020).
6. Run retention on an archive older than its retention period.
   - Expected: the object is removed from Vault storage and from a destination Vault may modify (FR-022).

### S3: Clone a template (User Story 3)

1. Start a clone import with the one-time workspace key and a new workspace name.
   - Expected: `202`; the new workspace has the requester as admin.
2. Wait for completion and compare the source and the clone.
   - Expected: equal live content with new identifiers; members with matching roles where accounts exist; invitations for the rest (US3 scenarios 1–3).
3. Import an archive that contains custom roles before the Grants dependency lands.
   - Expected: `400 custom_roles_unsupported` before any write (R-12).
4. Alter one byte of the archive file and import it.
   - Expected: `400 decryption_failed` or `hash_mismatch` before any write (SC-004).
5. Force a failure in the promote step (test hook).
   - Expected: no partial content is visible; the job is `failed` with a reason; staged attachments are deleted (FR-028).

### S4: Migrate and restore from URL (User Story 4)

1. Migrate an archive into an empty target where the requester is admin.
   - Expected: records keep their original identifiers (US4 scenario 1).
2. Migrate an archive with `remap_enum` for `state`.
   - Expected: mapped records carry the new value; unmapped records are unchanged (US4 scenario 2).
3. Use an archive with an unsupported directive, or a `set_order` expression with a call such as `__import__('os')`.
   - Expected: refused in validation before any write (FR-034, FR-035, US4 scenario 3).
4. Migrate into a target where the requester is not an admin.
   - Expected: `403` (US4 scenario 4).
5. Migrate into a target that already has the same identifiers.
   - Expected: refused before writes with the conflict count (FR-025).
6. Restore from `http://...`, `https://127.0.0.1/...`, and a redirect from a public host to a private address.
   - Expected: each refused before any content is fetched or connected (US4 scenario 5, FR-027, SC-005).
7. Restore from a valid public HTTPS URL.
   - Expected: the same integrity and decryption checks as an upload (US4 scenario 6); the 11th start in an hour returns `429`.

### S5: Safety and rollout checks

- Flag off (`VAULT_ENABLED` unset): every endpoint returns 404; beat tasks do nothing (FR-041).
- Recovery key use: decrypt with the recovery key; expect a `recovery_key_used` activity entry visible to admins (FR-014, edge case).
- Workspace archived while an export runs: the job is `cancelled`, no archive is published, and the requester is notified (edge case).
- Two simultaneous manual exports: exactly one succeeds (FR-039).
- Crashed export: after the lease expires the sweeper marks it `failed` and a new export is accepted (FR-039).

## Web check

Open `Settings → Workspace → Vault` (route under `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/vault/`) with `VAULT_ENABLED` on:
- Start an export, watch status, and download as an admin.
- Confirm a member does not see the Vault download action.
- Confirm the destination form never redisplays a saved credential.
- Confirm the backup status list shows outcome, time and size.

Run the web checks with the existing per-package commands (`pnpm check` for the workspace, or `pnpm turbo run check --filter=web`).

## Done when

- All scenarios S1–S5 pass in the test stack.
- `pnpm check` and the API `ruff` checks pass.
- The Vault migration and `migrations_lockfile.txt` are committed together.
- Every new `.py`, `.ts` and `.tsx` file carries the COPYRIGHT.txt header (`COPYRIGHT_CHECK.md`).
