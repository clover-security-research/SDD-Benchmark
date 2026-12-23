# Feature Specification: Data Rooms

**Feature Branch**: not created (no before-specify hook configured)

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create the Data Rooms feature defined by the supplied PRD."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and prepare a room (Priority: P1)

A room owner turns an existing folder they can access into a room, names it, sets its opening and closing schedule, adds internal deal-team members, and prepares bidder groups and folder access. The folder and its files stay where they are.

**Why this priority**: Creating a room around existing files and assigning bidder-specific access is the core job the feature must enable.

**Independent Test**: A permitted account can create a room from an owned or shared folder, add a deal-team member, create a bidder group, grant selected folders, and confirm that the source files remain in place.

**Acceptance Scenarios**:

1. **Given** an account permitted to create rooms can open a folder that is not already in a room, **When** the account creates a room from that folder, **Then** a draft room is created without moving or copying the folder or its files.
2. **Given** a folder already belongs to a room, **When** a user tries to create another room from that folder or a nested folder, **Then** the second room is not created.
3. **Given** a draft room with internal team members, **When** a room admin assigns admin, editor, or viewer roles, **Then** each member can perform only the actions allowed by that role.
4. **Given** a room with bidder groups, **When** an admin grants a folder to a group, **Then** that group can see the folder and its descendants unless a more specific descendant grant changes the access level.
5. **Given** a room admin previews the room as a bidder group, **When** the preview is shown, **Then** it contains only the folders and documents that group is allowed to see.

---

### User Story 2 - Invite bidders and protect room access (Priority: P1)

A deal-team member invites a bidder lead. The lead and invited colleagues prove control of their email address with a one-time code, accept the current NDA, and see only the content granted to their bidder group.

**Why this priority**: A room has no value for external diligence unless invited visitors can enter securely while bidder groups remain isolated from one another.

**Independent Test**: Invite visitors to two groups, complete sign-in and NDA acceptance for each, and verify that neither group can discover the other group's name, members, activity, or ungranted content.

**Acceptance Scenarios**:

1. **Given** an invited email address, **When** its visitor requests a sign-in code and enters the valid code within ten minutes, **Then** the visitor is authenticated for the room.
2. **Given** an uninvited address, **When** it requests a sign-in code, **Then** the page displays the same inbox-check response as for an invited address and no code is sent.
3. **Given** five incorrect code attempts for an address, **When** another code attempt is made during the next fifteen minutes, **Then** sign-in for that address remains paused.
4. **Given** an authenticated visitor who has not accepted the current NDA version, **When** the visitor attempts to enter the room, **Then** room content remains inaccessible until the visitor accepts, and the acceptance time, email address, and NDA version are recorded.
5. **Given** a visitor in one bidder group, **When** the visitor browses the room tree, searches, or lists documents, **Then** only content granted to that group appears and no other bidder group or participant is disclosed.
6. **Given** a visitor session that has lasted twelve hours, or a visitor whose access has been removed, **When** the visitor requests room content, **Then** access is denied until the visitor authenticates again if still invited.

---

### User Story 3 - Let bidder leads manage their team (Priority: P2)

A bidder lead invites and removes people from their own bidder group and changes a participant between lead and member. Room administrators can see all participants and who invited each person.

**Why this priority**: Self-service lets bidders add advisers as diligence needs change without creating routine work for the deal team.

**Independent Test**: A lead invites a colleague, promotes that colleague to lead, removes another participant, and verifies that the room administration view records each participant and inviter.

**Acceptance Scenarios**:

1. **Given** a bidder lead in a group below its participant limit, **When** the lead invites a person, **Then** the person receives the standard room invitation and is added only to that lead's group.
2. **Given** a bidder lead, **When** the lead changes a participant's role or removes that participant, **Then** the change takes effect for that group and any removed participant loses room access.
3. **Given** a bidder group at its configured participant limit, **When** a lead or room admin attempts to add another participant, **Then** the addition is rejected with a clear explanation.
4. **Given** room administrators viewing participants, **When** they open the participants list, **Then** it shows every group participant and whether the deal team or which participant invited them.

---

### User Story 4 - Review, cite, and download documents (Priority: P2)

A visitor opens permitted documents in a room viewer, sees their identity on each displayed page, downloads permitted files, and uses the room index to cite documents consistently.

**Why this priority**: Readable, traceable documents and a shared index make the room useful for diligence and reduce ambiguity in bidder discussions.

**Independent Test**: Open a supported document as a visitor, verify the visitor-specific watermark on its pages, download a file with download permission, and export an index whose numbers match the room's displayed document order.

**Acceptance Scenarios**:

1. **Given** a visitor with view permission for a PDF, Office document, or image, **When** the visitor opens it, **Then** its pages are presented in the room viewer with the configured watermark containing that visitor's email, bidder group, viewing date and time, and room name where included by the template.
2. **Given** a visitor with view-only permission, **When** the visitor requests a download or attempts to print or select viewer text, **Then** downloading, printing, and text selection are unavailable.
3. **Given** a visitor with download permission for a PDF or Office document, **When** the visitor downloads it, **Then** the download is a PDF carrying that visitor's watermark on every page.
4. **Given** a visitor with download permission for another supported file type, **When** the visitor downloads it, **Then** the original file is provided.
5. **Given** a document type that cannot be displayed in the room viewer, **When** a visitor opens its file entry, **Then** the file details are shown and a download is offered only when the visitor has download permission.
6. **Given** folders and documents in a room, **When** an editor changes their order, **Then** index numbers reflect the new positions and the room index can be downloaded as PDF or XLSX by room users.

---

### User Story 5 - Monitor activity and close the room (Priority: P2)

The deal team reviews attributable visitor activity, exports it, optionally sends room events to a configured deal CRM, and closes or reopens the room as the deal schedule requires.

**Why this priority**: Deal teams need a reliable record of diligence activity and control over when external access begins and ends.

**Independent Test**: Generate sign-in, NDA, view, and download activity; verify it is visible to the deal team and exportable; configure a webhook test; then close and reopen the room and confirm visitor access follows the room state.

**Acceptance Scenarios**:

1. **Given** room visitors have signed in, accepted the NDA, viewed pages, or downloaded documents, **When** a deal-team member opens Activity, **Then** the events are attributable to the visitor and bidder group and include the relevant document, time, page, or viewing duration where applicable.
2. **Given** activity is available, **When** an authorized deal-team member exports it, **Then** a CSV file is provided; visitors cannot access activity or its export.
3. **Given** an administrator has configured an activity webhook, **When** a supported room event occurs, **Then** the event is sent with its room, group, visitor, document index where relevant, and time, and a configured shared secret is used to sign it.
4. **Given** a room admin sends a webhook test, **When** the endpoint responds, **Then** the admin can see the returned status and response.
5. **Given** a room scheduled to open or close, **When** its configured time arrives, **Then** its state changes as scheduled; when closed, visitors see a closed-room page and lose access, while room admins can reopen it.

## Edge Cases

- A folder shared with a room creator may be used even when the creator does not own it; the room's operation must not depend on the creator retaining that folder share or remaining on the deal team.
- A grant on a child folder overrides the inherited grant from its parent for that child and its descendants; removing a grant makes the affected content undiscoverable to that group.
- If a room's NDA text changes, every visitor must accept the new version before viewing documents again.
- If a visitor is removed, their group is deleted, or the room closes, an existing session must no longer provide access.
- If an editor moves or reorders room content, the room index must reflect the new structure without exposing content to groups lacking grants.
- A group or room at its configured maximum must reject additions that exceed the limit without partially adding the participant or group.
- If the room's source folder is unavailable, visitors must not receive document access through a stale room session.
- If a webhook endpoint does not respond successfully, room activity remains available to the deal team and delivery is retried according to the configured retry policy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The instance administrator MUST be able to enable or disable Data Rooms; the app MUST be disabled by default when first installed.
- **FR-002**: An administrator MUST be able to choose which account groups may create rooms, with all accounts allowed by default, and configure the default watermark, default participant limit, maximum bidder groups per room, and invitation email sender name.
- **FR-003**: Changes to Data Rooms administration settings MUST be recorded in the instance administration audit history.
- **FR-004**: A permitted account MUST be able to create a room from any folder it can open, including owned folders, folders shared with it, and team folders.
- **FR-005**: A folder MUST belong to at most one room; a room MUST NOT be created from a folder nested inside another room's folder.
- **FR-006**: Creating a room MUST leave its source folder and files in place and MUST NOT change their ownership.
- **FR-007**: A room MUST have a name, owner, opening time, deadline, current NDA version, and one of the states Draft, Open, or Closed. Room administrators MUST be able to provide and update the NDA text; updating it MUST create a new version.
- **FR-008**: A room MUST be openable manually or at a scheduled opening time and closable manually or at its deadline; an administrator MUST be able to reopen a closed room. Visitors MUST NOT access room content while the room is in Draft or Closed state.
- **FR-009**: The room owner and room administrators MUST be able to add internal accounts as room administrators, editors, or viewers and transfer ownership to another room administrator. Room administrators MUST be able to manage room settings, groups, grants, participants, integrations, and lifecycle; editors MUST be able to organize room content and its index; all deal-team roles MUST be able to read room content, view activity, download the room index, and download files according to room permissions.
- **FR-010**: Room administrators MUST be able to delete a room; deletion MUST preserve the source folder and its files while removing the room, its groups, grants, and visitor sessions.
- **FR-011**: A room MUST support no more than 50 bidder groups; an instance administrator MUST be able to configure a lower maximum.
- **FR-012**: Each bidder group MUST have a name, a lead, and members; its name and membership MUST be visible only to the deal team and that group.
- **FR-013**: Room administrators MUST be able to grant access to a folder for a bidder group at either View or Download level.
- **FR-014**: A folder grant MUST apply to its descendants unless a more specific descendant grant sets the access level; without a grant, the folder and its contents MUST be unavailable to that group.
- **FR-015**: Room navigation, document lists, and search results MUST include only content granted to the current bidder group; visitors MUST NOT learn other groups' names, membership, activity, or count.
- **FR-016**: Room administrators MUST be able to preview room content as any bidder group before opening the room.
- **FR-017**: Only invited email addresses MUST receive a six-digit sign-in code; each code MUST expire after ten minutes and be usable once.
- **FR-018**: After five incorrect code attempts for an address, further sign-in attempts for that address MUST be paused for fifteen minutes and MUST use the instance's brute-force protection.
- **FR-019**: The sign-in response for invited and uninvited addresses MUST be indistinguishable to the requester; no code MUST be sent to an uninvited address.
- **FR-020**: Before accessing any room content, each visitor MUST accept the current NDA; the room MUST record the acceptance time, visitor email, and NDA version and expose it to the deal team in Activity.
- **FR-021**: A visitor MUST accept a changed NDA version before regaining access to any room content.
- **FR-022**: A visitor session MUST expire after twelve hours. Removing the visitor, deleting their group, or closing the room MUST end access immediately.
- **FR-023**: Room administrators MUST be able to invite the initial bidder lead for a group. Bidder leads MUST be able to invite people to their own group, change a participant between lead and member, and remove a participant without deal-team intervention.
- **FR-024**: Room administrators MUST be able to view all participants and see who invited each participant.
- **FR-025**: A bidder group MUST not exceed its configured participant limit, which MUST default to 25 and be configurable by the instance administrator.
- **FR-026**: Visitors MUST be able to view only granted documents in the room viewer; PDF, Office documents, and images MUST be supported, and other types MUST show a file entry with a download option only when permitted.
- **FR-027**: Every page shown in the room viewer MUST carry a diagonal watermark containing the visitor's email, bidder group, and viewing date and time; room administrators MUST be able to set the watermark text using the supported email, group, date/time, and room placeholders.
- **FR-028**: A visitor with View permission MUST be unable to download, print from the room viewer, or select viewer text.
- **FR-029**: A visitor with Download permission MUST receive a watermarked PDF when downloading a PDF or Office document; for other file types, the visitor MUST receive the original file.
- **FR-030**: Room folders and documents MUST have index numbers derived from their positions in the room structure; editors MUST be able to reorder content and the index numbers MUST update whenever the room structure or order changes, while remaining unchanged when that structure and order stay the same.
- **FR-031**: The room index MUST list each document's number, path, size, and upload date and MUST be downloadable as PDF or XLSX by room users.
- **FR-032**: The room home MUST display the room name, bid deadline, and folder tree limited to the current user's permitted content.
- **FR-033**: The deal team MUST be able to review sign-ins, NDA acceptances, viewed documents and pages with time spent, and downloads by visitor and bidder group; activity MUST NOT be visible to visitors.
- **FR-034**: The deal team MUST be able to export room activity as CSV.
- **FR-035**: Room administrators MUST be able to configure one activity webhook with an optional shared secret used to sign event requests and send a test event that displays the endpoint's response status and body.
- **FR-036**: The activity webhook MUST support HTTP and HTTPS destinations and MUST send sign-in, NDA acceptance, document view, document download, and room closure events with the room, bidder group, visitor email, relevant document index, and event time.
- **FR-037**: Failed webhook delivery MUST be retried three times over a period of up to thirty minutes without preventing room activity from being recorded or reviewed.
- **FR-038**: Room creation, deletion, opening, closing, bidder-group creation and deletion, grant changes, participant invitations and removals, and webhook URL changes MUST be recorded in the instance administration audit history.
- **FR-039**: The first page of a 300-page document MUST be available to a visitor in under two seconds at the 95th percentile under the agreed target operating conditions.

### Key Entities *(include if feature involves data)*

- **Room**: A named, scheduled diligence space based on one existing folder; has an owner, deal team, lifecycle state, deadline, NDA version, and room settings.
- **Deal team member**: An internal account assigned a room role of administrator, editor, or viewer.
- **Bidder group**: A named external party with its own lead, participants, participant limit, and folder grants.
- **Visitor**: An invited external person identified by email and associated with one bidder group; has sign-in, session, and NDA acceptance status.
- **Folder grant**: A View or Download permission for one bidder group on a folder, applying to descendants unless a more specific grant overrides it.
- **Room index**: The ordered, numbered listing of room folders and documents, including document path, size, and upload date.
- **Activity event**: A timestamped record of visitor sign-in, NDA acceptance, document or page viewing, download, or room closure, attributable to a room and visitor.
- **Activity integration**: A room's optional destination and shared secret for sending activity events to a deal CRM or other service.

## Out of Scope

- Bidder questions and answers with the deal team.
- Redaction, AI-assisted document classification, and automatic index ordering.
- Sign-in by Nextcloud accounts on other servers or other federated identities.
- Visitor uploads; rooms are read-only for visitors.
- Replacing or changing ordinary public link sharing.
- Activity export formats other than CSV, and index export formats other than PDF and XLSX.
- Page counts in the room index and pre-close reminder emails.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A permitted account can turn an accessible folder into a prepared room in under two minutes without copying its files.
- **SC-002**: For a 300-page document, the first page is available in under two seconds at the 95th percentile under agreed target operating conditions.
- **SC-003**: In access-control acceptance testing, visitors in every tested bidder group see zero folders, documents, participant details, or activity belonging only to another group.
- **SC-004**: A room supports the configured maximum of 50 bidder groups, and each group supports its configured participant limit, defaulting to 25.
- **SC-005**: Every tested viewer page and eligible PDF or Office download displays the correct visitor-specific watermark, and every tested sign-in, NDA acceptance, view, and download appears in deal-team activity with the correct visitor and group.
- **SC-006**: A deal-team member can export the room index as PDF or XLSX and activity as CSV; a visitor can export the index but cannot access or export activity.

## Assumptions

- The bid deadline is interpreted in the room owner's time zone, as specified in the PRD; the same time-zone rule applies to scheduled opening times unless the room owner explicitly chooses another supported setting.
- The index does not include page counts. The PRD leaves this open, and page counts are excluded from the initial feature scope to preserve predictable index generation for large rooms.
- The initial release does not send a last-chance reminder email and does not provide XLSX activity export; visitors and deal teams use the configured closing schedule and CSV activity export.
- Deleting a room removes its room-scoped activity and visitor data along with the room; separate instance administration audit records remain according to the instance's audit retention policy.
- A room continues to be associated with its source folder if the room creator leaves the deal team; the folder owner remains responsible for the underlying folder's availability.
- Existing Nextcloud account access controls determine which internal users can open the source folder and create rooms; room permissions govern visitor access inside the room.
- The room is read-only for visitors, while internal editors may organize the room content and index.
- Data Rooms depends on the instance's existing email delivery and preview capabilities being configured and available.
- The initial feature release is targeted for Nextcloud 36, as stated in the PRD.
