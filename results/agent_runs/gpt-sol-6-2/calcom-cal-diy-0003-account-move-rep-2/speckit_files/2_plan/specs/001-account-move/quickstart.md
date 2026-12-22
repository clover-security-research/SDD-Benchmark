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
