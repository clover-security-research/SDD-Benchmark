# Contract: Web Interface

All screens are hidden when `server_api_tokens_enabled` is false. Text is translated, and app names are always escaped as plain text.

## Settings → Personal → API tokens & apps

Hash `#settings/api-tokens`. Guests do not see it.

- **API tokens**: the user's tokens and their bots' tokens, with name, last four characters, scopes, channels, expiry and last use. Actions: rename, edit, rotate, view activity, revoke.
- **Connected apps**: connections the user owns or requested, with "Approved by…". Requesters of elevated connections see rename, disconnect, and rotate when there is a hook.
- **Full access key**: the existing key dialog, moved here when the name changes at GA. Until then it stays in **Account & privacy**.
- Tokens past a lowered maximum lifetime are marked.

**Create token**: name, for me or one of my bots, scopes with plain descriptions, channel limit, expiry (7, 30, 90, 365 days or a date), optional rotation. Shows the exact expiry time. When a channel limit is combined with `users:*` or `organization:manage`, it says those are not restricted by the channel list. Choosing a channel limit with no channels is allowed and labeled "No channels".

**Secret shown once**: Copy, Download zuliprc, and a statement that it cannot be shown again.

**Rotate**: the default keeps the old secret for 24 hours. "The old secret leaked" ends it now.

## Organization settings → API tokens & apps

Hash `#organization/api-tokens`. Administrators see **Tokens** (all, with a filter for inactive ones) and can view activity and revoke. Approvers see **Requests**, even when they are not administrators.

The two groups and the maximum lifetime are in **Organization permissions**. The approver group is read-only for administrators who are not owners.

## Connection screen

Hash `#connect-app/<request_id>`, reached from `/connect/<request_id>`.

| Situation | Primary button | Notes |
|---|---|---|
| All access held | **Connect** | "Fleet Dashboard will act as you" |
| Some access missing | **Ask an administrator** | Missing items marked **Needs approval** |
| Waiting for approval | None | Shows status; can be withdrawn by declining |
| Changed since shown | **Connect** again | Added and removed items marked |
| Taken, declined, expired | None | States the outcome |
| Guest, or not in the creation group | None | "You can't connect apps in this organization" |

It always shows: app name marked "Not verified by Zulip", scopes in plain words, channels, exact expiry, rotation hook and interval, and "Continue only if you started this connection yourself." No key press or page load can approve; focus does not start on **Connect**.

An approver's review adds the requester and "The app will act as you, and its messages will appear to come from you."

## Other places

- **User profile**, administrators only: tokens and connections owned or requested, including those ended by deactivation.
- **Deactivate user** dialog: how many tokens will be revoked.
- **Change password** and password reset pages: a warning when the user has active tokens.

## Checks before merging

Follow `.claude/rules/ui-testing.md`: light and dark themes, narrow windows, long names, keyboard use, and empty states.
