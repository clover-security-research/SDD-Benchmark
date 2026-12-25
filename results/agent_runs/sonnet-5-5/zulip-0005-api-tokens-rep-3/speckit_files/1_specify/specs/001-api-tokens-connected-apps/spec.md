# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs, and nothing more (scoped, channel-limited, expiring, rotatable API tokens; app connection requests with administrator approval; organization-wide visibility and revocation)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal token (Priority: P1)

A member creates a token for one of their scripts. They name it, choose the scopes it needs, optionally limit it to specific channels, choose an expiry, and see the secret once, with options to copy it or download a ready-made client configuration file. The script then authenticates with that token in all the places an API key works today.

**Why this priority**: This is the core value: least-privilege credentials that replace sharing the all-powerful per-user key. Every other story builds on tokens existing and being enforced.

**Independent Test**: Create a read-only token, use it to read messages (succeeds) and to send a message (refused). Confirm the secret cannot be displayed again after the creation screen is closed.

**Acceptance Scenarios**:

1. **Given** a member in the group allowed to create tokens, **When** they create a token with the `messages:read` scope and a 30-day expiry, **Then** the secret is shown once with Copy and Download buttons, and the token appears in their list with only its last four characters.
2. **Given** a token with only `messages:read`, **When** a script uses it to send a message, **Then** the request is refused because the scope is missing.
3. **Given** a token whose owner has since lost access to a private channel, **When** the script tries to read that channel, **Then** access is refused: a token never grants more than its user can currently do.
4. **Given** an expired, revoked, or rotated-out (past its grace period) token, **When** it is used, **Then** it is rejected exactly like a wrong API key.
5. **Given** the user's existing full-access API key, **When** it is used, **Then** it behaves exactly as before.
6. **Given** a user who already has the maximum number of active tokens (50 for humans, 10 for bots), **When** they try to create another, **Then** they are told the limit is reached.
7. **Given** a guest user, **When** they open the tokens settings, **Then** they cannot create tokens, regardless of the organization's group setting.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A member limits a token to a list of channels (for example a CI bot to `#builds`, or a contractor's reporting tool to two project channels with an expiry date). The token can read and post only in those channels, can never see direct messages, and still works with live message updates so dashboards show new messages as they arrive.

**Why this priority**: Channel limits are the second most requested capability and the main answer to "if this leaks, the blast radius should be one channel".

**Independent Test**: Create a token limited to one channel; confirm it can read and post there, cannot read or post in any other channel, cannot see direct messages by any route (listing, single message, history, search, live updates), and receives live updates only for the allowed channel.

**Acceptance Scenarios**:

1. **Given** a token limited to `#proj-acme` and `#proj-acme-builds`, **When** it lists, searches or fetches messages, **Then** only messages from those channels are returned and direct messages never appear.
2. **Given** that token, **When** it posts to a channel outside its list or to a direct message, **Then** the request is refused.
3. **Given** a channel-limited token with live message updates, **When** a message is posted in an allowed channel, **Then** the client receives it, and **When** a message is posted elsewhere, **Then** it does not.
4. **Given** a token limited to several channels, **When** the owner removes one channel from the list, **Then** the very next request can no longer reach that channel.
5. **Given** a user creating a token, **When** they list a channel they cannot access, **Then** creation is refused.
6. **Given** a client that asks a channel-limited token which channels it may use, **When** it receives the answer, **Then** it can configure its live-update subscription automatically so existing bot code works without changes.
7. **Given** a token with an expiry date, **When** that date passes, **Then** the token stops working.

---

### User Story 3 - Connect an app with one click (Priority: P2)

An app (a script, dashboard or service) asks for the access it needs by starting a connection request, and gets back a link. The user opens it, signs in if needed, reviews the app name, the scopes in plain words, the channels and the expiry, and clicks **Connect**. The app, which has been waiting, receives its token without anyone copying keys.

**Why this priority**: It is the second headline goal (one-click connection) but depends on tokens and enforcement from Stories 1 and 2.

**Independent Test**: Start a request as an unauthenticated app, open the link as a signed-in user who has the needed access, click Connect, and confirm the app's next poll returns the token exactly once and subsequently only reports the request as claimed.

**Acceptance Scenarios**:

1. **Given** an app that has submitted a request, **When** it polls before approval, **Then** it learns the request is still pending.
2. **Given** a signed-in user whose own access covers everything requested, **When** they click Connect, **Then** a token is issued and the app's next poll receives it, followed by "claimed" on later polls.
3. **Given** a pending request, **When** it is more than 24 hours old, **Then** it expires and cannot be approved or claimed.
4. **Given** a pending request, **When** the app updates it to add or remove scopes or channels, **Then** the connect screen and any approver view show the latest version.
5. **Given** a user declines a request, **When** the app polls, **Then** it learns the request was declined.
6. **Given** a request carrying a rotation hook address, **When** the user reviews it, **Then** the connect screen shows that address so they can see where the secret will be sent.
7. **Given** a connected app, **When** the owner disconnects it, **Then** its token stops working immediately and the connection disappears from all lists.
8. **Given** a request whose poll secret is wrong or missing, **When** the app tries to claim or update it, **Then** the attempt is refused.

---

### User Story 4 - Ask an administrator for access you don't have (Priority: P2)

When an app needs more than the person connecting it can grant (for example a private channel they are not in, or a user-management scope), the connect screen marks those items **Needs approval** and the button becomes **Ask an administrator**. Approvers are notified, review the request, and approve or decline. The requester is notified of the outcome, the app receives its token, and the connection shows who approved it.

**Why this priority**: It prevents requests from stalling and is the main ask of the hospital design partner, but it only matters once self-service connection works.

**Independent Test**: As a member, open a request that includes a private channel the member isn't in. Verify the member cannot self-approve; an approver receives a direct message, approves it, the requester is notified, and the app receives a token.

**Acceptance Scenarios**:

1. **Given** a request exceeding the requester's access, **When** the requester submits it for approval, **Then** every approver receives a direct message from the notification bot with a link to review it.
2. **Given** an approver viewing the Requests tab, **When** they open a request, **Then** they see the app, the requester, the scopes and channels, the expiry and any rotation hook address, and can approve or decline.
3. **Given** an approval, **When** it completes, **Then** the requester is notified, the app can claim the token, and the requester's connected apps list shows "<app> — approved by <approver>".
4. **Given** a request that needed access beyond the requester's own, **When** it is approved, **Then** the resulting connection is owned by the approver (the person whose access makes the scopes valid), records the requester, and is visible to and manageable by both.
5. **Given** a decline, **When** it completes, **Then** the requester is notified and the app learns the request was declined.
6. **Given** a user outside the approver group, **When** they try to list or decide on requests they are not party to, **Then** they are refused.
7. **Given** an existing connection, **When** the app sends a new request referencing it and it is approved, **Then** the existing token gains the new scopes, keeps its secret, and the app needs no reconfiguration.

---

### User Story 5 - Rotate tokens automatically (Priority: P2)

An owner turns on automatic rotation every N days (1–90) with an optional hook address. On each rotation a new secret is created and delivered to the hook, while the old secret stays valid for 24 hours so running processes can switch over. The owner can send a test delivery to see the status and response from their secret store. They can also rotate manually at any time.

**Why this priority**: It is the main ask from two design partners, but is valuable only after tokens exist.

**Independent Test**: Enable 1-day rotation with a hook pointing at a test receiver; advance time and verify the receiver gets the signed payload, the new secret works, the old secret works for 24 hours and then stops.

**Acceptance Scenarios**:

1. **Given** a token due for rotation, **When** rotation runs, **Then** a new secret is issued, the old one remains valid for 24 hours, and the hook receives the token id, name, new secret, expiry and the old secret's validity end time, with a signature the receiver can verify using a signing secret that was shown once when rotation was enabled.
2. **Given** a hook that fails, **When** delivery is attempted, **Then** it is retried five times over about two hours, and if all fail, the token's user gets a direct message from the notification bot.
3. **Given** the rotation settings screen, **When** the user sends a test delivery, **Then** they see the status code and response body returned by the hook.
4. **Given** a hook address that does not use a secure scheme, **When** the user saves it, **Then** it is rejected.
5. **Given** a manual rotation, **When** it completes, **Then** the new secret is shown once and the old one stays valid for 24 hours.
6. **Given** a hook located on the organization's private network, **When** deliveries occur, **Then** they reach it, subject to the destination controls in the requirements below.

---

### User Story 6 - Administrators see and control everything (Priority: P2)

Administrators view every token and connected app in the organization — owner, requester, approver, scopes, channels, expiry, last used — plus an activity history, and can revoke any of them. They set the organization's maximum token lifetime and choose who may create tokens and who may approve connections. On a user's profile they see that user's tokens and connected apps.

**Why this priority**: Visibility and revocation are the security teams' condition for adopting scoped tokens.

**Independent Test**: As admin, list all tokens across users, open one's activity, revoke it, and confirm it no longer works. Set a 30-day maximum and confirm a 90-day token request is rejected or capped.

**Acceptance Scenarios**:

1. **Given** tokens owned by several users, **When** an administrator opens the organization's tokens page, **Then** all are listed with owner, scopes, channels, expiry and last used.
2. **Given** a token's activity view, **When** an administrator opens it, **Then** they see who created, approved, rotated and revoked it and a sampled list of endpoints called with IP addresses.
3. **Given** an organization maximum lifetime, **When** a user picks a longer expiry or none, **Then** the expiry is capped to the maximum.
4. **Given** a user who is deactivated, **When** deactivation completes, **Then** all their tokens stop working immediately, and an administrator can still see on the user's profile which tokens and connected apps they had.
5. **Given** a user who changes their password, **When** the change completes, **Then** all their tokens are revoked.
6. **Given** a non-administrator, **When** they request the organization-wide list, **Then** they see only their own tokens and connections.

---

### User Story 7 - Notifications and receipts (Priority: P3)

Token owners receive an emailed receipt when a token is created or a connection approved (describing name, scopes, channels, expiry and a client configuration template without the secret), and expiry reminders at 7 days and 1 day before expiry (also to the requester of a connection).

**Why this priority**: Helpful hygiene and awareness, but not required for the feature to work.

**Independent Test**: Create a token with a 10-day expiry; verify a receipt is sent immediately and reminders at the right times, and that no email ever contains a token secret.

**Acceptance Scenarios**:

1. **Given** a new token or approved connection, **When** it is created, **Then** the token's user receives a receipt that contains no secret.
2. **Given** a token 7 days and 1 day from expiry, **When** the reminder job runs, **Then** the token's user and the requester each get one reminder per threshold.

---

### Edge Cases

- A scope-less endpoint: a token used against an endpoint that declares no scope is refused; the full-access key is unaffected.
- A token owned by a bot whose owner is deactivated, or a bot that is deactivated: its tokens stop working.
- Channels in a token's list that are later deleted or archived, or that the user loses access to: access to them is denied; remaining channels continue to work.
- Two requests approved at once, an approval racing with expiry, or a double claim: the secret is delivered once only.
- A request claimed after approval but past the 24-hour pending window: approval already took place, so the claim still succeeds once.
- A rotation due while the previous rotation's grace period is still active: the earlier previous secret is superseded and only one previous secret is ever valid.
- Hook deliveries that redirect, hang beyond the time limit, or return very large bodies.
- A hook address that points at a sensitive internal service (loopback, link-local or cloud metadata addresses).
- The token's user is demoted (for example from administrator to member) while holding broad scopes: the effective permissions shrink immediately.
- An approver who is also the requester: they may approve their own request only if they hold all the access requested.
- Unauthenticated request flooding: request creation is rate limited.
- Revoking a token that has a pending rotation delivery: the delivery is dropped.
- A user hits the token limit while an approval would create a connection for them.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Users MUST be able to create named tokens with a chosen set of scopes from the scope catalog, an optional channel list, an expiry and optional rotation settings.
- **FR-002**: Each user MUST be limited to 50 active tokens, and each bot to 10.
- **FR-003**: Every token MUST belong to exactly one user (human or bot), and requests made with it MUST be made as that user in every respect (message sender, edit history, audit log attribution, read receipts).
- **FR-004**: A token's effective permissions MUST be the intersection of its scopes and what its user can currently do; a token MUST never allow anything its user could not do in the web app.
- **FR-005**: The system MUST support these scopes: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`, with the meanings in the scope catalog. The existing per-user key is the "Full access key" and holds every scope.
- **FR-006**: Every API endpoint MUST declare the scope each method needs, and a token MUST be refused on any endpoint or method that declares none.
- **FR-007**: Token secrets MUST have the form `zt_` followed by 40 random base62 characters, and MUST be accepted wherever an API key is accepted today (HTTP basic authentication with the user's email, and the key parameter of incoming-webhook URLs).
- **FR-008**: The secret MUST be shown only once, at creation, manual rotation, or delivery to an app; the system MUST store only a hash plus the last four characters for display, and MUST never allow retrieval.
- **FR-009**: Expired, revoked, and rotated-out tokens MUST fail with the same authentication error as an invalid API key.
- **FR-010**: Existing per-user keys, their regeneration endpoints, mobile apps, terminal client and existing integrations MUST continue to work unchanged; regenerating the Full access key MUST NOT affect tokens.
- **FR-011**: Guests MUST NOT be able to create tokens or connect apps during the beta.
- **FR-012**: Users MUST be able to rename tokens, edit channels, expiry and rotation settings, rotate, and revoke their own tokens; users can only see their own tokens.
- **FR-013**: Token expiry MUST be capped by the organization's maximum lifetime when one is set, and a token created or edited without an expiry MUST receive the maximum.

**Channel limits**

- **FR-014**: A token with a channel list MUST be able to read and send messages only in those channels, and MUST never expose direct messages through any route (listing, single message, history, search, narrow matching, live updates, reactions, uploads).
- **FR-015**: Channels in a token's list MUST be channels the token's user can access at creation or edit time.
- **FR-016**: Changes to a token's channel list MUST take effect on the next request.
- **FR-017**: Channel-limited tokens MUST work with live message updates and deliver only events from allowed channels.
- **FR-018**: A token MUST be able to ask the service for its own name, scopes, allowed channels and expiry so clients can configure themselves.

**Connection requests**

- **FR-019**: Anyone MUST be able to start a connection request for an organization without credentials; such a request MUST have no effect on access until a signed-in user approves it. Request creation MUST be rate limited.
- **FR-020**: A request MUST carry an app name (60 characters maximum), scopes, optional channels, optional expiry and optional rotation hook address, and MUST return a request identifier, a private polling secret and a connect link.
- **FR-021**: While pending or awaiting approval, the app MUST be able to change the scopes and channels of its request using its polling secret; every viewer MUST see the latest version. Pending requests MUST expire after 24 hours.
- **FR-022**: The connect screen MUST show app name, scopes in plain words, channels, expiry, and any rotation hook address; it MUST mark scopes or channels the user cannot grant as **Needs approval** and replace Connect with **Ask an administrator**.
- **FR-023**: A user whose own access covers all of a request MUST be able to approve it themselves; otherwise they MUST be able to submit it for administrator approval.
- **FR-024**: On submission for approval, every member of the approver group MUST receive a direct message from the notification bot linking to the request. Approvers MUST be able to see, approve or decline requests (optionally overriding the expiry); the requester MUST be notified of the outcome.
- **FR-025**: When a request needed access beyond the requester's, the issued token MUST belong to the approver, record the requester, and show the approver's name on the connection; the approver MUST confirm that they are granting the access, and the approved scopes and channels MUST be limited to what the approver can do.
- **FR-026**: Claim responses MUST be "pending" until approval, then return the token once, then "claimed". Declined and expired requests MUST report that status.
- **FR-027**: An app MUST be able to request additional scopes on an existing connection; on approval the existing token gains the scopes and keeps its secret.
- **FR-028**: Both the requester and the token's user MUST see the connection in their connected apps list and be able to rename, rotate, or disconnect it. Disconnecting MUST revoke the token and remove the connection from all lists.

**Rotation**

- **FR-029**: Users MUST be able to enable automatic rotation every N days (1 to 90) on a token or connection. On rotation, a new secret MUST be issued and the previous secret MUST stay valid for 24 hours.
- **FR-030**: If a hook is configured, each rotation MUST POST token id, name, new secret, expiry and previous-secret validity end to it, signed with a per-token signing secret shown once when rotation is turned on. Failed deliveries MUST be retried five times with backoff over about two hours, after which the token's user MUST be notified by direct message.
- **FR-031**: Hook addresses MUST use a secure scheme. Anyone who can edit a token or connection, or an app in its request, MAY set the hook; a hook set by an app MUST take effect only after a user approves the request that displays it.
- **FR-032**: Users who can edit a hook MUST be able to send a test delivery that reports the status code and response body, using the same delivery path as real deliveries.
- **FR-033**: Hook deliveries MUST be able to reach private-network destinations without going through the public-only outgoing proxy, with a 10-second timeout, and MUST follow redirects.
- **FR-034**: Because hook delivery can reach internal services, the system MUST restrict it: server operators MUST be able to define which private destinations are permitted; loopback, link-local and cloud-metadata addresses MUST always be refused; redirect targets MUST be checked by the same rules; and the response body shown from a test delivery MUST be size-limited.

**Revocation and lifecycle**

- **FR-035**: The token's user, a connection's requester, and organization administrators MUST be able to revoke any token they can see.
- **FR-036**: Deactivating a user, or a user changing their password, MUST immediately revoke all their tokens. Administrators MUST be able to see a user's tokens and connected apps on their profile.
- **FR-037**: Administrators MUST be able to set a maximum token lifetime (none, 30, 90, 180 or 365 days).
- **FR-038**: Revoked and disconnected tokens MUST disappear from lists; disconnected connections are deleted immediately and other revoked tokens after 30 days.
- **FR-039**: Revocation MUST take effect on the next request, even given caching of token lookups.

**Visibility and settings**

- **FR-040**: Each token and connection MUST have an activity history of who created, approved, rotated, and revoked it, hook outcomes, and a sampled list of endpoints used with IP addresses (one per endpoint per token per hour, kept 90 days). Administrators MUST see this for any token, from the organization page and from the user's profile.
- **FR-041**: Token lifecycle events MUST be kept separately from the organization audit log; actions performed with a token MUST be recorded in the organization audit log as the token's user.
- **FR-042**: The system MUST provide organization settings for who may create tokens (default all members), who may approve connections (default administrators), and the maximum lifetime, and a server-level switch (default on) that disables the feature.
- **FR-043**: Token lookup MUST add negligible latency to API calls, and the "last used" time MUST be updated no more than once a minute per token.

**Notifications**

- **FR-044**: The system MUST email a receipt to the token's user when a token is created or a connection approved, containing name, scopes, channels, expiry and a client configuration template that does not contain the secret.
- **FR-045**: The system MUST email expiry reminders to the token's user and a connection's requester 7 days and 1 day before expiry.

### Key Entities

- **API token**: A scoped, optionally channel-limited, expiring credential belonging to one user (human or bot). Attributes: name, kind (personal, bot, connection), scopes, channels, expiry, creation and last-used times, last four characters of its secret, optional requester and approver, rotation settings, and previous-secret grace period.
- **Connection**: An API token of kind connection, issued to an app via a request. Shows the app name, requester and approver.
- **Connection request**: A proposal from an app: name, scopes, channels, expiry, optional hook, polling secret, requester (once a user opens the link), status (pending, needs approval, approved, declined, claimed, expired), approver, optionally an existing connection to extend, and the resulting token.
- **Token event**: A lifecycle or usage record (created, requested, approved, claimed, scopes changed, rotated, hook delivered or failed, revoked, used) with acting user, IP, endpoint, and time.
- **Scope**: A named capability from the catalog.
- **Organization settings**: Group allowed to create tokens, group allowed to approve connections, maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token and have a script using it working in under 3 minutes.
- **SC-002**: A user can connect an app they have full access for in under 1 minute, with no secret copied by hand.
- **SC-003**: In acceptance testing, 100% of attempts to use a token beyond its scopes, channels, expiry, or owner's current permissions are refused, and 0 direct messages are exposed to channel-limited tokens across every message-access route.
- **SC-004**: 100% of existing API-key flows (the Full access key, mobile and terminal clients, existing integrations) pass their current tests unchanged.
- **SC-005**: After revoking a token, deactivating its user, or removing a channel, the next request from that token is refused in 100% of tests (including after caching).
- **SC-006**: Secrets cannot be retrieved after the one-time display; no stored data, email or log contains a usable secret.
- **SC-007**: For rotation, 99% of due rotations deliver the new secret to a healthy hook within 20 minutes of becoming due, and no authenticated call using the old secret fails during the 24-hour grace period.
- **SC-008**: An administrator can find any token's owner, scopes, and recent activity and revoke it in under 2 minutes.
- **SC-009**: Approvers are notified of a request needing approval within 1 minute, and requesters are notified of the decision within 1 minute.
- **SC-010**: Support requests asking for read-only or channel-limited API access fall by at least 50% within six months of general availability.

## Assumptions

- Scope names and catalog are as listed in the PRD; per the open question, `messages:send` is not split into channels versus direct messages for the beta (a channel-limited token can only post to channels anyway).
- Rotation intervals below one day are not offered in the beta (open question resolved as the PRD leans).
- Connect links open in the browser in the beta, including from mobile apps; an in-app connect screen is deferred.
- The user-facing name for the list is "Connected apps" (open question resolved by the PRD's own wording).
- Apps are connected per organization only; there is no public app directory or cross-organization authorization.
- Web and mobile session login is unchanged; mobile and terminal clients keep using the Full access key.
- Sensitive-looking requested scopes (for example `users:manage`, `organization:manage`) are not specially blocked beyond the rule that they can only be granted by someone who holds the underlying permission.
- Delivered request-creation rate limits and hook destination controls use sensible defaults chosen at planning; the PRD's requirement that hooks reach private networks is preserved, but the PRD's open-ended "any destination, direct from the server, follow redirects" is narrowed by FR-034 because an unrestricted version would let any member (or an unauthenticated app via an approved request) probe internal services and read their responses.
- The PRD says the connection receipt contains a "ready-to-paste zuliprc". Because the secret is shown only once and email is not a secure store, the emailed configuration contains a placeholder instead of the secret; the Download zuliprc button on the one-time display contains the real secret.
- The PRD attributes approval-based connections to the approver. This is kept as specified, because the approver's access is what makes the scopes valid, but it means actions taken by that app appear in audit and message history as the approver. The approval screen therefore states this explicitly (FR-025).
- The PRD says a revoked token's activity is deleted with it. To keep the administrator-visibility goal, this specification keeps the lifecycle history of disconnected connections for 90 days; this is a planning-time decision to confirm with the audit stakeholders.
- Pending-request expiry (24 hours) applies to approval only; a request already approved can still be claimed once.
- Expiry reminders and rotation run on periodic background jobs, so timings are accurate to within about 10 minutes.
- Server operators who disable the feature at server level see the settings, endpoints and notifications disappear, while existing per-user keys continue to work.
- Bot tokens are created by the bot's owner; a bot's token is subject to the bot's permissions, not its owner's.
- Rollout dates, partner check-ins and client library releases in the PRD are schedule items, not product requirements, and are out of scope for this specification.
