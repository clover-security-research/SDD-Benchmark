# Feature Specification: API Tokens and Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Provide scoped, channel-limited, expiring API tokens and per-organization app connections, with approval, rotation, administration, and continued support for existing API keys."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a least-privilege token (Priority: P1)

A permitted member or bot owner creates a named token for a script, chooses only the access and channels it needs, sets an expiry, and receives a secret that can be copied once. The token can never grant more than its associated user can currently do.

**Why this priority**: Scoped credentials address the primary security gap while allowing integrations to be separated and revoked individually.

**Independent Test**: Create a token with a limited scope and channel list, use it for allowed and disallowed actions, and verify the allowed action succeeds while disallowed actions and direct-message access fail.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with selected scopes, channels, and an expiry, **Then** the token is created with those limits and its secret is shown once.
2. **Given** a token limited to specific channels, **When** it reads or sends messages, **Then** it can access only those channels and cannot access direct messages.
3. **Given** a token whose user loses access to an action or channel, **When** the token is used afterward, **Then** it cannot perform that action or access that channel.
4. **Given** a user has reached their active-token limit, **When** they try to create another token, **Then** creation is refused with a clear explanation.
5. **Given** a token secret has already been displayed, **When** its owner views token details later, **Then** the secret is not revealed again and the owner can rotate it instead.

---

### User Story 2 - Connect an app (Priority: P1)

An app requests the access it needs for an organization. A signed-in user reviews its name, requested access, channels, and expiry, then connects it. The app receives the credential after approval without asking the user to copy an existing personal key.

**Why this priority**: App connections remove manual key sharing and provide a clear, individually manageable identity for each integration.

**Independent Test**: Start a connection request, complete the in-product approval, and verify that the app receives a credential with the approved access and the user sees the connection in their list.

**Acceptance Scenarios**:

1. **Given** an app has started a connection request, **When** a user opens its connection link and signs in, **Then** they see the app name, requested scopes, channels, and expiry before deciding.
2. **Given** the signed-in user can grant all requested access, **When** they connect the app, **Then** a connection is created for that user and the app can retrieve its credential.
3. **Given** the app asks for access the user cannot grant, **When** the user proceeds, **Then** the request is routed to an eligible approver and the user is told that approval is pending.
4. **Given** an approver approves a request, **When** the app next checks its request, **Then** it receives the credential and the connection is visible to both the requester and the credential owner.
5. **Given** a request remains unresolved for 24 hours, **When** that period elapses, **Then** the request expires and cannot be claimed.
6. **Given** a connection request is still awaiting a decision, **When** the app changes its requested access, **Then** the pending request and approver view show the latest requested access.

---

### User Story 3 - Review and manage organization access (Priority: P1)

An approver handles requests that exceed a requester's access. An organization administrator reviews active tokens and app connections, their owners, access, and activity, and can revoke them.

**Why this priority**: Organizations need to approve exceptional access and maintain a reliable view of credentials that can act within the organization.

**Independent Test**: Submit a request requiring elevated access, approve or decline it as an approver, then locate the resulting request or connection and revoke an active credential as an administrator.

**Acceptance Scenarios**:

1. **Given** an access request needs approval, **When** an approver reviews it, **Then** the app, requester, scopes, and channels are visible and the approver can approve or decline.
2. **Given** an approver approves a request, **When** the decision is recorded, **Then** the requester is notified and the connection identifies the approver and requester.
3. **Given** a request is declined, **When** the requester or app checks its status, **Then** no credential is issued and the requester is notified.
4. **Given** an administrator opens organization token management, **When** they review the inventory, **Then** every active token and connection shows its owner, access limits, expiry, and activity.
5. **Given** an administrator revokes a token or disconnects an app, **When** the next request uses that credential, **Then** it is rejected and the connection no longer appears as active.
6. **Given** an organization administrator sets a maximum token lifetime, **When** a user creates or updates a token, **Then** its expiry cannot exceed that maximum.

---

### User Story 4 - Rotate and expire credentials (Priority: P2)

A token owner configures automatic rotation and, when needed, a secure delivery destination. The integration can adopt its replacement credential while the previous credential remains valid for a short transition period. Tokens stop working at expiry.

**Why this priority**: Rotation and expiry support routine secret-management practices and time-limited access without requiring users to recreate integrations manually.

**Independent Test**: Configure a rotation interval and delivery destination, verify test delivery, observe a rotation and its overlap period, and verify expiry or failed-delivery notification behavior.

**Acceptance Scenarios**:

1. **Given** an owner configures automatic rotation from 1 to 90 days, **When** the interval elapses, **Then** a replacement secret is created and the prior secret remains valid for 24 hours.
2. **Given** a secure delivery destination is configured, **When** rotation occurs, **Then** the replacement secret and its expiry information are delivered to that destination.
3. **Given** delivery fails, **When** all retry attempts are exhausted within two hours, **Then** the token owner receives a notification that rotation delivery failed.
4. **Given** an owner sends a test delivery, **When** the destination responds, **Then** the result includes its response status and body.
5. **Given** a token reaches its expiry or is revoked, **When** it is used afterward, **Then** it is rejected.

---

### User Story 5 - Preserve existing integrations and manage lifecycle (Priority: P1)

Users continue to use their existing full-access API keys and integrations. They can separately inspect, rename, rotate, or revoke new tokens and connections. When a user is deactivated or changes their password, their tokens stop working.

**Why this priority**: The feature must improve credential safety without disrupting existing clients, while ensuring credential lifecycle follows account security changes.

**Independent Test**: Authenticate with an existing API key before and after enabling scoped tokens, then deactivate a token owner or change their password and verify their issued tokens are rejected.

**Acceptance Scenarios**:

1. **Given** an existing API key or integration, **When** scoped tokens are introduced, **Then** the existing key and integration continue to work without reconfiguration.
2. **Given** a user changes their password or is deactivated, **When** a token belonging to that user is used afterward, **Then** it is rejected.
3. **Given** a connected app requests additional access after connection, **When** the additional access is approved, **Then** the existing connection gains that access without requiring the app to replace its credential.
4. **Given** a user or bot has active tokens, **When** an administrator reviews that account, **Then** the associated tokens and connected apps are discoverable.
5. **Given** a token or connection is nearing expiry, **When** it is seven days or one day from expiry, **Then** the token owner and, for a connection, its requester receive an email reminder.
6. **Given** a token is created or a connection is approved, **When** the credential owner receives the receipt, **Then** the email identifies its access, channels, and expiry and includes a ready-to-paste configuration as part of the initial credential delivery.

### Edge Cases

- A request includes a scope, channel, or channel membership that the requester cannot grant; the unavailable access must be clearly identified and require approval.
- A token's user loses access to a channel after token creation; subsequent reads, sends, and real-time message delivery must respect current access.
- An organization lifetime limit is shorter than the requested expiry; the effective expiry must be capped at the organization limit.
- A request is changed, approved, declined, expired, or claimed while the app is polling; only the current valid state may issue a credential, and a credential is issued at most once.
- A rotation delivery fails repeatedly or its destination returns an unsuccessful response; the previous secret remains governed by its stated overlap window and the owner is notified after retries are exhausted.
- A user is both the requester and an approver, or a connection token belongs to an approver; each person must see and manage only the connections allowed by their role and the connection relationship.
- A token is revoked, expires, rotates, or its owner is deactivated while an app is active; subsequent authenticated requests must use only a valid credential.
- Guests attempt to create a token or connect an app; these actions are unavailable during beta.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The organization MUST allow administrators to control which member roles can create tokens and which roles can approve app connections. Guests MUST NOT be able to create tokens or connect apps during beta.
- **FR-002**: A permitted user MUST be able to create a named token for themselves or a bot they own, choosing one or more supported access scopes, optional channels, and an expiry.
- **FR-003**: The system MUST enforce the supported scope catalog: `messages:read` allows reading messages and history, searching, and receiving real-time events; `messages:send` allows sending messages, adding reactions, and uploading files; `messages:manage` allows editing, moving, and deleting messages; `channels:read` allows listing channels, subscribers, and topics; `channels:manage` allows creating channels and changing channel settings and subscriptions; `users:read` allows listing users, profiles, and presence; `users:manage` allows changing user status, roles, and groups; `organization:manage` allows changing organization settings, custom emoji, linkifiers, and playgrounds; and `uploads:read` allows downloading uploaded files.
- **FR-004**: A token MUST grant only its selected scopes and MUST never grant its user more access than that user currently has.
- **FR-005**: A channel-limited token MUST read and send messages only in its selected channels, MUST exclude direct messages, and MUST receive real-time messages only from those channels. A token without a channel limit MUST remain subject to its scopes and user's current access.
- **FR-006**: A token's selected channels MUST be accessible to its user when selected. Removing a channel from a token MUST take effect on the next request.
- **FR-007**: A user MUST be limited to 50 active tokens and a bot to 10 active tokens.
- **FR-008**: Token expiry choices MUST include 7, 30, 90, and 365 days or a selected date. The organization MUST be able to set a maximum lifetime of none, 30, 90, 180, or 365 days, and the effective expiry MUST respect that maximum.
- **FR-009**: A token secret MUST be shown only at creation or rotation. Later views MUST show identifying information without revealing the secret, and owners MUST be able to rotate a lost or exposed secret. Users MUST be able to rename their tokens and update their allowed channels, expiry, and rotation settings.
- **FR-010**: Token credentials MUST be accepted by existing API-key authentication methods, including API calls and incoming webhook use. The legacy full-access key and its regeneration behavior MUST continue to work independently of scoped tokens.
- **FR-011**: An app MUST be able to request an organization connection with an app name, scopes, optional channels, optional expiry, and optional rotation settings, without presenting an existing user's API key.
- **FR-012**: A pending connection request MUST be updateable by the requesting app and MUST expire after 24 hours if unresolved.
- **FR-013**: A signed-in user MUST be able to approve a request when all requested access is within their current permissions. If not, the user MUST be able to ask an eligible approver to decide.
- **FR-014**: Approvers MUST be able to review and approve or decline requests. When approval grants access beyond the requester's permissions, the resulting credential MUST belong to the approver whose access authorizes it, and the requester MUST remain identified on the connection.
- **FR-015**: The app MUST be able to check request status and claim an approved credential. A pending request MUST return a pending outcome, an approved request MUST deliver its credential once, and a later claim MUST report that it has already been claimed.
- **FR-016**: A connected app requesting additional access MUST be able to add approved access to its existing connection without changing the existing secret.
- **FR-017**: The token owner, connection requester, and organization administrators MUST be able to revoke credentials within their permitted access. Disconnecting an app MUST revoke its credential and remove the connection from active lists.
- **FR-018**: Deactivating a user or changing their password MUST revoke all tokens belonging to that user. Administrators MUST be able to find a user's tokens and connected apps.
- **FR-019**: A token owner MUST be able to configure automatic rotation every 1 to 90 days and a secure delivery destination. Rotation MUST keep the previous secret valid for 24 hours and provide a test delivery result.
- **FR-020**: Rotation delivery MUST include the replacement credential and its relevant expiry information, MUST use a signed delivery, and MUST retry failed delivery up to five times over two hours. The token owner MUST be notified if all retries fail.
- **FR-021**: The system MUST notify users by direct message about connection approval needs and approval or decline decisions, email credential owners a creation or connection receipt with a ready-to-paste configuration, email token owners and connection requesters seven-day and one-day expiry reminders, and directly message token owners when rotation delivery retries are exhausted.
- **FR-022**: Token and connection activity MUST show creation, approval, claim, access changes, rotation, delivery outcomes, revocation, and sampled usage, including the acting person, IP address, and endpoint used. Usage activity MUST be sampled to at most one record per endpoint per token per hour and retained for 90 days.
- **FR-023**: Administrators MUST be able to view all active organization tokens and connections, their owners, access, expiry, and activity, and revoke any of them.
- **FR-024**: Revoked and disconnected credentials MUST disappear from active lists. Disconnected credentials and their activity MUST be removed on disconnect; other revoked tokens and their activity MUST be removed after 30 days.
- **FR-025**: The organization MUST be able to disable the feature at the server level. When enabled, existing API keys and integrations MUST continue to authenticate and behave as before.
- **FR-026**: Requests authenticated by a token MUST act as the token's user for user-visible actions and activity, subject to the token's scopes and channel limits.

### Key Entities *(include if feature involves data)*

- **API token**: A named credential associated with one human or bot account, with scopes, optional channel limits, expiry, lifecycle status, and optional rotation settings.
- **Connected app**: An app authorized for an organization through a connection request, associated with a requester and the account whose access authorizes the credential.
- **Connection request**: A time-limited proposal describing an app's requested access and its current decision and claim status.
- **Token activity**: A record of token and connection lifecycle actions and sampled use, visible according to the viewer's permissions.
- **Organization token policy**: The organization's rules for who may create tokens, who may approve connections, maximum credential lifetime, and feature availability.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of users in usability validation can create a scoped token and identify its active limits on their first attempt within three minutes.
- **SC-002**: At least 90% of users can complete an app connection that requires no extra approval within two minutes, excluding time spent signing in.
- **SC-003**: 100% of evaluated requests outside a token's scopes, channel limits, current account permissions, expiry, or active status are denied.
- **SC-004**: 100% of evaluated requests using a valid existing full-access key continue to work without credential migration or integration changes.
- **SC-005**: 100% of approved app requests deliver no more than the approved scopes and channels, and every request requiring extra access is visible to an eligible approver before a credential is issued.
- **SC-006**: Organization administrators can identify the owner, access limits, expiry, and recent activity for every active token and connected app from the organization management view.
- **SC-007**: At least 95% of configured automatic rotations deliver the replacement credential successfully within the configured rotation window; every exhausted delivery failure is reported to the token owner.
- **SC-008**: Within six months of general availability, support requests about scoped or expiring credentials decrease by at least 30% from the prior six-month baseline.

## Assumptions

- The beta uses browser-based connection approval for all clients, including mobile apps; a dedicated in-app connection screen is not required.
- The user-facing term is **Connected apps**.
- The scope `messages:send` allows direct-message sending for tokens without a channel limit, subject to the token user's existing permissions. Channel-limited tokens cannot read or send direct messages.
- Automatic rotation intervals have a minimum of one day; sub-day rotation is excluded from beta.
- A connection request that requests access beyond the connecting user's permissions must be approved by a member of the configured approver group. On approval, the approver is the credential owner as specified in the PRD.
- The organization's maximum lifetime defaults to none, and the existing full-access key remains unchanged and includes all supported scopes.
- The credential receipt is part of initial issuance and includes a ready-to-paste configuration; the secret cannot be retrieved from token details after issuance.
- Success targets not quantified in the PRD are proposed validation targets: 90% first-attempt task completion, 95% successful automatic delivery, and a 30% reduction in relevant support requests within six months of general availability.
- The feature is available only when enabled by the server operator; existing API keys remain supported throughout rollout.
- A public app directory, cross-organization third-party app authorization, replacement of mobile app login, and per-message or per-topic restrictions are outside this feature's scope.
