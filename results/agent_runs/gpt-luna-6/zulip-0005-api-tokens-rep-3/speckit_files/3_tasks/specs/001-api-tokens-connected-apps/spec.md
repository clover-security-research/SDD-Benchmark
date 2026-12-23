# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved PRD — API Tokens & Connected Apps (provided in the request).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a least-privilege token (Priority: P1)

A permitted member or bot owner creates a named token for a script, selects the access it needs, optionally limits it to channels, and sets an expiry. The token is usable only within the selected access and the token owner's current permissions. The owner receives the secret once and can configure their integration without changing their existing credentials.

**Why this priority**: Scoped, expiring credentials address the core security problem and let organizations reduce the impact of leaked or shared credentials.

**Independent Test**: Create a token with read-only access to one channel, verify it can read that channel but cannot post, access another channel or access a direct message, and verify the secret is shown once. Separately verify that a channel-limited token with message-sending access can post only to its allowed channels.

**Acceptance Scenarios**:

1. **Given** a member allowed to create tokens, **When** they create a token with selected scopes, channels and expiry, **Then** they receive a named token whose effective access is no greater than those selections or their own current permissions.
2. **Given** a token limited to channels, **When** its user reads messages, searches, receives live updates or sends a message, **Then** messages and destinations are limited to the selected channels and direct messages are excluded.
3. **Given** a token secret was displayed at creation, **When** its owner later views the token details, **Then** the secret cannot be viewed again and the owner can rotate it instead.
4. **Given** a user's account is deactivated or their password changes, **When** any token belonging to them is used, **Then** it no longer grants access.
5. **Given** a project lead creates a read-only token limited to project channels with an expiry date, **When** a contractor uses it to view project messages, **Then** the contractor sees only those channels' messages and loses access when the token expires.

---

### User Story 2 - Connect an app to an account (Priority: P1)

A user follows an app's connection link, reviews its requested access in Zulip, and approves access they can grant. The app receives its credential after approval, and both the user and credential owner can see and disconnect the connection.

**Why this priority**: Users can authorize integrations without copying their personal key into an app, while retaining visibility and control over the resulting access.

**Independent Test**: Start an app connection request, approve it as a user whose access covers the request, verify the app receives a credential, and then disconnect it and verify the credential stops working.

**Acceptance Scenarios**:

1. **Given** an app has requested access for an organization, **When** a signed-in user opens its connection link, **Then** Zulip shows the app name, requested access, channels and expiry in plain language before approval.
2. **Given** every requested permission is within the user's own access, **When** the user chooses Connect, **Then** the app can claim its credential and the connection appears in the user's Connected apps list.
3. **Given** an app request remains pending, **When** the app changes its requested scopes or channels, **Then** the user or approver sees the latest request details.
4. **Given** an app connection request has not been acted on for 24 hours, **When** it expires, **Then** it can no longer be approved or claimed.
5. **Given** a connected app is disconnected by a user who can manage it, **When** the disconnection completes, **Then** its credential is revoked and the connection disappears from the relevant lists.

---

### User Story 3 - Request administrator approval (Priority: P2)

When an app requests access beyond what the connecting user can grant, the user asks an authorized approver to review the request. An approver can approve or decline it, and both the user and app receive an outcome without restarting the connection flow.

**Why this priority**: Organizations can support integrations requiring organization-level or restricted-channel access while keeping authorization decisions with designated approvers.

**Independent Test**: Submit a request that exceeds the requester's access, verify it is routed to approvers, approve it as an authorized approver, and verify the app receives a credential owned by the approver and the connection is visible to both parties.

**Acceptance Scenarios**:

1. **Given** requested scopes or channels exceed the requester's access, **When** the requester proceeds, **Then** the request is marked as needing approval and authorized approvers are notified.
2. **Given** an approver reviews a pending request, **When** they approve it, **Then** the credential is issued under the approver's access, the requester is recorded as the person who requested the connection, and the app can claim the credential.
3. **Given** an approver or requester declines a pending request, **When** the decision is recorded, **Then** the app does not receive a credential and the requester is notified.
4. **Given** an app needs more access after connecting, **When** it requests additional access for the existing connection and an authorized user approves, **Then** the connection gains the approved access without requiring the app to replace its existing secret.

---

### User Story 4 - Rotate credentials automatically (Priority: P2)

A token or connected app owner configures automatic rotation and, optionally, a secure delivery destination. Zulip issues replacement credentials on schedule, provides a 24-hour overlap for the prior credential, and reports delivery failures so the owner can act.

**Why this priority**: Automated rotation supports organizations that routinely rotate secrets and reduces disruption when credentials are replaced.

**Independent Test**: Configure a one-day rotation with a secure delivery destination, trigger a rotation, verify the new credential is delivered, the old credential works only during the overlap, and a failed delivery is retried and reported.

**Acceptance Scenarios**:

1. **Given** an owner configures automatic rotation from 1 to 90 days, **When** a rotation becomes due, **Then** a new credential is issued and the previous one remains valid for 24 hours before becoming invalid.
2. **Given** a delivery destination is configured, **When** a rotation occurs, **Then** the new credential and its expiry information are delivered securely to that destination.
3. **Given** delivery fails, **When** retries are exhausted, **Then** the token owner receives a direct notification that rotation delivery failed.
4. **Given** an owner configures a delivery destination, **When** they send a test delivery, **Then** they can see the delivery result, including the destination's status and response.

---

### User Story 5 - Oversee organization access (Priority: P2)

An organization administrator reviews active tokens and connected apps, identifies their owners and activity, sets an organization-wide maximum token lifetime, and revokes credentials that should no longer be active.

**Why this priority**: Administrators need organization-wide visibility and controls to meet security policies and respond when a user or integration should lose access.

**Independent Test**: As an administrator, review tokens and connections across users, change the maximum lifetime, inspect an item's activity, and revoke it; verify it immediately stops authenticating.

**Acceptance Scenarios**:

1. **Given** active tokens and connections exist in an organization, **When** an administrator opens organization settings, **Then** they can see each item's name, owner, access, expiry and activity and can revoke it.
2. **Given** an administrator sets a maximum token lifetime, **When** a token is created or updated, **Then** its expiry cannot exceed that organization limit.
3. **Given** an administrator views a user's profile, **When** that user has tokens or connected apps, **Then** the administrator can identify those items and their activity.
4. **Given** a credential is revoked or expires, **When** it is used, **Then** it is rejected; its activity is retained according to the stated retention period and removed when the credential record is cleaned up.

---

### User Story 6 - Keep existing integrations working (Priority: P1)

A user continues using the existing full-access personal key and current mobile, terminal and integration clients while adopting scoped tokens gradually. The existing key remains separately manageable and has all available scopes.

**Why this priority**: Organizations must be able to adopt safer credentials without breaking existing integrations or forcing an immediate migration.

**Independent Test**: Use an existing personal key and existing client flows before and after enabling scoped tokens; verify the key's existing behavior and regeneration remain unchanged.

**Acceptance Scenarios**:

1. **Given** an existing full-access key, **When** it is used or regenerated through its existing flow, **Then** it retains its current behavior and is not changed by creating or revoking scoped tokens.
2. **Given** an existing integration accepts a user's API key, **When** it is configured with a scoped token instead, **Then** it can authenticate through the same supported credential entry points, subject to that token's permissions.
3. **Given** a guest user or a user outside the organization's token-creation group, **When** they attempt to create a token or connect an app, **Then** they cannot do so.

### Edge Cases

- A token whose owner loses access to a channel or permission must immediately lose the corresponding effective access; a channel removed from a token must be excluded on its next use.
- A channel-limited token must not reveal or receive direct messages, even when the token owner can access those messages.
- Requests that exceed the requester's access cannot be self-approved; only an authorized approver with the needed access can approve them.
- Requests and claims made after a request expires, is declined, or has already been claimed must not issue another credential.
- A token at its active-token limit cannot be supplemented by creating an additional active token; the limits are 50 per human user and 10 per bot.
- An expiry selection beyond the organization's maximum must be capped or rejected with a clear explanation; the resulting expiry must not exceed that maximum.
- If a rotation destination is not secure or cannot be reached, no secret is exposed through an insecure delivery, retries follow the specified policy, and the owner is notified after final failure.
- During the 24-hour rotation overlap, both the current and previous secrets are accepted; after that period, only the current secret is accepted.
- Deactivation or password change revokes all tokens owned by that user, including tokens used by connected apps; the organization can identify affected connections and arrange reconnection.
- Revoked and disconnected items are removed from active lists immediately; their records and associated activity are cleaned up according to the specified retention rules.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow members in the organization's token-creation group to create personal tokens for themselves and bot owners to create tokens for bots they own. Guests MUST NOT create tokens or connect apps during beta.
- **FR-002**: The system MUST enforce active-token limits of 50 per human user and 10 per bot.
- **FR-003**: The system MUST let a token creator give a token a name of up to 60 characters, select one or more documented access scopes, optionally select allowed channels, and choose an expiry of 7, 30, 90 or 365 days or a specific date.
- **FR-004**: The system MUST cap token expiry at the organization's maximum lifetime when one is configured. Administrators MUST be able to choose no maximum or a maximum of 30, 90, 180 or 365 days.
- **FR-005**: The system MUST ensure a token grants only its selected scopes and only the permissions its owner currently has.
- **FR-006**: The system MUST restrict a channel-limited token's message reading, search, history, live updates and message sending to its selected channels, and MUST exclude direct messages.
- **FR-007**: The system MUST ensure selected channels are accessible to the token owner when selected and MUST apply channel removals on the next token use.
- **FR-008**: The system MUST show a newly created or rotated token secret only once. Token details shown later MUST identify the token without exposing its secret; a lost secret MUST be replaceable through rotation.
- **FR-009**: The system MUST let an authorized token owner or connection requester rename a token or connection, change its channel limits and expiry within organization policy, update rotation settings, and manually rotate its secret.
- **FR-010**: The system MUST accept scoped token credentials anywhere a user's existing API key is accepted, including existing API authentication and incoming webhook use, while enforcing the token's access limits.
- **FR-011**: The system MUST let a user with permission to create tokens start an app connection request for an organization without supplying a personal API key, and MUST provide the app a link to the approval experience.
- **FR-012**: Before a user approves an app, the system MUST show the app name, requested scopes, channels and expiry in plain language.
- **FR-013**: The system MUST allow a user to approve a request themselves only when all requested scopes and channels are within their permissions. It MUST allow an authorized approver to approve requests that require access the requester does not have.
- **FR-014**: When an approver approves elevated access, the system MUST associate the resulting token with the approver and record the requester separately. Both the requester and token owner MUST be able to see and manage the connection according to their permissions.
- **FR-015**: The system MUST notify authorized approvers of requests requiring approval and notify the requester when a request is approved or declined.
- **FR-016**: Pending app requests MUST be editable by the requesting app, expire after 24 hours, and show the latest requested scopes and channels to reviewers. Apps MUST be able to request additional access for an existing connection without replacing its current secret when the request is approved.
- **FR-017**: The system MUST allow the app to claim its credential after approval, and MUST prevent credentials from being claimed more than once or after a request is declined or expired.
- **FR-018**: The system MUST allow the token owner, connection requester and organization administrators to revoke tokens they are authorized to manage. Disconnecting a connected app MUST revoke its token and remove the connection from active lists.
- **FR-019**: Deactivating a user or changing their password MUST revoke every token belonging to that user immediately. Administrators MUST be able to identify affected tokens and connections from the user's profile.
- **FR-020**: The system MUST let an owner enable automatic rotation from 1 to 90 days for a token or connection. When due, it MUST issue a new secret and keep the previous secret valid for 24 hours.
- **FR-021**: The system MUST require HTTPS delivery destinations for rotation hooks, deliver replacement secrets and expiry details with an authenticity check, and show the signing secret only once when rotation delivery is enabled. It MUST retry failed deliveries five times over two hours and notify the token owner if all retries fail. Owners MUST be able to send a test delivery and view its status and response.
- **FR-022**: The system MUST record token and connection lifecycle activity, including the actors who created, requested, approved, claimed, changed, rotated or revoked an item; delivery results; and sampled usage with its time, endpoint and IP address. Token owners, connection requesters and administrators MUST be able to review relevant activity. Sampled usage activity MUST be retained for 90 days.
- **FR-023**: Organization administrators MUST be able to see all tokens and connections still retained by the organization, their owners, permissions, expiry and activity; revoke active ones; and review a user's tokens and connections from that user's profile.
- **FR-024**: The system MUST send the token owner a connection receipt upon personal-token creation or connection approval, containing the name, access, channels, expiry and ready-to-use setup details. It MUST send expiry reminders 7 days and 1 day before expiry to the token owner and, where applicable, the connection requester.
- **FR-025**: Revoked and disconnected tokens MUST be removed from active views immediately. Disconnected connection records MUST be deleted after disconnect; other revoked-token records and their activity MUST be deleted after 30 days.
- **FR-026**: The existing full-access personal key, its regeneration flow, bot key regeneration, mobile apps, terminal client and existing integrations MUST continue working without changes. The full-access key MUST retain all scopes; at general availability the interface MUST identify it as the Full access key.
- **FR-027**: The system MUST support access scopes for reading message history and search and receiving live message updates; sending messages, reactions and files; editing, moving and deleting messages; listing channels, subscribers and topics; managing channels and subscriptions; viewing user profiles and presence; managing users, roles and groups; changing organization settings, emoji, linkifiers and playgrounds; and downloading uploaded files. The Full access key MUST include all listed access.
- **FR-028**: An administrator MUST be able to configure which organization members may create tokens, and an owner MUST be able to configure which members may approve app connections. The default creator group MUST be Members and the default approver group MUST be Administrators.
- **FR-029**: The system MUST allow an organization administrator or owner to see the identity of the person who requested and the person who approved an app connection.
- **FR-030**: A server operator MUST be able to disable token and connected-app functionality for the server; it MUST be enabled by default.
- **FR-031**: The system MUST track the number of tokens created per organization, the share of API usage from scoped tokens versus Full access keys, app-connection approval rate and time to approval, and automatic-rotation delivery success rate.

### Key Entities *(include if feature involves data)*

- **Token**: A named credential associated with one human or bot owner, with selected access, optional channel limits, expiry, rotation settings and lifecycle state.
- **Connected app**: An app authorized for an organization through a user or administrator decision, with a requester, token owner, granted access, lifecycle state and activity.
- **Connection request**: A time-limited proposal from an app containing its name and requested access, which can be updated while pending and approved or declined by an eligible person.
- **Token activity**: A time-stamped record of token creation, use, access changes, approvals, rotation, delivery outcomes and revocation, with the relevant actor and request context.
- **Organization token policy**: Organization-level rules defining who may create tokens, who may approve app connections and the maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of requests made with a scoped token are limited to its selected scopes and the token owner's current permissions.
- **SC-002**: 100% of message reads, searches, live updates and sends made with a channel-limited token are restricted to its allowed channels, with no direct messages exposed.
- **SC-003**: Users can create a personal token and copy or download its setup details in under 3 minutes, without support assistance.
- **SC-004**: At least 90% of app connection requests that are within the user's permissions are completed by the user without administrator intervention.
- **SC-005**: 100% of approved elevated app connections identify both the requester and approver, and the app can retrieve the approved credential without restarting its request.
- **SC-006**: 100% of expired, revoked and rotated-out credentials stop working after their defined validity period; during rotation, the previous credential remains valid for exactly the 24-hour overlap.
- **SC-007**: Administrators can locate a user's active tokens and connected apps, review their activity and revoke any of them in under 2 minutes.
- **SC-008**: Existing full-access keys and clients continue to work without requiring changes when scoped tokens are introduced.

## Assumptions

- The feature is available per organization; a public app directory and cross-organization third-party app authorization are outside this feature.
- App authorization uses a browser-based connect experience, including when the request begins in a mobile app; a native in-app approval flow is not included in this release.
- Automatic rotation intervals shorter than one day are not supported; the minimum interval is one day.
- The interface uses “Connected apps” for app connections.
- The messages:send scope includes direct messages when a token has no channel limit; a channel-limited token cannot read or send direct messages.
- The existing authentication and organization membership model determines the identity, account status and current permissions of a token owner.
- Tokens are personal or bot credentials whose actions are attributed to their token owner. An elevated app connection is owned by the approving administrator, while the requester remains separately identifiable.
- The Full access key remains available and unchanged as a credential.
- The interface label “Full access key” is introduced at general availability, consistent with the PRD rollout.
- Rotation delivery destinations must use HTTPS. Delivery uses the customer's configured destination, and the owner can test delivery before relying on automatic rotation.
- The PRD's lifecycle retention applies: sampled usage activity is kept 90 days; revoked non-connection tokens are removed after 30 days; disconnected connection records are removed immediately.
- Expiry reminders are sent at 7 days and 1 day before expiry, when those reminders fall before the token expires.
- Because the PRD does not specify numeric usability targets, the three-minute token setup, 90% self-service connection and two-minute administrator review targets in Success Criteria are proposed acceptance thresholds for planning.
