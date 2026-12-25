# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs — and nothing more. Scoped, expiring, optionally channel-limited API tokens for users and bots; a one-click flow for connecting apps, with administrator approval when an app needs more access than the person connecting it has; automatic rotation with delivery of the new secret to a rotation hook; organization-wide visibility and revocation for administrators; the existing per-user API key keeps working unchanged as the 'Full access key'." (Full PRD supplied with the request; status "Approved for build — design review 2026-12-04".)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal or bot token (Priority: P1)

A member opens **Settings → Personal → API tokens & apps**, chooses **New token**, names it, picks the scopes it needs, picks an expiry, and receives the token's secret exactly once, with **Copy** and **Download zuliprc** buttons. A bot owner does the same for a bot they own. A script using the token can do only what the scopes allow, and never more than the user or bot the token belongs to. The user can later rename, rotate or revoke the token without affecting any other token or their Full access key.

**Why this priority**: This is the core of the feature and the most requested capability ("can I give this script read-only access?"). Every other story builds on scoped tokens existing and being enforced.

**Independent Test**: Create a token with only `messages:read`, use it to read messages (succeeds) and to send a message or change a setting (refused), then revoke it and confirm it stops working while the user's Full access key still works.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, scopes and an expiry, **Then** the secret is displayed once and is never retrievable again from any screen, list, notification or email.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, edit a message, or change any setting, **Then** the request is refused with an insufficient-access error and nothing changes.
3. **Given** a token with `organization:manage` belonging to a user who is not an administrator, **When** it is used to change an organization setting, **Then** the request is refused exactly as it would be for that user in the web app.
4. **Given** any token, **When** it is used for an action that is not covered by any scope in the catalog (for example changing the account's email or password, obtaining or regenerating the Full access key, reading a bot's API key, or creating or editing tokens), **Then** the request is refused.
5. **Given** a token that has expired or been revoked, **When** it is used, **Then** the request fails the same way a wrong API key fails today, with no hint as to why.
6. **Given** a user with 50 active tokens (or a bot with 10), **When** another token is requested for them, **Then** creation is refused with a clear message.
7. **Given** a guest, or a user outside the group allowed to create tokens, **When** they open the settings panel, **Then** they cannot create tokens.
8. **Given** existing scripts, mobile apps, the terminal client and integrations using the existing API key, **When** the feature ships, **Then** all of them keep working with no change.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A project lead creates a token for a contractor's reporting tool: read-only, limited to `#proj-acme` and `#proj-acme-builds`, expiring on the contract's end date. The tool shows those channels' messages, including new ones as they arrive. It never sees any other channel or any direct message, whichever part of the API it calls. On the end date it stops working.

**Why this priority**: Channel limits are the second headline goal and the primary ask of three of the four design partners. A channel limit that can be bypassed is worse than none, so the limit must hold across the whole API from the first release.

**Independent Test**: Create a channel-limited token, then try every way the API can return or change message content (fetching, searching, a single message, edit history, real-time events, uploaded files, reactions, editing, moving, sending) and confirm only the listed channels are reachable and no direct message is ever returned.

**Acceptance Scenarios**:

1. **Given** a token limited to channels A and B, **When** it fetches or searches messages, **Then** only messages in A and B are returned, and requests for a specific message elsewhere are refused as if the message did not exist.
2. **Given** the same token, **When** it sends a message to channel C or to a direct message conversation, **Then** the send is refused.
3. **Given** the same token, **When** it opens a real-time event stream **without asking for any filtering**, **Then** it still receives only events about messages in A and B, and no event or initial data about direct messages or other channels' content.
4. **Given** the same token with `messages:manage`, **When** it tries to edit, delete, or move a message outside A and B, or move a message from A to a channel outside the list, **Then** the request is refused.
5. **Given** the same token with `uploads:read`, **When** it requests a file that was shared only in a direct message or in channel C, **Then** the request is refused.
6. **Given** channel B is removed from the token's list, **When** the token makes its next request or its already-open event stream would deliver a message from B, **Then** B is no longer reachable.
7. **Given** the token's user loses access to channel A (unsubscribed from a private channel, for example), **When** the token is used, **Then** A is no longer reachable even though it is still in the list.
8. **Given** a user creating or editing a token, **When** they add a channel they cannot access, **Then** the change is refused.

---

### User Story 3 - Connect an app with one click (Priority: P2)

An app that wants access shows the user a connect link. The user opens it in Zulip, signs in if needed, and sees a connection screen stating which app is asking, what it will be able to do in plain words, which channels, for how long, and where rotated secrets will be sent if the app asked for that. The user clicks **Connect** and the app receives its token without the user copying anything.

**Why this priority**: Removes key pasting, the 9th most voted request, and is the foundation for the approval flow. It depends on Stories 1 and 2.

**Independent Test**: Start a connection request as an app, open the link as a member, click **Connect**, and confirm the app receives a working token on its next check, a second check does not return the secret again, and the connection appears in the user's **Connected apps** list.

**Acceptance Scenarios**:

1. **Given** an app has started a request, **When** nobody has approved it, **Then** the app's checks report that it is still pending and it has no access of any kind.
2. **Given** a signed-in member opens the connect link, **When** every requested scope and channel is within what they can do, **Then** they see the full request and a **Connect** button, along with a clear statement that the app's name is self-declared and unverified and that they should only connect apps they started connecting themselves.
3. **Given** the user clicks **Connect**, **When** the app next checks, **Then** it receives the token secret once; any later check reports that the token was already claimed.
4. **Given** the app changes its request after the user has seen it, **When** the user clicks **Connect** on the earlier version, **Then** nothing is approved and the user is shown the updated request to decide again.
5. **Given** a request that nobody approves within 24 hours of its creation, **When** the app checks or a user opens the link, **Then** the request has expired and cannot be approved.
6. **Given** an approved request the app never claims within the request's 24-hour lifetime, **Then** no usable token remains for it.
7. **Given** someone without the request's poll secret, **When** they try to check, update or claim the request, **Then** they are refused and learn nothing about it.
8. **Given** a guest or a user who is not allowed to create tokens, **When** they open a connect link, **Then** they can neither connect the app nor ask an administrator.

---

### User Story 4 - Ask an administrator for access the requester doesn't have (Priority: P2)

An app needs a private channel the person connecting it isn't in, or a scope they can't use. The connection screen marks those items **Needs approval** and offers **Ask an administrator**. Approvers are notified, review the request in the **Requests** tab of **Organization settings → API tokens & apps**, and approve or decline. The requester is told the outcome; on approval the app receives its token and the connection shows as "approved by" the approver.

**Why this priority**: Unblocks apps that would otherwise stall (Meridian's primary ask). It is also the most security-sensitive flow, because it hands an app access that the requester does not have.

**Independent Test**: As a member, open a request for a private channel the member is not in; ask an administrator; as an approver with access to that channel, approve; confirm the app receives a token that can read that channel and nothing beyond what the approver was shown.

**Acceptance Scenarios**:

1. **Given** a request containing items the signed-in user cannot grant, **When** they view the connection screen, **Then** those items are marked **Needs approval** without revealing the name or any detail of a channel the user cannot otherwise see, and the button reads **Ask an administrator**.
2. **Given** the user asks an administrator, **When** the request is submitted, **Then** every approver receives a Notification Bot direct message naming the requester and the app with a link to review it, and the app's self-declared name cannot alter the formatting, links or mentions of that message.
3. **Given** an approver reviewing a request, **When** they open it, **Then** they see the app name, the requester, every scope and channel, the expiry, the rotation hook destination if any, a prominent statement that **the app will act as the approver** (messages it sends and changes it makes will appear as theirs), and a highlighted warning for scopes that allow managing users or the organization.
4. **Given** an approver who themselves lacks one of the requested scopes or channels, **When** they try to approve, **Then** approval is refused and the missing items are shown.
5. **Given** the app updates a request that is awaiting approval, **When** an approver clicks **Approve** on the version they loaded earlier, **Then** nothing is approved; the request needs the requester's confirmation again before approvers can act on the new version.
6. **Given** an approved request, **When** the token is issued, **Then** the approver is the token's user, the requester is recorded on the connection, and the token has a channel list whenever it has any message scope — it can never reach the approver's direct messages.
7. **Given** an approver-backed connection, **When** the requester edits it, **Then** they can rename it, rotate it, set its rotation hook, shorten its expiry, remove channels and disconnect it, but cannot add channels, remove the channel limit or extend the expiry.
8. **Given** a request is approved or declined, **Then** the requester receives a Notification Bot direct message and the connection (if approved) appears in both the requester's and the approver's **Connected apps** lists.
9. **Given** two approvers act on the same request, **Then** the first decision stands and the second approver is told it was already decided.

---

### User Story 5 - Administrators see and revoke everything; access ends when people leave (Priority: P2)

An administrator opens **Organization settings → API tokens & apps** and sees every token and connected app in the organization: whose it is, who requested and approved it, its scopes, channels, expiry, last use and activity. They can revoke any of them. When a user is deactivated, their tokens and the connections they requested stop working immediately, and the administrator can see on that user's profile what was affected.

**Why this priority**: Security teams are blocking rollouts on exactly this visibility, and administrators need it before they can safely let approvals happen.

**Independent Test**: As an administrator, list all tokens, open one's Activity, revoke it and confirm it stops working on the very next request; deactivate a user and confirm every token they own or requested is refused immediately and is listed on their profile.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they open the organization's tokens page, **Then** they see every token and connection with its owner, requester, approver, scopes, channels, expiry and last use — and never any secret.
2. **Given** a non-administrator, **When** they list tokens, **Then** they see only tokens they own, tokens of bots they own, and connections they requested.
3. **Given** an administrator revokes a token, **When** it is next used — including on an already-open real-time event stream — **Then** it is refused immediately.
4. **Given** a user is deactivated or changes their password, **Then** every token they own and every connection they requested stops working immediately.
5. **Given** a token or connection has been revoked or disconnected, **When** an administrator later investigates, **Then** the record of who created, approved, changed and revoked it, and its recorded activity, is still available to administrators for the retention period.
6. **Given** an action performed with a token (for example deactivating a user), **When** an administrator reads the organization's audit record, **Then** they can tell it was performed through a token, and which one, rather than directly by the user.
7. **Given** an administrator who is not the token's user or its requester, **When** they manage someone else's token, **Then** they can view and revoke it but cannot rotate it, redirect its rotation hook, or otherwise obtain a working secret for it.

---

### User Story 6 - Rotate tokens automatically without downtime (Priority: P3)

On a token or connection, the user turns on **Rotate automatically every N days** and enters a rotation hook URL. On each rotation Zulip creates a new secret, delivers it to the hook in a signed message, and keeps the previous secret valid for 24 hours. **Send test delivery** lets the person setting it up check that their secret store accepts deliveries.

**Why this priority**: Required by two design partners' credential policies, but tokens are useful without it and manual rotation covers the gap.

**Independent Test**: Turn on rotation with a hook, trigger a rotation, confirm the hook receives a signed delivery with the new secret, both secrets work during the 24-hour overlap, and only the new one works afterwards.

**Acceptance Scenarios**:

1. **Given** rotation every N days (1–90) is on, **When** N days pass, **Then** a new secret is created, the old one keeps working for 24 hours and is refused after that.
2. **Given** a rotation hook, **When** a rotation happens, **Then** the hook receives the token's identifier, name, new secret, expiry and the time until which the previous secret is valid, with a signature the receiver can verify using a signing secret that was shown once when rotation was turned on.
3. **Given** a delivery fails, **Then** it is retried 5 times over 2 hours; if all fail, the token's user (and the requester, for a connection) gets a Notification Bot direct message that contains no secret.
4. **Given** a hook URL that is not `https`, or whose destination is not permitted by the server's outbound-request policy (for example an address inside the Zulip server's own network that the operator has not explicitly allowed), **When** it is saved, tested or delivered to, **Then** it is refused and no request is sent to it.
5. **Given** a hook that answers with a redirect, **Then** the redirect is followed only to an `https` destination that passes the same policy check, for a small bounded number of hops.
6. **Given** **Send test delivery**, **When** it is used, **Then** a sample payload containing no real secret is sent, and the user sees the status code and a short, size-limited excerpt of the response.
7. **Given** a manual rotation, **Then** the new secret is shown once to the person rotating, and the previous secret follows the same 24-hour overlap.

---

### User Story 7 - A connected app asks for more access later (Priority: P3)

A connected app that later needs an additional scope or channel asks for it. When the request is approved, the existing token gains the new access and keeps its secret, so the app does not need to be reconfigured.

**Why this priority**: A convenience on top of Stories 3 and 4; without it, the app can simply be connected again.

**Independent Test**: With a connected app, request one more scope while proving possession of the connection's current token, approve it, and confirm the same secret now has the added scope.

**Acceptance Scenarios**:

1. **Given** a connected app, **When** it requests more access for its connection, **Then** the request is accepted only if it proves it holds that connection's current token; a request naming someone else's connection is refused without revealing whether that connection exists.
2. **Given** a valid expansion request, **When** it is reviewed, **Then** the reviewer sees the existing access and exactly what would be added.
3. **Given** the added access is within what the token's user can do, **When** the token's user approves it, **Then** the existing token gains the access and keeps its secret, and no secret is returned to anyone.
4. **Given** the added access is beyond what the token's user can do, **Then** the expansion cannot be approved; the app must be connected again as a new connection.

---

### User Story 8 - Organization policy for tokens (Priority: P3)

Administrators decide who may create tokens and connect apps, set a maximum token lifetime for the organization, and owners decide who may approve connection requests. Server operators can turn the whole feature off.

**Why this priority**: Sensible defaults make the feature usable without this; the controls are needed for larger and regulated organizations.

**Independent Test**: Set the maximum lifetime to 30 days and confirm no token can be created, approved or extended beyond 30 days; restrict token creation to a group and confirm users outside it cannot create tokens or connect apps.

**Acceptance Scenarios**:

1. **Given** a maximum lifetime of 30 days, **When** anyone creates a token, approves a connection, or edits an expiry, **Then** the expiry cannot be more than 30 days away, including when an approver overrides the expiry.
2. **Given** the maximum lifetime is lowered, **Then** existing tokens that would outlive the new maximum are shortened to it.
3. **Given** a user outside the group allowed to create tokens, **Then** they cannot create tokens, connect apps or ask an administrator.
4. **Given** the server operator has turned the feature off, **Then** tokens are refused, token screens are hidden, connection requests cannot be started, and existing API keys keep working.
5. **Given** any token, including one with `organization:manage`, **When** it is used to change who may create tokens, who may approve connections, or the maximum lifetime, **Then** the request is refused; these are changed only by a signed-in person.

---

### Edge Cases

- **Phishing through connect links**: anyone can start a request and choose its app name, then send the link to a member. The connection screen is the only defence, so it must present the app name as unverified, never approve without an explicit click on the current version of the request, and never be embeddable in another site.
- **Request changed between review and decision**: covered for both self-approval and approver approval — a decision only ever applies to the version the decider saw.
- **Requester stops being eligible while a request awaits approval** (deactivated, becomes a guest, removed from the creating group): the request can no longer be approved.
- **Approver loses access later** (leaves a private channel, loses a role): the connections they back lose that access at once, because a token never exceeds its user's current access. If the approver is deactivated or changes their password, those connections are revoked; requesters are notified so they can reconnect.
- **Token's user is demoted to guest**: existing tokens keep working, bounded by what a guest can do; no new tokens can be created.
- **Event stream opened with one credential, read with another**: a token can only read event streams that it opened itself, and a stream opened by a token cannot be read once that token is revoked, expired or has lost the relevant channel.
- **Token used with the wrong account or organization**: a token presented with a different user's email, or to a different organization, fails like a wrong key.
- **Token used in an incoming webhook URL**: allowed only with `messages:send`, only to a channel within the token's channel list, and never to a direct message.
- **Rotation delivered but hook lost it / all deliveries failed**: the previous secret still expires after 24 hours; the user is told deliveries failed and can rotate manually to see a new secret.
- **Rotation and expiry**: rotating a token does not extend its expiry; an expired token cannot be rotated or revived.
- **Rotation hook that resolves to a permitted address when saved and a forbidden one when called**: the policy applies to the address actually contacted, at every delivery and every redirect hop.
- **Flooding**: unauthenticated request creation, claim checks, **Ask an administrator** notifications and test deliveries are all rate-limited; approvers are not re-notified each time an app edits a request.
- **Unauthenticated callers probing the organization**: starting or updating a request never reveals whether a channel, user or connection exists.
- **Channel archived or deleted**: it becomes unreachable for the token; the stale entry is shown as unavailable in the token's details.
- **Bot changes owner**: the new owner manages the bot's tokens; the previous owner no longer sees them.
- **Simultaneous claims**: only one claim ever receives the secret.

## Requirements *(mandatory)*

### Functional Requirements

#### Tokens and scopes

- **FR-001**: Users in the group allowed to create tokens MUST be able to create tokens for themselves, and for bots they own, each with a name (≤ 60 characters), one or more scopes from the catalog, an optional channel list, an expiry, and optional rotation settings. Guests MUST NOT be able to create tokens or connect apps regardless of group settings.
- **FR-002**: The scope catalog MUST be: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`, with the meanings given in the PRD's scope catalog, each presented to users in plain words.
- **FR-003**: Every token MUST belong to exactly one user or bot (the **token's user**), and requests made with it MUST be treated as made by that user. A token MUST be usable only together with its user's identity and only in its own organization.
- **FR-004**: A token MUST be able to do only what its scopes allow **and** what its user can currently do; it MUST never enable anything its user could not do in the web app.
- **FR-005**: Scope enforcement MUST be deny-by-default and MUST apply at **every** place a token is accepted — the general API, incoming webhook URLs, file download and upload paths, and the real-time events API — not only at one of them. An operation that has not been explicitly assigned a scope MUST be refused for tokens.
- **FR-006**: Regardless of scopes, a token MUST NOT be able to: view, obtain or regenerate any Full access key or bot API key (including in bulk or initial-state responses); create, edit, rotate, approve or revoke tokens or connection requests; change the account's password, email or sign-in methods; or change the token-governance settings in FR-052–FR-054. A token MAY read its own description (name, scopes, allowed channels, expiry).
- **FR-007**: Data returned to a token MUST be limited to what its scopes cover even when one operation bundles several kinds of data. In particular, the real-time events API's initial data and events for a token with `messages:read` MUST NOT include user directories, channel lists or organization settings beyond what is needed to interpret messages unless the token also has the corresponding scope.
- **FR-008**: Token secrets MUST be shown exactly once — on creation, on manual rotation, or when an app claims its connection — and MUST NOT be retrievable afterwards by anyone, nor appear in lists, activity, notifications, emails, error messages or server logs. Only a non-reversible form and the last four characters are kept for display.
- **FR-009**: Token secrets MUST be visibly distinguishable from existing API keys (the PRD's `zt_` prefix followed by 40 random characters) and accepted wherever an API key is accepted today, subject to FR-005.
- **FR-010**: Expired, revoked and rotated-out tokens MUST fail exactly like an invalid API key. A valid token used beyond its scopes or channels MUST receive a distinct insufficient-access error that does not reveal the existence or content of what was refused.
- **FR-011**: A user MUST be limited to 50 active tokens and a bot to 10.
- **FR-012**: Every token MUST have an expiry. Creators choose 7, 30, 90 or 365 days or a specific date, never beyond the organization maximum.
- **FR-013**: The existing per-user and bot API keys MUST keep working unchanged with every scope, presented in the UI as the **Full access key**; regenerating one MUST NOT affect tokens.

#### Channel limits

- **FR-014**: A token with a channel list MUST be confined to those channels for **every** operation that returns, searches, creates, changes, moves, deletes, reacts to, flags or otherwise references message content, wherever in the API that operation lives. This includes single-message and edit-history lookups, search, uploaded files (reachable only if shared in a listed channel), reactions, read state, topic lists and message moves (both source and destination must be listed).
- **FR-015**: A channel-limited token MUST NOT read, send, or receive any information about direct messages, including drafts, scheduled messages, typing notifications, unread summaries and recent-conversation lists.
- **FR-016**: The real-time events API MUST enforce the channel limit on the server for both initial data and subsequent events, independent of anything the client asks for. Client libraries registering their own filter is a convenience, never the control.
- **FR-017**: A token MUST be able to read only event streams it opened itself; an open stream MUST stop delivering anything the token can no longer access as soon as the token is revoked, expires, or loses a channel.
- **FR-018**: Channel-specific information obtained through `channels:read` or changed through `channels:manage` MUST be confined to the listed channels for a channel-limited token.
- **FR-019**: Channels can be added to a token's list only if the token's user can access them at that moment; changes to the list and to the user's own channel access MUST take effect on the next request.

#### Connection requests

- **FR-020**: An app MUST be able to start a connection request for an organization without credentials, giving its name (≤ 60 characters), scopes, and optionally channels, expiry and a rotation hook URL, and receive a request identifier, a poll secret and a connect link. A request grants nothing until approved.
- **FR-021**: Request identifiers and poll secrets MUST be unguessable; the poll secret MUST be required for the app to check, update or claim the request; creation and claim checks MUST be rate-limited; responses to unauthenticated callers MUST NOT reveal whether any channel, user or connection exists.
- **FR-022**: Requests MUST expire 24 hours after creation whether or not they were updated; an approved request not claimed within that period MUST leave no usable token.
- **FR-023**: The app MAY update scopes, channels and rotation hook while the request is undecided. Any update MUST invalidate consent already given: a request awaiting approval returns to the requester for confirmation, and no decision may ever apply to a version other than the one the decider was shown.
- **FR-024**: The connection screen MUST show the app name (as plain, unformatted, self-declared and unverified text), each scope in plain words, the channels, the expiry and the rotation hook destination; MUST require an explicit action by a signed-in, eligible user; MUST be protected against being triggered or framed by other sites; and MUST advise connecting only apps the user set out to connect.
- **FR-025**: The connection screen MUST NOT reveal names or details of channels the viewer cannot otherwise see.
- **FR-026**: If everything requested is within the signed-in user's own access, they MUST be able to approve it themselves (**Connect**); the token's user is then that user.
- **FR-027**: Otherwise an eligible user MUST be able to **Ask an administrator**, which records them as the requester and notifies every approver by Notification Bot direct message with a review link. Such requests MUST be rate-limited per user, and user-supplied text in notifications MUST be neutralized so it cannot inject formatting, links or mentions.
- **FR-028**: Approvers MUST be able to see pending requests in a **Requests** tab and approve or decline them. An approver MUST only be able to approve a request whose every scope and channel is within the approver's own access.
- **FR-029**: The approval screen MUST state that the app will act as the approver and that its actions will be attributed to them, and MUST highlight scopes that allow managing users or the organization.
- **FR-030**: On approval of a request that needed more than the requester has, the token MUST be issued with the approver as the token's user and the requester recorded on the connection. Such a token MUST have a channel list whenever it has a scope that touches messages or uploads, so it can never reach the approver's direct messages.
- **FR-031**: An approver MAY set a different expiry when approving, within the organization maximum.
- **FR-032**: The app's claim MUST report "pending" until approval, then return the secret (with the identity it must be used with) exactly once even under simultaneous claims, then report "claimed". A declined or expired request MUST be reported as such without further detail.
- **FR-033**: The requester MUST be notified by Notification Bot direct message when their request is approved or declined.
- **FR-034**: Both the requester and the token's user MUST see the connection in their **Connected apps** list, including who approved it, and MUST be able to rename, rotate and disconnect it. A requester who is not the token's user MUST NOT be able to widen it (add channels, remove the channel limit, extend the expiry).
- **FR-035**: A request to expand an existing connection MUST prove possession of that connection's current token, MUST show the reviewer exactly what is being added, MUST be approved by the connection's token's user and only within that user's own access, MUST keep the existing secret and MUST NOT return any secret. An expansion MUST NOT change the token's user.

#### Rotation

- **FR-036**: Users who can edit a token MUST be able to rotate it manually (new secret shown once) and to turn on automatic rotation every 1–90 days. After any rotation the previous secret MUST remain valid for 24 hours and then be refused. Rotation MUST NOT extend the expiry.
- **FR-037**: When a rotation hook is set, each rotation MUST deliver the token identifier, name, new secret, expiry and previous-secret validity time to it, signed so the receiver can verify authenticity with a per-token signing secret that is shown once when rotation is turned on and never again.
- **FR-038**: Rotation hook URLs MUST use `https`.
- **FR-039**: Rotation deliveries and test deliveries MUST be subject to the server's protections against requests to internal or otherwise non-public destinations. Destinations inside private networks MUST be reachable only when the **server operator** has explicitly allowed them; organization administrators and users MUST NOT be able to widen this. The check MUST apply to the address actually contacted, on every delivery.
- **FR-040**: Redirects MUST be followed only for a small bounded number of hops, only to `https`, and only to destinations that pass FR-039.
- **FR-041**: Deliveries MUST time out after 10 seconds and failed deliveries MUST be retried 5 times with backoff over 2 hours; if all fail, the token's user and the connection's requester MUST be notified by Notification Bot direct message containing no secret.
- **FR-042**: **Send test delivery** MUST be available wherever the hook can be edited, MUST send a sample payload containing no real secret, MUST be rate-limited, and MUST show only the status code and a short, size-limited text excerpt of the response.
- **FR-043**: A rotation hook requested by an app MUST be shown to the person approving the connection before it takes effect; changing a hook MUST be recorded in the token's activity.

#### Revocation, lifecycle and visibility

- **FR-044**: The token's user, a connection's requester and organization administrators MUST be able to revoke a token they can see. Only the token's user and the connection's requester may edit or rotate it; administrators acting on others' tokens are limited to viewing and revoking.
- **FR-045**: Revocation, expiry, disconnection, the end of a rotated-out secret's 24 hours, and changes to scopes or channels MUST take effect on the very next request, with no grace window caused by caching.
- **FR-046**: Deactivating a user, or the user changing their password, MUST immediately revoke every token of which they are the token's user and every connection of which they are the requester. Deactivating a bot MUST revoke its tokens. Affected requesters or token's users who remain active MUST be notified.
- **FR-047**: Administrators MUST be able to see every token and connection in the organization — owner, requester, approver, scopes, channels, expiry, last use — from the organization's tokens page and from each user's profile, including, for a deactivated user, the tokens and connections that were revoked. Other users see only their own tokens, their bots' tokens and connections they requested.
- **FR-048**: Each token and connection MUST have an **Activity** view showing who created, approved, changed, rotated and revoked it, hook delivery outcomes, and a sampled list of the operations it performed with source addresses (at most one entry per operation per hour, kept 90 days). It is visible to the token's user, the requester and administrators.
- **FR-049**: Security-relevant lifecycle events — creation, approval (with requester and approver), changes to scopes, channels, expiry or rotation hook, and revocation or disconnection — MUST also be recorded durably in the organization's audit record and MUST survive the removal of the token. Routine automatic rotations and sampled usage stay out of it.
- **FR-050**: Revoked and disconnected tokens MUST disappear from the live lists, but their record and Activity MUST remain available to administrators for at least 90 days before removal.
- **FR-051**: Actions performed with a token MUST be recorded in the organization's audit record as the token's user, as today, and MUST additionally identify the token used.

#### Organization and server settings

- **FR-052**: Administrators MUST be able to choose which group may create tokens and connect apps (default: Members).
- **FR-053**: Owners MUST be able to choose which group may approve connection requests (default: Administrators).
- **FR-054**: Administrators MUST be able to set a maximum token lifetime (none, 30, 90, 180 or 365 days; default none) that applies to creation, approval, expiry edits and approver overrides; lowering it MUST shorten existing tokens that exceed it.
- **FR-055**: Server operators MUST be able to turn the feature off for the whole server (on by default); when off, tokens are refused and existing API keys are unaffected.

#### Emails and notifications

- **FR-056**: The token's user MUST receive a connection receipt email on token creation or connection approval listing the name, scopes, channels, expiry and (for connections) the requester and approver, with a link to manage it. The email MUST NOT contain the token's secret.
- **FR-057**: The token's user and the requester MUST receive expiry reminder emails 7 days and 1 day before a token expires.

### Key Entities *(include if feature involves data)*

- **API token**: a named, scoped, expiring credential belonging to one user or bot in one organization. Knows its scopes, optional channel list, expiry, when it was created and last used, its rotation settings, its kind (personal, bot or connection) and, for connections, who requested and who approved it. Its secret is never stored in a recoverable form.
- **Connection request**: an app's proposal for access — app name, scopes, channels, expiry, rotation hook — with a status (pending, needs approval, approved, declined, claimed, expired), the requester once a user acts on it, the approver, the version that was consented to, and optionally the existing connection it seeks to expand.
- **Token activity entry**: one event in a token's life (created, requested, approved, claimed, access changed, rotated, hook delivered or failed, revoked, used) with who acted, from where, and when.
- **Scope**: a named bundle of operations from the fixed catalog.
- **Organization token policy**: who may create tokens, who may approve connections, the maximum lifetime.
- **Full access key**: the existing per-user or per-bot API key, unchanged.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token and have a script using it in under 2 minutes.
- **SC-002**: A user can connect an app that needs only their own access with a single click after sign-in, and the app has a working token within 10 seconds of the click.
- **SC-003**: In verification testing across the entire API surface, a token never succeeds at an operation outside its scopes or beyond its user's access: 0 exceptions, with every operation either assigned a scope or refused for tokens.
- **SC-004**: In verification testing, a channel-limited token never receives or changes content outside its channels and never receives any direct-message content, through any route including real-time events opened without filtering: 0 exceptions.
- **SC-005**: A revoked, expired or deactivated-user token is refused on its very next request in 100% of cases.
- **SC-006**: No token secret can be retrieved after its one-time display, and none appears in any email, notification, list or log: 0 occurrences.
- **SC-007**: No connection is ever issued with access different from what the person who approved it was shown: 0 occurrences in testing of concurrent request updates.
- **SC-008**: Rotation hook and test deliveries never reach a destination outside the server's outbound policy: 0 occurrences in testing, including via redirects.
- **SC-009**: At least 95% of automatic rotations deliver the new secret to the hook without manual intervention, and integrations experience no failed requests during the 24-hour overlap.
- **SC-010**: An administrator can find who requested, who approved and what access any token or connection has or had — including ones revoked within the last 90 days — in under 1 minute.
- **SC-011**: All existing API keys, mobile apps, the terminal client and existing integrations continue to work with no changes: 0 regressions.
- **SC-012**: Within 6 months of general availability, the share of organizations making API calls with a human user's Full access key falls from 61% by at least a third, and support tickets asking for scoped, channel-limited or expiring keys fall by at least 50%.
- **SC-013**: Token checks add no delay that users or integrations can perceive on API requests.

## Assumptions

### Decisions that depart from, or tighten, the PRD

These were decided without a product owner available and should be confirmed at the design partner check-in. Each resolves a conflict between a PRD detail and the PRD's own goals (G1, G2, G4, G6).

- **Channel limits on real-time events are enforced by the server** (FR-016, FR-017). The PRD describes client libraries reading their allowed channels and asking for a filter. That would leave any client that does not ask — or any direct API call — receiving every event, including direct messages, which contradicts G2. Updated client libraries remain useful but are not relied upon.
- **Scopes and channel limits are enforced at every entry point that accepts a token** (FR-005, FR-014), not only at the general API dispatch the PRD names. Incoming webhook URLs and file paths accept API keys through other routes, and channel-relevant operations exist beyond the message fetch/send list in PRD §7.3.
- **Multi-purpose responses are filtered by scope** (FR-006, FR-007). The PRD gives `messages:read` the real-time events API, whose initial data today includes the user directory, channels, organization settings and the API keys of the user's bots.
- **Tokens cannot manage tokens or token policy** (FR-006, User Story 8 scenario 5). Otherwise a narrow token could mint a broader one or raise its own limits.
- **Rotation hook deliveries keep the server's outbound-request protections** (FR-039, FR-040, FR-042). The PRD proposes sending them directly, bypassing the outgoing proxy, following redirects, and showing the response body. Since any member — and, through a connection request, any unauthenticated app — can supply the URL, that would let them make the Zulip server contact and read from its own internal network, which on Zulip Cloud is shared infrastructure. Self-hosted operators such as Brightwater can explicitly allow their secret store's network; on Zulip Cloud the hook must be publicly reachable (Oakridge's in-cluster service is not reachable from Zulip Cloud under either design). Test delivery shows the status code and a short excerpt rather than the full body.
- **The connection receipt email contains no secret** (FR-056). The PRD asks for a ready-to-paste `zuliprc` in the email, which conflicts with G4 ("shown once") and would place working credentials in mailboxes, including the approver's for apps they do not run.
- **A decision applies only to the version of the request that was reviewed** (FR-023). The PRD lets an app update a request while it awaits approval; without this rule an app could add access after the requester or approver had looked.
- **Expanding a connection requires proof of the current token** and cannot change the token's user (FR-035). The PRD's expansion request is unauthenticated and names a connection by identifier, which would let anyone solicit approval to enlarge someone else's connection.
- **Approver-backed tokens** keep the PRD's model (the approver becomes the token's user) with guardrails: the approver is told the app will act as them (FR-029), such tokens never reach the approver's direct messages (FR-030), and the requester cannot widen them (FR-034). The PRD lets the requester edit channels and expiry freely, which would allow widening after approval.
- **Deactivation and password change also revoke connections the user requested**, not only tokens they own (FR-046). Otherwise a leaver's approver-backed connections would keep working under the approver's identity.
- **Lifecycle records outlive the token** (FR-049, FR-050). The PRD deletes a connection and its Activity on disconnect and keeps lifecycle events out of the audit log, so whoever misused a connection could erase the evidence by disconnecting it, contradicting G6. Routine rotations still stay out of the audit record, which was the PRD's stated concern.
- **Actions taken with a token identify the token** in the audit record (FR-051), so an approver is not indistinguishable from an app acting under their name.
- **Administrators can view and revoke but not edit or rotate others' tokens** (FR-044), matching the PRD's API table and making explicit that an administrator cannot obtain a secret for a token that acts as, for example, an owner.

### Defaults chosen where the PRD is silent

- Every token has an expiry; there is no "never" option. A connection request that does not ask for one gets 90 days, or the organization maximum if shorter.
- The requester of a connection is recorded when a user acts on the request (**Connect** or **Ask an administrator**), not merely when someone opens the link.
- The 50-token limit counts tokens by token's user, except that approver-backed connections count against the requester, so that approvers in large organizations are not blocked by others' apps.
- Only a bot's owner creates and manages the bot's tokens; administrators see and can revoke them.
- A token for a user who later becomes a guest keeps working within guest access.
- Lowering the maximum lifetime shortens existing tokens that exceed it.
- Revoked and disconnected tokens are retained for administrators for 90 days.
- When the feature is turned off for the server, existing tokens are refused rather than deleted and work again if it is turned back on.

### PRD open questions, resolved for the beta

- Rotation intervals below 1 day are not supported (minimum 1 day).
- The connection screen is shown in the web app; mobile apps hand off to the browser.
- The user-facing name is **Connected apps**.
- `messages:send` is not split into channels and direct messages.

### Scope boundaries and dependencies

- Out of scope, per the PRD's non-goals: a public app directory or cross-organization OAuth provider; replacing session or mobile login; per-message or per-topic limits; removing the Full access key.
- Updates to the Python and JavaScript client libraries are delivered in their own repositories and are not part of this feature; nothing here depends on them for correctness.
- Product metrics (tokens per organization, share of traffic on scoped tokens, approval rate and time-to-approve, rotation success rate) are collected with existing analytics practices and contain no secrets.
- Help center and API documentation for the feature are part of delivering it, following the repository's documentation conventions.
- The PRD's endpoint list, data model and component notes (§7–§9) are implementation input for the planning step, to be applied subject to the requirements above.
- The existing Notification Bot, email delivery, organization audit record, group-based permission settings and outbound-request protections are reused.
