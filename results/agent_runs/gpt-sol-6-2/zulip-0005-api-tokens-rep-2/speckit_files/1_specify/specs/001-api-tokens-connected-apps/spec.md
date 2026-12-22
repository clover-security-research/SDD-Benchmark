# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: API Tokens & Connected Apps PRD, approved for build on 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Issue a scoped credential (Priority: P1)

A member gives a reporting tool temporary access to two project channels. A bot owner gives their CI bot permission to post to its build channel.

**Why this priority** — Teams can reduce the permissions of existing integrations without disrupting other clients.

**Independent Test** — Create a read-only contractor token and a send-only bot token, then exercise permitted and forbidden operations with each.

**Acceptance Scenarios**

1. **Given** an eligible member, **when** they create a token with a name, scopes, channels and expiry, **then** they can copy or download the credential at issuance and see only its last four characters on subsequent visits.
2. **Given** the contractor token, **when** the tool fetches messages or subscribes to live events, **then** it receives only permitted project-channel content. Direct messages, unrelated channels and writes are denied.
3. **Given** a channel-limited CI credential, **when** the bot posts via an incoming webhook, **then** it can post only in the selected channel, subject to the bot's current permissions.

### User Story 2 - Connect and expand an app (Priority: P2)

A member reviews an app's proposed permissions in Zulip and connects it in one click. An approver can grant permissions outside the member's authority using their own account permissions.

**Why this priority** — Apps can receive credentials without users copying them, and teams can route elevated requests to IT.

**Independent Test** — Connect one app directly and another through an approver, then expand the second connection and verify its credential still works.

**Acceptance Scenarios**

1. **Given** an app request within a signed-in member's authority, **when** they click **Connect**, **then** the app can claim its credential once and the connection appears in settings.
2. **Given** a private channel the member cannot access, **when** they ask an administrator, **then** approvers receive a review link. Approval by an eligible person with the required access issues a token acting as that approver, and both parties can see and disconnect the app.
3. **Given** a pending request changes during review, **when** someone tries to approve the earlier version, **then** they must review the updated permissions before approval. A decline notifies the requester and prevents issuance.
4. **Given** an approved connection expansion, **when** the app uses its existing credential, **then** the new permissions apply with the original token identity and secret.

### User Story 3 - Rotate without interrupting integrations (Priority: P3)

A token manager automatically delivers a replacement to an authorized secret store and gives the integration time to switch.

**Why this priority** — Teams can meet routine credential rotation policies while keeping integrations online.

**Independent Test** — Configure a test destination, run test delivery, simulate a due rotation and exercise credentials before and after the overlap.

**Acceptance Scenarios**

1. **Given** a configured authorized destination, **when** a manager sends a test, **then** the interface shows the delivery status and a sanitized result, and no live credential is sent.
2. **Given** a successful scheduled rotation, **when** the integration switches within the 24-hour overlap, **then** both secrets work during the overlap and only the replacement works afterward, subject to expiry and revocation.
3. **Given** a destination that lacks deployment authorization, **when** a manager or app proposes it or a delivery is redirected to it, **then** Zulip makes no delivery to that destination.
4. **Given** persistent delivery failure, **when** five retries are exhausted, **then** Notification Bot alerts the token's user and the manager can see the failure in Activity.

### User Story 4 - Review and revoke credentials (Priority: P3)

An administrator reviews organization credentials and activity, including integrations affected when an account is deactivated.

**Why this priority** — Administrators need to contain credential exposure and identify integrations requiring a new owner.

**Independent Test** — Review a user's credentials, revoke a token, then deactivate the user and verify both access denial and offboarding visibility.

**Acceptance Scenarios**

1. **Given** an administrator viewing organization settings or a user's profile, **when** they open Activity, **then** they see lifecycle actors and sampled usage with timestamps, endpoints and IP addresses.
2. **Given** a token with two valid secrets, **when** it is revoked, the token user changes password or the account is deactivated, **then** both secrets lose access immediately, including to existing event queues.
3. **Given** an active connection, **when** its requester disconnects it, **then** the credential stops working and the connection disappears from both parties' lists.
4. **Given** a legacy client, **when** a scoped credential is issued, rotated or revoked, **then** the client's Full access key continues to work under the existing account rules.

### Edge Cases

- Missing channel restrictions mean ordinary account visibility. An explicitly empty channel list grants access to zero channels and excludes direct messages.
- Channel access lost after issuance, or a channel removed from the token, takes effect on the next request and on subsequent event delivery.
- Requests expire 24 hours after creation, even when edited. Concurrent claim attempts yield the secret to at most one claimant. Incorrect claim credentials and cross-organization requests disclose no connection or token data.
- Approval fails if the approver lacks any requested permission or channel, the token quota is reached, or the requested expiry exceeds policy. The review screen explains the failure.
- Expiry or revocation ends access even during rotation overlap. Test deliveries and retries cannot reactivate a token.
- A subsequent rotation honors the preceding secret's promised overlap while all affected secrets remain subject to token expiry and revocation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Eligible members must be able to create, list, rename, update channel limits and expiry, rotate and revoke their own tokens in **Settings → Personal → API tokens & apps**. Eligible bot owners must have equivalent controls for bots they own. Enforce a maximum of 50 active tokens per human and 10 per bot, including connected apps.
- **FR-002** — Every credential must belong to one user in one organization. Require a name of 1–60 characters and at least one scope. Offer 7, 30, 90 and 365 days or a date, within organization policy. A credential can exercise only permissions granted both by its scopes and by its user's current permissions. Scoped credentials must be denied operations without an assigned scope, except for reading their own token metadata.
- **FR-003** — Accept scoped credentials on existing key-authenticated calls, including incoming webhooks, subject to scoped authorization. Use the token user's identity for downstream attribution and existing organization audit records. Invalid, expired, revoked and rotated-out credentials must produce the existing unauthorized invalid-key result.
- **FR-004** — Show each new credential secret once through the authorized issuance, manual rotation or app claim flow. Support **Copy** and **Download zuliprc** at interactive issuance. Lists show the last four characters. Credential secrets must be absent from receipts, metadata, diagnostics and activity history.
- **FR-005** — A channel-limited credential must enforce its channel list and exclude direct messages for message reads, search, individual messages and history, writes, related operations and live events. Enrollment must accept only channels accessible to the token user. Token self-inspection must expose effective channel limits so supported bindings can subscribe automatically. Zulip must enforce those limits regardless of client behavior.
- **FR-006** — An app must be able to create a proposal without an account using an organization-specific entry point. It receives a request identifier, private claim credential and connect link. The proposal includes an app name of 1–60 characters, scopes and optional channels, expiry and rotation destination. A signed-in eligible member sees these in plain language before deciding. While awaiting consent or approval, the app can revise scopes and channels using its claim credential. The consent screen and review queue show the latest version.
- **FR-007** — Members must be able to connect directly if they can grant the entire request, or use **Ask an administrator** when any requested permission requires approval. Notification Bot sends a review link to each approver. The **Requests** tab shows the app, requester and requested access. The requester can decline their own request. Approvers can approve or decline via review and may choose an expiry within policy. Notification Bot informs the requester of the result.
- **FR-008** — A directly approved app acts as the requester. An elevated app acts as the eligible approver who granted access. Record requester and approver and show the approving person in **Connected apps**. The app can poll for pending status, claim the issued credential once and see a claimed status subsequently. Declined and expired requests must expose terminal status to the app.
- **FR-009** — An app can submit a new request tied to an existing connection to expand its grant. Approval must preserve identity and secret and follow the current consent, authority and channel rules. Both requester and token user can list, rename, rotate and disconnect the app.
- **FR-010** — Authorized managers must be able to enable scheduled rotation every 1–90 whole days with an HTTPS delivery destination. Destinations must be authorized for that organization by the deployment operator, and the same destination authorization applies to app-proposed destinations, retries, tests and redirects. Support operator-approved private destinations on self-hosted deployments. A rotation must deliver the new credential with token identity, name, expiry and prior-secret cutoff, with a verifiable signature using a per-token signing secret shown once when enabled.
- **FR-011** — Automatic rotations must begin within 10 minutes of becoming due. The preceding secret remains valid for up to 24 hours, bounded by expiry and revocation. Deliveries time out after 10 seconds and retry five times over two hours. Exhaustion triggers a Notification Bot DM to the token user. Wherever a manager can edit the destination, they can send a test using synthetic data and see the status code and sanitized diagnostic result.
- **FR-012** — Administrators and owners can list all organization tokens and connections and revoke any of them. Disconnect revokes the token and removes the connection from active lists immediately. Deactivation and password changes revoke all credentials owned by that user immediately. The user profile must identify affected tokens and apps to administrators for offboarding.
- **FR-013** — Administrators can set the token creation group, default Members, and maximum lifetime, default uncapped with 30, 90, 180 and 365 day limits available. Owners can set the approver group, default Administrators. Guests cannot create credentials or connect apps during beta. Operators can disable the feature, which is enabled by default.
- **FR-014** — Email the token user a receipt on issuance or initial app approval with name, permissions, channel limits, expiry and a configuration template with a credential placeholder. Send expiry reminders at seven days and one day before expiry to the token user and, when distinct, the requester, for credentials active at the reminder thresholds.
- **FR-015** — Provide Activity showing creation, request, approval, claim, permission change, rotation, delivery outcome, revocation and sampled usage. Authorized viewers can inspect actors and timestamps and, for usage, endpoint and IP address. Sample usage at most once per endpoint per token per hour, keep usage for up to 90 days, and refresh last-used time at most once per minute. Keep lifecycle activity with the token rather than in the organization audit log.
- **FR-016** — Remove revoked credentials from active lists immediately. Delete disconnected connection records and their Activity after disconnect and delete other revoked records and their Activity after 30 days. Offboarding visibility follows the retention assumption below.
- **FR-017** — Record organization token creation counts, scoped share of authenticated traffic, app approval rate and time to approval, and rotation success rate without including secrets.
- **FR-018** — Existing full-access keys, regeneration, web and mobile login, terminal clients and existing integrations must retain their behavior without credential migration. Regenerating a Full access key affects only that key. At GA, label it **Full access key** and recommend scoped credentials for new integrations. Weekly digest content remains unchanged.

#### Scope catalog

| Scope | Permitted operations, subject to account and channel permissions |
| --- | --- |
| `messages:read` | Read messages and history, search and subscribe to events |
| `messages:send` | Send messages, add reactions and upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels and manage channel settings and subscriptions |
| `users:read` | List users, profiles and presence |
| `users:manage` | Deactivate and reactivate users and manage roles and groups |
| `organization:manage` | Manage organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download files that the credential is authorized to access |

A channel limit also restricts channel metadata, channel administration and file access to the permitted channels. Channel creation requires an unrestricted channel grant. Moving content requires authorization at both ends. Files without a verifiable association to an accessible allowed channel are unavailable to channel-limited credentials.

#### Scope boundaries and rollout

- Connections apply to one organization. A public app directory, cross-organization OAuth, replacement login flows, and per-message or per-topic grants are outside scope.
- Design-partner review is targeted for 2027-01-19. Internal dogfood and supported Python and JavaScript binding releases are targeted for 2027-02-08. Cloud and Server 12.0-beta1 beta is targeted for 2027-03-15, with GA targeted for 2027-05-24.

### Key Entities *(include if feature involves data)*

- **API token** — Named personal, bot or app credential owned by one organization user, with scopes, channel limits, expiry, masked identifier, last use and optional rotation settings.
- **Connection request** — Versioned, time-limited app proposal with requester, requested access, review status, approver and optional existing connection.
- **Connected app** — An issued app grant with one token, its requester and the person whose permissions authorize it.
- **Token activity** — A timestamped lifecycle, delivery or sampled usage record associated with a token.
- **Organization policy** — Creation and approval groups and the maximum lifetime. Deployment policy controls feature availability and authorized delivery destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of beta usability participants create a channel-limited token and configure a test integration on their first attempt within three minutes.
- **SC-002** — In all acceptance cases, credentials are denied out-of-scope operations and channel-limited credentials receive zero direct messages or out-of-list channel content through reads, search or live events.
- **SC-003** — In all approval acceptance cases, an app receives a credential at most once, and approved expansion preserves the existing integration without reconfiguration.
- **SC-004** — In all successful rotation acceptance cases, an integration that switches during the promised overlap has zero interruptions caused by rotation. The prior credential is rejected after 24 hours or earlier expiry or revocation.
- **SC-005** — In all offboarding and revocation acceptance cases, the next attempted use is denied, and administrators can identify the affected integrations after deactivation.
- **SC-006** — All existing authentication compatibility checks pass for mobile, terminal and webhook clients with their original credentials.

## Assumptions

- Beta uses whole-day rotation intervals with a one-day minimum, opens connect links in the browser, labels the list **Connected apps**, and retains one `messages:send` scope. Channel limits exclude direct messages.
- When an app omits credential expiry, default to 90 days or the organization maximum if shorter. Date-only expiry is midnight at the start of the selected date in the issuer's displayed time zone. Lifetime caps apply from issuance and are enforced on creation and expiry edits. Rotation preserves the expiry. Policy changes apply to new or edited expiry grants.
- Requesters must meet the creation policy, including the beta guest restriction. Only authorized app claimants receive the app credential. Expansion keeps the existing token user, who must still be eligible to grant the expanded access at approval. Changing the token user requires a separate connection.
- To reconcile one-time disclosure with the receipt requirement, emailed configuration includes a placeholder. A ready-to-use configuration is available only during interactive issuance.
- Webhook delivery uses deployment-authorized destinations for both live and test delivery, with sanitized diagnostics in place of arbitrary response bodies. Hosted private destinations require a deployment-approved reachable endpoint.
- Manual rotation uses the same overlap as automatic rotation. Expiry and revocation always supersede overlap. Approved but unclaimed credentials can be claimed only before the 24-hour request deadline, after which unused issuance is revoked.
- Explicit disconnect removes the connection and its activity. Account offboarding retains a revoked app entry on the administrator's user profile for 30 days unless explicitly disconnected. The active lists omit these entries.
- Supported binding releases are a rollout dependency for automatically configuring event subscriptions in existing bot code. Scoped authorization and event filtering apply independently of binding support.
- The usability thresholds are proposed beta acceptance targets.
