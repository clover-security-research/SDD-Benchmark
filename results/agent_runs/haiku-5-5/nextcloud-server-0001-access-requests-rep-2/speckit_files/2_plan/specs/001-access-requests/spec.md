# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: Not created (no `before_specify` hook is registered in this repository)

**Created**: 2026-12-24

**Status**: Draft

**Target release**: Nextcloud 36 (feature freeze 18 February 2027; design-partner beta from 14 January 2027)

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Access Requests for Files and Folders (PRD Draft v0.6, 1 December 2026)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a link you cannot open (Priority: P1)

A signed-in Nextcloud user opens a file or folder link (for example one pasted into a chat) to an item they cannot see. Instead of a "not found" dead end, they see a request card that shows enough to confirm they have the right item (name, type, owner, folder, size, date and thumbnail). They choose a level (View, Edit or Edit & share), optionally add a message, and send the request. They can later withdraw it.

**Why this priority**: This is the core dead-end fix (goal G1) and the entry point for every other flow. Without it, nothing else is reachable.

**Independent Test**: Sign in as a user without access to a file, open its `/f/` link, confirm the request card is shown with the correct details, submit a request at a chosen level with a message, and verify the pending state and the withdraw action. Delivers value on its own because the requester gets a visible, tracked request instead of a dead end.

**Acceptance Scenarios**:

1. **Given** a signed-in user without access to a file, **When** they open its `/f/` link, **Then** they see the request card with name, type icon, owner display name and avatar, containing folder path, size, last-modified date and a thumbnail, and no "not found" message.
2. **Given** the request card is shown, **When** the user selects a level, adds a message and presses "Request access", **Then** they see "Request sent" and the card shows a pending state.
3. **Given** a pending request, **When** the requester withdraws it, **Then** the request is marked withdrawn and no access is granted.
4. **Given** a file ID that does not exist or is in the trash, **When** anyone opens its `/f/` link, **Then** they see "This item no longer exists" and cannot submit a request.

---

### User Story 2 - Decide on requests from a notification, the Files app or an email (Priority: P1)

A person who can share an item (its owner, or anyone with Share permission on it) receives a notification and an email for each new request. They can approve at the requested level, approve at a lower level, or decline, from the notification, from the item's sidebar in the Files app, or directly from the email on a phone without logging in. The first decision wins.

**Why this priority**: Decisions are what turn a request into access. Without one-click decisions the feature only collects requests and the support burden remains.

**Independent Test**: Create a request for a file owned by user A, where user B has Share permission. Confirm that both A and B receive a notification and an email. Approve one request from the email while signed out, and confirm the share appears in the owner's Sharing tab and the other decider's notification is dismissed.

**Acceptance Scenarios**:

1. **Given** a new request on a file, **When** it is created, **Then** the owner and every user with Share permission on the file receive a notification and an email showing the requester's name, avatar, message and requested level.
2. **Given** an email decision link, **When** a signed-out decider presses "Approve (Edit)", **Then** the requester receives the approved access and the email confirms the decision without requiring a login.
3. **Given** a pending request, **When** a decider opens the item's sidebar, **Then** a Requests section lists pending requests with the same three actions and a level picker that defaults to the requested level and offers any level up to it.
4. **Given** a request already approved by one decider, **When** another decider opens the email link or notification, **Then** they see "Already answered by [name]" and no second share is created.
5. **Given** a user who has lost Share permission on the item since the request was created, **When** they try to decide, **Then** the decision is refused.

---

### User Story 3 - Let people without an account or on another Nextcloud ask (Priority: P1)

A visitor who is not signed in, or a person on another Nextcloud server, opens an item link and is offered a "Request access" path from the login page. The public request page shows the same card as for signed-in users and a single form with name, email address or Federated Cloud ID, level and message. On approval, they receive an email share or a federated share respectively. They receive a confirmation email with a link to a status page that does not require an account.

**Why this priority**: Work with external counsel, students, partners and subcontractors is a primary reason for the feature (goal G4). The design partners explicitly depend on it.

**Independent Test**: As a signed-out visitor, open an item link, follow "Don't have an account here? Request access", submit an email-based request, approve it as the owner, and confirm the visitor receives an email share and the confirmation and decision emails. Repeat with a Federated Cloud ID to confirm a federated share is created.

**Acceptance Scenarios**:

1. **Given** a signed-out visitor on the login page reached from an item link, **When** they look below the login form, **Then** they see "Don't have an account here? Request access" linking to the public request page for that same item.
2. **Given** the public request page, **When** a visitor submits a name, an email address, a level and a message, **Then** they see "Request sent" and receive a confirmation email with a status link.
3. **Given** the public request page, **When** a visitor submits a name and a Federated Cloud ID, **Then** the request is accepted only if the identifier is well formed, and the requester's display name and avatar are retrieved from their server and stored with the request.
4. **Given** an approved email-based request, **When** the decision is made, **Then** the visitor receives an email share at the approved level and a decision email with the share link.
5. **Given** an approved federated request, **When** the decision is made, **Then** a federated share is created for the Federated Cloud ID at the approved level and the requester is notified by email.

---

### User Story 4 - Ask for a higher permission on an item already shared with you (Priority: P2)

A user who already has a share of an item (for example "View only") can ask for more access from their own share entry in the sidebar. When approved, their existing share is raised to the approved level; no second share is created.

**Why this priority**: Upgrade requests are a common and cheap path to value, but they depend on the core request and decision flows (US1, US2).

**Independent Test**: Give user B a View-only share of a file, have B request Edit from the share entry, approve it, and confirm B's single existing share now has Edit permission and no new share exists.

**Acceptance Scenarios**:

1. **Given** a user with a View-only share, **When** they request Edit from their share entry, **Then** the request is created and the deciders are notified.
2. **Given** an approved upgrade request, **When** the decision is made, **Then** the requester's existing share has the approved permissions and the total number of shares for that user and item is unchanged.
3. **Given** a user who already has the level they ask for, **When** they try to request it, **Then** no request is created and they are told they already have this access.

---

### User Story 5 - Let routine requests from known people be approved automatically (Priority: P2)

A decider of a folder can add auto-approve rules for View requests: either people who are members of a group the decider belongs to, or public requesters with email addresses at given domains. A matching request is approved at View immediately. For public requesters, the request page opens the new share straight away, and the link is also emailed.

**Why this priority**: It removes waiting for routine cases (goal G5, Valmont and Brightwater). It is valuable but not required for the core flows.

**Independent Test**: Add a rule for an email domain on a folder, submit a public request from an address at that domain, and confirm the visitor is taken straight to the item and the request shows as automatically approved in Activity.

**Acceptance Scenarios**:

1. **Given** a folder with a rule for group "Course A", **When** a member of that group requests View on a file inside the folder, **Then** the request is approved at View without waiting for a decision, and Activity records "approved automatically (rule by [creator])".
2. **Given** a folder with a rule for the domain `valmont-legal.com`, **When** a visitor with an address at that domain submits a public request, **Then** the visitor is taken straight to the item and receives an email with the same link.
3. **Given** an auto-approved request, **When** it is created, **Then** the resulting share has View permission only, regardless of the level asked for.
4. **Given** a folder rule, **When** any decider of the folder removes it in the Rules list, **Then** future requests that would have matched it wait for a normal decision.

---

### User Story 6 - Follow, withdraw and understand a request (Priority: P2)

A requester can open a status page from the confirmation email, which works without an account. It shows the state (pending, approved, declined, expired), the level asked for, the deciders who were notified and how their request looks to deciders. The requester can withdraw a pending request from there.

**Why this priority**: Requesters without accounts otherwise have no way to know what happened, which recreates the support burden this feature is meant to remove.

**Independent Test**: Submit a public request, open the status link from the confirmation email in a signed-out browser, check the displayed details, withdraw the request and confirm the state changes to withdrawn and deciders' notifications are dismissed.

**Acceptance Scenarios**:

1. **Given** a confirmation email, **When** the requester opens its status link while signed out, **Then** the page shows the current state, the requested level and the names of the notified deciders.
2. **Given** the status page, **When** it is shown, **Then** it shows the requester's name, avatar and message as deciders see them.
3. **Given** a pending request, **When** the requester withdraws it, **Then** the state becomes withdrawn, deciders' open notifications are dismissed, and the decision links in emails no longer act.
4. **Given** a pending request older than the configured expiry, **When** the expiry runs, **Then** the request becomes expired and the requester is notified.

---

### User Story 7 - Control and audit access requests (Priority: P3)

An instance administrator can turn the feature on or off as a whole and per channel (people without accounts, other Nextcloud servers, auto-approve rules), and set the expiry period. Every request, decision, automatic approval and rule change is visible in Activity for the owner and deciders, and in the admin audit log.

**Why this priority**: Required for enterprise rollout and for goal G6, but the feature can be exercised with defaults before admins tune it.

**Independent Test**: Turn off the master switch and confirm that `/f/` links for items the user cannot see show the normal "not found" page again. Turn it on, run one request and one decision, and confirm matching entries in Activity and the audit log.

**Acceptance Scenarios**:

1. **Given** the master switch is off, **When** a user without access opens an item link, **Then** the request card and request page are not offered and the existing not-found page is shown.
2. **Given** the channel settings, **When** the administrator disables requests from people without an account, **Then** the public request page is not offered for new visitors.
3. **Given** a request and its decision, **When** they occur, **Then** each appears in the owner's and deciders' Activity and in the admin audit log with requester type, identifier, file, level, decider and resulting share.

---

### Edge Cases

- What happens when the owner has an active out-of-office period? The request also goes to the person who last modified the item (FR-015).
- What happens when the owner is the only person who can decide and the owner account is disabled or deleted? No decider can answer. The request is declined automatically and the requester is told so (assumption A-9).
- What happens when two deciders press different buttons at the same moment? Exactly one decision is recorded (the first to be committed); the other sees "Already answered by [name]".
- What happens when an approval would violate an instance sharing policy (for example, a password policy for email shares or enforced expiry)? The approval is refused with a clear message to the decider, and the request stays pending.
- What happens when a requester submits a second request while one is pending? The pending request is replaced by the new one (FR-009); the deciders see the new request only.
- What happens when a declined requester asks again? A new request may be made at once (assumption A-7).
- What happens when the item is moved or renamed while a request is pending? The request still refers to the same item, and the card and emails show its current name and folder.
- What happens when the item is deleted while a request is pending? The request is closed, deciders' notifications are dismissed and the requester is told the item no longer exists.
- What happens when a decision link is opened after the request is withdrawn, expired or decided? The page states that the request is no longer open and performs no action.
- What happens when a Federated Cloud ID's server cannot be reached or does not return a display name or avatar? The request is still accepted; the name typed by the requester and a default avatar are used.
- What happens when the requester's email address matches an auto-approve domain rule with different letter case (for example `Valmont-Legal.COM`)? Domain matching is case-insensitive.
- What happens when a folder is in a group folder or external storage? The card states "Ask the folder administrator" and no request form is shown (FR-006).
- What happens when a public visitor submits more than the allowed number of requests from one address in an hour? Further submissions are refused with a message to try again later (FR-013).

## Requirements *(mandatory)*

### Functional Requirements

**Request card and entry points**

- **FR-001**: When a signed-in user opens a link to a file or folder they cannot access, the system MUST show a request card instead of a "not found" page.
- **FR-002**: The request card MUST show the item name, a type icon, the owner's display name and avatar, the folder containing the item (path relative to the owner's files), size, last-modified date and a 256-pixel thumbnail, or the type icon when no thumbnail is available.
- **FR-003**: Signed-out visitors opening the same link MUST be able to reach the same card and request form through a public request page addressed by the same item identifier used in the link.
- **FR-004**: The login page reached from an item link MUST show "Don't have an account here? Request access", linking to the public request page for that item.
- **FR-005**: When the item does not exist or is in the trash, both the signed-in card and the public request page MUST show "This item no longer exists" and MUST NOT accept a request.
- **FR-006**: For items in group folders or external storage, the card MUST show "Ask the folder administrator" and MUST NOT offer a request form.

**Requesting access**

- **FR-007**: Three levels MUST be offered: View (read), Edit (read and update; for folders also create and delete) and Edit & share (Edit plus the ability to share).
- **FR-008**: The requester MAY attach a message of up to 1,000 characters.
- **FR-009**: A requester MUST have at most one pending request per item. A new request MUST replace the pending one.
- **FR-010**: A user who already has a share of an item MUST be able to request a higher level from their own share entry. Approval MUST raise that existing share to the approved level and MUST NOT create a second share.
- **FR-011**: Requesters without an account MUST give a name and an email address. Requesters on another Nextcloud MUST give a name and a Federated Cloud ID in the form `user@server`; malformed identifiers MUST be rejected with a message.
- **FR-012**: Creating a request MUST NOT grant any access by itself.
- **FR-013**: Public submissions MUST be limited to 20 per IP address per hour, and the submit action MUST be protected against brute-force attempts. Public lookups of the request page and its thumbnail MUST be rate-limited per IP address.

**Deciders and decisions**

- **FR-014**: Deciders MUST be the owner of the item and every user who has Share permission on it, directly or through a group or team the item is shared with. The set MUST be evaluated when the request is created and again when a decision arrives.
- **FR-015**: If the owner has an active out-of-office period, the request MUST also go to the user who last modified the item.
- **FR-016**: Every decider MUST receive a notification and an email showing the requester's name, avatar, message and requested level.
- **FR-017**: A decider MUST be able to approve at the requested level, approve at a lower level (View or Edit, as applicable), or decline with an optional note.
- **FR-018**: Email decision actions MUST work from the email without signing in. Each decision link MUST identify the decider it was issued to in a way that cannot be changed by editing the link, so that Activity and the audit log record the real decider.
- **FR-019**: The item's sidebar in the Files app MUST show a Requests section listing pending requests with the same actions, and a level picker that defaults to the requested level and offers every level up to it.
- **FR-020**: The first committed decision MUST win. Other deciders' open notifications MUST be dismissed and any later attempt MUST show "Already answered by [name]" without changing anything.
- **FR-021**: A decision MUST be refused when the deciding user no longer has Share permission on the item at the time of the decision.

**Outcome of approval**

- **FR-022**: Approval MUST create a share matching the requester type: a user share for a local requester, an email share for a requester without an account, and a federated share for a Federated Cloud ID. Shares MUST be created on behalf of the item's owner so that they appear in the owner's Sharing tab and can be edited or revoked there.
- **FR-023**: Shares created from requests MUST follow the instance's sharing settings, including enforced expiry, password policy for email shares and group restrictions. If a setting blocks the share, the approval MUST fail with a message to the decider and the request MUST stay pending.
- **FR-024**: The requester MUST be notified of each decision: by notification for local users, and by email for other requesters.
- **FR-025**: For a Federated Cloud ID, the requester's display name and avatar MUST be retrieved from their server once at submission and stored with the request, so that later notifications and pages do not need to contact that server again.
- **FR-026**: Retrieval of a requester's details from a Nextcloud server on a private network MUST work when the administrator has explicitly approved that server, without enabling the instance-wide setting that allows all local and private-network remote servers. Requests to any other private-network address MUST be refused. (Assumption A-4.)

**Auto-approve rules**

- **FR-027**: A decider of a folder MUST be able to add rules that automatically approve View requests either from members of a group the decider belongs to (local requesters) or from email addresses at listed domains (requesters without an account). Rules MUST apply to the folder and everything in it.
- **FR-028**: A request matching a rule MUST be approved at View immediately. Activity MUST record it as "approved automatically (rule by [creator])".
- **FR-029**: For a public requester matched by a rule, the request page MUST take the visitor straight to the item, and the same link MUST be sent by email.
- **FR-030**: Shares created by auto-approve rules MUST have View permission only.
- **FR-031**: Rules MUST be listed in the folder's Requests section under Rules, and any decider of the folder MUST be able to remove a rule.

**Lifecycle, status and withdrawal**

- **FR-032**: Pending requests MUST expire after the configured period (default 30 days, range 1 to 90 days) and the requester MUST be notified of the expiry.
- **FR-033**: A requester MUST be able to withdraw a pending request. Withdrawal MUST dismiss the open notifications of deciders and disable the decision links in emails.
- **FR-034**: Each request MUST have one token, and every link about the request (decider emails, the requester's confirmation email and the status page) MUST use that token, so that any of these links finds the request.
- **FR-035**: The status page MUST work without signing in and MUST show the state (pending, approved, declined, withdrawn, expired), the requested level, the names of the deciders notified, and the requester's name, avatar and message as deciders see them.
- **FR-036**: Every request, decision, automatic approval, withdrawal, expiry and rule change MUST be recorded in the Activity of the owner and deciders, and in the admin audit log with requester type and identifier, item, level, decider and resulting share.
- **FR-037**: A decision or status link with an unknown, expired or closed token MUST show that the request is no longer open and MUST NOT change any data.

**Administration**

- **FR-038**: Administrators MUST be able to switch access requests off entirely. While off, neither the request card nor the public request page is offered, and `/f/` links fall back to the existing not-found page.
- **FR-039**: Administrators MUST be able to enable or disable independently: requests from people without an account, requests from other Nextcloud servers, and auto-approve rules.
- **FR-040**: Administrators MUST be able to set the request expiry between 1 and 90 days.

### Key Entities

- **Access Request**: A request to get access to one item. Attributes include the item, the owner at the time of the request, the requester and their type (local user, person without an account, or Federated Cloud ID), the requester's name, the requester's avatar where retrieved, the requested level, the message, the single token, the state, the decider who answered, the level decided, the resulting share, and the creation and decision times. Relates to one item and at most one resulting share.
- **Requester**: The person asking, identified by a user account, an email address or a Federated Cloud ID. Not a new account; a requester without an account only gets a share and emails.
- **Decider**: A user entitled to answer a request for an item: the owner or a user with Share permission on it. Derived from existing sharing data, not stored as a separate role.
- **Auto-Approve Rule**: A folder-level rule that approves View requests from a group's members or from an email domain. Attributes include the folder, the creator, the kind (group or domain), the value and the creation time.
- **Share (existing)**: The ordinary share created or upgraded by an approval. It is not changed in kind by this feature.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In usability sessions, at least 90% of participants who open a link to an item they cannot see send a request in under 30 seconds.
- **SC-002**: The share of `/f/` link opens that end on the "not found" state falls from about 7% to under 2% within two months of general availability.
- **SC-003**: In acceptance testing, 100% of email decision links (approve at requested level, approve as View, decline) complete successfully for a signed-out decider on a phone-sized screen.
- **SC-004**: Support tickets about "file not found" or "how do I ask for access" fall by at least 50% within two quarters of general availability, measured against the Q3 2026 baseline of 412 tickets.
- **SC-005**: In design-partner beta, the median time from request to decision is measured and reported; the target is set from the beta data, with a working goal of under 4 hours on working days.
- **SC-006**: 100% of shares created from requests appear in the owner's Sharing tab and can be revoked by the owner without further steps.
- **SC-007**: A signed-out visitor with an account on another Nextcloud server can complete a request and receive a federated share, in a design-partner environment on a private network, without the instance-wide private-network setting being enabled.
- **SC-008**: Public submissions beyond 20 per IP address per hour are refused in 100% of tests.

## Assumptions

- **A-1 (Scope and target)**: The feature is delivered in the `files_sharing` app with small supporting changes to the Files app and the login page, targeting Nextcloud 36. It is not a new app. Implementation details from PRD §8–§10 (class names, endpoints, table layouts) belong to the planning phase and are intentionally left out of this specification.
- **A-2 (Non-goals)**: Admin or multi-step approval chains, requests for non-file resources (Talk, Deck, calendars), changes to existing share or public-link behaviour, and a separate request inbox app are out of scope.
- **A-3 (Deciders)**: "Can share" is the definition of a decider, as in the PRD. No new role is introduced.
- **A-4 (Private-network federated servers)**: The PRD requires lookups for Kestrel's subcontractor servers on a private network without enabling the instance-wide setting. The chosen approach is an administrator-maintained allowlist of approved servers scoped to these lookups (FR-026). The exact mechanism is to be designed in planning and reviewed by the security team, because it is a server-side request exception.
- **A-5 (Public enumeration risk)**: The public request page shows item name, owner and folder to anyone who has the item identifier, as the PRD requires. Because identifiers are sequential, this can reveal metadata for items the visitor was never given. The mitigation chosen is per-IP rate limiting of public lookups (FR-013). The security team should review this during planning and decide whether further limits or a token-based page are needed.
- **A-6 (Expiry defaults)**: Shares created from requests use the instance's sharing defaults. A default expiry for external-requester shares is deferred to a follow-up (PRD open question 1).
- **A-7 (Re-requests after decline)**: A declined requester may send a new request at once. The per-IP limit (FR-013) and the one-pending-request rule (FR-009) are considered sufficient against abuse, so no cool-down is applied (PRD open question 4).
- **A-8 (Navigation badge)**: Pending request counts are shown in notifications and in the item's Requests section only. No badge on the Files navigation entry is added in 36 (PRD open question 2).
- **A-9 (No available decider)**: If no decider can be found at creation or decision time, the request is declined automatically and the requester is notified. This avoids requests that nobody can see.
- **A-10 (Approval level semantics)**: "Edit" for a folder includes create and delete, as in the PRD; for a file it means read and update.
- **A-11 (Unreachable federated server)**: If a federated requester's server cannot be reached at submission, the request is accepted with the typed name and a default avatar rather than being rejected.
- **A-12 (Admin approval chains)**: Admin approval chains, raised as PRD open question 3, are out of scope and proposed as a separate PRD for release 37.
- **A-13 (Dependencies)**: Existing sharing, notification, email, activity, audit, preview and federation capabilities of the server are reused; no new external service is required.
- **A-14 (Design partners)**: Design partners (Hanseatic Port Authority, Kestrel Engineering, Valmont Legal LLP, Brightwater University) are the validation group for the beta from 14 January 2027.
