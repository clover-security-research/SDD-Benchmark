# Contract: User interface surfaces

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [../plan.md](../plan.md)

These are the user-visible surfaces and the states each must handle. Every
surface must be checked against `.claude/rules/ui-testing.md` (light and dark
themes, narrow widths, long names, translations, empty states) with the
`/visual-test` skill. All surfaces are hidden when `server_api_tokens_enabled`
is false.

## Personal settings → API tokens (`#settings/api-tokens`)

- **Tabs**: **Tokens** and **Connected apps**.
- **Tokens list** (`ListWidget`), with columns:
  - name
  - kind (personal or bot name)
  - scopes (pills)
  - channels (or "All channels")
  - expiry (relative, with a warning when within 7 days)
  - last used
  - `…a9Fq` (last 4 characters)
  - actions: Edit, Rotate, Activity, Revoke

  The empty state reads "You have no API tokens."
- **Create token** modal (`dialog_widget`):
  - name (≤ 60)
  - for bot owners: a "For" dropdown (myself or an owned bot)
  - scope checkboxes with plain-language descriptions
  - "Limit to channels" toggle and channel pills; only channels the user can
    access are selectable
  - expiry select (7/30/90/365 days, or a date), with options above the realm
    maximum disabled and a "Your organization allows at most N days" hint
  - "Rotate automatically every N days", with an optional hook URL and a
    **Send test delivery** button
- **Secret modal**, shown once after create, rotate or enable-rotation:
  - the secret in a read-only field
  - **Copy**
  - **Download zuliprc**
  - the signing secret when applicable
  - a warning: "You won't be able to see this again."

  Closing it needs explicit confirmation.
- **Connected apps** tab:
  - lists connection tokens where the user is the token's user or the requester
  - shows "approved by <approver>" when relevant
  - requesters of approver-backed connections see **Disconnect** only
  - an approver-backed connection whose approver lost access shows
    "Needs reconnecting"
- **Account & privacy**: the existing "API key" UI is relabelled
  **Full access key**, with a short explanation and a link to API tokens. Its
  behaviour is unchanged.
- Hidden for guests and for users outside `can_create_api_tokens_group`. The
  Connected apps tab stays visible so a user can disconnect.

## Organization settings → API tokens (`#organization/api-tokens`, admins)

- **Tokens** tab:
  - every active token and connection, with owner, requester, approver, scopes,
    channels, expiry and last used
  - filters by user and kind
  - Revoke and Activity actions
  - a "Show recently revoked" toggle (90 days)
- **Requests** tab (members of `can_approve_api_connections_group`):
  - pending `needs_approval` requests, showing app name (unverified),
    requester, scopes, channels, expiry, hook URL and age
  - **Approve**: a confirmation that says "This token will act as you, with your
    access", plus an optional earlier expiry
  - **Decline**
  - stale-version errors re-render the request with an "This request was
    changed by the app" banner

## Organization settings → Organization permissions

- "Who can create API tokens": a group-setting pill input.
- "Who can approve app connections": a group-setting pill input, disabled for
  non-owners.
- "Maximum API token lifetime": a dropdown (No limit, 30, 90, 180, 365 days).

## User profile → Manage user (admins)

- An "API tokens and connected apps" list for the user, with a Revoke action.
- Shown for deactivated users too (US5-4).

## Bots

Personal settings → Bots: each owned bot gets a **Tokens** action that opens the
create modal with "For: <bot>" preselected.

## Connect page (`/connect/{request_id}`, server-rendered)

- Requires login and the matching realm.
- **States**:
  - can connect: a **Connect** button
  - needs approval: per-item **Needs approval** badges and an
    **Ask an administrator** button
  - awaiting approval
  - approved ("Return to the app")
  - declined
  - expired or invalid
  - guest ("Not available for guests")
  - feature disabled
- Always visible:
  - "This name was provided by the app and has not been verified by Zulip."
  - scope descriptions
  - channels
  - expiry
  - hook URL, when present
- The version is in a hidden field. A stale version re-renders with a "This
  request was updated" notice.
