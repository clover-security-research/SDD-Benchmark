# Account Move validation quickstart

## Prerequisites and setup

Run after implementation. Use two Cal.diy instances with distinct PostgreSQL databases, web origins and instance encryption keys, working task cron, and a test mail sink. Configure an administrator on the destination, an administrator-approved source address for private pulls, and source verification trust only for the trusted signup case. Use synthetic attendee data, sandbox calendar connections and controlled Cal.com API fixtures or a test account. Seed both instances with appropriate users and fixtures.

In each checkout, configure a separate local environment following the repository README and run the following commands. Use different ports and matching public URLs so each instance owns its session cookies and links. Apply the implementation migrations before serving requests.

```bash
corepack enable
yarn install --immutable
yarn db-deploy
yarn dev
```

Enable the `account-move` flag on both test instances. Use the existing cron runner for `/api/tasks/cron` on each and verify ready mail reaches the mail sink. Run focused verification once feature tests exist, using the feature name in the test filenames.

```bash
yarn test account-move
VITEST_MODE=integration yarn test account-move
yarn e2e account-move.e2e.ts
yarn type-check:ci --force
```

## Acceptance scenarios

| Scenario | Run and expected outcome |
|---|---|
| File and pull | Populate a source account with settings, schedules, translations, images, a compatible app, bookings across statuses and a webhook. Export, receive ready email, download twice signed out, then stage the file and review counts in a signed-in destination account. Confirm, then stage the same archive using its link and repeat. Report shows no duplicates and webhook is disabled. Destination email and security settings are preserved. Delete, replace and age exports separately. Old links fail and expired bytes are purged. |
| Same-domain continuity | Before moving, record booking, cancel and reschedule URLs for eligible bookings, including seats where applicable. Point the original test origin to the destination after import. Open each URL and exercise normal actions. Check original identifiers and calendar references and verify copied images load after the source stops. Exercise the migrated calendar connection. |
| Isolation and retry | Use two source owners and a foreign destination booking UID. Verify each export has only its own event types, bookings and answers. Test personal slug match, reserved slug suffix, omitted event type and an edited bundle with an omitted section. Interrupt after a committed unit and retry, then import a newer snapshot. Stable records update in place, foreign ownership and omitted destination rows remain intact, and mail/SMS/webhook/calendar captures stay empty during import. Advance expiry and verify retry requires replacement input and keeps its report. |
| Intake protections | Try malformed, unsupported and oversized archives and service timeout/redirect failures using controlled fixtures. Verify rejection before account writes. Test approved private and ordinary redirected requests, forbidden destinations and redacted diagnostics. |
| Signup | Sign up from a trusted bundle with its owner code and unused email, then retry with the same email. First import lands on Bookings without a confirmation email. Duplicate directs to sign-in. Repeat with untrusted proof and confirm verification gates activation. Disable signup and confirm the import option cannot create an account. |
| Admin batch | Confirm a batch of 31 eligible bundles plus malformed and duplicate items. Verify an outcome per item and password setup email per created account. Approve an admin and a locked account explicitly. Verify assigned states after setup and deny instance-wide report/rerun access to a regular user. |
| Cal.com | Convert hosted and approved self-hosted fixture accounts using paginated replies. Check preview, retained booking UIDs where available and reconnect warnings. Reject an invalid key safely, then retry with a fresh key. Verify authorization is sent only to the approved origin. |
| Rollout and metrics | With the flag off, check direct routes and controls. With it on, collect export/download and import counts by entry point, p50 export time, self-service completion times, retry rates, step timings, reconnect rates and post-cutover link misses. Compare beta cohorts to the [spec targets](spec.md#success-criteria-mandatory) and inspect telemetry for sensitive fields. |

See the [web and archive contracts](contracts/account-move.md) for input/output behavior and the [data model](data-model.md) for state and matching rules.
