# Quickstart: Validating Account Move

## Prerequisites
- `yarn`, Postgres running, `.env` configured (`CALENDSO_ENCRYPTION_KEY`, `DATABASE_URL`).
- `yarn prisma migrate dev` then `yarn prisma generate` (new models + `account-move` Feature row).
- Enable the flag: admin UI *Settings → Admin → Flags*, or set `Feature.enabled=true` for `account-move`.
- Optional: `ACCOUNT_MOVE_MAX_BUNDLE_MB=200`, `ACCOUNT_MOVE_TRUSTED_SOURCES=<origin list>`; `ENABLE_ASYNC_TASKER=false` runs tasks inline for local checks.

## Automated checks
```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove
```
Must include tests for: OutboundFetcher (private/metadata/redirect/timeout/size), zip guards, profile secret classification, ownership skip on foreign `uid`, idempotent re-import, no-side-effect booking import, token handling.

## Manual scenarios
1. **Export/import (US1)** — seed user `pro`, create export, open "Copy bundle link" in a private window (downloads, no session), re-open (works), create a new export (old link → 404). Import into a second account: preview → confirm → report; attendee booking/reschedule/cancel links open the same bookings; confirm no emails/webhooks fired (check mail catcher, webhook receiver).
2. **Re-run (US2)** — re-import same bundle → report shows updated/skipped only; edit a booking in the bundle `uid` to one owned by another user → skipped with warning.
3. **Sign-up by import (US3)** — from `/signup`, upload bundle with a forged `emailVerified=true` and `role=ADMIN` → account is `USER`, confirmation email sent.
4. **Admin import (US4)** — as admin import 3 bundles (one admin, one locked, one with existing email) → roles/locked preserved, existing email skipped, set-password emails sent; as non-admin → denied.
5. **Cal.com (US5)** — enter test API key → bundle preview → report lists apps to reconnect; inspect DB/logs: key absent.
6. **Oversight (US6)** — *Admin → Account moves* lists all; non-owner re-run denied; flag off hides entry points.
7. **Retention** — set `expiresAt`/`retainUntil` in the past, call cleanup cron, verify links 404 and re-run unavailable.

Expected outcomes map to spec acceptance scenarios and SC-001…SC-010; contracts: [tRPC](./contracts/trpc-account-move.md), [routes](./contracts/bundle-download-route.md), [format](./contracts/bundle-format.md); entities: [data-model.md](./data-model.md).
