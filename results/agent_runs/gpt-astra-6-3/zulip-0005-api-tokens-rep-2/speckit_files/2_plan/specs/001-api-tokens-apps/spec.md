# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Detached checkout at `3ed5a54415`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved API Tokens & Connected Apps PRD, design review 2026-12-04.

Give each integration independently revocable access limited by purpose, channel and time. Preserve existing clients and make delegated access visible to the people responsible for it.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Limit a script or bot (Priority: P1)

A project lead gives a contractor live read access to two project channels until a deadline. A bot owner gives CI permission to post only in builds.

**Why this priority**: Sharing a full key exposes unrelated conversations and couples independent integrations.

**Independent Test**: Use accounts with additional private channels and direct messages. Exercise both integrations alongside an existing client.

**Acceptance Scenarios**:

1. **Given** an eligible lead, **When** they create a dated read token and download its configuration, **Then** a contractor without a separate account can read both channels and receive live updates, cannot post, and sees no other conversations.
2. **Given** the CI token, **When** it posts in builds, **Then** the bot appears as sender. Posting elsewhere and reading history fail.
3. **Given** two tokens and a legacy key, **When** one token expires or is revoked, **Then** only that integration loses access and reopening settings reveals no secret.

### User Story 2 - Connect and review an app (Priority: P1)

A member connects a dashboard in the browser. An authorized reviewer can sponsor access to a private incident channel.

**Why this priority**: Users need informed consent without copying keys or gaining the reviewer's privileges.

**Independent Test**: Submit separate ordinary and restricted proposals and observe both participants' lists, notifications and app outcomes.

**Acceptance Scenarios**:

1. **Given** a signed-out member, **When** they follow a link, sign in and select Connect for permitted access, **Then** the app receives one credential on its next claim without manual transfer.
2. **Given** a restricted channel, **When** the member selects Ask an administrator, **Then** every reviewer gets a review link. Approval by a reviewer with access creates a connection acting as that reviewer, visible to both parties with approval attribution.
3. **Given** a proposal changed during review, **When** a reviewer submits the earlier decision, **Then** approval waits for review of the latest terms. Declining informs the member and issues nothing.
4. **Given** an existing connection, **When** its authorized expansion is approved, **Then** the same credential gains the approved rights without redisclosure. Declining leaves access unchanged.

### User Story 3 - Rotate without interruption (Priority: P2)

An integration owner schedules delivery to a secret store and checks the destination before relying on it.

**Why this priority**: Regular replacement should require no coordinated shutdown.

**Independent Test**: Observe a successful delivery and a failed delivery through the overlap and retry deadlines.

**Acceptance Scenarios**:

1. **Given** a configured destination, **When** tested, **Then** it receives sample data and the editor sees the safe result without changing credentials.
2. **Given** a scheduled replacement, **When** the integration switches within 24 hours, **Then** it operates continuously and the previous credential stops at the deadline.
3. **Given** persistent delivery failure, **When** retries end, **Then** the owner receives a warning while recovery time remains.

### User Story 4 - Govern and retire integrations (Priority: P1)

Administrators identify dependencies, review activity and stop access when staff leave.

**Why this priority**: Offboarding must end access immediately while allowing teams to identify affected services.

**Independent Test**: Inspect a user's profile before and after deactivation and compare with another user's working integration.

**Acceptance Scenarios**:

1. **Given** recent use, **When** an administrator opens Activity, **Then** they can distinguish lifecycle actors from sampled calls and identify source addresses.
2. **Given** a departing token owner, **When** deactivated, **Then** all their credentials for this feature cease working immediately and the administrator can identify integrations needing reconnection.
3. **Given** a sponsored connection, **When** either participant disconnects it, **Then** both lists lose it and no replacement delivery restores access.

### Edge Cases

- Concurrent creations at the limit admit only the remaining capacity. Concurrent claims yield at most one secret. A lost first response requires rotation or reconnection.
- Removing the final allowed channel leaves no conversation access. Renaming a channel preserves its identity. Recreating a deleted channel does not restore access.
- A narrower client filter may reduce results. An omitted or broader filter cannot expand them. Existing live feeds lose access before the next delivery, including queued content.
- Expiry, revocation and loss of permission override overlap, delayed approval and outstanding deliveries. Repeated rotation invalidates all but the current and immediately preceding secrets.
- A wrong organization, invalid claim proof or unrelated connection reference reveals no protected details and changes nothing.

## Requirements *(mandatory)*

### Functional Requirements

#### Creation and authorization

- **FR-01** Server operators can disable the feature, enabled by default. Disabled organizations cannot issue, connect, rotate or use scoped credentials. Existing keys and login continue working.
- **FR-02** Administrators choose the creation group (Members by default). Only eligible active users may create personal tokens, connect apps or create tokens for bots they own. Guests cannot do so during beta regardless of membership. Owners choose the reviewer group (Administrators by default).
- **FR-03** Settings → Personal → API tokens & apps offers New token, personal and owned bot management, and Connected apps. Require a nonblank name up to 60 characters, one or more recognized scopes, optional accessible channels, expiry choice and optional rotation. Count active connections toward the acting account's limit of 50 for humans or 10 for bots.
- **FR-04** Offer 7, 30, 90 or 365 days and a future date. Administrators may cap lifetime at 30, 90, 180 or 365 days, default uncapped. Enforce the cap from issuance on creation, approval and edits. Rotation never extends expiry.
- **FR-05** Issue a unique secret beginning with `zt_` followed by 40 random base62 characters. Offer Copy and Download zuliprc once at creation. Later lists show only the last four characters. Never include usable secrets in receipts, activity, logs or subsequent views.
- **FR-06** Accept tokens wherever keys work, including account email authentication and incoming webhook URLs. Verify organization, matching identity where supplied and active account. Treat expired, revoked and obsolete secrets exactly like wrong keys. Allow a token to inspect its own name, scopes, allowed channel identities and expiry.
- **FR-07** Every action requires both the relevant grant below and current authority of the single acting account. Deny unclassified actions by default. Scoped access cannot independently mint credentials or change its own grants. Attribute messages, edits, receipts and ordinary organization audit entries to the acting account.

| Scope | Permitted actions |
| --- | --- |
| `messages:read` | Read messages and history, search and receive live message events |
| `messages:send` | Send messages, react and upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels, change settings and subscriptions |
| `users:read` | List users, view profiles and presence |
| `users:manage` | Deactivate or reactivate accounts, change roles and groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download accessible uploaded files |

- **FR-08** Enforce channel limits independently of client behavior across lists, individual messages, history, search, match results, live updates, attachments, reactions, edits, sends and both ends of moves. Exclude direct messages and unrelated channel data. Enforce changes by the next request or delivery. Existing live bot code should work with supported updated clients.
- **FR-09** Preserve legacy keys, mobile and terminal clients, existing integrations and login flows without migration. Regenerating a human or bot legacy key affects only that key. At general availability label it Full access key and recommend scoped tokens for new integrations.

#### Consent and control

- **FR-10** Anyone may propose an app within one organization and receive a request identifier, private polling proof and browser link. Require the same name and scope rules, allow optional channels, expiry and rotation destination. A proposal grants no access. Bind the requester on authenticated opening and prevent reassignment.
- **FR-11** Show app, plain-language rights, channels, effective expiry, acting identity and delivery destination before consent. Offer Connect when all rights are available. Otherwise mark each gap Needs approval and offer Ask an administrator. Notification Bot sends every reviewer a direct message naming requester and app with a review link.
- **FR-12** Organization settings → API tokens & apps → Requests lets reviewers inspect current terms and requester, shorten expiry, approve or decline. Requesters may decline their own requests. Recheck eligibility, capacity and all requested rights at decision time. Self-approval acts as requester. Sponsored approval acts as reviewer and preserves requester and approver separately. Notify requester of either review outcome by direct message.
- **FR-13** Require private polling proof for changes and claims. Allow scope and channel changes while pending or awaiting review, refresh all reviews and require fresh consent to changed terms. Expire undecided proposals 24 hours after creation regardless of edits. Claims report pending until decided, deliver an approved new token once, then report claimed. Declined or expired requests report their terminal outcome without a token.
- **FR-14** An app may identify an existing connection for additional rights. Verify continuity with that app and organization, show the changes and require the acting account's approval under current rules. Preserve identity and secret. Report success without releasing the secret again.
- **FR-15** Acting users, bot owners for their bots and connection requesters can list, rename, edit channels, expiry and rotation settings, rotate, test delivery and revoke their respective integrations, subject to sponsored consent below. Both participants see Connected apps and who approved each. Administrators and owners can inspect and revoke any organization token. Disconnect revokes immediately and removes the connection from every active list.

#### Rotation and lifecycle

- **FR-16** Support manual replacement with one-time disclosure to the authorized recipient and automatic replacement every 1–90 whole days with a secure delivery destination. Start scheduled replacement within ten minutes of its due time. Previous credentials remain valid for 24 hours subject to earlier termination.
- **FR-17** Allow an app to propose a destination and editors to configure one. Require HTTPS and show a per-token signing secret once on enablement. Deliver signed notices containing token identity, name, replacement secret, expiry and previous validity deadline. Support operator-authorized internal stores. Apply the same destination protections to tests, retries and redirects. Never transfer credentials to an unapproved recipient.
- **FR-18** Wherever destinations are editable, offer Send test delivery with synthetic data and show response status and bounded, redacted body or failure reason. Allow ten seconds per attempt. Retry failed real deliveries five times at increasing intervals over two hours using the same replacement. On exhaustion Notification Bot directly messages the acting user.
- **FR-19** Password changes and deactivation immediately revoke all tokens belonging to the affected account, including overlap credentials. Reactivation cannot revive them. Administrators can inspect affected names and ownership on the user's profile for reconnection.
- **FR-20** Email the acting user a creation or approval receipt with name, scopes, channels, expiry and configuration template. Email the acting user and requester seven days and one day before expiry, once per distinct recipient per milestone. Leave weekly digests unchanged.

#### Oversight

- **FR-21** Provide Activity to authorized participants and administrators from personal and organization lists as applicable and to administrators on user profiles. Record requests, creation, decisions, claims, grant changes, rotations, delivery outcomes, revocation and use with time, actor, source address and operation where applicable. Keep lifecycle history separate from normal organization audit records.
- **FR-22** Sample use once per operation per token per hour for 90 days. Show last use to minute precision. Remove revoked items from active lists immediately. Delete disconnected connections immediately and other revoked tokens after 30 days, deleting associated activity with each.
- **FR-23** Measure creations per organization, scoped versus legacy traffic share, approval rate and elapsed time from submission to approval, and successful replacement deliveries as a share of scheduled rotations. Count each reviewed proposal once in approval rates and each rotation once regardless of retries.

### Key Entities

- **Token** belongs to one human or bot in one organization. Its kind, label, grants, channel boundary, lifetime, rotation schedule and last use describe one integration across replacements.
- **Connection request** records a proposal, requester, reviewer, latest terms, deadlines and outcome. It may target an existing connection. An approved connection links the app and both participants to one token.
- **Activity event** describes one lifecycle action or sampled use and follows the token's retention period.
- **Organization policy** identifies eligible creators, reviewers and the lifetime ceiling under the server operator's feature setting.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** At least 9 of 10 representative members create a working channel-limited read token in under three minutes without assistance and correctly identify which conversations it can access.
- **SC-02** All tested forbidden actions and out-of-channel reads, including live updates, are denied. All permitted controls succeed. No access survives revocation or expiry on the next attempt.
- **SC-03** In ten ordinary and ten sponsored connection trials, each approved app receives exactly one credential without copying a key. Every reviewer can identify the acting account and granted channels before deciding.
- **SC-04** Across 30 daily rotations with a reachable store, integrations experience zero failed authorized actions during handover. Every exhausted delivery triggers a warning within two hours and ten minutes of replacement.
- **SC-05** Administrators identify all affected integrations and revoke a selected one within two minutes in at least 9 of 10 offboarding exercises. All existing mobile, terminal, bot and webhook compatibility scenarios pass without reconfiguration.

## Assumptions

- Beta uses browser handoff on mobile, Connected apps terminology, a one-day minimum rotation interval and one send scope. Channel limits exclude direct messages. Public discovery, cross-organization authorization, login replacement, topic or message grants and legacy key retirement are outside scope.
- An omitted expiry means the organization maximum or no expiry if uncapped. A selected date ends access at the start of that date in the displayed creator time zone. Policy reductions govern new grants and subsequent edits. Existing expiries remain unchanged until edited. Missed reminder milestones are skipped.
- One-time disclosure takes precedence over the PRD's ready-to-paste email. Receipts include a zuliprc placeholder. Only the initial authorized recipient gets usable configuration.
- For sponsored connections, requesters can initiate changes and rotation, rename, reduce access or disconnect directly. Releasing a replacement, changing its destination or expanding access or lifetime requires fresh acting-user consent. Requesters never receive the reviewer's credential. A reviewer lacking any requested right must leave approval to another eligible reviewer or decline.
- Internal delivery requires explicit operator authorization. Redirects require renewed destination checks and test results omit sensitive content. These constraints qualify the PRD's unrestricted delivery and response display.
- Deactivation leaves a 30-day administrator-only inventory of affected integration names and owners, separate from deleted connection activity. Voluntary disconnect removes the connection immediately.
- Dependencies include existing organization groups, channel permissions, Notification Bot, email, secure destination availability and updated Python and JavaScript clients for automatic live filtering. Zulip enforces all limits independently.
- Target milestones are partner review on 2027-01-19, internal use and client support on 2027-02-08, Cloud and Server 12.0-beta1 beta on 2027-03-15 and general availability on 2027-05-24. Usability thresholds and trial sizes are proposed acceptance targets.
