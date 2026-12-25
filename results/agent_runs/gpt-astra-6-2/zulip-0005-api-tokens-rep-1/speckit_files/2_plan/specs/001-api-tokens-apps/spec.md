# Feature Specification: API tokens & connected apps

**Feature Branch**: Existing detached checkout

**Created**: 2026-12-24

**Status**: Draft for planning

**Input**: Approved API Tokens & Connected Apps PRD, design review 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a tool access to a project (Priority: P1)

A Kestrel project lead gives a contractor's reporting tool read access to two project channels until the contract ends. The contractor needs no Zulip account. An Oakridge bot owner uses the same controls to limit CI posting to the builds channel.

**Why this priority**: An integration can be retired independently, and disclosure of one credential exposes only its grant.

**Independent Test**: Set up both tools alongside an existing client using the lead's full access key.

**Acceptance Scenarios**:

1. **Given** two selected project channels, **when** the contractor searches history or follows live updates, **then** only messages in those channels appear, even if the lead also receives DMs.
2. **Given** the CI bot has send access to the builds channel, **when** it posts there, **then** Zulip attributes the message to the bot. Posting elsewhere and reading history both fail.
3. **Given** the contract expires, **when** the reporting tool reconnects, **then** its credential fails and the existing client continues working.

### User Story 2 - Connect an app and review changes (Priority: P1)

A member follows an app's organization-specific link, reviews its access and connects it. The app picks up its credential without asking the member to paste a key.

**Why this priority**: The member needs to see exactly what they are authorizing.

**Independent Test**: Start a dashboard request, change it during setup, approve the displayed version and claim it twice.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor, **when** they open a connect link, **then** login returns them to the app name, plain-language permissions, channels and expiry.
2. **Given** the app changes a pending request, **when** someone attempts approval from the earlier screen, **then** they must review the updated grant. One Connect action approves a current, grantable request.
3. **Given** approval, **when** the app next polls, **then** it receives the secret once. A subsequent claim reports claimed.
4. **Given** an existing connection, **when** its app requests additional access, **then** the old grant applies until approval and the existing secret works with the approved grant afterward.

### User Story 3 - Route a request to an approver (Priority: P1)

A Meridian employee asks IT to authorize a dashboard for a private incident channel.

**Why this priority**: IT can delegate access to the named app while the employee retains their existing account permissions.

**Independent Test**: Request a channel only an approver can access and exercise approval and decline on separate requests.

**Acceptance Scenarios**:

1. **Given** ungrantable access, **when** the employee chooses Ask an administrator, **then** each designated approver receives a Notification Bot DM linking to the request.
2. **Given** an eligible approver reviews the latest grant, **when** they approve, **then** the app acts as that approver. Both people see the connection and the approver's name.
3. **Given** a decline, **when** the app polls, **then** it sees a terminal decision without a credential. The employee receives a decision DM for either outcome.

### User Story 4 - Rotate without interrupting service (Priority: P2)

Brightwater configures its dashboard to pick up a replacement credential from its secret store every 30 days.

**Why this priority**: Operators can move running processes onto a fresh credential without synchronized restarts.

**Independent Test**: Test the destination, complete a scheduled rotation, then simulate a delivery outage.

**Acceptance Scenarios**:

1. **Given** a configured destination, **when** the operator sends a test, **then** they see the response status and body for a sample delivery containing no working token.
2. **Given** successful rotation, **when** two processes use the old and new credentials during the overlap, **then** both work. After 24 hours only the replacement works.
3. **Given** delivery continues to fail, **when** retries finish, **then** the token's user receives a failure DM identifying the affected integration.

### User Story 5 - Review integrations when someone leaves (Priority: P2)

An administrator identifies the integrations a departing employee ran and can tell the team which apps to reconnect.

**Why this priority**: Ownership and recent activity make a broken integration diagnosable.

**Independent Test**: Open a user's profile before and after deactivation and compare the integration inventory with observed access.

**Acceptance Scenarios**:

1. **Given** an active integration, **when** an administrator inspects its Activity tab, **then** they can identify its owner, lifecycle decisions and sampled calls with times and IP addresses.
2. **Given** a deactivated token owner, **when** a tool uses either credential in a rotation overlap, **then** both fail immediately and the administrator can identify the affected integrations during the retention window.

### Edge Cases

- Concurrent creations or approvals at the account limit issue at most the remaining allowance. Concurrent claims disclose the issued secret to one claimant.
- A channel removed from a grant or lost by its user disappears from subsequent reads and deliveries, including on an already registered event queue. An empty channel selection grants access to no channels or DMs.
- Revocation or expiry during rotation ends both credentials immediately. A queued retry cannot reactivate the token.
- Opening a link, possessing a request identifier or polling before consent grants no authority. A request from another organization cannot authorize local access.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Administrators can configure who creates tokens and connects apps (default Members). Owners can configure who approves escalations (default Administrators). Guests cannot create or connect in beta regardless of group membership. A server operator can disable scoped tokens and connections server-wide. The feature defaults to enabled.
- **FR-002** — Settings → Personal → API tokens & apps supports creation, listing, renaming, rotation and revocation for one's own tokens and connections. Eligible bot owners can provision tokens for bots they own. Count active personal, bot or connection grants against the account they run as, up to 50 per human or 10 per bot.
- **FR-003** — Creation requires a name of 1–60 characters and explicit scope selection. Offer optional channel limits and expiry presets of 7, 30, 90 or 365 days or a future date. Administrators can cap lifetime at 30, 90, 180 or 365 days, or leave it uncapped (default). Apply the cap to creation, approvals and expiry edits.
- **FR-004** — At issuance, offer Copy and Download zuliprc for a directly created credential. Use the token user's email and organization's address. A credential has the prefix `zt_` and 40 random base62 characters. Later lists identify it by its last four characters. Lost secrets require rotation.
- **FR-005** — Accept scoped credentials wherever the corresponding existing key is accepted, including email-based HTTP Basic authentication and incoming webhook credentials. Verify the organization, active account, applicable scope and current user permission on every operation. Deny unclassified operations. Expired, revoked and rotated-out credentials produce the same 401 INVALID_API_KEY outcome as an incorrect key.
- **FR-006** — Enforce the following scope catalog. Granting one entry does not implicitly grant another.

| Scope | Authorized activity within the user's current permissions |
| --- | --- |
| `messages:read` | Read messages and edit history, search and receive live message events |
| `messages:send` | Send messages, add reactions and upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, subscribers and topics |
| `channels:manage` | Create channels and change channel settings and subscriptions |
| `users:read` | List users, profiles and presence |
| `users:manage` | Deactivate or reactivate users and change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers and playgrounds |
| `uploads:read` | Download uploaded files |

- **FR-007** — Every selected channel must be accessible to the token's user at grant time. Constrain history, individual messages, edit history, search, narrow matching, sends and live events to the selected channels and exclude DMs. Enforce the limit even for clients that omit a filter. Message mutations, moves, reactions and attachment access must respect the same boundaries. A token can discover its own name, scopes, allowed channel IDs and expiry.
- **FR-008** — Any app can propose an organization-specific connection with its name (1–60 characters), scopes, optional channels, expiry and rotation destination. Return a request identifier, private polling credential and browser connect link. Only the proposing app with its polling credential can amend or claim that request. Scope and channel amendments are allowed while pending or awaiting approval. Both review surfaces show the latest terms. Unapproved requests expire 24 hours after creation.
- **FR-009** — Identify the signed-in requester. Mark each scope or channel they cannot grant as Needs approval. Offer Connect when all are grantable, otherwise Ask an administrator. In Organization settings → API tokens & apps → Requests, approvers can see requester, app and terms, approve with an optional expiry override, or decline. Requesters may decline their own request. An approver must personally be able to grant the entire approved request.
- **FR-010** — Issue a self-approved token as the requester and an escalated token as the approver. Record the requester and approver separately. Messages, edits, read receipts and existing organization audit entries identify the token's user. Polling reports pending while awaiting a decision, releases the credential once upon approval and reports claimed afterward. Declined and expired requests cannot be claimed.
- **FR-011** — A new request naming an existing connection may expand its grant after fresh consent, preserving the secret and connection identity. Bind the request to the existing app and organization. Both requester and token user can see, rename, rotate and disconnect their connection and edit its channels, expiry and rotation settings within the approved authority. Disconnect revokes access and removes the connection from both lists.
- **FR-012** — Support manual rotation and automatic rotation every 1–90 whole days. Check for due rotations at least every ten minutes. Keep only the immediately preceding secret valid for up to 24 hours. Manual rotation returns the new secret once. Rotation preserves ownership, scope, channels and expiry.
- **FR-013** — Token editors can configure an HTTPS rotation destination, including one proposed by an app during consent. Show a per-token signing secret once when enabling rotation. Sign delivery of the token ID, name, new credential, expiry and previous credential cutoff using HMAC-SHA256 in X-Zulip-Signature. On failure retry the same rotation five times with backoff over two hours, then notify the token's user. Test delivery is available wherever destinations are editable and uses the same delivery rules, with a sample payload, ten-second timeout and a safely displayed response status and body.
- **FR-014** — The token user, connection requester and organization administrators may revoke tokens within their respective visibility. Administrators and owners can inventory and revoke every organization token or connection. Password changes and account deactivation immediately revoke all tokens belonging to that account. List the user's integrations on their profile for administrators.
- **FR-015** — Email the token user a receipt on creation or approval with the name, scopes, channels, expiry and zuliprc setup information. Email the token user and requester seven days and one day before expiry, deduplicating recipients. Send approval requests to all approvers and decision DMs to the requester via Notification Bot. Weekly digests remain unchanged.
- **FR-016** — Provide Activity on personal and organization integration pages and via the user's profile. Record creation, request, approval, claim, scope change, rotation, delivery success or failure, revocation and use, with actor where applicable and time. Show endpoint and IP for sampled use, at most one per endpoint per token per hour, retained 90 days. Report last use to minute precision. Keep lifecycle activity separate from the organization's existing action audit log.
- **FR-017** — Live lists exclude revoked integrations. Delete disconnected connections and their activity on disconnect. Delete other revoked tokens and their activity after 30 days. Measure tokens created per organization, scoped versus full-key traffic share, connection approval rate and time to approval, and rotation success rate.
- **FR-018** — Existing keys, key regeneration, mobile login, terminal clients, web sessions and integrations continue working without migration. Regenerating a human or bot full access key affects only that key among its API credentials. At GA use “Full access key” in settings and recommend scoped tokens for new integrations.

### Key Entities

- **API token** — One organization's named grant belonging to one human or bot. Carries its kind, scopes, channel selection, expiry, creation and last-use times, display suffix and rotation settings.
- **Connection request** — An app proposal with a private claim credential, reviewable terms, requester, approver, creation and update times, and pending, needs approval, approved, declined, claimed or expired state.
- **Connected app** — The issued grant linked to the original requester, authorizing user and any subsequent access requests.
- **Token activity** — A dated lifecycle or sampled usage record belonging to a token, visible to its authorized viewers.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Across history, search, direct lookup and live delivery tests, a two-channel contractor token returns zero messages from other channels or DMs. All permitted project messages in the test set are available.
- **SC-002** — A signed-in eligible member connects a grantable app with one approval action and zero manual credential transfers. An escalated request reaches every designated approver and produces exactly one decision and at most one claim.
- **SC-003** — In a scheduled rotation trial a running integration switches credentials with zero interrupted permitted calls during the overlap. The old credential succeeds zero times after the cutoff.
- **SC-004** — In compatibility checks every existing test integration using a full access key continues working through scoped token creation, rotation and revocation without reconfiguration.
- **SC-005** — At the partner review, a representative for each of the four use cases can explain who the app acts as and what it can read or change from the consent or token settings screen. Record misunderstandings against the permission labels before beta.

## Assumptions

- Beta uses whole-day rotation, browser handoff on mobile, the label “Connected apps” and one messages:send scope. Channel restrictions determine whether DMs are possible.
- An omitted expiry uses the organization's cap, or no expiry when uncapped. A date selected as the expiry is the first invalid date, at midnight in the creating user's displayed time zone. A cap change governs new and edited grants. Rotation never extends lifetime.
- One-time disclosure takes precedence over the receipt's request for a ready-to-paste secret. Email includes a zuliprc template with the key field left for the recipient to fill. Only the issuance screen/download or the authorized app claim supplies a working credential.
- Consent covers the destination receiving the credential as well as the app's access. Changes that broaden delegated authority, including redirecting an approver-owned credential to a different destination, require fresh authorization by the token user. Connection expansions must remain grantable by the existing token user.
- Self-hosted operators can authorize private secret-store destinations. Deliveries, tests and redirects must respect the operator's permitted destinations and HTTPS policy at every hop. An app's proposal alone cannot authorize an internal destination.
- Deactivation revokes owned connections without treating that action as an explicit disconnect. Administrators can identify them on the profile during the 30-day revocation retention period.
- Rollout depends on Python and JavaScript bindings discovering allowed channels and selecting matching live updates without bot code changes. Targets are partner review January 19, internal dogfood and binding releases (Python 0.10, JavaScript 0.6) February 8, Cloud and Server 12.0-beta1 March 15, and GA May 24, all in 2027.
- Scope excludes an app directory, cross-organization authorization provider, replacement login flows, per-topic or per-message grants and removal of existing API keys.
