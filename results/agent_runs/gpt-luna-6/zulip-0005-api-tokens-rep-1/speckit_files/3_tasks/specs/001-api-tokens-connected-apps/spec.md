# Feature Specification: API Tokens and Connected Apps

**Feature Branch**: `not created (specification-only request)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements for scoped API tokens, connected apps, approval, rotation, and administrator visibility.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a least-privilege token (Priority: P1)

A member or bot owner creates a named token for a script or service, chooses only the permissions it needs, optionally limits it to channels, and sets when it expires. The token is shown once so the user can configure the integration. The existing Full access key remains available for established integrations.

**Why this priority**: Scoped, expiring credentials are the core improvement over the single unrestricted user key and directly address the reported security and support needs.

**Independent Test**: Create a token with read-only access to selected channels, configure a simple integration with it, and verify that allowed reads work while posting, direct-message access, and access to other channels are denied.

**Acceptance Scenarios**:

1. **Given** a user allowed to create tokens, **When** they create a named token with selected scopes, channels, and an expiry, **Then** the token is created with those limits and its secret is shown only at creation.
2. **Given** a channel-limited token, **When** its owner reads or sends messages, **Then** it can read and send only within its allowed channels and cannot access direct messages.
3. **Given** a token user who loses access to a channel, **When** the token is used, **Then** the token does not restore access the user no longer has.
4. **Given** a user at their active-token limit, **When** they try to create another token, **Then** the request is refused with an actionable explanation.
5. **Given** an expired or revoked token, **When** it is used, **Then** it is rejected and no protected action occurs.

---

### User Story 2 - Connect an app to an account (Priority: P1)

A user connects an app by reviewing its requested permissions, channels, and expiry in Zulip, then approving the request. The app receives the credential through its pending connection flow, without the user copying a personal Full access key. The user can later rename, rotate, or disconnect the app.

**Why this priority**: App connections remove manual key sharing and make integrations attributable and individually revocable.

**Independent Test**: Start an app connection request, open its link as a signed-in user, review the request, approve it, and verify that the app receives a working credential and that the connection appears in the user's list.

**Acceptance Scenarios**:

1. **Given** a valid app request for permissions the user can grant, **When** the user reviews and connects it, **Then** the app receives a credential on its next claim and the connection is listed for the user.
2. **Given** a pending request, **When** the app changes requested permissions or channels, **Then** the user and approvers see the latest request details.
3. **Given** an unclaimed request that has been pending for 24 hours, **When** it is used, **Then** it is expired and cannot issue a credential.
4. **Given** a connected app, **When** its requester disconnects it, **Then** its credential stops working and the connection is removed from connected-app lists.
5. **Given** a user connecting an app on a mobile device, **When** they follow the app's connection link, **Then** the connection flow opens in the browser.

---

### User Story 3 - Request administrator approval (Priority: P1)

When an app asks for a permission or channel the connecting user cannot grant, the user sends the request to an approver. An approver reviews the exact request and approves or declines it. On approval, the app receives a credential associated with the approver whose access permits the requested actions, while the requester remains visible as the person who initiated the connection.

**Why this priority**: Organizations need a clear approval route for integrations that require access beyond the installer's own rights, with an auditable owner for the granted access.

**Independent Test**: Request an inaccessible scope or channel, approve it as an authorized approver, and verify that the requester and app receive the appropriate outcome and administrators can identify both requester and token owner.

**Acceptance Scenarios**:

1. **Given** a request containing permissions the user cannot grant, **When** the user selects **Ask an administrator**, **Then** each approver is notified and can review the requester, app, permissions, channels, and expiry.
2. **Given** an authorized approver, **When** they approve a pending request, **Then** the app receives a credential on its next claim, the requester is notified, and the connection identifies both requester and approving token owner.
3. **Given** an authorized approver or requester, **When** they decline a request, **Then** the app does not receive a credential and the requester is notified.
4. **Given** an existing connection requesting additional access, **When** its updated request is approved, **Then** the existing connection gains the approved access without requiring the app to replace its credential.

---

### User Story 4 - Rotate credentials and manage expiry (Priority: P2)

A token owner configures a token to expire and, optionally, to rotate automatically. A rotation can deliver its replacement credential to a secure destination, with a short overlap so running integrations can adopt the new credential. A contractor's channel-limited credential stops working at its agreed expiry.

**Why this priority**: Time limits and rotation support security policies and temporary external access without repeated manual credential sharing.

**Independent Test**: Configure an expiring token and a rotation destination, verify test delivery, then verify a rotation provides a new credential, preserves the old credential only for the overlap period, and honors expiry.

**Acceptance Scenarios**:

1. **Given** a user creating a token, **When** they select an expiry, **Then** the expiry does not exceed the organization's maximum lifetime.
2. **Given** a token configured for automatic rotation, **When** its rotation interval arrives, **Then** a new credential is created, delivered to the configured secure destination, and the prior credential remains valid for 24 hours only.
3. **Given** a secure destination that fails delivery, **When** all five retries over the two-hour retry period fail, **Then** the token owner is notified.
4. **Given** a user editing a rotation destination, **When** they send a test delivery, **Then** they see the destination's response status and body.
5. **Given** a token for an external contractor with a fixed expiry, **When** that expiry is reached, **Then** the token can no longer be used.

---

### User Story 5 - See and control organization credentials (Priority: P2)

An administrator reviews all active tokens and app connections, including who owns them, who requested them, what they can access, and recent activity. Administrators can revoke any credential and set an organization-wide maximum token lifetime. A user's tokens stop working when that user is deactivated or changes their password.

**Why this priority**: Organization-wide visibility and control let administrators respond to staff changes, investigate credential use, and enforce a consistent lifetime policy.

**Independent Test**: As an administrator, locate a token by its owner, inspect its limits and activity, revoke it, and verify it no longer works and is no longer listed as active.

**Acceptance Scenarios**:

1. **Given** an organization administrator, **When** they view API tokens and connected apps, **Then** they can identify each active credential's owner, requester when applicable, permissions, channels, expiry, last use, and activity.
2. **Given** an organization administrator, **When** they revoke a credential, **Then** it stops working and disappears from active-token and connected-app lists.
3. **Given** a user who is deactivated or changes their password, **When** any token belonging to them is subsequently used, **Then** it is rejected.
4. **Given** an organization administrator setting a maximum token lifetime, **When** a user creates or updates a token, **Then** the chosen expiry cannot exceed that maximum.
5. **Given** a token or connection nearing expiry, **When** it reaches seven days and one day before expiry, **Then** the token owner and connection requester receive reminders.

---

### User Story 6 - Keep existing integrations working (Priority: P1)

Users continue to use their existing Full access keys, mobile apps, terminal clients, and integrations as they do today. New scoped tokens can be adopted independently without requiring existing credentials to be migrated or regenerated.

**Why this priority**: The feature must improve credential safety without disrupting current organizations or integrations.

**Independent Test**: Authenticate existing supported clients and integrations with an unchanged Full access key, and verify that their existing behavior is preserved while newly created tokens enforce their own limits.

**Acceptance Scenarios**:

1. **Given** a valid existing Full access key, **When** an existing client uses it, **Then** it continues to work with its current permissions and authentication behavior.
2. **Given** an organization enabling the feature, **When** it has existing users, bots, keys, and integrations, **Then** they remain intact without a migration or forced key regeneration.
3. **Given** an administrator regenerating a Full access key, **When** the operation completes, **Then** only that Full access key is regenerated and independently created tokens are unaffected.

---

### Edge Cases

- A user requests an app connection with a mixture of permissions they can grant and permissions that require approval; the request clearly identifies what needs approval and does not grant a partial credential without an explicit approval outcome.
- A requested channel is inaccessible to the proposed token owner when the token is created or approved; the channel cannot be included in the resulting token.
- A user tries to create more than 50 active personal tokens or a bot owner tries to create more than 10 active bot tokens; the limit is enforced without invalidating existing tokens.
- The organization disables token creation for a user group, or the requester is a guest; those users cannot create tokens or connect apps during the beta.
- A token's user loses membership or permissions after issuance; subsequent use is limited by the user's current access.
- A rotation becomes due near the token's expiry or the organization maximum lifetime; the replacement does not extend access beyond the applicable expiry limit.
- An app claims before approval, claims more than once, or claims after the request expires; it receives a pending state, the already-issued credential only once, or an expired outcome as appropriate, and no duplicate credential is issued.
- A rotation destination is not HTTPS, does not respond, redirects, or returns an error; insecure destinations are rejected, delivery follows the supported redirect behavior, and failed delivery is retried and reported.
- An app requests more access on an existing connection but the request is declined or expires; the existing connection retains only its previously approved access.
- A token is revoked while its previous rotation credential is in the 24-hour overlap; revocation invalidates both current and previous credentials.
- A request or credential is updated at the same time an approver reviews it; the approval must apply to the version the approver actually reviewed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let eligible members create up to 50 active personal tokens and bot owners create up to 10 active tokens for each bot they own.
- **FR-002**: The system MUST let a token owner name a token using at most 60 characters, choose one or more permissions, optionally choose allowed channels, and choose an expiry of 7, 30, 90, or 365 days or a specific date.
- **FR-003**: The system MUST offer the permissions and plain-language meanings in the Scope Catalog below.

#### Scope Catalog

| Permission | Actions it allows |
| --- | --- |
| `messages:read` | Read messages and message history, search messages, and receive new messages as they arrive |
| `messages:send` | Send messages, add reactions, and upload files |
| `messages:manage` | Edit, move, and delete messages |
| `channels:read` | List channels, their subscribers, and their topics |
| `channels:manage` | Create channels and change channel settings and subscriptions |
| `users:read` | List users and view profiles and presence |
| `users:manage` | Deactivate or reactivate users and change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers, and playgrounds |
| `uploads:read` | Download uploaded files |

The Full access key retains its current behavior and includes all permissions in this catalog.

- **FR-004**: A token MUST never grant an action that its token owner cannot currently perform. Its permissions MUST also be limited to the actions granted to that token.
- **FR-005**: A token with an allowed-channel list MUST be limited to those channels for message history, search, message details, live message events, and message sending. It MUST NOT access direct messages, and a message sent using the token MUST be addressed to an allowed channel.
- **FR-006**: A token's allowed channels MUST be accessible to its token owner when selected. Removing a channel from the token MUST take effect on the next use.
- **FR-007**: A token's secret MUST be shown only when it is created, delivered to an app, or explicitly rotated. The owner MUST be able to copy it or download a ready-to-use configuration when it is first shown. A lost secret MUST be replaceable by rotation, not recoverable or displayed again.
- **FR-008**: Scoped tokens MUST work with the existing supported API credential inputs and integration types, including incoming webhook integrations. The existing Full access key, mobile and terminal clients, and integrations MUST continue to work without forced migration or behavior change.
- **FR-009**: The system MUST let an app start an organization-specific connection request without an existing Zulip credential. The request MUST contain an app name of at most 60 characters, requested permissions, optional channels, optional expiry, and optional rotation destination. A connection request MUST be usable only through its accompanying private claim credential.
- **FR-010**: An app request awaiting user or administrator action MUST be updateable by its app, reflect its latest permissions and channels to users and approvers, and expire after 24 hours.
- **FR-011**: A signed-in user MUST be able to approve a request within their access, or ask an authorized administrator to approve it when requested permissions or channels exceed the user's access.
- **FR-012**: When an authorized approver approves a request that exceeds the requester's access, the issued token MUST belong to an approver who can perform the approved actions; the requester MUST remain identifiable as the connection requester.
- **FR-013**: The app MUST receive an approved token through its claim flow. Until approval, claims MUST report that the request is pending; after the token is delivered, later claims MUST report that it has already been claimed.
- **FR-014**: The requester and token owner MUST both be able to see a connected app in their connected-app lists and be able to rename, rotate, and disconnect it. Disconnecting MUST revoke the credential and remove the connection from active lists.
- **FR-015**: An existing app connection MUST be able to request additional permissions or channels. Approval MUST update that connection without requiring the app to replace its existing secret; decline or expiry MUST leave its prior access unchanged.
- **FR-016**: The system MUST allow eligible token owners to set automatic rotation between every 1 and 90 days and an HTTPS rotation destination. Deliveries MUST be signed, and the signing secret MUST be shown once when rotation is enabled.
- **FR-017**: Each automatic rotation MUST issue a replacement credential, retain the previous credential for 24 hours, and deliver the replacement and its expiry details to the configured destination. A revoked or expired token MUST NOT regain validity through rotation.
- **FR-018**: Failed rotation deliveries MUST be retried five times with backoff over two hours. If all retries fail, the token owner MUST receive a direct notification.
- **FR-019**: Users MUST be able to send a test delivery to a configured rotation destination and see its response status and body.
- **FR-020**: The system MUST enforce an organization maximum token lifetime chosen from 30, 90, 180, or 365 days, or no maximum by default. A token expiry MUST NOT exceed that maximum.
- **FR-021**: The token owner, connection requester, and organization administrators MUST be able to revoke credentials they are authorized to see. Organization administrators MUST be able to revoke any organization credential.
- **FR-022**: Deactivating a token owner or changing their password MUST revoke all tokens belonging to that user.
- **FR-023**: The system MUST provide administrators with an organization-wide view of active tokens and app connections, including the token owner, requester, approver when applicable, permissions, channels, expiry, last use, and activity.
- **FR-024**: Users MUST be able to see and manage their own tokens and connections. Administrators MUST be able to see a user's tokens and connections from that user's profile.
- **FR-025**: Activity MUST identify who created, requested, approved, claimed, changed, rotated, used, or revoked a credential, including sampled actions and IP address. Sampled use activity MUST be limited to one entry per action per credential per hour and retained for 90 days.
- **FR-026**: Revoked personal and bot tokens MUST be removed from active lists and deleted after 30 days. Disconnected app credentials MUST be revoked and removed from active lists immediately, with their activity deleted when their connection record is deleted.
- **FR-027**: The system MUST email token owners and connection requesters expiry reminders seven days and one day before expiry.
- **FR-028**: The system MUST notify approvers of pending approval requests and notify requesters when requests are approved or declined.
- **FR-029**: Token creation and app connections MUST be controlled by an administrator-configurable user group, defaulting to members. App-connection approval MUST be controlled by an owner-configurable group, defaulting to administrators.
- **FR-030**: Guests MUST NOT create tokens or connect apps during the beta, regardless of group configuration.
- **FR-031**: The system MUST email the token owner a connection receipt when a token is created or an app connection is approved. The receipt MUST include the name, permissions, channels, expiry, and a ready-to-use configuration for the integration.
- **FR-032**: Token issuance and connection flows MUST be enabled by default and controllable by the server operator.
- **FR-033**: A token whose secret is wrong, expired, revoked, or rotated out MUST be rejected without performing the requested action.
- **FR-034**: When creating or approving a token, the system MUST apply the token owner's current user and channel access limits and must not create a credential with access the owner cannot perform.

### Key Entities *(include if feature involves data)*

- **API token**: A named credential owned by one human or bot, with selected permissions, optional allowed channels, expiry, optional automatic rotation, and an activity history.
- **Full access key**: The existing per-user credential with its current unrestricted behavior, retained for existing integrations.
- **Connected app**: An app-specific authorization linked to a requester and token owner, with approved permissions, channels, expiry, and lifecycle controls.
- **Connection request**: An app's pending or completed request to connect, including its requested access, requester, approval outcome, and claim status.
- **Token activity**: A time-ordered record of credential creation, approval, use, rotation, delivery, and revocation actions, including responsible people and relevant request details.
- **Organization token policy**: The organization-level rules for who may create tokens, who may approve app connections, and the maximum permitted token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of first-time participants in usability sessions can create a token with the requested permissions and expiry, and copy or download its credential, within three minutes without assistance.
- **SC-002**: At least 90% of app connection attempts that require no administrator approval reach a successful connection within five minutes of the user opening the connection page.
- **SC-003**: In permission-boundary verification, 100% of attempted actions outside a token's permissions, channel list, current owner access, or validity period are denied.
- **SC-004**: In lifecycle verification, 100% of revoked, expired, deactivated-owner, and password-change-revoked credentials stop authorizing requests immediately after the relevant change takes effect.
- **SC-005**: In compatibility verification, 100% of existing Full access key client and integration scenarios continue to work without user migration or credential replacement.
- **SC-006**: In administrator usability sessions, at least 90% of participants can identify the owner, requester when applicable, allowed access, expiry, and recent activity for a selected active credential within two minutes.
- **SC-007**: At least 99% of configured automatic rotations either deliver the replacement credential successfully within the retry period or notify the credential owner of final delivery failure.
- **SC-008**: During beta, the product reports token creation volume, the share of API use on scoped tokens versus Full access keys, app approval rate and time, and rotation delivery success rate for each participating organization.

## Assumptions

- The beta's shortest automatic rotation interval is one day; hourly rotation is not supported.
- App connection links open the browser, including when initiated from a mobile device; an in-app mobile connection screen is not part of this feature.
- The UI uses the term **Connected apps**.
- A channel restriction applies to message content, live message events, and message sending, and excludes direct messages. Where channel metadata is exposed through permitted access, a restricted token is limited to its allowed channels.
- Each app connection belongs to one organization. A public app directory and cross-organization app provider flow are out of scope.
- `messages:send` can include sending messages, adding reactions, and uploading files. The scope catalog retains the permission names and boundaries listed in the PRD.
- The token's user is the identity used for API actions and audit attribution. When an app needs access beyond its requester's permissions, an approver with the necessary access owns the token, and the requester remains recorded separately.
- The approval and self-service flows use the existing signed-in Zulip account experience. An external contractor may use a credential they receive without having a Zulip account.
- The measurable usability and rotation targets in Success Criteria are initial beta acceptance targets because the PRD supplies goals and product metrics but no numeric thresholds for these outcomes.
- Existing Full access keys are not migrated, expired, or revoked as part of launch.
