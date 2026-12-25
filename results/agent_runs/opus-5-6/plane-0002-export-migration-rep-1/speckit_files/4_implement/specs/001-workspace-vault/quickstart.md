# Quickstart: validating Workspace Vault

Shows that the feature works end to end. Request and response details are in [contracts/rest-api.md](./contracts/rest-api.md); settings are in [contracts/operator-configuration.md](./contracts/operator-configuration.md).

## Setup

1. Run `./setup.sh` once, then set these in `apps/api/.env`:

   ```text
   FEATURE_VAULT=1
   VAULT_S3_BUCKET_NAME=vault
   VAULT_MASTER_KEYS=<from vault_generate_keys>
   VAULT_RECOVERY_PUBLIC_KEY=<from vault_generate_keys>
   ```

   Keep the recovery private key out of this file.
2. Start the API with `docker compose -f docker-compose-local.yml up -d`, and the web apps with `pnpm dev`.
3. In the API container, run `python manage.py vault_check`. Every check must pass, including refusal of anonymous reads.
4. Create a workspace with an admin, a member and a guest. `create_dummy_data` can fill it. Add an archived item, a draft, an intake item, a private page and an attachment. Then delete a work item that has comments and files, plus one comment and one file on a live item.

## Automated checks

```bash
docker compose -f docker-compose-test.yml build api-tests
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/unit/vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/contract/app -k vault
docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/unit/bg_tasks/test_url_security.py plane/tests/unit/bg_tasks/test_ssrf_advisories.py
docker compose -f docker-compose-test.yml down -v
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
```

Also run `makemigrations --check`; it must report no changes. The suite runs without migrations, so the audit trigger's test installs the trigger itself.

## Scenarios

### 1. Export and download (Story 1)

Start an export in **Workspace settings → Vault**.

- The status goes from queued to completed without a page reload, and shows no link or storage key.
- **Download** produces a `.plane` file. The link fails after 10 minutes; a new request resumes the transfer.
- The member, the guest and another workspace's admin receive `403`. Requesting the job through another workspace returns `404`. After the admin is demoted, their download is refused.
- Two exports started together give one `202` and one `409`.
- Inspecting the archive in a test shows the archived, draft and intake items, and none of the deleted content.
- Stop the worker during an export. The job is marked failed and a new one can start, within 30 minutes.

### 2. Backups and destinations (Story 2)

Create a second bucket on public S3-compatible storage, and a daily schedule that uses it.

- The run appears in the history as delivered, and the file is in the bucket.
- Destinations at `https://127.0.0.1`, `https://169.254.169.254`, a name resolving to `10.0.0.1`, and an address redirecting to one of them are all refused, for every destination type.
- Break the credentials. After the retries the delivery is marked failed, admins are emailed, and the platform copy is still available.
- Demote the admin who confirmed the destination. Pushes pause until another admin confirms it.

### 3. Clone (Story 3)

Clone the export to a new address.

- The review lists people and roles, and admin roles need separate confirmation.
- The clone has new IDs and working mentions, images and relations. Editing one workspace does not affect the other.
- A used address returns `409`. Setting `DISABLE_WORKSPACE_CREATION=1` makes cloning return `403`.
- Stop the worker while it is writing. No workspace appears, and the copied files are removed by the sweep.

### 4. Migrate (Story 4)

Make a transferable export on one instance and import it into an empty workspace on another, using the secret.

- IDs are preserved, people receive invitations, and nobody gains access before accepting.
- After an invited author accepts, their content and private pages belong to them.
- Changing any byte causes rejection before review.
- Importing on the original instance while the source exists stops with `identifier_conflict` and gives no location.
- Importing the same archive again into the target creates nothing and reports the items as kept.

### 5. Import from an address (Story 5)

Import from a public HTTPS address, then repeat with an internal address, a redirect to one, an oversized file, a slow server and a file that is not an archive. All but the first fail with general messages. The eleventh request in an hour returns `429`.

### 6. Audit, deletion and recovery (Story 6)

- Every action above appears in the audit history, with no link or secret.
- A webhook with the export option receives `export.completed`, with no link or storage key. An existing webhook receives nothing.
- Move an archive's expiry into the past and run the sweep. The object is gone, including from the bucket's version history, and the download returns `410`.
- Request a recovery as one instance admin. The same person cannot approve it. Once another approves, `vault_recover` works once and the workspace's admins are notified.

### 7. Feature switch

Turn `FEATURE_VAULT` off. The settings tab disappears, every endpoint returns `404`, no schedule runs, the sweep still works, and the existing work item export is unchanged.

## Measurements

| Target | How |
|---|---|
| SC-001: 100,000 work items in under 20 minutes | Export a generated workspace with comments, labels and assignees on a production-like worker. Record the time and peak memory |
| SC-009: 1,000 simultaneous trials | Two real database connections per trial; at most one job in flight each time |
| SC-007, SC-008: hostile archives and addresses | The security suites in `plane/tests/unit/vault` |

These are release checks. The default test run does not skip the `slow` marker, so the timing and 1,000-trial checks go in a management command run by hand. A short version of the concurrency check stays in the test suite.

### Results

Run with `manage.py vault_benchmark` on a shared 64-bit Linux machine under heavy unrelated load, with PostgreSQL 15 and MinIO in containers.

| Check | Result |
|---|---|
| SC-001: 100,000 work items with comments, labels and assignees (400,014 records) | Exported in 97 seconds, against a limit of 20 minutes. Peak memory of the process 479 MB, of which 430 MB was already in use after generating the workspace |
| SC-009: 1,000 simultaneous trials | One export started in every trial (7 seconds in total) |
| Hostile archives and addresses | Covered by the automated suites, see "Automated checks" |

One reader is well within the limit, so parallel readers sharing a snapshot were not added.

### Scenarios run on a live stack

Run over HTTP against two separate instances, each with its own migrated database, broker, keys and buckets, production settings, an API and a Celery worker. The first was behind the real `Caddyfile.ce` with the bundled-storage settings. The second used storage links directly.

| Scenario | Result |
|---|---|
| 1. Export and download | Passed, including resuming, simultaneous requests, refusals, and a worker killed during an export |
| 2. Backups and destinations | Passed with a second MinIO bucket over HTTPS: scheduled run, delivery, refused internal addresses, rejected credentials, and pausing after a demotion. Rejected credentials fail at once instead of being retried |
| 3. Clone | Passed, including a worker killed while writing: no workspace appeared. 60,000 work items: reviewed in about 20 seconds once the worker had started, and written in 112 seconds |
| 4. Migrate | Passed between the two instances: kept IDs, pending invitations, a changed byte, a wrong secret, `identifier_conflict`, and a repeated import |
| 5. Import from an address | Passed, including the hourly limit |
| 6. Audit, deletion and recovery | Passed, including a damaged key, two instance admins, and removal from a versioned bucket |
| 7. Feature switch | Passed |

This run showed that cleaning descriptions during an import took minutes, because removed HTML was compared and logged for every record. Imports now skip that comparison.

Covered only by the automated suites: accepting an invitation and claiming content, emails, delivery retries, delivery of webhooks, addresses that resolve or redirect to internal ones, oversized files and slow servers, and `DISABLE_WORKSPACE_CREATION`.

**Not run**, and still to be done by hand:

- The pages in a browser. No browser was available. The web and admin apps build, and pass type checks and lint.
- Google Cloud Storage and Amazon S3. No accounts were available.
- An S3-compatible service other than MinIO.
- AWS KMS against the real service.
- The All-In-One image with Vault configured.
