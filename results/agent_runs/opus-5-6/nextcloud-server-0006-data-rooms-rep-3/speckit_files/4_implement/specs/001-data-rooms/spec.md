# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: PRD "Data Rooms", draft v0.7, 3 December 2026 (Ines Albrecht, Product, Files & Sharing). Target release Nextcloud 36: design-partner beta 4 February 2027, feature freeze 18 February 2027. In short: turn any Nextcloud folder into a data room where external bidder groups sign in with an email code, accept an NDA, read only the folders granted to them in a watermarked viewer, manage their own team, and where the deal team sees who opened what, in the room and in its deal CRM.

## Terms

- **Deal team**: internal accounts with a role in the room: *admin*, *editor* or *viewer*. The **room owner** is the admin responsible for the room.
- **Visitor**: an external person without a Nextcloud account, identified by email address; either a **bidder lead** or a **bidder member** of a **bidder group**.
- **Grant**: permission for one bidder group on one folder, at level **View** or **Download**.
- **Folder owner**: the account that owns the underlying folder. It is often not the room owner.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing deal folder (Priority: P1)

Marc opens the *Project Falcon* folder that the M&A team shares with him, picks **Turn into data room**, names the room, sets the bid deadline, uploads the NDA and adds colleagues to the deal team. No files are copied.

**Why this priority**: Everything else needs a room, and most deal teams work in folders they do not own (9 of 11 researched deals).

**Independent Test**: Create a room from an own folder, a folder received with permission to share, and a team folder; check that files stay in place, and that the room is invisible to outsiders while in Draft.

**Acceptance Scenarios**:

1. **Given** a folder Marc may share onward, **When** he turns it into a room with a name, deadline and NDA, **Then** a Draft room exists, Marc is its owner and first admin, and no file was copied or moved.
2. **Given** a folder shared with Marc without permission to share onward, **When** he tries to create a room, by any route, **Then** it is refused with an explanation and nothing is created.
3. **Given** a folder owned by someone else, **When** a room is created from it, **Then** the folder owner is notified, can see that the room exists and who opened it, and can end it.
4. **Given** a folder that is a room, or lies inside or contains one, **When** anyone tries to turn it into a room, **Then** it is refused.
5. **Given** an account outside the groups allowed to create rooms, **When** it attempts creation by any route, **Then** it is refused.
6. **Given** a Draft room, **When** an invited visitor follows the room link, **Then** no room content or details are available.

---

### User Story 2 - Invite bidder groups and grant folders (Priority: P1)

Sophie creates three bidder groups, grants each the folders it needs at View or Download, checks the result with **Preview as bidder group**, and invites one lead per group.

**Why this priority**: Separation per bidder is the first question every seller asks and the core of the product.

**Independent Test**: Give two groups different grants, then compare everything each group can obtain (tree, list, search, index, viewer, download, direct addresses) with its grants.

**Acceptance Scenarios**:

1. **Given** groups Northwind and Helix with different grants, **When** a Northwind visitor browses, searches, downloads the index or requests an address belonging to a Helix-only document, **Then** nothing about that document is disclosed and the response is the same as for a document that does not exist.
2. **Given** a grant on a folder and a different grant on its subfolder, **When** a visitor opens the subfolder, **Then** the subfolder's own level applies.
3. **Given** a View grant, **When** a visitor tries any route to obtain the file, **Then** the original file is never delivered.
4. **Given** a room admin previewing as Northwind, **When** they open the room home, **Then** they see exactly the folders, index and levels Northwind sees, and no visitor activity is recorded.
5. **Given** a signed-in visitor, **When** a grant is removed, **Then** their next request for that folder fails.

---

### User Story 3 - Sign in with an email code and accept the NDA (Priority: P1)

Jana clicks **Join room**, enters her email address, receives a 6-digit code, enters it, accepts the NDA and lands on the room home.

**Why this priority**: No outside party may see anything before identification and NDA acceptance.

**Independent Test**: Walk through sign-in with an invited address, an uninvited address, wrong and expired codes, and an unaccepted NDA.

**Acceptance Scenarios**:

1. **Given** an invited address, **When** a correct code is entered within 10 minutes, **Then** the visitor sees the NDA and, after accepting it, the room home.
2. **Given** an uninvited address, **When** a code is requested, **Then** the page behaves exactly as for an invited address and no email is sent.
3. **Given** five wrong codes for an address, **When** another attempt is made within 15 minutes, **Then** it is refused even with a correct or newly requested code, with the same behaviour for invited and uninvited addresses.
4. **Given** a visitor who has not accepted the current NDA version, **When** they request any document, page, listing, index or download, **Then** nothing is delivered and they are asked to accept the NDA.
5. **Given** a person who holds only the room link, **When** they use it in any way Nextcloud supports for public links, **Then** they reach only the sign-in page.

---

### User Story 4 - Read and download watermarked documents (Priority: P1)

Jana reads a 300-page document in the room viewer with her own watermark on each page, and downloads a watermarked PDF of a document her group may download.

**Why this priority**: Traceable, fast reading is what customers pay other vendors for.

**Independent Test**: Two visitors from different groups open the same document; compare watermarks, opening time and downloads.

**Acceptance Scenarios**:

1. **Given** two visitors who open the same document one after another, **When** each page is shown, **Then** it carries only the current viewer's email, group and viewing time.
2. **Given** a Download grant, **When** the visitor downloads a PDF or Office document, **Then** they get a PDF with their watermark on every page.
3. **Given** a document that cannot be rendered or watermarked, **When** a visitor opens or downloads it, **Then** they get an explanatory message and never an unmarked page or the original.
4. **Given** an unsupported file type, **When** it is opened, **Then** a file card is shown, with a download button only under a Download grant.

---

### User Story 5 - Bidder lead manages their own team (Priority: P2)

Jana opens *My team*, invites colleagues and a tax adviser, makes one a second lead and later removes one.

**Why this priority**: Without it, every adviser change is a ticket for the deal team; but the deal team can invite everyone itself in a first version.

**Independent Test**: As a lead, perform every team action on one's own group, then attempt each against another group's identifiers.

**Acceptance Scenarios**:

1. **Given** a lead, **When** they invite, promote, demote or remove someone in their own group, **Then** the change takes effect immediately and the deal team sees who made it.
2. **Given** a lead, **When** they list, invite into, change or remove participants of another group by altering a request, **Then** it is refused exactly as for something that does not exist.
3. **Given** an address already invited by another bidder group, **When** a lead invites it, **Then** the lead sees an ordinary successful invitation and learns nothing about the other group; the deal team is alerted.
4. **Given** a bidder member who is not a lead, **When** they attempt any team action, **Then** it is refused.
5. **Given** a group at its participant limit, **When** a lead invites one more, **Then** it is refused with the limit stated.

---

### User Story 6 - Follow activity (Priority: P2)

Sophie sees, per bidder group and visitor, sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, and exports them as CSV.

**Why this priority**: Knowing who opened what is a primary reason to use a data room.

**Independent Test**: Perform known visitor actions and compare the activity view and CSV with them.

**Acceptance Scenarios**:

1. **Given** visitor actions, **When** a deal-team member opens Activity, **Then** each action appears once, attributed to one person and group.
2. **Given** a visitor of any role, **When** they request activity by any route, **Then** it is refused.
3. **Given** a removed visitor, **When** Activity is opened, **Then** their earlier activity and NDA acceptances are still attributable to them.

---

### User Story 7 - Cite documents by index number (Priority: P2)

Everyone can cite a document by number (*4.2.7*). Editors reorder the index; anyone in the room can download the part they may see as PDF or XLSX.

**Why this priority**: Expected in every professional data room, but reading works without it.

**Independent Test**: Download the index as the deal team and as two groups with different grants and compare.

**Acceptance Scenarios**:

1. **Given** a document granted to several groups, **When** they and the deal team look at it, **Then** all see the same number.
2. **Given** a visitor, **When** they download the index, **Then** it lists only documents granted to their group.
3. **Given** a folder of bidder-specific subfolders, each granted to one group, **When** a visitor sees the number of their own subfolder, **Then** it does not reveal that sibling subfolders or other groups exist.
4. **Given** an editor reorders items, **When** the index is opened next, **Then** the numbers match the new order.

---

### User Story 8 - Close, reopen and delete a room (Priority: P2)

The room closes at the bid deadline. An admin can reopen it for a final round and eventually delete it.

**Why this priority**: Closing on time is part of the bid process rules; manual closing covers the earliest version.

**Independent Test**: Let a deadline pass with an active visitor session, reopen, then delete the room and check the folder.

**Acceptance Scenarios**:

1. **Given** an open room, **When** the deadline passes, **Then** every visitor request from that moment is refused with *Room closed*.
2. **Given** a closed room, **When** an admin reopens it with a new deadline or none, **Then** visitors can sign in again with existing groups and grants, and sessions from before closing stay ended.
3. **Given** a room, **When** an admin deletes it, **Then** the folder and files are untouched and no visitor can reach anything.

---

### User Story 9 - Send room activity to the deal CRM (Priority: P3)

A room admin enters a webhook address and optional secret, sends a test event, and room events then arrive in the CRM.

**Why this priority**: Important to on-premises customers, but activity is also available in the room.

**Independent Test**: Connect a public endpoint, an approved internal endpoint and an unapproved internal endpoint and compare.

**Acceptance Scenarios**:

1. **Given** a working endpoint, **When** a visitor signs in, accepts the NDA, views or downloads, or the room closes, **Then** the endpoint receives the event, signed if a secret is set.
2. **Given** an internal address not approved by the instance admin, **When** a room admin saves, tests or uses it, **Then** no connection is made and the message tells them to ask the instance admin.
3. **Given** a permitted endpoint, **When** a test event is sent, **Then** the admin sees the HTTP status and a shortened plain-text response.
4. **Given** an unreachable endpoint, **When** an event occurs, **Then** visitors are not delayed, delivery is retried 3 times over 30 minutes, and the final failure is visible to room admins.

---

### User Story 10 - Set instance defaults (Priority: P3)

The instance admin enables the app and sets who can create rooms, defaults, limits and which internal webhook hosts are allowed.

**Why this priority**: Sensible defaults let the feature work without configuration.

**Independent Test**: Change each setting as instance admin, delegated admin and ordinary user; check effect, refusal and audit entry.

**Acceptance Scenarios**:

1. **Given** an instance or delegated admin, **When** they change a data-room default, **Then** it applies and the change is written to the audit log.
2. **Given** a delegated admin who is not an instance admin, **When** they try to change the approved internal webhook hosts, **Then** it is refused.

### Edge Cases

- **Folder access changes after creation**: if the room creator loses access or leaves, the room keeps working and the folder owner can still end it. If the folder is deleted or its owner's files are removed, visitors get *Room closed* and admins are told.
- **Sharing policy tightened later**: if the instance disables public links, open rooms stop serving visitors until it is allowed again.
- **Moves**: a file moved to another folder follows that folder's grants; a folder moved within the room keeps its own grants; anything moved out of the room is immediately unavailable. If a move nests one room in another, the inner room's folder is hidden from the outer room's visitors and both rooms' admins are told.
- **Foreign content inside the folder** (received shares or external storage mounted in it): not shown in the room unless the room creator may share it onward.
- **New files** in a granted folder are visible to that group at once; the deal team is told so when setting grants.
- **One address in two bidder groups** (an adviser working for two bidders): after proving their address, the person chooses the group; each session acts for one group only.
- **Last lead**: a lead cannot remove or demote the group's last lead; the deal team can.
- **Room owner's account disabled or deleted**: ownership passes to the longest-standing other room admin, otherwise to the folder owner.
- **NDA changed while visitors are reading**: their next request requires accepting the new version.
- **Document replaced while being read**: later pages come from the new version, and old pages are not served as new.
- **Password-protected, corrupt, empty or extremely large documents**: a message is shown, and other visitors' reading is not affected.
- **Two leads invite at the same moment** with one place left: only one invitation succeeds.
- **Names beginning with formula characters** in files, groups or addresses: exported as plain text, not run by a spreadsheet.
- **No NDA uploaded**: the room cannot be opened.
- **Mail cannot be sent**: the deal team sees failed invitations. A failed code email does not change what the sign-in page shows.

## Requirements *(mandatory)*

### Functional Requirements

#### Rooms

- **FR-001**: Users MUST be able to turn a folder they can open in Files (own, received or team folder) into a data room without copying files, provided that they are allowed to create rooms and hold permission to share that folder onward.
- **FR-002**: Creation MUST respect, for the person creating the room, the instance's rules for public links (whether enabled, excluded groups, maximum lifetime) and any download restriction on the folder as they received it. A room MUST NOT give outsiders more than its creator could have shared.
- **FR-003**: The folder owner MUST be notified of a room on their folder, and MUST be able to see its name, state and creator and to end visitor access permanently, without gaining access to bidder or activity data.
- **FR-004**: A folder MUST belong to at most one room; a room MUST NOT be created inside or around another room.
- **FR-005**: A room MUST be *Draft*, *Open* or *Closed*. It opens manually or at a set time and closes manually or at the bid deadline. Opening requires an NDA. Visitors can access content only while the room is *Open*.
- **FR-006**: The room MUST keep working when the person who created it leaves the deal team or the organisation.
- **FR-007**: Room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, change roles and remove them. Only the room owner may hand over ownership, and only to another room admin; the owner cannot be removed or demoted by others.
- **FR-008**: A deal-team role MUST allow reading all room documents in the room, within the limits of FR-002. It MUST NOT change the person's rights on the folder in Files; adding, moving, renaming or deleting files requires those rights separately.
- **FR-009**: Deleting a room MUST leave the folder and files untouched and MUST remove the room, bidder groups, grants, participants, NDA records, activity, webhook configuration, prepared pages and all visitor access. The admin MUST be warned and offered the activity export first.

#### Access rules that apply everywhere

- **FR-010**: Every visitor request for content or information, through any route, MUST be checked on the server against: a valid session for this room, current participation, room state and deadline, acceptance of the current NDA, and the group's current grant. Checks MUST happen before anything is delivered.
- **FR-011**: The room MUST NOT be reachable as an ordinary public link. Neither the room link alone nor a signed-in visitor session may give access through the ordinary public page, file previews, public file access or archive downloads to anything the room itself would not deliver.
- **FR-012**: Visitors MUST NOT be able to learn, from any content, message, identifier, count, number, error or email, that other bidder groups exist, how many there are, who is in them or what they did. Identifiers given to visitors MUST NOT be sequential or guessable.
- **FR-013**: Requests by a visitor for something outside their group's grants or their own group MUST be answered exactly like requests for something that does not exist.
- **FR-014**: Visitors MUST NOT see internal file information such as owners, shares, comments, tags or earlier versions, nor the names of deal-team members.
- **FR-015**: Every deal-team action MUST be checked on the server against the person's role in that specific room, following this table.

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|--------|------------|-------------|-------------|-------------|---------------|
| Room settings, open, close, delete | Yes | No | No | No | No |
| Bidder groups, grants, preview as group | Yes | No | No | No | No |
| Edit index order | Yes | Yes | No | No | No |
| Organise documents (with own file rights, FR-008) | Yes | Yes | No | No | No |
| Invite, change role, remove participants | Yes, all groups | No | No | Own group only | No |
| See and export activity | Yes | Yes | Yes | No | No |
| Webhook | Yes | No | No | No | No |
| Read documents | All | All | All | Granted | Granted |
| Download documents | All, within FR-002 | All, within FR-002 | All, within FR-002 | Download grant | Download grant |
| Download index | Full | Full | Full | Granted part | Granted part |

#### Bidder groups and grants

- **FR-016**: Room admins MUST be able to create, rename and delete bidder groups, up to the instance limit (default 50). A group name is shown only to the deal team and that group.
- **FR-017**: Room admins MUST be able to set grants per folder and group at level View or Download. A grant covers subfolders unless a subfolder has its own grant. The default is no access.
- **FR-018**: Tree, document list, search and index MUST contain only granted folders and documents for a visitor. For a granted folder inside a folder that is not granted, names of the ungranted parents MUST NOT be shown.
- **FR-019**: Room admins MUST be able to preview the room as a chosen bidder group. The preview is read-only, applies the same rules as for a real visitor, and is not recorded as visitor activity.
- **FR-020**: Changes to grants, participants, roles, groups, NDA version and room state MUST take effect on the visitor's next request.

#### Visitors, sign-in and NDA

- **FR-021**: Visitors MUST sign in with their email address and a 6-digit code sent to it. A code is valid for 10 minutes, for one room and one use; a new code replaces the previous one. Codes MUST NOT be stored or logged in readable form.
- **FR-022**: After 5 wrong codes for an address in a room, sign-in for that address MUST pause for 15 minutes; requesting a new code does not reset the count. Attempts MUST also be slowed per network origin by the existing brute-force protection.
- **FR-023**: Code requests MUST be limited per address (5 per hour per room) and per network origin, so the page cannot be used to flood mailboxes.
- **FR-024**: Sign-in MUST NOT reveal whether an address is invited, by text, status, noticeable timing, pausing or limits. Only invited addresses receive email.
- **FR-025**: The page shown before sign-in MUST NOT disclose the room name, organisation-specific deal details, deadline or NDA.
- **FR-026**: After sign-in and before anything else, a visitor MUST accept the current NDA, and MUST be informed there that views and downloads are recorded by name and time. Every acceptance (time, address, NDA version) MUST be kept with the exact text accepted; a new version requires new acceptance.
- **FR-027**: A visitor session MUST last at most 12 hours, be valid for one room and one bidder group, and be renewed at sign-in so that an earlier session cannot be taken over. Visitors MUST be able to sign out.
- **FR-028**: Removing a visitor or group, or closing or deleting the room, MUST end access immediately, and unused codes with it. The deadline MUST be enforced at the stated time, not at the next clean-up run.

#### Participants and *My team*

- **FR-029**: Room admins MUST be able to invite, promote, demote and remove participants in any group, and see everyone with role, group and who invited them.
- **FR-030**: Bidder leads MUST be able to do the same only within their own group. The group MUST be determined from the lead's session, never from what the request states.
- **FR-031**: Invitations MUST look the same whoever sent them, contain the room name and a **Join room** button, and never name other groups or the inviter. The email link alone MUST NOT sign anyone in.
- **FR-032**: If an address already belongs to another group in the room, a lead's invitation MUST succeed with the ordinary message, and room admins MUST be alerted to the overlap.
- **FR-033**: A group MUST NOT exceed its participant limit (default 25), also under simultaneous invitations. A lead MUST NOT remove or demote the last lead.
- **FR-034**: Invitations by a lead MUST be rate-limited (default 50 per day per group), counting invitations to people since removed.

#### Viewer, watermarks and downloads

- **FR-035**: PDF, Office documents and images MUST open as page images prepared on the server. Other types show a file card with name, type and size, and a download button only with a Download grant.
- **FR-036**: Every page shown to a visitor MUST carry a diagonal watermark with that visitor's email address, group name and the date and time (with time zone) of this viewing.
- **FR-037**: Prepared pages may be reused between people only in a form without any personal watermark, and such unmarked pages MUST never be deliverable to a visitor. A marked page MUST never be reused for another person or a later viewing.
- **FR-038**: Room admins MUST be able to change the watermark text using `{email}`, `{group}`, `{datetime}` and `{room}`. `{email}` and `{datetime}` are mandatory; a template without them is refused.
- **FR-039**: With a Download grant, PDF and Office documents MUST download as a watermarked PDF and other types as the original. The deal team MUST be told when granting Download that other types leave the room unmarked.
- **FR-040**: If a page or download cannot be prepared or watermarked, the system MUST refuse it with a message and never fall back to an unmarked version or, for these types, the original.
- **FR-041**: Text selection and the print dialog MUST be disabled in the viewer. This is a deterrent, not an access control.
- **FR-042**: Page and download requests MUST be limited to the offered page sizes and existing pages, and preparation work MUST be limited per visitor so one visitor cannot make the room or instance unusable.

#### Index

- **FR-043**: Every folder and document MUST have an index number from its position; editors can reorder and numbers follow. Deal team and all groups that can see an item see the same number.
- **FR-044**: A folder granted to only one bidder group MUST be numbered after the other items in its parent, counted separately for each group, so that its number does not reveal similar folders for other groups. The deal team sees the group name next to such numbers.
- **FR-045**: The index (number, path, size, upload date) MUST be current after every change and downloadable as PDF or XLSX. A visitor's index, including path, totals and file properties, MUST contain only what is granted to their group.

#### Activity, exports and audit

- **FR-046**: The system MUST record sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, each with person, group, document and time. Views and downloads MUST be recorded by the server on delivery; time spent, which depends on the visitor's browser, MUST be bounded and only be accepted for the visitor's own views.
- **FR-047**: The deal team MUST be able to see activity per visitor and group and export it as CSV. Visitors MUST NOT see any activity. The same limit applies to entries in the general activity stream.
- **FR-048**: Exports MUST store user-supplied text so that spreadsheet programs do not run it as a formula.
- **FR-049**: The admin audit log MUST record: room created, deleted, opened, closed, ownership or deal-team role changed; bidder group created or deleted; grants changed; participant invited, role changed or removed (with who did it); NDA version changed; webhook changed; administration settings changed. It MUST NOT contain codes, webhook secrets or credentials in webhook addresses.

#### Webhook

- **FR-050**: Room admins MUST be able to set one webhook address and an optional secret per room. Events: `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed`, with room, time and, where applicable, group, visitor email and document index number. With a secret, each event carries an HMAC-SHA256 signature that also covers the sending time.
- **FR-051**: Webhooks MUST NOT reach local or internal network addresses unless an instance admin has approved that host and port. This MUST be checked on saving, testing and each delivery against the address actually contacted; redirects are not followed.
- **FR-052**: Public addresses MUST use `https`; `http` is accepted only for approved internal hosts.
- **FR-053**: **Send test event** MUST use sample data under the same address rules, and show room admins the HTTP status and at most 2 KB of the response as plain text. Refused or failed connections give a general message without network details. Tests are rate-limited.
- **FR-054**: Delivery MUST NOT delay visitors, and MUST be retried 3 times over 30 minutes; final failures are shown to room admins. A stored secret MUST NOT be shown again after saving.

#### Administration

- **FR-055**: The app MUST ship disabled. Instance admins, and groups delegated the *Data rooms* section, MUST be able to set: who can create rooms (default all accounts), default watermark text, default participants per group (25), maximum bidder groups per room (50) and code email sender name.
- **FR-056**: Only instance admins MUST be able to approve internal webhook hosts; the default list is empty.
- **FR-057**: The instance MUST provide product metrics without personal data: rooms created, visitors per room, time to first page (median and p95), and share of rooms using the webhook.

### Key Entities *(include if feature involves data)*

- **Room**: one folder turned into a data room; owner, name, state, opening time, deadline, watermark text, current NDA.
- **NDA version**: the exact text in force from a point in time; belongs to a room.
- **Deal-team member**: internal account with a role in one room.
- **Bidder group**: named set of participants with its own limit; invisible to other groups.
- **Grant**: level (View or Download) of one group on one folder of the room.
- **Participant**: email address in one bidder group, role (lead or member), inviter, status. The same address may appear in several groups as separate participants.
- **NDA acceptance**: participant, NDA version, time. Every acceptance is kept.
- **Sign-in code**: short-lived, single-use proof for one address and room, with failed attempts.
- **Visitor session**: time-limited access of one participant to one room.
- **Index entry**: position and number of a folder or document.
- **Room event**: what happened, who, which group, which document or page, when, how long. Remains attributable after the participant is removed.
- **Webhook**: address, secret and delivery status of a room.
- **Approved internal host**: destination on the company network allowed by the instance admin.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user turns an existing folder of any size into a Draft room in under 2 minutes, without extra storage for document copies.
- **SC-002**: The first page of a 300-page document appears in under 2 seconds in 95% of openings.
- **SC-003**: In tests with at least 10 bidder groups with different grants, trying every route available to visitors, no group obtains a document, name, count or person outside its own grants and group.
- **SC-004**: 100% of pages shown to visitors, and of PDF and Office downloads, carry the watermark of the person who requested them, also when several visitors open the same document simultaneously.
- **SC-005**: 100% of document views and downloads by visitors appear in Activity, attributed to one person and group.
- **SC-006**: No visitor obtains content without a verified address and acceptance of the current NDA, or after removal, closing or the deadline.
- **SC-007**: 90% of invited visitors reach the room home within 3 minutes of clicking **Join room** at the first attempt.
- **SC-008**: A bidder lead adds a new adviser in under 1 minute without the deal team; at least 80% of bidder members in beta rooms are invited by leads.
- **SC-009**: 95% of room events reach a working CRM endpoint within 5 minutes.
- **SC-010**: A room with 50 groups of 25 participants and 10,000 documents remains usable: room home and index changes complete in under 5 seconds.
- **SC-011**: All four design partners run at least one real deal in the beta without falling back to individual public links.

## Assumptions

### Decisions where the PRD was open or contradicted its goals

- **Right to create a room**: the PRD allows any folder a user can open, with the room acting in the folder owner's name. That would let people publish folders they were not allowed to share, and apply the owner's sharing rules instead of the creator's. The creator therefore needs permission to share onward (FR-001 to FR-003). Shared folders remain supported.
- **Visitor access through the ordinary public link**: the PRD reuses one link for the whole folder and marks visitors as authenticated for it. In the current code such access covers the whole shared folder and knows nothing of groups, NDA, watermark or activity, and a link without a password is open to anyone with the address. Reuse is acceptable only if FR-010 and FR-011 hold on every route; otherwise visitor access must go only through the room.
- **Index for everyone**: "every document in the room" applies to the deal team. Visitors get the part granted to them, because the full list would disclose hidden folders and other bidders.
- **Index numbers**: numbers stay room-wide so everyone cites the same one. Gaps may show that something is not granted, which is accepted because it says nothing about other bidders. Folders for a single group are the exception (FR-044), since *6.3* would hint at other bidders. Changing grants from one to several groups can therefore change numbers; the deal team is warned in an open room.
- **Shared prepared pages**: only pages without watermark are reused; the watermark is added for each viewing.
- **My team**: the group pre-filled by the page is a convenience, not a permission check (FR-030).
- **Webhook to the company network**: supported, but only to hosts approved by the instance admin, because by default every account can create a room and could otherwise probe the internal network. Hanseatic and Albis need this one-time approval before the beta.
- **`http` webhooks**: limited to approved internal hosts because events contain personal data.
- **Same address in two groups**: allowed, since refusing it would tell a lead that another bidder exists.
- **Ownership**: the PRD is ambiguous on whether any admin can hand it over; only the owner can.
- **Deal-team admins**: the owner and any room admin can appoint admins (PRD FR-4 taken over the narrower persona text).
- **Withholding a subfolder**: there is no "no access" level; to withhold one subfolder, grant its siblings instead of the parent.
- **Closing**: a background clean-up may lag, but access stops exactly at the deadline.
- **Activity after deletion**: removed with the room, after offering an export; the audit log follows the instance's own retention. While the room exists, activity is kept.

### Answers to the PRD's open questions

- Page counts are not shown in the index in this release.
- The bid deadline is entered in the room owner's time zone and always displayed with the zone; a later change of owner or zone does not move it.
- No reminder email 24 hours before closing in this release.
- Activity export is CSV only.

### Scope and dependencies

- Out of scope: Q&A, redaction, AI classification, automatic index ordering, federated sign-in, visitor uploads, and changes to ordinary public links.
- Verifying an email address proves control of the mailbox, not the person's legal identity. Screenshots and photographs cannot be prevented; the watermark makes them traceable.
- Outgoing email must be configured. Office documents need the instance's document converter; without it they show the file card and are not downloadable (FR-040).
- The activity app and team folders are maintained outside this repository. Rooms on team folders depend on that app being installed, and their "folder owner" is the accounts that manage the team folder.
- The PRD's design (new bundled app `datarooms`, its programming interface, data tables and reuse of existing components, PRD sections 8 to 10) is input for planning. Where it conflicts with this specification, the specification applies; in particular, its tables need room for NDA texts and versions, all acceptances, index order and non-guessable identifiers.
- The project constitution is still an unfilled template, so only the repository's contribution rules apply. They recommend a discussion ticket and splitting a feature of this size into several focused pull requests.
