# Scheduled Backups Validation Guide

Run these checks after implementing the [plan](plan.md). Use a disposable Outline database, Redis instance, workspace and customer test bucket. Run the web, worker and cron services together. For hosted configuration checks, use test workspaces with configurable beta grants and plan entitlements.

## Local setup

1. Install the Node and Yarn versions declared in the repository. Start PostgreSQL and Redis with `docker compose up -d postgres redis` or configure equivalent local services. Configure Outline using `.env.sample` and `.env.development`; keep the database and Redis URLs isolated from production.
2. Run `yarn install`, `yarn db:migrate` and `yarn dev:watch`. Open the configured Outline URL and create an admin, two overlapping collection managers, a viewer and a guest.
3. Provision a disposable MinIO bucket and a scoped key pair. For a private or HTTP endpoint, configure the planned operator allowlist and approved endpoint scope. Create a destination in Backup settings. Check that all four operations succeed. Remove one permission at a time and verify per-step outcomes, safe diagnostics and timeout handling. Verify that existing keys are retained when edit fields are blank.
4. Run focused suites after implementation with `yarn test server/routes/api/backupSchedules server/queues/tasks/Backup server/routes/api/backupRestores`, then run `yarn tsc --noEmit` and `yarn lint`. Use a fake clock and synchronous queue draining in schedule tests.

## Acceptance scenarios

| Scenario | Exercise and expected outcome |
|---|---|
| Recurring backup and retention | Schedule daily at 02:00 with retention one and attachments on. Dispatch two consecutive due instants. The ZIP contains v2 payloads and a valid pair. Only the newest owned archive remains in the exact folder. Place unrelated objects in that folder and a similarly named one and verify both survive. Redirect with authorized credentials and verify former folder objects survive. |
| Run coordination | Race duplicate manual requests and concurrent dispatchers, then simulate commit before enqueue, worker restart after upload and retry during cleanup. Verify one live run and one object per successful occurrence. Pause over a due time and verify a skip. Run manually during pause. Test DST with America/New_York at 02:30 on spring-forward day and 01:30 on fall-back day. Verify next-valid execution and first-occurrence-only behavior. |
| Scope and delegation | Use two managers with overlapping permissions to edit timing, add a managed collection, and attempt an unauthorized redirect. Verify hidden scope is preserved. Remove the creator and add a page before dispatch; the successful archive includes it. Verify private/personal workspace scope, failure for empty explicit scope, and last-backup timestamp access for viewers and guests. |
| Identity-preserving restore | Archive a nested collection with links, attachments and pinned/starred pages. Edit, move, trash and permanently remove different pages, and add a newer unrelated page. Restore in place and verify original URLs, preserved references, attachment resolution, restored hierarchy, prior content in revisions, current collaborator/search updates and the newer page. Repeat without attachment files and confirm missing items are reported. |
| Verification and access | Upload a legacy export, confirm provenance and restore as new with new IDs and progress. Modify a signed payload, insert an extra payload, delete either manifest member, and remove both from a known scheduled archive. Both restore modes must leave content unchanged and report the tampering error. Try conflicting UUIDs and attachment IDs across workspaces, unauthorized moved pages, revoked worker-time access and oversized ZIPs. Check that content and prior backups survive each failure. |
| Operations and entitlement | Force three consecutive failures, including retrying one attempt. Verify one notification per eligible recipient and channel, no extra notification on the fourth failure, and a new alert after a successful reset. Verify history expiration preserves catalog permissions and retention. Compare UI and automation access, check audit records and metrics, and exercise disablement, beta grants and GA plan gates. |
| Performance | With representative archives under 5 GB, capture elapsed time and success counts across repeated automatic runs. Compare with the 95% and three-minute targets. Exercise the configured cap with a smaller test limit and inspect scratch disk, process memory and multipart cleanup. |

## Local implementation validation

The focused acceptance suites use disposable PostgreSQL and Redis services. Set
`BACKUP_TEST_MINIO_ENDPOINT` to opt into the live MinIO suite with the fixture
credentials from `server/queues/tasks/BackupMinio.test.ts`.

- The MinIO fixture backed up a collection with a 9 MiB attachment in two
  scheduled occurrences. Both completed, including one that reconciled an
  upload on retry. The measured median was 0.88 seconds. This fixture exercises
  multipart upload and retention. SC-002 still requires representative
  production workloads.
- The restore fixtures verified original URL IDs for edited, moved, trashed,
  and missing pages. A newer page retained its content. A live restore
  recovered attachment bytes with a remapped link. Changed payloads, extra
  payloads, missing signatures, and changed catalog objects failed verification.
- SC-001, SC-003, and SC-004 require the specified observation windows after
  general availability. Local implementation testing has no post-GA cohort or
  support history to measure.
