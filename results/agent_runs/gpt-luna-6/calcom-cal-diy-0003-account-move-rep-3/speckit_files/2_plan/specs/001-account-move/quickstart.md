# Account Move Validation Guide

This guide describes end-to-end validation scenarios for the implementation. Run in a disposable Cal.diy environment with PostgreSQL, configured S3-compatible object storage, Trigger.dev workers, email capture, and the `account-move` flag enabled. Do not use production accounts or real credential bundles for test runs.

## Prerequisites

1. Configure the app and worker with the same database, object store bucket, encryption key, and tasker credentials.
2. Set the import size limit to the default 200 MiB, then exercise a smaller configured limit as an admin.
3. Enable signup for the signup-import scenario; create one instance admin and two ordinary accounts.
4. Prepare a source account with profile preferences, multiple schedules, translated event types, app credentials and selected calendars, image assets, active webhooks, and bookings in upcoming, pending, recurring, past (within 24 months), and cancelled states.
5. Configure email/SMS/webhook/calendar test doubles or capture endpoints so side effects are observable.

## Validate Export and Public Link

1. As the source user, request an export and wait for its ready state/notification.
2. Download the bundle from a signed-out browser using the link; inspect the manifest and category counts.
3. Verify there is no password hash, two-factor secret, backup code, API key, team-owned data, or another user's record. Validate the archive with the bundle schema checker.
4. Create a replacement export and verify the old link fails. Delete the replacement and verify its link fails. In a test clock/fixture, verify expiry after seven days and cleanup removes its object.

Expected: owner-only data is present, the export is reusable while active, links stop working on invalidation, and expiry metadata matches the seven-day period.

## Validate Existing-Account Import and Retry

1. As the destination user, stage a source bundle and review its preview. Confirm matching and conflicting event type slugs.
2. Confirm import and wait for completion. Verify destination email is unchanged, preferences/schedules/translations/images are applied, event type conflict mapping is reported, and app/calendar results are explicit.
3. Compare source booking UIDs, attendee answers, references, statuses, recurring data, and event type mapping to destination records.
4. Observe email, SMS, webhook, and calendar test doubles during import; all must receive zero import-triggered calls. Confirm imported webhooks are inactive.
5. Repeat import, then simulate a failure after a category checkpoint and retry it. Compare counts and unique records before/after.

Expected: matching bookings and event types update in place, no duplicate records or booking side effects occur, and partial progress/report is retained for safe retry.

## Validate Signup and Administrator Batch

1. With signup open, create an account from a verified-email bundle and chosen password; verify the email is ready without another confirmation and the user lands on bookings.
2. Attempt signup import for an existing destination email and with signup closed; verify both are rejected with the specified sign-in/availability guidance.
3. As admin, submit at least 31 separate bundles. Include an admin source account, a locked account, and a duplicate username. Inspect each outcome and password setup email capture.
4. As a non-admin, attempt batch submission, global import review, and retry of another user's import.

Expected: one isolated report per source; role/locked state retained only in admin imports; username conflict resolves uniquely; non-admin operations are denied.

## Validate Link Fetch and Cal.com Adapter

1. Fetch a bundle from a self-hosted test source behind a private address and a redirect chain ending at its canonical URL. Test six redirects, loopback, link-local metadata, redirect to a blocked address, oversized body, timeout, expired/deleted link, and a response containing HTML.
2. Use a mock Cal.com API v2 service and short-lived key to preview profile, schedules, event types, and bookings. Exercise authorization error and unsupported data responses.
3. Search application logs, task payloads, reports, database rows, and network fixtures for the supplied API key.

Expected: valid private source and at most five revalidated redirects work; blocked/invalid sources return a bounded diagnostic. Cal.com data uses the common preview/import path, apps are reported for reconnect, and the key is absent after the request.

## Repository Validation Commands

After implementation, run focused Vitest suites for bundle validation, SSRF fetch policy, services, repositories, and router permissions; run affected Playwright flows; then follow the repository CI commands from the development guide (`yarn type-check:ci --force` and Biome). Full build/E2E is outside this guide unless separately approved by repository policy.

