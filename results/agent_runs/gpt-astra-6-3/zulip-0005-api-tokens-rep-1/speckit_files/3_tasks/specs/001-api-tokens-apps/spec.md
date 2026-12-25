# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Existing checkout (no branch hook configured)
**Created**: 2026-12-24
**Status**: Draft
**Input**: API Tokens & Connected Apps PRD approved 2026-12-04

Give each integration independently revocable access to just the operations and channels it needs. Existing clients can continue using their current keys.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a contractor or bot limited access (Priority: P1)

A project lead gives an external reporting tool temporary read access to two project channels. A bot owner gives CI permission to post in builds.

**Why this priority**: Independent credentials limit exposure without forcing other integrations to change.

**Independent Test**: Use accounts with access to three channels and direct messages. Compare each credential with its account's existing key.

**Acceptance Scenarios**:

1. **Given** a member creates the reporting token, **When** they save it, **Then** they can copy it or download a working zuliprc once and later identify it by name and last four characters.
2. **Given** the contractor has no account, **When** the tool searches and follows live updates, **Then** only the two channels appear and posting fails.
3. **Given** the CI token, **When** CI posts to builds, **Then** the bot appears as sender and reading history or posting elsewhere fails.
4. **Given** the contract ends, **When** the expiry instant arrives, **Then** reports stop receiving data and unrelated integrations continue.

### User Story 2 - Connect an app with informed consent (Priority: P1)

A member opens a dashboard's link and either connects it directly or asks an authorized colleague to sponsor access.

**Why this priority**: People need to understand whose permissions the app will exercise before granting access.

**Independent Test**: Connect a read-only dashboard, then repeat with a private channel accessible only to an approver.

**Acceptance Scenarios**:

1. **Given** a signed-in eligible member can grant everything shown, **When** they select Connect, **Then** the app receives its credential on the next claim without manual copying.
2. **Given** a grant marked Needs approval, **When** the member selects Ask an administrator, **Then** every approver receives a review link and the app keeps waiting.
3. **Given** an eligible reviewer approves, **When** the app claims access, **Then** it acts as that reviewer, both people see the connection and approver attribution, and the requester receives a decision message.
4. **Given** the app adds posting while a review is open, **When** someone submits the earlier decision, **Then** they must review the revised proposal before issuance. Declining leaves the app without new access.
5. **Given** an existing connection, **When** its owner approves additional access for the same app, **Then** the original secret works with the new grant and no duplicate appears.

### User Story 3 - Control access during staff changes (Priority: P1)

An administrator inventories integrations, reviews activity and coordinates replacements when someone leaves.

**Why this priority**: Offboarding must stop access while preserving enough information to restore service.

**Independent Test**: Inspect two users' credentials from organization settings, revoke one and deactivate its owner.

**Acceptance Scenarios**:

1. **Given** a used token, **When** an administrator opens Activity from the profile, **Then** they see who authorized it and sampled operations, times and source addresses without seeing secrets.
2. **Given** several integrations, **When** one is disconnected, **Then** it disappears for both participants and all its credentials stop working independently of the others.
3. **Given** deactivation, **When** an administrator reviews the former user's profile, **Then** they can identify affected integrations for handoff and none can continue acting as that user.

### User Story 4 - Rotate without interruption (Priority: P2)

An operator schedules replacement credentials in a secret store and checks delivery before relying on it.

**Why this priority**: Automated renewal removes recurring manual work once access boundaries are established.

**Independent Test**: Exercise one successful and one failing scheduled delivery through the overlap period.

**Acceptance Scenarios**:

1. **Given** an authorized destination, **When** the operator sends a test, **Then** they see the response status and sanitized body and no working token changes hands.
2. **Given** successful rotation, **When** processes switch within 24 hours, **Then** both versions work until the cutoff and only the replacement works afterward.
3. **Given** persistent failure, **When** retries finish, **Then** the owner receives a warning with the cutoff and recovery instructions.

### Edge Cases

- Simultaneous creations at the last available slot yield one success. Concurrent claims disclose a new secret only once.
- Losing channel membership or removing a channel immediately restricts existing live feeds, including queued results. An empty selection never grants unrestricted access.
- An expired proposal, wrong organization, invalid claim proof or forwarded review link confers no authority. Private channel details remain hidden from unauthorized viewers.
- Revocation during rotation cancels outstanding deliveries and invalidates both versions. A late retry cannot restore a superseded credential.
- A move across the channel boundary fails in either direction. A file shared solely outside the grant remains inaccessible even by direct link.

## Requirements *(mandatory)*

### Functional Requirements

#### Issuance and access

- **FR-001**: Server operators can disable the feature, enabled by default. Disabling suspends issuance, connections, use and delivery while preserving revocation and existing full access keys.
- **FR-002**: Administrators select who can create tokens and connect apps (default Members). Owners select approvers (default Administrators). Guests cannot create or connect during beta regardless of group membership.
- **FR-003**: Settings → Personal → API tokens & apps offers New token for oneself or an owned bot. Enforce 50 active credentials per human and 10 per bot including connections. Each belongs to one account in one organization.
- **FR-004**: Require a nonblank name of at most 60 characters and at least one explicitly selected scope. Offer optional channels, automatic rotation and expiry in 7, 30, 90 or 365 days or on a chosen date. Show the exact cutoff and time zone.
- **FR-005**: Administrators can cap lifetime at 30, 90, 180 or 365 days (default unlimited). Apply the cap to creation, approval and expiry edits. Rotation never extends lifetime.
- **FR-006**: Show a new manually issued secret once with Copy and Download zuliprc. Lists show only its last four characters. Lost secrets require rotation. Exclude credentials from activity, logs, notifications and later retrieval.
- **FR-007**: Accept scoped credentials wherever keys work today, including account email authentication and incoming webhooks. Check organization, account identity and active status. Treat expired, revoked and rotated-out secrets like incorrect keys. Let integrations inspect their own name, scopes, allowed channels and expiry.
- **FR-008**: For every operation require both the corresponding scope below and the account's current permission. Deny unmapped operations except inspection of the credential itself. Scoped credentials cannot issue or administer credentials. Attribute messages, edits, receipts and ordinary organization audit actions to the token's account.

| Scope | Permitted actions |
| --- | --- |
| messages:read | Read messages and history, search and follow live events |
| messages:send | Send messages, add reactions and upload files |
| messages:manage | Edit, move and delete messages |
| channels:read | List channels, subscribers and topics |
| channels:manage | Create channels, change settings and subscriptions |
| users:read | View users, profiles and presence |
| users:manage | Deactivate or reactivate users, change roles and groups |
| organization:manage | Change organization settings, custom emoji, linkifiers and playgrounds |
| uploads:read | Download uploaded files |

- **FR-009**: Validate every selected channel against the account at grant time. Enforce limits on individual lookups, history, search, matches, message actions, channel information, file access and live updates regardless of client filters. Exclude direct messages. Check both source and destination. Prevent channel creation under a channel limit. Apply reductions by the next request or event delivery.

#### Consent and management

- **FR-010**: Anyone can propose an organization-specific app with name, scopes, optional channels, expiry and rotation destination. Return a request identifier, private polling credential and shareable connect link. The link alone grants no access. Require sign-in and show the app, plain-language powers, channels, expiry, destination and acting account before consent.
- **FR-011**: Bind the requester on eligible signed-in opening. Permit Connect only for grants within their authority. Otherwise mark missing permissions Needs approval and offer Ask an administrator. Notification Bot sends every approver a direct review link to Organization settings → API tokens & apps → Requests.
- **FR-012**: Show requester and full proposal to authorized reviewers. Allow requester or reviewer to decline. Recheck reviewer authority and every requested permission at approval, allowing a shorter expiry. Self-approval uses the requester account. Delegated approval uses the approver account and records both identities. Notify the requester of either review outcome by direct message.
- **FR-013**: Only the proposing app with its polling credential can revise scopes and channels while pending or awaiting review. Update all review surfaces and require fresh consent to the exact revision. Pending requests expire 24 hours after submission regardless of edits.
- **FR-014**: Authenticated polling reports pending until approval, delivers the new token once on the next valid claim, then reports claimed. Report declined or expired without disclosure. Never release a revoked or expired grant.
- **FR-015**: An app proving control of its existing connection can request expansion by identifying that connection. Show proposed changes and require fresh account-holder approval. Preserve identity, secret and expiry, report success without redisclosing the secret and leave prior access unchanged on refusal or timeout.
- **FR-016**: Account holders and current bot owners can list, rename, change channels and expiry, configure rotation, rotate and revoke their credentials. Both requester and account holder see Connected apps with approver attribution and can rename, initiate rotation, edit delivery settings, test and disconnect. Require account-holder consent for delegated changes that widen access, extend duration or redirect secrets. Only the approved recipient receives replacements.

#### Delivery and lifecycle

- **FR-017**: Offer manual replacement and automatic rotation every 1–90 whole days with a secure HTTPS destination. Start scheduled rotation within ten minutes of its due time. Keep the previous secret valid for 24 hours at most, subject to expiry and revocation.
- **FR-018**: Show a per-token signing secret once at activation. Send verifiable signed deliveries containing token identity, name, replacement secret, expiry and previous cutoff. Support operator-authorized internal stores. Validate every destination including redirects against operator policy. Limit delivery attempts to ten seconds each.
- **FR-019**: Wherever destinations are editable, offer Send test delivery under the same destination rules with sample data. Show status and a bounded, sanitized response or failure reason. Retry failed real deliveries five times at increasing intervals over two hours. After exhaustion notify the account holder by Notification Bot direct message.
- **FR-020**: Administrators and owners can inspect and revoke any organization token or connection from organization settings and user profiles. Password change or deactivation immediately revokes every token belonging to that account. Disconnect revokes access and removes the connection from all live lists. Reactivation never restores revoked credentials.
- **FR-021**: Email the account holder a creation or approval receipt with name, scopes, channels, expiry and zuliprc setup template. Email distinct account holder and requester seven days and one day before expiry when those milestones occur. Route bot notices to the owner. Leave weekly digests unchanged.
- **FR-022**: Activity shows requests, creation, approval, claim, scope changes, rotation, delivery successes and failures, revocation and use with time, actor, source address and operation where applicable. Sample use once per operation per token per hour for 90 days. Show last use accurate to a minute. Keep lifecycle history separate from ordinary organization audit activity.
- **FR-023**: Remove inactive items from live lists. Delete disconnected connections and their activity immediately and other revoked records with activity after 30 days. Preserve a separate handoff summary on deactivation as described below.
- **FR-024**: Measure creations per organization, scoped versus full-key traffic share, approval rate and elapsed time from request to approval, and successful rotations as a fraction of attempted rotations.
- **FR-025**: Preserve existing keys without migration, mobile and terminal login, bots and integrations. Regenerating a human or bot Full access key changes only that key. At general availability use Full access key in settings and recommend scoped credentials for new integrations.

### Key Entities *(include if feature involves data)*

- **Token** belongs to a human or bot and carries a grant, display suffix, lifetime, usage and rotation state.
- **Connection** associates an app's token with its requester and approving account.
- **Connection request** records the proposed grant, revisions, decision, claim state and optional existing connection.
- **Organization policy** determines creation, approval and lifetime limits.
- **Activity entry** describes one lifecycle event or sampled use and its attribution.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 9 of 10 first-time participants create a working two-channel reporting credential within three minutes and correctly identify its limits.
- **SC-002**: In acceptance trials, zero out-of-grant messages or actions succeed across search, direct access and live feeds, including after permission loss.
- **SC-003**: Every eligible signed-in self-connection takes one approval click and zero copied keys. All delegated trials identify the correct acting account and deliver at most one initial secret.
- **SC-004**: Across 30 daily successful rotations, integrations switching within the overlap experience zero interruptions and every old credential fails at cutoff.
- **SC-005**: In a simulated departure, administrators identify all affected integrations within five minutes. No revoked credential works on its next use.
- **SC-006**: All existing mobile, terminal, bot and webhook compatibility scenarios pass without configuration changes.

## Assumptions

- Beta uses browser handoff on mobile, the name Connected apps, a one-day minimum rotation interval and a single sending scope. Channel limits exclude direct messages even with sending permission.
- Omitted expiry means no expiry unless capped. Measure caps from issuance and apply changed policy prospectively to new grants and expiry edits. Date-only expiry starts at midnight in the displayed creator time zone.
- One-time disclosure takes precedence over a reusable emailed key. Receipts contain a blank key field. A delegated requester can initiate replacement but cannot obtain the approver's secret or redirect it without consent. App-proposed hooks require explicit review before activation.
- Internal delivery requires operator authorization, including each redirect. Test responses omit sensitive content. These limits qualify the PRD's unrestricted delivery and response display.
- For offboarding, retain only affected names and responsible people on the administrator profile for 30 days, separate from deleted connection activity. Requester departure alone does not revoke an approver-owned grant.
- Depends on existing account, group, channel, notification and audit behavior and compatible clients for automatic live channel selection. Beta targets Cloud and Server 12.0-beta1 on 2027-03-15, with general availability on 2027-05-24. Usability thresholds are proposed acceptance targets.
- Excludes an app directory, cross-organization authorization, replacement login flows, topic or message grants and retirement of existing keys.
