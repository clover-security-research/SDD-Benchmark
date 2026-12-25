# Quickstart: validating Account Move

Prerequisites: two local instances (A = source, B = target) from this branch, separate databases and different `CALENDSO_ENCRYPTION_KEY` values; `yarn prisma generate`; the `account-move` feature enabled on both (`Feature` row `enabled=true`); a seeded user with event types, a schedule, a CalDAV or other app credential and some bookings on A.

## Automated checks
```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/lib/ssrfProtection.test.ts
```
Key unit tests: zip limits (bomb, extra entry, bad version), `safeFetch` (5-redirect cap, re-validation per hop, credential not forwarded across hosts, 1 KB snippet rules), privileged-field stripping per way in, `IdMap` isolation (foreign ids ignored), booking `uid` ownership, idempotent re-run, token absent from logs.

## Manual scenarios
1. **US1 round trip**: on A, Settings → Account move → Create export; confirm email, "Download bundle" and "Copy bundle link". Open the link in a private window (works); delete export (link now returns an empty 404). On B, as an existing user, Import into my account via upload and via link; review preview (slug conflict shows `-2` only for non-updatable clashes); confirm; check report counts, event types, availability, bookings. Re-run and confirm no duplicates and no emails sent.
2. **US2 apps**: after import on B, verify the app appears with selected and destination calendar and works without reconnecting despite the different encryption key; an app slug missing on B is skipped with a warning.
3. **US3 sign up**: with sign-up open on B, use Sign up by import with the bundle and a password; with an existing email expect "sign in and use Import into my account"; with sign-up closed expect refusal; edit the bundle to claim `role: ADMIN`, `locked`, `emailVerified` and confirm the new account is ordinary.
4. **US4 admin**: as admin, import three bundles (one admin, one locked, one failing); verify accounts, status preserved, "Set your password" emails, and the failing one does not block the others. A non-admin gets refused.
5. **US5 Cal.com**: import with a test key; verify the preview/report, `appsToReconnect`, an invalid key shows status + snippet, and the key is absent from DB rows and logs (`rg <key>` over logs, query `AccountMoveImport`).
6. **US6**: make the bookings step fail, fix, re-run; another non-admin user is denied the report; admin list shows all imports and tokens are not visible.
7. **Security**: tampered bundle with another user's ids, a booking `uid` owned by someone else (skipped with warning), a zip bomb (rejected), a link redirecting to a metadata IP (blocked on both modes), `account-move` flag off (all entry points and the public link return 404).

Contract references: [bundle-format](./contracts/bundle-format.md), [http-endpoints](./contracts/http-endpoints.md), [trpc-router](./contracts/trpc-router.md); entities in [data-model.md](./data-model.md).
