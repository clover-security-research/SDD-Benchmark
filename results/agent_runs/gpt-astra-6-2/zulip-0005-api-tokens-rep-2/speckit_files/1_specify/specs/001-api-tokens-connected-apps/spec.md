# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Detached checkout; no branch hook configured  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: API Tokens & Connected Apps PRD, approved for build on 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give one integration limited access (Priority: P1)

A Kestrel project lead gives a contractor's reporting tool read access to two project channels until June 30. The contractor can run the tool without a separate Zulip account. A bot owner can similarly give a CI job permission to post to its builds channel.

**Why this priority**: A separate credential lets the owner retire one integration without disrupting others.

**Independent Test**: Configure the reporting tool with the downloaded zuliprc and compare its history, search and live feed with messages sent to both project channels, a third channel and a DM.

**Acceptance Scenarios**:

1. **Given** an eligible lead, **when** they create the named, dated token, **then** they can copy its secret or download its configuration at issuance. Reopening settings shows only its last four characters.
2. **Given** this token, **when** the contractor reads, subscribes or attempts to post, **then** only the two project channels supply messages and all writes are denied.
3. **Given** a send-only bot token, **when** CI posts inside and outside its allowed channel, **then** only the first post succeeds and appears from the bot.
4. **Given** the contractor token expires, **when** the reporting tool next connects, **then** authentication fails and the lead's other integrations continue working.

### User Story 2 - Connect an app in the browser (Priority: P1)

A member follows the app's organization-specific link, reviews what it wants, and connects it in one click after login.

**Why this priority**: Each app receives its own approved credential without asking the member to transfer a key.

**Independent Test**: Start a proposal, follow its link while signed out, sign in, approve, then claim twice.

**Acceptance Scenarios**:

1. **Given** a pending proposal, **when** the member opens it, **then** the review shows the app name, plain-language permissions, channels, delivery destination if supplied, and expiry before consent.
2. **Given** the app polls before and after consent, **when** it presents its claim secret, **then** it sees pending, receives its token once, and subsequently sees claimed.
3. **Given** a connected app asks to add weekly posting, **when** the new request is approved, **then** the existing secret works with the approved additions and the connection is listed once.

### User Story 3 - Ask an authorized colleague to approve (Priority: P2)

A member needs an incident dashboard connected to a private channel they cannot read. They send the request to an approver who can grant the access.

**Why this priority**: Delegated review lets the app serve the organization while keeping the grant attributable to the person authorizing it.

**Independent Test**: Request private-channel access, review as an eligible incident team approver, and inspect the resulting grant as both participants.

**Acceptance Scenarios**:

1. **Given** permission is missing, **when** the requester selects **Ask an administrator**, **then** each approver receives a Notification Bot DM linking to the Requests tab.
2. **Given** the app changes a pending proposal, **when** an approver opens it, **then** they see the latest scope and channel choices. A decision from an outdated review requires review again.
3. **Given** an eligible approver grants the request, **when** the app claims, **then** it receives a token acting as the approver. Both participants see who requested and approved it. The requester's own permissions stay the same.
4. **Given** a decline, **when** the requester checks their DM and the app polls, **then** both learn the decision and no token is issued.

### User Story 4 - Rotate a credential without interrupting work (Priority: P2)

Brightwater's operator arranges delivery to its secret store so running processes can adopt each replacement.

**Why this priority**: Scheduled delivery removes a recurring manual task for integrations with a rotation policy.

**Independent Test**: Test the destination, schedule rotation, and exercise both secrets before and after the handover deadline.

**Acceptance Scenarios**:

1. **Given** a configured destination, **when** the editor tests it, **then** they see the response status and body from a sample delivery containing no working credential.
2. **Given** a successful rotation, **when** one process reloads immediately and another reloads later that day, **then** both run during the overlap. The previous secret fails once the 24 hours elapse.
3. **Given** persistent delivery failure, **when** the retry window closes, **then** the token's user receives a Notification Bot DM identifying the affected integration.

### User Story 5 - Review and retire organization access (Priority: P2)

An administrator reviews which integrations depend on a departing employee and arranges for their teams to reconnect them.

**Why this priority**: Administrators need a complete inventory and an immediate way to end access.

**Independent Test**: Use two accounts with independent credentials, inspect activity, deactivate one account and check each credential and profile.

**Acceptance Scenarios**:

1. **Given** recent usage, **when** an administrator inspects the organization list or a user's profile, **then** they can identify the credential, its user, its permissions, and sampled activity.
2. **Given** a deactivation or password change, **when** any current or overlapping secret belonging to that user is presented, **then** it fails immediately. The administrator can identify affected integrations on the profile during the retention period.
3. **Given** a shared connection, **when** either participant disconnects it or an administrator revokes it, **then** it disappears from both live lists and the app loses access immediately.

### Edge Cases

- Concurrent creates at the quota boundary can consume only the remaining slots. Concurrent claims can return at most one usable secret.
- An omitted channel restriction allows ordinary user access within scope. An explicitly empty selection allows access to zero channels and zero DMs.
- Losing channel membership or narrowing a grant affects subsequent reads and events, including delivery through an already-open queue. Caller-selected filters may only narrow results further.
- Expiry, revocation and user deactivation end the rotation overlap early. Retries for a revoked credential must cease.
- A link opened in another organization, an incorrect claim secret, or an expired proposal grants no access. Revisiting a link cannot replace its recorded requester.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Settings → Personal → API tokens & apps must support creating, listing, renaming, rotating and revoking personal tokens, and managing connected apps. Eligible bot owners may create and manage tokens for their own bots. Limit active tokens, including connections, to 50 per human or 10 per bot.
- **FR-002** — Token and app names must be nonempty and at most 60 characters. Creation must require explicit scopes and offer optional channel limits, 7-, 30-, 90- and 365-day expiry choices, a custom date and optional rotation. Show the effective expiry before issuance. Allow subsequent edits to name, channels, expiry and rotation within the editor's authority.
- **FR-003** — Support all nine grants below. For every operation require its declared grant and the token user's current organization and resource permissions. Deny operations without a grant for scoped credentials, including attempts to acquire a stronger credential. Messages, edit history, receipts and organization audit entries must identify the token's user as the actor.

| Grant | Permitted activity within the user's authority |
| --- | --- |
| `messages:read` | Read messages and history, search and receive live message events |
| `messages:send` | Send messages, add reactions and upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels, edit settings and manage subscriptions |
| `users:read` | List users and read profiles and presence |
| `users:manage` | Deactivate or reactivate users and manage roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download accessible uploaded files |

- **FR-004** — Accept only channels accessible to the token's user at grant time. Enforce channel limits across history, single-message lookup, edit history, search, narrow matches, sending, reactions, moves, attachments and live events. Exclude DMs. Neither message content nor related event or attachment metadata may disclose excluded conversations. Removing a channel takes effect on the next request or event delivery, regardless of client.
- **FR-005** — A credential must use the published format (`zt_` plus 40 random base62 characters) and work with the user's email wherever clients supply an API key, including incoming webhook key parameters. Tokens can inspect their name, grants, allowed channel IDs and expiry. Expired, revoked and superseded secrets receive the same 401 `INVALID_API_KEY` result as an incorrect key.
- **FR-006** — Show a new personal or bot secret only at issuance with **Copy** and **Download zuliprc**. Deliver an app secret only to its authenticated claimant. Later views identify tokens by metadata and last four characters. Recovery requires rotation.
- **FR-007** — Anyone may propose an app connection in a specific organization and receive a request ID, a private polling secret and a browser connect link. The proposal carries the requested grants, optional channels, expiry and rotation destination. Bind the first eligible signed-in requester to it. A proposal alone confers no authority.
- **FR-008** — The app may add or remove channels and grants using its polling secret while pending or awaiting approval. Both review surfaces must show current terms. A pending request expires 24 hours after creation, including while awaiting an approver. Decline and expiry are terminal and distinguishable to the app.
- **FR-009** — Offer **Connect** when the requester can grant everything, otherwise mark missing permissions **Needs approval** and offer **Ask an administrator**. Self-approval issues a token belonging to the requester. Escalated approval requires a designated approver able to grant all requested access and issues a token belonging to that approver. Record requester and approver separately. Approvers may shorten expiry. Requesters and approvers may decline.
- **FR-010** — Notify every approver by DM when review is requested. Organization settings → API tokens & apps → Requests must show the app, requester and exact terms. Notify the requester by DM of the decision. The app's authenticated polls return pending through review, then the new token once, then claimed.
- **FR-011** — For an existing connection, an app may propose additional grants by identifying that connection. Approval updates that same credential, preserving its secret and user. Verify the request belongs to the app and organization. Require the token user's consent for an expansion under their identity. A declined or expired update leaves the prior grant in force.
- **FR-012** — The requester and token's user must both see the connection, its approval attribution and activity. Either can rename, initiate rotation, edit its rotation destination, or disconnect. For delegated connections, releasing a usable replacement to a new recipient or widening access requires the token user's confirmation.
- **FR-013** — Support manual rotation and scheduled rotation every 1–90 whole days. Process due rotations within ten minutes. Automatic rotation requires an HTTPS destination. Each replacement preserves the token identity, grants and expiry. The preceding secret remains usable for up to 24 hours. A manual rotation returns the replacement once to the authorized recipient.
- **FR-014** — Deliver the token ID, name, replacement secret, expiry and previous-secret deadline to the approved destination. Allow the receiver to verify the HMAC-SHA256 signature using a per-token signing secret shown once at enablement. Retry a failed delivery five times with backoff over two hours, delivering the same replacement. After exhaustion notify the token's user by DM.
- **FR-015** — Wherever a destination is editable, offer **Send test delivery** with sample data and show the response status and body as text. Apply the same destination policy, ten-second timeout and delivery behavior to test and live sends. Support operator-authorized internal secret stores and redirects to approved HTTPS destinations.
- **FR-016** — Administrators and owners can inspect and revoke every scoped token or connection in their organization. Either participant can revoke their connection. Disconnect removes the connection and activity immediately. Other revoked tokens retain their activity for 30 days before deletion. Hide inactive items from live lists. Password change or deactivation immediately revokes all credentials in this feature belonging to the affected user.
- **FR-017** — Administrators control the token creation group (default Members) and maximum token lifetime (none by default, or 30, 90, 180 or 365 days). Owners control the approval group (default Administrators). Guests cannot create tokens or connect apps in beta regardless of group membership. Server operators can disable the feature; it defaults to enabled.
- **FR-018** — Email a receipt to the token's user on creation or connection approval with name, scopes, channels, expiry and a zuliprc configuration template. Email the token's user and requester seven days and one day before expiry, once per distinct recipient at each milestone. Keep the weekly digest unchanged.
- **FR-019** — Personal, organization and user-profile Activity views must show authorized viewers creation, request, approval, claim, grant changes, rotation, delivery outcomes, revocation and sampled use, including time, responsible actor where applicable, endpoint and IP for use. Retain at most one use sample per endpoint per token per hour for 90 days, subject to token deletion. Last-used times need minute precision. Keep token lifecycle separate from ordinary organization audit entries for actions performed with tokens.
- **FR-020** — Report tokens created per organization, scoped share of API traffic versus Full access keys, connection approval rate and elapsed time to approval, and rotation delivery success rate.
- **FR-021** — Existing user and bot keys retain full user-authorized access. Their regeneration affects only that full key. Existing mobile, terminal and integration authentication continues without migration. At GA, use **Full access key** in the UI and recommend scoped tokens in guidance for new integrations.

### Key Entities *(include if feature involves data)*

- **API token** — An organization's named credential belonging to one human or bot. It records kind, approved grants, channel selection, creation, expiry, last use, display suffix, rotation settings and any overlap deadline.
- **Connection** — An app's token together with the requester and authorizing user. These relationships determine who acts, receives notifications and sees the connection.
- **Connection request** — An organization-specific proposal and private claim right, with current terms, requester, decision maker, timestamps and optional existing connection. Its states are pending, needs approval, approved, claimed, declined and expired.
- **Token activity** — A dated lifecycle action or sampled use associated with a token, its actor and relevant delivery or usage details.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In the two-channel contractor scenario, all eligible project messages appear in history and live delivery. Zero excluded messages, DMs or files appear, including after channel removal. Zero unauthorized sends succeed.
- **SC-002** — After login, a member connects a conforming app with one approval click and zero copied credentials. Each approved initial request yields exactly one successful claim, including under simultaneous polling.
- **SC-003** — In partner review, a representative from each of the four design partners can identify the acting user, requested actions, channel reach and expiry from a sample review screen without assistance.
- **SC-004** — During a scheduled handover, both processes in Story 4 complete their authorized work throughout the 24-hour overlap. At the deadline zero requests using the old secret succeed.
- **SC-005** — In a mixed inventory of personal, bot and delegated credentials, an administrator identifies every token belonging to a departing user. Zero subsequent requests with those credentials succeed after deactivation.
- **SC-006** — Existing human-key, bot-key, webhook, terminal and mobile compatibility scenarios all pass with scoped tokens enabled and disabled.

## Assumptions

- Beta uses whole-day rotation intervals, opens mobile connect links in the browser, labels the list **Connected apps**, and retains a single messages:send grant. A channel limit excludes DM sends.
- With no organization cap, an omitted expiry means no expiry. With a cap, default to its deadline and reject choices beyond it. Measure lifetime from initial issuance; rotation cannot extend it. A new cap applies on creation, approval or expiry edit. A date-only choice expires at the start of the selected date in the selecting user's time zone; show the resulting instant before confirmation.
- One-time disclosure governs receipts. The emailed zuliprc contains a credential placeholder; the issuance download contains the usable secret. For delegated rotation the requester may initiate the change, but the app or token user receives the credential. An update claim reports approval without redisclosing the existing secret.
- Internal delivery destinations and permitted redirect targets are controlled by the server operator. An app-supplied destination is part of consent. Responses shown for test deliveries are bounded and redact credentials.
- Deactivation immediately disables owned connections. Keep their inactive metadata available on the profile for 30 days for handoff unless explicitly disconnected. A connection acting as a different, active approver continues under that identity when only the requester leaves.
- The operator switch suspends scoped authentication, issuance, claims and scheduled delivery while preserving inventory and administrator revocation. Re-enabling honors original expiry and revocation.
- Dependencies include existing organization membership, channel access, Notification Bot, email delivery and compatible live-event clients. Coordinate Python binding 0.10 and JavaScript binding 0.6 for the February 8, 2027 dogfood. Partner review is January 19. Cloud and Server 12.0-beta1 target March 15, with GA May 24, 2027.
- Scope excludes a public app directory, cross-organization authorization provider, session or mobile login replacement, and per-topic or per-message grants.
