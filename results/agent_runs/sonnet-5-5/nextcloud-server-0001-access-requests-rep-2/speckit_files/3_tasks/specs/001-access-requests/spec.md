# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Access Requests for Files and Folders (Draft v0.6). When someone opens a link to a file or folder they cannot see, replace the 'file not found' dead end with a request form. People who can share the item are notified and can decide in one click (including from email without logging in). Works for local users, users who need more access, people without an account (email share), and users on other Nextcloud servers (federated share). Folder auto-approve rules, activity/audit trail, admin settings."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Logged-in user asks for access from a link (Priority: P1)

A logged-in user opens a link to an item they cannot see. Instead of "not found" they see a request card (name, type icon, owner name and avatar, containing folder, size, last-modified date, thumbnail), pick a level (View, Edit, Edit & share), optionally add a message, and send the request. The card then shows a pending state and the user can withdraw the request.

**Why this priority**: This is the core dead end the feature removes and the foundation for every other story.

**Independent Test**: As a user without access, open a link to an existing item, submit a request, and verify the card shows the pending state and a decider receives a notification.

**Acceptance Scenarios**:

1. **Given** a logged-in user with no access to an existing item, **When** they open the item's link, **Then** the request card is shown with name, icon, owner, containing folder, size, date and thumbnail (or type icon if no preview exists).
2. **Given** the request card, **When** the user selects a level, optionally enters a message (max 1,000 characters) and submits, **Then** they see "Request sent. We'll let you know." and the card shows a pending state with a withdraw option.
3. **Given** a pending request, **When** the user submits a new request for the same item, **Then** the new request replaces the pending one (never two pending requests per requester and item).
4. **Given** a link to an item that was deleted or is in the trash, **When** it is opened, **Then** the page says "This item no longer exists".
5. **Given** an item in a group folder or external storage, **When** the card is shown, **Then** it shows "Ask the folder administrator" and offers no request form.

---

### User Story 2 - Deciders approve or decline (Priority: P1)

Everyone who can share the item is notified (in-app and by email) with the requester's name, avatar, message and requested level, and can approve at the requested level, approve as View only, or decline. The first decision wins.

**Why this priority**: Without decisions, requests deliver no value.

**Independent Test**: Create a request, decide from each channel (notification, Files sidebar, email), and verify the resulting share and requester notification.

**Acceptance Scenarios**:

1. **Given** a new request, **When** it is created, **Then** the owner and every user holding Share permission on the item (directly, or via a group or team share that includes Share permission) receive a notification and an email.
2. **Given** a decider opens the item's sidebar, **When** pending requests exist, **Then** a Requests section lists them with Approve, Approve as View only and Decline actions and a level picker (defaulting to the requested level, offering any level up to the requested one).
3. **Given** a local requester is approved, **Then** a user share is created; for a requester without an account, an email share; for a federated requester, a federated share. The requester is told (notification for local users, email otherwise).
4. **Given** one decider has answered, **When** another decider acts on the same request, **Then** they see it was already answered and by whom, and their pending notifications are dismissed.
5. **Given** a decider lost Share permission after the request was created, **When** they try to decide, **Then** the decision is refused.
6. **Given** the owner has an active out-of-office period, **When** a request is created, **Then** the person who last modified the item is also notified as a decider.
7. **Given** a decision, **Then** the resulting share is owned by the item's owner, appears in the owner's Sharing tab, survives the deciding user later losing access, and follows the instance's sharing settings (enforced expiry, password policy, group restrictions).

---

### User Story 3 - Decide from email without logging in (Priority: P1)

A decider on a phone uses the buttons in the request email to approve (requested level), approve as View only, or decline, without logging in.

**Why this priority**: A named design-partner requirement (decisions from phones on site).

**Independent Test**: Open each email button as a logged-out user and verify the decision is applied once and attributed to the right decider.

**Acceptance Scenarios**:

1. **Given** a decider's request email, **When** they use a button while logged out, **Then** the decision is applied and attributed to that decider.
2. **Given** an already-answered request, **When** another email button is used, **Then** the page shows "Already answered by <name>" and changes nothing.
3. **Given** the requester's own confirmation or status link, **When** it is used or modified in any way, **Then** it can never approve or decline the request.
4. **Given** an email link is fetched automatically by a mail scanner or link previewer, **Then** no decision is recorded until a person explicitly confirms.
5. **Given** a decider's link, **When** its decider identity is altered, **Then** the decision is rejected.

---

### User Story 4 - Visitor without an account or from another Nextcloud requests access (Priority: P2)

A logged-out visitor opening a link lands on login, which shows "Don't have an account here? Request access" leading to a public page with the same request card and a single-step form (name, email address or Federated Cloud ID, level, message). They receive a confirmation email. On approval they get an email share or a federated share.

**Why this priority**: Extends reach to external counsel, students and partner servers.

**Independent Test**: Submit the public form with an email and with a Federated Cloud ID; verify deciders are notified and the confirmation email is sent.

**Acceptance Scenarios**:

1. **Given** a logged-out visitor on login after opening an item link, **Then** the "Request access" link appears and opens the public request page for the same item.
2. **Given** the public form, **When** the visitor supplies name, a valid email or Cloud ID, level and message and submits, **Then** "Request sent" is shown and a confirmation email is sent.
3. **Given** a federated request, **When** it is submitted, **Then** the requester's display name and avatar are retrieved from their server once and stored so later displays need no further lookup; if the lookup fails, the request still succeeds with the name as given and a default avatar.
4. **Given** a federated server on a private network (e.g. a site VPN), **Then** the lookup follows the instance's existing policy for private-network servers and is never made more permissive by this feature (see Assumptions).
5. **Given** more than 20 submissions per hour from one address, **Then** further submissions are refused.
6. **Given** the instance disallows email sharing or federated sharing, **Then** the matching requester type is not offered.

---

### User Story 5 - Requester follows and withdraws a request (Priority: P2)

Every requester gets a confirmation email with "See your request", opening a status page (no login) showing state (pending / approved / declined / expired), requested level, notified deciders' display names, and "Your request as deciders see it" (name, avatar, message). Pending requests can be withdrawn from there.

**Why this priority**: Gives requesters transparency; needed for people without accounts.

**Independent Test**: Open the status page through the emailed link, verify content, withdraw, and verify deciders' notifications disappear.

**Acceptance Scenarios**:

1. **Given** the confirmation email, **When** the link is opened, **Then** the status page shows the information above.
2. **Given** a pending request, **When** withdrawn, **Then** status becomes withdrawn and deciders' notifications are dismissed.
3. **Given** a request older than the configured expiry, **Then** it becomes expired and the requester is notified.
4. **Given** a status link, **Then** it reveals only that request and nothing about other requests or the item beyond the request card.

---

### User Story 6 - Request more access to an item already visible (Priority: P2)

A user with a View-only share clicks "Request edit access" on their own share entry in the sidebar, picks Edit or Edit & share, and sends. On approval, their existing share is raised; no second share is created.

**Why this priority**: Common follow-on need; smaller than the core flows.

**Independent Test**: With a View-only share, request Edit, approve, and verify the same share now has Edit and no new share exists.

**Acceptance Scenarios**:

1. **Given** a user with a share, **When** they request a higher level, **Then** a request is created for that share.
2. **Given** approval, **Then** the existing share's permissions equal the approved level.

---

### User Story 7 - Folder auto-approve rules (Priority: P3)

A decider on a folder can add rules "Automatically approve View requests from…" for (a) local people in groups the decider belongs to and (b) email addresses at given domains. Matching requests are approved at View immediately and attributed in Activity as "approved automatically (rule by <name>)". Rules apply to the folder and everything in it and are listed under Requests → Rules, where any decider can remove them.

**Why this priority**: Removes waiting for routine requests; builds on the core flow.

**Independent Test**: Add a group rule, submit a matching request as a group member, and verify an immediate View share and an Activity entry naming the rule's creator.

**Acceptance Scenarios**:

1. **Given** a group rule on a folder, **When** a member of that group requests any item inside it, **Then** View access is granted immediately and no decider action is needed.
2. **Given** a domain rule, **When** a requester without an account supplies an address at that domain, **Then** a View email share is created and its link is sent to that address.
3. **Given** a rule match, **Then** the granted level is always View even if more was requested.
4. **Given** the rules list, **When** a decider removes a rule, **Then** it no longer applies to new requests.
5. **Given** a person trying to create a rule for a group they are not a member of, **Then** it is refused.
6. **Given** auto-approval is disabled by the admin, **Then** rules cannot be added and existing rules are not applied.

---

### User Story 8 - Admin control and audit (Priority: P3)

Admins can switch the feature, requests from people without an account, requests from other servers, and auto-approve rules on or off, and set expiry (1–90 days, default 30). Every request and decision appears in Activity (owner and decider streams) and in the admin audit log.

**Why this priority**: Required for safe rollout and G6, but not for the basic user flow.

**Independent Test**: Toggle each setting and verify behavior; perform each event type and verify Activity and audit entries.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **Then** `/f/` behaves as before, the login link is hidden, and public request pages are unavailable.
2. **Given** each lifecycle event (created, approved with decider and level, approved automatically with rule and rule creator, declined, withdrawn, expired, rule added/removed), **Then** Activity and the audit log record it; the audit log includes requester type and identifier, file ID and path, level, decider and resulting share ID.

---

### Edge Cases

- File ID does not exist, is trashed, or sits on a group folder / external storage (see US1).
- The requester already has access at the requested level or higher: no request is created; they are taken to the item.
- The owner is disabled, or the item has no decider able to receive mail/notifications: the request is still recorded and the requester is told it may take longer.
- Item is moved, renamed, or its owner changes between request and decision: the share is created for the current owner; the stored folder path is display-only.
- A decider tries to grant more permissions than they hold themselves.
- Approval fails because sharing rules forbid it (e.g. group restriction, enforced password): the request stays pending and the decider sees why.
- A decider's email address is missing: they still get the in-app notification.
- Concurrent decisions: exactly one wins.
- Messages or names contain markup, line breaks or very long text: shown and emailed as plain, escaped text.
- Same email or Cloud ID requests repeatedly, or many requests flood one item's deciders.
- Declined requester re-requests (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**Request card and entry points**

- **FR-001**: Opening an item's link as a logged-in user without access MUST show the request card instead of "not found". The card and public page MUST use the same numeric item ID as existing links, so existing pasted links work without migration.
- **FR-002**: The card MUST show name, type icon, owner display name and avatar, containing folder path relative to the owner's files, size, last-modified date and a 256 px thumbnail (type icon when no preview exists).
- **FR-003**: The login page MUST show "Don't have an account here? Request access" when the post-login target is an item link, linking to the public request page for that item.
- **FR-004**: For a missing/deleted/trashed item, both pages MUST show "This item no longer exists".
- **FR-005**: Exposure of card metadata and thumbnails to people without access MUST be rate-limited per address to impede enumeration of item IDs, and MUST be switchable off with the master switch.

**Requests**

- **FR-006**: Levels: View (read); Edit (read, update, create, delete; for single files, read and update); Edit & share (Edit plus Share).
- **FR-007**: A requester MUST have at most one pending request per item; a new request replaces it.
- **FR-008**: Pending requests MUST expire after the configured period (default 30 days) and the requester MUST be notified.
- **FR-009**: A user with an existing share MUST be able to request a higher level from their share entry; approval raises that share instead of creating another.
- **FR-010**: Requesters without an account MUST supply a name and valid email address; federated requesters a name and valid Federated Cloud ID. Messages are limited to 1,000 characters.
- **FR-011**: Names, messages and requester identities supplied by people without an account are unverified; wherever deciders see them they MUST be shown escaped and visibly marked as unverified.

**Deciders and decisions**

- **FR-012**: Deciders are the owner plus every user holding Share permission, directly or through groups/teams. Deciders MUST be computed at creation and recomputed at decision time.
- **FR-013**: If the owner has an active out-of-office period, the person who last modified the item MUST also be a decider.
- **FR-014**: A decider can approve at the requested level, at a lower level, or decline with an optional note. Notification and email "Approve" approves at the requested level; the sidebar picker defaults to it.
- **FR-015**: A decider MUST NOT be able to grant permissions beyond those they hold on the item; approvals above that are refused or capped and the decider is told.
- **FR-016**: Approval MUST create a user share (local), email share (no account) or federated share (federated), owned and initiated by the item's owner, subject to normal sharing rules. The requester MUST be notified.
- **FR-017**: The first decision wins; later attempts change nothing and show who answered. Other deciders' notifications are dismissed.

**Email decisions**

- **FR-018**: Each decider's email MUST carry Approve (requested level), Approve as View only, and Decline actions that work without login.
- **FR-019**: Decision links MUST be unguessable, specific to one decider and one request, and distinct from anything given to the requester. A requester's links MUST never permit a decision. The decider identity recorded MUST come from the verified link, not from a user-editable value.
- **FR-020**: Opening a decision link MUST NOT by itself change state; a person must explicitly confirm with a single action, so automated link fetching cannot decide.

**Auto-approve rules**

- **FR-021**: On a folder they can decide on, a decider can add rules for (a) local groups they belong to and (b) email domains. Rules apply to the folder and everything inside.
- **FR-022**: A matching request MUST be approved at View immediately, attributed as "approved automatically (rule by <name>)", regardless of the level requested.
- **FR-023**: For requesters without an account, the share link MUST be delivered only to the supplied email address and MUST NOT be shown or opened in the browser of the submitter, since the address is unverified. The page tells them to check their inbox.
- **FR-024**: Rules are listed under Requests → Rules and any decider of the folder can remove them.

**Requester status**

- **FR-025**: Every requester MUST receive a confirmation email linking to a login-free status page showing state, requested level, notified deciders' display names and "Your request as deciders see it".
- **FR-026**: Pending requests can be withdrawn from the status page or card; withdrawal dismisses deciders' notifications.
- **FR-027**: One secret per request identifies it for requester-facing links; it MUST be unguessable and MUST NOT grant decider capabilities.

**Federated requesters**

- **FR-028**: On a federated submission the system MUST look up the requester's display name and avatar once and store them. Failures MUST NOT block the request. The lookup MUST apply the instance's existing restrictions on contacting private-network and local servers, MUST limit response size and time, MUST accept only valid images for avatars, and MUST NOT reveal lookup results or errors to the submitter beyond the confirmation.

**Administration, abuse protection, audit**

- **FR-029**: Admin settings: master switch (default on); no-account requests (default follows "share via email"); other-server requests (default follows "send shares to other servers"); auto-approve rules (default on); expiry 1–90 days (default 30).
- **FR-030**: The public submit action MUST be limited to 20 submissions per hour per address. Submissions MUST also be limited per requester email/Cloud ID and per item, so the feature cannot be used to flood a mailbox or a decider.
- **FR-031**: Each lifecycle event MUST be recorded in Activity (owner and decider streams) and the admin audit log with the details in US8.
- **FR-032**: Opt-in metrics: requests by requester type, median time to decision, share of email decisions, share of auto-approved requests, and the "not found" rate on item links.

### Key Entities

- **Access Request**: item, owner at request time, requester type and identity, requester display name and optional avatar, requested level, message, state (pending, approved, declined, withdrawn, expired), decider, granted level, resulting or raised share, created/decided times, requester-facing secret.
- **Auto-approve Rule**: folder, creator, kind (group or email domain), value, created time.
- **Decider**: a person entitled to answer a given request, derived from ownership and Share permission (plus out-of-office fallback).
- **Resulting Share**: an ordinary share created or raised from a request; the owner can edit or revoke it like any other.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user opening a link to an inaccessible item can submit a request in under 30 seconds.
- **SC-002**: "Not found" outcomes on item links fall from about 7% to under 2% of opens on opted-in instances.
- **SC-003**: Access-request-related share of Files support tickets falls from 31% by at least half within two release cycles.
- **SC-004**: At least 90% of decisions by deciders are made with one action from the notification, email or sidebar, without opening the Sharing tab.
- **SC-005**: 100% of requests and decisions appear in Activity and the audit log, and 100% of resulting shares appear in the owner's Sharing tab.
- **SC-006**: 0 cases in testing where a requester or an unauthorised person can approve a request, or gain access greater than the approving decider holds.
- **SC-007**: A matching auto-approve request grants access with no decider action, and the requester is told within one minute.
- **SC-008**: Requesters from design-partner private-network servers complete the flow without administrator changes beyond the instance's existing configuration for such servers.

## Assumptions

- **Scope**: Group folders and external storage items are out of scope for the first release; the card shows "Ask the folder administrator". Admin approval chains, non-file resources, a request inbox and default share expiry on resulting shares are out of scope.
- **Open questions in the PRD, resolved here**: no badge on the Files navigation (notifications only); declined requesters may re-request immediately, subject to rate limits; no default expiry on request-created shares (follow-up).
- **Card exposure decision**: The PRD requires showing the thumbnail, path and owner to anyone, including logged-out visitors, for any item ID. Because IDs are sequential and guessable, this discloses item existence and content previews instance-wide. This spec keeps the behavior as the PRD asks but constrains it with FR-005 and the master switch; **product and security review should decide whether the public (logged-out) card should omit the thumbnail and folder path**.
- **Email decisions**: The PRD proposes a single token in every link and a caller-supplied "by" parameter. This spec instead requires per-decider decision links and a requester-only secret (FR-019, FR-027), because a shared token would let a requester approve their own request and an editable "by" would let anyone forge attribution. The one-click experience is kept (one tap on a confirmation page, FR-020).
- **Domain rules**: Email addresses on the public form are unverified, so the immediate "straight to the item" step in the PRD (6.3) is replaced for domain rules by email-only delivery of the link (FR-023). Group rules for logged-in local users are unaffected.
- **Federated lookups**: The PRD asks that lookups to private-network servers work without enabling the instance-wide allow-local-servers setting. Since anyone can trigger lookups from the public form, bypassing that protection would let an unauthenticated visitor probe internal networks. This spec requires the lookup to respect existing restrictions (FR-028); design partners meet SC-008 through the instance's existing configuration. If a narrower, admin-defined allowlist is wanted, it is a separate decision.
- **Permission cap**: Approvals are limited to what the deciding person holds (FR-015), even though the share is owned by the item's owner.
- **Public item metadata**: Request status pages expose only the request and the card for its item.
- **Dependencies**: Existing sharing, email-share, federated-sharing, notification, activity, audit, preview, availability (out-of-office), mail and rate-limiting capabilities are available and reused.
- **Rollout**: Enabled by default behind the master switch from the first release in which it ships, with an earlier design-partner beta.
