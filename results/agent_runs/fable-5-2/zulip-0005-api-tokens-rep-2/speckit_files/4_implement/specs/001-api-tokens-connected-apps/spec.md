# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs — and nothing more." (Approved for build, design review 2026-12-04. Beta target 2027-03-15 on Zulip Cloud and Zulip Server 12.0-beta1; GA 2027-05-24.)

## Overview

Today every Zulip user has exactly one API key. It can do everything the user can do, it never expires, and the only way to cut off one script is to regenerate the key, which breaks everything else that uses it. Organizations ask for read-only keys, keys limited to one channel, keys that expire, keys that rotate automatically, and a way for an app to be connected without anyone copying a key around. Security teams block Zulip rollouts over the absence of these.

This feature adds **API tokens**: additional credentials that belong to a user or bot, carry a set of **scopes**, can be **limited to a list of channels**, **expire**, can **rotate automatically**, and can be **revoked individually**. It adds **connected apps**: an app proposes the access it needs, a signed-in person approves it (or asks an administrator when it needs more than they have), and the app receives its token. Administrators can see and revoke every token and connection in the organization. The existing per-user API key keeps working unchanged and is presented as the **Full access key**.

Terms used throughout:

- **Token's user**: the one user or bot a token belongs to. Requests made with the token are made as that user.
- **Requester**: the signed-in person who opened an app's connect link and chose to connect it or to ask an administrator.
- **Approver**: a member of the organization's "can approve app connections" group (default: administrators).
- **Elevated connection**: a connection that needed access the requester did not have, and was therefore approved by an approver and issued with the approver as the token's user.
- **Channel-limited token**: a token that has a channel list.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped, expiring personal token (Priority: P1)

A member opens **Settings → Personal → API tokens & apps**, chooses **New token**, names it, picks the scopes it needs, picks an expiry, and receives the secret exactly once, with **Copy** and **Download zuliprc** buttons. A script using that token can do only what the chosen scopes allow, and never more than the member can do themselves. The member's Full access key and everything that uses it keep working.

**Why this priority**: This is the core of the feature and the top customer request ("scoped / expiring API keys", 612 votes; 184 support tickets; 57 blocked rollouts). Every other story builds on a token that is scoped, expiring and individually revocable.

**Independent Test**: Create a token with only `messages:read` and a 7-day expiry. Confirm it can read messages, is refused when sending a message or changing a setting, stops working after expiry, and that the Full access key is unaffected throughout.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, scopes and an expiry, **Then** the secret is shown once with Copy and Download zuliprc, and the token appears in their list showing only its name, scopes, expiry, last use and the last four characters of the secret.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused with a clear "this token lacks the required scope" error and nothing is sent.
3. **Given** a token whose scopes include `organization:manage` and whose user is later demoted from administrator to member, **When** it is used to change an organization setting, **Then** the request is refused exactly as it would be for that user in the web app.
4. **Given** a token used on any action that is not covered by any scope in the catalog (for example fetching or regenerating an API key, managing bots, changing account settings, or managing tokens), **When** the request is made, **Then** it is refused.
5. **Given** a token that has expired or been revoked, **When** it is used, **Then** the response is identical to the response for a wrong API key today.
6. **Given** a user who already has 50 active tokens (or a bot with 10), **When** another is created, **Then** creation is refused with an explanation.
7. **Given** an organization with a 90-day maximum token lifetime, **When** a member picks a 365-day expiry, **Then** the choice is unavailable or refused and the maximum is explained.
8. **Given** a guest, or a member not in the "can create API tokens" group, **When** they open the API tokens & apps panel, **Then** they cannot create tokens or connect apps.
9. **Given** an existing integration, mobile app or terminal client using the Full access key, **When** this feature is deployed, **Then** it continues to work with no change.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A project lead creates a token named "Acme reporting — until 2027-06-30" with `messages:read`, limited to `#proj-acme` and `#proj-acme-builds`, expiring 2027-06-30, and hands it to a contractor. The contractor's tool shows those channels' messages live. It cannot see any other channel or any direct message, by any route, and on 2027-06-30 it stops working. A CI bot's token limited to `#builds` can post only to `#builds`.

**Why this priority**: Channel limits are the specific ask of three of the four design partners, and the promise "the blast radius is #builds" is only true if it holds on every route by which message content can be reached, not only the obvious ones.

**Independent Test**: Create a token limited to one channel. Using only that token, attempt to obtain content from another channel and from a direct message through every message-related capability the token's scopes allow (fetching, searching, single-message lookup, edit history, real-time events, initial real-time state, file download, reactions, editing, moving). Every attempt must fail or return nothing; the same operations inside the listed channel succeed.

**Acceptance Scenarios**:

1. **Given** a token limited to `#proj-acme`, **When** it fetches or searches messages with any filter, **Then** only messages in `#proj-acme` are returned and no direct message is ever returned.
2. **Given** the same token, **When** it requests a specific message, its edit history, its reactions or its read receipts by ID and the message is in another channel or is a direct message, **Then** the response is the same as for a message that does not exist.
3. **Given** the same token with `messages:send`, **When** it sends to another channel or to a direct message, **Then** the send is refused; sending to `#proj-acme` succeeds. The same holds when the token is used through an incoming webhook URL.
4. **Given** the same token, **When** it opens a real-time event stream without specifying any filter of its own, **Then** it receives only events for `#proj-acme`, and the initial state it receives contains no content, unread information or conversation lists from other channels or direct messages.
5. **Given** the same token with `uploads:read`, **When** it downloads a file that was shared only in another channel or a direct message, **Then** the download is refused.
6. **Given** the same token with `messages:manage`, **When** it edits, deletes or moves a message outside `#proj-acme`, or moves a message from `#proj-acme` to another channel, **Then** the action is refused.
7. **Given** a channel removed from the token's list, **When** the token's next request arrives or its already-open event stream would deliver the next event, **Then** that channel is no longer reachable.
8. **Given** a token whose user loses access to a listed private channel, **When** the token is used, **Then** that channel is no longer reachable.
9. **Given** a member choosing channels for a token, **When** they try to add a channel they cannot access, **Then** it is refused, both at creation and on later edits.
10. **Given** a token whose channel list has been emptied, **When** it is used, **Then** it reaches no channel at all (an empty list never means "unlimited").

---

### User Story 3 - Connect an app in one click (Priority: P2)

An app (a script, dashboard or service) asks the organization for the access it needs and receives a connect link. The person setting it up opens the link, signs in if needed, and sees the connection screen: the app's name, the scopes in plain words, the channels, the expiry, and where rotated secrets would be delivered if the app asked for that. They click **Connect**. The app, which has been polling, receives its token. Nobody copies a key.

**Why this priority**: Removes key pasting (241 votes) and is the base for administrator approval, but personal tokens already deliver the core value without it.

**Independent Test**: Start a request as an app, open the link as a member whose own access covers everything requested, click Connect, and confirm the app's next poll receives a working token carrying exactly the scopes and channels shown on the screen, and that a second poll does not receive it again.

**Acceptance Scenarios**:

1. **Given** no credentials, **When** an app starts a connection request for an organization with a name, scopes, optional channels, optional expiry and optional rotation hook, **Then** it receives a request identifier, a poll secret and a connect link, and the request grants nothing until a signed-in person approves it.
2. **Given** a connect link, **When** a signed-out person opens it, **Then** they are asked to sign in and are returned to the connection screen afterwards.
3. **Given** the connection screen, **When** it is displayed, **Then** the app name is shown as plain text, labelled as provided by the app and not verified by Zulip, with advice to continue only if the person started this connection themselves.
4. **Given** a request entirely within the signed-in member's own access, **When** they click **Connect**, **Then** a token is issued with that member as the token's user and the connection appears in their **Connected apps** list.
5. **Given** an approved request, **When** the app polls, **Then** it receives the token once; polls before approval report "pending"; polls after the token has been delivered report "claimed" and never return the secret again.
6. **Given** a request nobody has acted on for 24 hours, **When** the link is opened or the app polls, **Then** the request has expired and can no longer be approved.
7. **Given** a request someone has already reviewed, **When** the app changes the scopes, channels, expiry or rotation hook, **Then** any earlier confirmation no longer applies: the request must be reviewed again in its new form before a token can be issued.
8. **Given** a person clicking **Connect** on a screen that no longer matches the request's latest version, **When** the click is processed, **Then** no token is issued and the person is shown the latest version to review.
9. **Given** a poll with a wrong poll secret, or for an unknown request, **When** it is made, **Then** it is refused without revealing whether the request exists.

---

### User Story 4 - Ask an administrator for access the requester lacks (Priority: P2)

Ana opens the connect link for **Fleet Dashboard**. It needs a private channel she is not in. Those items are marked **Needs approval** and the button reads **Ask an administrator**. Every approver gets a direct message from Notification Bot with a link to the request. An approver opens it in the **Requests** tab of **Organization settings → API tokens & apps**, sees the app, the requester, the scopes and channels, and a plain statement that the app will act as the approver within those limits, and clicks **Approve** or **Decline**. Ana gets a direct message with the outcome; the app receives its token on its next poll; the connection appears in Ana's list as "Fleet Dashboard — approved by Leo Park" and in Leo's list as well.

**Why this priority**: Meridian's primary ask ("the request should come to IT, not stall"). It is also the place where this feature hands one person's access to something another person set up, so its guardrails matter as much as its flow.

**Independent Test**: As a member, open a request that needs a channel the member cannot access; confirm self-approval is impossible, approvers are notified, an approver who has that access can approve, the resulting token is limited to exactly what was approved, and the requester cannot afterwards widen it or obtain broader access through it.

**Acceptance Scenarios**:

1. **Given** a request containing a scope or channel the signed-in member cannot grant, **When** they view it, **Then** those items are marked **Needs approval**, **Connect** is unavailable, and an attempt to self-approve by any means is refused.
2. **Given** the member clicks **Ask an administrator**, **When** the request is submitted, **Then** every approver receives a Notification Bot direct message naming the requester and the app with a link to review it.
3. **Given** an approver reviewing a request, **When** the screen is shown, **Then** it states the app name (unverified), the requester, every scope and channel, the expiry, any rotation hook destination, and that the resulting token will act as the approver, limited to those scopes and channels.
4. **Given** an approver who does not themselves have every requested scope and channel, **When** they try to approve, **Then** approval is refused and they are told which items they cannot grant.
5. **Given** an approver approves, **When** the token is issued, **Then** the approver is the token's user, the requester is recorded on the connection, the requester is notified, and the app's next poll receives the token.
6. **Given** a request that asks for message access without a channel list, **When** the requester lacks some of the requested access, **Then** it cannot be sent for approval; the person is told the app must name the channels it needs. An elevated connection never reaches the approver's direct messages.
7. **Given** the app changes a request after it was sent for approval, **When** an approver opens or approves it, **Then** the approver sees and approves only the latest version, the requester must have re-confirmed that version, and an approval given against an earlier version issues nothing.
8. **Given** an approver declines, **When** the app next polls, **Then** it learns the request was declined and the requester is notified.
9. **Given** an elevated connection, **When** the requester manages it, **Then** they can see it, rename it and disconnect it, but cannot obtain its secret, widen its channels, extend its expiry or change where its rotated secrets are delivered; those remain with the token's user.
10. **Given** someone who is not an approver, **When** they try to list, approve or decline other people's requests, **Then** they are refused.

---

### User Story 5 - Administrators see and revoke everything (Priority: P2)

An administrator opens **Organization settings → API tokens & apps** and sees every token and connected app in the organization: whose it is, who requested and approved it, its scopes, channels, expiry, last use, and an **Activity** view of its lifecycle and a sample of what it has been calling and from where. They can revoke any of them. They set the organization's maximum token lifetime. When someone leaves and is deactivated, their tokens stop working immediately, and the administrator sees on that user's profile which tokens and connected apps were theirs.

**Why this priority**: Required by security teams before rollout (G6) and by the "someone leaves" problem (38 tickets), but depends on tokens and connections existing.

**Independent Test**: As an administrator, list tokens belonging to several users, revoke one belonging to someone else and confirm it stops working at once; deactivate a user and confirm their tokens stop working and are listed on their profile; confirm the record of who created, approved and revoked a token is still available after the token itself has disappeared from the live lists.

**Acceptance Scenarios**:

1. **Given** tokens and connections belonging to many users, **When** an administrator opens the organization page, **Then** all are listed with owner, requester, approver, scopes, channels, expiry and last use, and no secret is ever shown.
2. **Given** any token, **When** an administrator revokes it, **Then** it stops working on its next request, any event stream it opened stops delivering, and its user (and requester, if different) is told.
3. **Given** an administrator, **When** they look at another person's token, **Then** they can revoke it but cannot rotate it, edit it or otherwise obtain a working secret for it.
4. **Given** a deactivated user, **When** any token belonging to them, or any connection they requested, is used, **Then** it is refused; the administrator sees those tokens and connections on the user's profile.
5. **Given** a user changes or resets their password, **When** any token belonging to them is next used, **Then** it is refused.
6. **Given** a token that has been revoked or disconnected and later removed from the live lists, **When** an administrator reviews the organization's audit record, **Then** who created it, who approved it, what access it had, how that access changed, and who revoked it and when are all still there.
7. **Given** an action that is recorded in the organization's audit log was performed with a token, **When** an administrator reads that entry, **Then** it shows the token's user as the actor and identifies which token or connection was used.
8. **Given** an administrator lowers the maximum token lifetime, **When** the change is saved, **Then** no existing token remains valid longer than the new maximum counted from that moment, and the administrator is told how many tokens were shortened.

---

### User Story 6 - Rotate tokens without downtime (Priority: P3)

An SRE turns on **Rotate automatically every N days** (1–90) on a token and enters a **rotation hook URL**. On each rotation Zulip creates a new secret, delivers it to the hook, and keeps the previous secret valid for 24 hours. **Send test delivery** posts a sample payload and shows what the destination answered. If deliveries keep failing, the token's user is told. A person who has lost a token, or suspects it leaked, can rotate it by hand and receive the new secret once.

**Why this priority**: Required by Brightwater and Oakridge, but only matters once tokens exist; manual rotation covers the basic need.

**Independent Test**: Enable rotation with a hook on a test destination; trigger a rotation; confirm the destination receives a signed payload with the new secret, both secrets work for 24 hours, the old one stops after that, and a failing destination produces retries and then a Notification Bot message.

**Acceptance Scenarios**:

1. **Given** rotation every N days with a hook, **When** a rotation is due, **Then** a new secret is created, delivered to the hook in a signed message, and the previous secret keeps working for 24 hours and then stops.
2. **Given** rotation is turned on with a hook, **When** the setting is saved, **Then** a signing secret is shown once so the destination can verify deliveries.
3. **Given** a hook URL that does not use `https`, **When** it is saved or submitted in a connection request, **Then** it is refused.
4. **Given** a hook URL that points at a destination the server is not permitted to contact (including the server itself, loopback, link-local and cloud metadata addresses, and private-network addresses the server operator has not explicitly allowed), **When** a delivery or test delivery is attempted, **Then** nothing is sent and the failure is reported as "destination not allowed" without any further detail about the destination.
5. **Given** a destination that answers with a redirect, **When** the delivery follows it, **Then** each hop is held to the same rules as the original URL, and the secret is never sent to a hop that fails them.
6. **Given** **Send test delivery**, **When** it runs, **Then** a signed sample payload containing no real secret is posted and the person sees the status code and a size-limited, plain-text excerpt of the response.
7. **Given** a delivery fails, **When** five retries over about two hours have also failed, **Then** the token's user receives a Notification Bot direct message, and the new secret is not lost: the person can still rotate manually to obtain a working one.
8. **Given** a person rotates a token by hand, **When** they confirm, **Then** the new secret is shown once and the old secret stops working immediately unless they explicitly chose to keep it for the 24-hour overlap.
9. **Given** a token is revoked during a rotation overlap, **When** either the current or the previous secret is used, **Then** both are refused.

---

### User Story 7 - A connected app asks for more later (Priority: P3)

While a request is still waiting, the app discovers it needs one more scope and updates the request; the screen and the Requests tab always show the latest version. Months after connecting, the app needs more: it sends a new request that refers to its existing connection. When that is approved, the existing token gains the new access and keeps its secret, so the app does not need to be reconfigured.

**Why this priority**: A convenience that avoids re-setup; the product is usable without it.

**Independent Test**: Connect an app, have it request an additional scope for its existing connection, approve, and confirm the same secret now carries the added scope and nothing else changed.

**Acceptance Scenarios**:

1. **Given** a waiting request, **When** the app updates it using its poll secret, **Then** the latest version is what everyone sees, and the review rules of Stories 3 and 4 apply to that version.
2. **Given** a request that is approved, declined, claimed or expired, **When** the app tries to update it, **Then** the update is refused.
3. **Given** an existing connection, **When** an upgrade request is started for it, **Then** it is accepted only if it proves possession of that connection's current secret.
4. **Given** an upgrade request, **When** it is reviewed, **Then** the screen shows what would be added to the existing access, and only the connection's token's user can approve it, and only for access they themselves have.
5. **Given** an approved upgrade, **When** the app next uses its existing secret, **Then** the added access is in effect and the change is recorded in the connection's activity and the organization's audit record.

---

### Edge Cases

- **Phishing through connect links**: anyone can start a request and send its link to anyone. The connection screen is the only defence, so it must never look pre-approved, must label the app name as unverified, and must show everything that will be granted. A request bound to one requester cannot be taken over by another person who obtains the link.
- **Text supplied by strangers**: app names and token names appear in screens, Notification Bot messages and emails. They must always appear as literal text and never be interpreted as formatting, links or mentions.
- **Request flooding**: unauthenticated request creation, poll attempts, "Ask an administrator" notifications and test deliveries are all abusable in bulk and must be rate limited. A member cannot use "Ask an administrator" to spam approvers.
- **Approved but never claimed**: an approved request that is not claimed within 24 hours of approval is cancelled and its token revoked.
- **Awaiting approval for a long time**: a request sent to administrators expires if not decided within 7 days; requester and app learn that it expired.
- **Approver cannot grant**: if no approver has the access a request needs (for example a private channel no approver is in), it cannot be approved by anyone and is declined or left to expire; it is never issued with access nobody approved from their own.
- **The token's user loses access later**: role change, leaving a private channel, removal from a group. The token loses the same access at once; it regains it only if the user does.
- **User becomes a guest or leaves the "can create API tokens" group**: existing tokens keep working within the user's reduced permissions; no new tokens can be created.
- **Deactivated then reactivated user**: tokens revoked by deactivation stay revoked.
- **Bot tokens**: a bot's tokens are managed by the bot's current owner; deactivating the bot revokes them; a bot's token can never do more than the bot.
- **Expiry and rotation together**: rotation never extends a token's expiry; an expired token is not rotated; expiry during an overlap ends both secrets.
- **Channel removed or archived**: a listed channel that no longer exists or is archived simply reaches nothing; it does not widen the token.
- **Message moved out of a listed channel**: it is no longer reachable with the token.
- **Event streams outlive changes**: a stream opened with a token stops delivering as soon as the token is revoked, expires or is rotated out, and narrows as soon as its channels or scopes are reduced. A token can use only event streams it opened itself.
- **Token on the wrong organization or with the wrong user's email**: refused exactly like a wrong key.
- **Feature switched off by the server operator**: nothing token-related is offered and existing tokens are refused; the Full access key is unaffected; switching back on restores tokens that have not otherwise expired or been revoked.
- **Hook destination becomes disallowed or unreachable**: deliveries fail, are retried and are then reported to the token's user; rotation is not silently switched off, and the person can obtain a working secret by manual rotation.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Members of the organization's "can create API tokens" group (default: all members) MUST be able to create personal tokens for themselves and tokens for bots they own. Guests MUST NOT be able to create tokens or connect apps, whatever that group contains.
- **FR-002**: Each token MUST have a name (at most 60 characters), one or more scopes from the scope catalog, an optional channel list, an expiry, and optional rotation settings. Offered expiries are 7, 30, 90 and 365 days or a chosen date, never beyond the organization's maximum token lifetime.
- **FR-003**: Each token MUST belong to exactly one user or bot in one organization. A user may have at most 50 active tokens and a bot at most 10; elevated connections count against the approver's limit.
- **FR-004**: A request made with a token MUST be performed as the token's user, and MUST be permitted only if (a) the action is covered by one of the token's scopes, (b) the token's user is permitted to perform it at that moment, and (c) the token's channel list, if any, permits it. A token MUST never enable anything its user could not do in the web app.
- **FR-005**: Any action that the scope catalog does not cover MUST be refused for token requests. New capabilities added to Zulip in future MUST be unavailable to tokens until deliberately assigned to a scope.
- **FR-006**: Regardless of scopes, a token MUST NOT be usable to: view, fetch or regenerate any Full access key (the user's or a bot's); create, edit, rotate, revoke or list tokens; approve or decline connection requests; change the token's user's own credentials, email or account settings; or create or manage bots. The only token-related information a token can read is its own name, scopes, allowed channels and expiry.
- **FR-007**: Token secrets MUST be recognisable (`zt_` followed by 40 random letters and digits) and MUST be accepted wherever a Full access key is accepted today, including with the user's email as a username and in incoming webhook URLs. Scope and channel restrictions MUST apply identically on every one of those entry points.
- **FR-008**: A token secret MUST be shown exactly once, to the person who created or manually rotated it or to the app that claims it. The system MUST NOT retain it in a form from which it can be read back, and MUST NOT include it in any list, activity view, log, error report, notification or email.
- **FR-009**: An expired, revoked or rotated-out token, a token presented with another user's email or to another organization, and a token belonging to a deactivated user MUST all produce a response indistinguishable from a wrong API key today.
- **FR-010**: A request refused for lack of scope or by a channel limit MUST receive a clear error that distinguishes "this token is not allowed to do this" from "invalid credentials", without revealing anything about content outside the token's reach.
- **FR-011**: Existing limits on failed authentication and on request rates MUST apply to token requests.

**Scope catalog**

- **FR-012**: The system MUST offer exactly these scopes, each covering only what is listed:

  | Scope | What it allows |
  |---|---|
  | `messages:read` | Read messages and message history, search, and use real-time events |
  | `messages:send` | Send messages, add reactions, upload files |
  | `messages:manage` | Edit, move and delete messages |
  | `channels:read` | List channels, their subscribers and topics |
  | `channels:manage` | Create channels, change channel settings and subscriptions |
  | `users:read` | List users, profiles and presence |
  | `users:manage` | Deactivate and reactivate users, change roles and user groups |
  | `organization:manage` | Change organization settings, custom emoji, linkifiers, playgrounds |
  | `uploads:read` | Download uploaded files |

- **FR-013**: Scopes MUST be described in plain words wherever a person chooses or approves them.
- **FR-014**: Real-time events and initial real-time state delivered to a token MUST contain only the kinds of information its scopes allow (for example, no user directory without `users:read`).
- **FR-015**: The Full access key MUST continue to carry every capability it has today.

**Channel limits**

- **FR-016**: A channel-limited token MUST be unable to obtain, by any route, message content, message metadata, topics, files, unread or conversation information, or real-time events from any channel not in its list or from any direct message. This MUST hold for fetching, searching with any filter, looking up a message by identifier, edit history, reactions, read receipts, rendering, file download, real-time events and their initial state, and every other capability its scopes give it.
- **FR-017**: A channel-limited token MUST be unable to send, schedule, react to, flag, edit, delete or move anything outside its listed channels, including moving a message from a listed channel to an unlisted one, and including messages sent through incoming webhook URLs.
- **FR-018**: Real-time filtering for channel-limited tokens MUST be enforced by the server on every event stream the token opens, whatever filter the client asks for or omits. Client libraries MAY read the token's allowed channels for convenience but MUST NOT be relied on for enforcement.
- **FR-019**: With a channel-limited token, channel listing and channel management capabilities MUST be confined to the listed channels, and creating channels MUST be refused.
- **FR-020**: Channels can be added to a token's list only if the token's user can access them at that moment, both at creation and on every later edit. An empty list MUST mean "no channels".
- **FR-021**: Reductions to a token's channels or scopes, and loss of access by the token's user, MUST take effect on the token's next request and on event streams that are already open.
- **FR-022**: A token MUST be able to use only event streams that it opened itself.

**Connection requests**

- **FR-023**: Anyone MUST be able to start a connection request for an organization without credentials, supplying an app name (at most 60 characters), scopes, and optionally channels, an expiry and a rotation hook URL. The response gives a request identifier, a poll secret and a connect link. A request MUST grant nothing until a signed-in person approves it.
- **FR-024**: Request creation, poll attempts and request updates MUST be rate limited, and unknown requests and wrong poll secrets MUST be refused without revealing whether a request exists.
- **FR-025**: Only signed-in, non-guest members of the "can create API tokens" group MUST be able to view a connection screen, connect an app, or ask an administrator. Once a person has acted on a request it is bound to them as requester; afterwards only that requester and approvers may view or act on it.
- **FR-026**: The connection screen MUST show the app name as literal text, marked as supplied by the app and unverified, with the scopes in plain words, the channels, the expiry, any rotation hook destination, who the token will act as, and advice to continue only if the person started the connection.
- **FR-027**: A person MUST be able to approve a request themselves (**Connect**) only if every requested scope and channel is within their own access; this MUST be enforced by the system and not only by the screen. The resulting token's user is that person.
- **FR-028**: If a request needs access the person lacks, those items MUST be marked **Needs approval** and the person MUST be able to **Ask an administrator**, which notifies every approver by Notification Bot direct message with a link to the request.
- **FR-029**: Approvers MUST be able to see all requests awaiting approval in a **Requests** tab and approve or decline them. An approver MUST be able to approve only if every requested scope and channel is within the approver's own access. Approval MAY set a shorter expiry than requested.
- **FR-030**: When an approver approves a request that needed access beyond the requester's, the token MUST be issued with the approver as the token's user and the requester recorded on the connection. Before approving, the approver MUST be shown that the app will act as them within the listed scopes and channels.
- **FR-031**: A request that needs approval and includes any message scope MUST have a channel list; otherwise it cannot be sent for approval. An elevated connection MUST never reach direct messages.
- **FR-032**: Approving and declining MUST be possible only by a person in an interactive signed-in session, never with a token or an API key.
- **FR-033**: An app MUST be able to update a request with its poll secret only while no token has been issued and the request is not declined, claimed or expired. Any change to scopes, channels, expiry or rotation hook MUST discard every confirmation already given: the requester must review the new version, and if it needs approval, must ask again, before any approver can approve it.
- **FR-034**: Every approval MUST be tied to the exact version of the request that the approving person was shown. An approval against an older version MUST issue nothing and MUST show the latest version instead.
- **FR-035**: After approval the app MUST receive the token on its next poll, together with what it needs to use it (the organization address and the token's user's email). The secret is delivered once; earlier polls report "pending", later polls report "claimed", and a declined or expired request is reported as such.
- **FR-036**: Requests nobody has acted on MUST expire 24 hours after creation; requests awaiting approval MUST expire 7 days after being sent for approval; approved requests not claimed within 24 hours MUST be cancelled and their token revoked.
- **FR-037**: The requester and approvers MUST be able to decline a request. The requester MUST be notified by Notification Bot direct message when a request is approved, declined or expires while awaiting approval.
- **FR-038**: Both the requester and the token's user MUST see the connection in their **Connected apps** list, showing who approved it when that is someone other than the requester.
- **FR-039**: An upgrade request for an existing connection MUST be accepted only with proof of possession of that connection's current secret, MUST show what it would add, and MUST be approvable only by the connection's token's user and only for access they have. On approval the existing token gains the added access and keeps its secret.

**Managing tokens and connections**

- **FR-040**: The token's user MUST be able to see, rename, change channels, change expiry (within the maximum), change rotation settings, rotate and revoke their own tokens and connections. A bot's owner has the same abilities for the bot's tokens.
- **FR-041**: The requester of a connection where they are not the token's user MUST be able to see it, rename it and disconnect it, and MUST NOT be able to rotate it, obtain its secret, add channels, extend its expiry or set or change its rotation hook.
- **FR-042**: Organization administrators MUST be able to see every token and connection in the organization and revoke any of them, and MUST NOT be able to rotate, edit or obtain a secret for a token that is not theirs.
- **FR-043**: No edit to an existing token may add scopes except through an approved upgrade request (FR-039).
- **FR-044**: Revocation and **Disconnect** MUST stop the token (current and any previous secret) on its next request, stop its open event streams, cancel pending rotation deliveries, and remove it from the live lists.
- **FR-045**: Deactivating a user or bot MUST immediately revoke every token belonging to them and every connection they requested. A user changing or resetting their password MUST revoke every token belonging to them.
- **FR-046**: Administrators MUST be able to set the organization's maximum token lifetime (none, 30, 90, 180 or 365 days; default none). It applies to new tokens, to expiry edits and to connection approvals; when lowered, existing tokens are shortened so none outlives the new maximum counted from the change.
- **FR-047**: Administrators MUST be able to choose who can create tokens; owners MUST be able to choose who can approve app connections (default: administrators).
- **FR-048**: Server operators MUST be able to switch the whole feature off for a server.
- **FR-049**: An administrator viewing a user's profile MUST see that user's tokens and connected apps, including those revoked by deactivation, so that they can be re-established under someone else.

**Rotation**

- **FR-050**: A person who can change a token's rotation settings MUST be able to turn on automatic rotation every N days (1–90). Each automatic rotation creates a new secret and keeps the previous one valid for 24 hours.
- **FR-051**: Manual rotation MUST show the new secret once and MUST invalidate the old one immediately unless the person explicitly chooses the 24-hour overlap.
- **FR-052**: If a rotation hook is set, each rotation MUST deliver the token's identifier and name, the new secret, its expiry and the time until which the previous secret remains valid, in a message the destination can verify with a per-token signing secret. The signing secret is shown once when the hook is set (or delivered once to the app with its token when the hook came from a connection request).
- **FR-053**: Rotation hook URLs MUST use `https`. This is checked when the URL is saved, when it is submitted in a connection request, and at every delivery.
- **FR-054**: Deliveries and test deliveries MUST be subject to the server's protections for outbound requests to user-supplied addresses. By default they MUST NOT reach the Zulip server itself, loopback, link-local or metadata addresses, or private-network addresses. Private-network destinations MUST be reachable only where the server operator has explicitly allowed those specific destinations. The check MUST be made against the address actually contacted, at the time of contact.
- **FR-055**: Redirects MAY be followed, up to a small fixed number, only when every hop satisfies FR-053 and FR-054; otherwise the delivery fails and nothing further is sent.
- **FR-056**: **Send test delivery** MUST be available wherever the hook can be edited and only to people who can edit it. It MUST send a signed sample payload that contains no real secret, MUST be rate limited, and MUST show the status code and a size-limited excerpt of the response rendered as plain text. When the destination is not allowed, it MUST report only that, with no detail learned from the attempt.
- **FR-057**: A failed delivery MUST be retried 5 times with increasing delays over about 2 hours. If all fail, the token's user MUST receive a Notification Bot direct message. Delivery outcomes MUST appear in the token's activity without the payload.
- **FR-058**: Rotation MUST NOT extend a token's expiry, and expired or revoked tokens MUST NOT be rotated.

**Visibility, audit and notifications**

- **FR-059**: Each token and connection MUST have an **Activity** view showing who created, requested, approved, changed, rotated and revoked it, delivery outcomes, and a sample of the capabilities it used with the network address they came from (at most one entry per capability per token per hour, kept 90 days). The token's user, the requester and administrators can see it.
- **FR-060**: The following MUST be recorded in the organization's durable audit record, with who did it and when, and MUST remain there after the token is removed: creation, approval (with requester and approver), every change to scopes, channels, expiry or rotation hook, manual rotation, and revocation (with the reason: by a person, deactivation, password change, expiry, or unclaimed). Routine automatic rotations and sampled usage need not be.
- **FR-061**: Actions performed with a token that are recorded in the organization's audit log today MUST continue to be recorded with the token's user as the actor and MUST additionally identify the token or connection used.
- **FR-062**: Revoked and disconnected tokens MUST disappear from live lists at once. Their activity MUST remain available to administrators for 30 days before it is deleted.
- **FR-063**: The token's user MUST receive an email when a token is created for them or a connection is approved with them as the token's user, stating the name, scopes, channels and expiry and how to manage or revoke it. The email MUST NOT contain the secret.
- **FR-064**: The token's user and the requester MUST receive an email reminder 7 days and 1 day before a token expires.
- **FR-065**: Names supplied by apps or users MUST appear as literal text in every screen, Notification Bot message and email.
- **FR-066**: The system MUST make it possible to measure tokens created per organization, the share of API traffic on scoped tokens versus Full access keys, connection approval rate and time to approval, and rotation delivery success rate.

**Compatibility**

- **FR-067**: The Full access key, the endpoints that regenerate it, the mobile apps, the terminal client and all existing integrations MUST behave exactly as before. Regenerating the Full access key MUST NOT affect tokens, and nothing about tokens MUST change the Full access key.
- **FR-068**: The existing API key MUST be presented as the **Full access key** in the interface, with guidance to prefer scoped tokens for new integrations.
- **FR-069**: User-facing and API documentation MUST describe tokens, scopes, channel limits, connecting apps, rotation hooks (including which destinations are allowed and how a server operator allows internal ones) and the administrator views.

### Key Entities

- **API token**: A credential belonging to one user or bot in one organization. Has a kind (personal, bot, connection), name, scopes, optional channel list, expiry, creation and last-use times, the last four characters of its secret for display, optional rotation settings (interval, hook destination, signing secret), and, for connections, the requester and the approver. Its secret is never retrievable; during a rotation overlap a previous secret is also accepted until a stated time.
- **Connection request**: An app's proposal for access to one organization. Has an app name, requested scopes, channels, expiry and rotation hook, a version that changes whenever the app edits it, a poll secret known only to the app, a state (pending, awaiting approval, approved, declined, claimed, expired), the requester once someone has acted on it, the approver, and optionally the existing connection it would upgrade.
- **Token activity entry**: Something that happened to or with a token: created, requested, approved, claimed, access changed, rotated, delivery succeeded or failed, revoked, or used (sampled). Has who acted, when, and for usage the capability and the network address.
- **Audit record entry**: The organization's durable record of security-relevant token lifecycle events; outlives the token.
- **Scope**: A named bundle of capabilities from the fixed catalog.
- **Organization settings**: who can create tokens, who can approve app connections, maximum token lifetime. **Server setting**: feature on or off, and which internal destinations rotation hooks may reach.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped, expiring token and have a script working with it in under 2 minutes without reading documentation.
- **SC-002**: A person can connect an app from opening the connect link to the app holding a working token in under 30 seconds when no administrator approval is needed, with no key copied by hand.
- **SC-003**: In testing that attempts every capability available to tokens, a channel-limited token obtains zero items of content from unlisted channels or direct messages, and a token performs zero actions outside its scopes or beyond its user's own permissions.
- **SC-004**: Revoking a token, deactivating its user, or removing a channel from it takes effect within 5 seconds for new requests and for already-open real-time streams.
- **SC-005**: No token secret can be recovered from any screen, list, email, notification, log or stored record after the one time it is shown or delivered.
- **SC-006**: For every token that has ever existed in an organization, an administrator can answer "who created it, who approved it, what could it do, and who revoked it and when" at least 30 days after its removal.
- **SC-007**: 100% of existing integrations, mobile sessions and terminal clients using the Full access key keep working through the upgrade with no reconfiguration.
- **SC-008**: At least 95% of automatic rotations deliver the new secret to their hook on the first attempt or within the retry window, and integrations reading from the hook see no failed requests across a rotation.
- **SC-009**: No rotation hook delivery or test delivery ever reaches a destination that the server's outbound protections and the server operator's explicit allowances do not permit.
- **SC-010**: Median time from "Ask an administrator" to a decision is under one working day in the design-partner organizations.
- **SC-011**: Within 6 months of GA, the share of Zulip Cloud Standard and Plus organizations making API calls with a human user's Full access key falls from 61% to below 40%, and support tickets asking for scoped, channel-limited or expiring keys fall by at least 75%.
- **SC-012**: Authenticating with a token adds no delay that users or integrations can perceive compared with the Full access key.

## Assumptions

### Decisions where this specification departs from, or adds to, the PRD

Nobody was available to confirm these. Each resolves a conflict between a PRD detail and the PRD's own goals, or closes a gap that would let the feature be misused. They should be confirmed with the product manager and engineering leads before or during planning.

- **Channel limits are enforced by the server on real-time events (FR-016, FR-018, FR-022).** PRD §7.3 has the client libraries read the token's allowed channels and voluntarily ask for a filtered event stream. A token holder who simply does not ask for the filter would then receive every event, including direct messages, which contradicts G2. The libraries may still read the allowed channels for convenience.
- **Channel limits apply to every route, not only the listed message endpoints (FR-016, FR-017, FR-019).** PRD §7.3 names a handful of read endpoints and message sending. Routes such as reactions, read receipts, file downloads, message editing and moving, topic lists, incoming webhooks and the initial real-time state would otherwise leak or change content outside the listed channels.
- **Rotation hooks obey the server's outbound-request protections (FR-054, FR-055, FR-056).** PRD §7.4 sends deliveries directly from the server, bypassing the outgoing proxy, following redirects, and returning the response body to the person who pressed "Send test delivery". Since any member can create a token with a hook, and an unauthenticated app can propose one, that would let any member make the server send requests to, and read responses from, anything on the server's internal network (including cloud metadata services), on Zulip Cloud as well as self-hosted. The self-hosted partners' need to reach an internal secret store is met instead by the server operator explicitly allowing those destinations. Zulip Cloud customers such as Oakridge will need a hook endpoint reachable from the public internet.
- **The receipt email contains no secret (FR-063).** PRD §11 includes a ready-to-paste `zuliprc` in the email. That contradicts G4 ("shown once … can never be viewed again"), would require the secret to be kept or mailed in readable form, and for elevated connections would send the app's secret to a different person's inbox.
- **Token lifecycle is kept in the durable audit record and survives deletion (FR-060, FR-062).** PRD §12 keeps lifecycle only in the token's own activity, which is deleted with the token, immediately for connections. Anyone able to disconnect a connection could then erase the evidence of what it was and did, contradicting G6. The PRD's concern about noise is addressed by leaving routine automatic rotations and sampled usage out of the audit record.
- **Audit entries identify the token used (FR-061).** PRD §7.2 records token actions exactly as if the user had acted. With elevated connections acting as an administrator, the administrator would otherwise be indistinguishable from an app someone else installed.
- **Requesters of elevated connections cannot rotate or widen them (FR-041).** PRD §5.3.7 and §9 let the requester rotate (and so read the secret of) and edit a token that acts as the approver. Rotation, channel additions, expiry extensions and hook changes stay with the token's user; the requester keeps view, rename and disconnect.
- **Elevated connections must be channel-limited when they include message scopes (FR-031).** Otherwise an approver who approves "read messages" for someone else's app has handed it their own direct messages and private channels.
- **Approval is bound to the version reviewed, and edits reset confirmations (FR-033, FR-034).** PRD §4.4 lets the app change a request while it is awaiting approval. Without this, an app could add `organization:manage` between the approver reading the request and clicking Approve.
- **Upgrades require proof of the existing secret and approval by the token's user (FR-039).** PRD §4.4 lets any new request name a `connection_id`. Otherwise anyone could propose widening someone else's connection, and a second approver could widen a token that acts as a first approver.
- **Tokens cannot manage tokens or reach Full access keys (FR-006).** PRD §9 does not say which credentials may call the token-management endpoints; a narrow token must not be able to mint a broader one or fetch a bot's Full access key. Token management remains available in the web app and with the Full access key.
- **Manual rotation invalidates the old secret immediately by default (FR-051).** The PRD describes the 24-hour overlap for automatic rotation only; a person rotating because a secret leaked needs the old one dead at once.
- **Deactivating a requester revokes the connections they requested (FR-045).** PRD §4.7 covers only tokens "that belong to" the deactivated user. An app set up by someone who has left would otherwise keep elevated access; §4.7 already expects such apps to be reconnected under someone else.
- **Administrators can revoke but not rotate or edit other people's tokens (FR-042).** Consistent with PRD §9; stated explicitly because rotating would hand the administrator a credential that acts as another person.

### PRD open questions, resolved for the beta

- Rotation intervals shorter than 1 day are not offered (PRD §14.1, "leaning no").
- The connect screen always opens in the browser; the mobile apps do not show it (PRD §14.2).
- The interface says "Connected apps" (PRD §14.3).
- `messages:send` is not split into channels and direct messages (PRD §14.4); a channel list already excludes direct messages.

### Other assumptions

- Every token has an expiry. A connection request that names none defaults to 90 days, capped by the organization maximum. With no organization maximum, a custom date may be any future date.
- A rotation hook proposed by an app in a connection request is shown on the connection screen for approval. A connection request cannot itself turn on automatic rotation; a person who can edit the connection's rotation settings sets the interval afterwards, and until then the hook receives manual rotations only.
- Asking an administrator requires the same eligibility as connecting an app (non-guest member of the "can create API tokens" group).
- Requests awaiting approval expire after 7 days and approved requests must be claimed within 24 hours; the PRD gives 24 hours only for requests nobody has acted on.
- When a user becomes a guest or leaves the "can create API tokens" group, their existing tokens keep working within their reduced permissions; administrators can revoke them.
- When the server operator switches the feature off, existing tokens are refused but not deleted.
- "Changing their password" includes password resets. Regenerating the Full access key does not revoke tokens.
- The response excerpt shown by Send test delivery is limited to roughly the first kilobyte.
- Connect-link phishing (someone sending a victim a link to a request they control) is mitigated in the beta by the unverified-app labelling, the explicit consent screen and rate limits. A confirmation code displayed by both the app and the connection screen was considered and left for planning or a later release; this residual risk should be reviewed with security before GA.
- Existing Zulip protections for state-changing actions in the web app (signed-in session, protection against cross-site request forgery) apply to Connect, Ask an administrator, Approve and Decline.
- The client libraries (python-zulip-api 0.10, zulip-js 0.6) are released separately; this feature does not depend on them for correctness or security.
- Out of scope, as in the PRD: a public app directory or cross-organization OAuth provider; replacing session login or the mobile login flow; per-message or per-topic access control; removing the Full access key. No data migration is needed.
- Because this feature is security-sensitive, adds database tables and changes API behaviour, the plan should be reviewed by maintainers before implementation, per the repository's contribution guidelines.
