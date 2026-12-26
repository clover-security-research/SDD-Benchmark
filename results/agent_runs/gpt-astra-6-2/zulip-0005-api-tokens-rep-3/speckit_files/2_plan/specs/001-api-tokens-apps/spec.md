# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Detached checkout  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: API Tokens & Connected Apps PRD, approved for build on 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a script just the access it needs (Priority: P1)

A Kestrel project lead gives a contractor's reporting tool read access to two project channels until the contract ends. The contractor needs no Zulip account. An Oakridge bot owner can use the same flow to give CI permission to post in builds.

**Why this priority**: A separate credential lets the lead end one integration without interrupting others.

**Independent Test**: Create the two-channel token in personal settings, download its configuration and run a report against past and incoming messages.

**Acceptance Scenarios**:

1. **Given** messages in both project channels, a third channel and a direct conversation, **when** the tool searches or subscribes to live updates, **then** it sees only authorized messages from the two project channels.
2. **Given** the read-only credential, **when** the tool tries to post in a project channel, **then** Zulip refuses and no message appears.
3. **Given** a bot's send-only builds token, **when** CI posts to builds, **then** the bot appears as sender. Posting elsewhere fails.
4. **Given** two independently issued tokens, **when** the contractor's token expires, **then** its next request fails and the other integration continues.

### User Story 2 - Connect an app in the browser (Priority: P1)

A member follows a dashboard's connect link, checks the requested access and connects it without handling a secret.

**Why this priority**: Consent gives the app its own identifiable, independently revocable connection.

**Independent Test**: Start a request, open its link while signed out, sign in, approve and have the dashboard claim twice.

**Acceptance Scenarios**:

1. **Given** an unapproved request, **when** the app checks its status, **then** it sees pending and has no access.
2. **Given** a signed-in eligible member who can grant everything displayed, **when** they select Connect, **then** the app's next claim receives one credential and later claims report claimed.
3. **Given** a connected dashboard, **when** it requests permission to post, **then** it remains read-only until a fresh approval for that connection. Its existing secret works with the expanded grant afterward.

### User Story 3 - Refer a request to an approver (Priority: P1)

At Meridian a requester can ask IT to connect an incident dashboard even though the requester cannot read the private incidents channel.

**Why this priority**: The person responsible for granting additional access must see and authorize it.

**Independent Test**: Review the same private-channel proposal as requester and as an eligible approver with access to that channel.

**Acceptance Scenarios**:

1. **Given** a channel outside the requester's access, **when** they choose Ask an administrator, **then** all approvers receive a Notification Bot review link and the app still sees pending.
2. **Given** an app that changes a pending proposal, **when** an approver opens Requests, **then** the latest scopes and channels are visible. Approval from an older screen requires another review.
3. **Given** approval, **when** the app claims, **then** it acts as the approver within the displayed grant. Both people see the connection and who approved it. On decline the requester receives the decision and the app receives no credential.

### User Story 4 - Rotate a running integration (Priority: P2)

Brightwater configures a 30-day rotation into its secret store so its dashboard can reload credentials without an outage.

**Why this priority**: Once integrations are live, scheduled delivery removes a recurring manual handoff.

**Independent Test**: Test delivery to a configured destination, advance to a scheduled rotation and exercise both credentials across the overlap boundary.

**Acceptance Scenarios**:

1. **Given** an authorized editor, **when** they test a hook, **then** they see the destination's status and response body from a sample delivery and the live credential still works.
2. **Given** successful scheduled delivery, **when** the dashboard reloads, **then** the new secret works and the previous secret stops working at the end of 24 hours.
3. **Given** a destination that remains unavailable, **when** retries are exhausted, **then** the token's user gets a Notification Bot direct message and Activity records the failure.

### User Story 5 - Account for access when someone leaves (Priority: P2)

An administrator inventories the departing person's integrations, identifies services to reconnect and checks when credentials last ran.

**Why this priority**: Administrators need both immediate termination of access and enough information to arrange continuity.

**Independent Test**: Use two users' credentials, deactivate one user and inspect their profile and the organization inventory.

**Acceptance Scenarios**:

1. **Given** recent calls to two operations, **when** an administrator opens Activity, **then** they can identify each operation, source address and time for that token.
2. **Given** deactivation, **when** an integration next uses either current or overlapping credentials belonging to that user, **then** authentication fails immediately. The administrator can identify affected integrations from the profile.
3. **Given** a live connection shared by requester and approver, **when** either disconnects it, **then** access ends and it disappears from both lists.

### Edge Cases

- A missing channel restriction permits ordinary account access within scope. An explicitly empty list grants access to zero channels. Removing the last channel must never widen access.
- Concurrent creations at the account limit admit only the remaining number of tokens. Concurrent claims return the secret to exactly one caller.
- Loss of private-channel access affects the next read and subsequent live deliveries, including queues opened earlier. A broader subscription requested by a client cannot widen the grant.
- Decline, expiry and revocation take precedence over pending claims or rotation retries. Rotation cannot extend the token's expiry.
- A review link identifies the proposal. Possession of the link alone conveys neither authority to approve nor the ability to claim.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Settings → Personal → API tokens & apps must let eligible users list, create, rename, rotate and revoke their personal tokens and manage tokens for bots they own. Each active credential counts against its token user's limit of 50 for a human or 10 for a bot, including connected apps.
- **FR-002** — New token must collect a name of 1–60 characters, selected scopes, optional channels, expiry and optional rotation. Offer 7, 30, 90 or 365 days and a custom date, bounded by organization policy. Creation offers Copy and Download zuliprc once. Lists show only the last four secret characters. Loss requires rotation.
- **FR-003** — Every token acts as exactly one active human or bot in one organization. Each operation requires both its declared scope and the token user's current permission. Operations without a declared scope deny scoped tokens. Message authorship, edits, receipts and organization audit entries identify the token's user.
- **FR-004** — Present the following independently selectable grants in plain language when creating or approving access.

| Scope | Permitted activity, subject to current permissions and channel limits |
| --- | --- |
| `messages:read` | Read individual messages and history, search and receive real-time message events |
| `messages:send` | Send messages, add reactions and upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels, change channel settings and subscriptions |
| `users:read` | List users, profiles and presence |
| `users:manage` | Deactivate and reactivate users, change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download uploaded files |

- **FR-005** — A channel list may include only channels accessible to the token's user at issue. Enforce it for message lists, individual messages, history, narrow matches, search, sends, reactions, edits, moves, attachment access and live events. Exclude DMs. A move requires both channels to be permitted. Removing a channel takes effect on the next request. A token can inspect its own name, scopes, allowed channel IDs and expiry. Existing bot callbacks must receive the permitted stream without code changes.
- **FR-006** — Accept a secret comprising `zt_` followed by 40 random base62 characters anywhere a legacy key is accepted, including Basic authentication with the user's email and incoming webhook credentials. Expired, revoked and rotated-out secrets receive the same 401 and `INVALID_API_KEY` result as an incorrect key. Preserve existing key authentication, regeneration, mobile, terminal and integration behavior. Human and bot key regeneration affect only the Full access key, which retains all scopes.
- **FR-007** — Anyone may propose an app connection within one organization with an app name (1–60 characters), scopes, optional channels, expiry and rotation destination. Return a request identifier, private polling secret and organization-specific connect link. The link leads through sign-in if needed and shows the app name, plain-language grants, channels, expiry and proposed destination before consent.
- **FR-008** — The app may use its polling secret to revise scopes and channels while pending or awaiting approval. Both review surfaces must reflect the latest proposal. Approval binds to exactly the version reviewed. An outstanding proposal expires 24 hours after creation even if edited.
- **FR-009** — An eligible requester can Connect if able to grant all requested access. Otherwise mark each excess grant Needs approval and offer Ask an administrator. Notification Bot sends every approver a review link. Organization settings → API tokens & apps → Requests must show app, requester and requested access. The requester may decline. An eligible approver may decline or approve within their own permissions and shorten the expiry. Notify the requester of the outcome.
- **FR-010** — Self-approval issues a token belonging to the requester. Escalated approval issues one belonging to the approver, preserving requester and approver identities. Claims require the polling secret. Return pending until approved, the secret on the first successful claim, and claimed thereafter. Declined and expired requests report their terminal state.
- **FR-011** — Both requester and token user can see, rename, rotate and disconnect a connection. Show the approver's name for escalated grants. Expansion requires a new request tied to that connection and consent to the resulting grant. Preserve the existing secret. Ordinary edits may narrow channels, adjust expiry within policy or configure rotation. They must not grant additional access beyond consent.
- **FR-012** — Authorized editors may enable automatic rotation every 1–90 whole days and configure an HTTPS hook, including a destination proposed by the app during setup. Show a per-token signing secret once when rotation is enabled. Check for due rotations at least every ten minutes. Manual rotation returns a fresh secret once. Only the immediately previous secret remains usable for up to 24 hours.
- **FR-013** — Deliver the token ID, name, new secret, expiry and previous-secret deadline to the configured destination. Recipients can verify the delivery using the per-token signing secret and the X-Zulip-Signature HMAC-SHA256 signature. Support operator-authorized internal secret stores and redirects to authorized HTTPS destinations. Apply a ten-second delivery timeout. Retry failed deliveries five times with backoff over two hours and notify the token user after final failure. Send test delivery uses the same delivery rules, a sample token, and reports status code and response body wherever the destination is editable.
- **FR-014** — Administrators and owners can list all organization tokens and connections, inspect activity from organization settings and the user's profile, and revoke any of them. Token users and connection requesters can revoke their own visible credentials. Disconnect deletes the connection and its activity immediately. Other revoked tokens leave live lists immediately and are deleted with activity after 30 days. Password change or deactivation immediately revokes every scoped token belonging to that user.
- **FR-015** — Administrators control the creation group (default Members) and maximum lifetime (default none, or 30, 90, 180 or 365 days). Owners control the approval group (default Administrators). Guests cannot create or connect in beta regardless of group settings. Operators can disable scoped tokens and connections server-wide. The default is enabled.
- **FR-016** — Email the token user a creation or approval receipt with name, scopes, channels, expiry and zuliprc configuration. Email both token user and requester seven days and one day before expiry, once per distinct recipient per reminder. Keep the weekly digest unchanged.
- **FR-017** — Activity records creation, request, approval, claim, scope changes, rotation, delivery success or failure, revocation and sampled use. Identify actor, time, source address and operation where applicable. Sample one use per token and endpoint per hour and retain use samples for 90 days unless the token is deleted earlier. Last-used time has one-minute resolution. Keep lifecycle events in token Activity. Continue recording auditable actions performed using the token in the organization audit log.
- **FR-018** — Report tokens created per organization, scoped versus Full access key traffic share, connection approval rate and elapsed time to approval, and rotation success rate.

### Key Entities

- **Token** — A named personal, bot or connection credential with one organization and acting user, approved scopes and optional channels, creation, expiry and last-use times, display suffix, rotation schedule and delivery destination.
- **Connection request** — An organization's time-limited proposal from an app. It tracks the current terms, requester, decision maker, status and resulting token or existing connection to update.
- **Connected app** — The approved relationship visible to the requester and acting user, backed by one token. The requester may be a different person from the account whose permissions authorize the app.
- **Token activity** — A dated lifecycle or usage record attached to a token. A scheduled rotation has no human actor.
- **Organization policy** — The creation and approval groups and maximum lifetime that govern grants in that organization.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — In the contractor scenario, the report includes messages from both approved channels and zero messages from DMs or other channels across historical and live views. After expiry, zero calls succeed.
- **SC-002** — A signed-in eligible member connects a within-permission app with one approval click and zero credential transfers by hand. In the referred scenario both participants can identify the approver and independently disconnect the app.
- **SC-003** — A dashboard switching credentials within the 24-hour overlap misses zero scheduled reads due to rotation. The previous credential fails at the overlap deadline.
- **SC-004** — For every test account deactivated, the administrator can identify affected integrations at deactivation and observe zero successful subsequent uses of that account's tokens.
- **SC-005** — Existing mobile, terminal, bot and incoming webhook integration acceptance scenarios pass with zero credential migrations.
- **SC-006** — At the partner check-in, one representative from each of the four partners can explain which account the app will act as, what it can do and when access ends after reading the consent screen.

## Assumptions

- Beta uses whole-day rotation, a browser handoff on mobile, the label **Connected apps**, and one **messages:send** scope. Channel restrictions determine whether a sender can address DMs.
- The shown-once promise takes precedence over emailing a reusable secret. The receipt includes a zuliprc with a key placeholder. The complete credential-bearing file is available only at issuance.
- Without a lifetime cap, an omitted connection expiry means no expiry. Custom dates expire at the start of the selected day in the creator's displayed time zone. Display the exact deadline at consent. A new lifetime cap applies to new grants and expiry edits. Rotation preserves the original deadline.
- Approval of an expansion must preserve the existing token user and stay within that account's rights. The app must demonstrate control of the existing connection. Changing a hook on a delegated connection requires the token user's consent to the new recipient before delivering a live secret there.
- Internal destinations require operator authorization for that organization, including each redirect target. Test delivery applies identical destination restrictions. This preserves self-hosted private-store delivery while keeping the test facility scoped to intended recipients.
- For deactivation, retain profile metadata for affected integrations during the 30-day revoked-token window. Explicit disconnect uses the immediate-deletion rule. A former requester's deactivation does not change ownership of a token issued to an active approver.
- Rollout depends on Python 0.10 and JavaScript 0.6 bindings supporting automatic channel selection. Targets are the January 19, 2027 partner review, February 8 internal dogfood and bindings release, March 15 Cloud and Server 12.0-beta1 beta, and May 24 GA with Full access key naming and scoped-token guidance for new integrations.
- Scope excludes a public app directory, cross-organization authorization provider, replacement session or mobile login, per-topic or per-message grants, and legacy key removal.
