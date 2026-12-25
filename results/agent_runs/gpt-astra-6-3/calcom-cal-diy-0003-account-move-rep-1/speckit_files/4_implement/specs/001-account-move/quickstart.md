# Validate Account Move after implementation

Use two disposable checkouts with separate PostgreSQL databases, origins, encryption keys and private storage. Follow README.md for Node, Yarn and .env setup. Configure a mail sink, test provider grants, recording calendar/SMS/webhook adapters and authenticated scheduling of /api/tasks/cron on both instances. Use a controlled clock and synthetic identities. Run in each checkout from the repository root against empty test databases.

```sh
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In a separate terminal run the planned focused suites once present.

```sh
TZ=UTC yarn test packages/features/account-move
yarn biome check packages/features/account-move
yarn type-check:ci --force
yarn playwright test apps/web/playwright/account-move
```

Use [web controls](contracts/web.md), [archive rules](contracts/bundle.md) and [state transitions](data-model.md) as the expected results.

1. Verify beta off and v6.5 on with explicit overrides preserved. Enable Settings → Admin → Features → Account Move. Seed A and B as each other's attendees with distinct answers, all booking states and bookings around the 24-month cutoff. Export A and close the tab. Check ready email and seven documents for host isolation. Download twice signed out. Try wrong token, replace while pending, delete and advance seven days on separate exports. Verify revocation and file removal. Disable mid-trial and verify starts, retries and downloads fail while deletion and cleanup continue.
2. Preview file then link against an existing slug and a distinct conflict. Abandon and compare database snapshots. Remove all types and some bookings, leave counts unchanged and confirm retained bookings have safe associations. Race a username claim and expect renewed review. Reject malformed ZIP, foreign UID, oversized chunked response, blocked redirect, sixth redirect and timeout. Verify explicitly trusted private HTTP succeeds. Inspect logs, reports and metrics for planted secret markers.
3. Interrupt after schedules and inside bookings. Verify rollback only within the failed step. Race two retries, repeat by link and apply a newer changed booking. Compare row counts, references and delivery sinks for zero duplicates or external effects. Test missing image fallback and local images after source shutdown. Route original test domain to destination and open original booking, cancel and reschedule links for eligible and ineligible attendees. Check disabled subscriptions and existing Google, Outlook, CalDAV, Zoom and Stripe grants with read-only provider probes.
4. Exercise signup with trusted proof, edited verification flag, existing email and closed registration. Verify password, verification mail behavior, report ownership and Bookings landing. Submit 31 valid admin rows plus malformed and duplicate rows. Check roles, locks after password setup and exactly 31 setup emails. Retry the failed row only. Deny ordinary users admin pages and direct operations.
5. Exercise hosted and self-hosted Cal.com with valid and rejected keys. Check four sections, app guidance and key disposal. Retry with expired link and after 30-day purge. Require fresh sources and preserve target. Confirm no protected artifacts remain.
6. Run Brightwater, Kessler & Voigt, Northfield and Tidepool trials across both deployment types. Compare [plan metrics](plan.md) to SC-001–006 in [spec.md](spec.md). Require under 10% Cal.diy reconnection in 14 days, zero missing moved bookings over 30 days and at least 90% of participants able to describe results and remaining actions unaided.

## Local implementation validation

The unattended implementation request authorized the planned dependency, Prisma schema and cross-package changes. No deployment, commit or push was performed.

Configure a unique base64-encoded 32-byte ACCOUNT_MOVE_KEY per instance and set ACCOUNT_MOVE_DIR to an absolute private directory shared only by that instance's web and cron workers. Set ACCOUNT_MOVE_LIMIT_MB to override the default 200 MB cap. Use separate CREDENTIALS keyrings and an authenticated CRON_SECRET. ACCOUNT_MOVE_TRUSTED_ORIGIN and ACCOUNT_MOVE_TRUSTED_CIDR must both match for private IPv4 requests. Use a separate ACCOUNT_MOVE_METRICS_KEY for short-lived keyed observations.

For optional Ed25519 verification set ACCOUNT_MOVE_SIGNING_KEY on the issuer and pin ACCOUNT_MOVE_ISSUER and ACCOUNT_MOVE_ISSUER_PUBLIC_KEY at the destination. A separately authenticated presenter response is required. Missing proof uses ordinary verification. For mail with provider reconciliation set ACCOUNT_MOVE_MAIL_PROVIDER to a trusted HTTPS service supporting GET and idempotent PUT at /deliveries/{intentId}. GET returns 404 for unseen intents. Successful responses return a JSON receipt string in the receipt field. SMTP delivery without provider reconciliation leaves uncertain sends pending manual reconciliation.

Local checks used two disposable PostgreSQL databases and isolated private files. The production build was unavailable, so focused Playwright HTTP checks used a development server. The repository uses .e2e.ts for discovery. Run database tests with VITEST_MODE=integration TZ=UTC yarn test packages/features/account-move.

| Trial | Hosted | Self-hosted | SC-001 through SC-006 |
| --- | --- | --- | --- |
| Brightwater | Not run | Not run | No participant data |
| Kessler & Voigt | Not run | Not run | No participant data |
| Northfield | Not run | Not run | No participant data |
| Tidepool | Not run | Not run | No participant data |

No participant access, hosted deployment, external provider test accounts or 14/30-day observation windows were available. Local tests cannot establish rollout readiness.

### Local verification on 2026-12-24

- Forced CI type checking passed all nine tasks. Biome checked 73 files with warnings and informational diagnostics. The working tree passed `git diff --check`.
- UTC Vitest passed 18 unit tests and four PostgreSQL integration tests. The latter included rollback under a booking conflict, competing retries and a 31-account batch with simulated delivery reconciliation.
- Seven Playwright HTTP checks passed against a local Next.js development server. These covered download denial, landing page policy, cross-origin intake and signup session and password handling. Full browser journeys and a production build remain unverified.
- The download landing document uses a standalone route to isolate it from analytics. Changed links require a fresh submission. Archive intake buffers the bounded input. Image copying covers profile photos. CalDAV and Stripe require reconnection. Open tasks retain outstanding contract, audit and provider checks.
