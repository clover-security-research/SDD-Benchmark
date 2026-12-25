# Feature Specification: Access Requests for Files and Folders

**Feature Branch**: `001-access-requests` (not created; no branch hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Access Requests for Files and Folders (Draft v0.6, target Nextcloud 36)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for access from a link (local user) (Priority: P1)

A logged-in user opens a file or folder link (`/f/{id}`) for an item they cannot see. Instead of a "file not found" dead end, they see a request card that shows enough to confirm they have the right item (name, type, owner, containing folder, size, last-modified date, thumbnail). They choose the level they need (View, Edit, or Edit & share), optionally write a message, and send the request. They see a confirmation and a pending state, and they can withdraw the request.

**Why this priority**: This removes the dead end that generates the largest share of Files support tickets. It is the core of the feature and delivers value on its own, even before external requesters or auto-approval exist.

**Independent Test**: Log in as a user with no access to a file, open its `/f/` link, submit a request at a chosen level with a message, and confirm the pending state appears and can be withdrawn. Delivers value by ending the dead end for internal colleagues.

**Acceptance Scenarios**:

1. **Given** a logged-in user without access to a file, **When** they open its `/f/` link, **Then** they see the request card showing the file name, type icon, owner's display name and avatar, containing folder path, size, last-modified date, and a thumbnail, instead of "file not found".
2. **Given** the request card is shown, **When** the user selects a level, enters an optional message, and submits, **Then** the request is recorded as pending and the user sees "Request sent" with the card in a pending state.
3. **Given** a pending request, **When** the requester withdraws it, **Then** the request becomes withdrawn, the card returns to its request state, and the deciders' notifications for it are dismissed.
4. **Given** a requester who already has a pending request for the item, **When** they submit a new request, **Then** the new request replaces the pending one and only one pending request remains.
5. **Given** a message longer than 1,000 characters, **When** the requester submits, **Then** the submission is refused with a message explaining the limit.

---

### User Story 2 - Decide on a request from notification, Files app, or email (Priority: P1)

A person who can share an item (the owner, or anyone with Share permission on it) learns about a pending request through a notification and an email. They can approve at the requested level, approve at a lower level, or decline, from the notification, from the item's sidebar in the Files app, or from the email on a phone without signing in. The first decision wins; everyone else sees that it has already been answered.

**Why this priority**: A request with no way to decide is useless. Deciding from email on a phone is a stated requirement from a design partner whose approvers are often on site.

**Independent Test**: As the owner of a file, have another user request Edit access. Approve from the email link on a device without an active session and confirm the requester receives the share at the approved level, visible in the owner's Sharing tab.

**Acceptance Scenarios**:

1. **Given** a pending request, **When** a decider receives it, **Then** they get a notification and an email showing the requester's name, avatar, message, and requested level.
2. **Given** a decider opens the email on a device without a signed-in session, **When** they tap "Approve (Edit)", "Approve as View only", or "Decline", **Then** the action is applied without requiring login.
3. **Given** a decider in the Files app opens the item's sidebar, **When** they view the Requests section, **Then** they see pending requests with the same three actions and a level picker that offers any level up to the requested one, defaulting to the requested level.
4. **Given** two deciders both open the request, **When** the first one decides, **Then** the other deciders' notifications are dismissed and their email buttons show "Already answered by {name}".
5. **Given** a decider approves, **When** the share is created, **Then** the requester is notified (in-app for local users, by email otherwise) and the new share appears in the owner's Sharing tab with the approved level.
6. **Given** a decider whose Share permission was removed after the request was created, **When** they try to decide, **Then** the decision is refused.

---

### User Story 3 - Request access without an account, or from another Nextcloud server (Priority: P2)

A visitor who is not logged in and opens an `/f/` link sees a "Don't have an account here? Request access" option on the login page. It leads to a public request page for the same item, showing the same request card and a single short form: name, then either an email address or a Federated Cloud ID (`user@server`), plus level and message. On approval, a person without an account receives an email share; a person on another Nextcloud receives a federated share.

**Why this priority**: Covers external counsel, students, partners, and subcontractors on other servers, which the design partners need. It depends on the core request flow in US1 and US2.

**Independent Test**: Open an `/f/` link while logged out, submit a request with an email address, have an owner approve it, and confirm the requester receives an email share that opens the item. Repeat with a Federated Cloud ID and confirm a federated share is created.

**Acceptance Scenarios**:

1. **Given** a logged-out visitor on the login page reached from an `/f/` link, **When** they select "Request access", **Then** they reach the public request page for that same item.
2. **Given** the public request page, **When** the visitor enters a name, an email address, a level, and an optional message and submits, **Then** the request is recorded and the visitor sees "Request sent" and receives a confirmation email.
3. **Given** the visitor enters a Federated Cloud ID instead of an email address, **When** they submit, **Then** the requester's display name and avatar are looked up from their server and shown to deciders, the email, and the status page.
4. **Given** a Federated Cloud ID whose server cannot be reached or is not a Nextcloud server, **When** the visitor submits, **Then** the request is refused with a message that the server could not be reached, and no request is created.
5. **Given** an approved request from a person without an account, **When** the decision is made, **Then** the requester receives an email share that opens the item.
6. **Given** an approved request from a Federated Cloud ID, **When** the decision is made, **Then** the requester receives a federated share at the approved level.
7. **Given** a submission that exceeds the rate limit for the visitor's address, **When** they submit again, **Then** the submission is refused with a message to try later.

---

### User Story 4 - Request more access to an item already shared with me (Priority: P2)

A user who can already see an item, for example through a "View only" share, can ask for a higher level from their own share entry in the Files sidebar. When a decider approves, the existing share is raised to the approved level. No second share is created.

**Why this priority**: Upgrading an existing share is a frequent case, and it is cheap once US1 and US2 exist. It does not depend on external requesters.

**Independent Test**: Share a file with a user at View only, have that user request Edit from their share entry, approve it, and confirm the user's single share now has Edit permission.

**Acceptance Scenarios**:

1. **Given** a user with a View-only share, **When** they open the item's sidebar, **Then** their share entry offers "Request edit access" and a level choice of Edit or Edit & share.
2. **Given** an approved upgrade request, **When** the decision is applied, **Then** the requester's existing share is raised to the approved level and no additional share is created for that requester.
3. **Given** an upgrade request is pending, **When** the owner removes the requester's share, **Then** the pending upgrade request is no longer approvable and the deciders see it as no longer applicable.

---

### User Story 5 - Follow a request and see what deciders see (Priority: P2)

Every requester (local, without an account, or federated) gets a confirmation email with a link to a request status page. The page works without signing in, so people without an account can return to it. It shows the request state (pending, approved, declined, expired, withdrawn), the level asked for, the deciders who were notified by display name, and how the request appears to deciders (name, avatar, message), so the requester can check how they come across.

**Why this priority**: Requesters need closure, and the single status page avoids a second support path. It is independent of auto-approval.

**Independent Test**: Submit a request without an account, follow the link in the confirmation email in a logged-out browser, confirm the status shows pending, withdraw it, and confirm the status changes to withdrawn.

**Acceptance Scenarios**:

1. **Given** a request has been submitted, **When** the requester opens the status link from the confirmation email, **Then** they see the current state, requested level, notified deciders by display name, and the "as deciders see it" view, without needing to sign in.
2. **Given** a pending request, **When** the requester withdraws it from the status page or from the card, **Then** the status becomes withdrawn and no further decisions can be made on it.
3. **Given** a request reaches its expiry period without a decision, **When** expiry runs, **Then** the status becomes expired and the requester is notified by email.

---

### User Story 6 - Auto-approve routine requests with rules (Priority: P3)

A decider on a folder can add rules that automatically approve View requests: from people in groups the decider belongs to (local requesters), or from email addresses at chosen domains (requesters without an account). A matching request is approved at View immediately. Rules apply to the folder and everything in it, are listed under the folder's Requests section, and any decider of the folder can remove them.

**Why this priority**: Saves time for owners with routine, known requesters. It is valuable but optional, and the core flow works without it.

**Independent Test**: On a folder, add a rule for a group the decider belongs to, have a group member request View of a file inside the folder, and confirm access is granted immediately without any decider action and the grant is attributed to the rule.

**Acceptance Scenarios**:

1. **Given** a decider on a folder, **When** they add a rule for a group they belong to, **Then** the rule is listed under the folder's Requests → Rules.
2. **Given** a rule for an email domain, **When** a visitor without an account submits a request from an address at that domain, **Then** the share is created immediately at View, the public page opens the item in the same tab, and the link is also sent by email.
3. **Given** a request that matches a rule, **When** it is approved automatically, **Then** the activity record names the rule and its creator (for example "approved automatically (rule by Lukas)").
4. **Given** a rule, **When** any decider of the folder removes it, **Then** later requests from the matching people are no longer approved automatically.
5. **Given** a request from a person who already has at least View access, **When** a matching rule applies, **Then** no duplicate share is created and the person is taken to the item.

---

### Edge Cases

- **Item deleted or in trash**: Both the logged-in card and the public request page show "This item no longer exists". No request can be created.
- **Item in a group folder or external storage**: The card shows "Ask the folder administrator" and no request can be created, because the owner-based decision model does not apply there.
- **Requester already has sufficient access**: Opening the link shows the item normally; no request card is shown.
- **Owner has no other eligible decider and is out of office**: The request goes to the owner only, and the request stays pending until the owner or a decider acts or the request expires.
- **Owner out of office, last modifier is the owner**: Only the owner is notified; no second recipient is added.
- **Multiple deciders decide at nearly the same time**: The first recorded decision wins. Later attempts are refused and show who answered.
- **Decision on a request that has expired or been withdrawn**: The decision is refused and the page shows the current state.
- **Decider approves at a level above what was requested**: Not possible. Approval can only be at the requested level or a lower one.
- **Email link opened after the request was decided**: The link shows the current status and offers no action.
- **Federated server responds but provides no display name or avatar**: The request is accepted using the Federated Cloud ID as the displayed name, with no avatar.
- **Federated Cloud ID is malformed**: The submission is refused with a format message before any lookup is made.
- **Email address of a person who already has an account**: The request is treated as a local request from that account; the visitor is asked to sign in.
- **Share creation is blocked by instance sharing policy** (for example, email sharing disabled or enforced expiry or password rules): The approval is refused with an explanation for the decider; the request stays pending.
- **Admin disables the feature or one of its parts while requests are pending**: Pending requests stay visible in their current state, new requests are not accepted, and no new notifications or emails are sent for disabled parts.
- **Request older than the configured expiry**: Expired by the daily expiry process, not at the exact moment of expiry.
- **Declined requester asks again**: Allowed immediately; each new submission is a new pending request and is subject to the rate limit.

## Requirements *(mandatory)*

### Functional Requirements

**Entry points and request card**

- **FR-001**: When a logged-in user without access follows a `/f/` link to an existing item, the system MUST show a request card instead of "file not found".
- **FR-002**: The request card MUST show the item name, type icon, owner display name and avatar, containing folder path relative to the owner's files, size, last-modified date, and a thumbnail of 256 px (the type icon when no preview is available).
- **FR-003**: The login page MUST show "Don't have an account here? Request access" when it was reached from an `/f/` link, linking to the public request page for the same item.
- **FR-004**: The public request page MUST show the same request card as FR-002, for the same item ID as the `/f/` link.
- **FR-005**: When the item does not exist or is in trash, both the logged-in card and the public request page MUST show "This item no longer exists" and MUST NOT accept a request.
- **FR-006**: When the item is in a group folder or external storage, the card MUST show "Ask the folder administrator" and MUST NOT accept a request.
- **FR-007**: Existing `/f/` links MUST work as entry points without any change to the links.

**Requesting**

- **FR-008**: Requestable levels MUST be View (read), Edit (read, update, create, delete), and Edit & share (all of Edit plus share). For files, Edit means read and update.
- **FR-009**: A requester MUST be able to add an optional message of up to 1,000 characters.
- **FR-010**: A requester MUST have at most one pending request per item; a new request MUST replace the pending one.
- **FR-011**: A request on its own MUST NOT grant any access.
- **FR-012**: A logged-in requester MUST be able to withdraw a pending request, which sets its state to withdrawn and dismisses deciders' notifications for it.
- **FR-013**: Requests MUST be accepted from logged-in local users, from people without an account (name and email address), and from people on other Nextcloud servers (name and Federated Cloud ID).
- **FR-014**: A logged-in user who already has a share on the item MUST be able to request a higher level from their own share entry in the Files sidebar. Approval MUST raise that existing share to the approved level and MUST NOT create a second share.
- **FR-015**: Pending requests MUST expire after the configured expiry period (default 30 days, configurable from 1 to 90 days), and the requester MUST be notified when a request expires.
- **FR-016**: The public request submission MUST be rate-limited per network address to 20 submissions per hour; further submissions MUST be refused with a retry message.
- **FR-017**: For a Federated Cloud ID, the system MUST validate the format before any lookup, and MUST refuse the request if the remote server cannot be reached or does not respond as a Nextcloud server.
- **FR-018**: For a Federated Cloud ID, the system MUST look up the requester's display name and avatar from the remote server once at submission and store them with the request, so decider notifications, emails, and the status page do not contact the remote server again.

**Deciders**

- **FR-019**: Deciders MUST be the item's owner and every user who has Share permission on the item, including members of groups or teams that the item is shared with and that hold Share permission.
- **FR-020**: Deciders MUST be computed when the request is created and again when a decision is made. A user who no longer has Share permission MUST NOT be able to decide.
- **FR-021**: When the owner is out of office, the request MUST also go to the person who last modified the item, if that is a different person.
- **FR-022**: A decider MUST be able to approve at the requested level, approve at a lower level, or decline with an optional note.
- **FR-023**: The first decision on a request MUST be final; later decisions MUST be refused and show who decided.
- **FR-024**: Approving MUST create a share matching the requester's type: an ordinary user share for local requesters, an email share for requesters without an account, and a federated share for Federated Cloud IDs.
- **FR-025**: Shares created from a request MUST be owned by the item's owner and MUST appear in the owner's Sharing tab, where the owner can edit or revoke them like any other share.
- **FR-026**: Shares created from a request MUST follow the instance's sharing policies (enforced expiry, password policy for email shares, sharing restrictions by group).
- **FR-027**: Email decisions MUST work without the decider being signed in, MUST apply only to the request identified by the link, and MUST record the decider named in the link.
- **FR-028**: Notification and Files-sidebar decisions MUST require the decider to be signed in and to hold Share permission at the time of the decision.

**Notifications and emails**

- **FR-029**: Every decider MUST receive a notification and an email for each new pending request, showing the requester's name, avatar, message, and requested level.
- **FR-030**: Each decider notification and email MUST offer three actions: Approve at the requested level, Approve as View only, and Decline.
- **FR-031**: The requester MUST receive a confirmation email with a link to the status page when a request is submitted without an account or with a Federated Cloud ID, and an in-app notification or email when a local request is submitted.
- **FR-032**: The requester MUST be notified when the request is approved, declined, or expired. Approval emails to people without an account MUST include the share link.
- **FR-033**: Every link about a request (decider emails, confirmation, status page) MUST use the same request identifier, so any copy of any of these links resolves to the same request.

**Status page**

- **FR-034**: The status page MUST be reachable without signing in and MUST show the state, the requested level, the notified deciders by display name, and the requester's name, avatar, and message as deciders see them.

**Auto-approve rules**

- **FR-035**: A decider on a folder MUST be able to add rules that automatically approve View requests from people in groups they are a member of (local requesters), or from email addresses at specified domains (requesters without an account).
- **FR-036**: Rules MUST apply to the folder and everything in it. A matching request MUST be approved at View immediately, without any decider action.
- **FR-037**: An auto-approved request MUST be recorded in the activity stream as approved automatically, naming the rule and its creator.
- **FR-038**: For a visitor without an account whose request is auto-approved, the public request page MUST open the new share link in the same tab and the link MUST also be sent by email.
- **FR-039**: Rules MUST be listed under the folder's Requests → Rules in the Files sidebar, and any decider of the folder MUST be able to remove them.
- **FR-040**: Auto-approval MUST NOT create a duplicate share for a requester who already has at least View access; the requester is taken to the item instead.
- **FR-041**: Shares created by auto-approval MUST always be at View.

**Administration, logging and audit**

- **FR-042**: Administrators MUST be able to turn the feature on or off with a master switch, and separately turn on or off requests from people without an account, requests from other Nextcloud servers, and auto-approve rules. Requests from people without an account and from other servers MUST default to on only when the matching sharing option is on.
- **FR-043**: Administrators MUST be able to set the request expiry period between 1 and 90 days (default 30).
- **FR-044**: Each request created, approved, auto-approved, declined, withdrawn, or expired, and each rule added or removed, MUST be recorded in the item owner's and deciders' activity streams.
- **FR-045**: Each of these events MUST also be recorded in the administrator audit log with the requester type and identifier, file ID and path, level, decider, and the resulting share ID.
- **FR-046**: The system MUST record the number of requests by requester type, the median time to decision, the share of email decisions, the share of auto-approved requests, and the rate of "not found" outcomes on `/f/` links, through the existing opt-in telemetry.

**Compatibility**

- **FR-047**: The feature MUST NOT change how existing shares, share permissions, or public links behave, other than the upgrade of an existing share in FR-014.

### Key Entities

- **Access Request**: A request to gain access to one item. Key attributes: the item, the owner at request time, the requester and their type (local user, person without an account, or Federated Cloud ID), the requester's display name and, for federated requesters, avatar, the requested level, the optional message, a single identifier used in every link about the request, the status (pending, approved, declined, withdrawn, expired), the decider and decided level when decided, the resulting or upgraded share, and the created and decided times. Relationships: one item; zero or one resulting share.
- **Auto-Approve Rule**: A rule on a folder that approves View requests automatically. Key attributes: the folder, the creator, the kind (group or email domain), the value (group or domain), and the creation time. Relationships: one folder; applies to everything within it.
- **Requester identity**: Not stored separately. Represented on each request as one of three kinds: a local user, an email address, or a Federated Cloud ID.
- **Share** (existing): The resulting grant. Created or updated from an Access Request; otherwise unchanged.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person who opens a link to an item they cannot see can submit a complete access request in under 30 seconds in usability testing with at least 10 participants.
- **SC-002**: The share of `/f/` link opens that end on "file not found" falls from about 7% to under 2% within one release cycle after general availability, as measured by opt-in telemetry.
- **SC-003**: 100% of decider actions offered in the email (approve at requested level, approve as View only, decline) can be completed from a phone without signing in, verified in the release test matrix.
- **SC-004**: After an approval, the requester can open the item at the approved level on their first attempt in 100% of tested local, email, and federated cases.
- **SC-005**: 100% of approved, auto-approved, declined, withdrawn, and expired requests appear in the owner's activity stream and in the administrator audit log, verified in tests.
- **SC-006**: Every share created from a request appears in the owner's Sharing list, and the owner can revoke it there, in 100% of tested cases.
- **SC-007**: A requester who submits a Federated Cloud ID for a server on a private network can complete a request without any change to instance-wide network settings.
- **SC-008**: For requests on items in group folders, external storage, deleted items, or items in trash, 100% of attempts show the correct explanation and create no request.
- **SC-009**: Median time from request to decision is reported, and 80% of requests are decided within one working day, as measured after general availability.

## Assumptions

The PRD left several choices open. These are the decisions taken for this specification. Each one can be changed before planning.

- **Target users and scope**: The feature covers files and folders in the core `files_sharing` area. Requests for non-file resources, admin approval chains, and multi-step approval are out of scope (PRD §4).
- **Decider definition**: "Can share" is the rule for deciders, as the PRD states. Deciders are not shown a separate role or queue.
- **Open question 1, default expiry for shares created from requests**: Not added in this release. Shares follow the instance's existing sharing policies only. This is a follow-up item.
- **Open question 2, request badge on the Files navigation entry**: Not in this release. Requests show in notifications, email, and the item's Requests sidebar section only.
- **Open question 3, admin approval chains**: Out of scope. Treated as a possible separate specification for a later release.
- **Open question 4, re-request after decline**: Allowed immediately, with no cool-down. The public rate limit (FR-016) is the protection against repeated submissions.
- **Level of share on approval**: The approved level is capped at the requested level. Deciders can lower it but cannot raise it.
- **Federated lookups without a network setting change (security decision)**: The PRD requires that display-name and avatar lookups for remote servers on private networks work without enabling the instance-wide "allow local remote servers" setting. This specification keeps that requirement (FR-018, SC-007) but scopes it: the lookup happens only for a Federated Cloud ID the requester submitted, only over HTTP(S), with a short timeout and a limited response size, and with redirects restricted. It does not open general outbound access. This requirement carries security risk (requests that reach internal hosts) and must be reviewed by the security team before implementation. It is recorded here for that review.
- **Federated request refused if server unreachable**: A request is refused, not accepted with an unknown name, if the remote server cannot be reached as a Nextcloud server. This avoids requests that deciders cannot verify. Display-name and avatar are optional once the server responds.
- **Federated share creation**: Approval of a federated request creates a federated share at the approved level. Whether the remote server accepts it is outside this feature.
- **Email confirmation for local requesters**: Local requesters receive an in-app notification for decisions. A confirmation email is sent to them only when the instance's email is configured. Requests from people without an account and from other servers always receive emails.
- **Out-of-office recipient**: When the owner is out of office, the request goes to the last modifier only if that person is not the owner. If there is no such person, only the owner is notified.
- **Public request page access**: Anyone with the link can view the card and submit a request. Submitting does not grant access.
- **Thumbnail**: Shown only for items that the server can preview. Otherwise the type icon is shown.
- **Rule matching for email domains**: Matches the domain part of the email address, case-insensitive, and does not match subdomains unless they are listed.
- **Rule matching for groups**: Matches members of the group at the time of the request. Groups the decider belongs to are the only ones they can add.
- **Retention**: Request records are kept with the item's sharing history; their retention follows the instance's existing audit and activity retention.
- **Rollout**: Behind the master switch in the first release, on by default. Beta with design partners from 14 January 2027 on beta builds, general availability with the stable release. The feature freeze date is 18 February 2027.
- **Dependencies**: Existing sharing (user, email, federated shares), the Files app sidebar, notifications, email, activity stream, admin audit log, and opt-in telemetry are all available and are reused, not rebuilt.
