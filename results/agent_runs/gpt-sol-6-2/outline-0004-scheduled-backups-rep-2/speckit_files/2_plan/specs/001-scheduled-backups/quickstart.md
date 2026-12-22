# Scheduled Backups validation quickstart

Run these checks after implementation in a disposable Outline workspace.

## Setup

Use a Node version from `package.json`, Yarn, PostgreSQL, Redis, a development Outline environment and a reachable S3-compatible test bucket with customer credentials. Configure a local mail capture service for notification checks. Use the normal environment configuration for Outline's own uploads separately from the backup destination. Enable the workspace feature and manager delegation, and set an explicit IANA time zone. Start all services, including cron and worker.

```sh
yarn install
yarn db:migrate
yarn dev:watch
```

Create admin, manager, viewer and guest accounts. Give the manager Manage permission on one shared collection, leave a second private collection under admin control and create a personal collection. Add nested pages, mentions, links, surviving bookmarks and pins, and a file attachment. Use [interface contracts](contracts/interfaces.md) for authenticated RPC equivalents.

## End-to-end checks

1. Add an S3-compatible destination and run a connection check before and after saving. Verify all four probe outcomes, no leftover object, masked key and write-only secret. Repeat with a restricted test identity, and check that the failing operation and redacted provider details are visible. Confirm that a blank secret edit preserves the connection and credential drift changes only when credentials change.
2. Schedule the next available workspace-local minute with attachments enabled and retention two. Add a page after setup. Confirm one new ZIP with hierarchy and attachment, a signed envelope, archive bytes, duration, and updated Overview time. Run three successful backups and confirm the two newest remain. A different schedule's objects and unrelated bucket contents remain available. Attempt concurrent starts and confirm a single active run.
3. As manager, edit timing and add a managed collection while preserving the private scope. Verify private removal and redirects fail even through destination edits. Confirm archive discovery follows full source access and viewer/guest Overview shows only the backup time. Remove the creator and confirm the workspace schedule still runs. Pause across a due slot and verify a skipped entry. Disable and re-enable across another slot and verify no catch-up.
4. Restore a verified copy after modifying one page, trashing another and adding an unarchived page. Verify preserved UUIDs and URLs, prior content in revision history, newer content remaining, references and attachments resolving, progress counts and final collection link. Keep another browser open on a restored page and verify its collaborative content and updated search results.
5. Upload a signed copy with one modified payload, a missing signature or an oversized entry. Verify errors and no page, revision or hierarchy writes. Restore a supported unsigned export as new using an authorized account and verify the legacy label and new identities. Check that an unauthorized source, conflicting URL ID or inaccessible moved page stops in-place restore before mutations.
6. Deny uploads for three consecutive attempted runs. Verify earlier archives, one notification per eligible recipient at the threshold and safe diagnostics, then recover the bucket and verify success resets the streak. Confirm audit events and operational metrics. Verify history expiry leaves the inventory required for browsing and retention.

## Focused automated checks

Provision the test PostgreSQL and Redis services, migrate the test database, then run the existing compatibility tests and the collocated scheduled-backup and restore tests added by implementation.

```sh
yarn db:migrate --env test
yarn test server/queues/tasks/ExportJSONTask.test.ts server/queues/tasks/JSONAPIImportTask.test.ts server/utils/ZipHelper.test.ts
yarn tsc
yarn lint
```

Use controlled clocks for DST gaps, overlaps and minute dispatch, independent transactions for claim races, a low test archive cap for bounded-read failures and fault injection for queue outages and ambiguous multipart completion. Expected state transitions are in the [data model](data-model.md).
