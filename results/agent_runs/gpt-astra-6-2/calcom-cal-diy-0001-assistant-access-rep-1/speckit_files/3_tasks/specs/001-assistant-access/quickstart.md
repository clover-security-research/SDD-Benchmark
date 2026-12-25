# Validate Assistant Access

Run these scenarios after implementation against a disposable Cal.diy instance. Use a local PostgreSQL database, captured SMTP, a controlled HTTPS chat receiver with redirect and retry fixtures, a connected test calendar, and the self-hosted task worker and digest scheduler. Follow the root README for Node, Corepack, Yarn and environment setup. Configure the local database URLs, instance URL, authentication/encryption secrets, email sender and cron authentication before starting.

```bash
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

Open the instance in separate browser profiles for the admin, principal and two assistants. Prepare personal event types requiring confirmation, upcoming bookings, cancellations and a provider event with recognizable private text. Use the [interface contracts](contracts/assistant-access.md) for expected inputs, fields and permissions, and the [data model](data-model.md) for state assertions.

| Exercise | Procedure and observable result |
| --- | --- |
| Rollout and capacity | Check default-off navigation and direct requests. Enable in Admin → Features, set limit one and Bookings ceiling. A pending invite reserves the only place. Higher grants fail. Lower a ceiling during an active session and verify the next read/write reflects it |
| Both invitation paths | Open an email signed out, sign up with a different email and finish joining. Check principal email for actual identity and level. Time a phone join from signed-in code entry to inbox, targeting under a minute. Exercise a leading-zero fixture, resend, cancellation, expiry at 14 days, self-join, duplicate pair and throttled invalid attempts. Race link and code in two profiles and verify exactly one grant |
| Reception | Assign fourteen principals to each receptionist plus an unrelated fifteenth calendar. Seed mixed booking states. Verify default all/Needs action, owner name/avatar, combined filters and 30-day cancellation cutoff. Confirm one request and propose a different time for another owner inline without switching. Exercise every remaining booking action and compare fields, validation and attendee effects with the organizer flow |
| Calendar and acting mode | Compare each delegated week with the principal's Troubleshooter. Inspect rendered UI and network JSON for absence of private event details. At each level traverse sidebar, direct URLs and protected procedures. At Full change event duration/buffer and conflict selection. Verify writes on the intended principal only. Switch A → B → self while another tab stays on A. Check banner and cache isolation |
| End access | With A's booking open and a retry queued, edit label/level, then revoke in another profile. Verify the next action and dispatch are refused, choices refresh, removal email arrives, B and personal access still work. Repeat access checks for leave, lock, deletion and feature shutdown. Show identified former-assistant history within 90 days solely to A |
| Chat and email | Sample all seven formats. Allow a controlled internal destination and redirect, inspect final status and inert diagnostic text. Verify denied redirect produces no outbound request to that hop. Trigger each event kind, induce transient failures under a controlled clock and count at most three attempts over ten minutes. Inspect messages for eligible questions and principal-local time. Disable an event and revoke a grant before a retry and before 07:00. Check one local digest from the instance sender, excluding ineligible entries, across a DST boundary |
| Concurrent decisions | Open one shared request as two identified assistants and send opposing decisions together. Verify one transition, one set of attendee effects and correct attribution. A forwarded link in a signed-out browser and a link preview leave it pending. Repeat with digest, inbox and acting mode, checking both names in history and attendee email |
| Reporting | Seed known joins, channels, actor IDs, request and decision timestamps in matched partner windows. Reconcile weekly counts, join shares, daily inbox actions, chat share and median reduction with the definitions in research.md. Verify delivery latency/status is visible to operators and logs omit invitation and destination secrets |

## Focused checks

From the repository root, run the feature tests added during implementation and the existing booking confirmation browser regression. Run type checking before pushing.

```bash
TZ=UTC yarn test packages/features/assistant-access
yarn e2e booking-confirm-reject.e2e.ts
yarn type-check:ci --force
```
