# Contract: Welcome Sign-in Link and Directory Emails

## `GET /auth/directory.welcome?token=<jwt>`

Router file: `server/routes/auth/directoryWelcome.ts`, registered in `server/routes/auth/index.ts`.

| Step | Behavior |
|---|---|
| 1. First hit without `follow=true` | Render the same client-side auto-POST redirect page the email sign-in callback uses. This keeps link scanners and prefetchers from acting on the link. |
| 2. `follow=true` | Verify the token with `getUserForDirectoryWelcomeToken` (see [data-model.md §8](../data-model.md#8-welcome-sign-in-link-no-table)). |
| 3a. Valid | `signIn(ctx, "directory", { user, team, isNewTeam: false, client }, { recordSignIn: false })` sets the session cookie, or the transfer token on a cloud subdomain or desktop. It records a `users.signin` event with `service: "directory"` and redirects to the home page (default collection, else `/home`). This works even when `team.guestSignin` is false (SSO-only). |
| 3b. Invalid: expired, suspended, email changed, already signed in regularly, bad signature, or unknown user | Redirect to `{team.url}/?notice=welcome-link-expired`. The client shows "This link is no longer valid. Sign in to continue." above the normal sign-in options. No other detail is given. |

**Reuse**: any number of times on any device within 7 days, while the conditions hold (FR-030).

**Rate limit**: `RateLimiterStrategy.TenPerMinute` per IP.

## Email templates (`server/emails/templates/`)

| Template | Recipient | Trigger | Button |
|---|---|---|---|
| `DirectoryWelcomeEmail` | The provisioned person | Directory creates the account, or reactivates a directory-suspended account (FR-029) | **Get started**. This is the welcome link if the person never signed in, otherwise `team.url` (FR-032). |
| `DirectoryEmailChangedEmail` ("Your Outline sign-in email changed") | The **new** address | Directory changes the email (FR-017) | The welcome link only if the person never signed in, otherwise `team.url` |
| `EmailUpdatedEmail` (existing) | The **previous** address | Existing `UserUpdatedProcessor` on `users.update` with an email change | None (notice only) |
| `DirectoryIntegrationsAffectedEmail` | Each active workspace admin | Directory suspends a person who owns API keys or OAuth authorizations (FR-020) | Link to **Settings → API** / **Applications**. The body lists key names with last4, and app names. |

All templates:
- use the workspace's usual sender (`BaseEmail`).
- reload the recipient in `beforeSend` and return `false` if the person is now suspended or deleted. Admin notices check that the admin is still an active admin.
- are scheduled from `afterCommit`.
