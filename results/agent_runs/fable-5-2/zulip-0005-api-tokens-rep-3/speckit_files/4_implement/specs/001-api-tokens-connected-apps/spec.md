# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs — and nothing more." (Approved for build, design review 2026-12-04. Beta target 2027-03-15, GA 2027-05-24.)

## User Scenarios & Testing *(mandatory)*

Terms used throughout:

- **Token**: a credential, separate from the existing per-user API key, that carries a set of scopes, an optional channel limit and an expiry.
- **Token's user**: the one user (human or bot) a token belongs to. Everything done with the token is done as that user.
- **Full access key**: the existing per-user API key. It is unchanged by this feature.
- **Connection** (connected app): a token that was issued to an app through a connection request rather than created by hand.
- **Requester**: the signed-in user who opened an app's connect link and acted on it.
- **Approver**: a user allowed to review connection requests that need access the requester does not have.
- **Administrator-approved connection**: a connection whose token's user is the approver rather than the requester.
- **Message content**: messages and everything derived from them — topic names, edit history, reactions, read receipts, files attached to them, and real-time events about any of these.

### User Story 1 - Create a personal token with limited access (Priority: P1)

A member wants a script to read messages without handing it the key that can do everything they can do. In their personal settings, under "API tokens & apps", they create a token: they name it, pick the scopes it needs and an expiry. The secret is shown once, with buttons to copy it or download a ready-made configuration file. The script uses the secret exactly where it would have used an API key. It can do what its scopes allow and nothing else; when the token expires or the member revokes it, it stops working, and nothing else the member uses is affected.

**Why this priority**: This is the core of the feature and the most requested capability (scoped, expiring keys). Every other story builds on a token that carries scopes and an expiry.

**Independent Test**: Create a token with only `messages:read`, use it to fetch messages (succeeds) and to send a message (refused), then revoke it and confirm the next request fails while the Full access key still works.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, the `messages:read` scope and a 30-day expiry, **Then** the secret is displayed once with Copy and Download options, and the token appears in their list with its name, scopes, expiry and the last four characters of the secret.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused and no message is sent.
3. **Given** a token whose secret was closed without being copied, **When** the member returns to the list, **Then** the secret cannot be viewed anywhere, and the only way forward is to rotate or replace the token.
4. **Given** a token that has passed its expiry, **When** it is used, **Then** the response is the same as for a wrong API key.
5. **Given** a member who revokes one of three tokens, **When** the other two tokens and the Full access key are used, **Then** they keep working.
6. **Given** a token with the `users:manage` scope belonging to a member who is not an administrator, **When** it is used to deactivate a user, **Then** the request is refused exactly as it would be for that member in the web app.
7. **Given** a guest, **When** they open their settings or call the token-creation operation, **Then** they cannot create a token, whatever the organization's permission setting says.
8. **Given** a member who already has 50 active tokens, **When** they try to create another, **Then** creation is refused with a message explaining the limit.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A project lead creates a token for a contractor's reporting tool: read-only, limited to `#proj-acme` and `#proj-acme-builds`, expiring on the contract end date. A CI maintainer creates a token for a bot that may only post to `#builds`. A channel-limited token reads and posts only in its listed channels, never sees direct messages, and receives new messages from its channels live. If the secret leaks, what is exposed is those channels and nothing more.

**Why this priority**: Channel limits are the second half of least privilege and the primary ask of three of the four design partners. A limit that can be bypassed is worse than none, so it ships with the token itself.

**Independent Test**: Create a token limited to one channel; confirm it can read and send there, that every attempt to reach message content in other channels or direct messages fails, and that its live event stream delivers only that channel's messages regardless of what the client asks for.

**Acceptance Scenarios**:

1. **Given** a token with `messages:read` limited to `#proj-acme`, **When** it fetches or searches messages, **Then** only messages in `#proj-acme` are returned, and no direct messages.
2. **Given** the same token, **When** it requests a specific message, its edit history, its reactions or a file attached to it, and that message is in another channel or a direct message, **Then** the request is refused in the same way as for a message that does not exist.
3. **Given** a token with `messages:send` limited to `#builds`, **When** it sends to `#general`, to a direct message, or through an incoming webhook address aimed at another channel or at a user, **Then** nothing is sent.
4. **Given** a channel-limited token that opens a live event stream without asking for any filter, **When** messages arrive in other channels and in the user's direct messages, **Then** none of them, and no events about them, reach the token.
5. **Given** a token limited to two channels, **When** its owner removes one of them, **Then** the very next request — including an already-open live event stream — no longer returns content from the removed channel.
6. **Given** a token limited to a private channel, **When** the token's user later loses access to that channel, **Then** the token can no longer read or post there.
7. **Given** a member creating or editing a token, **When** they try to add a channel they cannot access, **Then** the change is refused.
8. **Given** a channel-limited token with `messages:manage`, **When** it tries to move a message into or out of its listed channels from or to any other channel, **Then** the request is refused.

---

### User Story 3 - Connect an app without copying a key (Priority: P2)

An app wants to call the API on a user's behalf. It asks the organization for the access it needs and shows the user a connect link. The user signs in if needed and sees a connection screen: the app's name, each requested scope in plain words, the channels, the expiry, and where rotated secrets would be sent. They click **Connect**; the app, which has been waiting, receives its token. The connection appears in the user's Connected apps list, where they can rename, rotate or disconnect it.

**Why this priority**: Removes key-pasting for the common case and is the foundation for the approval and expansion flows, but personal tokens already deliver the security value without it.

**Independent Test**: Start a connection request as an app, open the link as a member, click Connect, and confirm the app receives a working token exactly once, limited to what the screen showed.

**Acceptance Scenarios**:

1. **Given** an app that starts a connection request, **When** nobody has acted on it, **Then** the app's checks report that it is still pending and no access exists.
2. **Given** a signed-in member viewing a request that is entirely within their own access, **When** they click Connect, **Then** the app's next check receives the token, and every later check reports that it was already claimed, without the secret.
3. **Given** a connection screen, **When** it is shown, **Then** it states that the app's name is supplied by the app and has not been verified, and that the user should only continue if they started this connection themselves.
4. **Given** a request the app changed after the user loaded the screen, **When** the user clicks Connect, **Then** nothing is granted and the user is shown the updated request to review.
5. **Given** a pending request, **When** 24 hours pass without a user acting on it, **Then** it expires and can no longer be approved or claimed.
6. **Given** a user who is not signed in, **When** they open a connect link, **Then** they are asked to sign in and are then taken to the connection screen.
7. **Given** a guest, **When** they open a connect link, **Then** they are told they cannot connect apps and no request is forwarded to anyone.
8. **Given** a connected app, **When** its user clicks Disconnect, **Then** the token stops working immediately and the connection disappears from every list.

---

### User Story 4 - Administrators see and control every token (Priority: P2)

An administrator opens "API tokens & apps" in organization settings and sees every token and connected app in the organization: whose it is, who requested and approved it, its scopes and channels, when it was last used, and what it has been doing. They can revoke any of them. They can set a maximum token lifetime. When someone leaves and is deactivated, their tokens stop at once, and the administrator can see on that person's profile what they had, so the team can reconnect it under someone else.

**Why this priority**: Security teams are blocking rollouts for lack of this visibility. It depends on tokens existing, but not on the connection flows.

**Independent Test**: As an administrator, list all tokens, open one's activity, revoke it, set a 90-day maximum lifetime, then deactivate a user and confirm their tokens stop and remain listed on their profile.

**Acceptance Scenarios**:

1. **Given** several users with tokens and connections, **When** an administrator opens the organization page, **Then** every one is listed with its owner, requester, approver, scopes, channels, expiry and last use — and no secret.
2. **Given** any token, **When** an administrator revokes it, **Then** it stops working on the next request and its owner is told.
3. **Given** an administrator viewing another user's token, **When** they look for a way to rotate it or see its secret, **Then** none exists.
4. **Given** a maximum lifetime of 90 days, **When** anyone creates a token, edits an expiry or approves a connection, **Then** the expiry cannot be more than 90 days away.
5. **Given** a user with tokens and connections, **When** an administrator deactivates them, **Then** all tokens belonging to them and all connections they requested stop working immediately, and the administrator sees the list on the user's profile.
6. **Given** a user who changes their password, **When** any token belonging to them is used afterwards, **Then** it is refused.
7. **Given** a token that was revoked or disconnected, **When** an administrator reviews the organization's token history, **Then** the record of who created, approved, changed and revoked it is still there.
8. **Given** a token's Activity, **When** it is viewed by its owner or an administrator, **Then** it shows its lifecycle events and a sampled list of the operations it called, with the addresses they came from.

---

### User Story 5 - Ask an administrator when an app needs more (Priority: P3)

An app needs access the person connecting it does not have. On the connection screen those scopes or channels are marked **Needs approval** and the button reads **Ask an administrator**. Approvers are notified by direct message, review the request in the Requests tab and approve or decline it. On approval the app receives its token and the requester is told; the connection shows in the requester's list as approved by that person.

**Why this priority**: Unblocks apps for organizations with central IT approval, but it is the most security-sensitive flow and only matters once the basic connection flow exists.

**Independent Test**: As a member, open a request that includes a scope the member lacks; ask an administrator; approve as an approver; confirm the app receives a token that does exactly what was approved and nothing more, and that both people and the administrators can see the connection and who approved it.

**Acceptance Scenarios**:

1. **Given** a request that includes a scope or channel the signed-in member cannot grant, **When** they view it, **Then** those items are marked Needs approval and the only way to proceed is Ask an administrator.
2. **Given** a member who clicks Ask an administrator, **When** the request is forwarded, **Then** every approver receives a direct message naming the requester and the app with a link to review it, and the app name appears as plain text whatever characters it contains.
3. **Given** an approver reviewing a request, **When** the screen is shown, **Then** it states that the app will act under the approver's own name, lists every scope and channel, highlights scopes that give administrative control, and identifies the requester.
4. **Given** an approver who does not personally have every requested scope and channel, **When** they try to approve, **Then** approval is refused and the request stays open for another approver or to be declined.
5. **Given** a request for message scopes with no channel list, **When** it needs approval, **Then** it cannot be approved until it names the channels; an administrator-approved connection never reaches direct messages.
6. **Given** an approved request, **When** the app next checks, **Then** it receives the token; the requester receives a direct message; and the connection is listed for both the requester and the approver as approved by the approver.
7. **Given** a declined request, **When** the app next checks, **Then** it is told the request was declined and receives nothing; the requester receives a direct message.
8. **Given** an administrator-approved connection, **When** the requester tries to add a channel, extend the expiry or add a scope, **Then** the change is refused and must go through a new approval; renaming, rotating, removing channels, shortening the expiry and disconnecting are allowed.
9. **Given** an app that adds a scope to a request after the requester asked an administrator, **When** approvers look at the Requests tab, **Then** the request is no longer waiting for them until the requester has reviewed and re-submitted the changed version.

---

### User Story 6 - Rotate tokens automatically without downtime (Priority: P3)

A team wants Zulip credentials to rotate like every other credential they own. On a token or connection they turn on rotation every N days and enter the address of their secret store. On each rotation the new secret is delivered there, signed so the store can check it came from Zulip, and the old secret keeps working for 24 hours. **Send test delivery** lets them see how their store answers before relying on it.

**Why this priority**: Important to two design partners and to compliance-driven teams, but tokens are useful without it and it carries its own delivery and safety requirements.

**Independent Test**: Turn on 1-day rotation with a hook, send a test delivery, trigger a rotation, and confirm the hook receives a signed payload with the new secret, both secrets work for 24 hours, and only the new one works after that.

**Acceptance Scenarios**:

1. **Given** a token with rotation every 30 days and a hook, **When** a rotation is due, **Then** a new secret is created, delivered to the hook with a signature, and the previous secret remains valid for 24 hours and then stops.
2. **Given** someone turning rotation on, **When** they save, **Then** the signing secret is shown once and never again.
3. **Given** a hook address that does not use `https`, **When** it is entered, **Then** it is refused.
4. **Given** a hook address that leads — directly or through a redirect — to an internal or otherwise disallowed destination, **When** a delivery or test delivery is attempted, **Then** nothing is sent there and the attempt is reported as failed.
5. **Given** a configured hook, **When** the user clicks Send test delivery, **Then** a clearly marked sample payload containing no real secret is sent, and the user sees the status code and the beginning of the response.
6. **Given** a hook that keeps failing, **When** five retries over two hours have all failed, **Then** the token's user and the connection's requester receive a direct message from Notification Bot saying the new secret was not delivered and when the old one stops working.
7. **Given** a user who rotates a token by hand, **When** they confirm, **Then** the new secret is shown once and the previous secret stops working at once unless they chose to keep it for 24 hours.

---

### User Story 7 - Let a connected app change what it asks for (Priority: P3)

While a request is still waiting, the app discovers it needs something different and updates the request; the screen and the Requests tab always show the latest version. Later, an already connected app that needs more submits an expansion; once approved, its existing token gains the new access and keeps its secret, so nothing has to be reconfigured.

**Why this priority**: A convenience on top of the connection flows; apps can always start a fresh request instead.

**Independent Test**: Update a pending request and confirm reviewers see only the new version; then, from a connected app, request an additional scope, approve it, and confirm the same secret now has the new scope.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app updates its scopes and channels using the secret it was given when it started the request, **Then** the connection screen shows the updated version.
2. **Given** a request that has been approved, declined, claimed or has expired, **When** the app tries to update it, **Then** the update is refused.
3. **Given** a connected app, **When** it submits an expansion and proves it holds the connection's current token, **Then** a request to expand that connection is created for review.
4. **Given** an expansion request submitted without the connection's current token, **When** it is received, **Then** it is refused and nothing is shown to any user.
5. **Given** an approved expansion, **When** the app uses its existing secret, **Then** the new scopes and channels apply and the secret is unchanged.
6. **Given** an expansion that asks for more than the connection's token's user can do, **When** it is reviewed, **Then** it cannot be approved, and the reviewer is told a new connection is needed.

---

### User Story 8 - Give a bot its own limited tokens (Priority: P3)

A bot owner creates tokens for a bot they own, with the same choices of scopes, channels, expiry and rotation. The bot's existing API key keeps working.

**Why this priority**: Same mechanism as personal tokens applied to bots; valuable for CI bots but not required for the first usable slice.

**Independent Test**: As a bot owner, create a channel-limited token for the bot and confirm it posts as the bot only in that channel, while a non-owner cannot create or see tokens for that bot.

**Acceptance Scenarios**:

1. **Given** a user who owns a bot and may create tokens, **When** they create a token for the bot, **Then** requests made with it act as the bot, within the token's scopes and channels.
2. **Given** a user who does not own a bot and is not an administrator, **When** they try to create, view or change tokens for that bot, **Then** the attempt is refused.
3. **Given** a bot with 10 active tokens, **When** its owner tries to create another, **Then** creation is refused.
4. **Given** a bot that is deactivated, **When** any of its tokens is used, **Then** it is refused.

---

### Edge Cases

- **Token presented with the wrong identity**: a token used together with another user's email address is refused like a wrong key.
- **Reading through side doors**: a channel-limited token asks for topic lists, read receipts, edit history, scheduled messages, drafts or uploaded files that belong to other channels or to direct messages. All are refused.
- **Borrowing another event stream**: a token tries to read a live event stream opened by the Full access key, the web app or a different token of the same user. Refused.
- **Token after revocation with an open event stream**: a stream opened by a token delivers nothing further once the token is revoked, expires, or is rotated out.
- **Credentials inside responses**: operations that today return API keys (for example, the keys of bots the user owns) never return them to a token.
- **Token managing tokens**: a token with every scope tries to create a token, approve a request, regenerate the Full access key or change the user's password or email. Refused.
- **Two claims at once**: two simultaneous checks for an approved request — exactly one receives the secret.
- **Guessing or reusing request secrets**: checks or updates with a wrong secret get the same answer as for a request that does not exist, and repeated attempts are slowed down.
- **Flood of requests**: someone starts connection requests in bulk for an organization, or a member presses Ask an administrator repeatedly. Request creation and approver notifications are rate limited, and no one is notified about a request until a signed-in member acts on it.
- **Hostile app name**: an app name containing formatting, links, mentions or markup is shown as plain text in the web app, in direct messages and in email; names made only of whitespace or invisible characters are refused.
- **Requested channel the viewer cannot see**: the connection screen and Requests tab never reveal the name or existence of a channel to someone who could not otherwise see it, and the app is not told whether a channel it named exists.
- **Request changes during review**: the app changes a request between a reviewer loading it and clicking approve. Nothing is granted; the reviewer sees the new version.
- **No approver has the access**: a request names a private channel no approver belongs to. It cannot be approved; approvers can decline it, and it otherwise expires.
- **Approver's circumstances change**: the approver of an administrator-approved connection is deactivated or changes their password — the connection stops, and the requester is told. If the approver loses a role or channel access, the connection loses the matching access on the next request.
- **Approver at the token limit**: approving would give the approver a 51st active token. Approval is refused with an explanation.
- **Requester leaves**: connections requested by a deactivated user stop, even when someone else is the token's user.
- **User becomes a guest**: their tokens stop being accepted.
- **Permission to create tokens withdrawn**: existing tokens keep working; no new ones can be created.
- **Maximum lifetime lowered**: existing tokens keep their expiry; new tokens, edits and approvals follow the new maximum.
- **Rotation near expiry**: rotation never extends a token's expiry, and an expired token is not rotated.
- **Hook redirects**: a hook redirects to a non-`https` address, to a disallowed destination, or more than three times. The delivery fails and the secret is not sent on.
- **Rotation while the hook is down**: the new secret exists, the old one still ends after 24 hours, and the people responsible are told after the retries run out.
- **Feature switched off by the server operator**: all tokens are refused and the screens are hidden; Full access keys are unaffected.
- **Channel removed or archived**: a listed channel that no longer exists or can no longer be accessed simply grants nothing.

## Requirements *(mandatory)*

### Functional Requirements

#### Tokens and how they are used

- **FR-001**: Users who are in the organization's "can create API tokens" group MUST be able to create tokens for themselves, each with a name (1–60 characters), at least one scope, an optional channel list, an expiry and optional rotation settings. Guests MUST NOT be able to create tokens or connect apps, whatever that group contains.
- **FR-002**: Users MUST be able to create tokens, with the same options, for bots they own. Who may manage a bot's tokens MUST follow the same rules as who may manage that bot's existing API key.
- **FR-003**: A human user MUST NOT have more than 50 active tokens and a bot not more than 10. Connections count towards the limit of their token's user.
- **FR-004**: A token secret MUST have the form `zt_` followed by 40 random characters from the letters and digits. It MUST be shown exactly once — at creation, at rotation, or when an app claims it — and MUST NOT be retrievable afterwards by anyone. Only a form that cannot be turned back into the secret may be kept, plus the last four characters for display.
- **FR-005**: A token MUST be accepted everywhere the existing API key is accepted today, including in incoming webhook addresses, and only together with the identity of its own token's user.
- **FR-006**: A request made with a token MUST be carried out as the token's user, subject to all the checks that apply to that user today (correct organization, active account).
- **FR-007**: A token that is expired, revoked, rotated out, unknown, or presented with the wrong identity MUST be refused with the same response as a wrong API key today (`401`, code `INVALID_API_KEY`), with nothing that distinguishes the cases.
- **FR-008**: Token secrets, request secrets and signing secrets MUST NOT appear in logs, error reports, Activity, notifications or email.
- **FR-009**: The existing per-user and per-bot API keys, their regeneration, the mobile apps, the terminal client and existing integrations MUST keep working unchanged. From GA the existing key is labelled "Full access key" in the interface.
- **FR-010**: A server operator MUST be able to switch the feature off for the whole server. When off, all tokens are refused, the token and connection screens and operations are unavailable, and Full access keys are unaffected.

#### Scopes

- **FR-011**: The scopes MUST be:

  | Scope | What it allows |
  |---|---|
  | `messages:read` | Read messages and message history, search, and receive live events |
  | `messages:send` | Send messages, add reactions, upload files |
  | `messages:manage` | Edit, move and delete messages |
  | `channels:read` | List channels, their subscribers and topics |
  | `channels:manage` | Create channels, change channel settings and subscriptions |
  | `users:read` | List users, profiles and presence |
  | `users:manage` | Deactivate and reactivate users, change roles and user groups |
  | `organization:manage` | Change organization settings, custom emoji, linkifiers, playgrounds |
  | `uploads:read` | Download uploaded files |

- **FR-012**: What a token may do MUST be its scopes intersected with what its token's user is allowed to do at the moment of each request. A token MUST never allow anything its user could not do in the web app.
- **FR-013**: Every operation that a token can reach MUST be assigned to a scope, and any operation without an assignment MUST be refused for tokens. This MUST hold on every route by which a token is accepted, not only the main API — in particular, sending through an incoming webhook address requires `messages:send`.
- **FR-014**: Regardless of scopes, a token MUST NOT be able to: create, edit, rotate, revoke or list tokens; view, approve or decline connection requests; view or regenerate a Full access key or any bot's API key; change its user's email address, password or other sign-in settings; or change the organization settings introduced by this feature. The single exception is that any token may read its own description (name, scopes, allowed channels, expiry).
- **FR-015**: No response or live event delivered to a token may contain a credential of any kind (including API keys of bots the user owns). Information delivered through the live event stream MUST be limited to what the token's scopes cover — for example, no user directory without `users:read`.
- **FR-016**: Changes to a token's scopes, channels or expiry, and its revocation, MUST take effect on the next request made with it, with no period in which the old settings still apply.

#### Channel limits

- **FR-017**: A token with a channel list MUST be able to reach message content only in the listed channels. Direct messages are always excluded. This MUST be enforced by the server for every operation, whatever the client asks for, and MUST NOT depend on the behaviour of any client library.
- **FR-018**: The limit MUST apply to every way of reading message content, including: fetching and searching messages, fetching a single message, edit history, reactions, read receipts, topic lists, uploaded files, scheduled messages and drafts, and the live event stream together with the information returned when it is opened.
- **FR-019**: The limit MUST apply to every way of creating or changing message content: sending (including through incoming webhook addresses), reacting, uploading, editing, deleting, and moving — a move is allowed only when both source and destination are listed channels.
- **FR-020**: A request by a channel-limited token for content outside its channels MUST be answered in the same way as a request for content that does not exist.
- **FR-021**: A file may be downloaded with a channel-limited token only if it is attached to a message in one of the listed channels.
- **FR-022**: A token MUST only be able to read live event streams that it opened itself. A stream opened by a token MUST stop delivering as soon as the token is revoked, expires or is rotated out, and MUST apply the token's current channel list to everything it delivers.
- **FR-023**: A channel may be added to a token's list only if the token's user can access it at that moment. If the token's user later loses access, the token loses it too.
- **FR-024**: A token MUST be able to read its own allowed channels, so that clients can adapt; this is a convenience and not part of enforcement.

#### Connection requests

- **FR-025**: An app MUST be able to start a connection request for an organization without signing in, giving an app name (1–60 characters), scopes, and optionally a channel list, an expiry and a rotation hook address. It receives a request identifier, a secret for later checks, and a connect link to show the user. A request grants nothing until a signed-in user approves it.
- **FR-026**: Starting requests MUST be rate limited per source and per organization, and checks and updates MUST be rate limited per request. No user is notified of a request until a signed-in member acts on it.
- **FR-027**: The app name MUST always be displayed as plain text — in the web app, in direct messages and in email — and MUST be presented as supplied by the app and unverified.
- **FR-028**: The app MUST be able to update a request with its secret while it is pending or waiting for approval. If an update adds access after the requester has asked an administrator, the request MUST return to the requester for review before any approver can approve it.
- **FR-029**: A request that no user has acted on MUST expire 24 hours after it was started. A request waiting for an approver MUST expire 7 days after the requester asked. An approved request that is not claimed MUST expire 24 hours after approval, and the unclaimed token is revoked.
- **FR-030**: Opening a connect link MUST require signing in to that organization and MUST show the connection screen: app name, each scope in plain words, channels, expiry, the destination of any rotation hook, and whether this is a new connection or an expansion of an existing one. Nothing is granted without an explicit click.
- **FR-031**: The first signed-in member who acts on a request becomes its requester. After that, only the requester and approvers may view it.
- **FR-032**: When every requested scope and channel is within what the signed-in member can do, they MUST be able to approve it themselves with **Connect**; the token's user is that member.
- **FR-033**: When a request includes anything the member cannot grant, those items MUST be marked **Needs approval** and the member MUST be able to **Ask an administrator**, which notifies every approver by direct message from Notification Bot with a link to the request. These notifications MUST be rate limited per requester.
- **FR-034**: Any approval MUST apply to exactly the version of the request the approving person was shown. If the request has changed since, the approval MUST be refused and the current version shown.
- **FR-035**: An approver MUST be able to approve a request only if every requested scope and channel is within the approver's own current access; otherwise they can only decline it or leave it for another approver. An approval never grants access to a channel's content that the approver could not read themselves.
- **FR-036**: When a request needed access beyond the requester's, the token MUST be issued with the approver as the token's user and the requester recorded on the connection. For such administrator-approved connections:
  - a request that includes any message scope MUST name its channels, so the connection never reaches the approver's direct messages or other channels;
  - the review screen MUST state that the app will act under the approver's name, and MUST highlight `users:manage`, `organization:manage` and `channels:manage` as granting administrative control;
  - the requester MAY rename, rotate, change the rotation hook, remove channels, shorten the expiry and disconnect, and MUST NOT add scopes or channels or extend the expiry except through a new approval.
- **FR-037**: The requester or an approver MUST be able to decline a request.
- **FR-038**: The app's checks MUST answer: pending until a decision; the token (secret, the identity to use it with, and the rotation signing secret if a hook was requested) exactly once after approval; and afterwards only that the request was claimed, declined or has expired. A check with a wrong secret MUST be indistinguishable from a check on a request that does not exist.
- **FR-039**: Neither the connection screen, the Requests tab nor the answers given to the app may reveal the name or existence of a channel to anyone who could not otherwise see it.
- **FR-040**: Approvers MUST have a **Requests** tab in organization settings listing requests waiting for approval, each showing the app, the requester, the scopes and channels in their latest version, with Approve and Decline.
- **FR-041**: The requester and the token's user MUST both see a connection in their Connected apps list, showing who approved it, and MUST both be able to rename, rotate and disconnect it.
- **FR-042**: A connected app MUST be able to request an expansion of its own connection. Such a request MUST prove possession of the connection's current token, MUST be approved by the connection's token's user (who must still be an approver if they are not the requester), and MUST be within that user's access. On approval the existing token gains the new access and keeps its secret. An expansion that exceeds the token's user's access cannot be approved.

#### Rotation

- **FR-043**: Anyone who can edit a token or connection MUST be able to turn on automatic rotation every N days (N from 1 to 90) and set a rotation hook address. An app MAY propose a hook in its connection request.
- **FR-044**: Each automatic rotation MUST create a new secret and keep the previous one valid for 24 hours. Rotation MUST NOT change the expiry, and expired tokens are not rotated.
- **FR-045**: When a hook is set, the new secret MUST be delivered to it together with the token's identifier, name, expiry and the time the previous secret stops working, signed with a per-token signing secret (HMAC-SHA256, in an `X-Zulip-Signature` header). The signing secret is shown once when rotation is turned on.
- **FR-046**: Hook addresses MUST use `https`. Every delivery and test delivery MUST be subject to the server's protections for outgoing requests to user-supplied addresses: by default, destinations inside the server's own network — loopback, private, link-local and cloud metadata addresses — are refused, and the check applies to the address actually connected to. A server operator MAY explicitly allow named internal destinations for rotation hooks; nobody else can.
- **FR-047**: A delivery MAY follow at most three redirects, each of which MUST use `https` and pass the same destination check; otherwise the delivery fails and the secret is not sent on. Deliveries time out after 10 seconds.
- **FR-048**: A failed delivery MUST be retried five times with increasing delays over two hours. If all fail, the token's user and the connection's requester MUST receive a direct message from Notification Bot.
- **FR-049**: **Send test delivery** MUST be available wherever the hook can be edited. It sends a clearly marked sample payload that contains no real secret, behaves like a real delivery in every other respect, and shows the status code and at most the first 1,000 characters of the response, as plain text. It MUST be rate limited per token.
- **FR-050**: The token's user and the connection's requester MUST be able to rotate by hand; the new secret is shown once. The previous secret stops at once unless the person chooses to keep it for 24 hours.

#### Revocation and lifecycle

- **FR-051**: The token's user, the connection's requester and organization administrators MUST be able to revoke a token. Revocation ends both the current secret and any previous secret still in its 24-hour period.
- **FR-052**: Organization administrators MUST NOT be able to rotate another user's token, change where its rotated secrets are delivered, or obtain its secret by any other means.
- **FR-053**: **Disconnect** MUST revoke a connection's token and remove the connection from all lists.
- **FR-054**: Deactivating a user MUST immediately revoke every token belonging to them and every connection they requested. A user changing their password MUST revoke every token belonging to them. Reactivation does not restore tokens.
- **FR-055**: Tokens belonging to a user who becomes a guest MUST stop being accepted.
- **FR-056**: Administrators MUST be able to set a maximum token lifetime for the organization: none (default), 30, 90, 180 or 365 days. It caps the expiry chosen at creation, at edit and at approval.
- **FR-057**: Every token MUST have an expiry. In the interface the choices are 7, 30, 90 or 365 days or a specific date. When a connection request names none, the approving person chooses one, with 90 days offered by default.
- **FR-058**: Revoked tokens MUST disappear from the lists of live tokens — connections at once, other tokens after 30 days.

#### Visibility and history

- **FR-059**: Users MUST see their own tokens and connections, and bot owners their bots' tokens, under "API tokens & apps" in personal settings, and be able to rename, edit, rotate and revoke them.
- **FR-060**: Organization administrators MUST see every token and connection in the organization — owner, requester, approver, kind, scopes, channels, expiry, last use, last four characters — and MUST see a user's tokens and connections on that user's profile, including for deactivated users. Nobody else sees them there.
- **FR-061**: Each token and connection MUST have an **Activity** view, visible to its token's user, its requester and administrators, showing who created, requested, approved, changed, rotated and revoked it, hook delivery results, and a sampled list of the operations it called with the addresses they came from (one entry per operation per hour, kept 90 days).
- **FR-062**: The record of a token's lifecycle — creation, request, approval, changes to scopes, channels or hook, rotation by hand, revocation, and who did each — MUST remain available to administrators for at least 90 days after the token is removed, and MUST NOT be removable by revoking or disconnecting the token.
- **FR-063**: Actions taken with a token MUST appear in the organization's existing audit history as actions of the token's user, as today, and MUST additionally identify the token that was used.
- **FR-064**: Routine automatic rotations MUST NOT be added to the organization's general audit history.

#### Notifications and email

- **FR-065**: The token's user MUST receive a receipt by email when a token is created for them or a connection is approved, naming the token or app, its scopes, channels and expiry. The email MUST NOT contain the secret.
- **FR-066**: The token's user and the requester MUST receive an email reminder 7 days and 1 day before a token expires.
- **FR-067**: Notification Bot MUST send direct messages for: approval needed (to approvers), approved and declined (to the requester), rotation delivery failed (FR-048), and a token or connection ended by someone other than the recipient (to the token's user and requester). The wording MUST NOT assume anyone's gender.

#### Settings, documentation and measurement

- **FR-068**: The organization MUST have these settings: who can create API tokens (default: members; changed by administrators), who can approve app connections (default: administrators; changed by owners), and the maximum token lifetime (FR-056).
- **FR-069**: The feature MUST be covered by help center and API documentation describing tokens, scopes, channel limits, connecting apps, rotation hooks (including the delivery format and signature check) and the administrator views.
- **FR-070**: The following MUST be measurable: tokens created per organization, share of API traffic using tokens versus Full access keys, connection approval rate and time to approval, and rotation delivery success rate.

### Key Entities

- **Token**: a credential belonging to exactly one user (human or bot). Has a name, kind (personal, bot, connection), scopes, optional channel list, expiry, creation and last-use times, the last four characters of its secret, optional rotation settings (interval, hook address, signing secret), and — for connections — who requested it and who approved it. Its secret, and during rotation its previous secret, are kept only in a form that cannot be reversed.
- **Connection request**: an app's proposal for access to one organization. Has an app name, requested scopes, optional channels, expiry and hook address, a secret known only to the app, a version that changes with every update, a status (pending, needs approval, approved, declined, claimed, expired), the requester, the approver, and optionally the existing connection it would expand.
- **Token activity record**: an entry in a token's history — created, requested, approved, claimed, scopes changed, rotated, hook delivered, hook failed, revoked, used — with who acted, from which address, which operation, and when. Lifecycle entries outlive the token (FR-062); sampled "used" entries are kept 90 days.
- **Scope**: a named group of operations from the fixed catalog in FR-011.
- **Organization settings**: the two permission groups and the maximum lifetime (FR-068), plus the server-wide switch (FR-010) and the server operator's list of allowed internal hook destinations (FR-046).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped, expiring token and have a script using it in under 2 minutes, without reading documentation.
- **SC-002**: Every operation available through the API is either assigned to a scope or refused for tokens; an automated check over all operations finds none that a token can reach without the matching scope.
- **SC-003**: For a channel-limited token, an automated check over every operation that returns or changes message content finds zero cases where content outside the listed channels, or any direct message, is returned or changed — including through the live event stream.
- **SC-004**: After a token is revoked, expires, or its user is deactivated, zero subsequent requests with it succeed.
- **SC-005**: A user can connect an app with one click after signing in, and the app receives its token on its first check after approval.
- **SC-006**: A token secret can be seen exactly once; a review of the interface, emails, notifications, logs and Activity finds no other place where it appears.
- **SC-007**: An integration with a working rotation hook goes through an automatic rotation with zero failed requests.
- **SC-008**: An administrator can find any token or connection in the organization, identify its owner, requester and approver, and revoke it in under 1 minute.
- **SC-009**: Existing integrations, the mobile apps and the terminal client show no change in behaviour: the existing automated checks for API key authentication pass unmodified.
- **SC-010**: Requests made with a token are not noticeably slower than requests made with a Full access key (95th-percentile response time within 5%).
- **SC-011**: No rotation hook delivery or test delivery reaches a destination the server operator has not allowed, verified with direct addresses, name lookups that change between check and connection, and redirects.
- **SC-012** *(proposed target)*: Within six months of GA, support tickets asking for scoped, expiring or channel-limited keys fall by at least half from the 184 received in the twelve months before the PRD, and at least a quarter of organizations that used a human user's key for API calls have created at least one token.

## Assumptions

Nobody was available to answer questions, so each open point was decided here. The first group changes or constrains something the PRD states; those should be confirmed at the design partner check-in on 2027-01-19 and are the ones planning must not quietly undo.

### Decisions that differ from, or add constraints to, the PRD

- **Channel limits on live events are enforced by the server (FR-017, FR-022).** The PRD (§7.3) relies on the client libraries asking for a filtered event stream. Any client that does not ask — or anyone holding a leaked secret — would then receive every message and direct message the user can see, which defeats G2. The libraries' automatic filtering remains a convenience only.
- **The channel limit covers all message content, not a list of five operations (FR-018–FR-021).** The PRD lists message fetch, single message, history, matching and search. Topic lists, uploaded files, reactions, read receipts, drafts, scheduled messages, moves and incoming webhook addresses reach the same content and are included.
- **Scopes are enforced on every route that accepts a token (FR-013).** The PRD places the check in the main API dispatcher; incoming webhook addresses accept the same credential by a different route and would otherwise let a token with any scope send messages.
- **Tokens can never manage credentials or receive them (FR-014, FR-015).** Without this, a narrowly scoped token could obtain the API keys of the user's bots from existing responses, or change the account's password, and so escape its limits.
- **Rotation hook deliveries are not exempt from outgoing-request protection (FR-046, FR-047, FR-049).** The PRD (§7.4) sends deliveries directly from the server, bypassing the outgoing proxy, follows redirects, and shows the response body. Because any member — and any app, through an unsigned-in connection request — chooses the address, that would let them make the server fetch internal addresses (including cloud metadata services) and read the answer, on Zulip Cloud as well as self-hosted servers. Instead, internal destinations are refused unless the server operator has explicitly allowed them, which still serves Brightwater's and Oakridge's internal secret stores; redirects are limited and re-checked; and the displayed response is truncated.
- **The receipt email does not contain the secret (FR-065).** The PRD (§11) includes a ready-to-paste configuration file in the email, which contradicts G4 (shown once) and would leave a working credential in mailboxes — and, for administrator-approved connections, send the app's credential to a second person.
- **A token's history survives its removal (FR-062).** The PRD (§12) deletes activity together with the token, immediately on disconnect. That would let anyone who can disconnect a connection erase the evidence of how it was used and who approved it, contradicting G6. Lists still show only live tokens; where the history is kept is left to planning, and routine rotations stay out of the general audit history as the PRD asks (FR-064).
- **Administrator-approved connections are bounded (FR-035, FR-036).** The PRD issues these tokens as the approver. That is kept, with limits so that the requester's app receives what was reviewed and no more: the approver must personally hold the access (administrators cannot read private channels they are not in, and approving must not become a way to do so); message access must name channels, so the approver's direct messages are never reachable; the requester cannot widen the connection afterwards; and the review screen says plainly that the app acts under the approver's name. **This design still means an app run by the requester acts, and is seen to act, as the approver** — with `users:manage` that includes changing roles. Whether such connections should instead belong to a dedicated bot identity is the main open design question for the check-in.
- **Approvals are tied to the version reviewed (FR-028, FR-034).** The PRD lets the app change a request while it waits. Without this rule an app could add scopes between the moment someone reads the request and the moment they approve it.
- **Expanding a connection requires its current token and its token's user's approval (FR-042).** The PRD lets anyone send a request naming a `connection_id`. Otherwise a third party could propose extra access for someone else's connection and collect it through a careless approval.
- **Connections requested by a deactivated user stop too (FR-054).** The PRD revokes only tokens belonging to the deactivated user; a connection they requested but that belongs to an approver would otherwise keep running in the hands of someone who has left.
- **Administrators can revoke but not rotate others' tokens (FR-052)**, since rotating reveals a secret that acts as another user. This matches the PRD's endpoint table and is stated so it is not relaxed later.
- **Channel names are not revealed to people who cannot see the channel (FR-039)**, although the PRD shows requested channels on the connection screen.
- **The requester is set when a member acts on a request, not when they open the link (FR-031)**, so that merely opening a link changes nothing.
- **Actions in the audit history also name the token (FR-063)**; the PRD records only the token's user.

### Other decisions

- **PRD open questions**: rotation intervals below one day are not allowed in the beta; the connection screen is always shown in the browser, not inside the mobile apps; the name is "Connected apps"; `messages:send` is not split into channels and direct messages.
- **Expiry**: every token expires; there is no "never" option. With no organization maximum, a specific date may be any future date. Requests waiting for an approver last 7 days; approved but unclaimed requests last 24 hours.
- **Lowering the maximum lifetime** does not shorten existing tokens; administrators can see and revoke them.
- **Withdrawing permission to create tokens** does not revoke existing tokens.
- **Manual rotation** ends the previous secret immediately by default, since it is the remedy for a lost or leaked secret; keeping it for 24 hours is a choice.
- **Hook failure** does not extend the previous secret beyond 24 hours.
- **The claim answer** includes the identity (email address) to use with the token and, when a hook was requested, the signing secret; declined and expired are reported to the app as such.
- **Channel-limited tokens and directory scopes**: `channels:read` and `users:read` are not narrowed by the channel list, except that topic lists are message content and are.
- **Bot tokens** are managed by whoever can manage the bot's existing API key under today's rules, and stop when the bot is deactivated.
- **Rate limit thresholds**, the cap on open requests per organization and the retention period for lifecycle history beyond the 90-day minimum are set during planning.
- **Activity** shows source addresses to the token's user, the requester and administrators; this is considered acceptable for a security record.
- **Out of scope**: a public app directory or cross-organization app authorization; replacing session or mobile sign-in; per-topic or per-message access control; removing the existing API key; any data migration.
- **Dependencies**: token support in the Python and JavaScript client libraries (python-zulip-api 0.10, zulip-js 0.6) is delivered in their own repositories; this feature does not rely on them for any protection. The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so no constitution principles were applied; the repository's contribution guidelines apply instead.
