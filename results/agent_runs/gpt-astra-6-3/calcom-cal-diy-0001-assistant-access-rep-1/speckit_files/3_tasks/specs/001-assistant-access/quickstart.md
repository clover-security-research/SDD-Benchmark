# Validation after implementation

Use an isolated development checkout with repository Node/Corepack, PostgreSQL, local mail capture, a controlled HTTPS receiver and a scheduled cron runner. Configure the normal web URL, database URLs, NextAuth, encryption and mail settings in the local environment. Never use production recipients. From the repository root run:

```bash
corepack enable
test -f .env || cp .env.example .env
```

Fill local settings before starting the database migration and web server.

```bash
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn dev
```

In another terminal run the planned focused tests and repository checks:

```bash
TZ=UTC yarn test packages/features/assistant packages/trpc/server/routers/viewer/assistant
yarn biome check packages/features/assistant packages/trpc/server/routers/viewer/assistant
yarn type-check:ci --force
```

Use separate browser profiles for an instance admin, principal, two assistants and outsider. Prepare 14 principals plus an unrelated fifteenth, personal event types requiring confirmation and a private calendar event with distinctive details. Use the [interfaces](contracts/interfaces.md) and [state rules](data-model.md) as assertions.

1. Verify default off, personal scheduling intact and non-admin denial. Enable with cap one and Bookings ceiling. Race two invitations and verify one reservation. Reject higher assignment. Resend, test obsolete credentials, cancel and advance fixture clock 14 days on a fresh invite. Verify generic failures and throttling.
2. Restore defaults. Register from a link with another email and check return, actual identity notice and preferences. Repeat by code. Race link against code and check one grant and one notice. Check self and duplicate denial.
3. Grant one receptionist access to 14 principals. Create one pending request each plus the outsider request. Verify default 14, filter to two, check dates and cancellation boundaries, then decide all 14 without switching. Compare week availability to owner and inspect responses for private details. Exercise each remaining action on eligible fresh bookings and verify attendee mail and history.
4. Switch between two grants and self. Check banner, sidebar and direct URLs against every matrix row. Change buffers and availability, verify only intended owner changed. Downgrade mid-edit, then remove, leave, lock and delete on separate fixtures. Verify stale reads/writes fail, last grant returns to self, removal mail arrives and history persists with correct actors. Check 90-day boundary.
5. Test each adapter with synthetic data. Inspect redaction, approved private destination and rejected redirect. Simulate timeout then 503 and recovery with a controlled clock. Verify independent delivery, three-attempt cap and no resend after revocation. Cross 07:00 in two zones and DST, checking principal-local display, selections, no duplicates and empty-day suppression.
6. Send one pending request to both assistants. Preview, forward and open signed out. Verify no unintended change. Race verified opposite decisions and check one transition, one set of effects and correct attribution. Disable between attempts and verify suspended reads, decisions and jobs while personal bookings continue.
7. Check weekly invitations and activated grants, link/code split, daily inbox actions by assistant and chat confirmations divided by all confirmations. Compare median elapsed time from request to first confirmation for the same principals in four weeks before and after beta start. Collect baseline by January 18, 2027. Require at least 50% reduction, 90% of signed-in pairs joining within 60 seconds from Add assistant, and four of five assistants identifying owner, permissions and exit unaided. Require zero scope/privacy failures and complete attribution.
