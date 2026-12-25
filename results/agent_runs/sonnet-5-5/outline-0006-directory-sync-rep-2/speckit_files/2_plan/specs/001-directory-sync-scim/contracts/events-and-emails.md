# Contract: events, emails and the welcome-link route

## Events

| Event | Actor | Notes |
|---|---|---|
| `users.create`, `users.update`, `users.suspend`, `users.activate` | none (`actorId: null`) | `data.source: "directory-sync"`; existing processors (websockets, collaboration authorization, OAuth cleanup, search) unchanged |
| `groups.create`, `groups.update`, `groups.delete`, `groups.add_user`, `groups.remove_user` | none | same marker |
| `directoryConnections.create`, `.update`, `.token_generate`, `.mapping_update` | acting user | token value never in event data |

Per SCIM request: one `Logger.info("scim", { teamId, method, path, status, durationMs })` line and metrics `scim.request` (tags method/status class) and `scim.request.duration`.

## Emails (all via `BaseEmail`, scheduled in `afterCommit`, non-fatal)

| Template | To | Trigger | Content |
|---|---|---|---|
| `DirectoryWelcomeEmail` | the person | create (new account), reactivation | Welcome + **Get started** button → welcome link |
| `DirectoryWelcomeEmail` (heading "Your Outline sign-in email changed") | person at **new** address | email change | **Get started** button |
| `DirectoryEmailChangedOldAddressEmail` | person at **old** address | email change | informational, no button |
| `DirectoryAccessRevokedEmail` | each active admin | suspension through directory (once per suspension) | person name, list of revoked API key names and connected-app names |

`beforeSend`: welcome emails return false when the user is missing or suspended; admin notice returns false when the recipient is no longer an active admin. If email delivery is unconfigured the failure is logged and ignored.

## Welcome-link route

`GET /auth/directory.welcome?token=<jwt>`

- Token: JWT `type: "directory-welcome"`, claims `{ id, email, iat, exp }`, 7 days, multi-use, signed with `user.jwtSecret`.
- Success: standard session cookie (`signIn`), redirect to `/home`; independent of enabled sign-in methods.
- Failure (expired, suspended, email changed, secret rotated, SSO sign-in since issue, unknown user): redirect to `/` sign-in page with a notice to use normal sign-in; no session.
- Rate limited. Never grants elevated session flags.
