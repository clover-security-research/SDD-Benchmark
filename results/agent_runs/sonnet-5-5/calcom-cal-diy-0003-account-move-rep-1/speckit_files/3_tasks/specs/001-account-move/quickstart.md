# Quickstart: Validating Account Move

Prerequisites: repo set up per `agents/rules/reference-local-dev.md`; two instances (or two databases) for end-to-end checks; `account-move` flag enabled (`UPDATE "Feature" SET enabled = true WHERE slug = 'account-move'`); `ENABLE_ASYNC_TASKER=false` for inline runs.

## 1. Static checks and unit tests
```bash
yarn prisma generate
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move packages/lib/safeFetch
```
Expected: pass. Key unit suites: bundle limits (zip bomb, entry names), `ProfileFieldPolicy`, export scoping fixture (no foreign data, no excluded secrets), `SafeFetcher` (5-redirect cap, per-hop block, rebinding, metadata), link-secret verification.

## 2. Integration tests (database)
```bash
TZ=UTC yarn vitest run packages/features/account-move --config vitest.integration.config.ts
```
Expected: import twice yields 0 duplicates (SC-004); interrupted import re-run completes; booking `uid` owned by another user is skipped; no tasker/mail mock invoked for imported bookings.

## 3. Manual end-to-end scenarios (spec stories)
1. **US1/US7**: seed user with event types, schedule, app, bookings (also as attendee elsewhere). Settings → Account move → Create export → email → Copy link; open link in a private window (200), after Delete export (404). Import into another user on instance B via link; confirm preview then report; open an old `/reschedule/<uid>` on a same-domain setup.
2. **US2**: add a booking on the old side, re-export, Re-run on the report page; counts show updated/skipped.
3. **US3**: on `/signup` choose Sign up by import with a bundle whose email is new; verify normal email verification still applies; bundle with existing email → refused.
4. **US4**: as ADMIN import three bundles incl. an admin and a locked user; verify roles/locked state and "Set your password" emails; non-admin gets 403.
5. **US5**: Cal.com import with an API key; confirm key absent from DB (`AccountImport` row, logs).
6. **US6**: self-hosted target pulls from `http://10.x.x.x`; 5-redirect chain works, 6th fails, `169.254.169.254` refused; hosted mode refuses private hosts.
7. **Edge**: oversized/malformed bundle rejected with no data change (SC-009); flag off → all entry points and bundle link 404.

## 4. E2E (opt-in)
`PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/account-move.e2e.ts` (CI runs only with `ready-for-e2e`).

Contracts: [bundle format](./contracts/bundle-format.md), [tRPC](./contracts/trpc-account-move.md), [HTTP routes](./contracts/http-routes.md). Entities: [data model](./data-model.md).
