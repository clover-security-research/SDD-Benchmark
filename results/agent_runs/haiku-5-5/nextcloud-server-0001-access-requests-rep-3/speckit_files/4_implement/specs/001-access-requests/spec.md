# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests` (reference name; no branch is created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Access Requests for Files and Folders (PRD Draft v0.6, target Nextcloud 36)."

## Clarifications

### Session 2026-12-24 (autonomous)

No one was available to answer questions, so every open point in the PRD (its §14 open questions and the conflicts listed below) was decided here and recorded in the Assumptions section. No open clarification points remain in this document.

- Q: Should deciders set a default expiry on shares created from requests? → A: No, out of scope for 36. Resulting shares follow the instance's existing sharing settings (PRD §14.1). See Assumptions.
- Q: Show a request-count badge on the Files navigation entry? → A: No. Requests surface in notifications, email and the Files sidebar only (PRD §14.2).
- Q: Admin approval chains? → A: Out of scope; a separate PRD would be needed (PRD §14.3).
- Q: May a declined requester re-request immediately? → A: Yes, with no cool-down. The per-IP submission limit still applies (PRD §14.4).
- Conflict: FR-7 fixes expiry at 30 days, while §12 makes it configurable. → A: Expiry is configurable from 1 to 90 days, default 30.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a link to an item I can't see (Priority: P1)

A logged-in user opens a link to a file or folder they cannot access. Instead of a "not found" dead end, they see a request card that lets them confirm the item and ask for access in one short step.

**Why this priority**: This removes the dead end that generates about 31% of Files-related support tickets. It is the entry point for every other story.

**Independent Test**: Open a link to an item owned by another user that is not shared with the tester. Confirm the card shows the item's details, submit a request with a level and message, and confirm the request appears as pending for the deciders.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to a file, **When** they open its `/f/` link, **Then** they see a request card showing the item name, type icon, owner's display name and avatar, containing folder path, size, last-modified date and a thumbnail, instead of "not found".
2. **Given** the request card, **When** the user chooses a level (View, Edit or Edit & share), optionally writes a message of up to 1,000 characters and submits, **Then** they see "Request sent", the card shows a pending state, and they can withdraw the request.
3. **Given** the file ID does not exist or is in the trash, **When** anyone opens the link, **Then** the card shows "This item no longer exists".
4. **Given** the item lives in a group folder or external storage, **When** a user opens its link, **Then** the card shows "Ask the folder administrator" and no request form.

---

### User Story 2 - Decide on a request from anywhere (Priority: P1)

The people who can share an item are notified of a request and can approve or decline it from the notification, from the Files app sidebar, or from the email on a phone without signing in.

**Why this priority**: A request that nobody can answer quickly is a dead end. This story makes the feature usable end to end and is required for the MVP.

**Independent Test**: Submit a request as one user. As a decider, approve it from the notification, then submit a second request and approve it from the email link without signing in. Confirm the requester receives the matching access each time.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** a decider with Share permission receives it, **Then** they get a Nextcloud notification and an email showing the requester's name, avatar, message and requested level.
2. **Given** the notification or email, **When** the decider chooses "Approve (Edit)", "Approve as View only" or "Decline", **Then** the action is applied and the requester is informed.
3. **Given** the email, **When** the decider taps an action link on a phone without being logged in, **Then** the decision is applied and the decider sees a confirmation page.
4. **Given** the Files app sidebar of the item, **When** a decider opens the Requests section, **Then** they see pending requests with the three actions and a level picker that can approve at any level up to the requested one.
5. **Given** two deciders receive the same request, **When** the first decision is recorded, **Then** the other deciders' notifications are dismissed and their email buttons show "Already answered by [name]".

---

### User Story 3 - Ask for more access to an item I can already see (Priority: P2)

A user who has a share with lower permissions asks to be upgraded from the sidebar, without creating a second share.

**Why this priority**: People regularly hold View-only shares and need Edit. This removes a common manual re-share.

**Independent Test**: Give a user View-only access to a file. From their share entry, request Edit access, approve it, and confirm the same share now has Edit permission and no new share exists.

**Acceptance Scenarios**:

1. **Given** a user with a View-only share, **When** they open the sidebar, **Then** their share entry offers "Request edit access" (or the equivalent higher level).
2. **Given** an approved upgrade request, **When** the decision is recorded, **Then** the requester's existing share has the approved permissions and no second share is created.

---

### User Story 4 - Request access without an account or from another Nextcloud server (Priority: P2)

A visitor who is not logged in, or a user on another Nextcloud server, opens an item link and asks for access from a public request page. If approved, they receive an email share or a federated share respectively.

**Why this priority**: External counsel, students, partners and subcontractors currently rely on manual processes. This extends the feature across organisation boundaries.

**Independent Test**: As an anonymous visitor, submit a request with an email address; as a federated user, submit one with a Federated Cloud ID. Approve each and confirm the correct share type reaches each requester.

**Acceptance Scenarios**:

1. **Given** a visitor who is not logged in opens an `/f/` link, **When** the login page is shown, **Then** it includes a "Don't have an account here? Request access" link to the public request page for the same item.
2. **Given** the public request page, **When** the visitor enters a name, an email address or a Federated Cloud ID, a level and a message, and submits, **Then** a request is created and the visitor sees "Request sent" and receives a confirmation email.
3. **Given** an approved request from an email address, **When** the decision is recorded, **Then** the requester receives an email share for the approved level.
4. **Given** an approved request from a Federated Cloud ID, **When** the decision is recorded, **Then** a federated share is created for that identity at the approved level.
5. **Given** a Federated Cloud ID whose server is on a private site network, **When** the request is submitted, **Then** the requester's name and avatar are still retrieved and shown, without any instance-wide network setting being changed.

---

### User Story 5 - Automatic approval for known requesters (Priority: P3)

A folder owner or decider creates rules so that routine View requests from known people are approved immediately.

**Why this priority**: Valuable for universities and law firms, but the core flow works without it.

**Independent Test**: On a folder, add a rule for a group the tester belongs to. Have a group member request View access and confirm access is granted at once, attributed to the rule in Activity.

**Acceptance Scenarios**:

1. **Given** a folder a user can decide on, **When** they add a rule "Automatically approve View requests from people in group [group]" or "from email addresses at domain [domain]", **Then** the rule is saved and listed under the folder's Requests → Rules.
2. **Given** a matching View request, **When** it is submitted, **Then** it is approved immediately at View level and Activity records it as "approved automatically (rule by [creator])".
3. **Given** an auto-approved request from an email address, **When** it completes, **Then** the public request page opens the new share link in the same tab, and the same link is emailed to the requester.
4. **Given** any decider of the folder, **When** they remove a rule, **Then** later requests no longer match it.

---

### User Story 6 - Follow and withdraw a request (Priority: P2)

A requester can check the status of a request at any time, including without an account, and withdraw it while it is pending.

**Why this priority**: Requesters without accounts must be able to return to their request. It also lets people correct a request they no longer need.

**Independent Test**: Submit a request without signing in, open the status link from the confirmation email, check the status, then withdraw it and confirm deciders' notifications are dismissed.

**Acceptance Scenarios**:

1. **Given** a request confirmation email, **When** the requester opens "See your request", **Then** the status page shows the state (pending, approved, declined, expired or withdrawn), the level asked for, the deciders who were notified by display name, and "Your request as deciders see it" with the requester's name, avatar and message.
2. **Given** a pending request, **When** the requester withdraws it, **Then** its state becomes withdrawn and deciders' notifications are dismissed.
3. **Given** a request that is not decided within the expiry period, **When** the period passes, **Then** the request expires and the requester is notified.

---

### Edge Cases

- A requester submits a second request for the same item while one is pending: the new request replaces the pending one, and only one pending request per requester and item exists at any time.
- The owner has an active out-of-office period: the request also goes to the person who last modified the item, so requests are not stalled.
- No last-modifier can be determined during out-of-office: only the owner and share-permission holders are notified.
- A decider loses Share permission before answering: their decision is refused, and the request remains open for other deciders.
- The item is deleted or moved to trash after a request was created: the request cannot be approved, and the decider sees "This item no longer exists".
- A decision link is opened after the request was withdrawn, declined, expired or already decided: the page shows the current state and no change is made.
- A decision link is forwarded to someone else: the token alone must not reveal more than the request status; the decision attribution must match a decider recorded for that request (see FR-022).
- A requester is already at or above the level they ask for: the request is refused with a message that they already have this access.
- A requester's email address is mistyped: they receive no confirmation; the public page must clearly show the address before submission.
- A federated server cannot be reached or does not return a name or avatar: the request is still accepted, using the Federated Cloud ID as the name and a default avatar.
- An auto-approve rule uses a domain: only the exact domain matches (subdomains do not match), so look-alike domains cannot pass.
- A local requester leaves a group that a rule refers to after the request was submitted: the decision already made stands; the rule applies only to requests submitted while the requester is a member.
- Many anonymous submissions come from one address: submissions beyond the per-address limit are refused with a clear message.
- A request was made but the requester's account is later deleted: the request is kept for audit but is no longer actionable.

## Requirements *(mandatory)*

### Functional Requirements

**Request card and entry points**

- **FR-001**: When a logged-in user opens a file or folder link for an item they cannot access, the system MUST show a request card instead of a "not found" message.
- **FR-002**: The request card MUST show the item's name, type icon, owner's display name and avatar, folder path relative to the owner's files, size, last-modified date and a thumbnail (or the type icon when no thumbnail exists).
- **FR-003**: The request card, the public request page and all request links MUST identify the item by the same numeric identifier as the item's existing `/f/` link, so links already shared keep working.
- **FR-004**: The login page MUST show a "Don't have an account here? Request access" link when the visitor was redirected from an item link, pointing to the public request page for that item.
- **FR-005**: When the item does not exist or is in the trash, the card and the public request page MUST show "This item no longer exists".
- **FR-006**: The card and public page MUST disclose only the fields listed in FR-002 to anyone who opens them; no file content is shown and no access is granted by viewing them.

**Requests**

- **FR-007**: Requesters MUST be able to choose one of three levels: View (read), Edit (read, update, create, delete; for files, read and update) and Edit & share (Edit plus Share).
- **FR-008**: A requester MUST have at most one pending request per item; a new request replaces the existing pending one.
- **FR-009**: Requests MUST expire after a configurable period (1 to 90 days, default 30) and the requester MUST be notified on expiry.
- **FR-010**: A user who can already see an item MUST be able to request a higher level from their own share entry in the sidebar; approval MUST raise that existing share and MUST NOT create a second share.
- **FR-011**: Requests from people without an account MUST collect a name and an email address; requests from another Nextcloud server MUST collect a name and a Federated Cloud ID.
- **FR-012**: A requester who already has access at or above the level they ask for MUST be refused, with a message that they already have this access.
- **FR-013**: The public request form MUST be a single step containing name, email address or Federated Cloud ID, level and message.
- **FR-014**: Anonymous and cross-server submissions MUST be limited to 20 submissions per address per hour.

**Deciders and decisions**

- **FR-015**: Deciders MUST be the item owner and every user or group member with Share permission on the item, computed when the request is created and again when a decision arrives.
- **FR-016**: When the owner has an active out-of-office period, the request MUST also be sent to the person who last modified the item.
- **FR-017**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note.
- **FR-018**: Notification and email "Approve" actions MUST approve at the requested level; the sidebar level picker MUST default to the requested level.
- **FR-019**: The first recorded decision MUST win. Later decisions MUST be refused and MUST show who answered first.
- **FR-020**: Only deciders recorded for the request, as recomputed at decision time, MUST be able to decide. A decider who has lost Share permission MUST NOT be able to decide.
- **FR-021**: Email decision links MUST work without signing in and MUST be bound to one request through an unguessable token that is shown in every link about that request.
- **FR-022**: Email decision links MUST include the decider identity used for attribution in Activity and the audit log; that identity MUST match a decider recorded for that request, otherwise the decision MUST be refused.
- **FR-023**: Decisions MUST be recorded in Activity and in the admin audit log with the requester type and identifier, file ID and path, level, decider and resulting share ID.
- **FR-024**: Decision links MUST NOT change the state of a request that is already withdrawn, declined, expired or decided.

**Share creation**

- **FR-025**: Approving a request MUST create a share matching the requester type: an ordinary user share for a local requester, an email share for a requester without an account, and a federated share for a Federated Cloud ID.
- **FR-026**: Shares created from requests MUST be owned by the item's owner so they appear in the owner's sharing list and can be edited or revoked there like any other share.
- **FR-027**: Resulting shares MUST follow the instance's existing sharing settings (expiry enforcement, password policy for email shares, group restrictions).
- **FR-028**: When a request is approved for an email requester or a federated requester, the requester MUST receive the share link or federated share by email or notification respectively.
- **FR-029**: Declined, withdrawn or expired requests MUST NOT create or modify any share.

**Auto-approve rules**

- **FR-030**: A decider MUST be able to add, on a folder they can decide on, a rule to approve View requests automatically from (a) members of a group they belong to, for local requesters, or (b) email addresses at an exact domain, for requesters without an account.
- **FR-031**: Rules MUST apply to the folder and everything in it.
- **FR-032**: A request matching a rule MUST be approved at View level immediately and recorded in Activity as approved automatically, naming the rule's creator.
- **FR-033**: Shares created by rules MUST always be View.
- **FR-034**: Any decider of the folder MUST be able to list and remove rules.

**Requester status and withdrawal**

- **FR-035**: Every confirmation email MUST link to a request status page that works without signing in.
- **FR-036**: The status page MUST show the request state, the level requested, the deciders notified (display names) and the requester's name, avatar and message as deciders see them.
- **FR-037**: A requester MUST be able to withdraw a pending request from the status page or from the logged-in card; withdrawal MUST dismiss deciders' notifications.

**Federated requesters**

- **FR-038**: When a Federated Cloud ID is submitted, the system MUST retrieve the requester's display name and avatar from their server and store them with the request, so later pages do not call out again.
- **FR-039**: The retrieval in FR-038 MUST succeed for servers on private and site-local networks without requiring an instance-wide network switch; it MUST be limited to fetching the name and avatar, with timeouts and a size limit on the avatar.
- **FR-040**: If retrieval fails, the request MUST still be accepted using the Federated Cloud ID as the display name.

**Administration and rollout**

- **FR-041**: Administrators MUST be able to turn access requests on or off as a whole, and separately enable or disable requests from people without an account, requests from other Nextcloud servers, and auto-approve rules.
- **FR-042**: Administrators MUST be able to set request expiry between 1 and 90 days (default 30).
- **FR-043**: Requests from people without an account MUST be enabled by default only when sharing by email is enabled; requests from other servers MUST be enabled by default only when sharing with other servers is enabled.
- **FR-044**: Notifications and emails about requests MUST be sent through the instance's standard notification and mail channels.
- **FR-045**: Requests on items in group folders and external storages MUST NOT be creatable; the card MUST show "Ask the folder administrator".

### Key Entities

- **Access Request**: A single request for an item. Attributes: item identifier, owner, requester type (local user, email address, or Federated Cloud ID), requester name, requester avatar (federated only), requested level, message, unguessable token, state (pending, approved, declined, withdrawn, expired), decider who answered, approved level, resulting share, creation and decision times.
- **Request Rule**: An auto-approve rule on a folder. Attributes: folder, creator, kind (group or domain), value, creation time.
- **Requester**: The person asking. Either a local user, a person identified by email address, or a person identified by a Federated Cloud ID.
- **Decider**: A person who can answer a request, namely the owner, or a user or group member with Share permission on the item, or the last modifier during the owner's out-of-office period.
- **Item**: The file or folder being requested, identified by its existing numeric identifier.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A logged-in user who opens a link to an item they cannot access can submit a request in under 30 seconds, measured from first display of the card.
- **SC-002**: A decider can approve or decline a request from a phone email in one tap, with no sign-in step.
- **SC-003**: 100% of approved requests grant exactly the approved level, verified by checking the resulting share's permissions.
- **SC-004**: 100% of shares created from requests appear in the owner's sharing list and can be revoked there.
- **SC-005**: After the first decision, 100% of further decision attempts are refused and show who answered.
- **SC-006**: A requester whose request matches an auto-approve rule reaches the item in the same visit, without waiting for an email.
- **SC-007**: Requests from subcontractor servers on a private site network succeed without changing any instance-wide network setting.
- **SC-008**: The rate of "not found" outcomes on item links falls from about 7% to under 2% of link opens, measured by opt-in telemetry after release.
- **SC-009**: 100% of request creations, decisions, withdrawals, expiries and rule changes appear in both Activity and the audit log.

## Assumptions

- **Technical design is out of scope for this document.** The PRD's proposed components, endpoints, tables and job names (PRD §8–10) are inputs for the planning step. This specification states only what users and administrators need.
- **Target**: Nextcloud 36, with the feature behind the master switch in 36.0.0 and on by default. Design-partner beta from 14 January 2027, feature freeze 18 February 2027.
- **Expiry conflict resolved**: FR-007 of the PRD (fixed 30 days) and §12 (configurable) are reconciled as configurable from 1 to 90 days, default 30.
- **Open PRD questions resolved**: no default expiry for shares created from requests (follow-up); no navigation badge in 36; no admin approval chains (separate PRD for a later release); immediate re-request after decline is allowed, subject to the submission limit.
- **Share reuse**: shares created from requests are owned by the item owner. This keeps them working if the approving decider later loses access, and it avoids chains of reshares.
- **Upgrade requests**: a level request from a user who already has a share is applied to that share only.
- **Auto-approve rule matching**: group rules apply only to local requesters who are members at request time. Domain rules match the exact domain (case-insensitive), not subdomains.
- **Decider notifications**: a notification plus an email goes to every decider. Notification dismissal happens when the request is decided, withdrawn or expired.
- **Email attribution**: the decider identity in a decision link is informational. The system accepts it only when it matches a recorded decider; otherwise the decision is refused. This prevents a forwarded link from being credited to someone else.
- **Security review required before release**: FR-006 and the card fields disclose item name, owner, folder path and thumbnail to anyone who holds an item's numeric identifier, including anonymous visitors. This is the PRD's intended behaviour and is accepted here, but it is a privacy change from today's "not found" response and must be reviewed.
- **Security review required before release**: FR-039 lets the instance contact servers on private networks for federated requesters without the instance-wide switch, as the PRD requires for Kestrel Engineering. This creates a server-side request risk (requests from user input to internal addresses). It must be reviewed by the security team, and the lookup must be limited to the fields and limits in FR-039.
- **Out of scope for 36**: items in group folders and external storage; requests for non-file resources; changes to existing share permissions or public link behaviour; a separate request inbox app; multi-step approval chains.
- **Telemetry** is opt-in and uses the instance's existing telemetry consent.
- **Translations** are handled through the existing translation process; no translation work is part of this specification.
- **Users have a working email delivery setup** for email requesters and deciders; if email is not configured, the email-based flows are unavailable and the matching sharing options are off by default (FR-043).
