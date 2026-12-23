# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: PRD for Data Rooms, a secure, bidder-specific workspace created from an existing Nextcloud folder.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open and configure a room (Priority: P1)

A deal team member turns a folder they can access into a room without moving its contents. The room owner names it, sets its opening and closing dates, supplies the NDA, invites internal colleagues with appropriate roles, creates bidder groups and grants each group access to selected folders.

**Why this priority**: Room creation and bidder-specific folder access provide the foundation for replacing ad hoc links and separate vendor rooms.

**Independent Test**: Create a room from an owned or shared folder, configure two bidder groups with different folder grants, and verify the room is available to the deal team without changing the original files.

**Acceptance Scenarios**:

1. **Given** an eligible user can open a folder that is not already in a room, **When** they create a room, **Then** the room uses that folder and its existing files without copying them.
2. **Given** a folder already belongs to a room or is inside another room, **When** a user tries to create another room from it, **Then** the request is rejected and the existing room and files remain unchanged.
3. **Given** a room has multiple bidder groups with different grants, **When** an administrator previews each group's access, **Then** the preview shows only the folders and documents available to that group.
4. **Given** an internal user is assigned a deal-team role, **When** they use the room, **Then** they can perform only the actions allowed for that role: administrators manage the room, editors organize content, and viewers can review activity.
5. **Given** the maximum group count is reached, **When** an administrator tries to add another bidder group, **Then** the room refuses the addition; the configured maximum cannot exceed 50.
6. **Given** an instance administrator changes room-creation eligibility or room defaults, **When** the settings are saved, **Then** the new settings govern subsequent room creation and the change is recorded in the instance audit history.
7. **Given** a room is deleted, **When** deletion completes, **Then** room access and visitor sessions are removed while the source folder and its files remain available.
8. **Given** a room administrator invites an external person to a bidder group, **When** the invitation is sent, **Then** it identifies the room and provides a way to join without disclosing other groups or participants.

---

### User Story 2 - Join a room and read granted documents (Priority: P1)

An invited bidder receives an email invitation, verifies their email with a one-time code, accepts the current NDA, and reads only the content granted to their bidder group. Their viewing and downloads carry their identity and are recorded for the deal team.

**Why this priority**: Secure external access, separation between bidders, and traceability are the core reasons customers need a data room.

**Independent Test**: Invite visitors in two groups, complete sign-in and NDA acceptance for each, then verify each can access only their group's content and that viewed or downloaded files are attributable to the visitor.

**Acceptance Scenarios**:

1. **Given** an invited visitor requests a sign-in code, **When** they enter the valid code within 10 minutes, **Then** they can continue to the room and must accept its current NDA before viewing documents.
2. **Given** a visitor has accepted the current NDA, **When** they arrive at the room home, **Then** it shows the room name, bid deadline, their group's accessible folder tree, and room index.
3. **Given** an uninvited address requests a code, **When** the request is submitted, **Then** the page displays the same acknowledgement as for an invited address and no code is sent.
4. **Given** a visitor enters five incorrect codes for their address, **When** they try again during the next 15 minutes, **Then** sign-in for that address is paused.
5. **Given** two bidder groups have different folder grants, **When** a visitor views the room tree, search, document list, and index, **Then** they see only their group's permitted content and no information identifying other bidder groups.
6. **Given** a visitor has a View grant, **When** they open a supported document, **Then** they can read it with a personalized watermark but cannot download or print it through the room viewer.
7. **Given** a visitor has a Download grant, **When** they download a supported PDF or Office document, **Then** every page of the downloaded PDF carries their personalized watermark; other supported downloads preserve the original file format.
8. **Given** a visitor is removed, their bidder group is removed, or the room closes, **When** they use an existing session, **Then** they cannot continue accessing room content.

---

### User Story 3 - Manage a bidder's own team (Priority: P2)

A bidder lead invites colleagues and advisers, changes a participant's role between lead and member, and removes participants without relying on the deal team. Deal-team administrators can see all participants and who invited each person.

**Why this priority**: Self-service team management avoids making the deal team process routine adviser changes while preserving deal-team oversight.

**Independent Test**: As a bidder lead, invite a colleague, promote them to lead, and remove a participant; verify the bidder group limit and deal-team participant history.

**Acceptance Scenarios**:

1. **Given** a bidder lead has available participant capacity, **When** they invite a person, **Then** that person receives the standard room invitation and is added only to the lead's bidder group.
2. **Given** a bidder group is at its configured participant limit, **When** a lead tries to add another person, **Then** the addition is rejected with a clear explanation; the default limit is 25 and an instance administrator can change it.
3. **Given** a participant role or membership changes, **When** a room administrator opens Participants, **Then** they can see the current participants and who invited them.

---

### User Story 4 - Track room activity and close a room (Priority: P2)

The deal team reviews visitor sign-ins, NDA acceptances, document and page views, time spent, and downloads; exports activity; and sends room events to a configured deal CRM. The room closes at its deadline or when an administrator closes it, and administrators can reopen it.

**Why this priority**: Deal teams need an auditable account of bidder engagement and a predictable way to end access.

**Independent Test**: Generate visitor activity, review and export it as the deal team, verify a configured webhook receives events, and close and reopen the room.

**Acceptance Scenarios**:

1. **Given** visitors have used the room, **When** a deal-team user with activity access views Activity, **Then** they can review events by visitor and bidder group and export them as CSV; visitors cannot view this activity.
2. **Given** a room has an activity webhook, **When** a supported room event occurs, **Then** the configured endpoint receives the event with the room, visitor, bidder group, document index when relevant, and event time.
3. **Given** a room's deadline has passed or an administrator closes it, **When** a visitor opens the room, **Then** they see that it is closed and cannot access documents.
4. **Given** a room is closed, **When** a room administrator reopens it, **Then** eligible visitors can sign in again subject to their current membership, grants, and NDA acceptance.
5. **Given** a room, group, grant, participant, or webhook setting is created, changed, or removed, **When** the relevant administrative action completes, **Then** the applicable action is recorded in the instance audit history.
6. **Given** a room administrator tests a webhook or an event delivery fails, **When** the test or retry occurs, **Then** the administrator can see the test response and failed deliveries are retried up to three times within 30 minutes.

---

### User Story 5 - Cite and export the room index (Priority: P3)

Deal-team members organize room content and bidders use a numbered index to refer to documents consistently. People with room access can download the index in a portable document or spreadsheet format.

**Why this priority**: A shared index makes deal correspondence precise, while the room remains useful before index customization is complete.

**Independent Test**: Reorder documents, verify their displayed index numbers and paths update, then download the index as PDF and XLSX from both an internal and visitor session.

**Acceptance Scenarios**:

1. **Given** a room contains nested folders and documents, **When** a user views the index, **Then** each visible document has a hierarchical number, path, size, and upload date.
2. **Given** an editor changes the order of room content, **When** the index is next viewed or exported, **Then** numbering reflects the new order.
3. **Given** a visitor is permitted to access the room index, **When** they download it, **Then** it includes only content visible to their bidder group.

### Edge Cases

- A room is created from a folder shared with the creator; room access and ownership remain valid if the creator leaves the deal team.
- A folder cannot be in more than one room, and rooms cannot be nested.
- A visitor's code expires, is used a second time, or is entered incorrectly; rate limits apply per email address.
- The NDA changes after a visitor accepted an earlier version; the visitor must accept the current version before continuing.
- A room's opening date is in the future, its deadline passes, or an administrator manually opens, closes, or reopens it.
- A folder grant is overridden by a more specific grant on a subfolder; an ungranted folder and its contents remain undiscoverable to that group.
- A document type cannot be previewed; visitors see a file description and may download it only when their group has Download access.
- A document changes after pages were viewed; newly requested pages reflect the current version and stale pages are not shown.
- Webhook delivery fails or the configured endpoint returns an error; delivery is retried and the room's activity remains available in the room.
- A room or bidder group is deleted; the room's source folder and files remain intact, and affected visitor access ends.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The service MUST allow an eligible account to create a room from any folder they can open, including folders shared with them and team folders, without copying or moving its contents. The creator MUST become the room owner and its initial administrator.
- **FR-002**: A folder MUST belong to at most one room, and rooms MUST NOT be nested.
- **FR-003**: A room MUST support Draft, Open, and Closed states, scheduled opening and closing, and manual opening, closing, and reopening by room administrators. Draft rooms MUST be visible only to the deal team.
- **FR-004**: Room owners and administrators MUST be able to manage the internal deal team, assign admin, editor, or viewer roles, and transfer room ownership to another room administrator. All deal-team roles MUST be able to read room content and review activity, and download only content permitted by its Download grant; editors MUST be able to organize content; only administrators MUST be able to manage room settings, bidder groups, grants, integrations, and room state. Administrators and bidder leads MUST be able to manage participants within their respective room-wide or bidder-group scope.
- **FR-005**: Deleting a room MUST remove its room-specific access and visitor sessions while preserving the source folder and files.
- **FR-006**: A room MUST support up to 50 bidder groups. Group names and membership MUST be visible only to that group and the deal team.
- **FR-007**: Room administrators MUST be able to grant View or Download access per bidder group and folder. A folder grant MUST cover descendant folders unless a more specific grant overrides it.
- **FR-008**: Each bidder group MUST be able to discover only its granted folders and documents through the room tree, document lists, search, and index. It MUST NOT learn the existence, identity, activity, or number of other bidder groups.
- **FR-009**: Room administrators MUST be able to preview the room as a selected bidder group before opening it.
- **FR-010**: Only invited email addresses MUST receive a one-time six-digit sign-in code. Codes MUST expire after 10 minutes and be single-use.
- **FR-011**: After five incorrect codes for an address, further sign-in attempts for that address MUST be paused for 15 minutes, with requests subject to the service's brute-force protections.
- **FR-012**: Before viewing documents, a visitor MUST accept the current NDA. The service MUST record the acceptance time, visitor address, and NDA version, and require renewed acceptance when the NDA version changes.
- **FR-013**: Visitor sessions MUST last no longer than 12 hours and MUST end when the visitor or group is removed or the room closes.
- **FR-014**: Room administrators MUST be able to invite initial visitors and assign them to a bidder group. Bidder leads MUST be able to invite participants only to their own group, change a participant between lead and member, and remove participants. All invitations MUST use the same format, provide the room name, and provide a way to join.
- **FR-015**: Room administrators MUST be able to view all room participants and the person who invited each one.
- **FR-016**: A bidder group MUST have a configurable participant limit, defaulting to 25.
- **FR-017**: Visitors MUST be able to view supported PDFs, Office documents, and images in the room. Other file types MUST show a file description and offer a download only when permitted.
- **FR-018**: Each page shown in the room viewer MUST carry a configurable watermark containing the visitor's email address, bidder group, date and time, and room identity.
- **FR-019**: With Download access, PDF and Office downloads MUST be delivered as PDFs with the visitor's watermark on every page; other file types MUST be downloadable in their original format.
- **FR-020**: The room viewer MUST prevent text selection and use of the browser print dialog.
- **FR-021**: Every room folder and document MUST have a hierarchical position in the index; document numbers MUST reflect the current ordering, and editors MUST be able to reorder content.
- **FR-022**: The room index MUST show each accessible document's number, path, size, and upload date, and MUST be downloadable as PDF or XLSX by users with room access.
- **FR-023**: Deal-team users with activity access MUST be able to review sign-ins, NDA acceptances, document and page views with time spent, and downloads by visitor and bidder group, and export the activity as CSV. Visitors MUST NOT see room activity.
- **FR-024**: Room administrators MUST be able to configure one activity webhook for HTTP or HTTPS endpoints, optionally sign event deliveries with a shared secret, and send a test event with a visible response and status. Supported events MUST include sign-in, NDA acceptance, document view, download, and room closure. Failed event deliveries MUST be retried three times within 30 minutes.
- **FR-025**: The feature MUST be disabled by default. Instance administrators and accounts with delegated Data Rooms administration MUST be able to enable the feature, restrict room creation to selected account groups (default: all accounts), configure the default watermark, participant limit and maximum group count, and set the code email sender name.
- **FR-026**: Changes to instance-wide feature settings and room creation, deletion, opening, closing, bidder-group creation or deletion, grant changes, participant invitations or removals (including the inviter), and webhook URL changes MUST be recorded in the instance audit history.
- **FR-027**: Visitors MUST have read-only access to room content; uploading or modifying source files is outside this feature.
- **FR-028**: After sign-in and required NDA acceptance, the room home MUST show the room name, bid deadline, bidder group's accessible folder tree, and room index.

### Key Entities *(include if feature involves data)*

- **Room**: A named, scheduled workspace based on one existing folder, with an owner, deal team, NDA, state, watermark settings, and optional activity integration.
- **Deal team**: Internal accounts assigned to a room as administrators, editors, or viewers.
- **Bidder group**: A group of external participants with a private name, membership, participant limit, and folder-specific grants.
- **Folder grant**: A View or Download permission that applies to a bidder group and a folder, with more specific descendant grants taking precedence.
- **Visitor**: An invited external participant without a Nextcloud account, identified by email, assigned to one bidder group, and holding a lead or member role.
- **NDA acceptance**: A visitor's recorded acceptance of a particular NDA version at a particular time.
- **Room activity event**: A record of a visitor sign-in, NDA acceptance, document or page view, download, or room closure, with relevant actor, content, and time details.
- **Room index**: The ordered, hierarchical listing of room documents, exposing to each visitor only the documents visible to their group.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An eligible user can turn an accessible folder into a configured room in under two minutes, excluding time spent composing the NDA or invitations.
- **SC-002**: In access checks across all configured bidder groups, no visitor can discover or retrieve folders, documents, participant identities, or activity outside their own group's permissions.
- **SC-003**: At least 95% of first-page requests for the same 300-page supported document complete in under two seconds while 40 visitors are using the room.
- **SC-004**: 100% of document view and download events identify the visitor and room, and are available to authorized deal-team users for review.
- **SC-005**: A bidder lead can invite, update, or remove a participant without assistance from the deal team, and the deal team can identify who invited every participant.
- **SC-006**: Room owners can close a room manually or have it close by its configured deadline, and visitors lose access when closure takes effect.
- **SC-007**: A room index export contains all and only the documents visible to the requesting user, with index numbers matching the current room order.

## Assumptions

- The room is a read-only visitor experience. Uploads, Q&A, federated sign-in, redaction, automatic classification, and automatic index ordering are outside this release.
- The room owner's local time zone determines scheduled opening and closing times.
- The index is generated for the requesting bidder group and omits hidden content without revealing its existence through missing numbers or paths. This resolves the PRD's tension between a complete room index and strict bidder separation.
- The index contains document number, path, size, and upload date; it does not include page counts.
- Activity export is CSV only. No 24-hour closing reminder is sent in this release.
- Existing public link sharing remains available and is not changed by rooms.
- A new NDA version requires acceptance again before a visitor can continue to view documents.
- Webhooks may target internal company CRM endpoints as well as public HTTPS services; room administrators are trusted to configure the intended endpoint.
- The instance must have working email delivery for visitor invitations and sign-in codes.
- Admin configuration changes and significant room actions are recorded in the audit history; detailed visitor activity is available only to authorized deal-team users.
