# Validate Assistant Access

Run after implementation in a disposable local checkout. Use the README's local environment setup, the repository Node version, Corepack/Yarn, Docker PostgreSQL, a local mail catcher, and an approved test chat receiver that records requests and can redirect or return controlled errors. Configure the instance sender, encryption key and task cron as in the local deployment. Set two user timezones to different IANA zones.

```sh
corepack enable
yarn install --immutable
docker compose up -d database
yarn db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

1. Start with the feature disabled. Verify self bookings still work, the assistant entry is hidden and protected calls refuse access. As admin enable Assistant Access, set ceiling Bookings and limit one. Invite a firm alias, try a second reservation and a higher level. Both must fail. Resend, verify old code and link fail, then accept by the new link through sign-up with another address. Check acceptance mail and list columns. In another principal's account repeat by code with 2FA accounts and time the signed-in flow (under one minute).
2. Advance a test clock past 14 days, cancel another pending grant and race two claims of the same live code. Expect zero, zero and exactly one successful claim respectively. Try a self-invite claim and duplicate active pair. Neither creates a grant.
3. Give reception bookings for 14 individual principals plus one personal booking. Include pending, accepted and recent/older cancelled bookings. Open /assistant, filter to two owners and run each applicable inline command on a distinct fixture. Confirm only the selected owner's booking changes. Inspect history and attendee mail for both names. Compare the week view with the owner's troubleshooter including an external appointment with recognizable private fields. Inspect the network response for interval-only conflicts.
4. Raise the ceiling. Exercise every row of the [permission contract](contracts/assistant-access.md) via navigation, direct page and server calls. At Full edit an event duration/buffer and conflict calendar. Switch owner and back to self. Verify banner, cache isolation and persisted changes. Downgrade with an edit open, then revoke. The next forbidden operation fails, the removed principal disappears and the removal mail arrives. Repeat with leave, account lock/deletion and global disable, including a queued delivery and an old decision link.
5. Configure two grants with different preferences. Sample all seven adapters against test receivers. For an approved internal redirect show the final response code and inert body. An unapproved redirect produces no outbound request to its target. Return transient failures and check at most three attempts over ten minutes. Trigger a request, cancellation and reschedule. Inspect payload and digest for correct owner/zone and only opted-in answers. Advance the worker clock across 07:00 assistant-local time, including a DST week. Check exactly one enabled digest per local day with selected events.
6. Send a request to two recipients in one channel. Open Accept and Decline concurrently without a session. Verify one booking transition, one set of side effects, the already-resolved response, and shared-link attribution. Repeat against a simultaneous organizer decision and an email preview. Confirm regular organizer and API callers retain their normal behavior.
7. Review activity after removal using two owners and entries aged 89 and 91 days. Verify owner isolation, cutoff and former-assistant display. Check structured operational outcomes, latency, weekly grants, claim methods, daily signed-in inbox actions, chat confirmation share and request-to-first-confirmation medians against fixture counts.

Run focused Vitest suites for policy, claim/decision races, projections, delivery and audit with PostgreSQL for transaction tests, e.g. `TZ=UTC yarn test --run assistant-access` once feature tests exist. Run `yarn type-check:ci --force` and Biome on changed files. Exercise the scenarios in the web app or targeted Playwright specs against the disposable instance. For beta, compare the median across partner bookings confirmed from the four-week request cohorts immediately before and after enablement using a consistent observation window. Target at least a 50% reduction and review identified versus shared actions with each designated principal.

## Local implementation validation

The disposable PostgreSQL migration was exercised both from an empty database and from a populated pre-feature database. The upgraded instance retained its existing user and booking, had zero grants and started with Assistant Access disabled. Ordinary credential sign-in and the seeded public booking page were exercised on the web app. The local email receiver was Mailpit. The HTTPS receiver ran on an isolated Docker network with a test CA and an explicit approved address, port and path.

PostgreSQL fixtures exercised 14 owners, stable cursor pagination, competing claims and decisions, short-code rotation, live access changes, retained owner history, disabled-feature delivery suppression and reauthorization after resume. The local digest test covered the New York spring DST transition, when 07:00 moved from 12:00 UTC to 11:00 UTC. The delivery fixture observed retries scheduled two and eight minutes after creation. An approved HTTPS redirect delivered successfully and an unapproved redirect failed. For Zulip configure its Slack-compatible incoming webhook.

Operators record partner enrollment in `AssistantBetaEnrollment` with the principal ID, cohort and UTC enablement instant. The report uses two 28-day request cohorts and gives both seven complete days to observe a first confirmation. A rolled-back synthetic fixture produced three confirmations in each period, two chat confirmations in the second period, and medians of 60 and 30 seconds. These are fixture results. Partner client preview behavior, principal attribution review and observed four-week outcomes are pending.

A seeded PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` for a 14-owner personal-event scope used the start-time and booking-ID sort before the 51-row limit. The local run took 2.393 ms to plan and 0.252 ms to execute. These timings describe the disposable seed only. A separate pagination fixture populated 55 pending appointments across 14 owners and verified two pages without duplicates.

The final focused run passed 25 Vitest cases. The HTTPS receiver case used a trusted local CA and a private Docker address. All four targeted Playwright scenarios passed with Mailpit enabled, including a two-factor account claiming by code, editing and removing the grant, signup from a mailed link under a different address, and delivery of the removal email. Acting-as checks covered two principals, live downgrade, disallowed direct navigation and return to self. The public decision GET returned HTTP 200 with no-referrer and no-store headers. Biome checked the changed TypeScript, JavaScript and JSON files with zero errors.

The forced repository type check completed successfully for all nine Turbo tasks with no cache hits.

The Next.js production build passed with two page-data workers and generated all 93 static pages.
