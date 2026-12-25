# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: PRD "Data Rooms", draft v0.7 (3 December 2026), target release Nextcloud 36. Turn any Nextcloud folder into a data room: external bidder groups with folder-by-folder grants, email-code sign-in and NDA, watermarked viewer, numbered room index, self-managed bidder teams, activity tracking and an activity webhook to the deal CRM.

## Terms

- **Deal team**: internal accounts working on the room, as *room admin*, *room editor* or *room viewer*. The *room owner* is the account that opened the room and is always a room admin.
- **Folder owner**: whoever controls the underlying folder in Files. Often not the room owner.
- **Visitor**: an external person without an account, invited by email into a bidder group as *bidder lead* or *bidder member*.
- **Grant**: what a bidder group may do with a folder: *View* or *Download*.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing folder (Priority: P1)

Marc opens the *Project Falcon* folder, which the M&A team shares with him, and picks **Turn into data room**. He names the room, sets the bid deadline, adds the NDA and adds colleagues to the deal team. No documents are copied.

**Why this priority**: Nothing else exists without a room, and 9 of 11 researched deals start from a shared folder.

**Independent Test**: Turn an own folder, a received shared folder and a team folder into rooms; confirm each is in Draft, that its documents are unchanged and that no external person can reach it.

**Acceptance Scenarios**:

1. **Given** Marc may open and re-share a folder shared with him, **When** he turns it into a room, **Then** a Draft room exists with Marc as room owner, and the folder owner is notified.
2. **Given** a folder was shared with Marc without permission to re-share, **When** he tries to turn it into a room, **Then** the action is refused with an explanation and no room or external access is created.
3. **Given** a folder was shared with Marc with downloads disabled, **When** he opens a room on it, **Then** no bidder group can be given a Download grant.
4. **Given** a folder is a room, or lies inside or contains one, **When** anyone tries to turn it into a room, **Then** the action is refused.
5. **Given** an account outside the groups allowed to create data rooms, **When** it tries to create one by any route, **Then** the attempt is refused.
6. **Given** a room, **When** a room admin deletes it, **Then** all visitor access ends and the folder and files are unchanged.

---

### User Story 2 - Decide what each bidder group sees (Priority: P1)

Sophie creates three bidder groups and grants folders to each as View or Download. She previews the room as each group before opening it.

**Why this priority**: Separation between bidders is the first thing every seller asks for. A single leak can damage the deal.

**Independent Test**: With two groups holding different grants, try to reach every folder and document as a visitor of each group, through every route by which the room's content can be requested, and compare with the grants.

**Acceptance Scenarios**:

1. **Given** Northwind has no grant on a folder, **When** a Northwind visitor browses, searches, opens a guessed address or uses any other access route of the server, **Then** the folder and its documents are indistinguishable from ones that do not exist.
2. **Given** a Download grant on a folder and a View grant on one of its subfolders, **When** a visitor opens a document in the subfolder, **Then** they can read it in the room viewer but cannot obtain the file by any route.
3. **Given** a bidder-specific folder with a subfolder for each group, **When** a visitor views the tree, index or search results, **Then** neither names, numbers nor counts reveal the other subfolders or how many groups exist.
4. **Given** a room admin previews the room as Ostara, **Then** they see the tree, index, search results and allowed actions of an Ostara visitor, and nothing is recorded as Ostara activity.
5. **Given** a grant is lowered or withdrawn while a visitor is signed in, **When** the visitor makes their next request, **Then** the new grant applies.

---

### User Story 3 - Sign in by email code and accept the NDA (Priority: P1)

Jana clicks **Join room**, enters her email address, types the 6-digit code she receives and accepts the NDA. She lands on the room home.

**Why this priority**: Every view must be attributable to one person who is bound by the NDA.

**Independent Test**: Invite one address, sign in with it, and confirm that nothing in the room can be reached before both the code and the NDA are complete.

**Acceptance Scenarios**:

1. **Given** Jana is invited, **When** she enters a valid code and accepts the NDA, **Then** she sees the room home with only her group's folders, index and the bid deadline.
2. **Given** someone has only the room's address, **When** they use it on any page or access route of the server, **Then** they get the sign-in page or a refusal, never room content.
3. **Given** Jana has entered a valid code but not accepted the NDA, **When** she requests any room content directly, **Then** it is refused.
4. **Given** an address that is not invited, **When** a code is requested, **Then** the response is the same as for an invited address and no email is sent.
5. **Given** 5 wrong codes for an address, **When** another code is tried or requested within 15 minutes, **Then** sign-in stays paused, and the behaviour is the same whether or not the address is invited.
6. **Given** a new NDA version is published, **When** a signed-in visitor makes their next request for content, **Then** they must accept the new version first.
7. **Given** Jana is removed, her group is deleted or the room closes, **When** her still-open browser makes any further request, **Then** it is refused.

---

### User Story 4 - Read and download traceable documents (Priority: P1)

Jana reads the audited accounts in the room viewer. Every page carries her own email address, her group and the time. Where she has a Download grant, the downloaded PDF carries the same watermark.

**Why this priority**: Reading documents is the purpose of the room; traceability is what distinguishes it from public links.

**Independent Test**: Have two visitors from different groups open the same document in turn and confirm that each sees only their own identity on every page, including pages prepared in advance.

**Acceptance Scenarios**:

1. **Given** another group's visitor has already opened a document, **When** Jana opens it, **Then** every page shows Jana's address, her group and her time of viewing, and no trace of anyone else.
2. **Given** a 300-page document, **When** a visitor opens it, **Then** the first page appears within the target of SC-005.
3. **Given** a Download grant, **When** a visitor downloads a PDF or Office document, **Then** they receive a PDF with their watermark on each page.
4. **Given** a watermarked version cannot be produced, **When** a visitor opens or downloads that document, **Then** they see an error and never receive an unwatermarked page or the original.
5. **Given** a View grant and an unsupported file type, **When** the visitor opens it, **Then** they see the file card without a download option.

---

### User Story 5 - Bidder leads manage their own team (Priority: P2)

Jana opens *My team*, invites two colleagues and a tax adviser, and makes one of them a second lead.

**Why this priority**: Without this every adviser change becomes work for the deal team, but a room can run without it.

**Independent Test**: As a lead, invite, promote, demote and remove people in the own group; then attempt the same against another group.

**Acceptance Scenarios**:

1. **Given** Jana leads Northwind, **When** she invites an address, **Then** that person joins Northwind and receives the same invitation as one sent by the deal team.
2. **Given** Jana names another group or another group's participant in a request, **When** she tries to list, invite, change or remove, **Then** the request is refused exactly as for a group or participant that does not exist, and nothing changes.
3. **Given** a bidder member, **When** they try to list or manage the team by any route, **Then** it is refused.
4. **Given** a group is at its participant limit, **When** a lead invites another person, **Then** the invitation is refused with the limit explained.
5. **Given** an invited address already belongs to another group in the room, **When** Jana invites it, **Then** nothing she sees tells her so, and the deal team is alerted.
6. **Given** a group has one lead, **When** that lead tries to step down or leave, **Then** they are asked to name another lead first.

---

### User Story 6 - Follow activity and close the room (Priority: P2)

Sophie sees who signed in, accepted the NDA, and read or downloaded which documents, per group and visitor. At the deadline the room closes by itself.

**Why this priority**: The deal team needs to gauge interest and prove access, once visitors are reading.

**Independent Test**: Perform known visitor actions, compare them with Activity and its CSV export, then let a deadline pass and confirm that access ends.

**Acceptance Scenarios**:

1. **Given** visitors have read documents, **When** any deal-team member opens Activity, **Then** sign-ins, NDA acceptances, pages viewed with time spent, and downloads are listed per visitor and group.
2. **Given** a deadline of 18:00, **When** a visitor makes a request at or after 18:00, **Then** they see *Room closed*, even if closing tasks have not yet run.
3. **Given** a closed room, **When** a room admin reopens it with a new deadline or none, **Then** participants and grants are intact and visitors must sign in again.
4. **Given** any visitor, **When** they request activity by any route, **Then** it is refused.
5. **Given** a visitor-supplied value that looks like a spreadsheet formula, **When** an export is opened, **Then** it is shown as plain text.

---

### User Story 7 - Cite documents by index number (Priority: P2)

Jana cites *4.2.7* to her lawyer. Everyone in the room can download the index as PDF or XLSX, covering what they may see.

**Why this priority**: Index numbers are standard practice in deals, but reading is possible without them.

**Independent Test**: Download the index as visitors of two groups and as the deal team; compare entries with the grants.

**Acceptance Scenarios**:

1. **Given** Jana's group is granted only some folders, **When** she views or downloads the index, **Then** it lists only documents granted to her group.
2. **Given** the deal team downloads the index, **Then** it lists every document in the room.
3. **Given** an editor reorders a folder, **When** anyone next opens the index, **Then** numbers follow the new order.
4. **Given** a citation from a Northwind visitor, **When** the deal team looks it up for Northwind, **Then** it leads to the document Northwind sees under that number.

---

### User Story 8 - Send room activity to the deal CRM (Priority: P3)

A room admin enters the address of the on-premises DealCloud, sends a test event, corrects the field mapping and then receives room events there.

**Why this priority**: A key request of one design partner, and the room is fully usable without it.

**Independent Test**: Configure an endpoint, send a test event and trigger each event type; separately try internal addresses the instance admin has not approved.

**Acceptance Scenarios**:

1. **Given** the instance admin approved the internal CRM host, **When** a room admin saves it and sends a test event, **Then** the event arrives and the admin sees the status and response.
2. **Given** an internal address that is not approved, **When** a room admin saves it, tests it, or uses an external address that leads or redirects to it, **Then** no request reaches it and the message reveals nothing about what is there.
3. **Given** a shared secret is set, **When** an event is sent, **Then** the receiver can verify its origin, integrity and freshness, and the secret is never displayed again.
4. **Given** the endpoint is down, **When** an event occurs, **Then** delivery is retried up to 3 times over 30 minutes without affecting visitors.

---

### User Story 9 - Administer data rooms on the instance (Priority: P3)

The instance admin enables the feature, decides who can create rooms, sets defaults and limits, and approves internal webhook destinations.

**Why this priority**: Defaults make the feature usable without this, but regulated customers need the controls.

**Independent Test**: Change each setting as instance admin, as delegated admin and as an ordinary account; check its effect and the audit log.

**Acceptance Scenarios**:

1. **Given** room creation is limited to certain groups, **When** another account opens the folder menu, **Then** the action is absent and direct requests are refused.
2. **Given** a delegated data-rooms admin, **When** they open the section, **Then** they can change defaults and limits but not the approved internal webhook destinations.
3. **Given** any setting is changed, **Then** the admin audit log records who changed what.

### Edge Cases

- **Folder moved, deleted or no longer available**: visitors see a neutral *unavailable* page; the deal team sees the reason. If the folder returns, the room resumes with its grants.
- **Folder moved into another room, or a room folder moved into one**: a room must not gain another room's content; the affected inner room is suspended until the overlap is resolved.
- **Document moved between folders**: the grants of its new location apply at once.
- **New subfolder**: it inherits the grant of its parent.
- **Granted folder below an ungranted parent**: the parent is shown only as a path element, without its other content or their number.
- **Room owner leaves**: the room keeps working; ownership passes to the longest-standing room admin or, if there is none, to the folder owner.
- **Folder owner withdraws the room owner's access or re-share permission**: the room stays, so that a deal is not interrupted unnoticed; the folder owner is told and can close the room.
- **Last room admin**: cannot be removed or demoted.
- **Same person in two bidder groups**: after sign-in they choose which group they act for; the session, watermark and activity belong to that group only.
- **Code requested again**: only the newest code works, and requesting it does not reset the count of wrong attempts.
- **A competitor deliberately triggers a sign-in pause**: the pause ends after 15 minutes, existing sessions continue and the deal team can see it in Activity.
- **File replaced while being read**: later pages come from the new version; pages of the two versions are never presented as one version.
- **Encrypted, damaged or extremely large documents**: an error on the file card, without affecting other readers.
- **Document conversion not installed**: Office documents show the file card; originals are not offered instead of a watermarked PDF.
- **Room, group or file names containing markup**: shown as plain text in pages, emails, watermarks and exports.
- **Limit lowered below current use**: nobody is removed; new additions are refused.
- **Visitor also has an account on the instance**: the two identities stay separate; neither adds rights to the other.

## Requirements *(mandatory)*

### Functional Requirements

#### Rooms

- **FR-001**: Users MUST be able to turn any folder they can open in Files into a room, including own folders, received shared folders and team folders, provided they are allowed to share that folder with external people.
- **FR-002**: A room MUST NOT give anyone more than its creator was entitled to pass on. Without re-share permission the room MUST be refused; where downloads are disabled for the creator, Download grants MUST be unavailable; content the creator cannot open MUST be excluded from the room.
- **FR-003**: The instance's sharing rules MUST apply to rooms: where external link sharing is disabled for an account it cannot create rooms, and a mandatory maximum link lifetime caps the deadline.
- **FR-004**: The folder owner MUST be notified when someone else opens a room on their folder, MUST be able to see that the room exists, and MUST be able to close or delete it.
- **FR-005**: Room creation MUST be limited to accounts in the groups chosen by the instance admin (default: all accounts), whatever route is used.
- **FR-006**: A folder MUST belong to at most one room, and rooms MUST NOT be nested in either direction.
- **FR-007**: A room MUST be *Draft* (deal team only), *Open* or *Closed*. It opens manually or at a set date, and closes manually or at the optional bid deadline. Opening MUST require an NDA.
- **FR-008**: Room admins MUST be able to reopen a closed room by setting a future deadline or removing it.
- **FR-009**: Room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, change these roles and remove accounts. The room owner MUST be able to hand over ownership to another room admin. A room MUST always have at least one admin.
- **FR-010**: Deal-team membership MUST give read access to the room's documents within the limits of FR-002. It MUST NOT give rights to change the underlying folder; editors change files only as far as their own Files permissions allow.
- **FR-011**: The room MUST keep working when the room owner leaves the deal team or their account is removed. Disabled or deleted accounts MUST lose their room access immediately.
- **FR-012**: Deleting a room MUST remove the room, bidder groups, grants, participants, sessions, activity, pending webhook deliveries, webhook secret and prepared pages, and MUST leave the folder and files untouched. The deletion dialog MUST offer the activity export first.

#### Bidder groups, grants and separation

- **FR-013**: Room admins MUST be able to create, rename and delete bidder groups, up to the instance maximum (default 50). A group's name MUST be shown only to the deal team and that group.
- **FR-014**: Room admins MUST be able to set, per folder and group, *View* or *Download*, or remove the grant. A grant covers subfolders unless a subfolder has its own, including an explicit *No access*.
- **FR-015**: Grants MUST be enforced on the server for every request and every route by which room content can be reached, including the room home, viewer, search, index, thumbnails and previews, downloads, archives, file-access protocols and the server's ordinary public-link pages. Hiding items in the interface is not sufficient.
- **FR-016**: Knowing or guessing a room address, folder, document, page, group or participant identifier MUST NOT give access. Requests for ungranted and for non-existent items MUST produce the same response.
- **FR-017**: With only a View grant, a visitor MUST NOT be able to obtain the original file, a downloadable version or an unwatermarked rendering.
- **FR-018**: Nothing sent to a visitor MUST reveal the existence, number, names, members or activity of other bidder groups. This includes identifiers, counts, numbering gaps, error messages, search results, emails and file details. The only exception is a numbering gap a room admin has accepted under FR-048.
- **FR-019**: Changes to grants, participants, groups, NDA or room state MUST take effect on a visitor's next request.
- **FR-020**: Room admins MUST be able to preview the room as any bidder group, before and after opening. The preview MUST apply the same rules as for visitors, carry the admin's own identity in watermarks and not be recorded as visitor activity.
- **FR-021**: The room's underlying sharing mechanism MUST NOT be usable as an ordinary public link, nor be changed through the ordinary sharing interface in a way that weakens the room's rules.

#### Visitors, sign-in and NDA

- **FR-022**: Visitors MUST sign in with their invited email address and a 6-digit code sent to it. A code MUST be valid for 10 minutes, for one use, for one room and only in the browser session that requested it. A new code replaces the previous one.
- **FR-023**: After 5 wrong codes for an address in a room, sign-in for that address MUST pause for 15 minutes, across all browsers and origins. Code requests and attempts MUST also be subject to the server's brute-force protection, and the number of code emails to one address MUST be limited.
- **FR-024**: Only invited addresses MUST receive a code. Content, status and noticeable timing of responses, including pauses, MUST NOT reveal whether an address is invited.
- **FR-025**: No room content, including the folder tree and index, MUST be available before the visitor accepts the current NDA version. The time, address and NDA version of each acceptance MUST be kept, including earlier acceptances.
- **FR-026**: Publishing a new NDA version MUST require acceptance by every visitor, including those signed in, before further access.
- **FR-027**: A visitor session MUST end 12 hours after sign-in regardless of use. A session MUST be valid for one room and one bidder group only, and visitors MUST be able to sign out.
- **FR-028**: Removing a visitor, deleting their group, closing or deleting the room MUST end access on every route at once. At the deadline access MUST end regardless of when background tasks run.
- **FR-029**: Actions by visitors and deal-team members that change data MUST be protected against being triggered by other websites.

#### Bidder teams

- **FR-030**: Bidder leads MUST be able to list, invite and remove participants and switch them between lead and member, only within their own bidder group. The server MUST determine the group from the lead's session and MUST NOT trust a group named in the request.
- **FR-031**: Bidder members MUST NOT be able to list or manage participants. Lead rights MUST end as soon as the person is demoted or removed.
- **FR-032**: Invitations from leads and the deal team MUST look the same, contain the room name and a **Join room** button, and not name other participants or groups. Joining MUST always require the email code.
- **FR-033**: Room admins MUST be able to invite, change and remove participants of all groups and see who invited each. Leads MUST see only whether an invitation came from a named member of their own group or from "the deal team".
- **FR-034**: A bidder group MUST be limited to the instance's participant maximum (default 25), counting leads and pending invitations. The limit MUST hold under simultaneous invitations. Room admins may set a lower limit per group; leads cannot change it.
- **FR-035**: Once a group has a lead, leads MUST NOT be able to leave it without one. Room admins may remove any participant.
- **FR-036**: An address may belong to more than one group in a room. The inviting lead MUST NOT learn of it; the deal team MUST be alerted.
- **FR-037**: The rate of invitation emails a group can trigger MUST be limited, also when people are repeatedly invited and removed.

#### Viewer, watermarks and downloads

- **FR-038**: PDF, Office documents and images MUST open in the room viewer as page images prepared on the server. Other types MUST show a file card and, with a Download grant, a download button.
- **FR-039**: Every page delivered to a visitor MUST carry a diagonal watermark with that visitor's email address, bidder group name and the date and time of viewing. Pages shown to the deal team MUST carry the account's own identity.
- **FR-040**: Work reused between readers to meet the speed target MUST NOT contain any person's watermark. Watermarked pages MUST NOT be served to another person, including by intermediate caches, and unwatermarked prepared pages MUST NOT be reachable by visitors.
- **FR-041**: Room admins MUST be able to change the watermark template using `{email}`, `{group}`, `{datetime}` and `{room}`. A template without `{email}` MUST be rejected, for rooms and for the instance default, so that every page stays attributable.
- **FR-042**: With a Download grant, PDF and Office documents MUST download as a PDF watermarked on each page. Other types, including images, download as the original; the grant dialog MUST tell room admins that these carry no watermark.
- **FR-043**: If watermarking or conversion fails, the system MUST show an error and MUST NOT deliver an unwatermarked page or the original of a PDF or Office document.
- **FR-044**: Text selection and the browser's print dialog MUST be disabled in the room viewer. This is a deterrent and MUST NOT be presented as preventing copies or screenshots.
- **FR-045**: Page sizes MUST be limited to those the viewer offers, and preparation of pages MUST be limited per visitor so that one visitor cannot degrade the room or server for others.

#### Room index

- **FR-046**: Every folder and document MUST have an index number from its position in the room. Editors and room admins MUST be able to reorder items, and numbers MUST follow.
- **FR-047**: Everyone in the room MUST be able to view the index and download it as PDF or XLSX, with number, path, size and upload date. For visitors, all forms MUST contain only documents granted to their group; for the deal team, all documents.
- **FR-048**: Numbers are the same for the whole room, except below folders marked *bidder-specific*, where each group sees its items numbered as if no other group's items existed. When subfolders of one folder are granted to different groups, the system MUST ask the room admin to mark the folder as bidder-specific or confirm that visible gaps are acceptable before saving.
- **FR-049**: The deal team MUST be able to find a document by the number a given group sees. Activity and webhook events MUST carry the number seen by the visitor concerned.
- **FR-050**: The index MUST reflect the room's current content, order and grants whenever it is opened or downloaded.

#### Activity and audit

- **FR-051**: The system MUST record sign-ins, NDA acceptances, documents and pages viewed with time spent, downloads, sign-in pauses and room closing. Each visitor event MUST be attributable to one person and group. Views and downloads MUST be recorded by the server when content is delivered; reported reading time is indicative and MUST be limited to plausible values.
- **FR-052**: All deal-team roles MUST be able to see activity per visitor and per group and export it as CSV. Visitors MUST NOT see activity anywhere, including in the server's general activity features.
- **FR-053**: CSV and XLSX exports MUST present names, addresses and paths as plain text that spreadsheet programs do not execute.
- **FR-054**: The admin audit log MUST record: room created, deleted, opened, closed, reopened; ownership and deal-team changes; NDA and watermark changes; bidder groups created and deleted; grants changed; participants invited, changed and removed, with the person responsible; webhook changes; and changes to administration settings. Codes, secrets and full webhook addresses MUST NOT be logged; the webhook host is sufficient.

#### Activity webhook

- **FR-055**: Room admins MUST be able to set, change and remove one webhook per room, with an optional shared secret. The secret MUST NOT be shown again or returned after saving, and MUST be stored protected.
- **FR-056**: The webhook MUST send visitor sign-in, NDA acceptance, document viewed, document downloaded and room closed events, each with room and time and, where applicable, bidder group, visitor email and document index number.
- **FR-057**: Webhooks to hosts on the company network MUST be possible only for destinations (host and port) that a full instance admin has approved; the list is empty by default. All other internal, local and server-metadata addresses MUST be refused for saving, test events and deliveries alike, including when reached through name resolution or redirects. This rule MUST NOT change what other features of the server may contact.
- **FR-058**: Webhook addresses MUST use `http` or `https`. The interface MUST warn that `http` sends visitor data unencrypted.
- **FR-059**: With a secret set, each event MUST carry an HMAC-SHA256 signature covering its content and sending time, and a unique event identifier, so that receivers can detect forged and repeated events.
- **FR-060**: **Send test event** MUST send sample data only, never real visitor data, and show the room admin the HTTP status and a length-limited plain-text response. Refused destinations and connection failures MUST give only a general reason. Test events MUST be rate limited.
- **FR-061**: Failed deliveries MUST be retried up to 3 times over 30 minutes, MUST NOT delay visitors, and MUST be visible to room admins on the *Integrations* tab.

#### Administration

- **FR-062**: The feature MUST be disabled until an instance admin enables it. Disabling it MUST end all visitor access, including through the underlying sharing mechanism.
- **FR-063**: Instance admins and delegated data-rooms admins MUST be able to set who can create rooms, the default watermark template, the participant and bidder group maximums, and the sender name of code emails. Approved internal webhook destinations MUST be editable by full instance admins only.
- **FR-064**: Being an instance or delegated admin MUST NOT by itself give access to a room's documents or activity through the data rooms feature.
- **FR-065**: The system MUST report rooms created, visitors per room, time to first page and share of rooms with a webhook, without names or addresses.

#### Permissions

All permissions MUST be checked on the server before the action is carried out.

| Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
|---|---|---|---|---|---|
| Room settings, open, close, delete | Yes | No | No | No | No |
| Deal team | Yes | No | No | No | No |
| Hand over ownership | Room owner only | No | No | No | No |
| Bidder groups, grants, preview as group | Yes | No | No | No | No |
| Reorder the index | Yes | Yes | No | No | No |
| Manage participants | All groups | No | No | Own group only | No |
| See and export activity | Yes | Yes | Yes | No | No |
| Webhook | Yes | No | No | No | No |
| Read documents | All | All | All | Granted to own group | Granted to own group |
| Download documents | Within FR-002 | Within FR-002 | Within FR-002 | Download grant | Download grant |
| Download the index | Complete | Complete | Complete | Own group's view | Own group's view |

The folder owner, if not on the deal team, can only see that the room exists, close it and delete it (FR-004).

### Key Entities

- **Room**: a data room on exactly one folder; has a name, owner, state, opening date, deadline, NDA, watermark template and optional webhook.
- **Deal-team member**: an internal account with a role in one room.
- **Bidder group**: a named, mutually invisible party in one room, with a participant limit.
- **Grant**: the access level of one bidder group on one folder.
- **Participant**: an email address in one bidder group, with role, inviter and invitation state.
- **NDA version / NDA acceptance**: the text in force from a point in time, and who accepted which version when.
- **Visitor session**: a time-limited sign-in of one participant for one room and group.
- **Sign-in code**: a short-lived, single-use proof of control over an email address.
- **Index entry**: position and number of a folder or document, including how a bidder-specific folder is numbered per group.
- **Room event**: a recorded action with person, group, document, page, time and duration; the source for Activity and the webhook.
- **Approved webhook destination**: an internal host and port that a full instance admin allows webhooks to contact.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can turn an existing folder into a Draft room in under 2 minutes, without copying files.
- **SC-002**: In tests covering every access route and all pairs of 10 bidder groups with different grants, visitors obtain zero documents, names or counts outside their own grants.
- **SC-003**: In the same tests, visitors find no indication of the existence or number of other groups, unless a room admin has knowingly accepted numbering gaps.
- **SC-004**: 100% of delivered pages show the identity of the person who requested them, with 40 people reading the same document at the same time; 100% of views and downloads can be traced to one person.
- **SC-005**: The first page of a 300-page document appears in under 2 seconds in 95% of openings.
- **SC-006**: After a removal, grant change, room closing or deadline, 100% of subsequent requests are treated according to the new state.
- **SC-007**: 90% of invited visitors reach the room home within 3 minutes of starting sign-in, without help.
- **SC-008**: Bidder leads carry out at least 80% of team changes in design-partner rooms without involving the deal team.
- **SC-009**: 99% of events reach an available CRM endpoint within 5 minutes; no webhook request ever reaches an unapproved internal address.
- **SC-010**: A room with 50 bidder groups of 25 participants each and 10,000 documents meets SC-002, SC-004 and SC-005.
- **SC-011**: Support requests about watermarks, download tracking and separate links per bidder fall by 50% within 12 months of release, from 141 in 2026.

## Assumptions

### Decisions that depart from or refine the PRD

These need confirmation by product and engineering. Until then this specification applies.

- **Rooms are not plain link shares (PRD 8.2).** In this repository a link without a password is open to anyone who has its address, and a session authenticated for a link covers the complete shared folder, including previews and file-access protocols. Used as the PRD describes, invitation links alone would expose the room and any visitor could bypass grants. Whether a link share is still used internally is left to planning; FR-015 to FR-017, FR-021 and FR-028 must hold.
- **Folder owner's rights (PRD 8.2).** Creating external access in the folder owner's name would bypass the restrictions placed on the person opening the room. The room may outlive that person's involvement, but only if they were entitled to share when creating it, and the folder owner is informed and in control (FR-001 to FR-004).
- **Prepared pages (PRD 8.3).** The PRD could be read as caching watermarked pages for reuse. Only unwatermarked pages may be reused; the watermark is applied per person and request (FR-040).
- **Room index (PRD FR-22).** The PRD offers the list of "every document in the room" to everyone, which contradicts its goals G2 and G3. Visitors get their own group's index (FR-047).
- **Index numbering.** Room-wide numbers are kept because the PRD's example cites *4.2.7* from a partly granted folder. Gaps can therefore show a visitor that something ungranted exists. That is accepted for ordinary folders, but not where it would disclose the number of bidders (FR-048).
- **Participants (PRD 9.1).** The PRD fills in the lead's group in the page; the server must enforce it (FR-030). Sequential identifiers visible to visitors would also disclose how many groups exist (FR-018).
- **Webhook to internal hosts (PRD 8.4).** By default every account can create a room, so unrestricted internal webhooks that display responses would let any account probe the company network. Internal hosts need one-time approval by an instance admin (FR-057).
- **Watermark template (PRD FR-18).** `{email}` is mandatory, otherwise pages could become untraceable. "The deal team" is taken to mean room admins, in line with the PRD's permission table.
- **Closing (PRD 8.5).** The five-minute task may do the clean-up, but access ends exactly at the deadline (FR-028).

### Answers to the PRD's open questions

- The index does not show page counts in this release.
- Deadlines use the room owner's time zone at the time of setting, are shown with the time zone, and do not shift if ownership changes.
- No reminder email is sent before closing.
- Activity is exported as CSV only.

### Other assumptions

- Documents in a team folder have no individual owner; people with management rights over that folder take the folder owner's role.
- Folders whose content the server cannot read, such as end-to-end encrypted folders, cannot become rooms. Content mounted into a folder from another source is not part of the room.
- The NDA is supplied as plain text or PDF and is itself readable by a visitor after entering a valid code.
- Activity is kept for the life of the room and removed with it. The admin audit log follows the instance's own retention. Customers are responsible for the legal basis for processing visitor data.
- Codes, invitations and notifications depend on working email on the instance; Office documents depend on the server's existing document conversion.
- Watermarks deter and trace leaks; they cannot prevent screenshots or photographs, nor recall files already downloaded.
- Email addresses are compared without regard to letter case.

### Out of scope

- Questions and answers between bidders and the deal team, redaction, AI classification and automatic index ordering.
- Federated sign-in and any visitor sign-in other than by email code.
- Uploads or changes by visitors.
- Changes to the behaviour of existing public links.
