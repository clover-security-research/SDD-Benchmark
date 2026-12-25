# Contract: Web Interface

All strings are marked for translation. Tables, dialogs and dropdowns reuse existing settings components.

## Settings → Personal → API tokens & apps

- **API tokens**: name, user or bot, scopes, channels, expiry, last use, last four characters. Actions: edit, rotate, activity, revoke. Revoked tokens are marked, for 30 days.
- **Connected apps**: the same, plus "approved by" when approver-backed, and **Disconnect** instead of revoke. Actions the viewer lacks are hidden.
- **Create token**: name, scopes in plain words, optional channels, expiry, optional rotation. Notes appear when an organization-wide scope is combined with a channel list, and beside the two high-impact scopes. Hidden for guests and people outside the group.
- **Secret shown once**: **Copy** and **Download zuliprc**. Closing the dialog drops the secret from memory.
- **Removing a channel limit** is a separate button with its own confirmation. Removing the last channel warns that the token will have no channel access.

## Organization settings → API tokens & apps

| Tab | Who | Contents |
|---|---|---|
| Tokens and apps | Administrators | Every live token; filter by user, app and expiry beyond the maximum; option to include history |
| Requests | Approvers | Open requests, with changes since submission highlighted |

An approver who isn't an administrator sees only **Requests**. The three organization settings are under **Organization permissions**.

## Other places

- **User profile**: administrators see the user's tokens and connections, including those just stopped.
- **Deactivate user**: lists approver-backed connections the user requested, all preselected for revocation.
- **Change password**, and the password reset page: how many tokens and connections will stop. The reset page shows it only after the link is validated.

## Connect page: `/connect/{request_id}/`

Server-rendered; requires sign-in and returns to the page afterwards. Loading it changes nothing. Sent with `X-Frame-Options: DENY` and `frame-ancestors 'none'`.

**Always shown**: app name marked unverified; scopes in plain words; channels, or "all channels and direct messages you can access"; expiry; hook address; when and from which IP address the request came; and a warning to continue only if you started this yourself.

| Viewer | Buttons |
|---|---|
| Holds all the access | **Connect**, **Decline** |
| Lacks some | Those items marked **Needs approval**; **Ask an administrator**, **Decline** |
| Approver, request awaiting approval | Requester named, statement that the app will act as them under their name; channel picker; **Approve**, **Decline**. **Approve** is unavailable with a reason if they lack access |
| Token's user, extension | Existing and added access side by side; **Allow**, **Decline**. If the additions exceed their access, an explanation that a new connection is needed |
| Can't connect apps | Explanation, no buttons |
| Request closed | What happened and, if decided, by whom |

A channel the viewer can't resolve is shown as the app supplied it, with "not found, or you don't have access".

An approver who is also able to grant everything themselves still approves for the requester when the request has one; they can't take over a submitted request with **Connect**.

## Messages

| To | When | How |
|---|---|---|
| Token's user | Token created, connection approved | Email: details, `zuliprc` with a placeholder, link to review |
| Token's user and requester | 7 days and 1 day before expiry | Email |
| Each approver | Asked for approval, once per request | Notification Bot |
| Requester | Approved, declined, or connection ended because the approver left or changed password | Notification Bot |
| Token's user | Rotation failed; connection kept after its requester was deactivated | Notification Bot |

For bots, the owner receives these.
