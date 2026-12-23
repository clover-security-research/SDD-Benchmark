# Account Move Validation Guide

This guide validates the completed implementation locally. It is a planning artifact; the feature and its focused test files do not exist yet.

## Prerequisites

- A local Cal.diy checkout with dependencies installed using Yarn 4.
- A PostgreSQL database configured through `DATABASE_URL` in `.env`.
- A configured `CALENDSO_ENCRYPTION_KEY` for credential and artifact processing.
- A durable private directory mounted for Account Move artifact storage. Use a disposable local directory for development and configure the feature's size/retention values through its server configuration.
- Account Move feature flag enabled for the validation instance after applying the implementation migration. For signup scenarios, normal signup must also be open.
- Two test accounts on separate local/test instances (source and destination), plus one instance admin for bulk scenarios. Use synthetic addresses and credential fixtures only.

## Prepare the local instance

```bash
yarn prisma generate
yarn prisma migrate dev
yarn dev
```

After implementation, enable the `account-move` feature flag in the local admin feature controls or seeded development database. Keep the destination feature disabled for the negative-gate scenario.

## Focused automated validation

Run the feature tests once they are added:

```bash
yarn test packages/features/account-move
```

Then run repository checks for the affected work:

```bash
yarn type-check:ci --force
yarn biome check packages/features/account-move packages/trpc/server/routers/viewer/accountMove apps/web/modules/account-move
```

The browser flows should have focused Playwright coverage for the settings page, signup import, admin batch table, file upload/download, and server-side feature/authorization gates.

## Scenario A: Export, retrieval, replacement, and deletion

1. On the source instance, create a synthetic account with profile settings, a schedule, two event types, a compatible test app credential, bookings, an image, and a webhook subscription.
2. Start an export and wait for `READY`; download the bundle and verify it opens as a ZIP containing the versioned manifest, selected sections, and media.
3. Retrieve the share link in a signed-out browser twice and verify both reads return the same bundle before expiry.
4. Generate a replacement export, then verify the first link is rejected. Delete the current export and verify its link is rejected immediately.
5. Confirm the private artifact is removed after expiration/cleanup and the export metadata exposes neither the storage key nor raw token.

**Expected**: one current export per account; seven-day expiry; replace/delete revocation; no credentials in application logs or API metadata.

## Scenario B: Preview, selected sections, idempotent retry, and side-effect-free bookings

1. Upload the Scenario A bundle to a destination signed-in account and preview it without confirmation.
2. Confirm that conflicts and adjustments are shown and that no destination records changed during preview.
3. Select profile, schedule, event types, and bookings; leave webhooks/apps unselected; confirm and wait for completion.
4. Verify target email is retained, event type collisions resolve with distinct slugs, imported bookings preserve stable UIDs, and only selected sections were applied.
5. Re-run the same import. Verify the same bookings/event types update without duplicates and the report records created/updated/skipped/failed outcomes.
6. Inspect outbound mail/SMS, webhook task queues, and calendar-provider test doubles; verify import caused no attendee notifications, webhook deliveries, or new calendar events. Confirm saved booking references are retained where supported.
7. Visit an imported booking, cancellation, and reschedule link on a destination configured for the same domain and verify each resolves to the imported booking.

**Expected**: preview is read-only, confirmed writes are idempotent, booking side effects are absent, and partial failures remain retryable with source retained for 30 days.

## Scenario C: Signup by import and signature fallback

1. With signup open and Account Move enabled, submit a valid bundle with a valid source signature for a new synthetic email and choose a password.
2. Verify the account receives supported profile settings, can access bookings, and skips a second email confirmation only when the destination successfully validates the source-signed verification claim.
3. Repeat with an edited claim, missing key, invalid signature, or unreachable key document. Verify the destination follows ordinary email confirmation.
4. Repeat using an email already registered on the destination. Verify the flow directs the person to sign in and import into the existing account without creating another user.
5. Disable normal signup and then disable the Account Move feature; verify both server endpoints reject signup import regardless of UI visibility.

**Expected**: account creation reuses normal validation/password protections; untrusted claims never mark an email verified; duplicate accounts are not created.

## Scenario D: Admin bulk import and authorization

1. As an instance admin, submit 31 synthetic valid bundles/links in one batch.
2. Review aggregate progress and each account's separate status/report while jobs run.
3. Verify signed role/locked claims are preserved only for newly created admin-import accounts; each new account receives password setup instructions.
4. Sign in as a non-admin and attempt to create a batch, list instance-wide imports, read another account's import, and retry an unauthorized import.

**Expected**: 31 separate account outcomes are visible from one workflow; admin-only operations and owner-specific reads/retries are enforced server-side.

## Scenario E: Cal.com conversion and hostile inputs

1. Use a Cal.com sandbox/self-hosted test account and API key to prepare profile, schedule, event-type, and booking data. Omit the host once to verify the standard host default; provide a validated custom host once.
2. Verify API v2 requests use required per-resource version headers; app connections are reported for reconnection; the supplied API key is not retained after success or failure.
3. Attempt malformed ZIP, unsupported version, oversize upload, traversal entry, duplicate archive entry, oversized expanded data, invalid image, expired link, redirected link to a private address, and an untrusted remote host.

**Expected**: valid supported data reaches the common preview flow; API keys are discarded; every invalid/unsafe source fails before data application with a sanitized actionable report.

## Cleanup check

Advance expiry timestamps in the local database or use the cleanup task test fixture. Verify export artifacts and expired import source bytes are deleted at seven and 30 days respectively, while sanitized reports and authorization metadata follow the retention behavior defined in the implementation.
