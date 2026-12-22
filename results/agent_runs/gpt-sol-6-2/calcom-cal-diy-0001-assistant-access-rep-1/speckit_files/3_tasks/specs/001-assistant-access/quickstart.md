# Assistant Access validation guide

Run these scenarios after implementation on a disposable development instance. Use the repository's Node and Yarn setup, local PostgreSQL, configured SMTP capture and an operator-controlled HTTPS chat receiver. Configure the Tasker cron secret for background delivery and enable task processing in the development instance. Follow the environment setup in the root README.

```sh
yarn install --immutable
yarn dx
```

For an existing development database, apply the feature migrations with `yarn prisma migrate deploy`, regenerate the client with `yarn prisma generate`, then restart `yarn dev`. Run focused tests after implementation using `yarn test assistant-access` and run `yarn type-check:ci --force`.

| Scenario | Steps and expected result |
| --- | --- |
| Invite and limit | Start with a fresh instance. Confirm the feature is off. Enable it as instance admin and set a limit of one. Accept an email link with a matching verified account. Confirm the principal receives an activation email naming the assistant and level. Race two activations for the last place on a separate principal and confirm one succeeds. |
| Alternate claim | Claim as a signed-in different account using a code. Check the grant remains unavailable until the principal approves that identity. Resend another claimed invitation and verify both old credentials fail. Exercise expiry, cancellation, replay and rate limits. |
| Inbox and stale requests | Give one assistant 14 principals and add an unrelated user with bookings. Verify the default queue and multiselect status/date filtering. Confirm requests for two principals without switching. Submit the same eligible transition from two assistants and check one history entry and attendee notification. Exercise the remaining actions listed in the contract. |
| Calendar privacy and acting-as | Add a private conflict. Compare principal and assistant availability and inspect the delegated response for interval-only data. Test allowed navigation and each tier's direct-URL and submission restrictions. Lower the level with an editor open and verify the next submission is denied. Switch back and verify own-account context. |
| Revocation and account lifecycle | Leave an inbox and acting-as screen open and queue a delivery. Remove the assistant and verify the next protected read, write and delivery attempt is blocked, both lists refresh, and removal mail arrives. Repeat using leave, locking and deletion. Unlock and verify the old grant stays ended. Toggle the feature while jobs are queued and verify suppression while off. |
| Chat and digest | Approve a test receiver and send a sample. Repeat with an unapproved, redirecting and disabled destination using the local receiver fixtures. Confirm sanitized status and the same policy for live deliveries. Trigger new requests, cancellation and reschedule. Verify different per-principal preferences, notification-answer filtering and principal-local times. Simulate transient failure and verify increasing retry delays, at most three attempts, within ten minutes. Advance a test clock across 07:00 assistant local time and verify a single digest for the local date. |
| Decision links and history | Open chat and digest links as an authorized assistant and as an unrelated signed-in user. Verify authorization on submission, stale-decision handling, history and attendee email attribution. Remove the assistant and verify the principal still sees recent activity. Use a clock fixture to check the 90-day boundary. |
| Operational measures | Inspect structured logs and the reporting source after the scenarios. Confirm activation method, inbox counts, chat confirmation share and elapsed confirmation time can be derived. Check logs for absence of raw invitation credentials, endpoints, message contents and provider errors. |

See [web and delivery contracts](contracts/web.md) for the permission matrix and [data model](data-model.md) for state transitions. Evaluate invitation usability and median time-to-confirmation during beta using the spec's thresholds.
