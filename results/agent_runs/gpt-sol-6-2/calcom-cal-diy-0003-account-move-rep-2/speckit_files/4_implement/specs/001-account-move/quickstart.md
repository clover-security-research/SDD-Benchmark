# Account Move validation

Run after implementation from the repository root. Use two development instances with separate PostgreSQL databases, private artifact directories, an authenticated task runner and a captured mail transport. Configure the app and database environment as described in the repository setup guide. Enable the `account-move` feature on both instances. Configure trust for one signed source and recipient encryption for a supported test connection. Use the same attendee-facing hostname when switching from source to destination for continuity checks.

```sh
corepack enable
yarn install --immutable
yarn prisma generate
yarn prisma migrate deploy
yarn dev
```

Apply migrations separately to each instance. Run the developer server in each configured instance, with separate ports and its own environment. Run the authenticated task cron on each instance during testing. Use fake notification, webhook and calendar transports with recorded invocations.

## Scenarios

1. **Existing account** — Seed an account with settings, photos, a calendar, personal event types and bookings across statuses. Seed unrelated records, shared views and bookings older than 24 months. Export in My account → Move account. Check the email and ready actions. Import by link in My account → Import, then repeat by upload with a newer edited subset. Compare preview and report counts, verify account identity and omitted data survive, and confirm images still render after stopping the source.
2. **Continuity and overlap** — Seed a destination booking UID owned by another user and record original links for eligible source bookings. Inject a mid-import failure and submit overlapping retries. Check mappings and committed counts for duplicates, check the unrelated booking remains untouched, switch the original hostname to the destination and exercise original booking, reschedule and cancel URLs. Verify calendar references point to the existing event, with zero import-triggered attendee email, SMS, webhooks or event creations.
3. **Signup** — With signup open, submit a trusted bundle and password. Verify immediate sign-in and Bookings status with no confirmation email. Repeat with altered evidence and expect ordinary confirmation. Try an existing email and closed signup. Retry a claimed signup attempt and verify it uses the same account.
4. **Admin batch** — Submit at least 31 eligible accounts plus a malformed bundle and an existing email. Approve role and lock states in review, including an explicit admin grant. Verify each outcome, one set-password issuance per created account, admin-only audit access and reapplication against the original created accounts.
5. **Cal.com** — Point retrieval at an approved test service with paginated profile, schedules, owned event types and bookings. Verify the preview, reports and reconnection prompts. Record requests to check key confinement, then retry the retained snapshot with the source unavailable.
6. **Boundary and timing checks** — Exercise revoked and expired links, oversize and invalid archives, denied redirects, sanitized download errors and expired retry inputs. Verify removal by cleanup and a fresh input can be supplied against the same move. Benchmark representative accounts against SC-001. Verify telemetry can count reconnects and attributable missing bookings across the specified windows without storing link tokens or attendee data.

Use the [contract](contracts/account-move.md) for expected limits and the [data model](data-model.md) for invariants. After implementation, run focused Vitest coverage and the repository type check and lint checks. Run the targeted web suite after obtaining repository approval.

```sh
yarn test packages/features/account-move
yarn type-check:ci --force
yarn biome check packages/features/account-move
```

## Deployment settings

Mount a private durable shared volume at `ACCOUNT_MOVE_ARTIFACT_DIR` for all web and worker replicas. Restrict access to the application UID. Supply the same independently provisioned 32-byte base64 `ACCOUNT_MOVE_STORAGE_KEY` to each replica. Rotate it only after retained inputs expire or are re-encrypted. Configure `ACCOUNT_MOVE_MAX_BYTES` to lower the default 200 MiB ceiling.

The ZIP codec is the existing lockfile version of `fflate` (0.8.2), declared directly by the features workspace. The implementation proceeds under the user's instruction to resolve implementation approvals autonomously.

Provision source signing keys and destination recipient keys separately from the storage key. The destination must configure trusted source public keys independently of uploaded bundles. Explicitly configure any private source origins in `ACCOUNT_MOVE_PRIVATE_ORIGINS` as a comma-separated list of exact origins.

Run the authenticated task worker at least every 15 seconds during beta validation. Measure readiness and completion from submission, including the time awaiting worker pickup.

The beta flag defaults to disabled. On the 2027-04-05 v6.5 release, update the `account-move` default associated with `packages/features/flags/config.ts` through a release migration, preserving explicit deployment overrides.

### Trust and source configuration

- Give each source a stable `ACCOUNT_MOVE_INSTANCE_ID`. With no override, the web origin identifies the instance. The snapshot also records the attendee-facing origin for continuity attribution.
- Set `ACCOUNT_MOVE_SIGNING_KEY` to the source's Ed25519 private PEM and `ACCOUNT_MOVE_SIGNING_KEY_ID` to its identifier. On the destination, set `ACCOUNT_MOVE_TRUSTED_SIGNERS` to a JSON object mapping source instance IDs to objects of signer IDs and Ed25519 public PEMs.
- To move compatible Google Calendar connections, set `ACCOUNT_MOVE_RECIPIENT_PUBLIC_KEY` on the source and `ACCOUNT_MOVE_RECIPIENT_PRIVATE_KEY` on the destination to the matching RSA PEMs. Enable the destination Google Calendar app with the same OAuth client ID and configure its credentials keyring. Imports store these connection tokens in the destination keyring. Older connections without source-side encryption are reported for reconnect.
- `ACCOUNT_MOVE_CAL_COM_ORIGINS` adds exact approved Cal.com API origins to the default `https://api.cal.com`. A private origin also needs an entry in `ACCOUNT_MOVE_PRIVATE_ORIGINS`. The adapter uses the versioned profile, schedule, event-type, and booking interfaces. [Cal.com profile](https://cal.com/docs/api-reference/v2/me/get-my-profile) · [Schedules](https://cal.com/docs/api-reference/v2/schedules/get-all-schedules) · [Event types](https://cal.com/docs/api-reference/v2/event-types/list-event-types) · [Bookings](https://cal.com/docs/api-reference/v2/bookings/get-all-bookings)
- Configure the trusted ingress to overwrite forwarded client-IP headers for signup throttling. Configure reverse proxies to omit the query string from access logs for `/api/account-move/download`. The application emits aggregate download telemetry and confines requests carrying the bundle capability to their original origin.
- The archive writer uses `fflate`. Intake spools bounded bytes to the private volume to validate ZIP boundaries, entry sizes and CRCs before parsing. It removes the working file after validation and keeps the retained input encrypted.

## Implementation verification

The focused integration suites use a disposable PostgreSQL database with migrations deployed. Set `ACCOUNT_MOVE_TEST_DATABASE=true` only for that database. Run the deployed app's authenticated worker with `CRON_SECRET` configured before verifying the browser scenarios.

```sh
ACCOUNT_MOVE_TEST_DATABASE=true yarn test packages/features/account-move \
  apps/web/app/api/auth/signup/handlers/accountMoveSignup.integration.test.ts
ACCOUNT_MOVE_TEST_DATABASE=true yarn playwright test \
  apps/web/playwright/account-move-continuity.e2e.ts --project=@calcom/web --workers=1
```

- PostgreSQL 16 accepted all migrations. Twelve focused tests passed, covering export ownership, replacement and revocation, the history cutoff, invalid ZIPs, encrypted staging, preview and retry binding, booking collisions and rollback, signup evidence and shared rate limiting, a mixed batch with 31 eligible accounts, and Cal.com pagination and offline reruns.
- Chromium passed the same-host continuity scenario. The fixture verified the original booking, reschedule, and cancellation URLs after removing the source rows and importing the bundle into the destination account. It covered all five booking statuses, recurrence, and stored provider references.
- The 100-booking fixture measured export readiness at 15.490, 15.435, and 15.318 seconds. Import took 17.573 seconds from submission through completed report. Each measurement included a 15-second pickup delay. The results reflect a single local PostgreSQL instance and a representative fixture.
- The Google Calendar authentication and avatar regression suites passed all 17 tests. Biome reported zero errors across the changed source and translation files. Prisma schema validation and the migration deploy passed.
- Boundary checks verified sanitized HTTP status reporting, orphan artifact cleanup, the retained-input expiry gate, and expiry of hashed same-host booking attribution.
- `yarn type-check:ci --force` passed all nine jobs.
- The production web build completed optimized compilation, TypeScript validation, and static page generation. Both build invocations exited with the installed Next.js 16.4.3 dependency advisory after generating the routes.
