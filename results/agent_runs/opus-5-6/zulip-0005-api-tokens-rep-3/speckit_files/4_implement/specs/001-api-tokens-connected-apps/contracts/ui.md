# Contract: User Interface

Everything is hidden when `server_api_tokens_enabled` is false. App names are always escaped text. All strings are translated.

## Personal settings → API tokens & apps

- **Tokens**: own tokens, then each owned bot's. Name, scopes, channels, expiry, last use, `zt_…abcd`. Actions follow `permitted_actions`.
- **Connected apps**: connections the user holds or requested, for example "Fleet Dashboard — approved by Leo Park".
- **Create a token**: name; for (me or a bot); scopes in plain words; "All channels, including direct messages" or "Only these channels"; expiry of 7, 30, 90 (default) or 365 days or a date, with choices over the organization maximum disabled and explained; optional rotation. Notes when the chosen scopes are not constrained by the channel limit.
- **Secret shown once**: **Copy**, **Download zuliprc**, and a warning that it cannot be shown again.
- **Edit**: removing the last channel says the token will have no channel access. Removing the limit is a separate, confirmed action.
- **Activity**: lifecycle and usage sample.
- Guests and people not allowed to create tokens see their existing entries and an explanation instead of the button.

## `/connect/app/<id>`

Always shown before any button: app name with "Zulip has not verified this app"; the verification code, with "Continue only if you started this and the code matches"; scopes in plain words; channels, or "Not limited to channels: includes your direct messages"; expiry (editable by whoever approves); delivery address if any.

| Viewer | Buttons |
|---|---|
| Holds all the access | **Connect**, Cancel |
| Lacks some; channel list present where needed | Items marked **Needs approval**; **Ask an administrator** |
| Lacks some; content scopes without a channel list | None; explains that the app must request specific channels |
| Approver holding all the access | **Approve**, **Decline**, with "This app will act as you. Messages it sends will appear to come from you, *name*." and the requester's name |
| Approver lacking some | **Decline** only; what is missing, and that approving never grants channel access |
| Guest, or not allowed to create tokens | None; explains why |
| Anyone else, once tied to a user | "This request belongs to someone else", with no details |

If the request changes, the page shows the new version with additions and removals labeled in text, not only by color, and needs a new click. Expired, declined and decided requests show their outcome.

## Organization settings → API tokens & apps

- **Tokens** (administrators): all tokens, with filters for live or ended, user, and exceeding the maximum lifetime; revoke; activity.
- **Requests** (approvers): open requests, linking to the page above.
- **Settings**: who can create, who can approve (owners), maximum lifetime.

## Elsewhere

- **User profile → Tokens** (administrators): live and ended tokens owned and connections requested, for deactivated users too.
- **Change password**, and the reset page: "*N* tokens and connected apps will stop working", when *N* > 0.
- The deactivation dialog states how many tokens and connections will end.
- "API key" becomes "Full access key" at general availability.

## Messages

- **Email**: receipt (with a `zuliprc` template containing `<your token secret>`), 7-day and 1-day reminders. For bot tokens, to the owner.
- **Notification Bot**: approval needed, approved, declined, not issued, rotation failed, connection ended by someone's password change or deactivation. App names use a code span with backticks handled, so that they cannot format, link or mention.
