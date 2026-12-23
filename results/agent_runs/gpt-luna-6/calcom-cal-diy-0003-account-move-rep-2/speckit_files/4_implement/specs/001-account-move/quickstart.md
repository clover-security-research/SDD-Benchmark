# Account Move Quickstart Validation

This guide validates the feature after implementation in a disposable Cal.diy environment. It is a run guide, not an implementation recipe.

## Prerequisites

- Two reachable Cal.diy instances with test accounts and compatible app-store configuration.
- PostgreSQL configured for each instance and the account-move migration deployed.
- `ACCOUNT_MOVE_STORAGE_DIR` configured on both instances and mounted as durable shared storage for web and task-worker processes.
- The existing tasker cron/worker configured and running so export/import tasks advance.
- Signup enabled on the destination for signup-by-import scenarios.
- `account-move` enabled in the instance feature-flag admin page for test instances.
- A source signing key and destination `ACCOUNT_MOVE_TRUSTED_ISSUERS` entry configured for the signup scenario that skips email confirmation. Without a trusted issuer, normal destination email verification remains enabled.
- A source Cal.com test account and API key for the Cal.com adapter scenario.

## Start and validate the application

From the repository root:

```bash
yarn prisma migrate deploy
yarn dev
```

Run the account-move unit/integration tests and repository type check after implementation:

```bash
yarn test packages/features/account-move
yarn test packages/trpc/server/routers/viewer/accountMove
yarn type-check:ci --force
```

The tasker cron endpoint must be invoked by the configured deployment scheduler while running the flows below. Keep test database records and `ACCOUNT_MOVE_STORAGE_DIR` isolated from real account data.

## Scenario A: Export, repeatable link, expiry and ownership

1. Create a source user with a profile/avatar, two schedules, event types with translations, a connected test app/calendar, hosted bookings with answers/references, and a webhook subscription. Include an unrelated second user's records.
2. Request an export and poll its progress/report until ready.
3. Download the file and inspect the manifest and record counts with the bundle validation utility. Confirm only the source user's allowlisted records appear, hosted bookings are within 24 months, translations are included, auth secrets are absent, and supported app data exists only in credential bundle records.
4. Open the share link in a private browser session twice before seven days; both requests must return the same bundle. Delete/replace the export and confirm the earlier link no longer works. Advance expiry in a controlled test fixture and confirm cleanup removes the object and link.
5. Check response headers include `Cache-Control: no-store`; verify logs contain neither the bearer token nor credential values.

## Scenario B: Preview, apply, side-effect safety and rerun

1. In a destination test account, create an unrelated event type using a conflicting slug. Upload the exported bundle and review the preview; verify it shows update/create/rename/warning counts and no secret values.
2. Confirm import and poll progress to a report. Verify destination email remains unchanged, schedules and translated event types are mapped, the conflicting event type gets an available slug, and imported bookings retain UID/attendee links and map to the correct event type.
3. Verify booking attendees receive no email/text, no webhook delivery occurs, no new calendar event is created, and imported webhook subscriptions are inactive.
4. Re-run the same bundle and confirm existing event types/bookings update without duplicates. Change a staged source record, re-run, and confirm successful categories remain idempotent while the report shows the updated result.
5. Disconnect the source after import and verify profile/event images still load from destination-owned URLs. Verify an unavailable image produces a media warning while other categories complete.

## Scenario C: Bundle validation and ownership boundaries

1. Upload malformed JSON, an unsupported format version, a truncated gzip stream, an over-limit file, a decompression bomb fixture, and a bundle with an invalid checksum. Each must fail before any destination account records change and produce an actionable report.
2. Attempt to read/rerun another user's import as a regular user; expect authorization failure. Repeat as an instance admin and confirm the report is visible.
3. Confirm expired or revoked export tokens fail, and unauthenticated access to owner-only status/download endpoints fails.

## Scenario D: Signup and group import

1. With signup open, use an unmodified bundle signed by a destination-trusted source issuer. Submit a password; verify signature/digest validation, account creation without another email-confirmation step, imported profile/data, and redirect to Bookings.
2. Repeat with an unknown issuer, edited record line, altered verification timestamp, or invalid signature. Confirm the bundle cannot bypass email verification and is rejected or proceeds through the ordinary destination verification flow.
3. Attempt import-signup with an already-used destination email; verify the flow directs the person to sign in and use existing-account import. Disable signup and repeat; verify account creation is unavailable.
3. As an instance admin, submit multiple bundles. Confirm each creates a separate account/report, source admin/locked status is preserved only in this path, and each new owner receives a password-setup email. A non-admin cannot access group controls or instance-wide reports.

## Scenario E: Cal.com adapter

1. Submit a valid API key with the default service address, review the preview, and confirm supported profile/schedule/event-type/booking data is imported through the same apply/report path.
2. Repeat against an allowlisted self-hosted source. Confirm non-allowlisted private addresses, metadata IPs, redirects to forbidden destinations, invalid TLS/URL schemes, and oversized responses are rejected.
3. Confirm the API key is neither persisted nor returned in errors/reports/logs. Simulate rejected credentials and an unavailable source; verify the report states the failed category and a user action.

## Expected result

All successful imports complete with per-category outcomes and rerunnable sources retained for at most 30 days. Repeated imports retain stable booking links and add no duplicates. Invalid input and unauthorized actions leave account data unchanged. Export bundles and source links become unavailable after seven days or explicit deletion/replacement.

