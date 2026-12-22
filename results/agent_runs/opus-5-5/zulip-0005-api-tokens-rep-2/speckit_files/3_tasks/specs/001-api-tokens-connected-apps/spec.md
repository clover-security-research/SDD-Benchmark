# Feature Specification: API Tokens & Connected Apps

**Feature Branch**: `001-api-tokens-connected-apps`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'API Tokens & Connected Apps' — scoped, channel-limited, expiring and rotating API tokens; one-click app connections with administrator approval; administrator visibility and revocation; nothing existing breaks."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a scoped personal token (Priority: P1)

A member opens **Settings → Personal → API tokens & apps**, clicks **New token**, gives it a name, picks the scopes it needs (for example only `messages:read`), picks an expiry (7, 30, 90 or 365 days, or a specific date, never beyond the organization's maximum lifetime), and creates it. Zulip shows the secret exactly once with **Copy** and **Download zuliprc** buttons. The member puts it into a script; the script can do only what the scopes allow and never more than the member can do. The member can later see the token in their list (name, scopes, last four characters, expiry, last used), rename it, rotate it, or revoke it, without affecting their Full access key or any other token.

**Why this priority**: This is the core value of the feature (G1, G4, G7). It answers the largest body of demand (184 "read-only / limited key" tickets, 612 votes) and every other story builds on the token concept, authentication path and scope enforcement it introduces.

**Independent Test**: Create a token with only `messages:read`; use it to fetch messages (succeeds) and to send a message (refused); confirm the Full access key and the mobile/terminal clients still work; revoke the token and confirm it is refused with the same error a wrong key gets today.

**Acceptance Scenarios**:

1. **Given** a member in the token-creation group, **When** they create a token named "Report script" with `messages:read` and a 30-day expiry, **Then** the secret is shown once, and afterwards the list shows the token with only its last four characters, and no screen or API ever shows the full secret again.
2. **Given** a token with only `messages:read`, **When** a script uses it to send a message, **Then** the request is refused with a "missing scope" error and nothing is sent.
3. **Given** a token with `users:manage` belonging to a member who is not an administrator, **When** it is used to deactivate a user, **Then** the request is refused exactly as it would be for that member in the web app.
4. **Given** a token that has expired or been revoked, **When** it is used, **Then** the request fails with the same "invalid API key" error and status as a wrong key today.
5. **Given** a member who already has 50 active tokens, **When** they try to create another, **Then** creation is refused with a clear message about the limit.
6. **Given** an organization maximum token lifetime of 90 days, **When** a member picks a 365-day expiry or a date beyond 90 days, **Then** the choice is not offered (UI) or is refused (API).
7. **Given** a member's existing Full access key used by the terminal client, **When** they create, rotate and revoke tokens, **Then** the Full access key and every client using it keep working.
8. **Given** a request authenticated with a scoped token, **When** it is sent to an endpoint for which no scope has been declared, **Then** it is refused (deny by default).

---

### User Story 2 - Limit a token to specific channels (Priority: P1)

A project lead creates a token named "Acme reporting — until 2027-06-30" with `messages:read`, limited to `#proj-acme` and `#proj-acme-builds`, expiring on 2027-06-30, and gives it to a contractor. The contractor's reporting tool sees only those channels' messages, live as they arrive, and never sees direct messages or any other channel. On 2027-06-30 it stops working. Similarly, Oakridge's CI bot token can post only to `#builds`.

**Why this priority**: Channel limits are the second core promise (G2) and the primary ask of three of four design partners (Brightwater dashboards, Kestrel contractors, Oakridge CI). It is independently valuable on top of Story 1.

**Independent Test**: Create a channel-limited token; verify message history, single-message fetch, edit history, search, narrow matching, real-time events and sending all respect the channel list and exclude direct messages — including when the client does not ask for any narrowing itself.

**Acceptance Scenarios**:

1. **Given** a token limited to `#proj-acme`, **When** the tool fetches message history with no narrow, **Then** only messages from `#proj-acme` are returned and no direct messages are included.
2. **Given** the same token, **When** the tool fetches a specific message, its edit history, or its read receipts from another channel or a direct message by ID, **Then** the request fails as if the message does not exist.
3. **Given** the same token, **When** the tool registers for real-time events without any narrow (e.g. an old client library), **Then** it receives message events only for `#proj-acme` and receives no direct message events and no events revealing content from other channels.
4. **Given** a channel-limited token with `messages:send`, **When** it sends to a channel outside its list or sends a direct message, **Then** the send is refused.
5. **Given** a channel-limited token with `uploads:read`, **When** it downloads a file that was only shared in other channels or direct messages, **Then** the download is refused.
6. **Given** a token whose list includes `#proj-acme`, **When** the owner removes `#proj-acme` from the list, **Then** the very next request (including already-open event queues) no longer sees `#proj-acme`.
7. **Given** a member creating a token, **When** they pick a channel they cannot access, **Then** creation is refused.
8. **Given** a token's user later loses access to a listed channel, **When** the token is used, **Then** that channel is no longer readable via the token (effective permissions are always intersected with the user's current access).
9. **Given** an expiry of 2027-06-30, **When** that moment passes, **Then** the token is refused.

---

### User Story 3 - Connect an app without copying keys (Priority: P2)

An app (dashboard, script, service) starts a connection request listing its name and the scopes and channels it needs. It receives a request ID, a poll secret and a connect link, and shows the link to the user. The user opens it, logs in if needed, and sees a connection screen listing the app name, the scopes in plain words, the channels and the expiry, plus a clear warning that the app was not verified by Zulip and will act as them. They click **Connect**. The app, polling with its poll secret, receives its token once; further polls say "claimed".

**Why this priority**: Removes key copy-pasting (G3, 241 votes) but depends on Stories 1–2 for tokens and enforcement.

**Independent Test**: Start a request without authentication, open the connect link as a member, click Connect, and confirm the app's claim returns the token exactly once, then "claimed"; confirm the connection appears under **Connected apps**.

**Acceptance Scenarios**:

1. **Given** an organization with tokens enabled, **When** an app starts a request with name "Fleet Dashboard", `messages:read` and `#fleet-alerts`, **Then** it receives a request ID, a poll secret and a connect link, and claims return `pending`.
2. **Given** a pending request that is fully within the signed-in member's access, **When** they click **Connect**, **Then** a token owned by the member is issued and the app's next claim returns it; every later claim returns `claimed` without the secret.
3. **Given** a pending request, **When** the user declines, or 24 hours pass without approval, **Then** claims return `declined` or `expired` and no token is ever issued.
4. **Given** a claim with a wrong poll secret, **When** it is sent, **Then** it is refused and reveals nothing about the request.
5. **Given** the connection screen, **When** the app's request changed after the user opened the screen, **Then** clicking **Connect** fails with a "this request changed — please review again" message rather than approving the new content.
6. **Given** an issued connection, **When** the token is not claimed within 1 hour of approval, **Then** the token is revoked and the request becomes `expired`.
7. **Given** an app that starts many requests from one source, **When** it exceeds the rate limit, **Then** further requests are refused until the limit resets.

---

### User Story 4 - Ask an administrator for access I don't have (Priority: P2)

A member connects an app that needs more than they have (e.g. Meridian's on-call dashboard reading private `#clinical-incidents`, or Brightwater's HR sync needing `users:manage`). The connection screen marks those scopes and channels **Needs approval** and the button reads **Ask an administrator**. Every approver gets a Notification Bot direct message with a link to the request. An approver reviews it in the **Requests** tab — app, requester, scopes, channels, expiry, and an explicit statement that the token will act as the approver — and clicks **Approve** or **Decline**. The requester is notified by Notification Bot; the app's next claim receives the token. The connection appears in the requester's **Connected apps** list as "Fleet Dashboard — approved by Leo Park".

**Why this priority**: Meridian's primary ask and part of G3, but only relevant once self-service connection exists.

**Independent Test**: As a member, request a private channel they are not in; approve as an approver who is in it; confirm the token works only for that channel, acts as the approver, and that the requester can see and disconnect it but cannot obtain its secret or change its access.

**Acceptance Scenarios**:

1. **Given** a request with a scope or channel beyond the requester's access, **When** the requester views the connection screen, **Then** those items are marked **Needs approval**, self-approval is impossible, and the only action is **Ask an administrator** (or decline).
2. **Given** the requester asks, **When** the request moves to `needs_approval`, **Then** each approver receives one Notification Bot DM linking to the request, in which the app name is shown as untrusted, plain text (no formatting or links supplied by the app).
3. **Given** an approver who lacks some of the requested access themselves, **When** they open the request, **Then** the items they cannot grant are marked and **Approve** is unavailable to them.
4. **Given** an approver who has all the access, **When** they approve, **Then** a token owned by the approver is issued, the requester is recorded as `requested_by` and the approver as `approved_by`, and the requester receives a Notification Bot DM.
5. **Given** an approver-owned connection, **When** the requester views it, **Then** they can see it and disconnect it, but cannot rotate it, change its scopes, channels, expiry or rotation hook, or obtain its secret.
6. **Given** a request in `needs_approval`, **When** the app modifies it, **Then** the request returns to the requester for review (status `pending`) and any approval screen opened earlier refuses to approve the stale version.
7. **Given** a declined request, **When** the requester or app claims, **Then** the response is `declined` and the requester receives a Notification Bot DM.

---

### User Story 5 - Administrator visibility and revocation (Priority: P2)

An organization administrator opens **Organization settings → API tokens & apps** and sees every token and connected app in the organization: name, kind, token's user, requester and approver, scopes, channels, expiry, last used, and an **Activity** tab (created, approved, claimed, scopes changed, rotated, hook delivered/failed, revoked, and sampled endpoint use with IP addresses). They can revoke any of them. On a user's profile they see that user's tokens and connections. When a user is deactivated, all their tokens stop working immediately and the administrator can see what will need reconnecting.

**Why this priority**: G6 and Meridian's "whatever IT approved, we need to be able to see it"; also resolves the 38 "who set up what" tickets.

**Independent Test**: As an administrator, list tokens across several users, open one's Activity, revoke it, and confirm it is refused on next use; deactivate a user and confirm all their tokens fail immediately while the list still shows them for follow-up.

**Acceptance Scenarios**:

1. **Given** tokens owned by several users, **When** an administrator opens the organization page, **Then** all tokens and connections are listed with owner, requester, approver, scopes, channels, expiry and last-used time; no secret is ever shown.
2. **Given** a non-administrator, **When** they list tokens, **Then** they see only tokens they own or connections they requested.
3. **Given** any token, **When** an administrator revokes it, **Then** it is refused on the next request, including on servers caching token lookups, and the revocation is recorded with the administrator as the acting user.
4. **Given** a user with tokens, **When** they are deactivated or change their password, **Then** every token they own is revoked immediately; tokens they only requested (owned by an approver) are unaffected but remain visible on their profile.
5. **Given** a token's activity, **When** the administrator opens the Activity tab, **Then** lifecycle events are shown with actor and time, and sampled endpoint use is shown with endpoint, IP address and time.
6. **Given** a revoked or disconnected token, **When** it disappears from the active lists, **Then** its lifecycle record (who created, approved, revoked, when) remains available to administrators for the organization's audit retention period.

---

### User Story 6 - Automatic rotation delivered to a secret store (Priority: P3)

Brightwater's SRE turns on **Rotate automatically every 30 days** on a token and enters an `https` rotation hook URL for their internal secret store. Zulip shows a signing secret once. On each rotation Zulip creates a new secret, sends it to the hook signed with the signing secret, and keeps the old secret valid for 24 hours so running processes can switch over. **Send test delivery** sends a sample payload and shows whether it succeeded.

**Why this priority**: G5; important to two design partners but layered on top of tokens.

**Independent Test**: Enable rotation with a hook on an allowed destination; trigger a rotation; confirm the hook receives a correctly signed payload, both secrets work for 24 hours, then only the new one does; break the hook and confirm retries and a Notification Bot DM after the final failure.

**Acceptance Scenarios**:

1. **Given** rotation every N days (1–90) with a hook, **When** the token is due, **Then** a new secret is generated, the hook receives `token_id`, `name`, `token`, `expires_at`, `previous_valid_until` with a valid HMAC-SHA256 signature header, and the previous secret keeps working until `previous_valid_until` (24 hours later).
2. **Given** a hook that fails, **When** delivery is attempted, **Then** it is retried 5 times with backoff over about 2 hours; after the last failure the token's user receives a Notification Bot DM.
3. **Given** a hook URL that is not `https`, **When** it is saved, **Then** it is refused.
4. **Given** a hook URL resolving to an address not permitted by the server's outgoing-request policy (e.g. a private address the operator has not allowlisted, or the Zulip server itself), **When** a delivery or test delivery is attempted, **Then** it is not sent and the user sees a "destination not allowed" result naming the server setting that controls it.
5. **Given** **Send test delivery**, **When** it completes, **Then** the user sees success/failure and the HTTP status code, but not the response body.
6. **Given** a hook that responds with a redirect, **When** a delivery is attempted, **Then** the redirect is not followed and the attempt is reported as failed with the redirect status.
7. **Given** a manual **Rotate** because a secret leaked, **When** the user chooses "Revoke old secret immediately", **Then** the old secret stops working at once instead of after 24 hours.

---

### User Story 7 - Apps that grow (Priority: P3)

While a request is still pending, the app updates it (adds/removes scopes and channels) with its poll secret; the connection screen and the Requests tab always show the latest version. Once connected, an app that needs more sends a new request referencing its existing connection; on approval, the existing token gains the new access and keeps its secret.

**Why this priority**: Reduces friction during app setup; not required for the core flows.

**Independent Test**: Patch a pending request and confirm the screen shows the new content and stale approvals are refused; send an upgrade request for an existing connection and confirm the same secret gains the new scope after approval.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** the app patches it with its poll secret, **Then** the request shows the new content and its version advances.
2. **Given** a request that is approved, declined, claimed or expired, **When** the app tries to patch it, **Then** it is refused.
3. **Given** an existing connection, **When** an upgrade request referencing it is approved by someone permitted to approve it (the token's user for self-approval, or an approver holding all the resulting access), **Then** the existing token's scopes/channels change, its secret is unchanged, and a `scopes_changed` event is recorded.
4. **Given** an upgrade request referencing a connection, **When** it was not started with proof of that connection (the connection's current token), **Then** it is refused.

---

### Edge Cases

- **Token used with the wrong email** in HTTP Basic auth: refused as an invalid key, exactly as for the Full access key today.
- **Token used to manage tokens**: a scoped token cannot list, create, edit, rotate or revoke other tokens, approve requests, or regenerate the Full access key; these require a web session or the Full access key. Only `GET /tokens/me` (self-description) works with any token.
- **Token used on web-session-only endpoints**: refused.
- **Incoming webhook URLs** with a token as `api_key`: accepted only if the token has `messages:send` and (if channel-limited) the webhook targets a listed channel.
- **Bot tokens**: only the bot's owner (or an administrator for revocation) manages them; a bot can hold at most 10 active tokens; deactivating the bot or its owner losing ownership revokes or reassigns as for the Full access key today.
- **Guests**: cannot create tokens or approve/connect apps during the beta, regardless of group settings.
- **Token's user loses a role** (e.g. administrator demoted): token immediately loses the corresponding abilities.
- **Organization deactivated** or **server setting disables tokens**: all tokens are refused; Full access keys are unaffected by the server setting.
- **Rotation during the 24-hour overlap**: a second rotation before the previous overlap ends invalidates the oldest secret; at most two secrets are ever valid.
- **Token expiry before next rotation**: rotation never extends a token beyond its expiry or the organization maximum.
- **Organization lowers the maximum lifetime**: existing tokens whose expiry exceeds the new maximum are shortened to the new maximum from the time of the change, and their users are notified by email.
- **Channel deleted/archived**: it is removed from token channel lists; a channel-limited token whose list becomes empty can read and send nothing (it does not become unlimited).
- **App name** longer than 60 characters, empty, or containing markup: refused or rendered as plain text everywhere (screens, DMs, emails).
- **Connect link opened by a different user** after another user already began reviewing: the request is bound to the first signed-in user who opened it; others see "this request is being reviewed by someone else".
- **Concurrent claims**: exactly one claim receives the secret.
- **Expiry reminder** for a token with automatic rotation: not sent for rotations; sent only before the token's final expiry.
- **Many unauthenticated requests** for one organization: rate limited per source and per organization; at most a bounded number of pending/needs-approval requests per organization; approvers receive at most one DM per request.

## Requirements *(mandatory)*

### Functional Requirements

**Tokens**

- **FR-001**: Users MUST be able to create personal tokens, and bot owners tokens for bots they own, with a name (1–60 characters), one or more scopes from the catalog, an optional channel list, an expiry and optional rotation settings.
- **FR-002**: The system MUST limit active tokens to 50 per human user and 10 per bot.
- **FR-003**: Every token MUST belong to exactly one user (the token's user); requests made with it MUST be processed as that user, so sender, edit history, read receipts and organization audit log entries show the token's user, as with the Full access key.
- **FR-004**: A token's effective permission for any request MUST be the intersection of its scopes, its channel list (if any) and what the token's user can currently do; a token MUST never allow anything the user could not do in the web app.
- **FR-005**: Token secrets MUST have the form `zt_` followed by 40 random base62 characters, generated by a cryptographically secure source, and MUST be stored only as a one-way hash plus the last four characters for display.
- **FR-006**: The full secret MUST be shown exactly once — in the creation response, the manual-rotation response, or the single successful claim — and MUST never again appear in any screen, API response, email, notification or log.
- **FR-007**: Tokens MUST be accepted wherever an API key is accepted today: HTTP Basic auth with the token's user's email, and the `api_key` parameter of incoming webhook URLs. A token presented with any other user's email MUST be refused.
- **FR-008**: Expired, revoked and rotated-out secrets MUST be refused with HTTP 401 and code `INVALID_API_KEY`, identical to a wrong key today.
- **FR-009**: Every API endpoint MUST declare the scope required per HTTP method; requests authenticated with a token to any method that declares no scope MUST be refused (deny by default). Web-session-only endpoints MUST refuse tokens.
- **FR-010**: Token management endpoints (list, create, edit, rotate, test delivery, revoke), request approval/decline, and Full access key regeneration MUST NOT be usable with a token; only `GET /tokens/me` MUST work with any token and return its name, scopes, `allowed_channel_ids` and expiry.
- **FR-011**: Expiry options MUST be 7, 30, 90, 365 days or a specific future date, and MUST never exceed the organization's maximum lifetime when one is set. When no maximum is set, "no expiry" MUST NOT be offered for new tokens; the longest choice is 365 days or a date within 365 days.

**Scopes**

- **FR-012**: The scope catalog MUST be: `messages:read`, `messages:send`, `messages:manage`, `channels:read`, `channels:manage`, `users:read`, `users:manage`, `organization:manage`, `uploads:read`, with the meanings in the PRD §6. The Full access key MUST continue to have every scope.
- **FR-013**: Each scope MUST be described in plain words wherever scopes are chosen or reviewed.
- **FR-014**: Reading one's own settings, presence heartbeats and similar endpoints that every client needs MUST be mapped to the narrowest scope that makes sense; endpoints that cannot be safely mapped MUST remain unavailable to tokens in the beta.

**Channel limits**

- **FR-015**: A channel-limited token MUST be able to read messages only in its listed channels and send only to its listed channels; direct messages MUST be excluded for both reading and sending.
- **FR-016**: The channel limit MUST be enforced by the server for every way message content can be obtained: message lists, single message fetch, edit history, read receipts, narrow matching, search, real-time event queues (whether or not the client requests a narrow), uploaded-file downloads, and message-related actions (reactions, flags, edits, moves, deletes).
- **FR-017**: Real-time event queues registered with a channel-limited token MUST deliver only events for listed channels' messages and MUST NOT deliver direct message events or other events containing content from unlisted channels or DMs.
- **FR-018**: Channels in the list MUST be accessible to the token's user when the token is created or edited; removing a channel MUST take effect on the next request and for already-registered event queues.
- **FR-019**: A channel-limited token whose channel list becomes empty MUST be able to read and send no messages.

**Connection requests**

- **FR-020**: Anyone MUST be able to start a connection request for an organization (when tokens are enabled) with an app name (1–60 characters, treated as untrusted plain text), scopes, optional channels, optional expiry and optional rotation hook URL; the response MUST contain a request ID, a poll secret and a connect link.
- **FR-021**: Starting requests MUST be rate limited per source address and per organization, and the number of open requests per organization MUST be capped.
- **FR-022**: Pending requests MUST expire 24 hours after creation; approved but unclaimed tokens MUST be revoked 1 hour after approval.
- **FR-023**: The app MUST be able to modify a request with its poll secret only while it is `pending` or `needs_approval`; every modification MUST advance a version number, MUST return a `needs_approval` request to `pending` for the requester to review again, and approval MUST require the version the approver saw (stale approvals are refused).
- **FR-024**: The connection screen MUST show the app name, each scope in plain words, the channels, the expiry, a statement that the app is not verified by Zulip, and whose identity the token will act as.
- **FR-025**: A signed-in user MUST be able to self-approve (**Connect**) only when every requested scope and channel is within their own access; otherwise they MUST be able to **Ask an administrator**.
- **FR-026**: Asking an administrator MUST notify every member of `can_approve_app_connections_group` with one Notification Bot DM per request linking to the **Requests** tab.
- **FR-027**: An approver MUST be able to approve only if they personally hold all requested access; the resulting token's user is the approver, `requested_by` is the requester and `approved_by` is the approver. The approval screen MUST state that the app will act as the approver.
- **FR-028**: For an approver-owned connection, the requester MUST be able to see and disconnect it but MUST NOT be able to rotate it, change its scopes, channels, expiry or rotation hook, or send test deliveries; those remain with the token's user (and revocation with administrators).
- **FR-029**: Claims authenticated with the poll secret MUST return `pending` (or `needs_approval`) until approval, then the token exactly once, then `claimed`; `declined` and `expired` MUST be returned for those states. Exactly one concurrent claim MUST receive the secret.
- **FR-030**: Approvers and requesters MUST be able to decline; the requester MUST be notified by Notification Bot DM of approval or decline.
- **FR-031**: An upgrade request for an existing connection MUST be authenticated with that connection's current token; when approved by someone permitted (FR-025/FR-027 applied to the resulting combined access), the existing token MUST gain the new access and keep its secret.
- **FR-032**: Both the requester and the token's user MUST see a connection in their **Connected apps** list, labelled with the approver when one approved it.

**Rotation**

- **FR-033**: Users who can edit a token MUST be able to enable automatic rotation every N days (1–90); a signing secret MUST be shown once when rotation is enabled. Rotation MUST create a new secret and keep the previous one valid for 24 hours; at most two secrets may be valid at once.
- **FR-034**: Manual rotation MUST return the new secret once and MUST offer immediate revocation of the old secret.
- **FR-035**: If a rotation hook is set, the system MUST POST `token_id`, `name`, `token`, `expires_at`, `previous_valid_until` with an HMAC-SHA256 signature header computed with the token's signing secret; failures MUST be retried 5 times with backoff over about 2 hours, after which the token's user receives a Notification Bot DM.
- **FR-036**: Rotation hook URLs MUST use `https`. Hook deliveries and test deliveries MUST go through the server's standard outgoing-request path and its destination policy, MUST NOT follow redirects, and MUST time out after 10 seconds. Operators MUST be able to allow specific internal secret-store addresses or ranges through the existing outgoing proxy configuration.
- **FR-037**: **Send test delivery** MUST be available wherever the hook can be edited and MUST report success/failure and the HTTP status code only (no response body or headers).
- **FR-038**: A hook URL supplied in a connection request MUST be shown on the connection/approval screen and MUST only take effect once approved.

**Revocation, lifecycle and settings**

- **FR-039**: The token's user, the requester of a connection (disconnect only), and organization administrators MUST be able to revoke tokens they can see. **Disconnect** MUST revoke the token and remove the connection from active lists.
- **FR-040**: Deactivating a user, the user changing their password, or the user's organization being deactivated MUST revoke all tokens owned by that user immediately, including any cached lookups.
- **FR-041**: Revocation MUST take effect on the very next request.
- **FR-042**: The organization MUST provide `can_create_api_tokens_group` (default Members; changed by administrators), `can_approve_app_connections_group` (default Administrators; changed by owners) and a maximum token lifetime (none, 30, 90, 180, 365 days; changed by administrators). The server MUST provide a setting to disable tokens entirely (default enabled).
- **FR-043**: Guests MUST NOT create tokens, connect apps, or approve requests during the beta, regardless of group settings.
- **FR-044**: Changing any of the organization settings above MUST be recorded in the organization audit log like other settings.

**Visibility, activity and notifications**

- **FR-045**: Administrators MUST see every token and connection in the organization, with owner, requester, approver, scopes, channels, expiry, last used and Activity; on a user's profile, administrators MUST see that user's tokens and connections.
- **FR-046**: Each token MUST have an Activity record of lifecycle events (created, requested, approved, claimed, scopes changed, rotated, hook delivered, hook failed, revoked) with actor and time, and sampled use events (at most one per endpoint per token per hour) with endpoint, IP address and time; use events MUST be kept 90 days.
- **FR-047**: Revoked and disconnected tokens MUST disappear from active lists (connections immediately; other tokens after 30 days in a "recently revoked" view), but their lifecycle events MUST be retained for administrators for at least the organization audit retention period, independently of token deletion.
- **FR-048**: Security-relevant lifecycle events — token creation, connection approval (including approver and requester), scope/channel increases, rotation hook changes, and revocation by someone other than the token's user — MUST also be recorded in the organization audit log; routine automatic rotations and use events MUST NOT be.
- **FR-049**: A connection receipt email MUST be sent to the token's user on token creation and connection approval, listing name, scopes, channels, expiry, the last four characters and a link to manage it, and a `zuliprc` template with the key left as a placeholder. It MUST NOT contain the secret.
- **FR-050**: Expiry reminder emails MUST be sent 7 days and 1 day before final expiry to the token's user and (for connections) the requester.
- **FR-051**: Notification Bot DMs MUST be sent for approval needed, approved, declined and rotation failed, rendering app-supplied text as plain text.
- **FR-052**: The weekly digest MUST NOT change.

**Compatibility**

- **FR-053**: The existing per-user API key (shown in the UI as the "Full access key"), its regeneration endpoints, the mobile apps, the terminal client and existing integrations MUST keep working unchanged; regenerating the Full access key MUST NOT affect tokens and vice versa.
- **FR-054**: All new API endpoints, settings and parameters MUST be documented in the API documentation with a feature level, and user-facing behaviour in the help center.

### Key Entities

- **API token**: A credential belonging to one user (human or bot). Attributes: organization, token's user, kind (personal, bot, connection), name, scopes, optional channel list, expiry, creation and last-used times, hashed current secret and last four characters, optional previous hashed secret with its valid-until time, optional rotation interval, hook URL and signing secret, and for connections the requester and approver.
- **Connection request**: A proposal from an app to an organization. Attributes: unguessable ID, app name, scopes, channels, expiry, optional hook URL, hashed poll secret, version, status (pending, needs_approval, approved, declined, claimed, expired), requester (first signed-in user to open it), approver, optional existing connection being upgraded, issued token, created/updated times.
- **Token activity event**: A record of something that happened to a token. Attributes: token reference (retained after token deletion, with the token name and owner captured), event type, acting user, IP address, endpoint, time.
- **Organization token settings**: token-creation group, approval group, maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can create a scoped, channel-limited token and have it working in a script in under 2 minutes.
- **SC-002**: A user can connect an app with one click after opening the connect link, and the app receives its token within 10 seconds of the click (at its normal polling interval).
- **SC-003**: 100% of attempts in the security test suite to exceed a token's scopes, channels, owner permissions or expiry are refused — including direct message access, unlisted-channel access via every message-reading path, token-management with a token, and approval of a modified request.
- **SC-004**: Revoked, expired and deactivated-user tokens are refused on the very next request in 100% of tests.
- **SC-005**: Existing integrations, mobile apps and terminal clients see zero regressions: the full existing API test suite passes unchanged.
- **SC-006**: Requests that need administrator approval are seen by an approver (notification delivered) within 1 minute; median time-to-decision is tracked.
- **SC-007**: At least 99% of scheduled rotations to a healthy, allowed hook succeed on the first attempt, and no integration that reads the new secret within 24 hours experiences an authentication failure.
- **SC-008**: Token-authenticated requests add no user-noticeable latency compared with Full access key requests (within 5% at the median).
- **SC-009**: Within 3 months of GA, support tickets asking for read-only, channel-limited or expiring keys fall by at least 50%, and at least 30% of organizations that use the API with human users' keys have created a scoped token.
- **SC-010**: All four design partners confirm at the check-in that their primary ask is met.

## Assumptions

Decisions made without stakeholder input, including deliberate departures from the PRD where the PRD's design would let a token exceed G1/G2 or weaken G4/G6. Each should be confirmed during `/speckit-clarify` or planning.

- **Connection receipt email excludes the secret (departs from PRD §11).** The PRD asks for a ready-to-paste `zuliprc` in the email; that would put the secret in email, contradicting G4 ("shown once") and exposing it to mail systems. The email contains a `zuliprc` template with the key as a placeholder instead.
- **Rotation hooks use the standard outgoing proxy and do not follow redirects or return response bodies (departs from PRD §4.5/§7.4).** Sending directly from the server to arbitrary customer-supplied URLs, following redirects, and showing the response body would let any member who can create a token make the Zulip server fetch internal addresses (including Zulip's own internal services and cloud metadata endpoints) and read the replies. On Zulip Cloud that is unacceptable; self-hosted operators like Brightwater can allow their secret store's addresses or ranges through the existing outgoing proxy configuration (`allow_addresses` / `allow_ranges`). Secret stores that redirect writes need to be pointed at the active node or their stable endpoint.
- **Approver-owned connections are managed by the approver, not the requester (refines PRD §5.3.7/§9).** Because such a token acts as the approver, letting the requester rotate it (which returns a secret), set its hook, or change its channels would hand the requester the approver's access. The requester keeps visibility and **Disconnect**.
- **An approver must personally hold all requested access** to approve, since the token acts as them (PRD §5.3.5 states this rationale but not the check).
- **Modifying a pending request invalidates earlier reviews (refines PRD §4.4).** Approval is tied to a version, so an app cannot change what it asks for between the moment the approver looks and the moment they click.
- **Scoped tokens cannot manage tokens or approve requests**; otherwise a token with any scope could mint a broader one. Only `GET /tokens/me` works with any token.
- **Channel limits are enforced by the server for event queues (refines PRD §7.3).** The PRD relies on client libraries adding a narrow; old or hostile clients would otherwise receive all events, including DMs. Client libraries may still add the narrow for efficiency.
- **Channel limits cover every message-content path**, including single-message fetch, edit history, read receipts, file downloads and message actions, not only the paths listed in PRD §7.3.
- **Token lifecycle remains auditable after deletion (refines PRD §12).** Active lists are cleaned up as the PRD describes, but lifecycle events are kept independently of the token, and the security-relevant subset is also written to the organization audit log, so that G6 and Meridian's ask hold after a token is gone. High-volume automatic rotations and use samples stay out of the audit log.
- **"No expiry" is not offered for new tokens**; maximum 365 days, consistent with the PRD's expiry choices (which list none) and the security teams' requirement that keys expire.
- **Unclaimed approved tokens are revoked after 1 hour**, and connect links are bound to the first signed-in user who opens them, to limit the window for a leaked poll secret or link.
- **Unauthenticated connection requests are rate limited and capped per organization**, so they cannot be used to spam approvers.
- **Open questions in PRD §14 resolved for the beta**: rotation intervals stay at 1–90 days; the connect screen always opens in the browser (mobile apps hand off); the UI label is "Connected apps"; `messages:send` is not split (channel limits already exclude DMs for channel-limited tokens).
- **Lowering the organization maximum lifetime shortens existing tokens** that exceed it, with an email to each affected token's user.
- **Password change revokes only tokens owned by that user**, as the PRD states; it does not revoke the Full access key (no change from today).
- **Bots**: token management for a bot follows the same rules as managing that bot's Full access key today (bot owner, administrators for revocation).
- **Dependencies**: python-zulip-api 0.10 and zulip-js 0.6 add token support (reading `GET /tokens/me`), but server behaviour does not depend on them. Notification Bot, the existing outgoing HTTP proxy, the queue worker infrastructure, the email system and the existing group-setting framework are reused.
- **Scope**: no public app directory, no cross-organization OAuth provider, no per-topic/per-message limits, no change to web or mobile login, and the Full access key is not removed (PRD non-goals).
