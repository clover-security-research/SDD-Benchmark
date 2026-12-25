# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs — and nothing more. Scoped, channel-limited, expiring, rotatable API tokens; one-click app connections with administrator approval; organization-wide visibility and revocation. The existing per-user API key keeps working unchanged."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal token (Priority: P1)

A member creates a named token for one of their scripts. They choose which kinds of actions it may perform (for example "read messages" only), optionally limit it to specific channels, and choose an expiry. The secret is displayed once, with options to copy it or download a ready-made client configuration file. The script then works with that token wherever it previously used the member's API key, and can do nothing beyond the token's limits.

**Why this priority**: This is the core value: least-privilege credentials. Every other story builds on tokens existing and being enforced.

**Independent Test**: Create a token with only "read messages" access, use it to read messages (succeeds) and to send a message (refused). Confirm the secret cannot be viewed again after the creation dialog is closed.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with a name, a set of access types, an expiry and no channel limit, **Then** the secret is shown once with Copy and Download client-configuration actions, and the token appears in their list showing only its last four characters.
2. **Given** a token that allows only reading messages, **When** a script uses it to send a message, **Then** the request is refused as outside the token's access.
3. **Given** a token whose owner is not allowed to do something in the web app (for example, read a private channel they are not in), **When** the token's scopes would otherwise include it, **Then** the request is still refused.
4. **Given** a token that has expired, been revoked, or been rotated out beyond its grace period, **When** it is used, **Then** the request is rejected exactly like a wrong API key.
5. **Given** a member who already has the maximum number of active tokens (50, or 10 for a bot), **When** they try to create another, **Then** they are told the limit has been reached.
6. **Given** a guest user, or a server where the feature is disabled by the operator, **When** they try to create a token, **Then** creation is not available.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A project lead creates a token limited to certain channels, for example a read-only token for a contractor's reporting tool, limited to two project channels and expiring at the end of the contract. The tool can read and (if permitted) post only in those channels, sees new messages live, never sees direct messages, and stops working on the expiry date.

**Why this priority**: Channel limits are the second most requested capability and the main way to limit the damage from a leaked credential.

**Independent Test**: Create a read-only token limited to two channels; confirm it can read message history and receive live messages from those channels, cannot read other channels or direct messages by any route, and that removing a channel from the limit takes effect on the very next request.

**Acceptance Scenarios**:

1. **Given** a channel-limited token, **When** it fetches, searches, or looks up message history or individual messages, **Then** only messages in the listed channels are returned and direct messages are never returned.
2. **Given** a channel-limited token with permission to send, **When** it posts to a listed channel, **Then** the post succeeds; **When** it posts to any other channel or to a direct message, **Then** it is refused.
3. **Given** a channel-limited token, **When** a client follows live messages (with or without any filter of its own choosing), **Then** it receives events only for the listed channels, enforced by the server rather than depending on client behavior.
4. **Given** a client library that reads the token's own description (name, access, allowed channels, expiry), **When** it starts following live messages, **Then** it automatically restricts itself to the allowed channels.
5. **Given** a token creator, **When** they list a channel they cannot access themselves, **Then** creation is refused.
6. **Given** a channel-limited token, **When** the owner removes a channel from its list, **Then** the next request involving that channel is refused.
7. **Given** a token with an expiry date, **When** that date passes, **Then** the token stops working and its owner and requester received reminders 7 days and 1 day beforehand.

---

### User Story 3 - Connect an app with one click (Priority: P2)

An app asks the organization for access by name, listing the access and channels it needs. It receives a link to show the user. The user signs in if necessary, reviews the app name, the access in plain words, the channels and the expiry, and clicks Connect. The app, which has been waiting, receives its token without anyone copying a key. Until the user decides, the app can revise its request as its own setup progresses.

**Why this priority**: Removes key-pasting and makes the feature usable by non-technical people, but depends on tokens and scopes (Stories 1–2).

**Independent Test**: Start a request as an unauthenticated app, open the link as a signed-in member, click Connect, and confirm the app's next poll receives the token exactly once, then reports it was claimed.

**Acceptance Scenarios**:

1. **Given** an unauthenticated app, **When** it submits a connection request (name up to 60 characters, access, optional channels, optional expiry, optional rotation destination), **Then** it receives a request identifier, a private polling secret and a connect link.
2. **Given** a pending request that is within the signed-in user's abilities, **When** the user clicks Connect, **Then** a token is issued and the app's next poll receives it once.
3. **Given** a request that is not yet approved, **When** the app polls, **Then** it is told the request is pending; after receiving the token, further polls report only that it was claimed.
4. **Given** a pending request, **When** the app amends it (adds or removes access or channels), **Then** the connect screen and the administrators' Requests view show the latest version.
5. **Given** an already-connected app that needs more access, **When** it submits a new request referring to its existing connection and that is approved, **Then** the existing token gains the new access and keeps the same secret.
6. **Given** a pending request older than 24 hours, **When** anyone tries to approve or claim it, **Then** it is treated as expired.
7. **Given** a connected app, **When** its requester or token owner disconnects it, **Then** the token stops working immediately and the connection disappears from all lists.

---

### User Story 4 - Ask an administrator for access you don't have (Priority: P2)

When an app needs access that the connecting user cannot grant (a private channel they aren't in, or user management), the connect screen marks those items "Needs approval" and offers "Ask an administrator". Every approver is notified by direct message from the notification bot, reviews the request in the organization's Requests view, and approves or declines. The requester is notified of the outcome, and the app receives its token on its next poll.

**Why this priority**: Prevents requests from stalling and meets the needs of organizations with IT-controlled access.

**Independent Test**: As a member, request access beyond your abilities; confirm approvers are notified, approve as an approver, confirm the requester is notified, the app receives a token, and the connection shows "approved by" the approver.

**Acceptance Scenarios**:

1. **Given** a request exceeding the user's abilities, **When** they view it, **Then** the exceeding items are marked "Needs approval" and the action reads "Ask an administrator".
2. **Given** a submitted ask, **When** it is sent, **Then** every approver receives a direct message naming the requester and the app, with a link to review.
3. **Given** an approver in the Requests view, **When** they open a request, **Then** they see the app, the requester, all access, all channels, expiry and any rotation destination, and can approve (optionally shortening the expiry) or decline.
4. **Given** an approved request, **When** the approval happens, **Then** the requester receives a direct message, the connection shows who approved it, and both the requester and the token's owner can see, rename, rotate and disconnect it.
5. **Given** a declined request, **When** the app polls, **Then** it never receives a token, and the requester is notified.
6. **Given** a request approved by an approver, **When** the token is issued, **Then** its access never exceeds the requested items and is subject to what the token's owner (the approver) can do.

---

### User Story 5 - Automatic rotation delivered to a secret store (Priority: P3)

An operator turns on automatic rotation (every 1–90 days) for a token or connection and supplies a secure destination address. At each rotation a new secret is generated and delivered, signed, to that destination; the old secret keeps working for 24 hours so running processes can switch over. A "Send test delivery" action shows the status and response so the operator can verify their secret store. Failed deliveries are retried; if all fail, the token's owner is told by direct message.

**Why this priority**: Important for security-conscious design partners, but valuable only once tokens exist.

**Independent Test**: Enable rotation with a test destination; trigger a rotation; confirm the destination received a correctly signed payload, both secrets work for 24 hours, then only the new one works. Force failures and confirm retries and the final notification.

**Acceptance Scenarios**:

1. **Given** rotation enabled, **When** the interval elapses, **Then** a new secret is created, delivered to the destination with a verifiable signature, and the previous secret stays valid for exactly 24 hours.
2. **Given** a delivery failure, **When** retried, **Then** up to 5 attempts are made over about 2 hours with increasing delays, after which the token's owner receives a direct message.
3. **Given** a destination that does not use a secure (https) address, **When** it is saved, **Then** it is rejected.
4. **Given** a destination being edited, **When** the user chooses "Send test delivery", **Then** a sample payload is delivered the same way as real ones and the resulting status and response are shown.
5. **Given** rotation being turned on, **When** it is saved, **Then** the signing secret is shown once and never again.
6. **Given** a destination, **When** it points at an address the organization is not permitted to reach (see Assumptions), **Then** it is rejected, so that rotation cannot be used to probe internal systems.

---

### User Story 6 - Administrators see and control everything (Priority: P2)

Organization administrators can see every token and connected app in the organization, whose it is, who requested and approved it, and its activity (creation, approval, rotation, revocation, and a sampled list of which operations it called and from which addresses). They can revoke any of them, set a maximum token lifetime, and choose who may create tokens and who may approve connections. When a user is deactivated, their tokens stop immediately, and an administrator sees the list of that user's tokens and connected apps on their profile so the team can reconnect them under someone else.

**Why this priority**: Required for security reviews and for safely offboarding people; without it organizations cannot adopt tokens.

**Independent Test**: Create tokens as several users; as an administrator confirm all are listed with owners and activity, revoke one, deactivate a user and confirm their tokens stop working and appear on their profile.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they open the organization's token page, **Then** all tokens and connections are listed with owner, requester, approver, scopes, channels, expiry, last used and an Activity view.
2. **Given** a non-administrator, **When** they view tokens, **Then** they see only tokens they own or requested.
3. **Given** a user who is deactivated or changes their password, **When** the event occurs, **Then** all tokens they own stop working immediately.
4. **Given** a maximum token lifetime is set, **When** anyone creates or edits a token, **Then** the expiry is capped to it.
5. **Given** the user's existing API key, mobile apps, terminal client and webhook integrations, **When** this feature is deployed, **Then** they continue to work unchanged and regenerating the key affects only the full-access key, not tokens.

---

### Edge Cases

- A token owner loses abilities (demoted, removed from a channel, a channel becomes inaccessible): the token's effective access shrinks on the next request.
- An approver is deactivated after approving: the connection stops working; the requester can see it in their list and ask again.
- Two apps or two polls claim the same request simultaneously: only one receives the token.
- An app polls with a wrong or missing polling secret, or for another organization's request: refused without revealing whether the request exists.
- A request is amended after an approver has opened it but before approval: approval applies only to the version the approver saw, or the approver must re-review.
- A token tries to create other tokens, approve requests or regenerate the full-access key: refused, so a limited token cannot widen its own access.
- A channel-limited token is used with an endpoint that could reveal direct-message content or other channels' content (events, unread counts, read receipts, uploads): such access is refused or filtered.
- A token is used on an endpoint with no declared access type: refused.
- The rotation destination redirects, times out (10 seconds), or answers with an error: handled as a delivery result, recorded, and retried per the schedule.
- Two rotations overlap (rotate manually during the 24-hour grace period): the older secret expires immediately; only the newest and its immediate predecessor are valid.
- An expiry beyond the organization's maximum lifetime, an interval outside 1–90 days, or an empty or over-long name: rejected with a clear message.
- Many unauthenticated requests are submitted to flood approvers with notifications: submissions are rate-limited and duplicates are collapsed.
- A deleted channel or deactivated owner on a token's channel list or a pending request: handled without error and with no access granted.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Users MUST be able to create named tokens with a chosen set of access types (scopes), an optional channel list, an expiry and optional rotation settings, with the secret shown exactly once at creation.
- **FR-002**: The system MUST limit each user to 50 active tokens, and each bot to 10.
- **FR-003**: Every token MUST belong to exactly one user (human or bot), and requests with it MUST be treated as made by that user in every record (message sender, edit history, audit log, read receipts).
- **FR-004**: A token's effective permissions MUST be the intersection of its scopes and what its user can currently do; a token MUST never enable something its user cannot do in the web app.
- **FR-005**: Token secrets MUST be a recognizable prefix followed by 40 random alphanumeric characters, MUST be stored only in a non-reversible form, and MUST be accepted anywhere the user's API key is accepted today (basic authentication with the user's email, and the key parameter of incoming-webhook addresses).
- **FR-006**: Expired, revoked and rotated-out tokens MUST be rejected with the same response as an invalid API key.
- **FR-007**: The system MUST support exactly these access types: read messages; send messages (including reactions and file uploads); manage messages; read channels; manage channels; read users; manage users; manage organization; read uploads. The existing per-user key MUST be presented as the "Full access key" with all access types.
- **FR-008**: Any operation not explicitly assigned an access type MUST be refused for token-authenticated requests.
- **FR-009**: Token management operations (create, edit, rotate, revoke, approve connections, regenerate the full-access key) MUST NOT be performable with a scoped token; only the token's own description may be read with one.
- **FR-010**: Users MUST be able to see, rename, edit, rotate and revoke their own tokens, seeing only the last four characters of each secret.
- **FR-011**: Guests MUST NOT be able to create tokens or connect apps, regardless of the group setting.

**Channel limits**

- **FR-012**: A token with a channel list MUST read and send messages only in those channels and MUST never access direct messages, across fetch, single-message lookup, history, narrow matching, search, send, and live-update access.
- **FR-013**: Channels in a list MUST be channels the token's user can access when the list is set; later removal of a channel from the list MUST take effect on the next request.
- **FR-014**: Live-message access for channel-limited tokens MUST be enforced by the server, independent of any filter the client supplies.
- **FR-015**: A token MUST be able to describe itself (name, access types, allowed channels, expiry) so client libraries can configure themselves; supported client libraries MUST use it to restrict live-message following automatically.

**Connection requests**

- **FR-016**: Anyone MUST be able to start a connection request for an organization without credentials; it MUST grant nothing until a signed-in user approves it.
- **FR-017**: A request MUST include an app name (≤ 60 characters) and access types, and MAY include channels, an expiry and a rotation destination; the system MUST return a request identifier, a private polling secret (stored non-reversibly) and a connect link.
- **FR-018**: The connect screen MUST show the app name, access in plain words, channels, expiry and any rotation destination, and mark anything the user cannot grant as "Needs approval".
- **FR-019**: Apps MUST be able to amend pending requests using the polling secret; every viewer MUST see the latest version, and approval MUST apply only to what the approver reviewed.
- **FR-020**: Pending requests MUST expire after 24 hours.
- **FR-021**: A user able to grant everything requested MUST be able to approve it themselves; otherwise they MUST be able to ask an administrator.
- **FR-022**: Approval MUST issue a token; when the request needed access beyond the requester's, the token's user MUST be the approver and the requester MUST be recorded as the requester; the requester and the token's user MUST both see and control the connection.
- **FR-023**: The app MUST receive its token exactly once through polling (pending → token → claimed); declined and expired requests MUST never yield a token.
- **FR-024**: An already-connected app MUST be able to request additional access; approval MUST extend the existing token without changing its secret.
- **FR-025**: Disconnecting a connection MUST revoke its token and remove it from all lists.
- **FR-026**: Unauthenticated request submission and polling MUST be rate-limited.

**Rotation**

- **FR-027**: Automatic rotation MUST generate a new secret every N days (1–90) and keep the previous secret valid for 24 hours.
- **FR-028**: When a rotation destination is set, the system MUST deliver the token identifier, name, new secret, expiry and previous-secret validity limit with a signature computed from a per-token signing secret that is shown once.
- **FR-029**: Failed deliveries MUST be retried 5 times with increasing delays over about 2 hours; if all fail, the token's user MUST be notified by direct message.
- **FR-030**: Rotation destinations MUST use https and MUST be restricted as described in Assumptions to prevent probing of internal systems; deliveries MUST time out after 10 seconds and follow redirects subject to the same restrictions.
- **FR-031**: Anyone who can edit a token or connection MUST be able to set its destination and run "Send test delivery", which MUST behave identically to real deliveries and show status and response.
- **FR-032**: Manual rotation MUST return the new secret once.

**Administration, lifecycle and notifications**

- **FR-033**: Administrators MUST be able to see all tokens and connections with owner, requester, approver, access, channels, expiry, last used and activity, and revoke any of them.
- **FR-034**: Administrators MUST see a user's tokens and connected apps on that user's profile.
- **FR-035**: Deactivating a user or a user's password change MUST immediately revoke all tokens owned by that user.
- **FR-036**: The organization MUST be able to set a maximum token lifetime (none, 30, 90, 180 or 365 days) that caps every expiry.
- **FR-037**: The organization MUST have settings for who may create tokens (default: members) and who may approve connections (default: administrators); the server operator MUST be able to disable the feature entirely.
- **FR-038**: Each token and connection MUST keep an activity history (created, requested, approved, claimed, access changed, rotated, delivery succeeded/failed, revoked, and sampled usage with address and operation, at most one per operation per token per hour, kept 90 days), separate from the organization audit log; actions performed with a token MUST appear in the organization audit log as its user.
- **FR-039**: Revoked and disconnected tokens MUST be removed after the disconnect (connections) or 30 days (others), along with their activity.
- **FR-040**: Users MUST receive an emailed connection receipt on creation or approval (name, access, channels, expiry and client configuration without the secret), expiry reminders 7 days and 1 day before expiry (to owner and requester), and direct-message notifications for approval needed, approved, declined and rotation failure.
- **FR-041**: Token lookup MUST add negligible latency to requests, and revocation MUST take effect immediately.
- **FR-042**: Last-used time MUST be recorded at most once per minute per token.
- **FR-043**: Existing API keys, mobile apps, terminal client and integrations, and the key-regeneration actions, MUST behave exactly as before.

### Key Entities

- **API token**: A credential belonging to one user, with name, kind (personal, bot, connection), access types, optional channel list, expiry, last-used time, optional rotation settings, last four characters, and optionally the requester and approver.
- **Connection request**: A proposal from an app, with app name, access, channels, expiry, optional rotation destination, polling secret, status (pending, needs approval, approved, declined, claimed, expired), requester, approver, optional existing connection to extend, and the resulting token.
- **Token activity event**: A record on a token's history with type, acting user, address, operation and time.
- **Organization settings**: Who may create tokens, who may approve connections, maximum token lifetime; plus a server-level on/off switch.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token and have a script working with it in under 3 minutes.
- **SC-002**: A user can complete connecting an app that needs no approval in under 1 minute, with no secret copied by hand.
- **SC-003**: In testing, a channel-limited token never returns or exposes a direct message or content from an unlisted channel across all supported ways of reading messages (0 leaks).
- **SC-004**: A revoked token, deactivated user's token, or expired token is rejected on the very next request in 100% of cases.
- **SC-005**: 100% of existing API-key usage (mobile apps, terminal client, webhooks, bots) continues working with no change.
- **SC-006**: Administrators can find every token and connection in their organization, with owner and recent activity, in under 1 minute.
- **SC-007**: Rotation deliveries succeed for at least 99% of rotations to healthy destinations, and the previous secret remains usable for the full 24 hours in every case.
- **SC-008**: Requests needing approval reach every approver within 1 minute, and the requester learns the outcome within 1 minute of the decision.
- **SC-009**: Support tickets asking for read-only or channel-limited keys fall by at least 50% within six months of general availability.
- **SC-010**: Requests with scoped tokens add no user-noticeable delay compared to the full-access key.

## Assumptions

- Open questions in the PRD are resolved for the beta: rotation intervals stay at a minimum of 1 day; the connect screen always opens in the browser (mobile apps hand off); the UI term is "Connected apps"; sending messages is a single access type (no channel/DM split).
- **Approver as token's user**: when a request exceeds the requester's abilities, the token acts as the approver, as the PRD specifies. This is a deliberate privilege delegation; mitigations are that access never exceeds the requested items, the approver sees every item, the requester is always recorded and can see the connection, and everything is visible to administrators. Planning should treat this as security-sensitive.
- **Rotation destinations**: the PRD sends deliveries directly from the server so internal secret stores can be reached. That would let any member who can edit a token use the server to reach internal addresses and read responses. Decision: destinations on private or internal networks are allowed only if the server operator has explicitly allowed them (an allowlist), and otherwise only public addresses are permitted, applying to redirects and test deliveries too. Response text from test deliveries is truncated. Planning should confirm the allowlist mechanism.
- **Connection receipt email**: to honor "shown once", the emailed client configuration contains everything except the secret.
- **Activity retention vs. visibility**: per the PRD, activity is deleted with the token; organizations needing a longer record rely on the organization audit log for actions performed by tokens.
- Incoming-webhook addresses accepting a token require the send-messages access type.
- Notifications use the existing notification bot and email system; weekly digests are unchanged.
- Scope of release: beta on Zulip Cloud and Server 12.0-beta1; client-library releases and design-partner check-ins are outside this specification.
- Out of scope: a public app directory or cross-organization authorization provider, replacing session or mobile login, per-message or per-topic limits, and removing the legacy API key.
- Data migration is not needed; existing keys are untouched.
