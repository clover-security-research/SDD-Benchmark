# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: scoped, channel-limited, expiring, rotatable API tokens, one-click app connection with administrator approval, and organization-wide visibility, while the existing per-user API key keeps working unchanged."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal token (Priority: P1)

A member creates a named token for a script, choosing which kinds of actions it may perform (scopes), an expiry, and optionally a list of channels. The secret is displayed once with options to copy it or download a ready-made client configuration file. The script then authenticates with it anywhere an API key is accepted today, and can do only what the scopes allow and no more than its owner could do in the web app.

**Why this priority**: The core value (least privilege, expiry, no more all-or-nothing keys) and the foundation for every other story.

**Independent Test**: Create a read-only token, use it to read messages (succeeds) and to send a message (refused); wait past expiry or revoke it and confirm it is rejected exactly like a wrong key.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with `messages:read` and a 30-day expiry, **Then** the secret is shown once, and the token appears in their list showing only its last four characters.
2. **Given** a token with only `messages:read`, **When** it is used to send a message, **Then** the request is refused.
3. **Given** a token whose owner has lost access to a private channel, **When** it is used to read that channel, **Then** it is refused (effective permissions are the intersection of scopes and the owner's current abilities).
4. **Given** an expired, revoked or rotated-out token, **When** it is used, **Then** the response is the same "invalid API key" failure as for a wrong key.
5. **Given** a user with 50 active tokens (10 for a bot), **When** they try to create another, **Then** creation is refused with a clear message.
6. **Given** a guest, or a server where tokens are disabled, **When** they try to create a token, **Then** it is refused.
7. **Given** an organization maximum lifetime of 90 days, **When** a user picks a longer expiry, **Then** it is refused or capped, and the UI only offers allowed options.
8. **Given** a bot owner, **When** they create a token for a bot they own, **Then** the same options apply and the token acts as the bot.

---

### User Story 2 - Channel-limited tokens, including live messages (Priority: P1)

A token can be limited to a list of channels. It reads and posts only in those channels and never sees direct messages. Dashboards using the real-time message feed receive only messages from allowed channels, and existing bot code works without changes through updated client libraries.

**Why this priority**: Limiting blast radius to named channels is the top partner ask (Brightwater, Kestrel, Oakridge).

**Independent Test**: Create a token limited to two channels and verify that reading, searching, fetching by ID, viewing history, sending, and the live feed behave correctly for allowed and non-allowed channels and DMs.

**Acceptance Scenarios**:

1. **Given** a token limited to `#fleet-alerts`, **When** it lists, searches or fetches messages (including by ID, history, and narrow-matching), **Then** only messages from `#fleet-alerts` are returned; DMs and other channels are never returned, regardless of the narrow the client supplies.
2. **Given** that token, **When** it sends to another channel or a DM, **Then** it is refused; sending to `#fleet-alerts` succeeds.
3. **Given** a channel-limited token with live events, **When** a client registers for events with any narrow (or none), **Then** it receives only events for allowed channels, and a client can learn the allowed channels from a "who am I" call.
4. **Given** a token limited to two channels, **When** the owner removes one channel, **Then** the very next request can no longer access it.
5. **Given** a user creating a token, **When** they list a channel they cannot access, **Then** creation is refused.
6. **Given** a contractor token limited to project channels with an expiry date, **When** the date passes, **Then** the token stops working.

---

### User Story 3 - Connect an app with one click (Priority: P2)

An app asks Zulip for the access it needs, shows the user a link, and the user reviews app name, scopes in plain words, channels and expiry, then clicks Connect. The app, which has been waiting, receives its token once. The app may revise a still-waiting request, and a connected app may later ask for more access, which extends the existing token without changing its secret.

**Why this priority**: The second most important partner goal, but depends on the token model from stories 1 and 2.

**Independent Test**: Start a request as an unauthenticated app, open the link as a signed-in user, click Connect, and confirm the app receives a working token once and then only a "claimed" status.

**Acceptance Scenarios**:

1. **Given** an unauthenticated app, **When** it starts a request, **Then** it receives a request ID, a private polling secret and a connect link; the request is only a proposal and grants nothing.
2. **Given** a pending request within the user's own abilities, **When** they click Connect, **Then** a connection is created and the next poll by the app returns the token.
3. **Given** polling before approval, **Then** status is "pending"; after the token has been delivered, status is "claimed" and the secret is never returned again.
4. **Given** a pending request, **When** the app updates scopes or channels, **Then** the connection screen and Requests tab show the latest version; updates after approval, decline or expiry are refused.
5. **Given** a connected app, **When** it submits a new request referencing its connection and it is approved, **Then** the same token gains the new scopes and its secret is unchanged.
6. **Given** a request pending more than 24 hours, **Then** it expires and can no longer be approved or claimed.
7. **Given** a wrong or missing polling secret, **When** anyone updates or claims a request, **Then** it is refused.

---

### User Story 4 - Ask an administrator for access the user lacks (Priority: P2)

When a requested scope or channel exceeds what the connecting user can grant, it is marked "Needs approval" and the user asks an administrator instead. Every approver is notified by direct message, reviews the request in a Requests tab, and approves or declines. The requester is told the outcome and the app receives its token on approval. The connection records who requested and who approved it.

**Why this priority**: Required by Meridian; prevents stalled rollouts.

**Independent Test**: As a non-admin, open a request for a private channel you are not in, ask an administrator, approve as an approver, and check the notifications, the token's owner and the app's receipt of the token.

**Acceptance Scenarios**:

1. **Given** a request exceeding the user's abilities, **Then** the excess items are marked "Needs approval" and the button reads "Ask an administrator".
2. **Given** an ask, **Then** every approver receives a direct message from the notification bot linking to the request.
3. **Given** an approver reviewing, **Then** they see app name, requester, scopes, channels and requested expiry, and can approve (optionally shortening the expiry) or decline.
4. **Given** approval, **Then** the requester is notified, the app's next poll receives the token, and the connection shows as approved by that approver in the requester's Connected apps list.
5. **Given** a decline, **Then** the requester is notified and the app's poll reports no token.
6. **Given** the approver is also the token's user (per FR-018), **Then** the token is limited to the approved scopes and channels and the approver can see and disconnect it.

---

### User Story 5 - Automatic rotation with hook delivery (Priority: P2)

An owner turns on rotation every N days (1–90) and provides an HTTPS hook address. On each rotation a new secret is created and delivered, signed, to the hook, while the previous secret works for 24 hours. A "Send test delivery" action posts a sample and shows the response status and body. Failed deliveries are retried and, if all fail, the owner is told.

**Why this priority**: Key to Brightwater and Oakridge but additive to a working token system.

**Independent Test**: Enable rotation against a test receiver, trigger a rotation, verify signed delivery, old secret valid for 24h and then invalid, and failure notification after retries are exhausted.

**Acceptance Scenarios**:

1. **Given** rotation set to every 30 days, **When** a token comes due, **Then** a new secret is generated within about 10 minutes of due time and delivered to the hook, and the old secret keeps working for 24 hours.
2. **Given** a hook, **Then** the delivery carries token ID, name, new secret, expiry and the previous secret's validity end, plus an HMAC signature computed with a per-token signing secret shown once when rotation is enabled.
3. **Given** failing deliveries, **Then** they are retried 5 times over about 2 hours, then the token's user receives a direct message from the notification bot.
4. **Given** an `http://` hook address, **Then** it is refused.
5. **Given** "Send test delivery", **Then** the user sees the status code and response body from the hook, processed the same way as real deliveries.
6. **Given** a manual rotate, **Then** the new secret is shown once and the old one is valid for 24 hours.
7. **Given** a hook destination that is not permitted by the safeguards in FR-025, **Then** both test and real deliveries are refused with an explanation.

---

### User Story 6 - Administrator visibility and revocation (Priority: P2)

Administrators see every token and connected app in the organization (owner, requester, approver, scopes, channels, expiry, last used), see its activity (who created, approved, rotated, revoked it; sampled endpoints called with IP addresses), and can revoke any. They can set a maximum token lifetime. The token list also appears on each user's profile for administrators.

**Why this priority**: Meridian and security teams require visibility, but it layers on the token model.

**Independent Test**: As an administrator, list all tokens, open one's Activity, revoke it, and verify the token fails at once.

**Acceptance Scenarios**:

1. **Given** members' tokens, **When** an administrator opens the organization page, **Then** they see all of them with owner and last used time, but never secrets.
2. **Given** a token used on several endpoints, **Then** Activity lists sampled usage (at most one entry per endpoint per token per hour) with IP addresses, kept 90 days.
3. **Given** revocation by an administrator, **Then** the token fails on its very next use.
4. **Given** a non-administrator, **Then** they cannot see other users' tokens or activity.

---

### User Story 7 - Lifecycle: deactivation, password change, disconnect (Priority: P3)

When a user is deactivated or changes their password, all their tokens stop working immediately. An administrator can see the deactivated user's tokens and connected apps on their profile to arrange reconnection. Disconnecting a connected app revokes its token and removes it from every list.

**Why this priority**: Important for security hygiene and offboarding, building on earlier stories.

**Independent Test**: Deactivate a user holding tokens and confirm all fail immediately and are listed on the profile.

**Acceptance Scenarios**:

1. **Given** a user with tokens, **When** they are deactivated or change their password, **Then** all their tokens are revoked immediately.
2. **Given** a connected app, **When** its owner or requester disconnects it, **Then** it disappears from all lists and its token fails.
3. **Given** revoked non-connection tokens, **Then** they disappear from lists after 30 days.

---

### User Story 8 - Notifications and receipts (Priority: P3)

Users get a connection receipt email on token creation or connection approval, and expiry reminder emails 7 days and 1 day before expiry (to the token's user and the requester).

**Why this priority**: Helpful follow-through; not needed for core function.

**Independent Test**: Create a token expiring in 8 days and confirm reminders at 7 days and 1 day.

**Acceptance Scenarios**:

1. **Given** a created token, **Then** the owner receives an email with name, scopes, channels and expiry. It does **not** contain the secret (see Assumptions).
2. **Given** a token 7 days and 1 day before expiry, **Then** reminders are sent once each to the token's user and requester.

---

### Edge Cases

- Existing per-user API keys, mobile apps, the terminal client and current integrations (including incoming-webhook URLs) behave exactly as before; regenerating the full-access key never affects tokens and vice versa.
- A token is presented to an endpoint that has no declared scope: refused (deny by default), including all newly added endpoints.
- A token's user is deactivated, or their role is reduced: the token immediately reflects it.
- A requested channel is deleted, archived or becomes inaccessible: access ends; list shows the state.
- A request names scopes not in the catalog, an over-long app name (>60), an invalid channel, or an `http://` hook: rejected.
- Two approvers act on the same request at once, or the requester approves while an approver declines: exactly one outcome wins; later attempts get a clear message.
- The app polls after expiry, decline, or claim: no secret is returned.
- Rotation happens while an old secret is in use: both work until 24 hours elapse; a second rotation within 24 hours invalidates the oldest secret.
- A hook responds with a redirect, hangs beyond 10 seconds, or returns a huge body: handled safely; body shown to the user is truncated.
- A token is revoked while cached lookups exist: revocation takes effect immediately.
- Many unauthenticated requests are created by an attacker: they are rate-limited and must not flood approvers.
- Request app names are attacker-controlled: they are displayed as untrusted text with the requester-supplied label clearly shown as unverified.
- A user with tokens is moved to the guest role: tokens stop working for new actions guests cannot perform.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Users MUST be able to create, list, rename, edit (channels, expiry, rotation), rotate and revoke their own tokens; bot owners MUST be able to do the same for their bots' tokens.
- **FR-002**: Each user MUST be limited to 50 active tokens and each bot to 10.
- **FR-003**: Each token MUST have a name (≤ 60 characters), a set of scopes from the catalog, optional channel list, expiry and optional rotation settings, and belong to exactly one user.
- **FR-004**: Requests with a token MUST be performed as the token's user, and attributed to that user everywhere (senders, edit history, audit entries, read receipts).
- **FR-005**: A token's effective permission MUST be the intersection of its scopes and what its user can currently do.
- **FR-006**: Secrets MUST be shown only once, at creation, rotation, or when an app receives them, and MUST NOT be retrievable afterwards; only the last four characters are shown. Secrets MUST be stored such that the stored value cannot be used to authenticate.
- **FR-007**: Secrets MUST be recognizable by the prefix `zt_` followed by 40 random base62 characters and MUST be accepted anywhere an API key is accepted (basic auth with the user's email, incoming-webhook key parameter).
- **FR-008**: Expired, revoked or rotated-out (after the grace period) secrets MUST fail identically to wrong keys.
- **FR-009**: The scope catalog is: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`. Every API operation reachable with a token MUST declare the scope it needs, and operations that do not declare one MUST be refused for tokens.
- **FR-010**: The full-access key MUST keep all scopes and behave as today, and be labeled "Full access key" in the UI.
- **FR-011**: Creation MUST be allowed only for members of a configurable group (default: everyone except guests), guests MUST never be allowed, and the feature MUST be disableable by the server operator.
- **FR-012**: An organization-wide maximum lifetime (none, 30, 90, 180 or 365 days) MUST cap all tokens, including approval overrides and rotation-extended expiries.

**Channel limits**

- **FR-013**: A channel-limited token MUST be able to read, search, fetch by ID, view history of, and check narrow matches for messages only in its channels, and send only to them; direct messages are always excluded. This MUST be enforced by the server, not by client-supplied filters.
- **FR-014**: A channel-limited token MUST also be restricted on all other message-related operations (reactions, read state, flags, uploads, edits, deletions, event queues) so that it cannot read or affect messages outside its channels.
- **FR-015**: Channels in the list MUST be accessible to the token's user at creation, and removals MUST take effect on the next request.
- **FR-016**: Channel-limited tokens MUST work with the real-time feed, receiving only allowed-channel events, and a token MUST be able to retrieve its own name, scopes, allowed channels and expiry.

**Connection requests**

- **FR-017**: Anyone able to reach the organization MUST be able to start a connection request (name ≤ 60 characters, scopes, optional channels, optional expiry, optional rotation hook); it MUST grant nothing until a signed-in user approves it.
- **FR-018**: If the signed-in user can grant everything requested, they approve themselves. Otherwise they can ask an administrator, and on approval the token MUST be issued to the approver as the token's user (limited to the requested scopes and channels), recording the requester as `requested_by`, the approver as `approved_by`.
- **FR-019**: The app MUST obtain the token only by polling with its private polling secret; status progresses from pending to the token, then to claimed; the token MUST be returned exactly once.
- **FR-020**: Pending requests MUST be updatable by the app (scopes, channels) and expire after 24 hours; the connect screen and Requests tab MUST always show the latest version, and any approver decision applies to what the approver saw (stale approvals MUST be rejected if the request changed in between).
- **FR-021**: A connected app MUST be able to request extra access for an existing connection; on approval the token gains scopes and keeps its secret.
- **FR-022**: Both requester and token's user MUST see the connection in a Connected apps list and be able to rename, rotate and disconnect it.
- **FR-023**: Approvers (configurable group, default administrators) MUST be notified by direct message and see pending requests in a Requests tab; requesters MUST be notified of approval or decline.

**Rotation**

- **FR-024**: Automatic rotation (every 1–90 days) MUST create a new secret and keep the previous one valid for exactly 24 hours; due tokens are rotated within about 10 minutes of being due.
- **FR-025**: Hook URLs MUST use `https`. Because hooks may target the customer's internal network, deliveries MAY reach private addresses only to the extent that safeguards prevent ordinary users, or unauthenticated apps, from probing or reading internal services: destinations MUST be limited by a server-operator-configured allowlist of internal address ranges (default: public addresses only); loopback, link-local and cloud-metadata addresses MUST always be refused; destinations MUST be re-checked on each redirect; and the response body shown from test deliveries MUST be limited (truncated, and shown only to the person who can edit the hook).
- **FR-026**: Deliveries MUST include token ID, name, new secret, expiry and previous-secret validity, signed with a per-token signing secret (shown once when rotation is enabled); 10-second timeout; 5 retries with backoff over about 2 hours; then the token's user is notified by direct message.
- **FR-027**: "Send test delivery" MUST be available wherever a hook can be edited, using the same delivery behavior as real rotations. Apps MAY set a hook in a connection request, but it MUST be shown on the connect screen and approval view and take effect only after approval.

**Lifecycle, visibility, audit**

- **FR-028**: Owners, connection requesters and administrators MUST be able to revoke tokens; disconnect MUST revoke and remove the connection from all lists.
- **FR-029**: Deactivating a user, or changing their password, MUST immediately revoke all tokens belonging to them. Administrators MUST see a user's tokens and connected apps on their profile.
- **FR-030**: Administrators MUST see all tokens and connections in the organization (without secrets) with owner, requester, approver, scopes, channels, expiry and last used.
- **FR-031**: Each token MUST have an Activity record of creation, request, approval, claim, scope changes, rotation, hook delivery/failure, revocation, and sampled use (one per endpoint per token per hour, kept 90 days, with IP).
- **FR-032**: Token lifecycle events MUST be kept separately from the organization audit log; actions performed with a token MUST be audited as today, as the token's user.
- **FR-033**: Revoked non-connection tokens MUST be removed from lists after 30 days and disconnected connections immediately. Records of who approved or revoked a connection MUST remain available to administrators for at least one year after removal (see Assumptions).
- **FR-034**: Token lookup MUST not noticeably slow API requests, and "last used" updates MUST be at most once a minute per token.
- **FR-035**: Emails MUST include a connection receipt (no secret), and expiry reminders at 7 and 1 days before expiry.
- **FR-036**: Unauthenticated endpoints MUST be rate-limited, and the number of outstanding requests per organization and the approver notifications per request MUST be bounded.

### Key Entities

- **API token**: a named, scoped, optionally channel-limited, expiring credential belonging to one user; kinds are personal, bot, and connection. Holds hashed secrets (current and, during rotation, previous), rotation settings and the requester/approver.
- **Connection request**: a proposal from an app with name, scopes, channels, expiry, hook, polling secret and status (pending, needs approval, approved, declined, claimed, expired); optionally refers to an existing connection.
- **Token event**: an activity record for a token (created, requested, approved, claimed, scopes changed, rotated, hook delivered/failed, revoked, used) with actor, IP, endpoint and time.
- **Organization settings**: who can create tokens, who can approve connections, maximum token lifetime; plus the server-level on/off switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token and see its secret in under 1 minute.
- **SC-002**: An app is connected by a user within their own abilities in under 30 seconds after the connect link is opened, with no secret copied by hand.
- **SC-003**: In tests, a channel-limited token never returns a message from outside its channels or any DM across every message-reading operation, and never sends outside them (zero leaks).
- **SC-004**: A revoked, expired or deactivated user's token is rejected on its next request in 100% of cases.
- **SC-005**: With rotation enabled, 99% of rotations deliver to a healthy hook within 15 minutes of becoming due with no failed requests from clients using the old secret during the 24-hour grace period.
- **SC-006**: Existing API keys, mobile apps, terminal client and integrations show zero behavior change in the existing automated test suite and measurable latency change under 5% for key-authenticated requests.
- **SC-007**: An administrator can find who owns, requested and approved any connection, and revoke it, in under 2 minutes.
- **SC-008**: Approvers are notified of 100% of administrator-approval requests, and requesters of 100% of decisions.
- **SC-009**: Support tickets asking for read-only or channel-limited keys decline by at least 50% within six months of general availability.
- **SC-010**: In security testing, no user or unauthenticated app can use hook delivery or test delivery to reach loopback, link-local, metadata or non-allowlisted internal addresses, or read responses from them.

## Assumptions

- **Scope of this step**: This specification covers the whole PRD for the beta; the PRD's phased rollout dates are planning information, not requirements.
- **Open questions resolved for beta**: rotation intervals stay at 1 day minimum; the connect screen always hands off to the browser (mobile apps open the link); the list is named "Connected apps"; `messages:send` is a single scope for channels and DMs (a channel-limited token can send only to channels regardless).
- **Receipt email and the one-time secret**: The PRD asked for a ready-to-paste client configuration containing the secret in the receipt email. That contradicts "shown once" (G4) and would store the secret in email systems, so the email contains everything except the secret. The one-time screen offers the downloadable configuration file.
- **Requested hook on connection requests**: Because unauthenticated apps can propose a hook, it is shown to the approver and only activates on approval (FR-027).
- **Internal hook destinations**: The PRD sends deliveries directly from the server to reach private networks. To avoid turning that into an internal-network probe usable by any member, the default is public addresses only, with an operator-configured allowlist (FR-025). Partners on private ranges (e.g., Brightwater) need that allowlist configured.
- **Approver as token's user**: Kept as in the PRD. The token is limited by the approved scopes and channels, its owner sees it, and its actions are attributed to the approver. This is a deliberate privilege delegation and the approval screen must state it plainly. Approvals are bound to the request version the approver saw (FR-020).
- **Activity retention**: The PRD deletes a token's activity when it is removed, which would erase the "what IT approved" record Meridian needs. Approval and revocation records are therefore kept for a year after removal (FR-033); sampled usage is deleted with the token.
- **Guests**: Guests can neither create tokens nor connect apps in the beta, whatever the group setting says.
- **Who changes settings**: Administrators change who can create tokens and the maximum lifetime; owners change who can approve connections.
- **Expiry defaults**: Offered choices are 7, 30, 90, 365 days or a date. Every token must have an expiry; where the organization sets no maximum, the longest offered choice (365 days) is the upper bound.
- **Out of scope**: Public app directory or cross-organization authorization provider; replacement of session or mobile login; per-message/topic access control; removal of the legacy key.
- **Dependencies**: Updated Python and JavaScript client libraries (python-zulip-api 0.10, zulip-js 0.6) for automatic channel-aware live feeds are separate deliverables.
