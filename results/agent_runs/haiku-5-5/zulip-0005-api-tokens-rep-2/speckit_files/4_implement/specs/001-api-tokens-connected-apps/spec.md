# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps` (directory name only; no git branch was created)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs, and nothing more."

## Overview

Today every Zulip user has one API key. It can do everything the user can do, never expires, and can only be stopped by regenerating it, which breaks every other integration that uses it. This feature lets organizations issue scoped, optionally channel-limited, optionally expiring and rotating credentials ("API tokens") to people, bots and apps, and lets apps connect to an account through an approval step in Zulip instead of by copying keys. Administrators gain visibility into and control over every such credential in their organization.

The existing per-user API key keeps working unchanged. In the user interface it is labelled the **Full access key**.

## Clarifications

### Session 2026-12-24

No live clarification session was possible (no one was available to answer). The open questions in the PRD (§14) and the ambiguities found while drafting were resolved as recorded in the **Assumptions** section below. The most consequential decisions are:

- Rotation intervals are 1 to 90 days in the beta; sub-day rotation is out of scope (PRD §14.1).
- The connection screen is served in the browser; the mobile apps hand off to the browser (PRD §14.2).
- The user-facing term is "Connected apps" (PRD §14.3).
- `messages:send` is not split into channel and direct-message scopes in the beta (PRD §14.4).
- A rotation hook's destination is shown to the person approving a connection before they approve it (a security decision added by this specification; see FR-027).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal token for a script (Priority: P1)

A member wants a script on their laptop to read messages, and does not want to give it the full power of their account. They create a token from their personal settings, choose only the scopes the script needs, choose an expiry, and copy the secret once. The script authenticates with that token; any action outside its scopes is refused.

**Why this priority**: This is the core value of the feature (least privilege and expiry) and everything else builds on tokens that carry scopes and expire. Without it no other story delivers value.

**Independent Test**: As a member, create a token with only the `messages:read` scope and a 30-day expiry, copy the secret, call a message-reading endpoint with it (succeeds), then try to send a message with it (refused). Can be fully tested without channel limits, rotation or connected apps.

**Acceptance Scenarios**:

1. **Given** a member with access to the token settings, **When** they create a token named "Laptop backup script" with only `messages:read` and a 30-day expiry, **Then** the token is listed under their API tokens with its name, scopes, expiry and the last four characters of its secret.
2. **Given** a token was just created, **When** the member views the token list or the token's details again, **Then** the full secret is never shown again; only its last four characters are displayed.
3. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused with an authorization error and the message is not sent.
4. **Given** a token with `messages:read`, **When** it is used to read messages, **Then** the request succeeds and acts as the token's user.
5. **Given** a member who is not in the group allowed to create tokens, **When** they try to create one, **Then** creation is refused and no token is created.
6. **Given** a member who already has 50 active tokens, **When** they try to create another, **Then** creation is refused with a message explaining the limit.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A dashboard should only show alerts from one channel, and a CI bot should only post to its build channel. The creator limits the token to a list of channels. The token then reads and posts only in those channels and never sees direct messages.

**Why this priority**: Channel limits are the most-requested capability in the support backlog and the main reason design partners need scoped access (G2). It is the second half of least privilege.

**Independent Test**: Create a token limited to one channel the user belongs to. Confirm that reading messages returns only that channel's messages, that the token cannot see direct messages, and that it cannot post to any other channel. Can be tested without connected apps or rotation.

**Acceptance Scenarios**:

1. **Given** a token limited to channel A, **When** it reads messages across the organization, **Then** only messages from channel A are returned, and no direct messages are returned.
2. **Given** a token limited to channel A, **When** it posts to channel B, **Then** the post is refused and nothing is posted.
3. **Given** a token limited to channel A, **When** it posts to channel A, **Then** the message is posted in channel A as the token's user.
4. **Given** a token limited to channel A, **When** an app subscribed to its event stream asks for new messages, **Then** it receives new messages from channel A only.
5. **Given** a member creating a token, **When** they try to add a channel they cannot access, **Then** the channel is refused and the token is not saved with it.
6. **Given** a token limited to channels A and B, **When** the member removes channel B from the token, **Then** the change takes effect on the token's next request and messages from channel B are refused from then on.

---

### User Story 3 - Connect an app with one click (Priority: P1)

A developer has a dashboard that needs access to Zulip. The dashboard asks for the access it needs, shows the user a link, and the user clicks it. In Zulip the user sees the app's name, the access in plain words, the channels and the expiry, and clicks **Connect**. The dashboard receives its token without anyone copying a key.

**Why this priority**: Connecting without pasting keys is the second most-requested capability and the core of G3. When the requester already has all the access requested, it delivers full value on its own.

**Independent Test**: Start a connection request from a test client asking for `messages:read` on one channel the user can access. Open the link, click **Connect**, and confirm the client's next claim returns a working token. Can be tested without administrator approval or rotation.

**Acceptance Scenarios**:

1. **Given** an app that has submitted a connection request, **When** it polls for its token before anyone has approved it, **Then** it receives a "pending" status and no token.
2. **Given** a signed-out user who opens the connect link, **When** they sign in, **Then** they see the connection screen with the app name, scopes in plain words, channels and expiry.
3. **Given** a connection request whose scopes and channels are all within what the user may do, **When** the user clicks **Connect**, **Then** a token is issued, the app's next claim receives it once, and the connection appears in the user's Connected apps list.
4. **Given** a token was delivered to an app, **When** the app claims again, **Then** the secret is not delivered a second time and the status is "claimed".
5. **Given** a connection request that has not been approved for 24 hours, **When** the user opens the link or the app polls, **Then** the request is expired and no token can be issued from it.
6. **Given** an app that has already been connected, **When** the user disconnects it, **Then** its token stops working immediately and the connection disappears from every list.

---

### User Story 4 - Ask an administrator for access the requester lacks (Priority: P2)

An on-call dashboard needs to read a private incident channel that the person installing it is not a member of. On the connection screen, the access they lack is marked **Needs approval** and the button reads **Ask an administrator**. Approvers receive a direct message, review the request in the Requests tab, and approve or decline it. The requester sees the outcome, and the connection records who requested it and who approved it.

**Why this priority**: This story answers the "the request should come to IT, not stall" need (G3) and is required for regulated customers such as Meridian. It depends on the connection flow in User Story 3.

**Independent Test**: As a member without access to a private channel, request a connection that includes that channel. Confirm the connection screen shows **Ask an administrator**, an approver receives a direct message, the approver approves it in the Requests tab, and the app's next claim receives a token. Can be tested with one approver and one requester.

**Acceptance Scenarios**:

1. **Given** a connection request that includes access the user does not have, **When** the user opens the connection screen, **Then** the items they cannot grant are marked **Needs approval** and the button reads **Ask an administrator** instead of **Connect**.
2. **Given** a user clicks **Ask an administrator**, **When** the request is recorded, **Then** every approver receives a direct message from Notification Bot that names the requester, the app and links to the request.
3. **Given** a pending approval request, **When** an approver opens the Requests tab, **Then** they see the app, the requester, the scopes, the channels, the expiry and the rotation hook destination (if any).
4. **Given** an approver approves the request, **When** the app next claims, **Then** it receives a token, the requester gets a direct message, and the connection shows as "approved by" that approver.
5. **Given** an approver declines the request, **When** the app next claims, **Then** no token is issued, the status is "declined", and the requester gets a direct message.
6. **Given** a member who is neither the requester nor an approver, **When** they try to approve or decline a request, **Then** the action is refused.
7. **Given** an approved request that needed access beyond the requester's, **When** the token is issued, **Then** its owner is the approver whose access supplies the access, the requester is recorded as the requester, and the connection lists both.

---

### User Story 5 - Rotate a credential automatically into a secret store (Priority: P2)

An SRE sets a token to rotate every 30 days and enters the URL of an internal secret store. On each rotation Zulip creates a new secret, delivers it to that URL, and keeps the old secret working for 24 hours so running jobs do not fail. The SRE can test the delivery to see exactly what the secret store answered, and is told by a direct message if delivery keeps failing.

**Why this priority**: Automatic rotation is what enterprise design partners require before they can adopt the feature (G5), but it is only meaningful once tokens exist (User Stories 1 to 3).

**Independent Test**: Turn on 30-day rotation with a test hook URL on a token. Trigger a rotation (or wait for the scheduled one), confirm the hook receives the new secret with a valid signature, and confirm the old secret still works for 24 hours and then stops. Can be tested without channel limits or approvals.

**Acceptance Scenarios**:

1. **Given** a token the user may manage, **When** they turn on rotation every 30 days with an `https` hook URL, **Then** the per-token signing secret is shown once and the settings are saved.
2. **Given** a rotation hook URL that does not use `https`, **When** the user saves it, **Then** saving is refused.
3. **Given** rotation is due, **When** the rotation runs, **Then** a new secret is created, the hook receives the token ID, name, new secret, expiry and the time the previous secret stops working, signed with `X-Zulip-Signature`, and the previous secret keeps working until that time.
4. **Given** the previous secret's 24-hour window has passed, **When** it is used, **Then** it is refused like any wrong key.
5. **Given** a hook delivery fails, **When** it is retried five times over two hours and every attempt fails, **Then** the token's user receives a direct message from Notification Bot and the failure is recorded in the token's activity.
6. **Given** a user clicks **Send test delivery**, **When** the hook answers, **Then** the user sees the status code and response body from the hook, and the test does not change the token's secret.
7. **Given** the hook answers its first request with a redirect, **When** delivery is attempted, **Then** the redirect is followed and the delivery is considered successful if the final response is successful.

---

### User Story 6 - Administrators see and revoke every token and connection (Priority: P2)

An administrator wants to know which integrations exist, whose they are, and what they have been doing. They open the organization's API tokens page, see every token and connection, open one to see its activity (who created, approved, rotated or revoked it, and the endpoints it called with IP addresses), and revoke it. When an employee is deactivated, their tokens stop working at once and the administrator can see what they had set up.

**Why this priority**: Visibility for administrators (G6) is required by security teams and addresses the 38 tickets about lost integrations, but it reads data produced by Stories 1 to 5.

**Independent Test**: Create tokens and connections as two different members. As an administrator, confirm both appear on the organization page with owners, activity and revocation. Deactivate one member and confirm their tokens stop working and remain listed on their profile. Can be tested independently of rotation.

**Acceptance Scenarios**:

1. **Given** tokens and connections owned by several members, **When** an administrator opens the organization's API tokens page, **Then** all of them are listed with their owner, requester, approver, scopes, channels, expiry and activity summary.
2. **Given** a token, **When** an administrator revokes it, **Then** it stops working immediately and it is recorded in the token's activity.
3. **Given** a user with live tokens, **When** they are deactivated, **Then** every token that belongs to them stops working immediately.
4. **Given** a deactivated user's profile, **When** an administrator views it, **Then** the list of their tokens and connected apps is shown so they can be reconnected under someone else.
5. **Given** a token whose user changes their password, **When** the change is saved, **Then** all of that user's scoped tokens are revoked (the Full access key is not affected by this rule).
6. **Given** a token used by an app, **When** the owner or an administrator opens its Activity tab, **Then** the endpoints it called in the last 90 days are listed with a sampled count and IP addresses.
7. **Given** a member who is not an administrator and not the token's user or requester, **When** they try to see or revoke that token, **Then** they cannot see it in any list and revocation is refused.

---

### User Story 7 - Apps that grow after connecting (Priority: P3)

While a connection request is still waiting, the user turns on a second feature in the app ("also post weekly reports"). The app updates its pending request to add the channel and scope, rather than making the user start again. Later, after the app is connected, it asks for more access; once approved, the same token gains the new access and keeps its secret, so the integration does not need reconfiguring.

**Why this priority**: It removes friction for apps that discover their needs during setup, but the core connection flow works without it.

**Independent Test**: Start a connection request, update it while pending to add a scope, and confirm the Requests tab and connection screen show the updated list. After connecting, send a new request referencing the connection, approve it, and confirm the token's secret is unchanged and its scopes include the new one.

**Acceptance Scenarios**:

1. **Given** a pending connection request, **When** the app updates its scopes or channels with its poll secret, **Then** the connection screen and the Requests tab show the latest version.
2. **Given** a request whose status is no longer pending or needs approval, **When** the app tries to update it, **Then** the update is refused.
3. **Given** a connected app, **When** it submits a new request for more access referencing the existing connection, **Then** after approval the existing token gains the new scopes and channels, keeps the same secret, and the change is recorded as a scope change in its activity.
4. **Given** an app that submits a wrong poll secret, **When** it tries to update or claim a request, **Then** the request is refused.

### Edge Cases

- A token's user loses access to a channel the token is limited to: the token immediately loses access to that channel too, because its effective permissions are its scopes intersected with the user's current access.
- A user's role is lowered (for example, from administrator to member) while they own tokens: the tokens lose any access the user no longer has, without being deleted.
- A token is limited to a channel that is later archived or deleted: requests against it are refused and the token list shows the channel as unavailable.
- A connection request is submitted with an expiry in the past, with an empty scope list, or with no channels and no scopes: the request is refused.
- A pending connection request is approved after its owner has been deactivated: approval is refused.
- An approver approves a request for a token whose only remaining access comes from the approver: after the approver is deactivated, the token stops working, consistent with the deactivation rule.
- Two approvers act on the same request at nearly the same time: only the first decision is recorded; the second is refused and shows the decision already made.
- A rotation is due while the token is revoked or expired: no rotation takes place and no hook delivery is made.
- A rotation hook is removed while a delivery is being retried: remaining retries for that hook do not run.
- An app submits a connection request with a name longer than 60 characters: the request is refused.
- A user tries to create a token with more than 365 days of expiry or beyond the organization's maximum lifetime: the expiry is capped or refused, and the user is told the limit.
- A guest user (in the beta) tries to create a token or connect an app: the action is refused whatever the creation setting says.
- A bot (not a human) owns tokens: up to 10 active tokens per bot, and the same options as a person's tokens are available to the bot's owner.
- The unauthenticated connection endpoint is called at very high rates: requests beyond a reasonable rate are refused so approvers are not flooded with direct messages.
- A token is presented to an endpoint that does not declare any scope: the request is refused rather than allowed.
- A token secret that has been rotated out (past its 24-hour window) or revoked is presented in the webhook `api_key` parameter: it is refused like a wrong key.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: The system MUST let an authorized user create a token with a name of at most 60 characters, a set of scopes, an optional channel list, an expiry and optional automatic rotation settings.
- **FR-002**: The system MUST provide these scopes and nothing else in the beta: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`, each with the meaning given in the scope catalog in the PRD (§6).
- **FR-003**: A token MUST be able to perform an action only if the action's scope is in the token's scopes **and** the token's user is currently allowed to perform it. A token MUST NEVER allow its user to do something the user cannot do in the web app.
- **FR-004**: Every token MUST belong to exactly one user (a person or a bot), called the token's user. Requests made with a token MUST be attributed to the token's user in messages, edit history, audit records and read receipts.
- **FR-005**: A user MAY have at most 50 active tokens; a bot MAY have at most 10.
- **FR-006**: The system MUST display a token's secret exactly once: at creation, or at delivery to a connected app, or after rotation. Afterwards only the last four characters MUST be visible. A lost secret MUST be replaced by rotation or revocation; it MUST NOT be recoverable.
- **FR-007**: Token secrets MUST begin with `zt_` followed by 40 random base-62 characters, and MUST be accepted wherever an API key is accepted today (HTTP Basic authentication with the user's email, and the `api_key` parameter of incoming webhook URLs).
- **FR-008**: Expired, revoked and rotated-out secrets (after their grace window) MUST be refused with the same error a wrong API key gets today.
- **FR-009**: Each scope MUST be declared for every API operation. A token used on an operation that declares no scope MUST be refused.
- **FR-010**: The existing per-user API key and bot API keys MUST keep working unchanged, MUST continue to have every scope, and MUST be labelled "Full access key" in the user interface. Regenerating them MUST affect only the Full access key.

**Channel limits**

- **FR-011**: A token with a channel list MUST be able to read messages and message history, search, and receive real-time events only for those channels. Direct messages MUST never be returned to it.
- **FR-012**: A token with a channel list MUST be able to post messages only to those channels.
- **FR-013**: Channels added to a token's list MUST be channels the token's user can access at the time the token is created or changed.
- **FR-014**: Removing a channel from a token's list MUST take effect on the token's next request.
- **FR-015**: Real-time event registration for a channel-limited token MUST deliver only messages from its channels, and the token MUST be able to read its own channel list so existing client libraries can set this up automatically.

**Connection requests**

- **FR-016**: Any client MUST be able to start a connection request for an organization without signing in. The request MUST include an app name (at most 60 characters), scopes, an optional channel list, an optional expiry and an optional rotation hook URL. The response MUST include a request identifier, a secret used only by the app to poll, and a connect link.
- **FR-017**: A connection request MUST NOT produce a token until a signed-in user (the requester) or an approver approves it. Pending requests MUST expire 24 hours after creation.
- **FR-018**: A pending request MAY be updated by the app, using its poll secret, to change its scopes, channels, expiry or rotation hook. Only requests in the pending or needs-approval state MAY be updated.
- **FR-019**: The connection screen MUST show the app name, the requested scopes in plain language, the channels, the expiry and the rotation hook destination (if any). Any item the user cannot grant MUST be marked "Needs approval", and the button MUST read "Ask an administrator" instead of "Connect".
- **FR-020**: When every requested scope and channel is within what the signed-in user may do, the user MUST be able to approve the request themselves.
- **FR-021**: An approver MUST be any user in the approver group (by default administrators). An approver MUST be able to approve or decline any pending request in the organization that needs approval, from the Requests tab.
- **FR-022**: When a request is approved by someone other than the requester, the issued token's user MUST be the approver whose access supplies the scopes, and the requester MUST be recorded on the connection. The approver MUST be recorded as approver.
- **FR-023**: The app MUST receive its token through its polling endpoint. Polling MUST return "pending" until a decision, then the token exactly once, then "claimed". A declined or expired request MUST return a terminal status with no token. Requests that present a wrong poll secret MUST be refused.
- **FR-024**: When a connection request needs approval, every approver MUST receive a direct message from Notification Bot naming the requester and the app and linking to the request. The requester MUST receive a direct message when it is approved or declined.
- **FR-025**: An app that already has a connection MUST be able to request more scopes or channels. When approved, the existing token MUST gain them and keep its secret; the change MUST be recorded in the token's activity.
- **FR-026**: Connections MUST appear in the Connected apps list of both the requester and the token's user, and both MUST be able to rename, rotate or disconnect them.
- **FR-027**: The rotation hook destination of a connection request MUST be shown on the connection screen and in the Requests tab before a user approves it, because an app can name the destination where its secret will be sent. The user approving the request is the person making that decision and MUST be able to see it.

**Rotation**

- **FR-028**: A token or connection MAY be set to rotate automatically every 1 to 90 days. Anyone who can edit a token or connection MAY set its rotation settings and hook.
- **FR-029**: On each rotation the system MUST create a new secret and keep the previous one valid for 24 hours. The system MUST NOT keep more than one previous secret valid.
- **FR-030**: When a rotation hook is set, the system MUST deliver the new secret to it as a signed request. The payload MUST contain the token identifier, name, new secret, expiry and the time the previous secret stops working. The signature MUST be an HMAC-SHA256 of the payload under a per-token signing secret, sent in an `X-Zulip-Signature` header. The signing secret MUST be shown once when rotation is turned on.
- **FR-031**: Rotation hook URLs MUST use `https`.
- **FR-032**: A failed hook delivery MUST be retried five times with backoff over two hours. If every attempt fails, the token's user MUST receive a direct message from Notification Bot, and each failure MUST be recorded in the token's activity.
- **FR-033**: Hook deliveries MUST time out after 10 seconds, and redirects MUST be followed.
- **FR-034**: A user who can edit a hook MUST be able to send a test delivery. The test MUST show the status code and response body returned by the hook, and MUST NOT rotate or change the token's secret.
- **FR-035**: Hook deliveries and test deliveries MUST be made by the same process so their behavior is identical.

**Revocation and lifecycle**

- **FR-036**: The token's user, the requester of a connection, and organization administrators MUST be able to revoke any token they can see. Revocation MUST take effect immediately.
- **FR-037**: Disconnecting a connected app MUST revoke its token and remove the connection from every list.
- **FR-038**: Deactivating a user MUST revoke all scoped tokens belonging to that user immediately. Changing a user's password MUST revoke all scoped tokens belonging to that user.
- **FR-039**: Tokens and connections MUST have an expiry. A user choosing an expiry MUST be offered 7, 30, 90 and 365 days or a specific date. Expired tokens MUST stop working at their expiry time.
- **FR-040**: Organization administrators MUST be able to set a maximum token lifetime of none (default), 30, 90, 180 or 365 days. When set, no token or connection may expire later than that maximum from its creation.
- **FR-041**: The system MUST send an expiry reminder by email 7 days and 1 day before a token expires, to its user and its requester.
- **FR-042**: Revoked and expired tokens, and disconnected connections, MUST be deleted from the lists: a disconnected connection immediately, and any other token 30 days after it is revoked or expires. Their activity MUST be deleted with them.

**Visibility and activity**

- **FR-043**: Each token and connection MUST have an Activity tab showing who created, approved, rotated, changed and revoked it, the hook deliveries and failures, and a sampled list of the endpoints it called with IP addresses.
- **FR-044**: Endpoint activity MUST be sampled to one record per endpoint per token per hour and kept for 90 days.
- **FR-045**: Administrators MUST see every token and connection in the organization, its owner, requester, approver, scopes, channels, expiry and activity, on the organization's API tokens page and on each user's profile.
- **FR-046**: Token lifecycle events MUST be kept separate from the organization's audit log. Actions taken using a token (for example deactivating a user or changing a setting) MUST be recorded in the audit log exactly as today, attributed to the token's user.

**Permissions and settings**

- **FR-047**: Creating tokens MUST be governed by a group setting `can_create_api_tokens_group`, default Members, changeable by administrators.
- **FR-048**: Approving connection requests MUST be governed by a group setting `can_approve_app_connections_group`, default Administrators, changeable by owners.
- **FR-049**: Organization maximum token lifetime MUST be a setting, default none, changeable by administrators.
- **FR-050**: A server operator MUST be able to disable the feature with a server setting `API_TOKENS_ENABLED` (default enabled). When disabled, no token or connection may be created and existing tokens MUST be refused.
- **FR-051**: Guests MUST NOT be able to create tokens or connect apps in the beta, regardless of `can_create_api_tokens_group`.
- **FR-052**: A user who can manage a token (its user, its requester, or an administrator) MUST be able to rename it, change its channels and expiry, rotate it and disconnect it, subject to the rules above.

**Notifications**

- **FR-053**: When a token is created or a connection is approved, the token's user MUST receive an email receipt with the name, scopes, channels, expiry and a ready-to-paste zuliprc for the connection. The receipt MUST NOT be sent for the Full access key.
- **FR-054**: The system MUST send Notification Bot direct messages for approval needed, approved, declined, and rotation failure, as described in FR-024 and FR-032.

**Web application**

- **FR-055**: The web application MUST provide: a personal "API tokens & apps" settings panel (Settings → Personal); a connection screen reachable from the connect link that works for signed-out users after sign-in; and an organization "API tokens & apps" settings page with a Requests tab for approvers.
- **FR-056**: Creating a token MUST show the secret once with **Copy** and **Download zuliprc** actions.

## Key Entities *(include if feature involves data)*

- **Token**: A credential with a name, scopes, optional channel list, expiry, optional rotation settings and an owner (the token's user). Its kind is personal, bot-owned, or connection (a connected app). It may record who requested it and who approved it. Its secret is never stored in a retrievable form.
- **Connection request**: A proposal from an app to receive a token. It has an app name, requested scopes, channels, expiry, optional rotation hook destination, a status (pending, needs approval, approved, declined, claimed, expired), the user who opened the connect link, the approver, and the resulting token. It may refer to an existing connection when it asks for more access.
- **Token activity event**: A record attached to a token saying what happened (created, requested, approved, claimed, scopes changed, rotated, hook delivered or failed, revoked, used), who did it, from which IP address, against which endpoint, and when.
- **Rotation hook**: The destination URL and per-token signing secret used to deliver new secrets to an external store.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token with an expiry and copy its secret in under 2 minutes, without leaving the settings panel.
- **SC-002**: In acceptance testing, 100% of requests made with a token for an action outside its scopes are refused, and 100% of requests for a channel outside its channel list (including all direct-message reads) are refused.
- **SC-003**: A user can connect an app that needs only access they already have in under 1 minute, by approving a single screen, and the app receives its token on its next poll.
- **SC-004**: When a connection needs administrator approval, the approver is notified and the requester sees the outcome without contacting anyone outside Zulip; the time from approval to the app receiving its token is under 1 minute in normal operation.
- **SC-005**: After a token is revoked or its user is deactivated, 100% of subsequent requests with it are refused.
- **SC-006**: Automatic rotations deliver the new secret to the configured destination in at least 99% of attempts across a month, counting successful retries; failures produce a notification to the token's user.
- **SC-007**: Administrators can find every live token and connection in the organization, with its owner and last activity, from a single page without contacting support.
- **SC-008**: Existing API keys, the mobile apps and existing integrations continue to work with no change in behavior: 100% of the existing API test suite continues to pass.
- **SC-009**: At launch, at least 50% of new integrations created in the first 90 days use a scoped token or connected app rather than the Full access key, as measured by share of API traffic.

## Assumptions

- **Beta scope**: Only the features in the PRD for beta are in scope. Public app directories, third-party OAuth providers, per-message or per-topic limits, and replacing session login are out of scope.
- **Rotation intervals** (PRD §14.1): Rotation is allowed every 1 to 90 days. Sub-day rotation (for the hourly policy at one design partner) is deferred beyond the beta.
- **Mobile apps** (PRD §14.2): The connection screen is always completed in the browser; the mobile apps hand off to the browser and do not host the approval screen in the beta.
- **Naming** (PRD §14.3): The user-facing term is "Connected apps". The full-access credential is called "Full access key".
- **Scope split** (PRD §14.4): `messages:send` covers both channel and direct messages in the beta; no separate scope is added.
- **Who may approve**: Approver defaults to administrators, as in the PRD. Owners can change the approver group.
- **Requester's own access**: Scopes or channels that a user can grant themselves are approved without administrator involvement; the decision is made per request, not per app.
- **Approver as token user**: When an administrator approves on behalf of a requester, the token acts as the approver. Messages sent through it therefore appear as sent by the approver, and the token stops working if the approver is deactivated. This follows the PRD and is shown to approvers on the Requests tab (FR-021, FR-022).
- **Password change**: Only scoped tokens are revoked by a password change. The Full access key is unaffected, matching today's behavior.
- **Guests**: Guests can use tokens that others created for them (for example, a contractor), but cannot create tokens or connect apps in the beta.
- **Email and notifications**: Notifications follow the PRD (§11). Email is sent per the user's existing email settings; direct messages come from Notification Bot.
- **Rate limits**: The unauthenticated connection-request endpoint is rate-limited per organization to protect approvers from flooding; the exact limits are set in planning.
- **Rotation destinations**: Rotation hooks may point at addresses on private networks, as the PRD requires for internal secret stores. Because this allows requests to internal addresses, the destination is shown to approvers (FR-027) and the planning phase must review it as a security-sensitive decision.
- **Deleted data**: Deleting expired and revoked tokens after 30 days (FR-042) means Activity history for them is not retained beyond that window.
- **Existing behavior**: Existing API keys are not migrated and need no changes; no data migration is needed for existing users.
- **Dependencies**: The Python and JavaScript client libraries (python-zulip-api 0.10 and zulip-js 0.6) must read the new token-information endpoint to set up channel-limited event queues automatically; until they do, channel-limited tokens still work but clients must set the narrow themselves.
- **Timeline**: Beta target 2027-03-15; GA target 2027-05-24, as in the PRD. Timing is informational and does not appear in the acceptance criteria.
