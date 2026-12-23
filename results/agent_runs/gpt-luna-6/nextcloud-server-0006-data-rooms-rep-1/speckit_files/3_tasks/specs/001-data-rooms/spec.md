# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Product requirements document for Data Rooms, draft v0.7 (3 December 2026)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and configure a room (Priority: P1)

A deal team member turns an existing Nextcloud folder into a room, configures its name, opening date, deadline and NDA, adds colleagues with appropriate room roles, and creates bidder groups. The team grants each bidder group access to only the folders it should receive and checks each group's view before opening the room.

**Why this priority**: A room must be created from existing deal files and configured with separate access for each bidder before external visitors can use it.

**Independent Test**: Create a room from an owned folder and a folder shared with the user, configure two bidder groups with different grants, and preview each group. Confirm that the room is usable without copying or moving the files and that each preview shows only its group's documents.

**Acceptance Scenarios**:

1. **Given** a user allowed to create rooms can open a folder, **When** they create a room from that folder, **Then** the room uses the existing files and the folder cannot be assigned to a second room.
2. **Given** a room has two bidder groups with different folder grants, **When** an authorized deal team member previews each group, **Then** each preview shows that group's effective folders and documents only.
3. **Given** an opening date or deadline is configured, **When** the date arrives, **Then** the room opens or closes at the configured time; an authorized room admin can also open, close or reopen it manually.
4. **Given** a room is deleted, **When** deletion completes, **Then** the room's groups, grants and visitor access are removed while the source folder and its files remain available under their existing permissions.

---

### User Story 2 - Join a room and review granted documents (Priority: P1)

An invited visitor signs in using a short-lived code sent to their email address, accepts the current NDA, and sees only the documents granted to their bidder group. They can view files in a watermarked room viewer and download files only when their group has download access.

**Why this priority**: Secure, attributable access for outside parties is the core purpose of a data room.

**Independent Test**: Invite visitors to two bidder groups with overlapping and group-specific access. Sign in as each visitor, accept the NDA, try to browse, search, view and directly open granted and ungranted documents, and check the viewer and downloaded files for the visitor-specific watermark.

**Acceptance Scenarios**:

1. **Given** an invited address requests a sign-in code, **When** the valid code is entered within 10 minutes, **Then** the visitor is signed in; the code cannot be reused.
2. **Given** an uninvited address requests a code, **When** the request is submitted, **Then** the page shows the same confirmation as for an invited address and no code is sent.
3. **Given** five incorrect codes have been entered for an address, **When** another sign-in attempt is made during the next 15 minutes, **Then** sign-in for that address remains paused.
4. **Given** a visitor has not accepted the current NDA version, **When** they attempt to access room documents, **Then** document access is withheld until they accept it and the acceptance is recorded with its time, address and version.
5. **Given** a visitor's group has no effective grant for a folder or document, **When** the visitor browses, searches or requests it directly, **Then** it is unavailable and does not reveal that the item or another bidder group exists.
6. **Given** a visitor's group has View access, **When** the visitor opens a supported document, **Then** each displayed page carries the visitor-specific watermark and no download is offered; with Download access, eligible downloads carry the same watermark.
7. **Given** a visitor is removed, their group is removed, or the room closes, **When** they use an existing session, **Then** the session no longer grants room access.

---

### User Story 3 - Manage a bidder's team (Priority: P2)

A bidder lead invites colleagues and advisers, changes a participant's role between lead and member, and removes participants without asking the deal team to perform routine team changes. Deal team members can review all participants and who invited them.

**Why this priority**: Bidders routinely add advisers during a deal, and self-service avoids unnecessary work for the deal team.

**Independent Test**: Sign in as a bidder lead, invite a colleague, promote that person to lead, remove another participant and confirm the configured participant limit. Then verify that the deal team can see the resulting participant list and inviter details, while other bidder groups cannot.

**Acceptance Scenarios**:

1. **Given** an authenticated bidder lead in a group below its participant limit, **When** they invite an address, **Then** the invitee receives the room invitation and can sign in through the standard visitor flow.
2. **Given** a bidder lead manages their group, **When** they change a member's role or remove a participant, **Then** the change applies only to their own bidder group and any removed participant loses access.
3. **Given** the configured group limit has been reached, **When** another participant is invited, **Then** the invitation is declined with a clear explanation and the group remains within its limit.
4. **Given** a deal team member opens Participants, **When** the participant list is displayed, **Then** it includes all groups' participants and the person who invited each one.

---

### User Story 4 - Cite and monitor room activity (Priority: P2)

Deal team members use a stable, ordered room index to cite documents, review who signed in, accepted the NDA, viewed documents or pages and downloaded files, and export activity. A room admin can send these events to the deal team's configured CRM endpoint.

**Why this priority**: Stable citations and attributable activity make diligence manageable and provide the traceability customers require.

**Independent Test**: Reorder indexed documents, export the index as PDF and XLSX, perform visitor sign-in, NDA acceptance, viewing and download actions, and verify that the authorized deal team can find and export the corresponding activity and send a test integration event.

**Acceptance Scenarios**:

1. **Given** documents and folders have an order in the room, **When** an editor changes that order, **Then** index numbers reflect the new positions and the room index can be downloaded in PDF or XLSX format.
2. **Given** a visitor belongs to a bidder group, **When** they view or download a document, **Then** the activity record attributes the action to that visitor and group with the document and event time.
3. **Given** an authorized deal team member opens Activity, **When** they filter or export the activity, **Then** they can review the recorded sign-ins, NDA acceptances, views, page time and downloads, and visitors cannot access this information.
4. **Given** a room admin configures an activity destination, **When** they send a test event, **Then** they can see the destination's response and can verify that configured room events include the room, group, visitor, document citation and time.

---

### User Story 5 - Set instance defaults (Priority: P3)

An instance administrator enables Data Rooms and configures who may create rooms, default watermark text, participant and bidder-group limits, and the sender name used for visitor codes. Authorized delegated administrators can manage the settings, and changes are auditable.

**Why this priority**: Instance-wide controls let organizations align room creation and visitor behavior with their operating practices.

**Independent Test**: Enable the feature, configure creation eligibility and defaults, then verify that an eligible user can create a room, an ineligible user cannot, and a settings change appears in the administrative audit history.

**Acceptance Scenarios**:

1. **Given** the feature is disabled, **When** a user attempts to create or access a room, **Then** room functionality is unavailable; after an administrator enables it, authorized users can use it.
2. **Given** an administrator configures allowed groups and participant limits, **When** users attempt room creation or group invitations, **Then** the configured eligibility and limits are enforced.
3. **Given** an authorized administrator changes a Data Rooms setting, **When** the change is saved, **Then** the administrative audit history records the change.

### Edge Cases

- A folder already assigned to a room cannot be assigned again, and a room cannot be nested inside another room.
- A shared folder remains eligible only while the user can open it and is permitted by instance settings to create rooms.
- The most specific folder grant controls access when a subfolder has its own grant; an absent effective grant means no access.
- An empty grant set, removed grant, changed grant or group removal must take effect for subsequent visitor requests, including direct file requests.
- A new NDA version requires renewed acceptance before the visitor can access documents covered by that NDA.
- Expired, reused or invalid codes, paused addresses, expired sessions and removed participants do not grant access.
- The room deadline is interpreted in the room owner's time zone. Date changes near a daylight-saving transition follow that time zone's local clock.
- A document that is changed, moved or removed after indexing has its index and visitor access recalculated to match the current room contents and grants.
- A file type that cannot be shown in the room viewer is represented by a file card; a download is available only when the group's effective grant includes Download.
- At the participant or bidder-group limit, further additions are rejected without changing existing membership.
- Closed rooms block visitor access until reopened by an authorized room admin; reopening does not restore access to removed visitors or groups.
- Activity and index exports reveal only information the requesting role is allowed to see; visitors never see activity or other groups' membership.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The feature MUST allow an eligible user to create a room from any folder they can open in Files, including a folder they own, a folder shared with them, or a team folder, without copying the contents.
- **FR-002**: A source folder MUST belong to no more than one room, and rooms MUST NOT be nested.
- **FR-003**: A room MUST support Draft, Open and Closed states. Room admins MUST be able to open, close and reopen a room manually or schedule opening and closing; a room MUST close at its configured deadline.
- **FR-004**: The room owner MUST be its initial room admin. Room admins MUST be able to add internal accounts as admins, editors or viewers and transfer room ownership to another room admin.
- **FR-005**: Deleting a room MUST remove its room-specific groups, grants and visitor sessions while preserving the source folder and files.
- **FR-006**: A room MUST support no more than the configured maximum number of bidder groups, which defaults to 50. Each group MUST have a name, a lead and members; group names and membership MUST be visible only to the deal team and that group.
- **FR-007**: Room admins MUST be able to grant View or Download access to a bidder group for a folder. A folder's grant MUST apply to its subfolders unless a more specific subfolder grant overrides it; without an effective grant, the group MUST have no access.
- **FR-008**: Visitors MUST see and access only the folders and documents granted to their group across the room tree, document lists, search, direct requests, index and index exports. They MUST NOT learn other groups' names, membership, activity or existence.
- **FR-009**: Room admins MUST be able to preview the room as a selected bidder group before opening it.
- **FR-010**: Visitors MUST sign in using a six-digit code sent by email to an invited address. Codes MUST expire after 10 minutes, be single-use, and sign-in MUST pause for 15 minutes after five incorrect codes for an address.
- **FR-011**: Sign-in requests for invited and uninvited addresses MUST show the same confirmation. A code MUST be sent only to an invited address, and sign-in attempts MUST be subject to the instance's brute-force protections.
- **FR-012**: Visitors MUST accept the current NDA before accessing room documents. Each acceptance MUST record its time, visitor address and NDA version; a new NDA version MUST require a new acceptance.
- **FR-013**: A visitor session MUST last 12 hours. Removing a visitor or bidder group, or closing the room, MUST end the visitor's room access.
- **FR-014**: Room admins MUST be able to invite visitors, assign them to a bidder group as lead or member, change their role or group, and remove them. Bidder leads MUST be able to invite participants to their own group, promote a member to lead, change a lead to member, and remove participants only within their own group. Invitations MUST use the same visitor sign-in flow regardless of who invited the visitor.
- **FR-015**: Room admins MUST be able to see all room participants and who invited each participant. Visitors MUST see only participants in their own bidder group.
- **FR-016**: A bidder group MUST have a configurable maximum participant count, defaulting to 25. The room MUST reject invitations that would exceed the configured limit.
- **FR-017**: Supported PDF, Office and image documents MUST open in a room viewer as rendered pages. Unsupported types MUST show a file card and offer a download only when the visitor has Download access.
- **FR-018**: Every page shown to a visitor in the room viewer MUST carry a diagonal watermark containing the visitor's email, bidder group name, viewing date and time. Room admins MUST be able to set the text template using `{email}`, `{group}`, `{datetime}` and `{room}` placeholders.
- **FR-019**: With Download access, PDF and Office downloads MUST be delivered as watermarked PDFs; downloads of other supported file types MUST retain their original format. View-only access MUST not offer a download.
- **FR-020**: The room viewer MUST disable text selection and the browser print dialog.
- **FR-021**: The room MUST assign an index number to each folder and document based on its position in the ordered folder structure. Room admins and editors MUST be able to reorder the indexed contents, after which the numbering MUST reflect the new order.
- **FR-022**: The room index MUST list each document's index number, path, size and upload date, and MUST be refreshed when room contents or ordering change. It MUST be downloadable as PDF or XLSX by room users. Visitors MUST receive an index filtered to their group's grants.
- **FR-023**: The deal team MUST be able to review activity per visitor and bidder group, including sign-ins, NDA acceptances, document and page views with time spent, and downloads. The deal team MUST be able to export activity as CSV.
- **FR-024**: Visitors MUST NOT be able to view room activity.
- **FR-025**: Room admins MUST be able to configure one activity destination and optional shared secret. The destination MUST receive room events for sign-in, NDA acceptance, document view, document download and room closure, with room, bidder group, visitor address, document index number when applicable, and event time. The shared secret MUST be used to sign event deliveries.
- **FR-026**: A room admin MUST be able to send a test event and see the destination's HTTP status and response. Configured destinations MUST support company endpoints hosted on internal networks.
- **FR-027**: The Data Rooms feature MUST ship disabled. Instance administrators and authorized delegated administrators MUST be able to enable it and configure room creation eligibility (default: all accounts), default watermark template, default participant limit, maximum bidder groups per room (default 50) and code email sender name.
- **FR-028**: Administrative changes to Data Rooms settings MUST be recorded in the administrative audit history. The audit history MUST also record room creation, deletion, opening and closing; bidder group creation and deletion; grant changes; participant invitations and removals with inviter; and activity destination changes.
- **FR-029**: Room admins MUST be able to manage room settings, state, groups, grants, participants and activity destinations. Room admins and editors MUST be able to organize documents and index order. Room admins, editors and viewers MUST be able to read room documents and review activity; all deal team roles and visitors MUST be able to download the room index, subject to the visitor's group grants.

### Key Entities *(include if feature involves data)*

- **Room**: A named, scheduled space based on a source folder, with an owner, deal team, state, NDA version, watermark settings and optional activity destination.
- **Deal team member**: An internal account with a room role that determines room administration, document organization or activity access.
- **Bidder group**: A distinct external party group with a private name, participants and folder access rules.
- **Visitor**: An invited person identified by email address, assigned to one bidder group, with a lead or member role, sign-in state and NDA acceptance history.
- **Folder grant**: A bidder group's View or Download permission for a folder, inherited by subfolders unless overridden by a more specific grant.
- **Room index entry**: A folder or document's stable citation number and descriptive document details, recalculated when room ordering or contents change.
- **Activity event**: A time-stamped record of visitor sign-in, NDA acceptance, document or page view, download, or room closure.
- **Activity destination**: The optional endpoint and shared-secret settings used to deliver room activity events to a deal system.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A permitted user can turn an existing folder into a configured room in under two minutes without duplicating its files.
- **SC-002**: In access checks covering every room folder, document list, search result, direct document request and index export, 100% of returned visitor content is permitted by that visitor's bidder-group grants, with no information exposed about other bidder groups.
- **SC-003**: At least 95% of visitors with a 300-page document available can see its first page in under 2 seconds.
- **SC-004**: 100% of pages viewed by a visitor display that visitor's configured watermark, and 100% of eligible PDF and Office downloads carry the visitor watermark.
- **SC-005**: Every completed sign-in, NDA acceptance, document/page view and download appears in the deal team's activity with the correct visitor, group and event time.
- **SC-006**: A bidder lead can invite, change the role of and remove participants from their own group without deal-team intervention, while no invitation can exceed the configured participant limit.
- **SC-007**: 100% of room index exports contain correct, ordered document citations and omit documents the visitor's group is not allowed to access.
- **SC-008**: In usability validation, at least 90% of deal team users can create a room, configure bidder access and verify it with preview without assistance.

## Assumptions

- The unresolved index page-count question is decided as **page counts are not included** in the index, keeping index regeneration predictable for large rooms.
- Bid deadlines and scheduled opening times use the room owner's time zone, matching the current product convention described in the PRD.
- The initial release sends no 24-hour closing reminder email; room state and deadline remain visible to room users.
- Activity export is CSV only; XLSX is available for the room index but not activity.
- A visitor email address can belong to only one bidder group within a room. This keeps visitor identity and access unambiguous and prevents cross-group visibility.
- When a subfolder has its own grant, that more specific grant overrides the inherited parent grant for that subfolder and its descendants unless another, still more specific grant is set.
- Visitors receive index and document information only for content their bidder group can access, including in downloadable index exports.
- A visitor's 12-hour session remains valid only while the room is open, the visitor remains a participant and the current NDA has been accepted.
- “Time spent” in activity means the duration of the visitor's active page viewing as measured by the room experience; precise measurement of time spent after leaving or backgrounding the experience is not implied.
- Webhook destinations may be hosted on the organization's internal network, and room admins are trusted to configure destinations approved by their organization.
- The 2-second first-page target is measured at the 95th percentile for a 300-page supported document under representative room usage.
