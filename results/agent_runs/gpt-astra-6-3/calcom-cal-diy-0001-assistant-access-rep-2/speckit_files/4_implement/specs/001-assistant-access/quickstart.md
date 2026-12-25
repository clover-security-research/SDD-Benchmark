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

## Implementation validation — 2026-12-24

The unattended run authorized the schema and package changes for this feature. Keep the instance switch off until the pilot gates pass. The feature uses the existing admin/settings route groups, standalone HTML route handlers for fragment pages, and database triggers to cover all booking and account writers. Minute dispatch uses five authenticated ticks per scheduled workflow run. A scheduler with a guaranteed minute cadence is preferable for time-sensitive deployments.

For the integration suite set `ASSISTANT_TEST_DB=1` only against a disposable database. Run the suites serially because lifecycle scenarios toggle the global flag. Set `ASSISTANT_SMTP=1` with a capture-only SMTP server and `ASSISTANT_HTTPS` to an approved private test receiver with a trusted certificate, a same-origin 307 at `/redirect` returning `POST test`, and a loopback redirect at `/blocked`. Run `TZ=UTC yarn test assistant-access --no-file-parallelism`. Use separate browser contexts for assistant and owner.

| Criterion | Evidence | Release status |
| --- | --- | --- |
| SC-001 | Automated invitation, resend and code acceptance exercised. No timed principal cohort. | Pending pilot |
| SC-002 | Chromium resolved 14 requests in one signed-in session with zero switches. PostgreSQL fixtures excluded personal and unrelated bookings. | Passed locally |
| SC-003 | Fixture reporting checks the missing baseline indicator. Four matched weeks on both sides of rollout are unavailable. | Pending pilot |
| SC-004 | Local checks covered owner isolation, stale revisions, cap and ceiling, interval projection, account lock, downgrade, and disable/resume. Live provider and exhaustive route review remain outstanding. | Pending beta review |
| SC-005 | Automated checks distinguish shared decisions and acting ownership. No principal attribution interviews. | Pending pilot |
| SC-006 | Browser automation exercised code and link joins. No unaided assistant cohort. | Pending pilot |

Do not extrapolate synthetic results to the three beta customers. Keep general availability gated on the measured thresholds. Roll back by disabling Assistant Access in Features. The database suppresses queued deliveries, invalidates decision links and resets digest boundaries. On re-enable check that only fresh events dispatch and that terminated grants stay closed.
