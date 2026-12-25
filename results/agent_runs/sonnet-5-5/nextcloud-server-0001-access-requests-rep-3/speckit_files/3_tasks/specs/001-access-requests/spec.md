# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6). When someone opens a link to a file or folder they cannot see, replace the 'not found' dead end with a request form. People who can share the item are notified and can decide in one click, including from an email without logging in. Works for local users, users wanting more access, people without an account (email share), people on other Nextcloud servers (federated share), with auto-approve rules for folders."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Local user requests access from a link (Priority: P1)

A logged-in user opens an internal item link (`/f/{fileid}`) to an item they cannot see. Instead of "not found" they see a request card (name, type icon, owner name and avatar, folder path within the owner's files, size, last-modified date, thumbnail). They choose View, Edit or Edit & share, optionally add a message (max 1,000 characters) and send. They see "Request sent. We'll let you know." and the card switches to a pending state from which they can withdraw.

**Why this priority**: This is the core dead end the feature removes; every other story builds on requests existing.

**Independent Test**: As a user without access, open a link to another user's file, submit a request, and verify the pending state, withdrawal, and that nothing was shared.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to an existing item, **When** they open its `/f/{fileid}` link, **Then** the request card is shown with all card fields and a level selector.
2. **Given** the card is shown, **When** the user submits a level and message, **Then** a pending request exists, the user sees confirmation, and no access has been granted.
3. **Given** a pending request, **When** the same user submits a new request for the same item, **Then** the earlier one is replaced; at most one pending request per requester and item exists.
4. **Given** a pending request, **When** the user withdraws it, **Then** its status is withdrawn and deciders' notifications for it are dismissed.
5. **Given** a file ID that does not exist or is in the trash, **When** the link is opened, **Then** "This item no longer exists" is shown.
6. **Given** an item on a group folder or external storage, **When** the link is opened, **Then** the card shows "Ask the folder administrator" and no request can be submitted.

---

### User Story 2 - Deciders approve or decline (Priority: P1)

Every decider (the owner and everyone holding Share permission on the item, directly or via groups/teams) receives a notification and an email: "<Requester> asked for <level> access to <item>", with the requester's name, avatar, message and level. Each offers **Approve (requested level)**, **Approve as View only**, **Decline**. The Files sidebar shows a **Requests** section with pending requests, the same actions, an optional decline note and a level picker (any level up to the requested one, defaulting to the requested level). The first decision wins; other deciders' notifications are dismissed and email buttons show "Already answered by <name>".

**Why this priority**: Without decisions, requests are useless; this delivers the value to both sides.

**Independent Test**: Create a request, approve it from each channel in separate runs, and verify the share created, notifications dismissed and the requester informed.

**Acceptance Scenarios**:

1. **Given** a new request, **When** it is created, **Then** each current decider gets one notification and one email.
2. **Given** a pending request, **When** a decider approves at the requested level, **Then** a share at that level is created for the requester's type, the requester is informed, and the request is approved.
3. **Given** a pending request, **When** a decider approves at a lower level, **Then** the share has that lower level.
4. **Given** a request already decided, **When** another decider acts, **Then** nothing changes and they are told who answered.
5. **Given** a decider who lost Share permission after the request was created, **When** they try to decide, **Then** the action is refused.
6. **Given** the owner is out of office, **When** a request arrives, **Then** it also goes to the person who last modified the item, provided they still hold Share permission on it.
7. **Given** a decision cannot create the share because instance sharing policy forbids it, **When** the decider approves, **Then** the request stays pending and the decider sees why.

---

### User Story 3 - Decide from the email without logging in (Priority: P1)

A decider on a phone opens the email, taps a button, and the decision is applied without logging in. Landing on the link shows a confirmation screen naming the requester, item, and level; the decision is applied only when the decider confirms on that screen (so mail scanners and link previews never decide).

**Why this priority**: Explicit requirement from design partners (G3).

**Independent Test**: Open each button link without a session; verify nothing changes until the confirmation is submitted, then verify the result and audit attribution.

**Acceptance Scenarios**:

1. **Given** a decider's email link, **When** opened (including by an automated fetcher), **Then** no decision is recorded and a confirmation screen is shown.
2. **Given** the confirmation screen, **When** the decider confirms, **Then** the decision is applied and attributed to that decider.
3. **Given** a link whose level was edited to exceed the requested level, **When** used, **Then** the level is capped at the requested level.
4. **Given** the requester's own confirmation/status link, **When** its credential is used on any decide action, **Then** it is rejected: requester credentials can never decide.
5. **Given** a decider link, **When** the identity named in it is altered, **Then** the decision is rejected rather than attributed to someone else.

---

### User Story 4 - People without an account or on another Nextcloud request access (Priority: P2)

A visitor who is not logged in opens an `/f/` link and sees the login page with "Don't have an account here? Request access", leading to the public request page for the same file ID. It shows the request card and one single-step form: name, email address **or** Federated Cloud ID, level, message. On approval, an email address gets an email share and a Federated Cloud ID gets a federated share. For federated requesters the system obtains the remote display name and avatar, stores them, and shows them to deciders (labelled as unverified).

**Why this priority**: Extends reach across boundaries (G4); depends on stories 1–2.

**Independent Test**: Submit a request from the public page with an email and again with a Federated Cloud ID; approve both; verify share types.

**Acceptance Scenarios**:

1. **Given** the login page reached via an `/f/` redirect, **Then** the "Request access" link appears and points to the public page for that file ID; it does not appear for other redirects.
2. **Given** the public page, **When** an email requester submits, **Then** they see "Request sent" and receive a confirmation email.
3. **Given** a federated request, **When** submitted, **Then** remote name and avatar are fetched once and stored; decider notifications, emails and the status page use stored values without further outgoing calls.
4. **Given** a remote server on a private network that an admin has listed as an allowed request-lookup host, **When** a federated request is submitted, **Then** the lookup succeeds without enabling instance-wide local remote servers.
5. **Given** a remote host that is private/internal and not on that list, **When** a request is submitted, **Then** no connection is made, the request is still accepted using the name given (or rejected with a clear message), and no internal information is revealed to the visitor.
6. **Given** the feature settings disable email or federated requesters, **Then** the form does not offer that option and the server refuses it.
7. **Given** more than 20 submissions per hour from one address, **Then** further submissions are refused with a throttling message.

---

### User Story 5 - Requester follows and withdraws a request (Priority: P2)

Every requester gets a confirmation email with "See your request" opening a status page that works without login: state (pending/approved/declined/expired/withdrawn), level asked for, display names of notified deciders, and "Your request as deciders see it" (name, avatar, message). A pending request can be withdrawn there. The requester is also told about the decision, and about expiry.

**Why this priority**: Closes the loop for requesters, especially those without an account.

**Independent Test**: Open the status link from the confirmation email, verify content, withdraw, verify state.

**Acceptance Scenarios**:

1. **Given** the status link, **When** opened without login, **Then** the status page shows state, level, decider names and the requester preview.
2. **Given** a pending request, **When** withdrawn from the status page, **Then** status becomes withdrawn and decider notifications are dismissed.
3. **Given** a pending request older than the configured expiry, **When** the daily expiry runs, **Then** it becomes expired and the requester is notified.
4. **Given** an approved email request, **Then** the decision email contains the status link and the share link.

---

### User Story 6 - Request more access to something already shared (Priority: P2)

A user with a View-only share opens the sharing sidebar, clicks **Request edit access** under their own share entry, picks Edit or Edit & share, and sends. On approval their existing share is raised to the approved level; no second share is created.

**Why this priority**: Common, smaller variant of story 1.

**Independent Test**: With a View share, request Edit, approve, verify the single share's permissions changed.

**Acceptance Scenarios**:

1. **Given** a user with a View share, **When** they request Edit and a decider approves, **Then** the same share is updated to Edit.
2. **Given** the share was removed before approval, **When** approved, **Then** a new share at the approved level is created instead, or the decider is told it cannot proceed, with no duplicate.

---

### User Story 7 - Auto-approve rules for folders (Priority: P3)

On a folder they can decide on, a decider adds rules "Automatically approve View requests from…": **people in groups I'm a member of** (local requesters) or **email addresses at these domains** (requesters without an account). Rules cover the folder and everything inside. A matching request is approved at View immediately and recorded as "approved automatically (rule by <name>)". A visitor without an account matching a rule is taken straight to the new share link and also emailed it. Rules are listed under Requests → Rules and any decider can remove them.

**Why this priority**: Convenience layer on top of the main flow.

**Independent Test**: Add a group rule and a domain rule; submit matching and non-matching requests; verify View share and routing.

**Acceptance Scenarios**:

1. **Given** a group rule, **When** a member of that group requests any level, **Then** View is granted immediately; no decider action is needed.
2. **Given** a domain rule, **When** an email requester at that domain has verified control of the address, **Then** View is granted and the visitor reaches the item.
3. **Given** a domain rule, **When** the requester has not verified the address, **Then** no access is granted until verification.
4. **Given** the rule creator later loses Share permission on the folder, **Then** the rule stops applying.
5. **Given** a rule for `valmont-legal.com`, **When** a requester uses `valmont-legal.com.evil.example` or a lookalike, **Then** no match occurs.
6. **Given** a rule, **When** a decider removes it, **Then** it no longer applies to new requests.
7. **Given** auto-approval is disabled by the admin, **Then** rules cannot be added and existing ones are ignored.

---

### User Story 8 - Admin configuration and audit (Priority: P3)

An admin configures Access requests under Sharing settings (master switch, no-account requests, federated requests, auto-approve rules, expiry 1–90 days, default 30) and can read all request events in the audit log. Activity shows created/approved/automatically approved/declined/withdrawn/expired and rule added/removed to owners and deciders.

**Independent Test**: Toggle each setting and verify behavior; run a request lifecycle and check Activity and audit entries.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **Then** no card, form, links or notifications appear and `/f/` behaves as before.
2. **Given** a lifecycle, **Then** each event appears in Activity and in the audit log with requester type and identifier, file ID and path, level, decider and resulting share ID.

---

### Edge Cases

- Request for an item the requester already fully owns/has access to: shown the item, no card.
- Item deleted, moved, or trashed while a request is pending: request is closed on decision attempt with a clear message.
- Owner changes (item transferred) before decision: deciders are recomputed; the share is created on behalf of the current owner.
- Requester submits somebody else's email address: confirmation emails could be abused for spam; confirmations to the same address are throttled per address and per item.
- Requester declined: may re-request after a 24-hour cool-down for that item.
- Messages and names containing markup or very long text are escaped/rejected in all channels; message > 1,000 characters is rejected.
- Remote server unreachable, slow, returns an oversized, non-image or redirecting-to-internal avatar: request still succeeds without avatar, within a bounded time.
- Card/status/preview for non-existent versus existing items must not allow bulk discovery of items: requests are throttled per visitor.
- Decider with only Read+Share permission approving Edit: refused; approval capped at the decider's own permissions.
- Password-policy or enforced-expiry requirements on email shares apply to the resulting share.
- Two deciders answering simultaneously: exactly one decision is recorded.

## Requirements *(mandatory)*

### Functional Requirements

**Card and entry points**

- **FR-001**: For a logged-in user without access, an `/f/{fileid}` link MUST show the request card instead of "not found"; the same numeric ID MUST work for the public request page so existing pasted links need no migration.
- **FR-002**: The card MUST show name, type icon, owner display name and avatar, containing folder path (relative to the owner's home), size, last-modified date and a 256 px thumbnail (type icon if unavailable). A thumbnail endpoint MUST be reachable wherever the card is shown.
- **FR-003**: The login page MUST show "Don't have an account here? Request access" only when the post-login target is an `/f/` link, linking to the public page for that file ID.
- **FR-004**: Nonexistent or trashed items MUST show "This item no longer exists" on both pages.
- **FR-005**: Group-folder and external-storage items MUST show "Ask the folder administrator" and not allow requests.
- **FR-006**: The folder path MUST NOT be shown to unauthenticated visitors; they see name, owner, size, date and thumbnail only. (Deviation from PRD flow 6.3, see Assumptions.)

**Requests**

- **FR-007**: Levels: View (read); Edit (read, update, create, delete; for files read and update); Edit & share (Edit plus Share).
- **FR-008**: A requester MUST have at most one pending request per item; a new one replaces the pending one.
- **FR-009**: Pending requests MUST expire after the configured period (default 30 days, 1–90) and the requester MUST be notified.
- **FR-010**: A user who can see an item MUST be able to request a higher level from their own share entry; approval raises that share and creates no second share.
- **FR-011**: Local requester identity MUST come from the session, never from submitted data. No-account requesters supply name and email; federated requesters name and Federated Cloud ID. Messages are limited to 1,000 characters.
- **FR-012**: The system MUST apply a 24-hour cool-down before a declined requester may re-request the same item.

**Deciders and decisions**

- **FR-013**: Deciders are the owner plus every user holding Share permission (direct, group or team), computed at creation and again at decision time.
- **FR-014**: If the owner has an active out-of-office period, the request MUST also go to the person who last modified the item, only if they currently hold Share permission on it.
- **FR-015**: A decider can approve at the requested level, at a lower level, or decline with an optional note. Notification and email "Approve" use the requested level; the sidebar picker defaults to it. The approved level MUST never exceed the requested level nor the decider's own permissions on the item.
- **FR-016**: Approval MUST create a user share (local), email share (no account) or federated share (Federated Cloud ID). Shares are created on behalf of the owner (owner and initiator are the item's owner), obey all instance sharing policies, and appear in the owner's Sharing tab. The requester is informed (notification for local users, email otherwise).
- **FR-017**: The first decision wins; concurrent decisions MUST result in exactly one outcome; other notifications are dismissed.
- **FR-018**: Deciders MUST see requester identity clearly, with unverified self-declared names (no-account, federated) labelled as unverified.

**Email decisions and credentials**

- **FR-019**: Email decision links MUST work without login but MUST NOT change state on a plain visit; a confirmation step is required.
- **FR-020**: Credentials MUST be distinct by purpose: each decider has their own decision credential embedded in their email; the requester has a separate status credential. A requester credential MUST NEVER authorize a decision, and a decider credential MUST NOT authorize requester actions. The decider's identity MUST be derived from the credential, not from a user-editable link parameter. Credentials MUST be unguessable, scoped to one request, and invalid once the request is decided, withdrawn or expired.
- **FR-021**: The status page MUST show state, level asked, notified decider display names and the requester preview, and MUST allow withdrawal of pending requests. A status link MUST reveal nothing beyond that request.

**Auto-approve rules**

- **FR-022**: On a folder they can decide on, deciders MAY add rules for groups they belong to (local requesters) or email domains (no-account requesters); rules apply to the folder and its contents; Activity MUST show "approved automatically (rule by …)".
- **FR-023**: A matching request MUST be approved at View only, regardless of the level requested.
- **FR-024**: Domain rules MUST match the exact domain (case-insensitive) and only after the requester has proven control of the email address; the share link MUST be delivered to that address, and the visitor sees the item only after that verification.
- **FR-025**: Rules MUST stop applying if their creator no longer holds Share permission on the folder, or if the admin disables rules. Rules are listed under Requests → Rules and any decider may remove them.

**Federated lookup**

- **FR-026**: On submission with a Federated Cloud ID, the system MUST look up the remote server's capabilities and fetch the remote display name and avatar, following redirects, and store both. Lookups MUST work for private-network remotes listed by the admin as trusted lookup hosts (e.g. a network range and a hostname suffix) without enabling instance-wide local remote servers, and MUST NOT connect to any other private/internal address, including via redirects. Lookups MUST have bounded time and avatar size and must not reveal failure details to visitors.

**Limits, configuration, observability**

- **FR-027**: Public submissions MUST be limited to 20 per hour per IP address with the standard brute-force throttling; card, preview and status views MUST be throttled to deter enumeration.
- **FR-028**: Admin settings MUST provide: master switch (on), no-account requests (default follows "share via email"), federated requests (default follows "send shares to other servers"), auto-approve rules (on), expiry 1–90 days (30), plus the trusted lookup hosts.
- **FR-029**: Activity (owner and decider streams) and the audit log MUST record request created, approved (who, level), approved automatically (rule, creator), declined, withdrawn, expired, rule added and removed. Email-based decisions are attributed to the decider identified by the credential.
- **FR-030**: Opt-in metrics: requests by requester type, median time to decision, share of email decisions, share of auto-approved requests, and the "not found" rate on `/f/` links.

### Key Entities

- **Access Request**: item, owner at request time, requester type (local, email, federated), requester identifier and name, optional stored avatar (federated), requested level, message, status (pending, approved, declined, withdrawn, expired), decider, decided level, resulting share, timestamps, and separate credentials for requester and each decider.
- **Auto-approve Rule**: folder, creator, kind (group or domain), value, creation time.
- **Request Card**: read-only view of an item for a non-authorised viewer.
- **Decider**: derived set of people allowed to answer, recomputed on demand.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A requester can open a link and send a request in under 30 seconds.
- **SC-002**: The "not found" share of `/f/` opens drops from about 7% to under 2% among opted-in instances.
- **SC-003**: A decider can answer from an email on a phone in two taps (button, confirm) without logging in.
- **SC-004**: Access-related support tickets ("file not found", "how do I ask for access") fall by at least half versus the Q3 2026 baseline (31% of Files tickets).
- **SC-005**: 100% of requests and decisions appear in Activity and the audit log, and 100% of resulting shares are visible and revocable by the owner.
- **SC-006**: In security testing, no request, link or credential obtainable by a requester grants any access without a legitimate decider's action, other than a verified match of an auto-approve rule at View.
- **SC-007**: Requests from design-partner private-network servers succeed with no instance-wide configuration change; zero connections to unlisted internal addresses.
- **SC-008**: Existing sharing behaviour is unchanged when the master switch is off.

## Assumptions

- Feature targets Nextcloud 36 inside the existing sharing and files apps; no new app.
- The no-account email address is the only proof of identity; because anyone may type any address, access via domain rules is granted only after address verification (stricter than the PRD's "immediately", which would let anyone claim a trusted domain).
- The PRD reuses one token for every link; that would let a requester decide their own request. This spec requires separate per-purpose credentials instead; helpdesk traceability is kept by a request reference number shown in all emails.
- The PRD's `by=` link parameter is not trusted; the decider is identified by the credential.
- Email decision links need a confirmation step because mail scanners prefetch links.
- Requiring no instance-wide local-remote setting is met with an admin-managed trusted lookup host list scoped to this feature, rather than unrestricted lookups, to avoid server-side request forgery from a public form.
- The folder path is hidden from anonymous visitors to limit information disclosure for guessed IDs; logged-in users see it as in the PRD.
- Last-modifier fallback for out-of-office requires Share permission, since deciders must always be people who can share.
- Open questions resolved: default expiry on shares from requests is a follow-up (out of scope); no count badge on navigation; admin approval chains out of scope; declined requesters re-request after 24 hours.
- Requests on group folders and external storages are out of scope for this release.
- Request status "withdrawn" is included in the status page states in addition to those listed in the PRD.
