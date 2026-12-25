# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-25

**Status**: Draft

**Input**: PRD "API Tokens & Connected Apps — Give every script, bot and app exactly the access it needs, and nothing more" (approved for build, design review 2026-12-04). Beta 2027-03-15 on Zulip Cloud and Server 12.0-beta1; GA 2027-05-24.

## Overview

Today every Zulip user has one API key. It can do everything the user can do, never expires, and can only be stopped by regenerating it, which breaks everything else that uses it. This feature adds **API tokens**: named credentials that are limited to chosen scopes and, optionally, chosen channels, and that expire and can rotate automatically. It also adds **connected apps**: an app asks for access, a user (or an administrator) approves it in Zulip, and the app receives its token without anyone copying a key.

**Terms used below**

- **Token's user**: the one human or bot a token belongs to; requests made with the token are made as this user.
- **Connection**: a token issued to an app through a connection request.
- **Requester**: the signed-in user who connects an app or asks for it to be approved.
- **Approver-backed connection**: a connection whose access exceeded the requester's, so the token's user is the approver.
- **Channel-limited token**: a token with a channel list.
- **Full access key**: the existing per-user API key.

Where this specification deliberately differs from the PRD, the difference and its reason are recorded in [Decisions that differ from the PRD](#decisions-that-differ-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a token limited to certain scopes (Priority: P1)

A member creates a named token for a script, choosing only the scopes it needs and an expiry date. They copy the secret once and put it in the script. The script can do what the scopes allow and nothing else. The member can later rename, rotate or revoke that token without affecting anything else they run. Bot owners can do the same for bots they own.

**Why this priority**: This is the foundation for everything else and answers the most common request ("can I give this script read-only access?").

**Independent Test**: Create a token with only `messages:read`, use it to read messages, confirm that sending a message is refused, revoke it, and confirm the next request fails while the user's Full access key still works.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, scopes and expiry, **Then** the secret is shown once with **Copy** and **Download zuliprc**, and no later screen, list or email shows it again.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused with an error saying the token lacks the needed scope, and nothing is sent.
3. **Given** a token with `channels:manage` whose user is not allowed to create channels, **When** it is used to create a channel, **Then** the request is refused exactly as it would be for that user in the web app.
4. **Given** any token, whatever its scopes, **When** it is used to read or regenerate a Full access key, or to create or change a token, **Then** the request is refused.
5. **Given** a user with two tokens, **When** they revoke one, **Then** that token fails on its next request, and the other token and the Full access key keep working.
6. **Given** an expired, revoked or rotated-out token, **When** it is used, **Then** the response is the same as for a wrong API key today (`401`, `INVALID_API_KEY`).
7. **Given** a guest, or a user outside the token-creation group, **When** they try to create a token, **Then** the option is unavailable and a direct request is refused.

---

### User Story 2 - Limit a token to certain channels (Priority: P1)

A project lead creates a token limited to two project channels, with an expiry matching a contractor's end date. The contractor's tool shows those channels' messages live. It never sees direct messages or any other channel, whatever it asks for, and it stops working on the end date.

**Why this priority**: Channel limits are the primary ask of three of the four design partners, and the main way a leaked credential's damage is contained.

**Independent Test**: Create a token limited to one channel for a user who has other channels and direct messages. Using a client that ignores the token's channel list, attempt to read, search, stream and send outside the channel, and confirm that nothing outside the channel is returned or changed.

**Acceptance Scenarios**:

1. **Given** a token limited to `#proj-acme`, **When** it is used to list, search or fetch messages with any filter, **Then** only messages in `#proj-acme` are returned, and never direct messages.
2. **Given** the same token, **When** a client opens a real-time event stream *without asking for any filter*, **Then** the server delivers only events about `#proj-acme` messages.
3. **Given** a direct message or a message in another channel is sent, edited, reacted to or deleted, **When** the token's event stream is read, **Then** nothing about that message appears, including in the initial data returned when the stream is opened.
4. **Given** the same token with `messages:send`, **When** it is used to send a direct message or post to another channel, **Then** the request is refused.
5. **Given** an open event stream, **When** a channel is removed from the token's list, or the token is revoked or expires, **Then** the stream delivers nothing more from that channel, or nothing at all, respectively.
6. **Given** a user has two tokens, **When** one token is used to read an event stream opened by the other or by the user's own session, **Then** the request is refused.
7. **Given** a channel-limited token, **When** its last listed channel is removed or becomes inaccessible to its user, **Then** the token can read and send in no channel; it does not become unlimited.
8. **Given** a contractor's token expiring on 2027-06-30, **When** that day ends, **Then** the token and any open event stream stop working.

---

### User Story 3 - Connect an app without copying a key (Priority: P1)

An app asks Zulip for the access it needs and shows the user a connect link. The user signs in, sees who is asking and for what, and clicks **Connect**. The app receives its token directly.

**Why this priority**: This removes key copying, the second user-facing promise of the feature, and is the base for administrator approval.

**Independent Test**: Start a request from a test app, open its link as a member who holds all the requested access, click **Connect**, and confirm the app receives a working token exactly once and appears under **Connected apps**.

**Acceptance Scenarios**:

1. **Given** a pending request within the user's own access, **When** they open the link, **Then** they see the app name (marked as unverified), each scope in plain words, the channels, the expiry, any rotation hook address, and where the request came from.
2. **Given** that screen, **When** the user clicks **Connect**, **Then** the app's next claim returns the token, and all later claims return only `claimed`.
3. **Given** a user who is not signed in, **When** they follow the link, **Then** they sign in first and must still click **Connect**; opening the link alone never approves or takes ownership of a request.
4. **Given** the app changes its request after the user opened the screen, **When** the user clicks **Connect**, **Then** nothing is approved, and the user is shown the new version to review.
5. **Given** a request that is declined or expired, **When** the app claims, **Then** it is told so and receives no token.
6. **Given** a request names a private channel the user cannot access, **When** the user views it, **Then** the screen does not confirm whether that channel exists or show any details about it beyond what the app itself supplied.

---

### User Story 4 - Ask an administrator to approve an app (Priority: P2)

A user connects an app that needs more access than they have. The screen marks what needs approval, and they click **Ask an administrator**. Approvers are notified, one reviews and approves, and the app connects. The app acts with the approver's access, but the requester never gains that access for themselves.

**Why this priority**: Meridian and Brightwater need this so requests go to IT rather than stall. It depends on Story 3.

**Independent Test**: Request access to a private channel the requester isn't in, approve it as someone who is, and confirm that the app can read only that channel, and that the requester has no way to obtain the token's secret or widen its access.

**Acceptance Scenarios**:

1. **Given** a request beyond the user's access, **When** they view it, **Then** the items they can't grant are marked **Needs approval** and the button reads **Ask an administrator**.
2. **Given** the user asks, **When** the request is submitted, **Then** every approver gets one Notification Bot direct message naming the requester and app, with a link to the request.
3. **Given** an approver reviewing a request, **When** they view it, **Then** they see the requester, app, scopes, channels, expiry and rotation hook, and a clear statement that the app will act as *them*.
4. **Given** an approver who does not personally have some of the requested access, **When** they view it, **Then** **Approve** is unavailable, with an explanation that another approver with that access is needed.
5. **Given** the app changes the request after the approver opened it, **When** they click **Approve**, **Then** the approval is refused and the approver must review the current version.
6. **Given** a request for message access without a channel list, **When** approval would make the approver the token's user, **Then** the approver must choose the channels before approving, and the resulting token can never read or send the approver's direct messages.
7. **Given** an approved connection, **When** the requester opens it, **Then** it reads "Fleet Dashboard — approved by Leo Park", and they can rename, narrow or disconnect it, but cannot see a new secret, change where secrets are delivered, or widen or extend its access.
8. **Given** a request is approved or declined, **When** the decision is made, **Then** the requester gets a Notification Bot direct message.

---

### User Story 5 - See and revoke everything as an administrator (Priority: P2)

An administrator sees every token and connection in the organization: whose it is, who requested and approved it, what it can reach, and what it has been doing. They can revoke any of them. When someone leaves, their tokens stop, and the administrator can see which integrations need reconnecting. The record survives revocation.

**Why this priority**: Security teams block rollouts without this, and 38 support tickets in 2026 come from untraceable breakage after someone leaves.

**Independent Test**: Create tokens as several users and use them, revoke one as an administrator, deactivate a user, and confirm the lists, the activity and the retained history are correct.

**Acceptance Scenarios**:

1. **Given** tokens belonging to many users and bots, **When** an administrator opens **Organization settings → API tokens & apps**, **Then** all are listed with user, requester, approver, scopes, channels, expiry and last use, but never a secret.
2. **Given** any token, **When** an administrator opens its **Activity** tab, **Then** they see its lifecycle events and a sampled list of the endpoints it called, with IP addresses.
3. **Given** a user is deactivated, **When** the deactivation completes, **Then** every token belonging to that user stops working immediately, and their profile still lists the affected tokens and connections.
4. **Given** the deactivated user was the requester of approver-backed connections, **When** the administrator deactivates them, **Then** those connections are listed with revocation preselected, and any that are kept are reported to the token's user.
5. **Given** a connection was disconnected, **When** an administrator looks for it later, **Then** it is absent from the live lists, but its history is still available to administrators.
6. **Given** a token was used to deactivate a user or change a setting, **When** the audit log entry is examined, **Then** it identifies both the token's user and the token.

---

### User Story 6 - Rotate credentials automatically (Priority: P2)

An integration owner turns on automatic rotation and gives the address of their secret store. Zulip replaces the secret on schedule, delivers the new one there, and keeps the old one working for 24 hours. A test delivery confirms the setup first.

**Why this priority**: This is the primary ask of Brightwater and Oakridge, and it depends on tokens existing.

**Independent Test**: Configure rotation against a test receiver, send a test delivery, trigger a rotation, and verify the signature, that both secrets work during the overlap, and that only the new one works afterwards. Repeat with a failing receiver.

**Acceptance Scenarios**:

1. **Given** a token with rotation on, **When** it is due, **Then** the new secret is delivered, signed, to the hook, and the old one works for up to 24 more hours, but never past the token's expiry.
2. **Given** the hook fails, **When** all 5 retries over 2 hours fail, **Then** the undelivered secret is discarded, the existing secret keeps working until the token's own expiry, and the token's user is told by Notification Bot.
3. **Given** a hook address, **When** **Send test delivery** is clicked, **Then** a clearly marked sample containing no usable secret is sent, and the result is shown.
4. **Given** a hook address on an internal network the server operator has not allowed, **When** any delivery is attempted, **Then** no connection is made, and the user is told the address isn't permitted.
5. **Given** a self-hosted operator has allowed the secret store's internal address, **When** a rotation runs, **Then** delivery succeeds.
6. **Given** a hook that redirects to a disallowed or non-`https` address, **When** a delivery is made, **Then** the redirect is not followed and the delivery counts as failed.

---

### User Story 7 - Let an app's access change safely (Priority: P3)

An app adjusts its pending request as its user configures it. Once connected, it can ask for more access later, and on approval its existing token gains that access without being reconfigured.

**Why this priority**: This improves convenience; an app can otherwise be reconnected.

**Independent Test**: Update a pending request and confirm the reviewer sees the latest version. Then request additional scopes for an existing connection, and confirm that the token gains them only after its user approves.

**Acceptance Scenarios**:

1. **Given** a request that is pending or awaiting an administrator, **When** the app updates it, **Then** reviewers see the latest version, with what changed since it was submitted highlighted.
2. **Given** a request that has been approved, declined, claimed or has expired, **When** the app tries to update it, **Then** the update is refused.
3. **Given** a connected app, **When** it proves it holds the connection's current token and asks for more access, **Then** the token's user sees current and added access side by side, and approval extends the same token without changing its secret.
4. **Given** a caller that does not hold the connection's token, **When** it submits a request naming that connection, **Then** it is refused, without revealing whether the connection exists.
5. **Given** the added access exceeds what the token's user has, **When** the request is reviewed, **Then** the existing token is not changed, and the user is told that a new connection approved by an administrator is needed.

### Edge Cases

- **The token's user loses access** (role change, removed from a channel): the token loses the same access on its next request, and regains it only if the user does.
- **A message moves between channels**: a channel-limited token sees it only while it is in a listed channel. Moving a message requires both the source and destination to be listed.
- **A listed channel is renamed, archived or made private**: the limit follows the channel itself, not its name, and normal access rules apply.
- **An organization lowers its maximum lifetime**: existing tokens keep their expiry, but administrators can see which exceed the new maximum; any new or changed expiry must respect it.
- **A maximum lifetime is set and an app requests a longer or no expiry**: the expiry is reduced to the maximum, and the reduced date is shown before approval.
- **Token limit reached between review and approval**: approval is refused with an explanation, and the request stays open.
- **Two approvers act at once**: the first decision stands; the second is told who decided.
- **The approver loses the needed access between approving and claiming**: the token is still issued, but its access is limited by what the approver has now. If the approver has been deactivated, no token is issued.
- **The app loses the response containing its token**: it cannot claim again. The user disconnects it and connects again.
- **Manual rotation during an overlap**: only one previous secret is ever valid; the older one stops immediately.
- **A hook accepts the new secret but answers with an error**: Zulip treats this as not delivered. The documentation tells receivers to answer with success once, and only once, the secret is stored.
- **The same rotation is delivered more than once** because of a retry: the payload is identical, so receivers can safely store it again.
- **A user is reactivated**: their revoked tokens are not restored.
- **The app name contains formatting, links or mentions**: it is always displayed as plain text, including in Notification Bot messages.
- **Someone floods an organization with connection requests**: requests are rate limited, and no user or approver is notified until a signed-in user asks for approval.
- **The server operator turns tokens off**: tokens and connection requests are refused and rotation pauses; Full access keys are unaffected. Turning it back on restores unexpired tokens.

## Requirements *(mandatory)*

### Functional Requirements

#### Tokens and scopes

- **FR-001**: Members of `can_create_api_tokens_group` MUST be able to create personal tokens, and tokens for bots they own, from **Settings → Personal → API tokens & apps** and through the API. Guests MUST NOT create tokens or connect apps, whatever that group contains.
- **FR-002**: Each token MUST have a name (1–60 characters), at least one scope, an expiry, and exactly one token's user. It MAY have a channel list and rotation settings.
- **FR-003**: The system MUST offer these scopes, each described in plain words wherever it is shown:

  | Scope | What it allows |
  |---|---|
  | `messages:read` | Read messages and message history, search, and receive real-time events |
  | `messages:send` | Send messages, add reactions, upload files |
  | `messages:manage` | Edit, move and delete messages |
  | `channels:read` | List channels, their subscribers and topics |
  | `channels:manage` | Create channels, change channel settings and subscriptions |
  | `users:read` | List users, profiles and presence |
  | `users:manage` | Deactivate and reactivate users, change roles and user groups |
  | `organization:manage` | Change organization settings, custom emoji, linkifiers, playgrounds |
  | `uploads:read` | Download uploaded files |

- **FR-004**: Every request made with a token MUST be allowed only if both the token's scopes and the current permissions of the token's user allow it.
- **FR-005**: Scope and channel limits MUST be enforced at **every** place a token is accepted, including incoming webhook URLs, file upload and download, and the real-time events system, not only the main API routes. The check MUST apply to the operation actually performed, including when a client overrides the request method. Any operation without a declared scope MUST refuse tokens.
- **FR-006**: No token, whatever its scopes, may read, obtain or regenerate a Full access key (including through bot listings, bot creation or real-time data), create, list or change tokens, approve or decline requests, change a password, email address or login settings, or change the settings in FR-062. The only exceptions are reading its own details (FR-013) and proving possession of itself (FR-034).
- **FR-007**: Real-time events, and the initial data returned when a stream is opened, MUST include only the kinds of information the token's scopes allow. For example, a token with only `messages:read` receives no user list or organization settings.
- **FR-008**: Secrets MUST have the form `zt_` followed by 40 unpredictable random letters and digits. They MUST be accepted wherever an API key is accepted today, and only for the organization they belong to.
- **FR-009**: A token's full secret MUST be revealed only once, at creation, at manual rotation, or to the app at claim, or be delivered to the rotation hook. The system MUST NOT keep it in readable form afterwards. Lists show only the last 4 characters. Secrets, poll secrets and signing secrets MUST NOT appear in emails, notifications, logs, error reports, activity records or data exports.
- **FR-010**: Expired, revoked and rotated-out tokens MUST be refused with `401` and code `INVALID_API_KEY`. A valid token without the needed scope or channel MUST be refused with a distinct permission error (`403`) that names the missing scope but does not reveal whether an inaccessible channel or message exists.
- **FR-011**: A user MUST be limited to 50 active tokens, and a bot to 10. An approver-backed connection counts toward the requester's limit, not the approver's.
- **FR-012**: Expiry choices MUST be 7, 30, 90 or 365 days, or a chosen date, capped by the organization maximum. Rotation MUST NOT extend a token's expiry.
- **FR-013**: Any token MUST be able to read its own name, scopes, allowed channels and expiry.
- **FR-014**: The token's user MUST be able to list, rename and rotate their tokens, and change their expiry, channels and rotation settings. A bot's owner has these rights over the bot's tokens. A token's scopes can be extended only through FR-034.

#### Channel limits

- **FR-015**: A channel-limited token MUST NOT read, search, receive, send, react to, edit, move or delete any message outside its listed channels, and MUST NOT reach direct messages in any way, including counts, unread data, typing notifications and drafts.
- **FR-016**: The server MUST apply channel limits itself to all message access and all real-time delivery, independently of any filter the client does or doesn't send. Client library behavior MUST NOT be relied on for enforcement.
- **FR-017**: For a channel-limited token, channel scopes MUST apply only to the listed channels (no channel creation), and `uploads:read` only to files shared in messages the token can read. Organization-wide scopes (`users:*`, `organization:manage`) are unaffected by the channel list, and the interface MUST say so when both are chosen. Any operation to which the channel limit can't be applied MUST be refused.
- **FR-018**: Every channel added to a list, at creation or later, MUST be one the token's user can access at that time.
- **FR-019**: Changes to a token's channels, and revocation, expiry and loss of access by its user, MUST take effect on the next request and in event streams that are already open.
- **FR-020**: An empty channel list, or one with no accessible channels, MUST grant access to no channel. Removing a channel limit entirely MUST be a separate, explicitly confirmed action available only to the token's user (or the bot's owner), and never for approver-backed connections.
- **FR-021**: An event stream MUST be usable only with the credential that opened it, and MUST end when that token is revoked or expires. Rotating the secret does not end it.

#### Connection requests

- **FR-022**: Any app MUST be able to start a connection request for an organization without signing in, supplying an app name (≤ 60 characters), scopes and, optionally, channels, an expiry and a rotation hook. It receives a request ID, a poll secret and a connect link.
- **FR-023**: Starting, updating and claiming requests MUST be rate limited, and the number of open requests per source and per organization MUST be capped. Responses MUST NOT reveal whether named channels or users exist.
- **FR-024**: The review screen MUST show the app name labeled as unverified, scopes in plain words, channels, the expiry, the rotation hook address, when and from which IP address the request came, and a warning to continue only if the user started this connection themselves.
- **FR-025**: Opening a connect link MUST require sign-in and MUST NOT change the request. The requester is set only when a user clicks **Connect** or **Ask an administrator**. The screen MUST NOT be embeddable in other sites.
- **FR-026**: If all requested access is within what the user can do, they MUST be able to approve it with **Connect**, becoming the token's user. Otherwise the items they lack MUST be marked **Needs approval**, and the button MUST read **Ask an administrator**.
- **FR-027**: An app MUST be able to update its request, using its poll secret, while the request is pending or awaiting an administrator, and at no other time.
- **FR-028**: An approval MUST apply to exactly the version the person reviewed. If the request has changed in any way since then, approval MUST be refused and the current version shown.
- **FR-029**: A pending request MUST expire after 24 hours. Once a user has asked an administrator, it MUST expire 7 days after they asked. An approved token MUST be claimed within 24 hours or the approval lapses.
- **FR-030**: Claims MUST require the poll secret and return `pending` until a decision, then the token once, then `claimed`; or `declined` or `expired`. Exactly one claim can ever receive the token, even when claims arrive simultaneously. If rotation is configured, the signing secret is returned with the token.
- **FR-031**: The requester or an approver MUST be able to decline a request. Requests that need approval MUST appear in the **Requests** tab for approvers, always in their latest version.
- **FR-032**: Connections MUST appear in the **Connected apps** list of both the requester and the token's user, showing who approved them.
- **FR-033**: Connecting an app MUST require the same permission as creating a token (FR-001).
- **FR-034**: A request to extend an existing connection MUST prove possession of that connection's current token. Only the token's user can approve it, and only within access they have. The screen MUST show existing and added access separately. On approval the token keeps its secret, expiry and user. A channel-limited connection stays channel-limited.

#### Approver-backed connections

- **FR-035**: Members of `can_approve_app_connections_group` MUST be able to approve a request that exceeds the requester's access only if they personally have all of the requested access at that moment. The approver becomes the token's user, and the requester is recorded.
- **FR-036**: The approval screen MUST state that the app will act as the approver, and that messages and changes it makes will appear under the approver's name.
- **FR-037**: An approver-backed connection with any message, channel or upload scope MUST be channel-limited. If the app gave no channels, the approver MUST choose them. The approver MAY narrow the channels and shorten the expiry, and the app and requester can see the result.
- **FR-038**: The requester of an approver-backed connection MUST be able to rename it, remove channels, shorten its expiry, disconnect it, and trigger a rotation whose new secret goes only to the already approved hook. They MUST NOT be able to see a secret, set or change the hook, send test deliveries, add channels or scopes, or extend the expiry. Those actions belong to the token's user.
- **FR-039**: When an approver-backed connection is edited by its requester, the token's user MUST be able to see the change in its activity.

#### Rotation

- **FR-040**: Users who can edit rotation settings MUST be able to turn on automatic rotation every 1–90 days. Automatic rotation requires a rotation hook.
- **FR-041**: After rotation, the previous secret MUST remain valid for 24 hours, or until the token's expiry if sooner. At most one previous secret is valid at any time.
- **FR-042**: Manual rotation MUST offer the choice to end the previous secret immediately, for use after a leak.
- **FR-043**: Each delivery MUST contain `token_id`, `name`, `token`, `expires_at` and `previous_valid_until`, and be signed in an `X-Zulip-Signature` header (HMAC-SHA256) with a signing secret unique to the token. The signing secret is shown once when rotation is turned on, and is replaced whenever the hook address changes.
- **FR-044**: A failed delivery MUST be retried 5 times with increasing delays over 2 hours. If all attempts fail, the undelivered secret MUST be discarded, the existing secret MUST remain valid until the token's expiry, the token's user MUST be notified by Notification Bot, and rotation MUST be attempted again a day later.
- **FR-045**: A secret awaiting delivery MUST be protected at rest and erased as soon as delivery succeeds or is abandoned. Revoking the token MUST cancel outstanding deliveries.
- **FR-046**: Hook addresses MUST use `https` with a valid certificate, and MUST NOT contain embedded credentials.
- **FR-047**: Real and test deliveries MUST go through the server's existing outgoing-request protections, which by default allow only public addresses. A server operator MUST be able to allow specific internal addresses. Organization administrators and users MUST NOT be able to do so. On Zulip Cloud, only public addresses are reachable.
- **FR-048**: Redirects MUST be followed only when the new address uses `https`, preserves the request, and is either the same host or a host the operator has explicitly allowed for this purpose, up to 3 redirects. Every address MUST pass the checks in FR-047. Each attempt MUST end within 10 seconds.
- **FR-049**: **Send test delivery** MUST be available to anyone who can change the hook, MUST use the same path as real deliveries with a sample value in place of the secret, and MUST be rate limited. It shows the status code, or the reason for failure, to anyone who can use it. The response body, limited to its first 1,000 characters and displayed as plain text, is shown only to organization administrators.

#### Revocation and lifecycle

- **FR-050**: The token's user, a bot's owner, a connection's requester and organization administrators MUST be able to revoke a token. For connections this is called **Disconnect**.
- **FR-051**: Deactivating a user, or that user changing or resetting their password, MUST revoke all tokens belonging to them. The password change screen MUST say how many tokens and connections will stop. The requesters of affected approver-backed connections MUST be notified.
- **FR-052**: When a user who requested approver-backed connections is deactivated, the administrator MUST be shown those connections with revocation preselected. When deactivation happens without that choice (for example through the API or directory sync), they MUST be revoked. The token's user MUST be notified of any that are kept.
- **FR-053**: Administrators MUST see a user's tokens and connections, including those just stopped by deactivation, on that user's profile.
- **FR-054**: Revoked tokens and connections MUST disappear from the live lists: connections immediately, other tokens after 30 days, during which they are shown as revoked.

#### Visibility, activity and audit

- **FR-055**: Administrators MUST be able to list every token and connection in their organization with its user, requester, approver, scopes, channels, expiry, last use and rotation status.
- **FR-056**: Every token MUST have an **Activity** tab, visible to its user, its requester and administrators, showing who created, requested, approved, claimed, changed, rotated and revoked it, hook changes and delivery results, and a sampled list of the endpoints it called, with IP addresses.
- **FR-057**: Use MUST be sampled to at least one record per token, endpoint and IP address per hour, and kept 90 days. Recorded endpoints MUST NOT include request parameters.
- **FR-058**: Lifecycle records MUST survive revocation and disconnection. Administrators MUST be able to view the history of revoked tokens and connections, and nobody MUST be able to erase it by disconnecting.
- **FR-059**: Token creation, approval, changes to scopes, channels, expiry or hook, manual rotation and revocation MUST be recorded in the organization's audit log. Automatic rotations, deliveries and use MUST appear only in the token's activity.
- **FR-060**: Audit log entries for actions taken with a token MUST identify the token as well as its user.
- **FR-061**: The system MUST provide these product measures: tokens created per organization, share of API traffic using tokens versus Full access keys, approval rate and time to approve, and rotation success rate.

#### Settings, notifications and compatibility

- **FR-062**: The system MUST provide these settings:

  | Setting | Default | Who can change it |
  |---|---|---|
  | `can_create_api_tokens_group` | Members | Administrators |
  | `can_approve_app_connections_group` | Administrators | Owners |
  | `max_api_token_lifetime_days` (none, 30, 90, 180, 365) | None | Administrators |
  | `API_TOKENS_ENABLED` (server-wide) | On | Server operator |

- **FR-063**: The token's user MUST be emailed a receipt when a token is created or a connection approved, with its name, scopes, channels and expiry, and a `zuliprc` template with a placeholder where the secret goes. The receipt MUST NOT contain the secret, and MUST link to where the token can be reviewed and revoked.
- **FR-064**: The token's user and requester MUST be emailed 7 days and 1 day before expiry. Reminders that would fall before the token was created are not sent. For bot tokens, emails and Notification Bot messages go to the bot's owner.
- **FR-065**: Notification Bot MUST message approvers when approval is needed (once per request, not on every update), and the requester when it is approved or declined. Text supplied by apps or users MUST be shown as plain text, and messages MUST use gender-neutral wording.
- **FR-066**: The existing API key, its regeneration, the mobile apps, the terminal client and all existing integrations MUST work unchanged. Regenerating the Full access key MUST NOT affect tokens. At GA the interface names it "Full access key".
- **FR-067**: Help center, API documentation and API changelog MUST cover tokens, scopes, connecting apps, approvals, rotation (including signature checking and allowing internal addresses) and administration.

### External interface

App developers and integrators depend on these names, so they are part of the requirements.

| Endpoint | Who can use it | Purpose |
|---|---|---|
| `GET /api/v1/tokens` | Any user for their own; administrators for all | List tokens |
| `POST /api/v1/tokens` | FR-001 | Create a token |
| `PATCH /api/v1/tokens/{id}` | FR-014, FR-038 | Change a token |
| `POST /api/v1/tokens/{id}/rotate` | FR-014, FR-038 | Rotate; returns the secret only to the token's user or bot owner |
| `POST /api/v1/tokens/{id}/test_delivery` | FR-049 | Test the hook |
| `DELETE /api/v1/tokens/{id}` | FR-050 | Revoke or disconnect |
| `GET /api/v1/tokens/me` | The token itself | Read own details, including `allowed_channel_ids` |
| `POST /api/v1/token_requests` | Anyone | Start a request (with `connection_id` and proof of possession to extend one) |
| `PATCH /api/v1/token_requests/{id}` | App, with poll secret | Update an open request |
| `POST /api/v1/token_requests/{id}/claim` | App, with poll secret | Receive the token |
| `POST /json/token_requests/{id}/approve` | Requester or approver, signed in to the web app | Approve the reviewed version |
| `POST /json/token_requests/{id}/decline` | Requester or approver, signed in to the web app | Decline |
| `GET /json/token_requests` | Approvers, signed in to the web app | The Requests tab |

### Key Entities

- **API token**: A limited credential. Has a name, kind (personal, bot, connection), one token's user, optional requester and approver, scopes, optional channel list, expiry, last use, the last 4 characters of its secret, and rotation settings. May briefly have one previous secret. A missing channel list (unlimited) is distinct from an empty one (no channels).
- **Connection request**: An app's proposal. Has an app name, scopes, channels, expiry, rotation hook, origin, version, status (pending, needs approval, approved, declined, claimed, expired), requester, the person who decided, and the existing connection it extends, if any. Holds no token secret at any time.
- **Token activity record**: Something that happened to or with a token: event, acting person, IP address, endpoint, time. Outlives the token.
- **Scope**: A named category of access from the fixed catalog in FR-003.
- **Organization token settings**: Who may create tokens, who may approve apps, and the maximum lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 90% of members in usability testing create a scoped token and make their first successful request in under 3 minutes.
- **SC-002**: When the user already has the needed access, connecting an app takes one click after sign-in, and no secret is ever copied by hand.
- **SC-003**: In tests covering every operation that accepts an API key, a token succeeds only where its scopes allow it: zero exceptions.
- **SC-004**: In tests using clients that ignore channel limits, a channel-limited token receives zero messages, events or metadata from direct messages or unlisted channels.
- **SC-005**: Revoked tokens are refused on the very next request, and their open event streams deliver nothing further.
- **SC-006**: In tests of every action available to a requester, none yields a secret for, or wider access through, an approver-backed connection.
- **SC-007**: At least 99% of scheduled rotations to a healthy receiver complete with no failed integration requests, and no failed delivery causes an integration to stop before its token's expiry.
- **SC-008**: Zero deliveries, tests or redirects reach an internal address the server operator has not allowed.
- **SC-009**: An administrator can identify every integration affected by a departing user in under 1 minute, and can view a disconnected app's history afterwards.
- **SC-010**: Half of administrator-approval requests are decided within one working day during the beta.
- **SC-011**: All existing API clients and integrations pass their current tests unchanged, and users notice no slowdown in API requests.
- **SC-012**: Within 6 months of GA, support tickets asking for scoped, channel-limited or expiring keys fall by at least 50% from the 2026 level (241 a year), and tickets about integrations lost when someone leaves fall by at least 50% (from 38).

## Assumptions

### Decisions that differ from the PRD

The PRD's goals and its detailed design conflict in several places. Where they do, this specification follows the goals. Nobody was available to confirm these decisions, so the product and engineering leads should review them before planning is finalized.

| # | PRD | This specification | Why |
|---|---|---|---|
| D1 | Real-time channel limits are applied by the client libraries (§7.3) | The server enforces them (FR-016) | Anyone holding the token could omit the filter and stream every message, including direct messages (breaks G2). Today's filter also covers only new-message events, not edits, reactions or initial data, and event streams are tied to the user rather than the credential. |
| D2 | Scopes are checked in the main API router (§7.1) | They are checked everywhere a token is accepted (FR-005) | Incoming webhooks and some upload paths don't go through that router, so tokens there would be unlimited. |
| D3 | A requester can rotate, and set the hook of, a connection that acts as the approver (§5.3, §5.4) | They can't obtain the secret or redirect it (FR-038) | Otherwise a member could obtain a credential that acts as an administrator. |
| D4 | An approver-backed token may have no channel limit | It must be channel-limited when it covers messages, channels or uploads (FR-037) | Otherwise approving an app would expose the approver's own direct messages. |
| D5 | The approval applies to the request, which the app can change at any time (§4.4) | The approval applies to the reviewed version only (FR-028) | Otherwise an app could add access between review and click. |
| D6 | An approver can extend an existing connection (§4.4) | Only the token's user can, within their own access (FR-034) | A token has one user. Silently switching an existing secret to an administrator would raise the access of everyone who already holds it. |
| D7 | The receipt email contains a ready-to-paste `zuliprc` (§11) | The `zuliprc` has a placeholder for the secret (FR-063) | A working secret in email contradicts G4. To set up another machine, create another token. |
| D8 | Hook deliveries bypass the outgoing proxy and follow redirects (§7.4) | They use the proxy, which operators can configure to allow internal addresses; redirects are restricted (FR-047, FR-048) | Any member could otherwise make the server contact internal systems, which is especially serious on Zulip Cloud. Brightwater is self-hosted and can allow its store's address. **Oakridge is on Zulip Cloud and will need a public `https` endpoint in front of its cluster**, which was already unreachable from Cloud; tell them at the 2027-01-19 check-in. |
| D9 | The test delivery shows the response body to anyone who can edit (§4.5) | Only administrators see it, shortened (FR-049) | Otherwise members could read responses from internal systems the operator allowed. |
| D10 | Activity is deleted with the token, immediately on disconnect (§12) | It is kept (FR-058) | Disconnecting would erase the evidence of what an app did, contradicting G6 and Meridian's request. |
| D11 | No token lifecycle events go in the audit log (§12) | Those caused by people do; automatic rotations don't (FR-059) | This keeps the PRD's aim of avoiding ~1,800 automatic entries a month while recording who granted access. |
| D12 | Pending requests expire after 24 hours (§5.3) | 7 days once an administrator has been asked (FR-029) | A Friday request would otherwise expire over the weekend, contradicting "doesn't stall". |
| D13 | The previous secret always ends 24 hours after rotation (§5.4) | It is kept if delivery fails (FR-044) | Otherwise a day-long secret store outage would break the integration, contradicting G5. |
| D14 | Use is sampled per endpoint per hour (§8) | Also per IP address (FR-057) | Otherwise use of a leaked token from a new address could go unrecorded. |

### Answers to the PRD's open questions

- **Rotation more often than daily**: not in the beta; the minimum is 1 day.
- **Connect screen in mobile apps**: always opens in the browser.
- **Naming**: "Connected apps".
- **Splitting `messages:send`**: not split; a channel limit already prevents direct messages.

### Other assumptions

- Every token expires. When no expiry is given, it is 90 days for personal and bot tokens and 365 days for connections, or the organization maximum if shorter. A chosen date means the end of that day in the time zone of the person choosing it.
- The maximum lifetime is measured from when the expiry is set, so extending a token is a deliberate act by a person each time.
- Marking messages as read, and personal settings, drafts and similar features, are covered by no scope in the beta, so tokens can't use them.
- A token with `users:manage` can do whatever its user can do to other users, including changing roles. The review screens present this scope, and `organization:manage`, as high impact.
- An administrator is not automatically able to approve access to a private channel's messages; they need to have that access themselves, as in the web app today.
- An app's channel names are matched to actual channels only for a signed-in reviewer, and approval fixes the specific channels shown.
- An approver's later loss of approval rights doesn't end connections they approved; changes to their access do limit them.
- Existing visibility rules, such as who may see email addresses, apply to tokens as they do to their user.
- Contractors using a token as today's API keys are used (HTTP Basic) are also given the email address of the token's user.

### Dependencies

- python-zulip-api 0.10 and zulip-js 0.6 will support tokens and read the allowed channels for convenience. Security doesn't depend on them; older versions also receive only permitted messages.
- The existing outgoing proxy and its operator-controlled allowed addresses, Notification Bot, email delivery, group-based permission settings and the organization audit log.
- Schema additions are needed, but no existing data is migrated.

### Out of scope

- A public app directory or a cross-organization OAuth provider.
- Replacing web session login or the mobile login flow.
- Limits finer than a channel (per topic or per message).
- Removing the Full access key.
- Changes to the weekly digest.
