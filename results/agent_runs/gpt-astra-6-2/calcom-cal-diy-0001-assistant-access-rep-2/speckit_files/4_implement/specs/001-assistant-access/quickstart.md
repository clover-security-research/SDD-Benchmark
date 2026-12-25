# Assistant Access validation

Run after implementation on a disposable local PostgreSQL database. Configure the usual web environment from .env.example, including NextAuth, database, encryption key, test SMTP mailbox and CRON_SECRET. Use a reachable test chat receiver with an admin-approved private origin and redirect target. Seed an admin, separate principal/assistant browser profiles, 14 individual organizers granting one receptionist access, and one unrelated organizer. Create pending, upcoming and recently cancelled personal bookings.

From the repository root:

```sh
corepack enable
yarn install --immutable
yarn workspace @calcom/prisma prisma migrate deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Run the focused suites added during implementation, then type-check:

```sh
TZ=UTC yarn test packages/features/assistants
yarn test-playwright assistant-access.e2e.ts
yarn type-check:ci --force
```

Exercise pending tasks in the local environment with the same secret configured for the web process:

```sh
curl --fail -H "Authorization: Bearer ${CRON_SECRET}" http://localhost:3000/api/tasks/cron
```

Use a controllable test clock for expiry, digest and retry scenarios. See the [interface contract](contracts/assistant-access.md) for expected projections and [data model](data-model.md) for durable outcomes.

| Scenario | Exercise and verify |
| --- | --- |
| Rollout and onboarding | Start disabled, enable as admin, set cap to one. Reserve a slot and verify a second invite fails. Join an alias link through sign-up with a different address. Confirm principal notice. Repeat by phone with a leading-zero code in under one minute. Race both methods, resend, cancel and advance 14 days. Verify exactly one winning claim and rejection of invalidated credentials, duplicates and self-grants. |
| Front desk | Open /assistant and identify all 14 organizers in Needs action. Combine principal, date and status filters. Exercise all nine row operations with valid booking states. Verify only the targeted personal booking changes. Inspect the actual week response for interval-only personal events. Test the unrelated organizer's ID on reads and writes. |
| Workspace | At each level test all allowed sections and direct navigation to restricted sections. Exercise edits and check which owner's data changed. Switch twice and return to self. Downgrade with a form open and submit. Verify denial, redirect and refreshed banner/menu. |
| Revocation | Remove, leave, lock, delete or disable with open sessions, queued deliveries and outstanding notification buttons. Verify no further delegated effects, stale views refresh, unrelated grants remain usable after individual revocation, and unlocking does not resurrect the grant. |
| Delivery | Sample every provider, including approved office redirect, rejected unapproved redirect and HTML response shown literally. Check event fields and answer filtering. Subscribe two assistants to one channel. Race signed-out links and a signed-in decision. Expect one state change and one attendee notice. Simulate transient failures and inspect three total attempts over ten minutes. |
| Digest and attribution | Choose different preferences for two principals. Advance across 07:00 in assistant zone including a DST boundary. Check one eligible digest with principal-local times. Act in both signed-in modes, remove the assistant, inspect the booking history, attendee mail and principal activity at the 90-day boundary. |
| Measurement | Count weekly activated grants, link/code shares among claims, daily successful inbox actions by assistant, and chat-origin confirmations divided by all confirmations. Compare median request-to-confirmation among confirmed requests for the same partner over equal pre/post periods. Target a 50% reduction. Inspect lifecycle and delivery outcome/status/latency events. Observe Northgate, Halvorsen & Bjerke and Lumen completing their specified journeys without coaching. |

### Pre-feature regression baseline

On disposable PostgreSQL 16 with the existing migrations applied, the existing confirmation-token route suite passed all 12 checks. The fresh-booking suite passed 39 checks covering ordinary bookings, requests and mail, with one existing TODO. Its Prismock fixture required generating the legacy Prisma client locally. Use separate Playwright browser contexts for principal and recipient, the Playwright clock for browser time and the Vitest clock for service time.

### Local delivery configuration and verification

Set `ASSISTANT_CHAT_ORIGINS` to a JSON object mapping each permitted origin (scheme, hostname and optional port) to an array of permitted connection IP addresses. Configure each redirect origin explicitly. The sample and live worker use the same allowlist. Set `CRON_SECRET` for the minute worker. To run the lifecycle-mail browser test, set `ASSISTANT_TEST_MAILBOX` to the disposable Mailpit HTTP origin.

The desktop browser tests exercised phone-code claim in separate sessions, alias-link claim through sign-in, the registration continuation URL, SMTP invitation, acceptance and removal, workspace switching, downgrade and return to self. These automated runs do not measure a person's onboarding time. The three uncoached partner observations and equal-period before/after confirmation samples require the partner beta. No partner observations or percentage reduction have been recorded.

On the disposable PostgreSQL instance, all 22 feature tests and all 24 proxy tests passed. The tests cover 14 organizers, all delegated booking commands, duplicate dispatch, stale permissions, concurrent decisions, delivery leasing, an approved redirect, both DST transitions and digest filtering. All five Playwright tests passed against the running web application and Mailpit, including a delegated decline that produced one attributed attendee message and a non-admin policy update that returned HTTP 401.

Prisma generation, Biome on changed TypeScript, the forced nine-job type-check and the optimized Next.js production build completed successfully. The post-change regression run matched the pre-feature baseline with 51 passing checks and one existing TODO.
