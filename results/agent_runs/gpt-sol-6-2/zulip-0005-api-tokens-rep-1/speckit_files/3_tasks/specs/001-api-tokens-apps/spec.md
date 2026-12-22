# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Detached checkout at `3ed5a54415`  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved API Tokens & Connected Apps PRD, design review 2026-12-04

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a script or bot limited access (Priority: P1)

An eligible member creates an expiring token for a script or a bot they own so losing one credential does not disrupt other integrations.

**Independent Test** — Create a read-only token for two channels and use it in a reporting tool.

**Acceptance Scenarios**

1. **Given** an eligible member, **when** they choose a name, scopes, channels and expiry in **Settings → Personal → API tokens & apps**, **then** they can copy the secret or download a usable `zuliprc` from the creation screen. Subsequent views show only the final four characters.
2. **Given** the reporting token, **when** it fetches history, searches, or listens for live messages, **then** it sees only authorized messages in the two channels. Sending messages, reading direct messages, and fetching messages outside those channels are denied.
3. **Given** a bot owner and a bot token with send access limited to **#builds**, **when** the bot posts, **then** the message appears as the bot in **#builds** and attempts to post elsewhere are denied.

### User Story 2 - Connect an app and review new access (Priority: P1)

A member connects an app without handling a secret. Approvers can authorize requests that require access the member lacks.

**Independent Test** — Submit one self-service request and one request requiring approval, then claim the results as the proposing apps.

**Acceptance Scenarios**

1. **Given** a pending proposal, **when** an eligible member opens the link and signs in, **then** Zulip displays the app name, requested scopes in plain language, channels, expiry and any rotation destination. One **Connect** action approves a grant the member can make.
2. **Given** a request requiring more access, **when** the member selects **Ask an administrator**, **then** all approvers receive a Notification Bot direct message with a review link. A qualified approver can approve from **Requests** using their own authority or decline. The requester receives the outcome and an approved connection names its approver.
3. **Given** a polling app, **when** it checks before approval, after approval, and again after claiming, **then** it receives pending, the one-time grant result, and claimed respectively. Declined or expired requests return their terminal state without a credential.
4. **Given** an app updates its proposal before approval, **when** someone tries to approve an older version, **then** Zulip requires review of the latest proposal. An approved expansion of a live connection takes effect with its existing secret and token user.

### User Story 3 - Rotate without interrupting service (Priority: P2)

A token manager schedules rotation and delivers replacement credentials to an authorized secret store.

**Independent Test** — Schedule daily rotation of a test token, verify signed delivery, and check both credentials across the overlap window.

**Acceptance Scenarios**

1. **Given** a rotation destination configured by an authorized editor, **when** the editor chooses **Send test delivery**, **then** Zulip sends a sample without a live credential and shows the status and any response content authorized for display.
2. **Given** a token rotated automatically, **when** the replacement is delivered, **then** both generations work during the 24-hour overlap, subject to token expiry and revocation. The previous secret fails at the end of the overlap.
3. **Given** a hook that keeps failing, **when** all five scheduled retries have failed, **then** Notification Bot informs the token user and Activity records the failure.

### User Story 4 - Review and revoke access (Priority: P2)

Administrators can inventory access, investigate activity, and shut down individual credentials or all credentials owned by a departing user.

**Independent Test** — Inspect and revoke seeded tokens and connections as an administrator and observe their authentication and activity outcomes.

**Acceptance Scenarios**

1. **Given** tokens and apps belonging to multiple accounts, **when** an administrator opens organization settings or a user profile, **then** the relevant inventory and Activity are visible with account attribution and without secrets.
2. **Given** a live connection, **when** its requester disconnects it, **then** it disappears from both users' lists and all generations stop working on the next request.
3. **Given** a user with personal tokens and a connection issued in their name, **when** they are deactivated or change their password, **then** every scoped credential issued to that account is revoked. Legacy key behavior follows the existing account lifecycle.

### Edge Cases

- An omitted channel limit allows all channels and direct messages the account can access within its scopes. An empty channel list allows no messages. Removing the final channel preserves the empty restriction.
- Channel removal, membership loss, permission changes, expiry and revocation apply to subsequent requests and existing live queues. Previously queued events outside the current grant are withheld.
- A request expires 24 hours after creation, including where approval occurred but the grant was never claimed. Concurrent claims deliver at most one secret, and a lost claim response requires a new request or authorized rotation.
- An approver who lacks any requested permission cannot approve. An expansion of an existing grant must fit its current token user's authority and requires that user's explicit consent.
- Revocation and expiry supersede pending delivery, retry and overlap. At most one previous secret remains valid. Clearing a destination also cancels its queued deliveries.
- Cross-organization access and invalid claim credentials are rejected without revealing private request, connection or channel metadata.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Allow members in the configured creation group to create personal tokens and tokens for bots they own, with limits of 50 active credentials per human account and 10 per bot, counting connections. Exclude guests from creation and connection in beta.
- **FR-002** — Require a name of up to 60 characters, at least one scope and a finite expiry. Offer 7, 30, 90 and 365 days and a custom date, bounded by organization policy. Default to 30 days or the organization maximum if shorter. Display the exact expiration time before confirmation.
- **FR-003** — Authenticate scoped credentials in existing API-key credential fields, including incoming webhooks. Maintain the user or bot identity for messages, edit history, read receipts and audit records. Wrong, expired, revoked and retired credentials receive the existing invalid-key response. An operation without a scoped grant is denied.
- **FR-004** — Enforce the intersection of the token's scopes, its channel limits, and the user's current permissions. Validate channel eligibility when granting and editing access. Apply limits to history, specific messages, searches, matching queries, live events, sends, edits, moves, reactions and channel-linked uploads and metadata. For a move, both origin and destination must be allowed. Channel-limited clients can learn their own permitted channel IDs for live event registration. Zulip enforces the limits regardless of client behavior.
- **FR-005** — Show secrets once at issuance, authorized manual rotation, or initial app claim as applicable. Show only the final four characters in management views. Keep secrets out of receipts, activity, logs and subsequent reads. Automatic rotation delivers the replacement only to the configured destination.
- **FR-006** — Give token users management of their credentials, bot owners equivalent management of credentials for bots they currently own, and connection requesters visibility plus authority to rename, manually rotate and disconnect their connection. Allow name, channel, expiry and rotation edits within the applicable authority. Direct edits may narrow the grant. Broadening connection access or changing a destination for a delegated connection requires explicit consent from its token user. Administrators and owners can inventory and revoke all organization credentials.
- **FR-007** — Allow an app without a Zulip account to propose a connection in an organization and receive a connect link, identifier and private claim credential. Limit app names to 60 characters. Require the claim credential to poll or edit the proposal. Allow changes to scopes and channels while pending or awaiting approval and show the current proposal on both review surfaces. Apply abuse limits to proposal creation and polling.
- **FR-008** — Require a signed-in eligible requester to approve a request within their authority or submit it to the approver group. Notification Bot messages every approver on submission and the requester on approval or decline. Allow the requester and authorized approvers to decline. Approvals apply to the version reviewed and may override expiry within policy.
- **FR-009** — Issue a self-approved token to the requester and a delegated token to the approving user. Record requester and approver and list the connection for both relevant users. Allow only the proposing app to claim an approved grant, and deliver a newly issued secret at most once. For expansion, require evidence the requesting app controls the existing connection, review and consent for the exact change, and preserve the existing identity and secret. Return approval confirmation for expansion without reissuing the secret.
- **FR-010** — Allow manual rotation and automatic intervals of 1–90 whole days. Manual rotation retires the old secret immediately. Automatic rotation requires an authorized destination and allows a 24-hour overlap. Neither form extends token expiry.
- **FR-011** — Deliver signed rotation notifications containing the token identifier, name, replacement secret, expiry and prior-secret cutoff. Reveal the per-token signing secret once on activation. Attempt five retries with backoff over two hours after delivery failure and notify the token user after the final failure. Record successful and failed deliveries.
- **FR-012** — Accept only authorized HTTPS rotation destinations. Allow organization-isolated private destinations on self-hosted servers only when explicitly authorized by the server operator. Apply the same destination controls to real deliveries, test deliveries and redirects. Require token-user consent to the destination before activating any app-proposed hook. Limit test responses to authorized editors, redact sensitive content, and show only the outcome when body disclosure is unsafe.
- **FR-013** — Revoke all generations on revocation, disconnect, token-user deactivation or password change. Disconnect removes the connection from live lists and purges its activity. Keep other revoked-token activity accessible to authorized administrators for 30 days before deletion. Reactivation leaves revoked credentials invalid.
- **FR-014** — Default creation permission to Members and approval permission to Administrators. Administrators can change creation eligibility and select no maximum lifetime or 30, 90, 180 or 365 days. Owners can change approval eligibility. Apply lifetime policy to issuance and expiry changes. Operators can disable scoped token authentication, creation, claims and deliveries with the feature switch, enabled by default.
- **FR-015** — Email token users a receipt upon token creation or connection approval with name, scope, channels, expiry and credential-free setup information. Email the token user and distinct connection requester seven days and one day before expiration, where those thresholds occur after issuance. Preserve existing weekly digest behavior.
- **FR-016** — Show Activity for each credential to authorized viewers, including organization administrators in organization settings and the user's profile. Record creation, requests, approvals, claims, grant changes, rotations, delivery outcomes and revocation with actor and time. Sample use at most once per endpoint, token and hour, with endpoint and IP, retaining use records for 90 days subject to earlier token cleanup. Keep lifecycle events in token Activity and continue recording ordinary organization audit actions as the token user.
- **FR-017** — Measure tokens created per organization, scoped traffic share, connection approval rate and time to approval, and rotation success rate without recording credentials. Update last-used time at most once per minute per token.
- **FR-018** — Preserve existing legacy keys, mobile login, terminal clients, bots and integrations without credential migration. Legacy key regeneration affects only the legacy key. At GA, label it **Full access key** and recommend scoped tokens for new integrations.

#### Scope catalog

| Scope | Allowed operations within the user's current access |
| --- | --- |
| `messages:read` | Read messages and history, search, receive live message events |
| `messages:send` | Send messages, add reactions, upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels, change channel settings and subscriptions |
| `users:read` | List users, profiles and presence |
| `users:manage` | Deactivate and reactivate users, change roles and groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download accessible uploaded files |

### Key Entities

- **Scoped token** — Organization-bound credential owned by one human or bot, with a name, scopes, optional channel limit, expiry, credential generations, rotation preferences, last-used time and lifecycle state.
- **Connected app** — Scoped token grant associated with an app, its requester, token user and approver when applicable.
- **Connection request** — Organization-bound proposal for a new grant or change to an existing one. Tracks its current terms, requester, review and claim state, and deadline.
- **Rotation delivery** — A test or scheduled delivery with an authorized destination, outcome and retry history.
- **Activity event** — Credential history entry with event type, actor and time, plus call details where applicable.
- **Organization token policy** — Eligibility groups, maximum lifetime and deployment-level feature availability.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of beta usability participants create a usable channel-limited credential in under three minutes on their first attempt.
- **SC-002** — All release acceptance cases for restricted scopes, excluded channels, direct messages, cross-organization access and changed permissions deny unauthorized actions and data.
- **SC-003** — At least 90% of tested users complete self-service connection on the first attempt without copying a credential. All delegated approval cases issue access under the approving account, and all decline cases deliver no credential.
- **SC-004** — Under normal service conditions, a due rotation makes its first delivery attempt within ten minutes. Across a 24-hour overlap test with a healthy destination, the integration continues to authenticate while adopting the replacement.
- **SC-005** — Administrators in beta usability testing identify the responsible account and revoke a given credential in under two minutes in at least 90% of sessions. In every revocation case the next credential use fails, including with a previously valid generation.
- **SC-006** — All existing-key acceptance scenarios for mobile sign-in, terminal clients, bots and incoming integrations work without credential reconfiguration.
- **SC-007** — An organization producing 1,800 rotations in a month can inspect their lifecycle results in token Activity, with zero rotation entries in the ordinary organization audit log.

## Assumptions

- Beta uses whole-day intervals with a one-day minimum, browser-based connection on mobile, the label **Connected apps**, and a single `messages:send` scope. Channel restrictions provide the channel-only sending option.
- Custom expiry dates resolve to the start of that date in the creator's configured time zone, with UTC as fallback. The UI confirms the resolved instant. Policy changes apply prospectively to issuance and expiry edits.
- One-time disclosure governs the receipt. It contains credential-free setup information, while the initial creation screen provides the usable `zuliprc` and the app receives its credential by claim.
- Private hook reachability depends on self-hosted operator authorization. Test and live deliveries share destination restrictions, including after redirects. Delegated connection edits preserve the granting user's control over access and delivery destinations.
- The 24-hour proposal deadline also bounds an unclaimed approval. Expansion needs proof of app control and current token-user consent. Expansion results are credential-free.
- Personal scope changes require a replacement token. Manual rotation retires the prior generation immediately, and automatic rotation requires a delivery destination. Activity for revoked non-connection tokens remains available to administrators during the retention window.
- The deployment targets are internal dogfood and updated Python and JavaScript client releases on 2027-02-08, Cloud and Server 12.0-beta1 on 2027-03-15, and GA on 2027-05-24. The design partner check-in target is 2027-01-19. Updated clients depend on token grant metadata for automatic channel-limited live registration.
- The scope covers organization-specific connections and channel-level access. Public app discovery, cross-organization OAuth, replacement login flows and per-message or per-topic grants are outside the feature scope.
