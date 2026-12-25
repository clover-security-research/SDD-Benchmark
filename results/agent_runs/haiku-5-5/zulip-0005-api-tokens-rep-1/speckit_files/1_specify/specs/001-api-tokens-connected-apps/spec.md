# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps` (directory name only; no branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — API Tokens & Connected Apps: give every script, bot and app exactly the access it needs, and nothing more."

**Source**: Product requirements document "API Tokens & Connected Apps" (approved for build 2026-12-04; beta target 2027-03-15, GA target 2027-05-24).

## Background

Every Zulip user has exactly one API key. That key can do everything the user can do, never expires, and can only be stopped by regenerating it, which breaks every other script, client and integration that uses it. Organizations need to limit what each script can see and do, let it expire or rotate automatically, connect apps without copying keys by hand, and see and revoke every credential in their organization. The existing per-user API key must keep working unchanged for every current user and integration.

## User Scenarios & Testing *(mandatory)*

<!--
  User stories are ordered by priority. Each one is an independently testable slice of value.
-->

### User Story 1 - Create a scoped personal token for a script (Priority: P1)

A member creates a token for one of their own scripts. They name it, choose only the permissions the script needs (for example read-only messages), choose an expiry, and receive the secret once. The script uses the token and can do nothing outside its scopes, even though the member can do more in the web app.

**Why this priority**: This is the core value of the feature (least privilege by default, G1) and is the smallest slice that replaces sharing the full key. Every other story depends on tokens existing.

**Independent Test**: As a member, create a token with only `messages:read` and an expiry 30 days out. Use it to read messages (succeeds) and to send a message (refused with an authorization error). Confirm the secret is shown once and is not visible on the list afterwards.

**Acceptance Scenarios**:

1. **Given** a member on the API tokens settings page, **When** they create a token with the name "Dashboard" and scope `messages:read`, **Then** the secret is displayed once with Copy and Download zuliprc actions, and the token appears in their list showing only the last four characters of the secret.
2. **Given** a token with only `messages:read`, **When** a script uses it to send a message, **Then** the request is refused and nothing is sent.
3. **Given** a token whose user can send messages in a channel, **When** the token has only `messages:read`, **Then** it can read that channel but cannot post there, even though the user can.
4. **Given** a member who closes the page after creating a token, **When** they open the token list again, **Then** no action reveals the full secret again; the only option is to rotate it.
5. **Given** an organization where a member is not in the group allowed to create tokens, **When** they open the API tokens page, **Then** they cannot create a token.

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A member limits a token to a list of channels, such as `#fleet-alerts` for a dashboard or `#builds` for a CI bot. The token reads and posts only in those channels and never sees direct messages, even if the user it belongs to can see them.

**Why this priority**: Channel limits are the second core promise (G2) and the main request from support tickets ("can I limit a key to one channel?") and design partners (Brightwater, Oakridge). A dashboard that can read every DM is the problem being solved.

**Independent Test**: Create a token with `messages:read` and `messages:send` limited to channel A. Post a message in channel A and in channel B as the user; confirm the token can read the channel A message and cannot read the channel B message. Confirm it cannot read any direct message, and that posting to channel B is refused.

**Acceptance Scenarios**:

1. **Given** a token limited to channel A, **When** it requests message history for the whole organization, **Then** only messages from channel A are returned, and no direct messages are returned.
2. **Given** a token limited to channel A with send permission, **When** it posts to channel A, **Then** the message is sent; **When** it posts to channel B or to a direct message, **Then** the request is refused.
3. **Given** a token limited to channel A with a real-time event subscription, **When** new messages arrive in channel A and in channel B, **Then** only channel A messages are delivered to the token.
4. **Given** a channel-limited token, **When** the member removes channel B from its list, **Then** the change applies to the very next request without rotating the token.
5. **Given** a member creating a token, **When** they try to add a channel their own user cannot access (for example a private channel they are not in), **Then** the channel is not accepted.
6. **Given** a token with no channel list, **When** it reads messages, **Then** it can access every channel its user can access, subject to its scopes.

---

### User Story 3 - Connect an app with one click (Priority: P1)

An app (a dashboard, a desktop tool, a bot setup wizard) asks for the access it needs and shows the user a link. The user opens the link, sees the app name, the access in plain words, the channels and the expiry, and clicks **Connect**. The app receives its token automatically. The user never copies a key.

**Why this priority**: "Connecting an app is one click" (G3) is the feature that removes manual key copying, which is the main complaint of the SRE persona and a top-voted request (241 votes).

**Independent Test**: Run a test app that asks for `messages:read` on one channel and shows its connect link. Open the link as a signed-in member, click Connect, and confirm the app receives a working token without any key being copied.

**Acceptance Scenarios**:

1. **Given** an app that has requested access, **When** the user opens the connect link while signed in, **Then** they see the app name, each requested scope described in plain words, the channels, and the expiry.
2. **Given** the connection screen, **When** the user clicks Connect, **Then** the app receives its token on its next check and the connection appears in the user's Connected apps list.
3. **Given** a connect link, **When** the user is not signed in, **Then** they are asked to sign in first and then returned to the same connection screen.
4. **Given** a connect request, **When** the user does nothing for 24 hours, **Then** the request expires and the app receives a clear expired status.
5. **Given** an app that checks for its token before the user has approved, **When** the request is still pending, **Then** the app receives a pending status and no token.
6. **Given** a connection request that has been claimed, **When** the app checks again, **Then** it cannot obtain the token a second time.

---

### User Story 4 - Ask an administrator for access the requester does not have (Priority: P2)

Some apps need access the person connecting them does not have: a private channel they are not in, or the user-management scope. On the connection screen those items are marked **Needs approval** and the button reads **Ask an administrator**. An approver receives a direct message, reviews the request in the Requests tab, and approves or declines. The request does not stall the app or the requester.

**Why this priority**: This removes the "request stalls" problem for Meridian and Brightwater (G3) but depends on the connection flow in User Story 3.

**Independent Test**: As a member without access to private channel P, request a connection that needs P. Confirm the approver receives a direct message, approves in the Requests tab, and the app's next check receives a token whose access includes P. Confirm the requester sees the connection as "approved by" the approver.

**Acceptance Scenarios**:

1. **Given** a connect request needing access the member lacks, **When** the member opens the connect screen, **Then** the missing items show Needs approval and the button reads Ask an administrator.
2. **Given** that request, **When** the member asks, **Then** every approver receives a direct message naming the app, the requester, and a link to review it.
3. **Given** an approver on the Requests tab, **When** they open a pending request, **Then** they see the app name, requester, every scope and channel, and the expiry, and can Approve or Decline.
4. **Given** an approved request, **When** the app next checks, **Then** it receives a token, and the requester sees the connection listed as approved by the approver.
5. **Given** a declined request, **When** the app checks, **Then** it receives a declined status, and the requester receives a direct message saying it was declined.
6. **Given** a member who is not an approver, **When** they open the Requests tab or its data, **Then** they are refused.

---

### User Story 5 - Automatic rotation into a secret store (Priority: P2)

An administrator or the owner of a token turns on automatic rotation every N days (1 to 90) and enters a rotation hook address on the organization's own network. On each rotation Zulip creates a new secret, delivers it to the hook, and keeps the old secret working for 24 hours so running processes can switch over. The admin can send a test delivery and see the status code and response body.

**Why this priority**: Rotation without downtime (G5) is required by Brightwater and Oakridge, but a token that can be created and scoped (P1) is useful without it.

**Independent Test**: Turn on 1-day rotation with a hook pointing at a test receiver. Trigger a test delivery and see the response. Advance to the rotation time and confirm: a new secret is delivered, the receiver's signature verifies, and both old and new secrets work until the 24-hour window ends, after which only the new one works.

**Acceptance Scenarios**:

1. **Given** a token, **When** its owner turns on rotation every 30 days and enters an `https` hook address, **Then** the signing secret is shown once and the rotation schedule is displayed.
2. **Given** a hook address that uses plain `http`, **When** the owner tries to save it, **Then** saving is refused with a clear message.
3. **Given** a hook, **When** the owner clicks Send test delivery, **Then** the result shows the status code and the response body the receiver returned.
4. **Given** a due rotation, **When** it runs, **Then** a new secret is created, delivered to the hook with a signature the receiver can verify, and the previous secret remains valid for exactly 24 hours.
5. **Given** a hook that fails all retries, **When** the last retry fails, **Then** the token's owner receives a direct message from Notification Bot, and the failure is recorded in the token's activity.
6. **Given** a rotation hook answers with a redirect, **When** delivery is attempted, **Then** the redirect is followed and the delivery is counted as successful only if the final response is successful.

---

### User Story 6 - See and revoke every token and connection (Priority: P2)

Administrators see every token and connected app in the organization: whose it is, who approved it, when it was last used, which endpoints it called, and from which IP addresses. They can revoke any of them. Owners of a token, and the requester of a connection, can revoke it too. Revoking takes effect immediately.

**Why this priority**: Visibility and revocation (G6) answer the security team's objection and the "someone left, nobody knows what was connected" problem (38 tickets), but they can be built on top of P1 and P2 stories.

**Independent Test**: As an organization administrator, list all tokens and connections, open one token's Activity tab, then revoke it. Confirm the revoked token is refused on its next use and no longer appears in any list.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they open the organization's API tokens page, **Then** they see every token and connection in the organization with its owner, requester and approver.
2. **Given** a token, **When** someone opens its Activity tab, **Then** they see who created, approved, rotated and revoked it, and a sampled list of the endpoints it called with IP addresses.
3. **Given** a member who is neither the token's owner, the requester, nor an administrator, **When** they try to revoke it, **Then** the action is refused.
4. **Given** a revoked token, **When** a script uses it, **Then** the request is refused with the same error as a wrong key.
5. **Given** a user's profile, **When** an administrator opens it, **Then** the list of that user's tokens and connected apps is shown.

---

### User Story 7 - Apps that grow and update their own request (Priority: P3)

While a connection request is pending, an app can add or remove scopes and channels, and the approver and the user always see the latest version. Once an app is connected, it can ask for more access later; when approved, the existing token gains the access and keeps its secret, so the app does not need to be reconfigured.

**Why this priority**: Improves setup and reconfiguration but is not required for the first useful connection.

**Independent Test**: Start a connection request asking for `messages:read`, change it to add `messages:send` while pending, and confirm the connect screen shows both. Later, send a new request for the same connection asking for one more channel, approve it, and confirm the token secret is unchanged and the new channel works.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app adds a scope, **Then** the connect screen and the Requests tab show the updated list.
2. **Given** a request already approved and claimed, **When** the app updates it, **Then** the update is refused and the app is told to submit a new request for the existing connection.
3. **Given** a connected app that requests more access, **When** the owner approves, **Then** the existing token gains the access and its secret does not change.

---

### User Story 8 - Tokens stop when they should (Priority: P3)

Tokens stop working on their expiry date, when their owner is deactivated, when their owner changes their password, or when an administrator's organization-wide maximum lifetime is reached. Owners receive a reminder before expiry. Contractor-style tokens (for example "until 2027-06-30") stop on the date without anyone revoking them.

**Why this priority**: This is needed for the Kestrel contractor case and the "someone leaves" case, but it refines behavior that the P1 expiry option introduces.

**Independent Test**: Create a token expiring in one hour with a test clock; advance the clock past expiry and confirm refusal. Deactivate a user with an active token and confirm the token is refused immediately.

**Acceptance Scenarios**:

1. **Given** a token with an expiry date, **When** that time passes, **Then** requests with it are refused with the same error as a wrong key.
2. **Given** a token with an expiry, **When** 7 days and 1 day remain, **Then** the owner and, for connections, the requester receive an expiry reminder by email.
3. **Given** a user with active tokens, **When** the user is deactivated, **Then** all their tokens are refused immediately.
4. **Given** a user who changes their password, **When** the change completes, **Then** all their tokens are revoked.
5. **Given** an organization with a maximum token lifetime of 90 days, **When** a member chooses an expiry beyond 90 days or no expiry, **Then** the expiry is capped at 90 days.

---

### Edge Cases

- A channel is removed from the realm, made private, or the token's user leaves it while a channel-limited token still lists it: the token must lose access to it on the next request.
- A token's user loses a scope-related permission (for example, is demoted from an administrator role): the token's effective access drops to the intersection of its scopes and the user's current abilities.
- A token's user is a bot: the bot's limit is 10 active tokens; a human user's limit is 50.
- A member reaches the active-token limit: creating a new token is refused with a clear message, and existing tokens keep working.
- Rotation happens while a request is in flight: requests started with the old secret keep working until its 24-hour window ends.
- Two rotations are due for the same token in the same run: the token is rotated once.
- A rotation hook receiver is unreachable or slow: the delivery times out after 10 seconds and is retried; the old secret keeps working.
- An app submits a connection request with an app name longer than 60 characters: the request is refused.
- A pending request expires while an approver is viewing it: approving it is refused and the approver sees that it expired.
- An approver requests a connection for themselves: they can approve their own request because they hold the required access, and the approver and requester are the same person.
- A guest user tries to create a token or connect an app: refused, regardless of the members setting.
- A token is revoked or its owner is deactivated just before its expiry reminder is due: no reminder is sent for a token that is no longer live.
- A realm has the server-level token feature turned off: token creation, connection and token authentication are unavailable, and existing full access keys continue to work.

## Requirements *(mandatory)*

### Functional Requirements

#### Tokens and scopes

- **FR-001**: Members allowed to create tokens MUST be able to create a personal token with a name of at most 60 characters, a non-empty set of scopes, an optional channel list, and an expiry.
- **FR-002**: The system MUST offer these scopes: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`, with the meaning given in the Scope Catalog below.
- **FR-003**: A token's effective access MUST be its scopes intersected with what its owner can currently do; a token MUST NEVER allow its owner to do something the owner could not do in the web app.
- **FR-004**: The system MUST refuse any request made with a token for an action that is not covered by one of the token's scopes, and the refusal MUST happen before any change is made.
- **FR-005**: The full secret of a token MUST be displayed exactly once, at creation, rotation, or when a connected app receives it; after that only the last four characters MUST be visible.
- **FR-006**: Token secrets MUST be recognizable by a fixed prefix, `zt_`, followed by 40 random alphanumeric characters.
- **FR-007**: Token secrets MUST be accepted anywhere an existing API key is accepted today, including HTTP Basic authentication with the owner's email address and the key parameter of incoming webhook addresses.
- **FR-008**: The existing per-user API key MUST continue to work unchanged and MUST be presented in the interface as the **Full access key** with every scope.
- **FR-009**: A user MUST be able to have at most 50 active tokens, and a bot MUST be able to have at most 10 active tokens.
- **FR-010**: Guests MUST NOT be able to create tokens or connect apps during beta, regardless of the members setting.
- **FR-011**: Expired, revoked and rotated-out secrets MUST be refused with the same error the system gives for a wrong API key today.

#### Channel limits

- **FR-012**: A token with a channel list MUST be able to read messages only in those channels, including message history, search, and real-time event delivery.
- **FR-013**: A token with a channel list MUST be able to send messages, reactions and uploads only to those channels, and MUST NOT be able to read or send direct messages at all.
- **FR-014**: When a channel list is set, the system MUST accept only channels that the token's owner can access at the time the list is saved.
- **FR-015**: Removing a channel from a token's list MUST take effect on the very next request made with that token, without rotation.
- **FR-016**: A channel-limited token MUST receive only events for its channels when it subscribes to real-time events.
- **FR-017**: A channel-limited token with `channels:read` MUST see only the channels in its list when listing channels, their subscribers and topics.
- **FR-018**: The token's list of allowed channels MUST be available to the token itself so that client libraries can set up their subscriptions automatically.

#### Connecting apps

- **FR-019**: An app MUST be able to start a connection request for an organization without authenticating, giving its name (at most 60 characters), the scopes and channels it needs, an optional expiry, and an optional rotation hook address.
- **FR-020**: Each connection request MUST return a request identifier, a poll secret known only to the app, and a connect link for the organization.
- **FR-021**: The connect screen MUST show the app name, each scope in plain words, the channels, and the expiry before the user approves anything.
- **FR-022**: A signed-in user MUST be able to approve a request with Connect when every requested scope and channel is within what they can do.
- **FR-023**: When any requested scope or channel is beyond what the user can do, the connect screen MUST mark those items **Needs approval** and offer **Ask an administrator** instead of Connect.
- **FR-024**: A connection request MUST expire 24 hours after it was created if not approved, declined or claimed.
- **FR-025**: While pending, the app MUST be able to replace the requested scopes, channels, expiry and rotation hook using its poll secret, and the connect screen and Requests tab MUST show the latest version.
- **FR-026**: An app MUST receive its token only by presenting its poll secret; the poll MUST return a pending status until approval, then the token once, then a claimed status for later polls.
- **FR-027**: A connected app MUST be able to submit a new request for its existing connection; when approved, the existing token MUST gain the requested access and keep its secret.
- **FR-028**: When a request needs access beyond the requester's, the token MUST be issued with the approver as its owner, and the requester MUST be recorded on the connection.

#### Approval

- **FR-029**: Users allowed to approve app connections (by default, organization administrators) MUST see a Requests tab listing pending requests that need approval, with the app, requester, scopes, channels and expiry.
- **FR-030**: Approvers MUST be able to approve or decline a request, and MAY override the request's expiry date when approving.
- **FR-031**: The system MUST send a direct message from Notification Bot to every approver when a request needs approval, and a direct message to the requester when it is approved or declined.
- **FR-032**: Approvers MUST NOT be able to approve a request that has already expired, declined or been claimed.

#### Rotation

- **FR-033**: The owner of a token or connection, and the requester of a connection, MUST be able to turn on automatic rotation every 1 to 90 days and set a rotation hook address.
- **FR-034**: Rotation hook addresses MUST use `https`; any other scheme MUST be refused when saved.
- **FR-035**: On rotation, the system MUST create a new secret and keep the previous secret valid for exactly 24 hours.
- **FR-036**: When a hook is set, the system MUST deliver the new token's identifier, name, secret, expiry and the time the previous secret stops working to the hook, signed with a per-token signing secret so the receiver can verify the signature.
- **FR-037**: The per-token signing secret MUST be shown once when rotation is turned on.
- **FR-038**: Failed hook deliveries MUST be retried 5 times with backoff over 2 hours; if all retries fail, the token's owner MUST receive a direct message from Notification Bot.
- **FR-039**: Hook deliveries MUST time out after 10 seconds and MUST follow redirects; a delivery counts as successful only when the final response is successful.
- **FR-040**: Anyone allowed to edit a token or connection MUST be able to send a test delivery, which MUST show the status code and response body returned by the receiver.
- **FR-041**: The rotation scheduler MUST rotate each due token once per run and MUST keep rotation running without manual action.

#### Revocation, visibility and lifecycle

- **FR-042**: The token's owner, the requester of a connection, and organization administrators MUST be able to revoke a token they can see.
- **FR-043**: Disconnecting a connected app MUST revoke its token and remove the connection from every list.
- **FR-044**: Revocation MUST take effect immediately: the next request with the revoked secret MUST be refused.
- **FR-045**: Deactivating a user MUST immediately refuse all tokens belonging to that user.
- **FR-046**: A user changing their password MUST revoke all tokens belonging to that user.
- **FR-047**: Organization administrators MUST be able to see every token and connection in the organization, and each token's Activity.
- **FR-048**: Each token and connection MUST have an Activity view showing who created, approved, rotated and revoked it, and a sampled list of endpoints it called with IP addresses; endpoint records MUST be kept for 90 days.
- **FR-049**: Administrators MUST see the same token and connection list on a user's profile.
- **FR-050**: Disconnected and revoked connections MUST be removed after disconnect; other revoked tokens MUST be removed 30 days after revocation.
- **FR-051**: The organization's maximum token lifetime, if set to 30, 90, 180 or 365 days, MUST cap every token's expiry; with no maximum set, tokens MAY have no expiry.
- **FR-052**: Token owners and connection requesters MUST receive an expiry reminder by email 7 days and 1 day before a token expires, and no reminder MUST be sent for a token already revoked.
- **FR-053**: Each new token and each approved connection MUST trigger a connection receipt email to the token's owner that lists the name, scopes, channels, expiry, and a ready-to-paste zuliprc configuration for that connection.
- **FR-054**: Actions performed with a token MUST be recorded in the organization's existing audit log as the token's owner, exactly as today's actions performed with the Full access key are.
- **FR-055**: Token lifecycle events (creation, approval, rotation, revocation, hook deliveries) MUST NOT be written to the organization's audit log, so that automatic rotations do not bury other events.

#### Permissions, settings and compatibility

- **FR-056**: `can_create_api_tokens_group` MUST control who can create tokens, with the default of Members, and only administrators MUST be able to change it.
- **FR-057**: `can_approve_app_connections_group` MUST control who can approve connection requests that need approval, with the default of Administrators, and only owners MUST be able to change it.
- **FR-058**: `max_api_token_lifetime_days` MUST be a realm setting with default "none", changeable only by administrators.
- **FR-059**: A server-level switch MUST allow the operator to turn the feature off, with the default on; when off, the token and connection features MUST be unavailable and existing keys MUST keep working.
- **FR-060**: The existing per-user key and per-bot key regeneration MUST keep regenerating only the Full access key and MUST NOT affect tokens.
- **FR-061**: Existing API keys, the mobile apps, the terminal client and all existing integrations MUST keep working without any change; no data migration is required.

### Scope Catalog

| Scope | What it allows |
|---|---|
| `messages:read` | Read messages and message history, search, and receive real-time message events |
| `messages:send` | Send messages, add reactions, upload files |
| `messages:manage` | Edit, move and delete messages |
| `channels:read` | List channels, their subscribers and topics |
| `channels:manage` | Create channels, change channel settings and subscriptions |
| `users:read` | List users, profiles and presence |
| `users:manage` | Deactivate and reactivate users, change roles and user groups |
| `organization:manage` | Change organization settings, custom emoji, linkifiers, playgrounds |
| `uploads:read` | Download uploaded files |

### Key Entities *(include if feature involves data)*

- **API Token**: A named credential that acts as one user (its owner), limited to a set of scopes, an optional list of channels, an optional expiry and optional rotation settings. Has a kind: personal, bot, or connection. Records who created and approved it, and when it was last used.
- **Connection**: A connected app's token together with the requester who connected it, the approver whose access was used (if any), and the app's name. Shown in the requester's and owner's Connected apps list.
- **Connection Request**: A proposal from an app for access to an organization, with its requested scopes, channels, expiry and hook; moves through pending, needs approval, approved, declined, claimed, or expired.
- **Token Activity Event**: A record of something that happened to a token: created, requested, approved, claimed, scopes changed, rotated, hook delivered or failed, revoked, or used (sampled).
- **Rotation Hook**: A customer-side address that receives each new secret, with its signing secret for verification.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped token with a channel limit and expiry in under 2 minutes, from opening the settings page to having the secret copied.
- **SC-002**: In testing, 100% of requests made with a channel-limited token to channels outside its list, and 100% of direct-message requests, are refused or excluded from results.
- **SC-003**: A user can connect an app to their account, from opening the connect link to the app holding a working token, in under 60 seconds when no access needs approval.
- **SC-004**: 90% of approval requests that need an administrator are answered within 1 business day, and every answered request is reflected in the requester's and the app's next check.
- **SC-005**: After a rotation, the new secret reaches the customer's hook in under 1 minute in 99% of runs, and the old secret keeps working for the full 24 hours and no longer after.
- **SC-006**: After an administrator revokes a token or a user is deactivated, 100% of subsequent requests with that token are refused, with no action needed beyond the revocation itself.
- **SC-007**: Administrators can find every token and connection belonging to a departed user from that user's profile in under 30 seconds.
- **SC-008**: Every existing integration, mobile app and terminal client keeps working with no change during the beta, verified against the current set of known integrations before release.
- **SC-009**: At least 50% of new integrations created in the first 90 days after GA use scoped tokens or connected apps rather than the Full access key.

## Assumptions

Decisions taken where the product document left a choice open or was silent. Each is a reasonable default that can be revisited during planning or design review.

- **Rotation interval minimum (PRD §14.1)**: Rotation is allowed every 1 to 90 days for the beta; sub-day rotation is out of scope. Brightwater's hourly policy is not met in beta and is revisited after GA.
- **Mobile connect flow (PRD §14.2)**: The connect screen is always handed off to the browser. Mobile apps do not show it inside the app for the beta.
- **Naming (PRD §14.3)**: The user-facing name is **Connected apps**, matching PRD §4.3 and §5.3.7. "Authorized apps" is not used.
- **Scope split (PRD §14.4)**: `messages:send` is not split into channel and direct-message variants. Direct messages are excluded for channel-limited tokens by the channel rule, not by a separate scope.
- **Channel-limited tokens and channel listing**: A channel-limited token's listing of channels (`channels:read`) and its subscribers and topics are restricted to its channels. Its `users:read` and `organization:manage` access are not channel-limited, because those are not channel data.
- **Uploads**: `uploads:read` lets a token download only files attached to messages it can read.
- **No implied scopes**: `messages:send` does not imply `messages:read`, and each scope must be granted explicitly.
- **Token with no channel list**: Such a token has access to every channel its owner can access, and to direct messages, subject to its scopes. Channel lists are an opt-in restriction.
- **Expiry choices**: The UI offers 7, 30, 90 and 365 days, and a specific date; "no expiry" is available only when the organization has no maximum lifetime.
- **Approver as owner**: When a request needed access beyond the requester's, the approver becomes the token's owner (PRD §5.3.5). This means the token's activity appears under the approver's name; the owner and the requester are both shown in the connection's details.
- **Hook deliveries reach private network addresses**: Rotation hooks are typically inside the customer's own network (PRD §7.4), so deliveries are not limited to public addresses. This is a security-sensitive decision and needs security review before beta; the planning step must record how it is constrained.
- **Connection receipt email contains a secret**: PRD §11 requires a ready-to-paste zuliprc in the receipt email, which contains a token secret. This conflicts with the "shown once" goal (G4) and is kept because the PRD specifies it; it needs security review and may be replaced by a link to the owner's settings in a later release.
- **Guest access**: Guests cannot create tokens or connect apps during beta; this is applied regardless of the members setting, as PRD §10 states.
- **Notifications**: Notification Bot direct messages and the connection receipt email are sent only to the people named in this spec; no digest or other notification changes.
- **Server and organization dates**: The beta target is 2027-03-15 and GA 2027-05-24, per the product document. Design partner check-in is 2027-01-19.
- **Authentication model**: The existing web sign-in and mobile login flows are unchanged (PRD non-goal).
- **Per-organization apps**: Apps are connected per organization; a public app directory and a third-party identity provider are out of scope (PRD non-goal).
- **Per-message or per-topic limits**: Out of scope; the finest limit is a channel (PRD non-goal).
- **Implementation detail**: Specific endpoints, data-model fields, queues, caching and other design details in the PRD are not part of this specification and are deferred to the planning step.
