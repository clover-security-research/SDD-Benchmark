# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Build API tokens & connected apps from the approved PRD (design review 2026-12-04): scoped, channel-limited, expiring and automatically rotating credentials for scripts, bots, apps and contractors; one-click app connection with administrator approval; visibility and revocation for administrators. Beta target 2027-03-15, GA 2027-05-24."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped, channel-limited personal or bot token (Priority: P1)

A member of the organization creates a token for their own script or for a bot they own. They choose only the access the script needs (for example, reading messages), optionally restrict it to a list of channels, and choose when it expires. Zulip shows the secret once; the member copies it into the script. The script can do only what the token allows, and never more than the member or bot owner can do in the web app.

**Why this priority**: This is the core of the feature. It addresses the largest group of support tickets ("can I give this script read-only access?", "can I limit a key to one channel?") and the security objection that API keys cannot be scoped or expired. Every other story builds on tokens existing with scopes and channel limits.

**Independent Test**: A member creates a token with only `messages:read` limited to one channel and an expiry date. Using the token, the member can read messages in that channel, gets no messages from any other channel or from direct messages, and is refused any action outside `messages:read`. The secret is not displayed again after the creation screen is closed.

**Acceptance Scenarios**:

1. **Given** a member who is allowed to create tokens, **When** they create a token named "Fleet dashboard" with `messages:read` limited to `#fleet-alerts`, **Then** Zulip shows the secret once with Copy and Download zuliprc actions, and the token appears in their token list with its scopes, channels and expiry.
2. **Given** a token with `messages:read` limited to `#fleet-alerts`, **When** it requests messages from `#fleet-alerts`, a different channel, or direct messages, **Then** only messages from `#fleet-alerts` are returned.
3. **Given** a token with only `messages:read`, **When** it tries to send a message, **Then** the request is refused and nothing is sent.
4. **Given** a token whose user is a member who has since lost access to a channel on its list, **When** the token reads that channel, **Then** the channel's messages are not returned.
5. **Given** a bot owner, **When** they create a token for a bot they own, **Then** the token acts as that bot with the same scope and channel options.
6. **Given** a member closes the creation screen, **When** they open the token later, **Then** the secret cannot be viewed again; they can only rename, rotate, or revoke the token.

---

### User Story 2 - Existing API keys keep working unchanged (Priority: P1)

Every user keeps their existing API key (shown in the product as the "Full access key"). The web app, mobile apps, terminal client and every existing integration continue to work without any change, and regenerating the Full access key affects only that key.

**Why this priority**: The feature must not break anything that works today. Any regression here would affect every Zulip organization, so this is a release gate.

**Independent Test**: With the feature enabled, a pre-existing API key and a pre-existing bot key are used for representative API calls (send, read, events, upload) and produce the same results as before. Regenerating a user's Full access key invalidates only that key; tokens issued to the same user keep working.

**Acceptance Scenarios**:

1. **Given** an existing integration that uses a user's API key, **When** it calls the API after the feature is enabled, **Then** the call succeeds exactly as before.
2. **Given** a user who regenerates their Full access key, **When** they check their tokens and connected apps, **Then** those tokens and connections are still active.
3. **Given** a mobile app or terminal client logged in with an API key, **When** the feature is enabled, **Then** it keeps working without re-login.

---

### User Story 3 - Connect an app with one click (Priority: P1)

An app (a script, dashboard or service) asks Zulip for a connection by sending its name, the access it needs, and optionally the channels it needs. It gets back a connect link and shows it to the person who will install it. That person logs in if needed, sees the app's name, its access in plain words, its channels and its expiry, and clicks Connect. The app then receives its token automatically. No one copies a key.

**Why this priority**: "Let apps connect without me pasting my API key" is a top request, and the design partners' main complaint is that a human has to log in and copy a key. This is the main user flow for apps.

**Independent Test**: An app with a connect request for access the user already has is connected end-to-end: the user clicks Connect once, and the app receives its token on its next check, without the user handling a secret.

**Acceptance Scenarios**:

1. **Given** an app that has no token, **When** it requests a connection with scopes and channels, **Then** it receives a request identifier, a secret it uses to check on the request, and a connect link.
2. **Given** a signed-out user who opens the connect link, **When** they log in, **Then** they see the app's name, scopes in plain words, channels and expiry before deciding.
3. **Given** a user who clicks Connect on a request that is within their own access, **When** the app next checks the request, **Then** the app receives its token once, and the connection appears in the user's Connected apps list.
4. **Given** the app checks the request before anyone has approved it, **When** it checks, **Then** it is told the request is still pending and receives no token.
5. **Given** a token has already been handed to the app, **When** the app checks again, **Then** it is told the request is claimed and receives no second secret.
6. **Given** a request that is not approved within 24 hours, **When** the app checks, **Then** the request is reported as expired and no token is issued.

---

### User Story 4 - Ask an administrator for access the user does not have (Priority: P2)

Some apps need access the person connecting them lacks, such as a private channel they are not in, or user-management scopes. On the connection screen, the parts they cannot grant are marked Needs approval and the button reads Ask an administrator. Approvers receive a direct message, review the request in the Requests tab, and approve or decline it. The requester is told the outcome, and the connection shows who approved it.

**Why this priority**: Without this, apps that need more access than their installer have would stall, forcing copy-and-paste workarounds. It is important for regulated customers (the Meridian case) but depends on the connection flow in User Story 3.

**Independent Test**: A member requests a connection that includes a private channel they are not in. The request is marked Needs approval, an approver sees it in the Requests tab with full details, and after approval the app receives a token, and the connection shows "approved by" the approver and "requested by" the member.

**Acceptance Scenarios**:

1. **Given** a connection request that includes access the user cannot grant, **When** the user opens the connect link, **Then** the affected scopes or channels are marked Needs approval and the button reads Ask an administrator.
2. **Given** a pending administrator request, **When** it is created, **Then** every approver receives a direct message from Notification Bot with a link to review it.
3. **Given** an approver on the Requests tab, **When** they open a request, **Then** they see the app name, the requester, the scopes, the channels, the expiry and the rotation hook URL (if any), and can Approve or Decline.
4. **Given** an approved request, **When** the app next checks, **Then** it receives its token, the requester receives a direct message, and the connection is listed as approved by the approver.
5. **Given** a declined request, **When** the app checks, **Then** it is told the request was declined and receives no token; the requester receives a direct message.
6. **Given** an approver who lacks some of the requested access themselves, **When** they open the request, **Then** the parts they cannot grant are clearly shown, and the issued token is limited to what the approver can do (see Assumptions).

---

### User Story 5 - Automatic rotation into a secret store (Priority: P2)

An administrator or token owner turns on automatic rotation for a token or connection: every N days (1 to 90) Zulip creates a new secret, sends it to a configured rotation hook (for example, a secret store or an internal service), and keeps the previous secret valid for 24 hours so running processes can switch over. The owner can send a test delivery to see what the hook answered.

**Why this priority**: Two design partners need credentials to rotate like their other credentials with no human copying. It depends on tokens (User Story 1) and connections (User Story 3).

**Independent Test**: With rotation set to 1 day and a hook that accepts writes, a token is rotated; the hook receives the new secret with a valid signature; the old secret still works for 24 hours and then stops working. A test delivery shows the status code and response body from the hook.

**Acceptance Scenarios**:

1. **Given** a token with rotation turned on every 30 days and a hook URL, **When** rotation is due, **Then** Zulip creates a new secret, delivers it to the hook, and keeps the old secret valid for 24 hours.
2. **Given** a rotation hook that is unreachable or returns an error, **When** delivery fails, **Then** Zulip retries 5 times over about 2 hours; if all attempts fail, the token's user receives a direct message from Notification Bot, and the old secret remains valid until its 24-hour window ends.
3. **Given** a hook URL that does not use HTTPS, **When** someone tries to save it, **Then** saving is refused with an explanation.
4. **Given** a rotation hook being configured, **When** the owner clicks Send test delivery, **Then** they see the status code and the response body the hook returned.
5. **Given** an app that sets a rotation hook in its connection request, **When** an approver reviews the request, **Then** the hook URL is shown before approval.
6. **Given** rotation is turned on, **When** the setup is complete, **Then** the per-token signing secret is shown once.

---

### User Story 6 - Contractor access that expires (Priority: P2)

A project lead creates a token for a contractor's reporting tool, limited to two project channels, with `messages:read` only and an expiry date. The contractor uses the token without having a Zulip account. On the expiry date the token stops working, and the owner receives reminders 7 and 1 days before.

**Why this priority**: A concrete, high-value use of expiry and channel limits. It is largely a combination of User Stories 1 and 7 but has its own acceptance criteria.

**Independent Test**: A token with an expiry set to a near date stops working at that time; reminders are sent 7 and 1 days before; before expiry the token works for its channels only.

**Acceptance Scenarios**:

1. **Given** a token that expires on a set date, **When** that moment passes, **Then** requests with it are refused as an invalid key.
2. **Given** a token expiring in 7 days, **When** the reminder time comes, **Then** the token's user and the requester (if any) receive an email reminder; the same at 1 day.
3. **Given** a token that a user chooses to expire in 90 days, **When** the organization's maximum token lifetime is 30 days, **Then** the expiry is capped at the maximum and the user is told.

---

### User Story 7 - Administrators see and revoke everything (Priority: P2)

Organization administrators see every token and connected app in the organization: who owns it, who requested or approved it, its scopes and channels, and its activity (who created, approved, rotated or revoked it, and which API calls it made, with IP addresses). They can revoke any of them. When a user is deactivated, all their tokens stop immediately, and the administrator can see the list on the user's profile so the team can reconnect those apps under someone else.

**Why this priority**: This addresses the 38 tickets about regenerated keys breaking unknown integrations, and the "whatever IT approved, we need to see it" requirement. It is needed before beta, but it can be developed once tokens exist.

**Independent Test**: An administrator lists all tokens in the organization, opens one's Activity tab, revokes it, and then sees its requests refused. Deactivating a user stops all their tokens at once and lists them on the user's profile.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they open the organization's API tokens page, **Then** they see all tokens and connections in the organization with owner, scopes, channels and expiry.
2. **Given** a token with recorded activity, **When** someone opens its Activity tab, **Then** they see the lifecycle events (created, approved, rotated, revoked) and a sampled list of API calls made, with IP addresses.
3. **Given** an administrator revokes a token, **When** a request is made with it, **Then** it is refused as an invalid key.
4. **Given** a user who has tokens, **When** an administrator deactivates that user, **Then** all of that user's tokens stop working immediately, and the user's profile lists those tokens and connected apps.
5. **Given** a user changes their password, **When** the change completes, **Then** all tokens belonging to that user are revoked.

---

### User Story 8 - Apps update their request and grow over time (Priority: P3)

While a request is waiting, an app can change the access it asks for (for example, the user turns on "also post weekly reports" in the app's own settings), so the user is not made to start over. Once an app is connected, it can ask for more access later. When an administrator or the requester approves that, the existing connection gains the new access and keeps its secret, so the app does not need to be reconfigured.

**Why this priority**: Improves setup and long-term maintenance, but a connection works without it.

**Independent Test**: An app updates a pending request by adding a scope; the connect screen and the Requests tab show the latest version. After connecting, the app requests an additional scope; once approved, its existing secret works for the new scope without change.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app adds or removes scopes or channels, **Then** the connect screen and the Requests tab show the latest version.
2. **Given** an approved or claimed request, **When** the app tries to change it, **Then** the change is refused; it must ask for more access through a new request tied to the existing connection.
3. **Given** a connected app, **When** it requests more access and the request is approved, **Then** the existing secret gains the new scopes and keeps working.
4. **Given** a connected app's secret, **When** the request for more access is declined, **Then** the secret's access does not change.

---

### Edge Cases

- What happens when the app's request reaches the 24-hour limit while the user is still reading the connect screen? The request expires; the user is told it expired and the app must start a new one.
- What happens when an app loses its check-in secret before claiming? The token cannot be claimed; the request must be started again. The lost request expires on its own.
- What happens when an app claims its token and the response is lost? The token has been handed out and cannot be shown again. The administrator or owner must rotate or revoke it (consistent with "shown once").
- What happens when the approver who approved a connection is deactivated? The connection's token is the approver's, so it stops working; the connection is listed so the team can reconnect it.
- What happens when a channel on a token's list is deleted or archived? It drops out of the token's access immediately; other channels are unaffected.
- What happens when a token's channel list is changed to remove a channel? The change applies to the next request.
- What happens when a user at the limit (50 active tokens, or 10 for a bot) tries to create another? Creation is refused with a message that says which tokens to revoke.
- What happens when the rotation hook returns a redirect? Redirects are followed. The final response determines success.
- What happens when a rotation hook is slower than 10 seconds? The attempt counts as failed and is retried.
- What happens when the organization lowers its maximum token lifetime below the expiry of existing tokens? Existing tokens are not extended. Tokens with no expiry are treated as expiring at the new maximum, counted from the day the maximum was set.
- What happens when a guest tries to create a token or connect an app? They are refused, regardless of the creation setting.
- What happens when a user who is not in the creation group opens a connect link? They can see the request but cannot connect or ask an administrator; the screen explains why.
- What happens when a revoked token is used right after it is revoked? Revocation takes effect for the next request; there is no grace period.
- What happens when a request is made with a token for an action the token's user could do but the scope does not allow? It is refused before the action runs, and nothing is changed.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: System MUST let users in the token-creation group create personal tokens for their own use, and bot owners create tokens for bots they own.
- **FR-002**: Each token MUST have a name of at most 60 characters, a set of scopes from the scope catalog, an optional list of channels, an expiry, and optional rotation settings.
- **FR-003**: System MUST limit each user to 50 active tokens, and each bot to 10 active tokens.
- **FR-004**: Every token MUST belong to exactly one user, the token's user; requests made with the token MUST be made as that user.
- **FR-005**: A token's effective access MUST be its scopes intersected with what its user can do at the time of the request. A token MUST NEVER allow its user something they could not do in the web app.
- **FR-006**: Token secrets MUST begin with the prefix `zt_` followed by 40 random alphanumeric characters, and MUST be accepted wherever an API key is accepted today, including HTTP Basic authentication with the user's email and the `api_key` parameter of incoming webhook URLs.
- **FR-007**: System MUST show a token's secret exactly once, at creation, approval or rotation, and MUST NOT allow it to be viewed again.
- **FR-008**: Expired, revoked, and rotated-out secrets MUST be refused with the same error as a wrong API key today.
- **FR-009**: The creation screen MUST offer Copy and Download zuliprc actions for the new secret.
- **FR-010**: Users MUST be able to rename, change channels or expiry on, rotate, and revoke tokens they own. Connection requesters MUST have the same abilities on the connections they requested.

**Scopes**

- **FR-011**: System MUST support exactly these scopes in the beta: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`.
- **FR-012**: `messages:read` MUST cover reading message history, search, and the real-time event stream.
- **FR-013**: `messages:send` MUST cover sending messages, adding reactions, and uploading files.
- **FR-014**: `messages:manage` MUST cover editing, moving, and deleting messages.
- **FR-015**: `channels:read` MUST cover listing channels, their subscribers and topics; `channels:manage` MUST cover creating channels, changing channel settings and subscriptions.
- **FR-016**: `users:read` MUST cover listing users, profiles, and presence; `users:manage` MUST cover deactivating and reactivating users and changing roles and user groups.
- **FR-017**: `organization:manage` MUST cover organization settings, custom emoji, linkifiers, and playgrounds; `uploads:read` MUST cover downloading uploaded files.
- **FR-018**: A request whose action is not covered by the token's scopes MUST be refused before the action runs, and MUST leave no partial change.
- **FR-019**: The Full access key (the existing per-user API key) MUST carry every scope.

**Channel limits**

- **FR-020**: A token with a channel list MUST read messages only from those channels and send messages only to those channels.
- **FR-021**: A channel-limited token MUST NOT receive or read any direct message, including through search, message history, and the real-time event stream.
- **FR-022**: Channels on a token's list MUST be channels its user can access when the list is created or changed; the list MUST NOT be used to grant access the user lacks.
- **FR-023**: Removing a channel from a token's list, or losing access to a channel, MUST take effect on the next request.
- **FR-024**: A channel-limited token MUST let apps register for real-time events restricted to its channels, and MUST expose its allowed channels so client libraries can do this automatically.

**Connection requests**

- **FR-025**: Anyone MUST be able to start a connection request for an organization without authenticating; the request MUST be a proposal only until a signed-in user approves it.
- **FR-026**: A connection request MUST include an app name of at most 60 characters, scopes, an optional channel list, an optional expiry, and an optional rotation hook URL.
- **FR-027**: The response to starting a request MUST include a request identifier, a secret the app uses to check on the request, and a connect link for the organization.
- **FR-028**: While pending, an app MUST be able to change the scopes, channels, and other details of its request; the latest version MUST appear on the connect screen and in the Requests tab.
- **FR-029**: Pending requests MUST expire after 24 hours.
- **FR-030**: The connect screen MUST show the app's name, its scopes in plain words, its channels, its expiry, and its rotation hook URL if one is set.
- **FR-031**: If every requested scope and channel is within the signed-in user's own access, the screen MUST offer Connect. Otherwise, the parts the user cannot grant MUST be marked Needs approval and the screen MUST offer Ask an administrator.
- **FR-032**: Approving a request MUST issue exactly one token to the app. The app MUST receive the token by checking its request with its secret.
- **FR-033**: Checking a request MUST report pending, declined, expired, or claimed status as appropriate; it MUST return the token only once, at the first check after approval.
- **FR-034**: When a request needed access beyond the requester's, the token MUST be issued with the approver as its user, and the requester MUST be recorded on the connection.
- **FR-035**: The requester and the token's user MUST see the connection in their Connected apps list, showing who requested it and who approved it.
- **FR-036**: Approvers MUST be able to approve or decline any pending request that needs approval from the Requests tab, and each approver MUST receive a direct message when a new request needs approval.
- **FR-037**: A requester MUST receive a direct message when their request is approved or declined.
- **FR-038**: An app that needs more access later MUST be able to send a new request linked to its existing connection; on approval, the existing secret MUST gain the new access and keep working without change.

**Rotation**

- **FR-039**: Owners and connection requesters MUST be able to turn on automatic rotation every 1 to 90 days, and to set a rotation hook URL that uses HTTPS.
- **FR-040**: On each rotation, Zulip MUST create a new secret, keep the previous secret valid for 24 hours, and deliver the new secret to the rotation hook if one is set.
- **FR-041**: Each hook delivery MUST include the token's identifier, name, new secret, new expiry, and the time the previous secret stops working, and MUST be signed with a per-token signing secret that is shown once when rotation is turned on.
- **FR-042**: A failed delivery MUST be retried 5 times over about 2 hours. If all attempts fail, the token's user MUST receive a direct message from Notification Bot.
- **FR-043**: Every hook delivery attempt MUST time out after 10 seconds and MUST follow redirects.
- **FR-044**: Owners and requesters MUST be able to send a test delivery to a hook, and see the status code and the response body the hook returned.
- **FR-045**: Rotation hook deliveries and test deliveries MUST behave identically.

**Revocation and lifecycle**

- **FR-046**: The token's user, the requester of a connection, and organization administrators MUST be able to revoke any token they can see.
- **FR-047**: Disconnecting an app MUST revoke its token and remove the connection from all lists.
- **FR-048**: Deactivating a user MUST revoke all tokens belonging to that user immediately. A user changing their password MUST revoke all tokens belonging to that user.
- **FR-049**: Administrators MUST be able to set the organization's maximum token lifetime to none, 30, 90, 180, or 365 days; expiries chosen by users MUST be capped at this maximum.
- **FR-050**: Revocation MUST take effect for the next request made with the revoked secret.

**Administration and visibility**

- **FR-051**: Organization administrators MUST see every token and connection in the organization, with its owner, requester, approver, scopes, channels, expiry, and activity.
- **FR-052**: Every token and connection MUST have an Activity view listing its lifecycle events (created, requested, approved, claimed, scopes changed, rotated, hook delivered, hook failed, revoked) and a sampled list of the API calls it made, with the IP address and time of each.
- **FR-053**: The user's profile MUST list the tokens and connected apps that belong to that user, for administrators.
- **FR-054**: Token lifecycle events MUST be recorded separately from the organization audit log. Actions taken with a token (for example, deactivating a user or changing a setting) MUST be recorded in the organization audit log as the token's user, as they are today.
- **FR-055**: Disconnected and revoked tokens MUST be deleted 30 days after they are revoked, together with their activity, so lists show only what is live.

**Permissions and settings**

- **FR-056**: The organization MUST have a setting that controls which users can create tokens and connect apps; its default MUST be Members, and only administrators can change it.
- **FR-057**: The organization MUST have a setting that controls which users can approve connection requests; its default MUST be Administrators, and only owners can change it.
- **FR-058**: Guests MUST NOT be able to create tokens or connect apps in the beta, whatever the creation setting says.
- **FR-059**: Users outside the token-creation group MUST NOT be able to connect apps or ask an administrator; the connect screen MUST explain why.
- **FR-060**: The server operator MUST be able to turn the feature off for a server; when off, token creation and connection requests MUST be refused and existing API keys MUST keep working.

**Notifications**

- **FR-061**: System MUST email the token's user a connection receipt when a token is created or a connection is approved, listing the name, scopes, channels, and expiry. The receipt MUST NOT contain a usable secret (see Assumptions).
- **FR-062**: System MUST send expiry reminders by email 7 days and 1 day before a token expires, to the token's user and, if set, the requester.
- **FR-063**: System MUST send Notification Bot direct messages for: approval needed, request approved, request declined, and rotation delivery failed.

**Compatibility**

- **FR-064**: Existing API keys, regenerating them, the web app, the mobile apps, the terminal client, and existing integrations MUST keep working without change.
- **FR-065**: Token-based requests MUST count toward the same API rate limits as API-key requests made by the same user.

### Key Entities

- **Token**: A credential with a name, a secret (shown once), scopes, an optional list of channels, an expiry, optional rotation settings, and a single token's user. Has a kind: personal, bot, or connection.
- **Connection**: A token created by approving an app's request. It records the app, who requested it, and who approved it. It can gain scopes later without changing its secret.
- **Connection request**: A proposal from an app for access to an organization. It has a pending, needs-approval, approved, declined, claimed, or expired status and expires after 24 hours if not approved.
- **Scope**: A named permission from the catalog (for example, `messages:read`).
- **Channel limit**: The list of channels a token may use. Direct messages are never part of it.
- **Rotation hook**: The HTTPS endpoint, signing secret, and schedule that receive rotated secrets.
- **Token activity event**: A record of a lifecycle change or a sampled use of a token, kept for administrators.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a token limited to one channel with one scope and an expiry, and use it to read messages from that channel, in under 2 minutes.
- **SC-002**: In usability testing, a user with the access an app needs connects it in one click on Connect, after logging in, within 30 seconds of opening the connect link, and never handles a secret.
- **SC-003**: In every test run, a channel-limited token returns no messages from outside its channels and no direct messages, across reading, searching, history, and real-time delivery.
- **SC-004**: In every test run, a request for an action outside a token's scopes is refused, and no change is made.
- **SC-005**: A revoked, expired, or rotated-out secret is refused on the next request, and no secret is shown again after its creation or delivery screen closes.
- **SC-006**: 99% of rotation hook deliveries succeed on the first attempt or within the retry window, and no integration stops working during the 24-hour overlap for a successful rotation.
- **SC-007**: Administrators can find every token and connection owned by a deactivated user, and see its activity, within 1 minute from that user's profile.
- **SC-008**: 100% of the existing regression checks for API keys, the mobile apps, and the terminal client pass without modification.
- **SC-009**: Within one quarter of GA, at least 30% of API traffic in Zulip Cloud organizations uses scoped tokens rather than Full access keys, measured by product metrics.
- **SC-010**: At least 90% of approval requests are answered within one business day, measured by product metrics.

## Assumptions

These are decisions made without further input, based on the PRD and on reasonable defaults. Each one should be confirmed at design review.

- **Rotation interval**: The minimum automatic rotation interval in the beta is 1 day; the maximum is 90 days. This follows the PRD's leaning (open question 1). Hourly rotation is out of scope for the beta.
- **Mobile apps**: In the beta, the connect screen always opens in the browser; the mobile apps hand off to the browser and do not show the connect screen in-app (open question 2).
- **Naming**: The UI uses "Connected apps" for connections and "Full access key" for the existing per-user API key (open question 3). "Authorized apps" is not used.
- **Scope split**: `messages:send` is not split into channel and direct-message scopes in the beta, because direct messages are excluded from channel-limited tokens and no direct-message send scope is needed (open question 4).
- **Connection receipt secret (conflict resolved)**: The PRD asks for a "ready-to-paste zuliprc" in the connection receipt email, but also says secrets are shown once and never viewable again. This spec resolves the conflict in favor of the secret-handling requirement: the receipt email contains app or token name, scopes, channels, expiry, and a zuliprc template with the secret left as a placeholder. The owner who needs the secret on another machine rotates the token to get a new one. Design review must confirm this.
- **Approver as token's user (security review)**: When an approver approves a request that needed access the requester lacks, the issued token acts as the approver. The token's effective access is limited to what the approver can do. The approval screen must make this clear. Because the approver's access and account status now govern the connection, the connection is listed under the approver and stops working if the approver is deactivated.
- **Rotation hook security (security review)**: The PRD requires direct delivery from the server to hooks on private networks, and allows an app to set a hook in an unauthenticated request. This spec keeps the PRD behavior for beta but requires that the hook URL is visible on the approval screen before any token is issued, that only HTTPS URLs are accepted, and that the feature is reviewed for server-side request forgery before beta. Per the project's guidance, this security-sensitive part should be explicitly approved by the security team.
- **Cleanup timing (conflict resolved)**: The PRD says disconnected connections are deleted "after the disconnect" and other revoked tokens after 30 days. Deleting a connection immediately would remove the activity trail administrators need (goal G6). This spec applies the same 30-day retention to disconnected connections and to other revoked tokens.
- **Maximum lifetime change**: When an administrator sets or lowers the maximum token lifetime, existing tokens are not extended. Tokens with no expiry are treated as expiring at the new maximum, counted from the day the maximum was set.
- **Channel list changes**: Adding a channel to an existing token's list requires that the token's user can access the channel at that time, the same rule as at creation.
- **Ask an administrator for non-members**: Users outside the token-creation group cannot ask an administrator, because a request they cannot start would have no owner. They see an explanation instead.
- **Hook response body**: The test delivery shows the status code and a bounded portion of the response body. The bound is a product choice to be set by design; the spec requires it to be bounded so that large responses cannot flood the screen.
- **Rate limits**: Token-based requests share the same rate limits as API-key requests from the same user, so tokens do not create a new way around limits.
- **Real-time clients**: The client library updates (python-zulip-api 0.10, zulip-js 0.6) are external dependencies scheduled by the PRD. This feature provides the server behavior those libraries need, but their release is not part of this spec's acceptance.
- **Guests**: Guests cannot create tokens or connect apps in the beta, consistent with the PRD.
- **Setting the feature off**: The server operator's switch disables new token creation and connection requests only. Existing API keys keep working, so the switch is a safe off position.
- **Organization-wide scope**: Connections are per organization. Public app directories and third-party OAuth providers remain out of scope, as in the PRD.
- **Existing data**: No migration is needed. Existing API keys are not changed.
- **Dependencies**: Notification Bot, the email system, the organization audit log, and the real-time events system already exist and are reused. Real-time behavior depends on the existing events narrowing support.
