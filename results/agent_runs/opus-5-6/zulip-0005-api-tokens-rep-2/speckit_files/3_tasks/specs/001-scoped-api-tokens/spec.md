# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-scoped-api-tokens`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "API Tokens & Connected Apps — Give every script, bot and app exactly the access it needs, and nothing more" (approved for build, design review 2026-12-04).

## Overview

Today each Zulip user has one API key. It can do everything the user can, never expires, and can only be stopped by regenerating it, which breaks everything else that uses it. This feature adds:

- **Tokens**: named credentials limited by scope, optionally by channel, that expire, can rotate automatically, and can be revoked individually.
- **Connected apps**: an app asks for access, a person approves it in Zulip, and the app receives its token without anyone copying a key.
- **Administrator oversight**: administrators see every token and connection, what it has done, and can revoke it.

The existing per-user API key keeps working unchanged and is called the **Full access key**.

### Terms

| Term | Meaning |
|---|---|
| **Token's user** | The one human or bot that a token belongs to and acts as. |
| **Requester** | The signed-in person who connects an app or asks an administrator to approve it. |
| **Approver** | A person in the organization's "can approve app connections" group. |
| **Elevated connection** | A connection approved by someone other than its requester because the requester lacked some of the access. Its token's user is the approver. |
| **Secret** | The token value itself, shown or delivered once. |
| **Rotation hook** | An address that receives the new secret whenever a token rotates automatically. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a limited personal or bot token (Priority: P1)

A member or bot owner creates a named token with only the scopes a script needs, an optional channel list and an expiry. They copy the secret once and use it wherever an API key works today.

**Why this priority**: It delivers least privilege on its own, answers the largest group of support requests, and everything else builds on it.

**Independent Test**: Create a token with only `messages:read`; confirm it can read messages and is refused everything else, while the Full access key still works.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, scopes and expiry, **Then** its secret is shown once with **Copy** and **Download zuliprc**, and afterwards only its last four characters are visible.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused and nothing is sent.
3. **Given** a token with `users:manage` whose user is not permitted to deactivate users, **When** it tries to deactivate someone, **Then** the request is refused.
4. **Given** a token whose user loses a permission after creation, **When** the token next tries to use it, **Then** the request is refused.
5. **Given** an expired, revoked or rotated-out token, **When** it is used, **Then** the response is the same `401` / `INVALID_API_KEY` as for a wrong key.
6. **Given** a bot owner, **When** they create a token for their bot, **Then** the token acts as the bot and offers the same options.
7. **Given** an organization maximum lifetime of 90 days, **When** a member picks a later expiry, **Then** it is not accepted and the maximum is explained.
8. **Given** any scoped token, **When** it is used to read or regenerate an API key, or to create, change or approve tokens, **Then** the request is refused.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A project lead gives a contractor's reporting tool a token that sees only the project's channels, live, until the contract ends. A CI bot gets a token that can post only to `#builds`.

**Why this priority**: Channel limits are the main request of three of the four design partners. They limit the damage when a token leaks.

**Independent Test**: Create a token limited to one channel; exercise every way of reading, receiving and sending messages and confirm nothing outside that channel is returned or changed.

**Acceptance Scenarios**:

1. **Given** a token limited to `#proj-acme`, **When** it fetches, searches or looks up messages, **Then** only messages in `#proj-acme` that its user can access are returned, never direct messages.
2. **Given** that token, **When** it registers for real-time events with no filter, or with a filter naming other channels, **Then** Zulip still delivers events only for `#proj-acme`.
3. **Given** a token limited to `#builds`, **When** it sends to another channel or as a direct message, including through an incoming webhook address, **Then** the request is refused.
4. **Given** a token with an open real-time connection, **When** a channel is removed from its list, **Then** no further events from that channel are delivered on that connection.
5. **Given** a token limited to a private channel, **When** its user loses access to that channel, **Then** the token loses access too.
6. **Given** a token with one channel in its list, **When** that channel is removed, **Then** the token has access to no channels; it does not become unlimited.
7. **Given** a contractor token expiring on 2027-06-30, **When** that expiry passes, **Then** new requests are refused and open real-time connections end.

---

### User Story 3 - Connect an app in one click (Priority: P1)

An app proposes the access it needs and gives the user a link. The user sees plainly what the app is asking for and clicks **Connect**. The app receives its token.

**Why this priority**: It removes key copying, the second major request, and is the basis for administrator approval.

**Independent Test**: Start a request from a sample app, open its link, connect, and confirm that the app receives a working token exactly once.

**Acceptance Scenarios**:

1. **Given** a request within the user's own access, **When** they open the link, signing in if needed, **Then** they see the app name, scopes in plain words, channels, expiry and any rotation hook, and that the app's name is unverified.
2. **Given** that screen, **When** they click **Connect**, **Then** the app's next claim receives the token, and later claims receive only `claimed`.
3. **Given** a request nobody has acted on, **When** the app claims, **Then** it receives `pending`.
4. **Given** a request more than 24 hours old that nobody acted on, **When** the link is opened or the app claims, **Then** it is reported as expired and cannot be approved.
5. **Given** a user looking at the connection screen, **When** the app changes its request before they click **Connect**, **Then** the click does not approve the changed request; they are shown what changed and must confirm again.
6. **Given** a guest, **When** they open a connect link, **Then** they are told they cannot connect apps.
7. **Given** a request that names a private channel the user cannot see, **When** they view it, **Then** the screen says approval is needed without confirming that the channel exists or showing its name.

---

### User Story 4 - Ask an administrator (Priority: P2)

A person connecting an app that needs more than they have sends the request to approvers, who review and approve or decline it.

**Why this priority**: Larger organizations need this to adopt connected apps, but it depends on User Story 3.

**Independent Test**: As a member, request an app needing `users:manage`; approve it as an administrator; confirm notifications, ownership and app access.

**Acceptance Scenarios**:

1. **Given** a request containing access the user lacks, **When** they view it, **Then** those items are marked **Needs approval** and the button reads **Ask an administrator**.
2. **Given** the user asks, **When** the request is submitted, **Then** every approver receives a Notification Bot direct message linking to it in the **Requests** tab.
3. **Given** an approver who has all the requested access, **When** they review it, **Then** they see the app, requester, scopes, channels, expiry and rotation hook, and a statement that the app will act as them.
4. **Given** that approver approves, **When** the app next claims, **Then** it receives a token acting as the approver; the requester is notified and sees "Fleet Dashboard — approved by Leo Park".
5. **Given** an approver who lacks some requested access, **When** they review it, **Then** they cannot approve it and are told another approver is needed.
6. **Given** an approver has the request open, **When** the app adds a scope, **Then** approving the version they were shown fails and they must review the latest version.
7. **Given** a request is declined, **When** the app claims, **Then** it receives `declined`, and the requester is notified.
8. **Given** an elevated connection, **When** its requester uses any available control, **Then** they can never obtain its secret, widen its access or redirect its rotation.

---

### User Story 5 - See and revoke everything (Priority: P2)

An administrator reviews every token and connection, sees whose it is, who approved it and what it has done, and revokes any of them, including during an investigation or when someone leaves.

**Why this priority**: Security teams require oversight before a broad rollout.

**Independent Test**: Create, use, rotate and revoke tokens as several users; confirm an administrator can reconstruct all of it, including after revocation.

**Acceptance Scenarios**:

1. **Given** tokens across the organization, **When** an administrator opens the organization's **API tokens & apps** page, **Then** they see every active token and connection, its user, requester, approver, access, expiry and last use, but no secrets.
2. **Given** any token, **When** an administrator revokes it, **Then** the next request made with it is refused and open real-time connections end.
3. **Given** a connection its user has disconnected, **When** an administrator looks at token history, **Then** who created, approved, used and disconnected it is still visible.
4. **Given** a user is deactivated, **When** their tokens or bots' tokens are used, **Then** they are refused; the administrator sees the affected tokens and connections on the user's profile.
5. **Given** a token was used to deactivate a user or change a setting, **When** an administrator reviews that action, **Then** they can tell which token performed it, not only the token's user.
6. **Given** a deactivated user is reactivated, **When** their old tokens are used, **Then** they are still refused.

---

### User Story 6 - Rotate automatically without downtime (Priority: P2)

An operations team has a token rotate every 30 days, with the new secret delivered straight to their secret store.

**Why this priority**: Required by two design partners, but tokens are useful without it.

**Independent Test**: Turn on rotation with a test receiver, trigger a rotation, verify the signature, and use both old and new secrets during the overlap.

**Acceptance Scenarios**:

1. **Given** a token with rotation on, **When** it is due, **Then** the hook receives the new secret in a signed delivery and the old secret works for 24 more hours.
2. **Given** a hook that fails temporarily, **When** a delivery fails, **Then** it is retried up to 5 times over about 2 hours.
3. **Given** every attempt fails, **When** retries end, **Then** the token's user is told by Notification Bot, including when the old secret stops working and how to recover.
4. **Given** a hook is configured, **When** a person who may edit it clicks **Send test delivery**, **Then** a sample payload with no real secret is sent and the result is shown.
5. **Given** a hook address on a network the server operator has not permitted, **When** any delivery or test is attempted, **Then** no connection is made and the reason is shown.
6. **Given** a permitted hook that redirects to a destination that is not permitted, **When** a delivery is made, **Then** the redirect is not followed and the secret is not sent there.
7. **Given** a token that expires on a fixed date, **When** it rotates, **Then** its expiry date does not change.

---

### User Story 7 - Apps that grow (Priority: P3)

An app updates its request while waiting, or later asks for more access, without the user starting over or reconfiguring the app.

**Why this priority**: It removes friction from an already working flow.

**Independent Test**: Change a pending request and confirm the screens update; then request an added scope for an existing connection and confirm the same secret gains it after approval.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app adds or removes scopes or channels, **Then** the connection screen and **Requests** tab show the latest version.
2. **Given** a connected app, **When** it requests more access for its connection and the token's user approves, **Then** the token gains the new access and keeps its secret and expiry.
3. **Given** a caller that cannot prove it holds a connection's current token, **When** it requests more access for that connection, **Then** the request is refused.
4. **Given** an elevated connection, **When** its requester opens a request to add access, **Then** they cannot approve it; the token's user is asked.

### Edge Cases

- **Two people act on one request**: opening a link does not claim the request. The first person to click **Connect** or **Ask an administrator** becomes the requester; others are told it has been taken.
- **Two approvers decide at once**: exactly one decision takes effect; the other approver is shown it.
- **Two claims at once**: exactly one receives the token.
- **The claim response is lost**: the secret cannot be fetched again. The user rotates the token or reconnects the app.
- **Requester's or approver's access changes between approval and claim**: access is checked again at claim and on each use; nothing beyond current access is granted.
- **An app asks for an unknown scope, an empty scope list or an over-long name**: the request is rejected.
- **App names containing formatting, links or invisible characters**: shown as plain text everywhere, including Notification Bot messages and email.
- **A message is moved out of a token's channels**: the token can no longer read it; events about it do not reveal its new location or content.
- **A listed channel is archived or deleted**: the token gets no more access than its user has; other channels are unaffected.
- **The administrator lowers the maximum lifetime**: existing tokens keep their expiry and are marked as exceeding the limit; new or changed ones must comply.
- **A token is rotated during a 24-hour overlap**: the oldest secret stops working immediately; at most two secrets are ever valid.
- **A token is revoked during rotation retries**: retries stop and all of its secrets are invalid.
- **A user becomes a guest**: their tokens stop working while they are a guest.
- **A bot changes owner**: the new owner manages its tokens; the previous owner no longer can.
- **The token limit is reached**: creation and approval are refused with an explanation; existing tokens are unaffected.
- **The server operator turns the feature off**: tokens are refused, the interface is hidden, rotation pauses, and Full access keys keep working.

## Requirements *(mandatory)*

### Functional Requirements

#### Tokens and authentication

- **FR-001**: Members of the "can create API tokens" group MUST be able to create tokens for themselves and for bots they own. Guests MUST NOT create tokens or connect apps, whatever the group contains.
- **FR-002**: Each token MUST have a name (at most 60 characters), at least one scope, an expiry, exactly one token's user, and optionally a channel list and rotation settings.
- **FR-003**: The system MUST allow at most 50 active tokens per human user and 10 per bot. Connections count towards their token's user.
- **FR-004**: Expiry choices MUST be 7, 30, 90 or 365 days or a specific date, limited by the organization maximum. The exact time of expiry MUST be shown.
- **FR-005**: Secrets MUST have the form `zt_` followed by 40 random base62 characters from a cryptographically secure source.
- **FR-006**: Tokens MUST be accepted everywhere an API key is accepted today, including with the user's email in HTTP Basic authentication and as the `api_key` parameter of incoming webhook addresses. Existing restrictions on the account, such as those on incoming webhook bots, MUST still apply.
- **FR-007**: Expired, revoked and rotated-out tokens MUST be refused with `401` and code `INVALID_API_KEY`, indistinguishable from a wrong key.
- **FR-008**: A secret MUST be revealed only at creation, at manual rotation, on an app's single successful claim, or in a rotation delivery. It MUST NOT appear in lists, email, notifications, activity, logs or error reports, and MUST NOT be recoverable from stored token records. A new secret held for delivery retries MUST be protected and erased once delivery succeeds or retries end.
- **FR-009**: Revocation, expiry, and any narrowing of a token's access MUST take effect on the next request, with no grace period caused by caching.

#### Scopes

- **FR-010**: The system MUST offer exactly these scopes, each described in plain words:

  | Scope | What it allows |
  |---|---|
  | `messages:read` | Read messages and history, search, and receive real-time events |
  | `messages:send` | Send messages, add reactions, upload files |
  | `messages:manage` | Edit, move and delete messages |
  | `channels:read` | List channels, their subscribers and topics |
  | `channels:manage` | Create channels, change channel settings and subscriptions |
  | `users:read` | List users, profiles and presence |
  | `users:manage` | Deactivate and reactivate users, change roles and user groups |
  | `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
  | `uploads:read` | Download uploaded files |

- **FR-011**: Every action MUST be permitted only if the token has the scope for it **and** the token's user can currently perform it.
- **FR-012**: Scope and channel checks MUST apply on every route that accepts a token, including incoming webhooks, file uploads and downloads, and real-time events, and MUST be based on the action actually performed. An action with no assigned scope MUST be refused to tokens. Posting through an incoming webhook requires `messages:send`.
- **FR-013**: Real-time registration, its initial data and every later event MUST include only categories covered by the token's scopes. For example, `messages:read` alone does not provide the user directory.
- **FR-014**: Scoped tokens MUST NOT, whatever their scopes: read or regenerate any API key; create, list, change, rotate, approve or revoke tokens or requests; change passwords, email addresses or login methods; or change the settings in FR-063. A token MUST be able to read its own name, scopes, allowed channels and expiry.

#### Channel limits

- **FR-020**: A channel-limited token MUST access only the listed channels and MUST NOT access direct messages. This applies to all message operations: fetching, searching, history, matching, sending, reacting, editing, moving, deleting, flags, read state, and downloading files.
- **FR-021**: Moving a message MUST require both the source and destination to be allowed. A file MUST be downloadable only if it was shared in an allowed channel the user can access, or was uploaded with that same token.
- **FR-022**: Zulip itself MUST enforce channel limits on real-time events, regardless of what the client asks for. This covers initial data and all event types that reveal message or channel activity, including new, edited, moved and deleted messages, reactions, typing and unread counts.
- **FR-023**: A real-time event queue MUST be usable only with the credential that created it. Channel or scope reductions MUST apply to open queues, and revocation or expiry MUST end them.
- **FR-024**: Channels MUST be accessible to the token's user when added, and access MUST be checked again on each use.
- **FR-025**: An empty channel list MUST mean no channel access, distinct from having no channel limit.
- **FR-026**: With a channel limit, `channels:read` and `channels:manage` MUST apply only to listed channels, and creating channels MUST be refused. The interface MUST state that `users:*` and `organization:manage` are organization-wide and not restricted by the channel list.

#### Connecting apps

- **FR-030**: Any app MUST be able to propose a connection to an organization without signing in, giving a name (at most 60 characters), scopes, and optionally channels, expiry, a rotation hook and rotation interval. It MUST receive a request identifier, a private polling secret and a connect link.
- **FR-031**: A proposal MUST grant nothing, contact no hook and notify nobody until a signed-in, eligible user acts on it. Proposing, updating and claiming MUST be rate limited, as MUST escalations per requester.
- **FR-032**: Responses to an app MUST NOT reveal whether a named channel or user exists.
- **FR-033**: The connection screen MUST show the unverified app name, scopes in plain words, channels, expiry, rotation hook destination and whose identity the app will act as. It MUST warn users to continue only if they started the connection themselves. Approval MUST always require an explicit click in Zulip.
- **FR-034**: Channels the viewer cannot access MUST be shown as needing approval without revealing their name or existence. This applies equally to approvers.
- **FR-035**: Users allowed to create tokens MUST be able to approve a request themselves when all of its access is within their own.
- **FR-036**: While a request is undecided, its app MUST be able to add or remove scopes and channels using its polling secret. No other party can, and no change is possible after a decision.
- **FR-037**: An approval MUST apply only to the exact version the person was shown. If the request changed, approval MUST fail and the latest version MUST be shown with the changes marked. If a request grows beyond the requester's access, it MUST need approval.
- **FR-038**: Claims MUST return `pending` before a decision, then the token exactly once, then `claimed`. Declined and expired requests MUST return `declined` and `expired`. The secret MUST be generated only at the successful claim.
- **FR-039**: Requests MUST expire 24 hours after creation if nobody acts, or 7 days after an administrator is asked. An approved request not claimed within 24 hours MUST lapse. App updates MUST NOT extend these periods.

#### Administrator approval

- **FR-040**: When a request exceeds the requester's access, the requester MUST be able to ask for approval, and every approver MUST receive a Notification Bot direct message with a review link.
- **FR-041**: Approvers MUST have a **Requests** tab showing escalated requests with the app, requester, latest scopes, channels, expiry and rotation hook.
- **FR-042**: An approver MUST be able to approve only when they currently have every requested scope and channel. The review screen MUST say that the app will act as the approver.
- **FR-043**: An approved escalation MUST create a token whose user is the approver, recording both requester and approver.
- **FR-044**: The approving person MUST be able to choose a different expiry, within the organization maximum. Requesters and approvers MUST be able to decline.
- **FR-045**: The requester MUST be notified of approval or decline by Notification Bot.
- **FR-046**: The requester and the token's user MUST both see the connection under **Connected apps**, with who approved it.
- **FR-047**: On an elevated connection, the requester MUST be able to rename it, disconnect it, and start a rotation that delivers the new secret to the already approved hook. They MUST NOT be shown its secret or change its channels, expiry or rotation settings. Without a hook, only the token's user can rotate it.

#### Adding access to an existing connection

- **FR-050**: A connected app MUST be able to request more access for its own connection, and MUST prove it holds that connection's current token.
- **FR-051**: Only the token's user can approve the addition, and only for access they have. On approval the token MUST gain exactly the approved access and keep its secret and expiry. An addition that the token's user does not have requires a new connection request.
- **FR-052**: A declined, expired or lapsed addition MUST leave the existing connection unchanged.

#### Managing tokens and settings

- **FR-060**: Users MUST be able to see, rename, rotate and revoke their own tokens, and edit their channels, expiry and rotation settings, from **Settings → Personal → API tokens & apps**. Bot owners MUST be able to do the same for their bots. A token's scopes can change only through FR-050.
- **FR-061**: Administrators MUST be able to see every token and connection and revoke any of them. They MUST NOT be able to view a secret, or to edit or rotate tokens that they could not otherwise edit.
- **FR-062**: Only the token's user (or bot owner), the requester and administrators can see a token. Everyone else MUST get the same answer as for one that does not exist. No token, request or activity can be visible across organizations.
- **FR-063**: The system MUST provide these settings:

  | Setting | Default | Who can change it |
  |---|---|---|
  | Who can create API tokens (`can_create_api_tokens_group`) | Members | Administrators |
  | Who can approve app connections (`can_approve_app_connections_group`) | Administrators | Owners |
  | Maximum token lifetime (`max_api_token_lifetime_days`): none, 30, 90, 180 or 365 days | None | Administrators |
  | Feature enabled on the server (`API_TOKENS_ENABLED`) | On | Server operator |

- **FR-064**: The maximum lifetime MUST be measured from creation, so that neither extending nor rotating a token exceeds it.
- **FR-065**: Disconnecting MUST revoke the token and remove the connection from both people's lists at once.
- **FR-066**: Deactivating a user MUST immediately and permanently revoke tokens belonging to them and to bots deactivated with them, and elevated connections they requested. The token's user of each such connection MUST be notified.
- **FR-067**: A user changing or resetting their password MUST revoke all tokens belonging to that user. The interface MUST warn about this beforehand when they have active tokens.
- **FR-068**: Administrators MUST see on a user's profile the tokens and connections that belong to them or were requested by them, including those revoked by deactivation.

#### Rotation

- **FR-070**: Automatic rotation MUST be available every 1 to 90 whole days and MUST require a rotation hook. After rotation the previous secret MUST stay valid for 24 hours, but never past the token's expiry.
- **FR-071**: Manual rotation MUST show the new secret once to a person entitled to see it. They MUST be able to choose between the 24-hour overlap and ending the old secret immediately, for use after a leak.
- **FR-072**: Deliveries MUST contain `token_id`, `name`, `token`, `expires_at` and `previous_valid_until`, with an HMAC-SHA256 signature in `X-Zulip-Signature`. The per-token signing secret MUST be shown once when rotation is turned on or, when the app proposed the hook, given to the app with its token.
- **FR-073**: Failed deliveries MUST be retried 5 times with increasing delays over about 2 hours. If all fail, the token's user MUST be notified.
- **FR-074**: Hooks MUST use `https` with a valid certificate. Deliveries and tests MUST reach only public addresses unless the server operator has explicitly permitted an internal destination. Organization administrators and users MUST NOT be able to change this.
- **FR-075**: The destination check MUST apply to the address actually connected to, on every attempt and every redirect. At most 3 redirects can be followed, and only to `https`. A redirect to a different host MUST be followed only if the server operator has permitted that host. Each attempt MUST end within 10 seconds.
- **FR-076**: **Send test delivery** MUST be available to those who can edit the hook, be rate limited, use an obviously fake token value, and follow the same delivery rules. It MUST show the status code. The response body, truncated and shown as plain text, MUST be shown only to organization administrators.
- **FR-077**: Changing a hook MUST notify the token's user and be recorded in activity.

#### Notifications

- **FR-080**: On creation or connection approval, the token's user (for a bot, its owner) MUST receive an email with the name, scopes, channels, expiry and a `zuliprc` template with a placeholder where the secret goes. It MUST NOT contain the secret.
- **FR-081**: The token's user and the requester MUST receive an email 7 days and 1 day before expiry. Reminders whose time had already passed at creation MUST be skipped.
- **FR-082**: Messages MUST use gender-neutral wording, for example "Ana Ruiz wants to connect Fleet Dashboard with access they don't have."

#### Activity and accountability

- **FR-090**: Each token MUST have an **Activity** view showing who created, requested, approved, claimed, changed, rotated and revoked it, hook deliveries and failures, and a sample of endpoints used with IP addresses and times.
- **FR-091**: Usage MUST be recorded at least once per hour for each combination of token, endpoint and IP address, and kept for 90 days. Last-used time MUST be accurate to within one minute.
- **FR-092**: Token details and lifecycle history MUST remain available to administrators after a token is revoked, disconnected or expired, or its user is deactivated. No user, including the token's user, can delete them.
- **FR-093**: Token lifecycle events MUST be kept separately from the organization audit log. Actions performed with a token that the audit log records today MUST continue to be recorded there as the token's user, and MUST also identify the token used.
- **FR-094**: The token's user and the requester MUST be able to see their tokens' activity while the tokens are listed. Requesters of elevated connections MUST NOT see the approver's IP addresses from other activity.

#### Compatibility and documentation

- **FR-100**: Full access keys, the mobile apps, the terminal client and existing integrations MUST keep working unchanged. Regenerating a Full access key MUST NOT affect tokens, and the reverse.
- **FR-101**: Existing bot code using the official Python and JavaScript bindings MUST work with channel-limited tokens without changes.
- **FR-102**: Help center, API and server administration documentation MUST cover tokens, scopes, connecting apps, rotation signature checks, and permitting internal hook destinations. At GA it MUST recommend scoped tokens for new integrations.
- **FR-103**: The product team MUST be able to measure tokens created per organization, share of API traffic on scoped tokens, approval rate, time to approve, and rotation success rate, without collecting secrets or message content.

### External Interface

The PRD commits to these operations as part of the product. Permissions follow the requirements above.

| Operation | Who can use it |
|---|---|
| `GET /api/v1/tokens` | Token's user, requester or bot owner; administrators see all |
| `POST /api/v1/tokens` | Members of the token creation group |
| `PATCH /api/v1/tokens/{id}` | Token's user or bot owner; requester of an elevated connection can only rename |
| `POST /api/v1/tokens/{id}/rotate` | Token's user or bot owner; requester as limited by FR-047 |
| `POST /api/v1/tokens/{id}/test_delivery` | Those who can edit the hook |
| `DELETE /api/v1/tokens/{id}` | Token's user or bot owner, requester, administrators |
| `GET /api/v1/tokens/me` | Any token, about itself |
| `POST /api/v1/token_requests` | Anyone; additions also need the connection's current token |
| `PATCH /api/v1/token_requests/{id}` | The app, using its polling secret |
| `POST /api/v1/token_requests/{id}/claim` | The app, using its polling secret |
| `POST /json/token_requests/{id}/approve` | Eligible requester, approver, or token's user for additions |
| `POST /json/token_requests/{id}/decline` | The same people |
| `GET /json/token_requests` | Approvers |

### Key Entities

- **Token**: A credential belonging to one user in one organization. Has a kind (personal, bot, connection), name, scopes, optional channel list, creation, expiry and last-used times, last four characters of its secret, rotation settings and revocation details. A connection also records its requester and approver.
- **Connection request**: An app's proposal, with its app name, requested access, versions, expiry, optional hook, requester, decision and status (pending, needs approval, approved, declined, claimed, expired). May refer to an existing connection.
- **Token event**: A permanent record of something that happened to a token, or a sampled record of its use, with the acting person, time, IP address and endpoint where relevant. Outlives the token's active life.
- **Organization token policy**: Who can create tokens, who can approve connections, and the maximum lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A first-time user can create a scoped, channel-limited token in under 2 minutes.
- **SC-002**: At least 90% of test participants can connect an app within their own access in under 1 minute after opening the link, without copying a credential.
- **SC-003**: In tests covering every operation available to API clients, 100% of actions outside a token's scopes are refused.
- **SC-004**: In tests covering every way of reading, receiving and changing messages, a channel-limited token exposes zero messages, files or events from other channels or direct messages.
- **SC-005**: Revoked tokens are refused on the next request in 100% of tests, and their open real-time connections deliver nothing further.
- **SC-006**: At least 99% of automatic rotations with a reachable hook complete with no failed requests by an integration that adopts the new secret within 24 hours.
- **SC-007**: For any token used in the last 90 days, including revoked ones, an administrator can determine its owner, approver, access and recent use in under 2 minutes.
- **SC-008**: A secret can be found in zero emails, notifications, logs, lists or activity records during release testing.
- **SC-009**: All existing API-key integrations and clients in the compatibility tests work unchanged with the feature on and off.
- **SC-010**: People notice no difference in responsiveness between scoped tokens and Full access keys.
- **SC-011**: Within 12 months of GA, support tickets asking for scoped, read-only or expiring keys fall by at least 50% from the 241 in the PRD's baseline year.
- **SC-012**: All four design partners complete their primary use case during the beta.

## Assumptions

### Where this specification departs from the PRD

These PRD details conflict with its own goals or create a security problem. Each was resolved as follows and should be confirmed by the product and engineering leads.

| PRD detail | Decision here | Why |
|---|---|---|
| Bindings apply the channel limit to real-time events (§7.3) | Zulip enforces it (FR-022, FR-023) | A holder of a leaked token could simply not ask for the filter. Existing event filters also cover only new-message events. |
| Scope check happens only at the main API dispatch point (§7.2) | Checked on every route that accepts a token (FR-012) | Incoming webhooks and upload handling accept API keys by other routes today. |
| Receipt email includes a ready-to-paste `zuliprc` (§11) | Placeholder instead of the secret (FR-080) | Conflicts with "shown once" (G4) and would leave credentials in mailboxes. |
| Hook deliveries bypass the outgoing proxy; redirects are followed (§7.4) | Public destinations only unless the operator permits others; redirects restricted (FR-074, FR-075) | Any member or app could otherwise reach internal services, including on Zulip Cloud. Zulip's proxy already supports operator-configured internal addresses, which covers Brightwater. |
| Test delivery shows the response body to anyone who can edit the hook (§4.5, §9) | Body for administrators only; status code for others (FR-076) | It would let ordinary members read responses from permitted internal services. |
| Pending requests can change at any time, and approval applies to the request (§4.4) | Approval applies to the version shown (FR-037) | An app could add access just before the click. |
| Requesters can edit and rotate elevated connections (§5.3, §5.4, §9) | Rename, disconnect and rotate to the approved hook only (FR-047) | They would otherwise obtain a credential acting as the approver. |
| `connection_id` alone identifies the connection to expand (§4.4) | Proof of the current token and the token's user's approval (FR-050, FR-051) | Requests are otherwise unauthenticated, and an approver cannot consent to an app acting as someone else. |
| Opening the link sets the requester (§8) | Set when a person acts (Edge Cases) | Anyone opening the link first could block the intended user. |
| Token records and activity are deleted on disconnect or after 30 days (§12) | Hidden from active lists, history kept (FR-092) | Conflicts with G6; a misused token's evidence could be erased by disconnecting it. |
| Token actions are logged exactly as today (§12) | Also identify the token (FR-093) | Otherwise an app's actions cannot be told apart from the approver's. |
| Token lookups are cached for 60 seconds (§7.5) | Caching allowed only if changes apply on the next request (FR-009) | The PRD requires immediate effect. |
| Rotation hook is optional with automatic rotation (§5.4) | Required (FR-070) | Without a hook nobody receives the new secret and the integration breaks after 24 hours. |
| All undecided requests expire after 24 hours (§5.3) | 7 days once an administrator is asked (FR-039) | A request made on a Friday would otherwise lapse over the weekend, against G3. |

### Decisions on open or unspecified points

- The minimum rotation interval is 1 day for the beta.
- The connect screen always opens in the browser, including from the mobile apps.
- The name is "Connected apps". `messages:send` is not split for the beta.
- Every token expires. A request without an expiry defaults to 365 days, or the organization maximum if shorter, and the connection screen shows it.
- A date chosen as an expiry means the end of that day in the creator's time zone.
- A request that proposes a hook without an interval rotates every 30 days. The person approving sees both.
- A connection's scopes and channels are never silently reduced to fit the requester; they approve all of it, escalate or decline.
- Escalating requires being allowed to create tokens. Approvers need not be administrators, but cannot approve access they lack. For a private channel, that means some approver must have access to it, so Meridian must include such a person in the approver group.
- Elevated connections stop when either the approver or the requester is deactivated. This favors security over continuity; the profile list and notifications support reconnection.
- Messages and changes made by an elevated connection appear as made by the approver, as the PRD specifies; the review screen discloses this.
- Token lifecycle history follows the retention of the organization's other audit records; only sampled usage is limited to 90 days.
- An organization on Zulip Cloud cannot use a private-network hook. Oakridge, which is on Cloud, needs a public `https` endpoint in front of its cluster.

### Scope boundaries and dependencies

- Out of scope: a public app directory, third-party OAuth, replacing web or mobile login, per-topic or per-message limits, and removing Full access keys.
- Tokens created for contractors are shared by the member who created them; the contractor needs no Zulip account.
- Depends on existing user groups, Notification Bot, email, the organization audit log and the outgoing network controls.
- Depends on python-zulip-api 0.10 and zulip-js 0.6 for convenience only; correct channel limits do not rely on them.
- Dates: partner check-in 2027-01-19, internal use 2027-02-08, beta 2027-03-15 (Zulip Cloud and Server 12.0-beta1), GA 2027-05-24. The "Full access key" name appears in the interface at GA. Existing keys need no migration.
- The project constitution is an unfilled template, so it adds no constraints; the repository's contribution guidelines apply.
