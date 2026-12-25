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
