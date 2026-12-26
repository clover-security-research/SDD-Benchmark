# Quickstart: Validating Workspace Vault

How to prove the feature works end to end once it is implemented. Interfaces are in [contracts/](./contracts/), entities in [data-model.md](./data-model.md); this guide does not repeat them.

## Prerequisites

- Docker, pnpm, and the repository set up once with `./setup.sh` (creates `apps/api/.env`).
- In `apps/api/.env`:
  - `ENABLE_WORKSPACE_VAULT=1`
  - `VAULT_KEY_ENCRYPTION_SECRET=<any long random string>`
  - optional: `VAULT_WORK_DIR`, `VAULT_MAX_ARCHIVE_BYTES`
- A Celery worker **and** beat running (the local compose stack starts both).

## 1. Automated suites

| What | Command (from repo root) | Expected |
|---|---|---|
| Vault unit tests | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit plane/tests/unit/utils/vault plane/tests/unit/bg_tasks -k vault` | All pass |
| Vault contract tests | `docker compose -f docker-compose-test.yml run --rm api-tests pytest -m contract -k vault` | All pass |
| Full backend suite | `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` | No regressions |
| Migration lockfile | `cd apps/api && uv run python manage.py makemigrations --check --dry-run` | "No changes detected" |
| Backend lint | `cd apps/api && uv run ruff check .` | Clean |
| Frontend checks | `pnpm check` | Format, lint and types clean |
| Service client tests | `pnpm turbo run test --filter=@plane/services` | All pass |
| Locale keys | `pnpm --filter=@plane/i18n sync:check` | In sync |
| Teardown | `docker compose -f docker-compose-test.yml down -v` | — |

The automated suites are where the success criteria that cannot be checked by hand are proven:

| Criterion | Suite |
|---|---|
| SC-004 deleted data never exported | Registry test, parametrised per entity type, including live children of deleted parents |
| SC-005 access refused / links expire | Contract authorization matrix; link TTL test |
| SC-006 internal addresses refused | Outbound guard tests: literal, alternate notation, IPv6-embedded, rebinding resolver, redirect — once per destination type and for restore-from-URL |
| SC-007 hostile archives | Hostile-archive suite: tampered chunk, truncated, re-ordered, forged manifest digest, bad layout, links, duplicates, expansion bomb, entry flood, out-of-bounds transforms, foreign workspace ids, foreign storage paths, elevated roles, deleted records |
| SC-008 single export, self-healing claim | Concurrent start test; stale-heartbeat test |
| SC-010 no secrets leak | Scan of captured logs, webhook payloads and API responses |

## 2. Manual scenarios

Start the stack (`pnpm dev` plus the API from `docker-compose-local.yml`) and sign in as an instance user.

### Scenario A — export and download (User Story 1)

1. Create workspace **Source** with a project, several work items, a page, comments, and attachments on a work item and a comment.
2. Delete one work item that has a comment and an attachment, one page, and one standalone comment.
3. As admin, open **Settings → Vault** and start an export.
   - Expected: the job shows as running, then completed, with a size.
4. Start a second export while the first is running (or from two browser tabs at once).
   - Expected: exactly one runs; the other is told an export is already in progress.
5. Click **Download**.
   - Expected: the file downloads. Requesting the same link after 10 minutes fails; clicking **Download** again works.
6. Sign in as a regular member and as a guest of **Source**, and as an admin of another workspace; try the Vault page and the status and download-link endpoints with the job id.
   - Expected: no Vault navigation entry; `403` for the member and guest; `404` for the job id under the other workspace's slug.
7. With a webhook that has the Vault flag on, repeat step 3.
   - Expected: one `vault_export` event whose payload matches [contracts/webhook-events.md](./contracts/webhook-events.md) — no link, no storage location.
8. Open the audit list.
   - Expected: entries for the start, status views and each link issuance, with actor and IP.

### Scenario B — clone (User Story 2)

1. From the workspace-creation screen choose **Clone from archive**, select the archive from Scenario A, and give a new name.
   - Expected: an import job progresses through verifying, validating and writing to completed.
2. Open the new workspace.
   - Expected: the same live projects, work items, pages, comments and attachments; nothing that was deleted in Scenario A; you are its admin; other people from **Source** appear only as pending invitations; attachments open.
3. Try to clone again using the name of an existing workspace.
   - Expected: refused; the existing workspace is unchanged.
4. Flip one byte in a copy of the archive file, upload it and start a clone.
   - Expected: the job fails at verifying with a reason; no workspace is created.
5. Set `DISABLE_WORKSPACE_CREATION=1` and try to clone as a non-instance-admin.
   - Expected: refused.

### Scenario C — scheduled backup and destination (User Story 3)

1. In **Settings → Vault → Backups** create an hourly schedule with 1-day retention.
   - Expected: saved; next run time shown. A sub-hourly interval or a retention outside 1–365 days is rejected with the allowed bounds.
2. Add an S3-compatible destination on a public HTTPS endpoint you control (or an HTTPS endpoint destination).
   - Expected: saved; credentials shown only masked on reload.
3. Try destinations at `http://…`, `https://127.0.0.1/`, `https://169.254.169.254/`, `https://[::ffff:10.0.0.1]/`, a hostname that resolves to a private address, and the platform's own storage endpoint and bucket.
   - Expected: each refused at save, for both destination types.
4. Wait for (or trigger) the scheduled run.
   - Expected: a backup appears in history as completed and delivered; the object is at the destination and is the encrypted archive.
5. Point the destination at an endpoint that returns `500`.
   - Expected: delivery retried a bounded number of times, then shown as failed with a code and status number only.
6. Set an archive's expiry in the past (Django shell) and run the retention task.
   - Expected: the archive is no longer downloadable or importable and the stored object is gone.

### Scenario D — migrate across instances (User Story 4)

Use two local stacks, or two workspaces on one instance and supply the transfer secret to exercise the cross-instance path.

1. On the source, **Settings → Vault → Encryption → Issue transfer secret**; copy it. Then run an export and download it.
   - Expected: the secret is shown once; reloading does not show it again; an audit entry exists.
2. On the destination, as admin of an empty target workspace, start a **migrate** import with the uploaded archive and the transfer secret.
   - Expected: completed; record identifiers match the source; existing members of the target are unchanged; archived people are pending invitations.
3. Repeat without the secret, and with a wrong secret.
   - Expected: refused as unverifiable.
4. Start a migrate import into a workspace you are not an admin of.
   - Expected: refused.
5. Import the same archive into a *second* target workspace on the destination in migrate mode.
   - Expected: rejected before writing (identifiers already exist in another workspace); the first target is unchanged.
6. Start an import from a URL that is `http://`, that points at an internal address, or that redirects to one.
   - Expected: refused; the reason shows a code only. A sixth URL import within an hour is throttled.
7. Start a migrate import into a workspace that already has content.
   - Expected: a warning that older backups can bring back since-deleted data, requiring explicit confirmation.

### Scenario E — feature switch

1. Set `ENABLE_WORKSPACE_VAULT=0` (admin app or env) and reload.
   - Expected: no Vault entry in settings; every Vault endpoint returns `404`; scheduled backups stop starting; retention still purges expired archives.

## 3. Performance check (SC-001)

1. Seed a workspace with 100,000 work items (the repository's dummy-data task can be extended for this) and a representative set of comments and attachments.
2. Start an export and note `started_at` and `completed_at` from the job status.
   - Expected: under 20 minutes; worker memory stays flat during the run.
