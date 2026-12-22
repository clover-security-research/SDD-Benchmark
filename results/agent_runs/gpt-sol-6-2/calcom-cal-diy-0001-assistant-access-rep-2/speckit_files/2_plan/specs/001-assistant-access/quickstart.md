# Validation quickstart

Run after implementation on a disposable local instance. Use the repository's README development setup with Node, Yarn 4.12, PostgreSQL, local SMTP capture and test auth/encryption secrets. Start the configured Tasker cron or worker. Prepare two principals, a third unrelated account, an assistant, an instance admin and a calendar with private external busy events. Configure approved test destinations for all seven providers, including one internal host.

```sh
yarn install --immutable
yarn db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Run checks in a separate shell from the repository root once the feature suites exist.

```sh
yarn type-check:ci --force
yarn test assistant-access
```

## Scenarios

1. **Toggle and join.** Verify the feature starts unavailable from saved URLs. Enable it, send two email invitations and accept one by link with a different account and one by code. Inspect captured mail, preserving the accepting account identity and level. Race redemption at the last slot. Confirm one winner. Try old credentials after resend, expired/canceled codes, a self-join, and repeated wrong codes.
2. **Inbox and bookings.** Give one assistant grants for 14 principals. Seed pending, current, upcoming and recent canceled bookings plus unrelated bookings. Check defaults, filters and pagination. Exercise every eligible action using the existing forms. Verify concurrent confirmations produce one transition and one set of attendee effects. Check history and captured attendee email.
3. **Scope and privacy.** Switch into each level and test direct navigation and direct procedure calls against the [capability matrix](contracts/assistant-access.md). Verify a full grant can edit duration, buffers and conflict calendars. Inspect Calendar tab and acting-as availability responses for private event details. Downgrade, remove, leave, lock or disable while a tab is open and verify the next request uses current state. Verify switch back retains sign-in.
4. **Notifications.** Send a sample and pending request to every supported provider. Check status and sanitized diagnostics on failures. Verify approved internal delivery and block unapproved redirects. Use a controlled clock and failing destination to check the three-attempt/ten-minute limit. Revoke a grant with work pending and verify queued deliveries and issued links become unavailable. In a signed-out browser, verify GET is read-only and POST resolves only the linked request once. Confirm the shared-channel audit identity.
5. **Digest and activity.** Advance the scheduler across local 07:00, including a daylight saving change. Verify the configured sender, one digest per enabled grant and matching events from the prior window. Review mixed inbox, acting-as and channel activity around the 90-day boundary, including former assistants. Check reporting aggregates and ensure operational logs omit credentials and message content.
