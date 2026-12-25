# Quickstart: Validating Vault end-to-end

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This is a run-and-verify guide. Interface details are in [contracts/](./contracts/); entities in [data-model.md](./data-model.md). It contains no implementation code.

## Prerequisites

- Repository set up per `AGENTS.md`: `./setup.sh` (generates `apps/api/.env`), `pnpm install`.
- Docker (API, Postgres, Redis, RabbitMQ and MinIO run from `docker-compose-local.yml`; tests from `docker-compose-test.yml`).
- Add to `apps/api/.env`:

| Variable | Value for local validation | Notes |
|---|---|---|
| `FEATURE_VAULT` | `1` | instance switch (also settable in the admin app) |
| `VAULT_KEK` | output of `python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"` | required; Vault reports itself disabled without it |
| `VAULT_DESTINATION_ALLOWED_IPS` | *(empty)* | set to the MinIO container's CIDR only for scenario 6b |
| `VAULT_RECOVERY_PUBLIC_KEYS` | *(empty)* | set only for scenario 12 |

- Start: `docker compose -f docker-compose-local.yml up -d` then `pnpm dev`. Apply migrations as usual for the API container.
- Two users: **Ada** (workspace admin of `acme`) and **Mel** (member of `acme`); a second workspace `other` administered by **Bo**.
- Seed `acme` with projects, work items, comments, pages, attachments, and delete (soft-delete) a few of each, including one project with live children.

## Automated suites

Run inside the test stack (see `apps/api/tests/RUNNING_TESTS.md`):

| Purpose | Command |
|---|---|
| All Vault unit tests (crypto, container, transforms, outbound guard, registry, tasks) | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k vault -m unit` |
| API contract tests (roles, scoping, response allow-lists, concurrency) | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract/app -k vault -m contract` |
| Hostile-archive corpus (SC-006) | `… pytest plane/tests/unit/utils/vault -k hostile_archive` |
| Hostile-address corpus (SC-007) | `… pytest plane/tests/unit/utils/vault -k outbound` |
| Deleted-data exclusion per record type (SC-004) | `… pytest plane/tests/unit/utils/vault -k "registry and deleted"` |
| Restore fidelity: export → clone, export → migrate (SC-003) | `… pytest plane/tests/contract/app -k vault_fidelity` |
| Large-workspace memory/time check (SC-002) | `… pytest -m slow -k vault_export_scale` |
| Repo checks | `pnpm check`; `pnpm --filter=@plane/i18n sync:check`; `cd apps/api && uv run ruff check .` |
| Migration lockfile | `cd apps/api && uv run python manage.py makemigrations --check --dry-run` |

Expected: all pass. The secret-leak scan (SC-008) runs automatically as a fixture over the Vault test modules and fails the run if any log line, audit entry, webhook log, API activity log or e-mail contains a canary secret or signed-URL pattern.

## Manual scenarios

Each lists the action and the expected outcome. Endpoints are relative to `/api/workspaces/<slug>/vault/` ([contracts/rest-api.md](./contracts/rest-api.md)).

### 1. Export and download (US1)

1. As Ada, Settings → Vault → Exports → **Export workspace**.
   - Expect: job appears as *queued* then *running* with progress; later *completed* with a size.
2. Click **Download**.
   - Expect: browser downloads `acme-<date>.vault`. In dev tools, the status response contains no URL or storage location; the download response has `url` and an `expires_at` ≈ 10 minutes ahead.
3. Interrupt the download and resume it (e.g. `curl -C - -o acme.vault "<url>"`) within 10 minutes; after 10 minutes the same URL is refused; **Download** again gives a new one.
4. Inspect the file: it starts with `PLNVAULT` and nothing else is readable (encrypted).

### 2. Nobody but an admin of that workspace (US1, SC-005)

1. As Mel (member): open the Vault settings URL directly and call `GET exports/`, `GET exports/<id>/`, `POST exports/<id>/download/`.
   - Expect: section not shown; every call 403 with no job data.
2. As Bo: `GET /api/workspaces/other/vault/exports/<acme job id>/` and `…/download/`.
   - Expect: 404, same body as for a random UUID.
3. Demote Ada to member; repeat step 1 as Ada.
   - Expect: refused immediately, including for the job she started.

### 3. Exactly one export at a time (SC-009)

1. Fire 50 parallel `POST exports/` as Ada (e.g. `xargs -P 50`).
   - Expect: one 202, forty-nine 409 `export_in_progress`; one job row.
2. Kill the worker container mid-export; restart it. Wait for the job's lease to lapse (shorten `VAULT_JOB_LEASE_SECONDS` locally to keep this quick) and start a new export.
   - Expect: accepted without operator action; the dead job shows *failed* (`timed_out`); no partial archive is listed or downloadable.

### 4. Deleted data stays out (SC-004)

1. Clone the export from scenario 1 into `acme-check` (scenario 8) and search for the items deleted during seeding, and for children of the deleted project.
   - Expect: none present; their attachments are absent.

### 5. Completion webhook and audit (FR-017–FR-019)

1. Add a webhook to `acme` (pointing at a public request-inspection endpoint) with the **Vault** event enabled; run an export.
   - Expect: one delivery whose body matches [contracts/webhook-export-completed.md](./contracts/webhook-export-completed.md) — no link, key or location.
2. Settings → Vault → Audit.
   - Expect: entries for export start/finish and each download-link issue with actor, time, outcome, address; none contains a URL.

### 6. Scheduled backup and destination (US2)

a. As Ada, set a schedule *hourly* with retention 1 day; try *every 30 minutes* via the API.
   - Expect: saved; the 30-minute request is refused with the one-hour minimum.

b. Configure an S3-compatible destination. For local MinIO, first observe that it is **refused** (`address_not_allowed`), then set `VAULT_DESTINATION_ALLOWED_IPS` to the MinIO network CIDR, restart the API/worker, and save again with credentials.
   - Expect: accepted; **Test connection** → `ok`; reloading the page shows the label and "credentials set" but never the credentials; the API read contains no credential field.

c. Force a run (advance `next_run_at` in the Django shell or wait).
   - Expect: a scheduled backup in history, delivered to the bucket; history shows time, outcome, size, delivery outcome.

d. Stop MinIO and force another run.
   - Expect: backup still *completed* in platform storage; delivery shows retries then *failed* with a category (e.g. `could_not_connect`) and no raw error text; after the last retry Ada receives a notification e-mail.

e. Set the backup's expiry into the past (Django shell) and run the expiry task.
   - Expect: object removed from platform storage; job shows *expired*.

### 7. Outbound safeguard (SC-007)

For each destination type and for import-from-link, try: `http://…`, `https://127.0.0.1/`, `https://10.0.0.5/`, `https://169.254.169.254/`, `https://[::1]/`, `https://[::ffff:10.0.0.5]/`, `https://2130706433/`, `https://user:pass@example.com/`, `https://example.com:8443/`, a public host that redirects to an internal address, and a hostname whose DNS answer alternates between a public and a private address.
   - Expect: every one refused or failed with `address_not_allowed` (or `could_not_connect` for the redirect/rebinding cases at delivery time); packet capture on the worker shows no connection to a non-public address; no response content is shown.

### 8. Clone (US3)

1. As Ada, Vault → Imports → **Clone workspace**: upload the archive from scenario 1, name `Acme Check`, slug `acme-check`, invitations *Review*.
   - Expect: job runs *receiving → validating → applying → completed*; workspace `acme-check` exists with Ada as its only member and admin.
2. Compare content with `acme`: counts per type equal the summary; identifiers differ; attachments open; `acme` is unchanged.
3. Open the import's **Invitations** list.
   - Expect: Mel and others listed as *prepared*; none has access; no invitation e-mail has been sent. Confirm Mel → Mel receives a normal invitation; after accepting, items Mel authored show Mel as author (before that: "former member" label).
4. Repeat the clone with slug `other` (Bo's workspace), as Ada.
   - Expect: 409 `name_unavailable`; `other` unchanged.
5. Set `DISABLE_WORKSPACE_CREATION=1` and retry a clone.
   - Expect: 403 `workspace_creation_not_allowed`.

### 9. Migrate, same instance (US4)

1. Create an empty workspace `acme-m` (Ada admin). Import the scenario-1 archive in **Migrate** mode.
   - Expect: rejected with `identifier_conflict` and a count only (the identifiers still exist in `acme`); nothing written to `acme-m`; nothing changed in `acme`.
2. As Mel, attempt `POST /api/workspaces/acme-m/vault/imports/`.
   - Expect: 403, and no upload was read.

### 10. Cross-instance migrate with passphrase and link (US4)

Needs a second local instance (a second compose project with its own database, bucket and `VAULT_KEK`).

1. On instance A: export with a transfer passphrase (weak passphrase is refused first).
2. Host the file at a public HTTPS URL. On instance B, as admin of an empty workspace: **Migrate → From link**.
   - Expect: job *receiving*, then *awaiting unlock*.
3. Enter a wrong passphrase twice, then the right one.
   - Expect: `cannot_open` twice (generic), then validation and completion; identifiers preserved; fidelity suite comparisons hold; five wrong attempts on another job fail that job.
4. Start the same migrate again.
   - Expect: `identifier_conflict`.

### 11. Hostile archives by hand (SC-006)

Use the test helper that builds corpus archives (documented in the test module) to produce: one flipped byte; a manifest with an extra `instructions` entry using `{"op": "exec"}`; a `template` with `{0.__class__}`; a `rename_field` onto `workspace`; an attachment index naming another workspace's storage path; a member with role `99`; a record with `deleted_at` set. Import each.
   - Expect: rejected before any write with the matching category (`cannot_open`, `invalid_instructions`, `unsafe_structure`, `invalid_records`), except the last two: role capped (reported) and deleted record skipped (counted). No workspace is created by a failed clone.

### 12. Recovery (US5)

1. Generate two recovery key pairs with the offline tool (`apps/api/tools/vault_recovery`), set `VAULT_RECOVERY_PUBLIC_KEYS`, restart, run an export.
2. As instance admin 1 file a recovery request with a reason; try to approve as the same admin.
   - Expect: refused.
3. Approve as instance admin 2.
   - Expect: Ada is e-mailed; audit shows `recovery.requested` and `recovery.approved`.
4. Download the bundle; run the offline tool with custodian key B then A; upload the result.
   - Expect: request *completed*; audit `recovery.used` with who and why; Ada notified again. Confirm the API/worker containers have no recovery private key in env, files or database.
5. In `acme`, turn recovery off (acknowledging the consequence); export again.
   - Expect: no recovery wrap exists for the new archive; a recovery request for it cannot be fulfilled.

### 13. Feature off (FR-004)

1. Set `FEATURE_VAULT=0`, restart.
   - Expect: every Vault endpoint → 404; the settings section is hidden; no scheduled backup is dispatched; the schedule row still exists; archives still expire on time.

## Done when

- All automated suites above pass in the test stack.
- Scenarios 1–13 behave as described.
- `pnpm check` passes and the migration lockfile matches.
