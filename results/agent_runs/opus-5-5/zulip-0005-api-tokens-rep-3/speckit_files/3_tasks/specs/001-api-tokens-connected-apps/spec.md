# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): API Tokens & Connected Apps — give every script, bot and app exactly the access it needs, and nothing more. Scoped, channel-limited, expiring and rotating API tokens; an app connection flow with administrator approval; administrator visibility and revocation; the existing per-user API key keeps working unchanged as the 'Full access key'." (Full PRD supplied with the `/speckit-specify` invocation, dated design review 2026-12-04.)

## Overview

Today every Zulip user has exactly one API key: it can do everything the user can do, never expires, and can only be stopped by regenerating it, which breaks every other client using it. This feature adds **API tokens**: additional, named credentials that belong to one user (human or bot), carry a limited set of **scopes**, can be limited to a list of **channels**, can **expire**, and can **rotate automatically**. It also adds **connected apps**: an app asks for the access it needs, a signed-in user approves it inside Zulip (or asks an administrator to), and the app receives its token without anybody copying keys. Administrators can see and revoke every token and connection in their organization.

This specification follows the PRD, except where the PRD's design would let a token or a person obtain more access than intended. Those places are called out in **Assumptions → Security-driven decisions that differ from the PRD**, and the requirements below are written to the safer behavior.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal token for a script (Priority: P1)

A member opens **Settings → Personal → API tokens & apps**, clicks **New token**, gives it a name, picks scopes (for example "Read messages"), optionally limits it to some channels, picks an expiry (7, 30, 90 or 365 days, or a specific date, never beyond the organization's maximum) and saves. Zulip shows the secret exactly once, with **Copy** and **Download zuliprc** buttons. The script then uses the token exactly like an API key today, and can only do what the scopes allow.

**Why this priority**: This is the core value of the feature (G1, G4): least-privilege credentials that do not require handing out the Full access key. Every other story builds on tokens existing and being enforced.

**Independent Test**: Create a token with only "Read messages", use it to fetch messages (succeeds) and to send a message (refused with a scope error); confirm the secret is not retrievable afterwards from any screen or API response.

**Acceptance Scenarios**:

1. **Given** a member in the token-creation group with 0 tokens, **When** they create a token named "Report script" with scope "Read messages" and a 30-day expiry, **Then** the secret is displayed once, the token appears in their list showing its name, scopes, expiry, last 4 characters of the secret and "never used", and reloading the page never shows the secret again.
2. **Given** a token with only "Read messages", **When** a client uses it to send a message, **Then** the request is refused with an error naming the missing scope, and no message is sent.
3. **Given** a token whose user is a non-administrator, **When** the token (even with "Manage organization") is used to change an organization setting, **Then** the request is refused exactly as it would be for that user in the web app.
4. **Given** a token, **When** its expiry passes or it is revoked, **Then** every request with it fails with the same "invalid API key" error a wrong key produces today.
5. **Given** the organization's maximum token lifetime is 90 days, **When** a member picks a 365-day expiry or a date 120 days away, **Then** creation is refused with a message stating the maximum.
6. **Given** a guest user (regardless of the token-creation group setting), **When** they open the settings panel or call the creation API, **Then** they cannot create tokens.
7. **Given** a member's existing Full access key used by the terminal client and the mobile apps, **When** they create, use, rotate and revoke tokens, **Then** the Full access key and all clients using it keep working unchanged.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

Oakridge's CI bot posts only to #builds; Brightwater's dashboard only reads #fleet-alerts; Kestrel's contractor reads only #proj-acme and #proj-acme-builds until 2027-06-30. A token limited to channels can read and post only in those channels, in every way Zulip exposes messages (history, search, single-message fetch, edit history, real-time events, reactions, file downloads), and never sees direct messages.

**Why this priority**: Channel limits are the second most requested capability (G2) and are what makes a leaked token's blast radius small. They are only valuable if they cannot be bypassed through any endpoint.

**Independent Test**: Create a token with "Read messages" + "Send messages" limited to #builds; verify it can read and post in #builds and is refused or sees nothing everywhere else (other channels, DMs, real-time events, search, files attached elsewhere).

**Acceptance Scenarios**:

1. **Given** a token limited to #builds, **When** it fetches message history with no narrow, searches, or fetches a message by ID from #general or from a DM, **Then** only #builds messages are ever returned and fetching an excluded message by ID fails as if the message did not exist.
2. **Given** a token limited to #builds, **When** it sends to #general or as a direct message, **Then** the send is refused and nothing is delivered.
3. **Given** a token limited to #builds, **When** it registers for real-time events **without** asking for any narrow (for example an older client library), **Then** the server still delivers only events about #builds messages and no DM or other-channel events, and the initial state it receives contains no data about other channels' messages or DMs.
4. **Given** a token limited to #builds with "Download files", **When** it downloads a file that was only shared in #general or in a DM, **Then** the download is refused.
5. **Given** the token's user creating a token, **When** they pick a channel they cannot access (for example a private channel they are not subscribed to), **Then** creation is refused.
6. **Given** a token limited to #a and #b, **When** its user removes #b from the list, **Then** the very next request with the token cannot read or post in #b.
7. **Given** a token limited to a private channel, **When** its user later loses access to that channel, **Then** the token loses access to that channel too.
8. **Given** a channel-limited token with "Read channels", **When** it lists channels, subscribers or topics, **Then** it only sees the channels on its list.

---

### User Story 3 - Connect an app with one click (Priority: P2)

An app starts a connection request for the organization, naming itself and the scopes and channels it needs. It shows the user a connect link. The user signs in if needed and sees a connection screen: the app name (clearly marked as provided by the app, not verified by Zulip), the scopes in plain words, the channels, the expiry and, if present, where rotated secrets will be sent. The user clicks **Connect** and the app, which has been polling with its private poll secret, receives its token exactly once.

**Why this priority**: Removes the need to paste keys into apps (G3), but depends on Stories 1–2.

**Independent Test**: Start a request as an app, open the link as a member, click Connect, claim the token once with the poll secret; confirm a second claim returns "claimed" with no secret and the connection appears under **Connected apps**.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app claims before approval, **Then** it gets "pending"; after approval its next claim returns the token; every later claim returns "claimed" without any secret.
2. **Given** a request ID, **When** anyone claims without the correct poll secret, **Then** the claim is refused and reveals nothing about the request.
3. **Given** a member viewing the connection screen, **When** the app changes its request (adds a scope or channel or changes its rotation destination) before the member clicks Connect, **Then** clicking Connect fails with "This request changed — review it again", and the screen reloads showing the new version.
4. **Given** a request not approved within 24 hours, **When** the app claims or a user opens the link, **Then** the request is reported as expired and cannot be approved.
5. **Given** an approved request whose token has not been claimed within 24 hours of approval, **Then** the request expires and the unclaimed token is revoked.
6. **Given** a member has connected an app, **When** they open **Connected apps**, **Then** they see it with its scopes, channels, expiry and last use, and can rename or disconnect it; disconnecting stops the token working immediately.
7. **Given** an organization receiving a flood of unauthenticated connection requests from one source, **Then** request creation and claim polling are rate-limited, and no administrator is notified about requests nobody signed-in has acted on.

---

### User Story 4 - Ask an administrator for access I don't have (Priority: P2)

Meridian's on-call dashboard needs to read #clinical-incidents, a private channel the person connecting it is not in; Brightwater's HR sync needs "Manage users". On the connection screen, items the user cannot grant are marked **Needs approval** and the button reads **Ask an administrator**. Notification Bot sends every approver a direct message with a link to the request. An approver reviews it in the **Requests** tab and approves or declines. The requester is notified and the app's next claim receives the token. The connection shows "approved by <approver>".

**Why this priority**: Keeps elevated requests from stalling (G3) and keeps IT in control (G6). Depends on Story 3.

**Independent Test**: As a member without access to a private channel, request a connection needing it; as an approver who is subscribed to that channel, approve; confirm the app receives a token whose user is the approver, the requester and approver both see the connection, and the requester cannot change the token's channels, scopes, rotation destination or obtain its secret.

**Acceptance Scenarios**:

1. **Given** a request needing access the signed-in member lacks, **When** they click **Ask an administrator**, **Then** each member of the approver group receives one Notification Bot DM linking to the request, and the request appears in the Requests tab.
2. **Given** an approver who themselves lacks some of the requested access (for example not subscribed to the requested private channel), **When** they try to approve, **Then** approval is refused for that request, because a token can never carry more than its user can do.
3. **Given** an approver viewing a request, **When** the app changes the request before the approver clicks Approve, **Then** approval fails with "This request changed — review it again".
4. **Given** an approved elevated connection (token's user = approver, requested by the member), **When** the requester views it, **Then** they can see it, rename it, and disconnect it, but cannot rotate it, read its secret, change its channels, expiry or rotation destination, or widen it.
5. **Given** an approval or decline, **Then** the requester receives a Notification Bot DM saying which.
6. **Given** the requester is later deactivated, **Then** connections they requested stop working, even though the token's user is the approver.

---

### User Story 5 - Automatic rotation delivered to a secret store (Priority: P3)

On a token or connection, the token's user turns on **Rotate automatically every N days** (1–90) and enters an https **rotation destination** (for example a secret store's write endpoint). A per-token signing secret is shown once. On each rotation Zulip issues a new secret, sends it, signed, to the destination, and keeps the previous secret valid for 24 hours. **Send test delivery** sends a sample (non-secret) payload and shows whether it succeeded.

**Why this priority**: Required by two design partners (G5), but tokens are useful without it.

**Independent Test**: Enable 1-day rotation to a test https endpoint on the server operator's allowlist; advance time; verify the endpoint receives a correctly signed payload, the new secret works, the old one works for 24 hours then stops.

**Acceptance Scenarios**:

1. **Given** rotation every 30 days with a destination, **When** a rotation runs, **Then** the destination receives the new secret, the token's name and ID, the token's expiry and the time the previous secret stops working, signed with the token's signing secret.
2. **Given** a rotation just happened, **When** a client uses the previous secret within 24 hours, **Then** it works; after 24 hours it fails as an invalid key.
3. **Given** a destination that fails, **Then** delivery is retried 5 times with backoff over about 2 hours; if all fail, the token's user gets a Notification Bot DM, and the new secret remains valid (the user can rotate manually).
4. **Given** a destination URL that is not https, **Then** it is rejected when saved.
5. **Given** a destination resolving to a private, loopback, link-local or cloud-metadata address that the server operator has not explicitly allowed, **Then** it is rejected at save time and at every delivery (including after DNS changes), and test delivery reports only that the destination is not allowed.
6. **Given** a test delivery, **Then** the sample payload contains no real secret and the result shown is the HTTP status code and a success/failure classification, not the destination's response body.
7. **Given** a destination answering with a redirect, **Then** the redirect is not followed and the delivery is reported as failed with a message explaining that redirects are not followed.
8. **Given** the token's user later changes the rotation destination, **Then** the change is recorded in the token's activity.

---

### User Story 6 - Administrators see and revoke everything (Priority: P3)

An administrator opens **Organization settings → API tokens & apps** and sees every token and connected app in the organization: name, kind, token's user, requester, approver, scopes, channels, expiry, last used, rotation status. Each has an **Activity** tab (created, approved, scope changes, rotations, deliveries, revocation, and sampled endpoint usage with IP addresses). The administrator can revoke any of them. The user's profile lists that user's tokens and connections. Administrators set the organization's maximum token lifetime and who may create tokens and approve connections.

**Why this priority**: Required for security teams to allow rollout (G6), and for the "someone leaves" flow.

**Independent Test**: As an admin, list all tokens across two users, open one's activity, revoke it, and confirm it stops working immediately and the revocation remains in its history.

**Acceptance Scenarios**:

1. **Given** tokens belonging to several users, **When** an administrator opens the organization page, **Then** they see all of them and never any secret or signing secret.
2. **Given** an administrator revokes a member's token, **Then** the token stops working on the next request and the member sees it is revoked and by whom.
3. **Given** a user is deactivated, **Then** every token belonging to them stops working immediately, and their profile still lets an administrator see which tokens and connections they had.
4. **Given** a user changes their password, **Then** all tokens belonging to them are revoked (their Full access key behaves as today).
5. **Given** a token was revoked and later cleaned up from the live lists, **Then** its lifecycle history (creation, approval, scope changes, revocation, who did each) remains available to administrators for the organization's normal audit retention.
6. **Given** the maximum token lifetime is changed to 30 days, **Then** new tokens, approvals and expiry edits are capped at 30 days; existing tokens with longer expiries are shortened to at most 30 days from the change.

---

### User Story 7 - Apps that grow (Priority: P4)

While its request is pending, an app may update the scopes and channels it asks for; the pending request and the Requests tab always show the latest version, and any earlier review no longer counts. Once connected, an app that needs more sends an update request for its existing connection, proving it holds that connection's current secret; once approved, the existing token gains the new access and keeps its secret.

**Why this priority**: Convenience on top of Stories 3–4.

**Independent Test**: Create an update request for an existing connection authenticated with its token; approve it as the token's user; verify the token now has the new scope and the same secret.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app adds a channel with its poll secret, **Then** the connect screen and Requests tab show the new version and any prior "needs approval" status is re-evaluated.
2. **Given** an existing connection, **When** an update request is made without proving possession of that connection's current secret, **Then** it is refused.
3. **Given** an update request for a connection whose token's user is an approver, **Then** only that token's user (not the original requester) can approve it, because the token acts as them.
4. **Given** an approved update, **Then** the token keeps its secret and the scope change appears in its activity.

---

### Edge Cases

- A token is used with HTTP Basic auth and an email that does not belong to the token's user, or on another organization's subdomain → rejected as invalid key.
- The secret prefix is valid but the hash matches no token, matches a revoked/expired token, or matches a previous secret more than 24 hours after rotation → invalid key, indistinguishable from a wrong key.
- `API_TOKENS_ENABLED` is turned off → all token secrets are rejected as invalid keys, token and connection screens and endpoints are unavailable, and Full access keys are unaffected.
- A token is used against an endpoint that has no declared scope → refused (deny by default).
- A token (any scopes) is used to manage tokens, approve connection requests, regenerate any Full access key, fetch an API key, change password/email/two-factor settings, or delete the account → refused; these require a session or the Full access key. The only token-management call a token can make is reading its own details.
- A token is used for an incoming-webhook URL (`api_key` parameter) → requires "Send messages" and respects the channel limit.
- A channel on a token's list is deleted/archived or the token's user is unsubscribed from a private one → that channel simply stops being accessible; the token keeps working for its other channels.
- A channel-limited token is given an empty channel list → rejected; "no channel limit" and "no channels" are different and the latter is not allowed.
- A user at 50 active tokens (bot at 10) tries to create another, or approves a connection that would issue them one more → refused with a message stating the limit.
- Two users open the same connect link → the first to click Connect/Ask an administrator becomes the requester; the request is then bound to them and others see it as already in progress.
- The connect link is opened by a logged-out person → they are asked to sign in and then return to the connection screen.
- The approver is deactivated after approving an elevated connection → the connection's token (whose user is the approver) stops working; the requester is shown it as no longer working.
- An administrator is demoted → tokens whose user they are lose any access that depended on the administrator role on the next request.
- Rotation is enabled on a token that expires before the next rotation → no rotation after expiry; expiry is not extended by rotation.
- Rotation runs while the previous secret is still within its 24-hour grace period → only the immediately previous secret stays valid; older ones stop.
- Cleanup of disconnected/revoked tokens removes them from lists, but never removes their lifecycle history before the retention period.
- An app name contains markup, links, or impersonates Zulip ("Zulip Security") → shown as plain text with an "app-provided name, not verified" note; Notification Bot DMs quote it as plain text.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Users in the token-creation group (default: Members; never guests during the beta) MUST be able to create personal tokens; bot owners MUST be able to create tokens for bots they own.
- **FR-002**: Each token MUST have a name (1–60 characters), one or more scopes from the catalog, an optional channel list, an expiry (or none, only if the organization has no maximum lifetime) and optional rotation settings.
- **FR-003**: Each token MUST belong to exactly one user (the token's user); requests made with it act as that user, and everything recorded about those actions (message sender, edit history, audit log acting user, read receipts) shows that user.
- **FR-004**: A token's effective permission for any request MUST be the intersection of its scopes, its channel list and what its user can currently do, evaluated on every request (not cached across permission changes).
- **FR-005**: A user MUST be limited to 50 active tokens and a bot to 10.
- **FR-006**: Token secrets MUST be generated with at least 238 bits of randomness, MUST start with a recognizable prefix (`zt_`), MUST be stored only as a one-way hash plus the last 4 characters, and MUST be shown only once (at creation, rotation by a user, or a single successful claim).
- **FR-007**: Tokens MUST be accepted anywhere an API key is accepted today (HTTP Basic with the token user's email; incoming-webhook `api_key` parameter), and only on the token's own organization.
- **FR-008**: Expired, revoked, rotated-out and unknown tokens MUST produce the same 401 `INVALID_API_KEY` response as a wrong key today.
- **FR-009**: Revocation, expiry, channel-list changes, scope changes, user deactivation and password changes MUST take effect on the next request, with no caching window.
- **FR-010**: Every API endpoint MUST declare the scope each method requires; a token request to an endpoint/method with no declared scope MUST be refused.
- **FR-011**: Tokens MUST NOT be able to call token-management, connection-approval, API-key regeneration/fetching, password, email, two-factor or account-deletion endpoints. A token MAY read its own details (name, scopes, allowed channel IDs, expiry).
- **FR-012**: The existing per-user API key MUST keep working unchanged, MUST be labelled "Full access key" in the UI, and MUST continue to have every scope; its regenerate endpoints MUST affect only it.

**Scopes**

- **FR-013**: The scope catalog MUST be: Read messages (history, search, real-time events), Send messages (send, reactions, upload), Manage messages (edit, move, delete), Read channels (list channels, subscribers, topics), Manage channels (create, settings, subscriptions), Read users (users, profiles, presence), Manage users (deactivate/reactivate, roles, groups), Manage organization (settings, custom emoji, linkifiers, playgrounds), Download files.
- **FR-014**: Registering for real-time events with a token MUST only return initial state and events covered by the token's scopes and channel list.
- **FR-015**: Each scope MUST be shown to users in plain words wherever tokens or requests are displayed.

**Channel limits**

- **FR-016**: A token with a channel list MUST only be able to read, search, fetch by ID, see edit history of, react to, edit/move/delete (if scoped), and download files from messages in those channels, and MUST only send to those channels. Direct messages MUST be fully excluded.
- **FR-017**: Channel limits MUST be enforced by the server on real-time events regardless of whether the client asks for a narrow; client libraries narrowing automatically is a convenience, not the enforcement.
- **FR-018**: For channel-limited tokens, channel, subscriber, topic and unread/initial-state information MUST be limited to the listed channels; endpoints that cannot be limited to channels MUST be refused for channel-limited tokens.
- **FR-019**: Channels on the list MUST be accessible to the token's user when set; access MUST also be re-checked on every request.

**Connection requests**

- **FR-020**: Anyone MUST be able to start a connection request for an organization with an app name (≤ 60 characters), scopes, optional channels, optional expiry and optional https rotation destination; it grants nothing until approved. Creation MUST be rate-limited per source and per organization.
- **FR-021**: Starting a request MUST return a request ID, a poll secret (shown once, stored hashed) and a connect link.
- **FR-022**: While pending or needing approval, the app MUST be able to update its request using its poll secret; requests MUST expire 24 hours after creation if not approved, and 24 hours after approval if not claimed (revoking the unclaimed token).
- **FR-023**: Approval and decline MUST be bound to the exact version of the request the approving person saw; if the request changed since, the action MUST fail and ask for a fresh review.
- **FR-024**: The connection screen MUST show the app name as app-provided and unverified, the scopes in plain words, the channels, the expiry and the rotation destination (if any), and MUST mark items the signed-in user cannot grant as "Needs approval".
- **FR-025**: If every requested scope and channel is within what the signed-in user can do, they MUST be able to approve it themselves ("Connect"), issuing a token whose user is themselves. Otherwise they MUST be able to "Ask an administrator", which binds the request to them as requester and notifies every approver with one Notification Bot DM.
- **FR-026**: An approver MUST only be able to approve an elevated request if every requested scope and channel is within what the approver themselves can do; the issued token's user is the approver and the requester is recorded as `requested_by`. Guests MUST NOT be approvers.
- **FR-027**: Claims MUST require the poll secret, be rate-limited, return "pending" before approval, the token exactly once after approval, and "claimed" thereafter; declined and expired requests MUST say so.
- **FR-028**: Requester and token's user MUST both see the connection under **Connected apps**, and both MUST be able to rename and disconnect it. Rotating, changing channels, expiry, rotation destination, or widening access MUST be limited to the token's user.
- **FR-029**: An update request for an existing connection MUST prove possession of that connection's current secret, MUST be approved by the token's user (or, if it needs more than they have, is not grantable), and on approval MUST keep the existing secret.
- **FR-030**: Approval, decline and "approval needed" MUST each send the Notification Bot DMs described in the PRD; app-provided text in them MUST be rendered as plain text.

**Rotation**

- **FR-031**: The token's user MUST be able to enable automatic rotation every 1–90 days; each rotation issues a new secret and keeps the immediately previous secret valid for 24 hours. Rotation MUST NOT extend the token's expiry.
- **FR-032**: The token's user MUST be able to rotate manually at any time, receiving the new secret once.
- **FR-033**: If a rotation destination is set, each rotation MUST send the token ID, name, new secret, expiry and previous-secret end time, signed with HMAC-SHA256 using a per-token signing secret shown once when rotation is enabled.
- **FR-034**: Rotation destinations MUST use https; deliveries MUST go through the server's standard outgoing-request protections; destinations in private, loopback, link-local or metadata address ranges MUST be refused unless the server operator has explicitly allow-listed them; checks MUST apply at save time and at each delivery; redirects MUST NOT be followed; timeout 10 seconds.
- **FR-035**: Failed deliveries MUST be retried 5 times with backoff over about 2 hours; after the last failure the token's user MUST get a Notification Bot DM.
- **FR-036**: **Send test delivery** MUST send a clearly-marked sample payload containing no real secret, through the same delivery path, and show only the status code and success/failure (not the response body).
- **FR-037**: Only the token's user MUST be able to set or change a token's rotation destination after creation; an app MAY propose one in its request, where it is shown to and approved by the approving person.

**Revocation, lifecycle and settings**

- **FR-038**: The token's user, the requester of a connection and organization administrators MUST be able to revoke/disconnect any token they can see; revocation is immediate.
- **FR-039**: Deactivating a user MUST revoke all tokens belonging to them and all connections they requested; a user changing their password MUST revoke all tokens belonging to them.
- **FR-040**: Administrators MUST be able to set a maximum token lifetime (none, 30, 90, 180, 365 days; default none) which caps creation, approval overrides and expiry edits, and shortens existing tokens' expiry when lowered.
- **FR-041**: Organization settings MUST include who can create tokens (default Members, changeable by administrators) and who can approve app connections (default Administrators, changeable by owners); the server MUST have an operator switch to disable the feature (default on).
- **FR-042**: Expiry reminder emails MUST be sent 7 days and 1 day before expiry to the token's user and the requester.
- **FR-043**: A receipt email MUST be sent to the token's user on token creation or connection approval listing the name, scopes, channels and expiry, and a `zuliprc` template whose key is a placeholder; emails MUST NOT contain any secret.

**Visibility and audit**

- **FR-044**: The token's user and requester MUST see their own tokens/connections; administrators MUST see every token and connection in the organization and per user on the user's profile. No screen or API MUST ever return a secret, previous secret, signing secret or poll secret after it was first shown.
- **FR-045**: Each token MUST have an Activity view showing created, requested, approved, claimed, scopes/channels changed, rotation destination changed, rotated, delivery succeeded/failed, revoked (each with acting user and time), and endpoint usage sampled to at most one entry per endpoint per token per hour with IP address, kept 90 days.
- **FR-046**: Security-relevant lifecycle events (created, approved, scopes/channels widened, rotation destination changed, revoked, revoked by deactivation/password change) MUST also be recorded in the organization's audit log; routine automatic rotations and deliveries MUST NOT be.
- **FR-047**: Revoked and disconnected tokens MUST be removed from live lists (connections immediately, other tokens after 30 days), but their lifecycle history MUST be retained per FR-046 independently of the token's removal.
- **FR-048**: The product metrics in the PRD (tokens per organization, share of API traffic on tokens vs Full access keys, approval rate and time-to-approve, rotation success rate) MUST be collectable.

### Key Entities *(include if feature involves data)*

- **API token**: A named credential in one organization belonging to one user (human or bot). Kind: personal, bot or connection. Holds scopes, optional channel list, expiry, created/last-used times, hashed current secret (and hashed previous secret with its end time during rotation), last 4 characters, optional rotation interval, rotation destination and signing secret, and for connections the requester and approver.
- **Connection request**: An app's proposal for a token, identified by an unguessable ID, holding app name, scopes, channels, expiry, rotation destination, hashed poll secret, a version that changes on every update, requester (once bound), status (pending, needs approval, approved, declined, claimed, expired), approver, the connection it updates (if any), and the issued token.
- **Token activity event**: One entry in a token's history: event type, acting user, IP, endpoint, time. Usage entries are sampled and kept 90 days; lifecycle entries also go to the organization audit log (FR-046).
- **Organization settings**: token-creation group, connection-approver group, maximum token lifetime.
- **Full access key**: The existing per-user API key, unchanged, displayed under this name.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped, channel-limited, expiring token and have a script using it in under 2 minutes.
- **SC-002**: A user can connect an app, from opening the connect link to the app holding its token, in under 30 seconds and with one click when no approval is needed.
- **SC-003**: In automated tests covering every endpoint that returns message, channel, file or user data, a channel-limited token never receives data about other channels or direct messages (0 leaks), including real-time events registered without a narrow.
- **SC-004**: In automated tests, a token can never perform an action its user cannot (0 escalations), including through elevated connections, requester actions, and update requests.
- **SC-005**: Revocation, expiry and deactivation stop a token from working on the very next request (0 successful requests after the event).
- **SC-006**: Automatic rotation with a working destination causes 0 failed requests for an integration that picks up the new secret within 24 hours.
- **SC-007**: 100% of existing Full access key clients (mobile, terminal, integrations) keep working with no changes, verified by the existing test suite passing unchanged.
- **SC-008**: Per-request authentication overhead of a token is low enough that API latency is not noticeably different from a Full access key (within 5% at the median).
- **SC-009**: Within 3 months of GA, support tickets asking for read-only, channel-limited or expiring keys fall by at least 50%, and at least 30% of organizations making API calls with human users' keys have created at least one token.
- **SC-010**: Median time from "Ask an administrator" to approval or decline is under 1 business day at design partners.

## Assumptions

### Decisions on the PRD's open questions

- Rotation intervals below 1 day are not supported in the beta (range is 1–90 days).
- The mobile apps hand off to the browser for the connect screen; no in-app connect screen in the beta.
- The UI uses "Connected apps".
- "Send messages" is not split into channels vs direct messages for the beta; channel limits already exclude DMs for tokens that need that.

### Security-driven decisions that differ from the PRD

These resolve places where the PRD as written would let a token or a person obtain more access than intended. Each should be confirmed with the PM and engineering leads during planning.

- **Rotation delivery goes through the outgoing proxy (PRD §7.4 differs).** The PRD sends deliveries directly from the server, follows redirects, and shows the destination's response body after a test delivery. Together that would let anyone who can set a destination (any token's user, or any app via its request) make the Zulip server send requests into its own internal network and read the answers (server-side request forgery), e.g. cloud metadata endpoints. Decision: deliveries use the standard outgoing-request path; internal destinations (Brightwater's `10.20.0.0/16`, Oakridge's in-cluster service) work only when the server operator allow-lists them; redirects are not followed; test delivery shows status and success/failure only. On Zulip Cloud, only public https destinations are possible.
- **Requesters cannot control elevated tokens (PRD §5.3.7, §5.4.4, §9 differ).** For elevated connections the token's user is the approver. The PRD lets the requester rotate (receiving the secret), change channels and set the rotation destination, which would give a member a credential acting as an administrator with settings the administrator never approved. Decision: the requester may view, rename and disconnect only; everything else is limited to the token's user.
- **Approvers can only grant access they have (PRD §5.3.5 clarified).** An administrator not subscribed to a private channel cannot approve a request for it.
- **Approval is bound to the reviewed version (PRD §4.4 clarified).** Otherwise an app could add scopes or channels between the moment a person reviews the request and the moment they click Connect/Approve.
- **Update requests for existing connections require the connection's current secret (PRD §4.4 clarified).** The PRD's unauthenticated request with `connection_id` would let anyone propose expanding someone else's connection; and since the token acts as its user, updates are approved by the token's user.
- **No secrets in email (PRD §11 differs).** A ready-to-paste `zuliprc` with the secret in an email contradicts G4 ("shown once") and leaves the secret in mail systems. The receipt contains a `zuliprc` with a placeholder key.
- **Lifecycle history outlives the token (PRD §12 differs).** Deleting all activity with the token would erase the record of who approved and used it, contradicting G6. Security-relevant lifecycle events also go to the organization audit log; high-volume automatic rotations and usage samples do not.
- **Immediate effect instead of a 60-second cache window (PRD §7.5 clarified).** Any lookup cache must be invalidated on revocation, deactivation, password change, and scope/channel changes so FR-009 holds.
- **Server-side channel enforcement for real-time events and all data endpoints (PRD §7.3 clarified).** The PRD relies on client libraries narrowing their event queue; a leaked token used with any other client would otherwise receive everything.
- **Tokens cannot manage credentials (not in PRD).** Without this, a narrowly scoped token could mint a broader token, regenerate or fetch the Full access key, or change the password.
- **Deactivating a requester revokes the connections they requested (not in PRD).** The requester controls the app that holds the token.
- **Unauthenticated endpoints are rate-limited and app names are untrusted (not in PRD).** Connection requests and claims are rate-limited; app names are shown as unverified plain text to limit phishing via the connect screen and Notification Bot DMs.

### Other assumptions

- Expiry is required for personal tokens in the UI; "no expiry" is available only when the organization has no maximum lifetime. A connection request without an expiry gets no expiry unless the organization's maximum applies.
- When the maximum lifetime is lowered, existing tokens' expiries are shortened to fit.
- Bots' tokens follow the same rules as personal tokens, with the bot as the token's user; the bot owner manages them.
- The rotation hook and Activity tab are available to the token's user and, read-only, to administrators; administrators can revoke but not edit other users' tokens.
- Updated python-zulip-api (0.10) and zulip-js (0.6) releases are a dependency for automatic client-side narrowing and token-aware setup, but not for security.
- No data migration is needed; existing API keys are untouched.
- Help center and API documentation are updated as part of the feature, including the API changelog and feature level.
