# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD — API Tokens & Connected Apps' (approved for build at design review 2026-12-04; beta 2027-03-15, GA 2027-05-24): scoped, channel-limited, expiring and automatically rotating API tokens; one-click app connections with administrator approval; administrator visibility and revocation; the existing per-user API key keeps working unchanged as the 'Full access key'."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped, expiring personal token (Priority: P1)

A member wants a script to read messages without handing it their all-powerful API key. From their personal settings they create a token, name it, choose only the scopes it needs, pick an expiry, and get the secret once, with options to copy it or download a ready-to-use configuration file. The script then uses the token exactly as it would use an API key, and can do only what the chosen scopes allow.

**Why this priority**: This is the core capability (goals G1, G4) and the single most requested change (612 votes, 184 support tickets). Every other story builds on tokens existing and being enforced.

**Independent Test**: Create a token with only `messages:read`, use it to fetch messages (succeeds) and to send a message (refused). Reload the settings page and confirm the secret is not shown again, only its last 4 characters.

**Acceptance Scenarios**:

1. **Given** a member in the token-creation group, **When** they create a token named "Report script" with scope `messages:read` and a 30-day expiry, **Then** the secret is displayed exactly once with **Copy** and **Download zuliprc** actions, and the token appears in their list with name, scopes, expiry and last 4 characters only.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused with a clear "missing scope" error and nothing is sent.
3. **Given** a token with `messages:send`, **When** its user loses permission to post in a channel, **Then** the token can no longer post there either (scopes never exceed the user's current permissions).
4. **Given** the organization's maximum token lifetime is 90 days, **When** a member picks a 365-day expiry, **Then** the choice is refused (or capped) and the member is told the organization maximum.
5. **Given** a token whose expiry date has passed, **When** it is used, **Then** the request is rejected as an invalid API key, identical to a wrong key today.
6. **Given** a member's existing Full access key, **When** tokens are introduced and used, **Then** the Full access key, mobile apps, terminal client and existing integrations continue to work unchanged.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A team lead gives a contractor's reporting tool, or a CI bot, a token limited to a few channels. The token reads and posts only in those channels, never sees direct messages, and works with live updates so dashboards show new messages as they arrive.

**Why this priority**: Channel limits (G2) are the primary ask of three of the four design partners and are what makes a leaked token low-impact ("the blast radius should be #builds").

**Independent Test**: Create a `messages:read` + `messages:send` token limited to `#builds`. Confirm that message history, search, single-message fetch, live event registration and initial state contain only `#builds` content and no direct messages, and that posting to any other channel or as a direct message is refused.

**Acceptance Scenarios**:

1. **Given** a token limited to `#proj-acme` and `#proj-acme-builds`, **When** it fetches message history, searches, or fetches a specific message by ID from another channel or a direct message, **Then** no content from outside the two channels is returned.
2. **Given** that token, **When** it registers for live events without specifying any filter, **Then** it receives only events for messages in the two channels, and its initial state contains no direct-message conversations, unread counts or content from other channels.
3. **Given** a token limited to `#builds`, **When** it posts to `#general` or sends a direct message, **Then** the request is refused.
4. **Given** a channel-limited token, **When** the creator removes a channel from its list, **Then** the very next request using the token no longer has access to that channel.
5. **Given** a member creating a token, **When** they try to add a private channel they cannot access, **Then** the channel cannot be selected and the API refuses it.
6. **Given** a channel-limited token, **When** it calls an endpoint whose results cannot be restricted to channels, **Then** the request is refused rather than returning unrestricted data.

---

### User Story 3 - Connect an app with one click (Priority: P2)

An app (dashboard, script, service) asks to connect. It obtains a connect link, the user opens it, signs in if needed, sees the app name, the scopes in plain words, the channels and expiry, and clicks **Connect**. The app, which has been polling, receives its token. Nobody copies keys around.

**Why this priority**: G3 and the 9th most voted request. Depends on Stories 1–2 for the token itself.

**Independent Test**: Start a connection request without authentication, open the connect link as a member, click **Connect**, and confirm the app's next poll receives a working token exactly once and subsequent polls report "claimed".

**Acceptance Scenarios**:

1. **Given** an app starts a connection request for an organization, **When** it polls before any approval, **Then** it receives a "pending" status.
2. **Given** a member opens the connect link and every requested scope and channel is within what they can do, **When** they click **Connect**, **Then** the app's next poll returns the token secret, and every later poll returns "claimed" with no secret.
3. **Given** a connection request, **When** the connect screen is shown, **Then** it makes clear that the app name is supplied by the app and not verified by Zulip.
4. **Given** a pending request, **When** 24 hours pass without approval, **Then** it expires and polls report "expired".
5. **Given** an app whose request is pending, **When** it updates the request to add a scope, **Then** the connect screen shows the latest version, and any approval given for an earlier version is not applied to the new one.
6. **Given** a connected app that needs more access later, **When** it sends a new request linked to its existing connection, authenticated with that connection's token, and the request is approved, **Then** the existing token gains the new scopes and keeps its secret.

---

### User Story 4 - Ask an administrator for access you don't have (Priority: P2)

A member wants to connect an app that needs access they don't have (a private channel they're not in, or `users:manage`). The connect screen marks those items **Needs approval** and offers **Ask an administrator**. Approvers get a direct message, review the request, and approve or decline. The requester is notified and the app receives its token on its next poll.

**Why this priority**: Without this, the request stalls (Meridian's core ask). Depends on Story 3.

**Independent Test**: As a member not subscribed to private `#clinical-incidents`, request a connection reading it; confirm approvers are notified, approve as an approver, and confirm the app receives a token that reads `#clinical-incidents` and that the connection shows "approved by <approver>".

**Acceptance Scenarios**:

1. **Given** a request containing scopes or channels the member can't grant, **When** they view the connect screen, **Then** those items are marked **Needs approval** and the button reads **Ask an administrator**.
2. **Given** the member asks an administrator, **When** the request is submitted, **Then** every member of the approver group receives a Notification Bot direct message with a link to review it.
3. **Given** an approver opens the **Requests** tab, **When** they approve, **Then** a token is issued with the approver as the token's user, the member is recorded as the requester, the member gets a Notification Bot message, and the app's next poll receives the token.
4. **Given** an approver declines, **When** the app polls, **Then** it receives "declined" and the requester is notified.
5. **Given** an approver is viewing a request, **When** the app modifies the request before the approver clicks **Approve**, **Then** the approval fails and the approver is shown the updated request.
6. **Given** a connection issued on an approver's access, **When** the requester views it in **Connected apps**, **Then** they can see and disconnect it, but cannot rotate it, change its channels or set its rotation hook.

---

### User Story 5 - Administrators see and revoke everything (Priority: P2)

An administrator sees every token and connected app in the organization, whose it is, who requested and approved it, its scopes, channels, expiry, last use and activity, and can revoke any of them. When a user leaves, their tokens stop working immediately, and the admin can see on the user's profile what they had.

**Why this priority**: G6; a precondition for security teams to allow rollouts (57 tickets) and to handle departures (38 tickets).

**Independent Test**: As an administrator, list all tokens across users, open one's Activity, revoke it, and confirm it stops working on the next request. Deactivate a user and confirm all their tokens are rejected immediately.

**Acceptance Scenarios**:

1. **Given** tokens owned by several users, **When** an administrator opens the organization's API tokens page, **Then** they see every token and connection with owner, requester, approver, scopes, channels, expiry and last-used time, but never a secret.
2. **Given** any token, **When** an administrator revokes it, **Then** the next request using it is rejected.
3. **Given** a user with tokens, **When** the user is deactivated or changes their password, **Then** all tokens belonging to that user are rejected on the very next request.
4. **Given** a deactivated user, **When** an administrator views their profile, **Then** they see the list of that user's tokens and connected apps.
5. **Given** a token, **When** anyone with access opens its Activity tab, **Then** they see who created, approved, rotated, changed and revoked it, and a sampled list of endpoints it called with IP addresses.

---

### User Story 6 - Automatic rotation delivered to a secret store (Priority: P3)

An SRE turns on automatic rotation every N days and points it at a rotation hook URL. On each rotation Zulip creates a new secret, delivers it, signed, to the hook, and keeps the old secret valid for 24 hours. **Send test delivery** confirms the hook is reachable.

**Why this priority**: G5; important to Brightwater and Oakridge but not required for the core value.

**Independent Test**: Enable 1-day rotation with a test hook; advance time; confirm a signed delivery arrives with the new secret, the old secret works for 24 hours then fails, and failed deliveries are retried and finally reported to the token's user.

**Acceptance Scenarios**:

1. **Given** rotation every 30 days with a hook, **When** a rotation is due, **Then** a new secret is created, delivered to the hook with a signature verifiable with the per-token signing secret, and the previous secret keeps working for 24 hours and is rejected afterwards.
2. **Given** a hook that keeps failing, **When** 5 retries over 2 hours all fail, **Then** the token's user receives a Notification Bot direct message.
3. **Given** a user editing rotation settings, **When** they enter a non-`https` hook URL, **Then** it is refused.
4. **Given** a hook URL, **When** the user clicks **Send test delivery**, **Then** a sample payload containing no real secret is sent and the result (success/failure and status code) is shown.
5. **Given** a hook URL that resolves to a private, loopback or link-local address the server operator has not allowed, **When** a delivery or test delivery is attempted, **Then** it is refused and reported as a failure.
6. **Given** rotation is turned on, **When** the signing secret is shown, **Then** it is shown once and cannot be viewed again.

---

### User Story 7 - Bot owners create tokens for their bots (Priority: P3)

A bot owner creates scoped, channel-limited tokens for bots they own, with the same options as personal tokens.

**Why this priority**: Extends the core to bots (Oakridge CI bot); smaller incremental value.

**Independent Test**: As a bot owner, create a `messages:send` token for their bot limited to `#builds`; confirm messages are sent as the bot and only to `#builds`. Confirm a non-owner cannot create tokens for that bot.

**Acceptance Scenarios**:

1. **Given** a bot owner, **When** they create a token for their bot, **Then** requests with it act as the bot.
2. **Given** a member who doesn't own a bot, **When** they try to create a token for it, **Then** they are refused.
3. **Given** a bot with 10 active tokens, **When** an 11th is created, **Then** it is refused.

---

### Edge Cases

- A token is used against a different organization's subdomain: rejected.
- A token tries to create, view, rotate or modify tokens, regenerate or fetch the Full access key, change the user's password or email, or manage the user's own account settings: refused; these require a signed-in session or the Full access key.
- A token is used on an endpoint that declares no scope: refused (default deny), including new endpoints added later.
- A token is used with an incoming webhook URL: requires `messages:send`, and the webhook's destination channel must be within the token's channel limit.
- A token with `uploads:read` and a channel limit tries to download a file shared only in a direct message or another channel: refused.
- A channel-limited token tries to edit, react to, or mark as read a message outside its channels: refused.
- A channel in a token's list is deleted/archived, or its user is unsubscribed from a private channel: access follows the user's current permissions; the token loses access.
- A user who is demoted (e.g., administrator to member): tokens keep their scopes but can only do what the user can now do.
- A user reaches 50 active tokens (bot: 10): creating another is refused with a clear message.
- An unauthenticated party floods connection requests: rate limited per organization and per source address.
- The connect link is opened by a guest: they cannot connect apps or ask for approval during the beta.
- Two approvers act on the same request at once: exactly one decision takes effect; the other sees it already decided.
- The app claims twice concurrently: the secret is returned at most once.
- A wrong poll secret is used: treated like an unknown request, rate limited, no information leaked.
- An app tries to attach a new request to an existing connection it doesn't hold the token for: refused.
- The approver whose access backs a connection is deactivated or loses the access: the token stops working (deactivation) or loses the corresponding access (permission change); the requester is shown the connection needs reconnecting.
- A rotation is due while the previous secret's 24-hour grace window is still open: the older secret is dropped; at most two secrets are valid at once.
- A rotation hook redirects to a different host: not followed; the delivery fails.
- Expiry is earlier than the next rotation: the token expires; rotation never extends a token past its expiry or the organization maximum.
- `API_TOKENS_ENABLED` is turned off: all tokens are rejected and token UI is hidden; Full access keys are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Users MUST be able to create named tokens (name ≤ 60 characters) with a set of scopes from the scope catalog, an optional channel list, an expiry (7, 30, 90 or 365 days, or a specific date) and optional rotation settings.
- **FR-002**: The system MUST limit active tokens to 50 per human user and 10 per bot.
- **FR-003**: Every token MUST belong to exactly one user (the token's user); requests made with it MUST act as that user, and all records of those actions (message sender, edit history, audit log acting user, read receipts) MUST show that user.
- **FR-004**: A token's effective permissions MUST be its scopes intersected with what the token's user can do at the time of each request.
- **FR-005**: Token secrets MUST be `zt_` followed by 40 random base62 characters, MUST be accepted wherever an API key is accepted today (HTTP Basic auth with the user's email, and the `api_key` parameter of incoming webhook URLs), and MUST only be valid on their own organization.
- **FR-006**: Secrets MUST be displayed exactly once (on creation, rotation, or claim by an app) and MUST NOT be stored or retrievable in a recoverable form; only the last 4 characters may be displayed afterwards. Secrets MUST NOT be included in emails, notifications, logs or Activity entries.
- **FR-007**: Expired, revoked and rotated-out tokens MUST be rejected with HTTP 401 and code `INVALID_API_KEY`, indistinguishable from a wrong key.
- **FR-008**: Users MUST be able to list, rename, change channels/expiry/rotation settings of, rotate and revoke their own tokens.
- **FR-009**: Token expiry MUST NOT exceed the organization's maximum token lifetime, when set; this applies at creation, on approval overrides, and on edits.
- **FR-010**: The existing per-user API key MUST continue to work unchanged with every scope, and MUST be labelled "Full access key" in the UI; its regeneration MUST affect only that key.

**Scopes and enforcement**

- **FR-011**: The system MUST support exactly these scopes in the beta: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`, with the meanings in the PRD scope catalog.
- **FR-012**: Every API endpoint and method MUST declare which scope it requires; requests made with a token to an endpoint or method that declares no scope MUST be refused (default deny), including endpoints authenticated outside the standard request routing (file downloads, incoming webhooks).
- **FR-013**: Token management, Full access key retrieval or regeneration, password, email and authentication-settings changes MUST NOT be possible with a token (only with a signed-in session or the Full access key), except reading the current token's own details.
- **FR-014**: A token MUST be able to read its own name, scopes, allowed channel IDs and expiry.

**Channel limits**

- **FR-015**: A channel-limited token MUST only read and send messages in its listed channels and MUST NOT see or send direct messages. This MUST be enforced by the server on every path that exposes message content or metadata — message history, single-message fetch, edit history, narrow matching, search, live event registration and events (regardless of any filter the client supplies), initial state (unreads, recent conversations, drafts, scheduled messages), reactions, edits, read flags, and file downloads.
- **FR-016**: Endpoints that cannot be restricted to a token's channels MUST refuse channel-limited tokens.
- **FR-017**: Channels in a token's list MUST be accessible to the token's user when the token is created or edited; access at request time MUST additionally follow the user's current permissions.
- **FR-018**: Changes to a token's channel list, scopes, expiry or revocation MUST take effect on the next request.

**Connection requests**

- **FR-019**: Anyone MUST be able to start a connection request for an organization without authentication, providing app name (≤ 60 characters), scopes, optional channels, optional expiry and optional rotation hook URL; the response MUST include a request ID, a poll secret and a connect link. Starting requests MUST be rate limited.
- **FR-020**: The app MUST be able to update its request (scopes, channels) while it is pending or awaiting approval, authenticated with its poll secret. Any update MUST invalidate any review in progress: an approval MUST apply only to the exact version the approving user saw.
- **FR-021**: Pending requests MUST expire after 24 hours.
- **FR-022**: A signed-in member MUST be able to approve a request with **Connect** only when every requested scope and channel is within their own permissions; otherwise they MUST be able to **Ask an administrator**.
- **FR-023**: When asked, every member of the approver group MUST receive a Notification Bot direct message linking to the request; approvers MUST be able to approve (with an optional earlier expiry) or decline from the **Requests** tab; the requester MUST be notified of the outcome.
- **FR-024**: On approval, a token MUST be issued. When the request needed access beyond the requester's, the token's user MUST be the approver and the requester MUST be recorded as such; the approver MUST be shown that the token will act with their own access before approving.
- **FR-025**: Claims MUST return "pending" until a decision, the token secret exactly once after approval, then "claimed"; "declined" or "expired" as applicable. Concurrent claims MUST NOT return the secret twice.
- **FR-026**: A request to extend an existing connection MUST be authenticated with that connection's current token; on approval the token MUST gain the new scopes/channels and keep its secret.
- **FR-027**: Both the requester and the token's user MUST see the connection in **Connected apps**, labelled with its approver when approved by someone else. The token's user and administrators MUST be able to rename, rotate, edit and disconnect it; a requester who is not the token's user MUST be able to view and disconnect it but MUST NOT be able to rotate it, change its scopes or channels, or set its rotation hook.
- **FR-028**: The connect screen MUST show the app name, scopes in plain language, channels and expiry, and MUST indicate that the app's name and identity are self-declared.
- **FR-029**: Guests MUST NOT be able to create tokens, connect apps or ask for approval in the beta, regardless of group settings.

**Rotation**

- **FR-030**: Users MUST be able to enable automatic rotation every N days (1–90), optionally with a rotation hook URL using `https`.
- **FR-031**: On rotation, the system MUST create a new secret and keep the previous one valid for 24 hours; at most two secrets may be valid at once. Rotation MUST NOT extend a token beyond its expiry.
- **FR-032**: When a hook is set, the system MUST POST the token ID, name, new secret, expiry and previous-secret validity end to it, signed with an HMAC-SHA256 signature header using a per-token signing secret that is shown once when rotation is enabled.
- **FR-033**: Failed deliveries MUST be retried 5 times with backoff over 2 hours; if all fail, the token's user MUST receive a Notification Bot direct message.
- **FR-034**: Rotation hook deliveries and test deliveries MUST apply the same destination protections as other outgoing requests from the server: deliveries to private, loopback, link-local or cloud-metadata addresses MUST be refused unless the server operator has explicitly allowed those destinations in server configuration. Redirects MUST only be followed to the same host over `https`, with the destination re-checked. Timeout is 10 seconds.
- **FR-035**: **Send test delivery** MUST be available wherever the hook can be edited, MUST send a sample payload with no real secret, and MUST show success/failure and the HTTP status code; it MUST NOT display the response body. Test deliveries MUST be rate limited.
- **FR-036**: A rotation hook URL supplied in a connection request MUST be shown on the connect and Requests screens before approval.

**Revocation and lifecycle**

- **FR-037**: The token's user, the requester of a connection, and organization administrators MUST be able to revoke any token they can see; revocation and **Disconnect** MUST take effect on the next request.
- **FR-038**: Deactivating a user or changing their password MUST revoke all tokens belonging to that user; deactivating a bot MUST revoke its tokens.
- **FR-039**: Administrators MUST be able to set the organization maximum token lifetime (none, 30, 90, 180 or 365 days; default none).
- **FR-040**: Revoked and disconnected tokens MUST disappear from token lists, while their lifecycle history MUST remain visible to administrators for at least 90 days after revocation.

**Visibility, notifications and settings**

- **FR-041**: Administrators MUST be able to see every token and connection in the organization (owner, requester, approver, scopes, channels, expiry, last used) and revoke any of them; a user's tokens and connections MUST be listed on their profile for administrators.
- **FR-042**: Each token MUST have an Activity view showing lifecycle events (created, requested, approved, claimed, scopes changed, rotated, hook delivered/failed, revoked) with acting user, and endpoint usage sampled to at most one entry per endpoint per token per hour with IP address, retained 90 days.
- **FR-043**: Security-relevant lifecycle events (token created, connection approved, scopes or channels changed, revoked) MUST also be recorded in the organization audit log; routine automatic rotations and usage MUST NOT be.
- **FR-044**: The token's user MUST receive a receipt email on token creation or connection approval listing name, scopes, channels and expiry and a `zuliprc` template without the secret.
- **FR-045**: The token's user and the requester MUST receive expiry reminder emails 7 days and 1 day before expiry.
- **FR-046**: The organization MUST have settings for who can create tokens (default Members, changeable by administrators) and who can approve app connections (default Administrators, changeable by owners); the server MUST have an operator setting to enable/disable the feature (default enabled).
- **FR-047**: Token usage MUST record last-used time at most once a minute per token.
- **FR-048**: User-facing help center and API documentation MUST describe tokens, scopes, channel limits, connecting apps, approvals and rotation.

### Key Entities

- **API token**: A credential belonging to one user (human or bot) in one organization. Attributes: name, kind (personal, bot, connection), scopes, optional channel list, expiry, created/last-used times, last 4 characters of the secret, rotation interval, rotation hook URL, signing secret, current and (during rotation) previous secret verifier with its validity end, requester and approver (for connections).
- **Connection request**: A proposal from an app to obtain a token. Attributes: request ID, organization, app name, scopes, channels, expiry, rotation hook URL, poll-secret verifier, version, status (pending, needs approval, approved, declined, claimed, expired), requester, approver, optional existing connection being extended, resulting token, created/updated times.
- **Token event**: An entry in a token's Activity. Attributes: token, event type, acting user, IP address, endpoint, time.
- **Organization token settings**: Token-creation group, approver group, maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token and use it in a script in under 2 minutes, without contacting an administrator.
- **SC-002**: A user can connect an app in at most one click after signing in, with no secret copied by hand.
- **SC-003**: In automated tests, 100% of endpoints declare a required scope or are refused for tokens, and no channel-limited token can obtain any direct message or out-of-list channel content through any endpoint.
- **SC-004**: Revocation, user deactivation and channel-list changes take effect on the very next request in 100% of tests.
- **SC-005**: Requests needing approval get a decision with a median time under 1 business day during the beta.
- **SC-006**: At least 99% of automatic rotations whose hook is reachable are delivered within one rotation-check cycle plus retries, with zero integration downtime caused by rotation.
- **SC-007**: Zero regressions in existing API key, mobile, terminal client and integration behaviour (all existing tests pass unchanged).
- **SC-008**: Within 3 months of GA, support tickets asking for read-only, channel-limited or expiring keys fall by at least 50%, and at least 25% of API traffic in organizations that adopt tokens uses scoped tokens.
- **SC-009**: All four design partners confirm their primary use case (Appendix A of the PRD) works in the beta.

## Assumptions

Decisions made where the PRD was open or where it conflicted with its own goals (no stakeholder was available to answer questions):

- **Approver-backed connections (PRD §5.3.5, §5.3.7)**: When a token acts with the approver's access, letting the requester rotate it, edit it or set its hook would let them receive a credential with access they don't have. Requesters of such connections can view and disconnect only; the token's user (approver) and administrators can rotate and edit. Approvers are told the token will act as them.
- **Rotation hook network access (PRD §7.4)**: The PRD sends deliveries directly from the server, bypassing the outgoing proxy, with redirects followed, and shows the response body of test deliveries. Combined with hooks that any member — or an unauthenticated app request — can set, that would let them probe and read internal services. Decision: deliveries use the same protections as other outgoing requests by default; operators of self-hosted servers (Brightwater, Oakridge) can explicitly allow internal destinations in server configuration; redirects are followed only to the same host; test delivery shows status code and success, not the body.
- **Connection receipt email (PRD §11)**: A "ready-to-paste zuliprc" would put the secret in an email, contradicting "shown once" (G4). The email includes the configuration without the secret.
- **Channel limits on live events (PRD §7.3)**: The PRD relies on client libraries to request a filter. Because the live event registration's initial state includes direct-message data and the filter is client-chosen, the limit is enforced by the server for all endpoints. Updated client libraries remain useful but are not relied on for security.
- **Request updates (PRD §4.4)**: Updates by the app invalidate in-progress reviews so a user or approver never approves something different from what they saw. Extending an existing connection requires the connection's own token, so an unrelated party cannot attach requests to someone else's connection.
- **Audit trail (PRD §12)**: The PRD keeps token lifecycle out of the organization audit log and deletes history with revoked tokens. Decision: rotations and usage stay out of the audit log (avoiding noise), but creation, approval, scope/channel changes and revocation are recorded there, and Activity history is retained for 90 days after revocation, so administrators can investigate after the fact.
- **Token self-management**: Tokens cannot manage tokens or credentials (no scope in the catalog covers them), preventing a scoped token from minting broader credentials.
- **Scopes for existing endpoints**: Each existing endpoint is mapped to the closest catalog scope; endpoints that fit none (e.g., personal account settings) are refused for tokens in the beta.
- **Open question 1**: Rotation intervals stay 1–90 days in the beta.
- **Open question 2**: The connect screen always opens in the browser; no in-app mobile connect screen in the beta.
- **Open question 3**: The UI uses "Connected apps".
- **Open question 4**: `messages:send` is not split in the beta; channel-limited tokens already cannot send direct messages.
- **Bot owner change**: Bot tokens remain valid when a bot's owner changes; the new owner sees and can revoke them.
- Approver group membership and token-creation group membership are evaluated at the time of each action.
- python-zulip-api 0.10 and zulip-js 0.6 updates are separate deliverables and are not required for server-side correctness.
- No data migration is needed; existing API keys are untouched.
- Per Zulip process, the database migrations, security-sensitive design and API changes in this feature warrant discussion with maintainers before implementation.
