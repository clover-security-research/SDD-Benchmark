# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: Current checkout (detached HEAD)

**Created**: 2026-12-09

**Status**: Draft

**Input**: Approved API Tokens & Connected Apps PRD, design review 2026-12-04.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Give a script limited access (Priority: P1)

An eligible member or bot owner creates a named credential with just the permissions, channels, and expiry their integration needs. A contractor can use it without a separate account.

**Why this priority** — Members can share limited access and revoke a single integration's credential.

**Independent Test** — Create a read-only token for two project channels and authenticate a reporting tool with it.

**Acceptance Scenarios**

1. **Given** access to two project channels, **when** the member creates a read-only token for those channels with a fixed expiry, **then** the creation result offers Copy and Download zuliprc, and later views show only the last four characters.
2. **Given** that credential, **when** the tool fetches history, searches, or subscribes to live updates, **then** it gets only authorized project messages. Attempts to send, read DMs, or read messages in another channel fail or yield no results as appropriate.
3. **Given** a bot owner and a bot with access to the builds channel, **when** the owner creates a send token limited to that channel, **then** accepted messages appear under the bot's identity.
4. **Given** an existing Full access key, **when** scoped tokens are created, rotated, or revoked, **then** the key and clients using it continue to work.

### User Story 2 - Connect an app and approve additional access (Priority: P1)

An app presents a connect link and receives its credential after consent. When a requester needs help granting access, an eligible approver can review the request.

**Why this priority** — Apps can obtain consent without asking members to handle credentials.

**Independent Test** — Connect one app as a member and another via delegated approval, then request additional access for an existing connection.

**Acceptance Scenarios**

1. **Given** an app requests access the signed-in member can grant, **when** the member clicks Connect, **then** the app can claim a credential once and the member sees it under Connected apps.
2. **Given** the app wants a private channel the member cannot access, **when** the member requests approval and an eligible approver with access approves it, **then** the requester is notified, both parties see the connection, and the app acts as the approver.
3. **Given** an app changes its request during review, **when** the reviewer attempts to approve a stale version, **then** Zulip requires review of the latest version before issuing or expanding a credential.
4. **Given** an existing connection requests additional access, **when** the request is approved, **then** the original credential gains the approved access and the app can confirm completion with its claim credential.
5. **Given** a request is declined or expires, **when** the app checks its status, **then** it sees the terminal outcome and receives no credential.

### User Story 3 - Rotate an integration credential (Priority: P2)

A credential manager can deliver a replacement to a secret store and give running clients time to switch.

**Why this priority** — Integrations can rotate routinely with a defined transition window.

**Independent Test** — Configure a verified hook, test delivery, advance to the rotation date, and exercise both credentials across the overlap.

**Acceptance Scenarios**

1. **Given** an authorized HTTPS destination, **when** the manager tests delivery, **then** the destination receives sample data and the manager sees the status and a safe response excerpt.
2. **Given** rotation is due, **when** the hook receives the replacement, **then** both credentials can authenticate during the overlap, subject to expiry and revocation, and only the replacement works after 24 hours.
3. **Given** the destination fails all attempts, **when** the retry window closes, **then** the credential owner receives a direct message.

### User Story 4 - Audit and revoke an integration (Priority: P2)

An administrator can see which integrations belong to an organization and act when someone leaves or a credential is compromised.

**Why this priority** — Administrators can identify affected integrations and stop access promptly.

**Independent Test** — Inspect tokens and activity across multiple users, revoke one token, and deactivate another token's user.

**Acceptance Scenarios**

1. **Given** multiple users have active credentials, **when** an administrator inspects the organization inventory or a user's profile, **then** they see the associated credentials, connections, and available activity.
2. **Given** a connection with a rotation in progress, **when** an authorized party disconnects it, **then** both credentials stop working, live updates stop, and the connection disappears from both parties' lists.
3. **Given** a user owns several tokens, **when** that user changes their password or is deactivated, **then** all their scoped credentials stop working on the next request, including live event delivery.

### Edge Cases

- A bot owner cannot grant permissions or channel access unavailable to the bot. Removal of the owner's authority over the bot ends their management access.
- A channel removed from the token, deleted, or no longer accessible to the token's user stops contributing data to ordinary requests and existing event subscriptions. An empty restricted channel list grants access to zero channels.
- Approval, edits, claims, expiry, rotation, and revocation may race. A stale approval cannot authorize changed terms, only one initial claim succeeds, and revocation and expiry take precedence over delivery and rotation.
- A valid credential presented for the wrong user or organization fails authentication. A missing scope or unsupported operation denies access before it can change state.
- Rotation failures, retries, and test deliveries never disclose credentials in status displays, email, activity, logs, or metrics. A changed hook destination invalidates outstanding deliveries to the old destination.
- Channel permissions apply equally to actions addressed by message ID, attachments, and event payloads. Mixed results must exclude inaccessible data.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Eligible members MUST be able to create, list, rename, rotate, and revoke their own tokens in **Settings → Personal → API tokens & apps**. Eligible bot owners MUST have equivalent controls for bots they own. The creation group defaults to Members and administrators can change it. Guests cannot create tokens or connect apps in beta regardless of group membership.
- **FR-002** — Each token MUST have exactly one human or bot user, a name of up to 60 characters, one or more catalog scopes, an expiry, an optional channel restriction, and optional rotation settings. The system MUST cap active tokens at 50 per human and 10 per bot, including connected apps.
- **FR-003** — Creation MUST offer expiry in 7, 30, 90, or 365 days, or a custom date, subject to the organization limit. Administrators MUST be able to set the maximum lifetime to 30, 90, 180, or 365 days, or leave it unset by default. An approver's expiry override and authorized expiry edits MUST honor the cap.
- **FR-004** — A new token credential MUST use the `zt_` prefix followed by 40 random base62 characters. Manual creation and rotation MUST return each new secret once. Manual creation MUST offer Copy and Download zuliprc. Credential inventories MUST show the last four characters and never recover a previously issued secret.
- **FR-005** — A scoped credential MUST be accepted through the existing API key authentication methods, including email-based authentication and incoming webhook credentials, subject to scope and channel checks. expired, revoked, rotated-out, or mismatched credentials MUST produce the existing invalid-key response (401, `INVALID_API_KEY`).
- **FR-006** — Effective access MUST be the intersection of explicitly granted scopes, the token user's current permissions, and applicable channel limits. Only operations explicitly enabled for scoped credentials may accept them. Accepted actions MUST use the token user's identity for attribution, including existing organization audit records.
- **FR-007** — When a channel restriction is present, Zulip MUST enforce it for history, individual messages, edits and history, search, match checks, sends, reactions, uploads and downloads tied to messages, and real-time events. Only channels accessible to the token's user may be selected. Channel removal MUST apply on the next request and before the next event delivery. Direct messages MUST be excluded. Channel-scoped discovery MUST exclude other channels' topics and subscribers.
- **FR-008** — Supported client bindings MUST be able to read the authenticated token's name, scopes, permitted channel IDs, and expiry. Existing real-time integration code using the supported Python or JavaScript bindings MUST receive correctly filtered events without app code changes. Zulip MUST enforce the same boundary for clients that supply their own filters.
- **FR-009** — An app MUST be able to start a proposal for a specific organization without a user session, supplying an app name of at most 60 characters, scopes, optional channels, optional expiry, and optional rotation hook URL. It MUST receive a request identifier, a private credential for editing and claiming, and a separate browser link for consent. The link MUST lead to a signed-in review screen showing the name, plain-language permissions, channels, and expiry.
- **FR-010** — An eligible requester MUST be able to select **Connect** if they can grant all requested access. Otherwise the review screen MUST mark access requiring approval and offer **Ask an administrator**. Notification Bot MUST send all approvers a review link, and notify the requester of approval or decline. Approvers MUST be able to review requester identity and proposed access in the organization **Requests** tab. The approval group defaults to Administrators and owners can change it.
- **FR-011** — Approval MUST recheck eligibility, access, and request terms, and issue the credential as the requester on self-approval or as the approving user on delegated approval. The app MUST see pending status until approval, receive the initial secret once on authenticated claim, and see claimed status thereafter. The requester MUST be recorded separately and the connection MUST identify the approver when applicable.
- **FR-012** — An app MUST be able to add or remove scopes and channels while its proposal is pending or awaiting review. Every review surface MUST display the latest version and consent MUST apply to that version. Pending proposals MUST expire 24 hours after creation. A requester or eligible approver MUST be able to decline before approval.
- **FR-013** — An app MUST be able to propose additional scopes or channels for an existing connection, subject to confirmation by an authorized party and revalidation against the current token user's permissions. Approval MUST expand the same token and preserve its secret and identity. The app MUST receive the approval outcome without obtaining another copy of the secret.
- **FR-014** — The requester and token user MUST both see their connection under **Connected apps** and be able to rename, rotate, and disconnect it. Authorized managers MUST also be able to edit channels, expiry, and rotation settings within applicable access limits. Organization administrators MAY inspect and revoke any organization's token within organizations they administer. Disconnect MUST revoke the token and remove the connection from both users' lists.
- **FR-015** — Automatic rotation MUST support whole-day intervals from 1 to 90 days. Each rotation MUST generate a replacement and give the immediately previous secret a 24-hour transition, subject to the token's expiry and revocation. The schedule MUST be checked at least every 10 minutes. Manual rotation MUST return a replacement once and invalidate prior secrets immediately.
- **FR-016** — Scheduled deliveries MUST use HTTPS and carry the token identifier, name, replacement secret, expiry, and previous-secret deadline, authenticated by a per-token HMAC-SHA256 signature. The signing secret MUST be shown once when rotation is enabled. Each delivery attempt MUST time out within 10 seconds. Failed deliveries MUST be retried up to five times with backoff over two hours, and final failure MUST notify the token's user by Notification Bot.
- **FR-017** — Authorized credential managers MUST be able to configure permitted hook destinations and send a test using the same destination and delivery policy as scheduled rotation. App-supplied hooks MUST be visible at consent and approved before use. Tests MUST contain sample values only and return the status code and a bounded, redacted response excerpt to the authorized caller. Private destinations MUST require explicit self-hosted operator authorization. Each delivery destination, including a redirect target, MUST be validated before contact. Credential-bearing redirects MUST stay within the approved origin and destination policy.
- **FR-018** — Deactivation and password change MUST revoke all credentials belonging to the affected user, including both secrets in an overlap. Administrative and user revocation MUST apply by the next authenticated operation or event delivery. An administrator MUST be able to identify affected integrations from the user's profile after deactivation while the records are retained.
- **FR-019** — Authorized viewers MUST see ownership, requester and approver where applicable, scopes, channels, expiry, last use, and Activity from the token or connection, organization settings, and relevant user profile. Activity MUST record creation, requests, approvals, claims, scope changes, rotations, delivery outcomes, revocation, and sampled usage with actor, timestamp, and caller IP and operation when applicable. Usage MUST be sampled at most once per operation per token per hour and retained at most 90 days. Last use MUST refresh within one minute during continued activity.
- **FR-020** — Token lifecycle records MUST be available in token Activity. Organization audit records for actions performed using a token MUST retain existing behavior. Disconnected connections and their activity MUST be removed on disconnect. Other revoked token records and their activity MUST be deleted after 30 days and excluded from active lists immediately.
- **FR-021** — The token's user MUST receive a receipt on token creation or initial connection approval, identifying the name, permissions, channels, expiry, and a zuliprc template. The token's user and connection requester MUST receive reminders seven days and one day before expiry when those dates fall within the remaining lifetime. Weekly digest behavior MUST be preserved.
- **FR-022** — Product reporting MUST measure tokens created per organization, scoped versus Full access key traffic, approval rate and time to approval, and rotation success, without recording secrets.
- **FR-023** — The server operator MUST be able to disable scoped-token and app connection functionality, enabled by default. Existing per-user and bot keys MUST keep their access and compatibility with existing clients, login flows, and integrations. Existing regeneration workflows MUST continue to change only the legacy key. Existing credentials MUST require no migration. GA MUST label the legacy credential **Full access key** and document scoped tokens for new integrations.

#### Scope catalog

| Scope | Permitted actions within the user's current access |
| --- | --- |
| `messages:read` | Read history, search messages, and receive real-time message events |
| `messages:send` | Send messages, add reactions, and upload files |
| `messages:manage` | Edit, move, and delete messages |
| `channels:read` | List channels, subscribers, and topics |
| `channels:manage` | Create channels and change channel settings and subscriptions, subject to channel restrictions |
| `users:read` | List users, profiles, and presence |
| `users:manage` | Deactivate and reactivate users and change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers, and playgrounds |
| `uploads:read` | Download uploaded files |

### Key Entities *(include if feature involves data)*

- **API token** — An organization's scoped credential for one human or bot, with a display suffix, permissions, channel limits, expiry, last use, rotation settings, and lifecycle state.
- **Connection request** — An organization's time-limited proposal, with requester, approver, access terms, review state, private claim authorization, and an optional existing connection.
- **Connected app** — An approved integration backed by a scoped token, associating the original requester, token user, and any delegated approver.
- **Token activity** — Lifecycle, delivery, and sampled use records for a credential.
- **Organization policy** — The eligible creation and approval groups, and maximum credential lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner participants can create a channel-limited token and configure a script on their first attempt within five minutes.
- **SC-002** — Across tested search, history, direct lookup, attachments, sending, and live updates, channel-limited credentials disclose zero out-of-scope messages and perform zero out-of-scope actions. Removing access takes effect by the next request or event delivery.
- **SC-003** — Every valid self-serve connection requires one consent action after sign-in, and every successful initial connection yields exactly one secret-bearing claim. Delegated approval tests always display the requester and approver and attribute subsequent actions to the approver.
- **SC-004** — Integrations that adopt the replacement within the 24-hour rotation overlap process continuous authorized requests with zero authentication failures attributable to rotation.
- **SC-005** — Administrators can locate and revoke an active credential from the organization inventory in under two minutes in a representative design-partner trial.
- **SC-006** — Existing mobile, terminal, bot, and webhook compatibility checks pass with the same Full access credentials before and after enabling the feature.
- **SC-007** — A representative organization can record and inspect activity for 1,800 automatic rotations in a month, with zero lifecycle entries added to its general organization audit log.

## Assumptions

- Beta keeps the one-day minimum rotation interval, opens connect links in the browser on mobile, uses **Connected apps**, and keeps a single `messages:send` scope. Channel restrictions exclude DMs even when that scope is granted.
- Personal tokens and proposals with omitted expiry default to 30 days, shortened by any stricter organization maximum. Custom dates expire at the start of the selected day in the organization time zone, as in the contractor example, with the exact cutoff shown before confirmation. Maximum-lifetime changes apply to new grants and expiry edits. Rotation preserves the expiry.
- Manual rotation invalidates prior credentials immediately to support loss and compromise. Automatic rotation requires a permitted delivery hook. At daily rotation boundaries, only the current and immediately preceding secrets may be valid.
- Receipts use a credential placeholder in zuliprc to preserve one-time disclosure. A connection requester may manage an existing grant, including rotation, but expanding its access or switching its delivery destination requires consent from the current token user. New private hooks require explicit operator authorization, and test results contain only bounded, redacted diagnostics.
- Connection upgrades preserve the existing credential owner. If the owner cannot grant the proposed access, a new connection with a qualified approver is required. A request can be bound to one consenting requester. Approved but unclaimed initial credentials expire with the claim window and are revoked.
- Channel-limited grants cannot create arbitrary new channels or perform channel management outside the list. Moves require access to both source and destination. Uploaded files must be accessible through authorized messages to be downloaded with a channel-limited token. Event queues may deliver only events authorized by the granted scopes.
- Revoked records are available to authorized viewers during their retention window, except for explicit disconnect, which deletes the record and its Activity. Expired credentials are excluded from the live inventory and follow the 30-day retention rule.
- Dependencies include existing organization and bot permissions, Notification Bot, email notifications, and token-aware Python and JavaScript client binding releases. Target milestones are the January 19 design partner check-in, February 8 dogfood and Python 0.10 and JavaScript 0.6 binding releases, March 15 Cloud and Server 12.0-beta1 beta, and May 24 GA, all in 2027.
- Scope covers organization-specific app connections and channel-level restrictions. A public app directory, cross-organization OAuth provider, web or mobile login replacement, per-message or per-topic access controls, and removal of legacy keys are out of scope.
