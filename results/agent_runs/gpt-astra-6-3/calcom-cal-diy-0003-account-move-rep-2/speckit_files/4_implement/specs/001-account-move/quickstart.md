# Account Move validation

Run after implementation on two isolated test deployments. Use the repository Node version, Corepack, PostgreSQL, separate databases, independent keyrings, test mailboxes, a notification recorder and provider sandboxes. Configure each checkout from .env.example with its own database URLs, web origin, auth and encryption secrets. Enable the authenticated Tasker cron at /api/tasks/cron every minute. Configure the destination to allow the test source and trust its verification issuer for the positive case.

From each checkout root with separate environment values run the following (use PORT=3001 for destination).

```sh
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
PORT=3000 yarn dev
```

Run focused checks from the implementation checkout in another terminal. The test filter targets the planned feature directory.

```sh
TZ=UTC yarn test packages/features/account-move
yarn biome check packages/features/account-move
yarn type-check:ci --force
```

## Acceptance runs

1. **Native move.** Check beta disabled behavior, then enable Account Move in Admin → Features on both instances. Seed two users sharing a team, distinct personal types, overrides, images, subscriptions, all five supported integrations and hosted bookings across statuses just before, at and after the history cutoff. Save original attendee links and baseline counts. Create an export, retain the separate code, check readiness mail and download twice signed out. Inspect with `unzip -l sample.calmove` against the [contract](contracts/account-move.md). Verify absence of unrelated rows and excluded secrets.
2. **Preview and apply.** Try both upload and link. Cancel and compare destination snapshots. Remove one event type while keeping its booking and stale counts. Confirm with a username conflict. Verify the proposed suffix, preserved destination email and privileges, detached booking warning, disabled webhooks and [stage counts](data-model.md). Stop the source and make a new booking using imported hours, local images, calendar, conferencing and test payment.
3. **Recovery and links.** Interrupt after bookings commit, issue two simultaneous retries and compare all sections with a clean run. Import a newer export with one changed and one new booking. Expect one addition, no duplicates and zero import-generated attendee messages, webhooks or calendar writes. Test foreign UID skip and a post-preview ownership change requiring review. Route the original test hostname to destination and exercise view, reschedule and cancel on separate eligible samples plus cancelled and recurring cases.
4. **Signup and batch.** Follow the signup invitation with trusted proof, then repeat with untrusted proof, duplicate email, invalid password and closed registration. Expect Bookings for verified success, ordinary verification for untrusted input and no unauthorized creation. Mix links and files for 31 unique users including approved admins and locked users plus duplicate, existing and corrupt entries. Count exactly 31 invitations. Check lock after password setup, ordinary user denial and isolated admin retry.
5. **Cal.com and transport.** Compare paginated profile, schedules, personal types and hosted history with preview. Confirm reconnect guidance. Repeat with invalid key, HTML login, expired link, blocked redirect, sixth redirect, timeout, oversized responses and malformed ZIP. Expect safe distinct diagnostics, no account writes and no secrets in storage or logs. Simulate an unavailable image and verify local fallback and retry.
6. **Expiry.** Replace and delete exports and advance the test clock seven days. Check old links fail. Disable the flag and verify download, creation and retry denial while deletion and cleanup still run. Advance past 30 days, verify input purge, re-enable and supply replacement input from the report. Changed content requires review and cannot change the target.

## Beta decision

With Brightwater, Kessler & Voigt, Northfield and Tidepool record unaided elapsed times and ask participants to describe completion and remaining actions. Require ≥90% under ten minutes, >50% exports ready under one minute and ≥90% correct comprehension. Compare every included record and unrelated account against baselines. Require zero unintended changes or side effects, <10% native connected movers reconnecting within 14 days and zero included same-domain booking misses within 30 days. Review path counts, median duration, stage timings and retry share separately from Cal.com reconnection.

## Local implementation check, 2026-12-24

The isolated PostgreSQL database accepted the migration and Prisma reported an empty schema diff. The ten move relations occupied 909,312 bytes including indexes in a test snapshot. This single measurement cannot establish production growth. Forced CI type checking passed all nine tasks. The focused UTC run passed 19 tests across eight files. Playwright discovered 11 scenarios. Authenticated deployments, provider sandboxes and mailbox fixtures were unavailable, so browser acceptance remains open. Biome checked 72 TypeScript files and reported 43 warnings.

| Gate | Evidence and outstanding work |
| --- | --- |
| SC-001 | No timed beta cohort or export readiness distribution yet. |
| SC-002 | Local database tests covered replay, stale reviews, revocation and recovery. Verify full record parity and silence against live calendar and mail sandboxes. |
| SC-003 | Five provider formats exercised locally. The 14-day reconnect rate remains unmeasured. |
| SC-004 | Original link scenarios scripted. Same-domain cutover and 30 days of observations remain outstanding. |
| SC-005 | Batch scenario scripted. Verify 31 role and lock choices and mailbox delivery in acceptance. |
| SC-006 | No participant feedback on report comprehension yet. |

The beta default remains off. Local checks exercised flag revocation. Preserve explicit instance choices and defer the default change until acceptance and the scheduled release.

### Implementation decisions and limits

Use fflate from the existing lockfile and the existing settings route groups. Keep personal avatars in transactional database storage. Banner fields belong to teams or organization onboarding, and personal events lack a dedicated image field. T024 remains open for those image destinations. For T008, retain ambiguous SMTP submissions for reconciliation by stable message ID. Automatic retry is limited to definite pre-delivery failures. The configured SMTP interface provides no receipt lookup for ambiguous submissions.
