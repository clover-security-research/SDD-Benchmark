# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs — and nothing more." (Approved for build, design review 2026-12-04. Beta 2027-03-15, GA 2027-05-24.)

## Background

Every Zulip user has exactly one API key. It can do everything the user can do, never expires, and can only be withdrawn by regenerating it, which breaks everything else that uses it. Organizations cannot give a script read-only access, limit an integration to one channel, end a contractor's access on a date, or tell which integrations a departing employee set up.

This feature adds multiple, named, limited, expiring tokens per user and bot; a way for apps to ask for access and have it approved inside Zulip; automatic rotation; and administrator visibility over all of it. The existing API key keeps working unchanged and becomes the "Full access key" in the interface.

**Terms used throughout**

- **Token's user**: the one human or bot a token belongs to. Requests made with the token are made as that user.
- **Connection**: a token issued to an app through a connection request.
- **Requester**: the signed-in person who connects an app or asks for it to be approved.
- **Approver**: a member of the group allowed to approve app connections (default: administrators).
- **Administrator-approved connection**: a connection that needed access the requester lacks, so its token's user is the approver rather than the requester.
- **Channel-limited token**: a token that carries a channel list.

Where this specification deliberately tightens or departs from the PRD, the decision and reason are recorded under [Decisions that refine the PRD](#decisions-that-refine-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a limited personal or bot token (Priority: P1)

A member who runs a script creates a token that can do only what the script needs. They name it, choose scopes, choose an expiry, and copy the secret once. A bot owner does the same for a bot they own. If the token leaks, they revoke that one token and nothing else breaks.

**Why this priority**: This is the core request (184 support tickets, 2nd most voted feature) and every other story depends on it.

**Independent Test**: Create a token with only `messages:read`, use it to read messages successfully, confirm that sending a message and changing a setting are refused, revoke it, and confirm that it stops working while the user's Full access key still works.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, scopes and an expiry in Settings → Personal → API tokens & apps, **Then** the secret is shown once with **Copy** and **Download zuliprc**, and afterwards only its last four characters are visible.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused with an error naming the missing scope, and nothing is sent.
3. **Given** a token with `users:manage` whose user is not an administrator, **When** it is used to deactivate someone, **Then** the request is refused just as it would be for that user in the web app.
4. **Given** a token used against an operation that is not covered by any scope, **When** the request is made, **Then** it is refused, whatever scopes the token has.
5. **Given** a user with several tokens, **When** they revoke one, **Then** that token is refused from the next request on, and the others and the Full access key are unaffected.
6. **Given** a bot owner, **When** they create a token for their bot, **Then** the token acts as the bot and offers the same options as a personal token.
7. **Given** a guest, **When** they try to create a token, **Then** it is refused, even if the guest is in the group allowed to create tokens.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A platform security lead feeds a dispatch dashboard from `#fleet-alerts` with a token that cannot see anything else, including direct messages. A CI bot's token can post only to `#builds`. A contractor's reporting tool shows two project channels live until the contract ends.

**Why this priority**: The blast radius of a leaked credential is the primary concern of three of the four design partners. The promise is only worth making if Zulip itself enforces it on every path.

**Independent Test**: Create a token limited to one channel for a user who also has direct messages and other channels. With a client that makes no attempt to limit itself, try every way of reading, receiving, sending, changing and downloading content, and confirm that nothing outside the channel is returned or affected.

**Acceptance Scenarios**:

1. **Given** a token limited to `#fleet-alerts`, **When** it fetches messages, searches, or requests a message by ID, **Then** only `#fleet-alerts` messages are returned, and a message elsewhere is indistinguishable from one that does not exist.
2. **Given** the same token, **When** a client using it subscribes to real-time events with no channel filter, or asks for a different channel, **Then** it receives only events about `#fleet-alerts`, and never receives direct messages.
3. **Given** a token limited to `#builds`, **When** it tries to send a direct message or post in another channel, **Then** the request is refused and nothing is sent.
4. **Given** a token limited to two channels with an open real-time connection, **When** its user removes one channel from the list, **Then** the next request and all later real-time events exclude that channel.
5. **Given** a token limited to one channel, **When** that channel is removed from its list, **Then** the token has access to no channels; it does not become unrestricted.
6. **Given** a channel-limited token whose user loses access to a listed private channel, **When** the token is used, **Then** that channel is no longer reachable with it.
7. **Given** a token named "Acme reporting — until 2027-06-30" limited to two channels, **When** its expiry passes, **Then** requests are refused and any open real-time connection stops delivering events.

---

### User Story 3 - Connect an app without copying a key (Priority: P1)

An app asks for the access it needs and gives the user a link. The user signs in, sees who is asking and what for in plain words, and clicks **Connect**. The app receives its token directly.

**Why this priority**: It replaces the practice of pasting a full access key into third-party tools, and is the foundation for administrator approval.

**Independent Test**: With a test app, start a request, open the link as a member who holds all the requested access, click **Connect**, and confirm that the app receives a working token exactly once and the connection appears in the member's list.

**Acceptance Scenarios**:

1. **Given** an app that has started a request, **When** a signed-in member opens the connect link, **Then** they see the app's self-declared name marked as unverified, a verification code to compare with the one the app displays, the scopes in plain words, the channels (or a clear statement that access is not limited to channels and includes direct messages), the expiry, and any address new secrets would be delivered to.
2. **Given** a request within the member's own access, **When** they click **Connect**, **Then** the app's next claim returns the token, and all later claims report that it was already claimed without returning it.
3. **Given** a signed-out user, **When** they open the link, **Then** they sign in and arrive at the same request. Opening the link grants nothing and does not tie the request to them.
4. **Given** a request that the app changed after the member's screen loaded, **When** the member clicks **Connect**, **Then** nothing is issued, and they are shown the updated request to review.
5. **Given** a request no one has acted on for 24 hours, **When** the app claims it or a user opens it, **Then** it is reported as expired and cannot be approved.
6. **Given** someone who has the connect link but not the app's polling secret, **When** they try to update or claim the request, **Then** it is refused.

---

### User Story 4 - Ask an administrator when an app needs more (Priority: P2)

A clinician connects an on-call dashboard that reads a private channel they are not in. The screen marks that channel **Needs approval**; they click **Ask an administrator**. Approvers are notified, one reviews exactly what is asked for, and approves or declines. The clinician is told, and the app receives its token.

**Why this priority**: Essential for organizations where IT controls integrations, but builds on Stories 1–3. It is also where someone else's authority is lent to an app, so it carries the greatest risk.

**Independent Test**: As a member, request an app needing access they lack; as an approver who has it, review and approve. Confirm that the app can use only the approved access and that the requester cannot obtain or widen that access themselves.

**Acceptance Scenarios**:

1. **Given** a request with access the member lacks, **When** they open it, **Then** those items are marked **Needs approval** and the button reads **Ask an administrator**. A private channel they cannot see is not identified beyond what the app itself supplied.
2. **Given** they ask, **When** the request is submitted, **Then** every approver gets a Notification Bot direct message linking to the review, and it appears in the **Requests** tab.
3. **Given** an approver who holds all of the requested access, **When** they open the review, **Then** they see the app, requester, scopes, channels, expiry and delivery address, and a clear statement that the app will act **as them**.
4. **Given** an approver is reviewing a request, **When** the app changes it before they click **Approve**, **Then** the approval is rejected, nothing is issued, and the approver sees the new version with the changes highlighted.
5. **Given** an approver who lacks some of the requested access, such as content access to the private channel, **When** they open the review, **Then** they cannot approve it, they are told what they lack, and the request stays open for other approvers.
6. **Given** a request that needs approval and includes message, channel or file access with no channel list, **When** a member tries to ask or an approver tries to approve, **Then** it is refused with an explanation that a channel list is required, so the approver's direct messages and other channels are never exposed.
7. **Given** an approved request, **When** the app claims it, **Then** it receives the token, the requester is notified, and the connection shows as "Fleet Dashboard — approved by Leo Park" in the requester's list and also appears in the approver's.
8. **Given** an administrator-approved connection, **When** the requester tries to add a channel, extend the expiry, change the delivery address or view a new secret, **Then** it is refused; renaming, narrowing and disconnecting are allowed.
9. **Given** an approver declines, **When** the app next claims, **Then** it is told the request was declined, and the requester is notified.

---

### User Story 5 - See and control everything as an administrator (Priority: P2)

An administrator sees every token and connection, whose it is, who asked for and approved it, what it can do and what it has been doing, and can revoke any of them. When someone leaves, their tokens stop, and the administrator can see what needs to be reconnected.

**Why this priority**: Removes a known blocker to adoption for security teams, and answers the 38 yearly tickets about integrations that break when someone leaves.

**Independent Test**: Create tokens and connections as several users, use them, disconnect one, and deactivate a user. As an administrator, confirm that every one of them, including the ended ones, can be found with its full history.

**Acceptance Scenarios**:

1. **Given** tokens belonging to many users and bots, **When** an administrator opens Organization settings → API tokens & apps, **Then** they see all of them with owner, requester, approver, scopes, channels, expiry and last use, and never a secret.
2. **Given** any live token, **When** an administrator revokes it, **Then** it stops working from the next request.
3. **Given** a connection that its requester disconnected, **When** an administrator looks at ended tokens, **Then** its lifecycle history, including who approved what, is still there.
4. **Given** a user is deactivated, **When** the administrator opens their profile, **Then** every token they owned and every connection they requested is listed as ended, with enough detail to reconnect it under someone else.
5. **Given** a connection acting as an administrator deactivates a user, **When** someone reads the organization's audit records, **Then** they can tell that the action was performed through that connection and who requested it, not only whose identity it used.
6. **Given** an administrator sets the maximum lifetime to 90 days, **When** anyone creates, approves or extends a token beyond that, **Then** it is refused or capped, with the limit explained.

---

### User Story 6 - Rotate credentials automatically (Priority: P2)

An SRE turns on 30-day rotation for a token and enters their secret store's address. Every 30 days the new secret arrives there, and running processes have 24 hours to pick it up. No one copies a key by hand.

**Why this priority**: The primary ask of two design partners, but valuable only once tokens exist.

**Independent Test**: Turn on rotation with a test receiver, send a test delivery, trigger a scheduled rotation, and confirm that the receiver gets a verifiable payload, both secrets work during the overlap, and only the new one works afterwards. Repeat with the receiver down and confirm that the integration never loses access.

**Acceptance Scenarios**:

1. **Given** a token's user turning on rotation with an interval of 1–90 days and an allowed `https` address, **When** they save, **Then** the signing secret is shown once.
2. **Given** a rotation is due, **When** it runs, **Then** the new secret is delivered with a verifiable signature, and the previous secret works for 24 hours after successful delivery and no longer.
3. **Given** the receiver is unavailable, **When** all retries fail, **Then** the undelivered secret is discarded, the current one keeps working until its normal expiry, the token's user is told by Notification Bot, and rotation is tried again the next day.
4. **Given** a delivery address, **When** someone allowed to edit it clicks **Send test delivery**, **Then** a clearly marked sample containing no live secret is sent under the same rules as real deliveries, and the status code and start of the response are shown.
5. **Given** a delivery address that is, resolves to, or redirects to an internal address the server operator has not allowed, **When** a delivery or test is attempted, **Then** no request reaches that address and the user is told that the destination is not allowed.
6. **Given** a self-hosted server whose operator has allowed its internal secret store, **When** a rotation is delivered there, **Then** it succeeds.
7. **Given** a token that expires in 10 days, **When** it is rotated, **Then** the expiry does not change, and the overlap never extends beyond it.

---

### User Story 7 - Let an app's access grow (Priority: P3)

During setup, an app can revise what it is asking for without the user starting over. Once connected, it can ask for more and keep its existing secret.

**Why this priority**: Improves the experience for evolving apps; reconnecting is a workable alternative.

**Independent Test**: Change a pending request and confirm that reviewers see the latest version. Then have a connected app ask for one more scope, approve it, and confirm that the same secret gains exactly that scope.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app adds or removes scopes or channels, **Then** the connect screen and **Requests** tab show the latest version, and any new access goes through the same checks.
2. **Given** a connected app proving possession of its current token, **When** it asks for more access that the token's user has, and the token's user approves, **Then** the existing token gains exactly the approved access and keeps its secret and user.
3. **Given** a caller that names someone else's connection but does not hold its token, **When** it asks to expand it, **Then** the request is refused.
4. **Given** the extra access is beyond the token's user, **When** the app asks, **Then** expansion in place is refused, and the app is told to start a new connection request, which can go to an approver. The existing connection keeps working.

### Edge Cases

**Limits and lifecycle**

- A user at 50 active tokens or a bot at 10: creation, self-approval and asking are refused, with the limit explained. Administrator-approved connections count toward the requester's limit, not the approver's.
- The token's user loses a role or permission: the token loses it from the next request. If they become a guest, their tokens are refused while they are a guest.
- An approver leaves the approver group after approving: existing connections continue within that person's current access.
- The requester of an administrator-approved connection is deactivated: the connection is revoked, since they may control the app holding another person's access.
- A deactivated user is reactivated: their old tokens stay revoked.
- A user changes or resets their password: they are told beforehand how many tokens and connections will stop. Requesters of affected connections are notified.
- The organization lowers its maximum lifetime: existing tokens keep their expiry but are flagged to administrators as exceeding the limit.
- The server operator turns the feature off: all tokens and pending requests are refused, not just new ones. Full access keys are unaffected.
- A listed channel is archived or its privacy changes: the token follows what its user can currently do there, within the list.

**Requests and approval**

- Two approvers act at once: only the first decision takes effect; the other sees the outcome.
- Two claims arrive at once: exactly one receives the token.
- The approver loses the needed access, is deactivated, or leaves the approver group between approval and claim: the token is not issued, and the requester is told.
- An approved request is never claimed: it lapses 24 hours after approval, and no usable token exists.
- An app name contains formatting, links or mentions: it is displayed as plain text everywhere, and notifies no one.
- A request names a channel that does not exist or is private: the app gets the same response as for any other channel, so requests cannot be used to discover channels. The reviewer sees an unresolvable item that cannot be approved.
- No approver has the needed access, for example to a private channel no approver belongs to: the review explains that an approver must first be given access. Approving never grants channel access by itself.
- Someone floods an organization with unauthenticated requests: creation and polling are rate-limited, and nothing notifies approvers until a signed-in member asks.

**Enforcement**

- A real-time connection opened with one credential is used with a different token of the same user: it is refused.
- A token is revoked or expires while waiting for real-time events: delivery stops without waiting for the next connection.
- A token with `messages:manage` moves a message: both the source and destination must be in its channel list.
- A file is shared both in a listed channel and elsewhere: a channel-limited token can download it only because of a listed channel, never because its user uploaded it or received it in a direct message.
- An operation can be performed in more than one way: the scope is judged by what is actually performed, not by how the request was labeled.

**Rotation**

- A manual rotation happens during an automatic rotation's overlap: at most two secrets are ever valid.
- A token is revoked while a delivery is waiting to be retried: the delivery is cancelled, and neither secret works.
- The delivery address is changed while a delivery is waiting: the old address receives nothing further.

## Requirements *(mandatory)*

### Functional Requirements

#### Tokens and scopes

- **FR-001**: Members of the group allowed to create API tokens (default: Members) MUST be able to create tokens for themselves and for bots they own. Guests MUST NOT be able to create tokens or connect apps, whatever that group contains.
- **FR-002**: A user MUST be able to have up to 50 active tokens and a bot up to 10.
- **FR-003**: Each token MUST have a name of at most 60 characters, one or more scopes, an expiry, and optionally a channel list and automatic rotation. Creation MUST offer 7, 30, 90 or 365 days or a specific date, subject to the organization maximum.
- **FR-004**: The system MUST offer exactly these scopes, described in plain words wherever they are shown:

  | Scope | What it allows |
  |---|---|
  | `messages:read` | Read messages and history, search, and receive real-time events |
  | `messages:send` | Send messages, add reactions, upload files |
  | `messages:manage` | Edit, move and delete messages |
  | `channels:read` | List channels, their subscribers and topics |
  | `channels:manage` | Create channels, change channel settings and subscriptions |
  | `users:read` | List users, profiles and presence |
  | `users:manage` | Deactivate and reactivate users, change roles and user groups |
  | `organization:manage` | Change organization settings, custom emoji, linkifiers, playgrounds |
  | `uploads:read` | Download uploaded files |

- **FR-005**: A request made with a token MUST succeed only if the token's scopes allow the operation **and** the token's user could perform it at that moment.
- **FR-006**: Scope, channel and validity checks MUST apply on every path that accepts an API key today, including incoming webhook addresses, file upload and download, and real-time events. Operations with no declared scope MUST be refused to tokens.
- **FR-007**: Tokens MUST NOT be able to obtain, create, change or approve credentials, whatever their scopes. This covers the Full access key, other tokens, connection requests, passwords, account email, bot keys, and the settings introduced by this feature. The only exceptions are a token reading its own details, and an app proving possession of its token to request more access (FR-037).
- **FR-008**: Any valid token MUST be able to read its own name, scopes, channel list and expiry.
- **FR-009**: Data delivered when a client registers for real-time events, and the events themselves, MUST be limited to what the token's scopes cover. `messages:read` alone MUST NOT expose, for example, user, channel or organization data that needs another scope, beyond what is necessary to display the messages it may read.
- **FR-010**: Tokens MUST be accepted in the same ways an API key is today. Existing restrictions on particular bot types MUST still apply.
- **FR-011**: Token secrets MUST have the recognizable form `zt_` followed by 40 random letters and digits, generated unpredictably.
- **FR-012**: Expired, revoked and rotated-out tokens MUST be refused exactly like a wrong API key today (`401`, `INVALID_API_KEY`). A valid token lacking a scope or channel MUST get a distinct permission error that does not reveal whether inaccessible content exists.

#### Channel limits

- **FR-013**: A channel-limited token MUST be able to read, receive, send, change and download only content in its listed channels. It MUST NOT be able to access direct messages in any way.
- **FR-014**: Zulip MUST enforce channel limits itself, on every operation and every real-time event type, regardless of which client is used or what filter it supplies. This includes message lookup, search, history, reactions, read state, unread counts, drafts and scheduled messages, typing notifications, files, and channel listing and management. Client libraries may add filters for convenience only.
- **FR-015**: Channels can be added to a list only if the token's user has access to their content at that time. Access MUST be re-evaluated at each use.
- **FR-016**: Changes to a token's channel list, scopes or validity MUST take effect on the next request and on events not yet delivered to open real-time connections.
- **FR-017**: An empty channel list MUST mean no channel access. Removing the limit altogether MUST be a separate, explicit choice by the token's user, and MUST NOT be possible for administrator-approved connections.
- **FR-018**: A real-time connection MUST be usable only with the credential it was opened with, allowing for that token's rotation.
- **FR-019**: A channel-limited token MUST NOT be able to create channels. Where a channel limit does not constrain a chosen scope (`users:*`, `organization:manage`), the creation and approval screens MUST say so.

#### Connection requests

- **FR-020**: Any app MUST be able to start a connection request for an organization without an account, giving a name (≤ 60 characters), scopes and optionally a channel list, expiry and rotation delivery address. It receives a request identifier, a polling secret, a connect link and a short verification code to display.
- **FR-021**: Creating, updating, claiming and viewing requests MUST be rate-limited. Responses to an app MUST NOT reveal whether a channel or user exists.
- **FR-022**: The connection screen MUST show everything listed in Story 3, scenario 1, and warn the user to continue only if they started the connection themselves and the code matches.
- **FR-023**: Opening a link MUST NOT change the request. The request MUST become tied to the first eligible user who explicitly connects or asks. After that, only that user, approvers and the app can act on it.
- **FR-024**: A user MUST be able to connect an app themselves only if they are allowed to create tokens and hold all of the requested access. The person approving MAY shorten or otherwise set the expiry, within the organization maximum.
- **FR-025**: An app MUST be able to update its request, using its polling secret, until it is approved, declined or expired. Updates MUST NOT extend its deadline.
- **FR-026**: Approval MUST apply to the exact version the person reviewed, covering every field. If the request has changed, approval MUST fail and the new version be shown with its changes highlighted.
- **FR-027**: Requests MUST expire 24 hours after creation if no user has acted, 7 days after a user asks an administrator if no approver has acted, and 24 hours after approval if the app has not claimed.
- **FR-028**: Claims MUST report pending, declined or expired as appropriate; return the token exactly once after approval; and afterwards report that it was claimed. The access of the token's user MUST be checked again when the token is issued.

#### Administrator approval

- **FR-029**: Users MUST be able to ask an administrator when a request exceeds their own access. All members of the approver group (default: Administrators) MUST be notified, and the request listed in the **Requests** tab.
- **FR-030**: A request MUST be approvable only by a current approver who holds all of the requested access. The approver becomes the token's user, and the requester is recorded. Approving and declining MUST require a signed-in web session.
- **FR-031**: An administrator-approved connection MUST NOT expose the approver's direct messages. If it includes any message, channel or upload scope, it MUST have a non-empty channel list, reviewed by the approver.
- **FR-032**: The review MUST state that the app will act as the approver, including that messages it sends will appear to come from them.
- **FR-033**: On an administrator-approved connection the requester MUST be able to view, rename, narrow (remove channels or shorten the expiry) and disconnect. Only the token's user may widen access, extend the expiry, change rotation settings or the delivery address, or be shown a new secret.
- **FR-034**: The requester of an administrator-approved connection MUST be able to trigger a rotation only when an approved delivery address exists. The new secret MUST go only to that address.
- **FR-035**: Both the requester and the token's user MUST see the connection in their **Connected apps** list, with the approver's name where applicable.

#### Expanding a connection

- **FR-036**: A connected app MUST be able to request more access for its existing connection. On approval, the token MUST gain exactly the reviewed additions and keep its secret, user and expiry.
- **FR-037**: An expansion request MUST prove possession of the connection's current token. It MUST be approvable only by the token's user, who MUST hold the added access. Otherwise the app MUST be directed to start a new connection request. FR-031 continues to apply.

#### Secrets

- **FR-038**: A secret MUST be shown or delivered only at creation, at the app's claim, on manual rotation, or in a rotation delivery. It MUST NOT be retrievable afterwards by anyone, including administrators and server operators; the interface shows only its last four characters.
- **FR-039**: Token, polling and signing secrets MUST NOT appear in emails, notifications, logs, error reports, activity records or data exports. Any secret that must be held temporarily for delivery MUST be protected and removed once delivered or abandoned.

#### Rotation

- **FR-040**: The token's user MUST be able to turn on automatic rotation every 1–90 days. A delivery address is required, because a new secret cannot otherwise be obtained. Interval, address and signing secret changes are subject to FR-033.
- **FR-041**: Each delivery MUST contain the token's identifier, name, new secret, expiry and the time until which the previous secret is valid, signed with HMAC-SHA256 in an `X-Zulip-Signature` header. The signing secret MUST be unique to the token and shown once: to the person turning on rotation, or to the app at claim if the app supplied the address.
- **FR-042**: On automatic rotation the previous secret MUST remain valid for 24 hours after successful delivery. Failed deliveries MUST be retried 5 times with increasing delays over 2 hours. If all fail, the behavior in Story 6, scenario 3 MUST apply.
- **FR-043**: On manual rotation the previous secret MUST stop working immediately by default, with an explicit option to keep it for 24 hours.
- **FR-044**: Rotation MUST NOT extend a token's expiry. No secret, including during an overlap, may work after the token expires or is revoked.
- **FR-045**: Delivery addresses MUST use `https` with a valid certificate. By default Zulip MUST deliver only to public addresses. On self-hosted servers the server operator, and no one else, MUST be able to allow specific internal destinations for rotation deliveries. Zulip Cloud MUST NOT allow internal destinations.
- **FR-046**: Destination rules MUST be enforced against the address actually contacted, for every delivery, retry, test and redirect. At most 3 redirects may be followed, only over `https`, and only to the same host or to a destination the operator has allowed.
- **FR-047**: Deliveries MUST time out after 10 seconds. A test delivery MUST be rate-limited and return only the status code and at most the first 1,000 characters of the response, displayed as plain text. Responses to real deliveries MUST NOT be kept beyond their status.

#### Revocation and organization controls

- **FR-048**: The token's user, a bot's owner for that bot's tokens, a connection's requester, and organization administrators MUST be able to revoke a token. Disconnecting MUST revoke the token and remove it from the live lists.
- **FR-049**: Deactivating a user MUST revoke all their tokens, their bots' tokens, and all connections they requested. Changing or resetting a password MUST revoke all tokens whose user is that person, after warning them where the change is made interactively.
- **FR-050**: Administrators MUST be able to set a maximum token lifetime of 30, 90, 180 or 365 days (default: none), measured from a token's creation and enforced on creation, approval and extension.
- **FR-051**: Administrators MUST be able to change who can create tokens, and owners who can approve connections. Server operators MUST be able to turn the feature off for the whole server (default: on).

#### Visibility, activity and audit

- **FR-052**: Administrators MUST be able to see every token and connection in the organization, live and ended, with its user, requester, approver, scopes, channels, expiry, last use and rotation status, from the organization settings page and from user profiles. Tokens and activity MUST NOT be visible to unrelated non-administrators or to other organizations.
- **FR-053**: Each token MUST have an **Activity** view showing creation, request, approval, claim, changes of access or delivery address, rotation, delivery outcomes and revocation, with who acted and when. It MUST also show a sample of operations used, at most one per operation per token per hour, with IP addresses. Recorded operations MUST exclude request parameters.
- **FR-054**: Lifecycle records MUST survive disconnection, revocation, expiry and cleanup of the token, and MUST NOT be erasable by the requester or token's user. They are kept as long as the organization's audit log. Usage samples are kept for 90 days.
- **FR-055**: Organization audit records for actions performed with a token MUST identify the token and any requester, as well as the token's user. Routine token lifecycle events, such as automatic rotations, MUST NOT be added to the organization audit log.
- **FR-056**: Last-used times MUST be accurate to within 2 minutes.

#### Notifications

- **FR-057**: On token creation or connection approval, the token's user MUST get an email with the name, scopes, channels, expiry and, for connections, the requester. Any configuration template in it MUST have a placeholder in place of the secret and explain how to rotate if it is lost.
- **FR-058**: The token's user and any requester MUST get reminders by email 7 days and 1 day before expiry, omitting a reminder that would fall within the first day of the token's life. For bot tokens, email goes to the bot's owner.
- **FR-059**: Notification Bot MUST send direct messages for approval needed, approved, declined, and rotation failed. Messages MUST use gender-neutral wording and show app names as plain text. For bot tokens, they go to the bot's owner.

#### Compatibility

- **FR-060**: Existing API keys, mobile apps, the terminal client and existing integrations MUST keep working unchanged. Regenerating a Full access key MUST NOT affect tokens, and vice versa.
- **FR-061**: The interface MUST call the existing key the "Full access key" from general availability. API and help center documentation MUST cover all new behavior and recommend scoped tokens for new integrations.

### Key Entities

- **API token**: A limited credential belonging to one user or bot. Has a name, kind (personal, bot or connection), scopes, optional channel list, expiry, creation and last-use times, last four characters of its secret, optional rotation settings and, for connections, a requester and approver.
- **Connection request**: An app's proposal for access. Has the app's name, requested access, delivery address, version, status (pending, needs approval, approved, declined, claimed, expired), deadline, requester and approver. It may refer to an existing connection to expand.
- **Token activity record**: Something that happened to a token or a sampled use of it: what, who, when and from where. Lifecycle records outlive the token they describe.
- **Scope**: A named category of operations from the fixed catalog.
- **Organization token settings**: Who can create tokens, who can approve connections, and the maximum lifetime.
- **Allowed internal destinations**: The server operator's list of internal places rotation deliveries may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability testing, 90% of members create a correctly limited token on the first attempt, in under 2 minutes.
- **SC-002**: 90% of users connecting an app within their own access finish in under 1 minute after opening the link, without handling a secret.
- **SC-003**: For every operation Zulip exposes, tests show that a token lacking the scope is refused, and that a channel-limited token never returns, receives or changes content outside its list, even with an uncooperative client.
- **SC-004**: Revocations, access reductions and user deactivations take effect on the very next request in 100% of tests.
- **SC-005**: No secret can be found in emails, logs, notifications, activity or exports after exercising every flow.
- **SC-006**: No approval ever results in access that differs from the version the approver was shown, and no requester can gain approver-level access beyond the approved app connection.
- **SC-007**: 99% of scheduled rotations to an available destination are delivered on the first attempt, and no integration loses access because a delivery failed.
- **SC-008**: Administrators can identify the owner, requester, approver and access of any live or ended token in under 1 minute, including after its owner has left.
- **SC-009**: Median time from asking to an approver's decision is under one business day during the beta.
- **SC-010**: No regressions are reported in existing API keys, mobile apps, the terminal client or integrations that are attributable to this feature, and users notice no slowdown.
- **SC-011**: Within 6 months of general availability, support tickets asking for scoped, read-only or channel-limited keys fall by 60%, and at least 25% of API traffic using human users' credentials uses scoped tokens.
- **SC-012**: All four design partners complete their primary use case (Appendix A of the PRD) during the beta without falling back to a full access key.

The team can report tokens created per organization, share of API traffic on scoped tokens, approval rate and time, and rotation success rate without collecting message content or secrets.

## Assumptions

### Decisions that refine the PRD

No one was available for clarification. These decisions depart from the PRD's text where following it literally would conflict with its goals, and should be confirmed with product and engineering before planning is finalized.

| # | PRD says | Decision | Why |
|---|---|---|---|
| D1 | Client libraries filter real-time events for channel-limited tokens (§7.3) | Zulip enforces the limit on all events (FR-014) | A leaked token would be used with a client that does not filter, defeating G2. Today's event filter also covers only some event types. |
| D2 | Scopes are checked in the main API dispatcher (§7.2) | Checked wherever API keys are accepted (FR-006) | Incoming webhooks and some file paths do not pass through that dispatcher. |
| D3 | Requester can rename, rotate and edit any connection (§5.3, §5.4, §9) | On administrator-approved connections, the requester can only narrow, rename, disconnect, or rotate to the approved address (FR-033, FR-034) | Otherwise the requester could obtain a secret that acts as an administrator, widen it, or redirect it to themselves. |
| D4 | Approving issues a token as the approver (§5.3) | Kept, but the approver must hold the access, a channel list is mandatory for content scopes, and direct messages are excluded (FR-030, FR-031) | Otherwise an app could read the approver's direct messages and every channel they are in. |
| D5 | Apps can update a request while it awaits approval (§4.4) | Kept, but approval is bound to the reviewed version (FR-026) | Otherwise an app could add access between review and click. |
| D6 | New request with `connection_id` expands a connection (§4.4) | Requires the current token and the token's user's approval; the token's user never changes (FR-037) | Creating a request is unauthenticated, and changing the user would silently change whose data the old scopes reach. |
| D7 | Receipt email contains a ready-to-paste `zuliprc` (§11) | The template has a placeholder for the secret (FR-057) | Emailing it contradicts G4, and the secret is not kept. |
| D8 | Deliveries bypass the outgoing proxy and follow redirects (§7.4) | Public destinations only, unless the operator allows an internal one; redirects are checked and restricted (FR-045, FR-046) | Any member, or an app, could otherwise make the server contact internal systems and read the replies. Partners' internal stores remain supported on self-hosted servers. |
| D9 | Test delivery returns the response body (§4.5) | Kept, but truncated and shown as plain text (FR-047) | Enough to diagnose a setup without becoming a general way to fetch content. |
| D10 | Activity is deleted with the token, at once for connections (§12) | Lifecycle records are kept and visible to administrators (FR-054) | A requester could erase the evidence by disconnecting, contradicting G6 and Meridian's need to see what was approved. |
| D11 | Actions are audited as the token's user only (§12) | The token and requester are also identified (FR-055) | Otherwise an app's actions look like the administrator's own. |
| D12 | Previous secret lasts 24 hours after rotation (§5.4) | The 24 hours start at successful delivery; undelivered secrets are discarded (FR-042). Manual rotation ends the old secret at once by default (FR-043) | A failed delivery would otherwise cause the outage that G5 rules out, and manual rotation is the response to a leak. |
| D13 | Rotation delivery address is optional (§5.4) | Required for automatic rotation (FR-040) | Without it no one could learn the new secret. |
| D14 | `requested_by` is set when the link is opened (§8) | Set when the user explicitly connects or asks (FR-023) | Merely opening a link should not claim a request or block its intended user. |
| D15 | Connect screen shows app name, scopes, channels, expiry (§4.2) | Also shows a verification code, unverified-name warning and delivery address (FR-022) | Anyone can start a request and send its link to a victim; the user needs a way to notice. Connecting is still one click. |
| D16 | Pending requests expire after 24 hours (§5.3) | Applies until a user acts; then 7 days for an approver (FR-027) | A Friday request would otherwise lapse over the weekend, contradicting G3. |
| D17 | Deactivation revokes the user's own tokens (§5.5) | Also revokes connections they requested (FR-049) | They may control an app that holds another person's access. |

### Open questions resolved

- Rotation intervals below 1 day are not offered in the beta.
- Mobile apps hand connect links off to the browser.
- The name is "Connected apps".
- `messages:send` is not split between channels and direct messages; a channel limit already prevents direct messages.

### Other assumptions

- Every token has an expiry. If a request does not specify one, 90 days is proposed, or the organization maximum if shorter.
- Lowering the maximum lifetime does not cut short existing tokens, to avoid unexpected outages; administrators can revoke flagged ones.
- Losing permission to create tokens does not revoke a member's existing tokens. Becoming a guest suspends them.
- Members of the approver group who are not administrators can review requests, but cannot see all of the organization's tokens.
- Administrators do not automatically have access to private channel content in Zulip, and this feature does not change that. Meridian's IT approvers need content access to `#clinical-incidents`, or an approver from the incident team.
- Contractors using a token act as its user and need no account. The interface makes clear that messages sent with it will appear to come from that user.
- Numeric targets not in the PRD (Success Criteria, 7-day approval window, redirect and response limits) are proposed defaults.

### Dependencies

- Updated Python and JavaScript client libraries make channel-limited tokens convenient, but no security property depends on them.
- Self-hosted customers with internal secret stores need their server operator to allow those destinations, and their certificates to be trusted by the server.
- Existing sign-in, channel permission, group permission, audit log, email and Notification Bot capabilities are reused.

### Out of scope

- A public app directory, or acting as an OAuth provider for apps used across organizations.
- Changes to web or mobile sign-in, and showing the connect screen inside mobile apps.
- Limits finer than a channel, such as per topic or per message.
- Removing the existing API key.
- Migration of existing keys to tokens, and changes to the weekly digest.
