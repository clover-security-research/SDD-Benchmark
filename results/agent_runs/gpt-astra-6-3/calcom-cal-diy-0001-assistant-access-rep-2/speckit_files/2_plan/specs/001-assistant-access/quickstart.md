# Validation after implementation

Use a disposable PostgreSQL database, repository-supported Node and Yarn, development SMTP capture, a controlled HTTPS chat receiver with redirect and transient failure modes, and a controllable test clock. Configure local environment from .env.example including database URLs, authentication, encryption, mail and CRON_API_KEY. Keep secrets out of fixtures and logs.

From repository root with the planned migrations and tests present run

```bash
yarn install --immutable
yarn db-deploy
yarn prisma generate
yarn db-seed
TZ=UTC yarn test assistant-access
yarn type-check:ci --force
yarn dev
```

In another terminal run the planned focused browser suite with the test environment configured.

```bash
yarn e2e assistant-access.e2e.ts
curl --fail -X POST -H "Authorization: $CRON_API_KEY" http://localhost:3000/api/cron/assistant-access
```

Use separate browser profiles for an admin, owners and assistants. Compare [interface outcomes](contracts/assistant-access.md) with [stored invariants](data-model.md).

1. Verify default off and denial to ordinary users attempting instance changes. Enable globally as instance admin. Set Bookings and capacity one. Reserve a slot, verify second invite and higher level fail. Restore defaults.
2. Invite an alias, sign up under another address and complete the return flow. Check identity mail. Resend another invitation and race replacement code against link. Expect one grant, one notice and no reuse. Check self, duplicates, cancellation, 14-day expiry and failed-code throttling.
3. Seed 14 owners with one pending request each, an unrelated owner and personal bookings. Resolve all 14 without switching. Verify combined filters, empty reset and seven-day boundary. Inspect week responses and rendered pages for absence of private event details.
4. Exercise every allowed action and excluded route at each level. Change an override, event duration, buffer and conflict selection. Switch back and compare personal state. Downgrade during editing, verify rejected save and Upcoming redirect. Repeat with removal, leave, lock/unlock, deletion and disable across tabs, old links and queued sends. Verify loss of last navigation and preserved former-assistant history at the 90-day boundary.
5. Test all seven formats, approved internal redirects, denied destinations and masked sample output. Use two assistants with one endpoint. Verify separate deliveries. Race anonymous Accept against Decline and organizer confirmation. Expect one transition, one set of effects and accurate channel credit. Check signed-in history and attendee mail separately.
6. Advance clock through retry times and beyond ten minutes. Change preferences between attempts. Confirm booking persists. Tick cron across 07:00 in two zones including daylight changes. Verify local labels, selected answers, digest-only operation, no empty or duplicate summaries and no secrets in telemetry.
7. Pilot gates require at least 90% inviting within one minute, 9 of 10 assistants joining and deciding unaided across both routes, zero scope/privacy failures and correct attribution for every sampled change. Reconcile dashboard counts with fixtures and compare four complete weeks each side of rollout for at least 50% median confirmation-time reduction.
