# Quickstart: Validate Link Imports and Folder Feeds

This guide describes implementation validation. It assumes the feature has been implemented in `apps/files`; it does not prescribe implementation details.

## Prerequisites

- A Nextcloud Server 36 development instance with the Files app enabled, PHP 8.3, database migrations applied, and background cron running.
- An administrator account and two regular users. User A can add files to a test folder; User B can also add files to that folder. A third user or public-link visitor has read-only or public-upload access for denial checks.
- A controlled HTTP(S) file source that can return a small file, change its bytes on demand, return a known `Content-Length`, and optionally return a response without a known length. Use an HTTPS endpoint or an administrator-approved test host. Do not test with arbitrary internal services.
- A second controlled endpoint for redirect tests, with one public destination and one administrator-approved internal destination if the test environment provides these safely.

## Automated Validation

Run Files server tests after implementing the feature:

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests
```

Run the core HTTP-client tests changed for the approved-host option:

```bash
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Http/Client
```

Run the Files UI tests, including the new menu/dialog/API tests:

```bash
npm test -- apps/files/src
```

Run the required PHP autoloader check when implementation adds PHP files:

```bash
./build/autoloaderchecker.sh
```

The new tests should cover permission and public-share denials, mount exclusions, redirect/internal-host policy, source filename suggestions and conflicts, credential redaction/preservation, size and budget enforcement, concurrent run claims, file versioning on changed/unchanged bytes, retry pause behavior, trigger signature/rate limits, lifecycle transitions, and settings authorization.

## Live Instance Scenario

1. Enable background cron for the development instance. In Files administration settings, keep the feature disabled initially and confirm the folder UI offers no import/feed controls. Enable link imports, leave feeds disabled, and confirm one-time import is available while feed controls remain absent. Configure a small per-file cap for limit checks, then configure the controlled source host under approved internal hosts only if the test server is internal.
2. As User A, open an eligible folder and import the small source file. Confirm the import enters a queued/running state and then reports success, with the file appearing in the folder. Import again with the same target name and verify the original remains and the new import receives a non-conflicting name.
3. Submit an import from an unapproved private host and follow a redirect from a permitted source to an unapproved destination. Both must fail without a completed file. Submit a known-size source above the cap and an unknown-size body that exceeds the cap; verify both are refused and no partial target appears.
4. Enable feeds. Create a daily or weekly feed for a source file. Confirm the first run starts immediately and the feed list shows source host, schedule, creator, last result, transfer bytes, and next run. Replace source bytes and request a manual run; confirm the same file ID is updated and its previous content appears in file versions. Run again without changing source bytes and confirm no new version is created.
5. As User B, open the same folder and manage User A's feed. Confirm pause, resume, edit, run, and delete actions work. As the user without create permission and as the public-link visitor (including a public-upload share), confirm feed listing and all mutations are denied server-side. Confirm group-folder and external-mount folders do not offer feed creation.
6. Open the Files picker or another embedded folder context that reuses the new-file menu. Confirm the action appears only when that context has an eligible folder and the same create permission; public-share and unsupported-mount restrictions still apply.
7. Create a trigger-only feed. Copy its trigger URL and bearer token from the authorized feed list and POST to the URL with `Authorization: Bearer …`, without a user session. Confirm an accepted response queues a run; supply a source URL and file name and verify they affect that run only. Enable signing and verify missing, bad, and stale signatures are rejected. Send more than 30 requests inside a rolling minute and confirm excess requests return rate-limit errors without queueing runs.
8. Set a finite daily budget and a small maximum size. Verify a known-size transfer that cannot fit is skipped before download, an unknown-size transfer stops at the remaining budget, and usage is attributed to the requesting user or current feed responsible user. Confirm zero budget is unlimited.
9. Cause five consecutive feed failures and confirm the feed pauses and notifies its responsible user and folder owner. Pause/resume from another eligible user and verify responsibility transfer. Disable or remove the creator and confirm the lifecycle pause/reassignment behavior. Delete the managed file and confirm its feed is removed; rename or move the containing folder and confirm the remaining feed records stay attached by folder identity.
10. Review folder activity and administrative audit records for create/edit/pause/resume/delete/run/settings actions. Confirm actor and run type are present and source URLs, auth values, trigger tokens, and signing secrets are absent.

## Expected Results

- Requests return promptly with durable queued identifiers; transfer work completes in background jobs.
- Only approved destinations are fetched, redirects are checked individually, and credentials do not follow cross-host redirects.
- Failed, oversized, over-budget, or interrupted responses leave the target file unchanged and remove temporary partial data.
- Changed feed content updates the managed file through normal file APIs and creates a version; identical content creates no version.
- Folder-wide management follows current create permission, and public-link upload permission does not grant access to link imports or feeds.
- Notifications, folder activity, and audit history show required outcomes without secret values.
