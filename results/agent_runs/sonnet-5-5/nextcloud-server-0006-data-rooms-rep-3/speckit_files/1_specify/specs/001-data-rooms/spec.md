# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Data Rooms PRD (draft v0.7): turn any Nextcloud folder into a virtual data room for outside bidders, with per-bidder-group folder grants, email-code sign-in and NDA acceptance, a per-person watermarked viewer, a numbered room index, bidder self-service teams, per-visitor activity tracking and an activity webhook to a deal CRM."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing folder and set up bidders (Priority: P1)

A deal-team member opens a folder they can already see in Files (their own, shared with them, or a team folder) and turns it into a data room, without copying any file. They name the room, set the bid deadline and NDA text, add colleagues to the deal team, create bidder groups, grant folders to each group at View or Download level, preview the room as each group would see it, and invite one lead per group by email.

**Why this priority**: Nothing else exists without a room, its bidder groups and grants. This is the seller's first and most important task, and the grant model is what replaces "one public link per bidder per folder".

**Independent Test**: Create a room from a shared folder, create three bidder groups, grant different folders to each, use "Preview as bidder group" for each, and confirm each preview shows exactly the granted folders.

**Acceptance Scenarios**:

1. **Given** a user who can open a folder that was shared with them and who is allowed to share it, **When** they choose "Turn into data room" and supply a name, deadline and NDA text, **Then** a room in Draft state exists for that folder, the user is room owner and first room admin, and no files were copied.
2. **Given** a user who can open a folder but has no permission to share it, **When** they try to turn it into a data room, **Then** the action is refused with an explanation and no room exists.
3. **Given** a folder that is already a room, or that lies inside or contains another room, **When** a user tries to turn it into a room, **Then** it is refused.
4. **Given** a Draft room with bidder groups Northwind, Ostara and Helix, **When** a room admin grants "2 Financials" to all three at Download and "4 Commercial" to Northwind and Ostara at View, **Then** previewing as Helix shows "2 Financials" but not "4 Commercial", and previewing as Northwind shows both.
5. **Given** a grant on a folder, **When** a subfolder has no grant of its own, **Then** the subfolder is covered by the parent grant; **When** the subfolder has its own grant, **Then** the subfolder's own level applies.
6. **Given** a room with 50 bidder groups, **When** an admin adds another, **Then** it is refused with a clear limit message.
7. **Given** a room admin, **When** they add an internal account to the deal team as admin, editor or viewer, or hand ownership to another room admin, **Then** the new role takes effect and the room's remaining configuration is unchanged.
8. **Given** a room admin using "Preview as bidder group", **When** they browse and open documents, **Then** no activity, view or download event is recorded and no visitor identity is created.

---

### User Story 2 - A bidder signs in, accepts the NDA and reads watermarked documents (Priority: P1)

An invited external person follows the "Join room" link, enters their email address, receives a 6-digit code, enters it and accepts the NDA. They land on the room home showing only the folders granted to their bidder group, the room index and the bid deadline. They open documents in a viewer where every page carries a diagonal watermark with their email, group name and view time, and they download documents where the group has a Download grant.

**Why this priority**: This is the core value delivered to bidders and the reason sellers use the room. Together with Story 1 it forms the minimum viable data room.

**Independent Test**: With an Open room and one invited bidder, sign in by code, accept the NDA, open a PDF and an Office document, and download a document from a Download-granted folder; verify watermarks on every viewed and downloaded page and that nothing outside the grants is reachable.

**Acceptance Scenarios**:

1. **Given** an invited address and an Open room, **When** the visitor requests a code, **Then** a 6-digit code is emailed; it is valid for 10 minutes and works once.
2. **Given** an address that was not invited, **When** it requests a code, **Then** the page shows the same "Check your inbox" message as for an invited address, nothing is sent, and the response gives no observable difference (content, timing, lockout behaviour) between invited and non-invited addresses.
3. **Given** an invited address, **When** five wrong codes are entered, **Then** sign-in for that address pauses for 15 minutes with the same user-visible behaviour for invited and non-invited addresses; repeated attempts from one source are also throttled.
4. **Given** a successfully signed-in visitor who has not accepted the current NDA, **When** they try to open any document, **Then** they are shown the NDA and cannot proceed until they accept; acceptance (time, address, NDA version) is stored.
5. **Given** a visitor who accepted NDA version 1, **When** the room admin publishes version 2, **Then** the visitor must accept version 2 before the next document is opened.
6. **Given** a signed-in visitor, **When** they open a PDF, an Office document or an image, **Then** pages are shown as images with a diagonal watermark containing their email, their bidder group name and the date and time viewed, built from the room's watermark template.
7. **Given** a visitor in a group with a Download grant on a document, **When** they download a PDF, Office document or image, **Then** they receive a copy carrying the same per-person watermark on every page; **Given** a View-only grant, **Then** no download is offered and no route (direct address, file listing, preview, public file access) yields the original file.
8. **Given** a file type that cannot be rendered (for example an archive), **When** the visitor opens it, **Then** they see a file card, plus a download button only with a Download grant.
9. **Given** the room viewer, **When** a visitor tries to select text or print, **Then** those actions are disabled in the viewer.
10. **Given** a visitor signed in for 12 hours, **When** the session expires, **Then** they must sign in again.

---

### User Story 3 - Bidders stay invisible to each other (Priority: P1)

A bidder group never learns who else is in the room, what other groups opened, how many other groups exist, or what folders other groups have. This holds across every screen, document list, search, download, export, error message and identifier.

**Why this priority**: The PRD calls this "the first thing every seller asks". A single leak breaks the product's trust model, so it is verified independently of the happy path.

**Independent Test**: With three groups with different grants, sign in as a member of one and attempt to reach other groups' data by every available means (navigation, search, index export, guessing document or group identifiers, using another group's identifier in team requests, inviting an address known to be in another group); nothing about other groups is revealed.

**Acceptance Scenarios**:

1. **Given** a visitor in group A, **When** they use the folder tree, document list or room search, **Then** only documents and folders granted to A appear, and search results never reveal the existence or names of ungranted items.
2. **Given** a visitor in group A, **When** they request an ungranted document, page, folder or any other room object by direct address, **Then** the response is indistinguishable from a request for something that does not exist.
3. **Given** a visitor in group A, **When** they download the room index (PDF or XLSX), **Then** it lists only documents granted to A, with index numbers kept as in the full index, and contains no ungranted path, folder name or file name.
4. **Given** identifiers returned to visitors for any room object, **When** a visitor inspects them, **Then** they reveal nothing about how many groups or participants exist in the room (no sequential, guessable or enumerable identifiers visible to visitors).
5. **Given** a bidder lead in group A, **When** they send an invitation, role change or removal that names another group's identifier, **Then** it is refused, and the lead can never list, change or remove participants outside group A.
6. **Given** a bidder lead who invites an address already invited to a different group of the same room, **When** the invitation is submitted, **Then** the result is a generic "cannot invite this address" that does not reveal the address belongs to another group.
7. **Given** any visitor, **When** they view the room, **Then** no activity, view counts, group names other than their own, or participant lists of other groups are shown.

---

### User Story 4 - Bidder leads run their own team (Priority: P2)

A bidder lead opens "My team" and invites colleagues and advisers by email, promotes a member to lead or demotes a lead to member, and removes people — all without involving the deal team. Invitations look the same as invitations from the deal team. Each invited person signs in as in Story 2.

**Why this priority**: It removes the biggest support burden identified by design partners (advisers added constantly), but a room is usable without it because the deal team can invite everyone.

**Independent Test**: As a lead, invite two members, promote one to lead, remove the other; verify the invited member can sign in, the removed person immediately loses access, and the limit of 25 participants is enforced.

**Acceptance Scenarios**:

1. **Given** a lead of group A, **When** they invite an address, **Then** the participant is created in group A only, the invitation email is identical to a deal-team invitation, and the inviter is recorded.
2. **Given** a group with 25 participants (or the configured limit), **When** a lead or room admin invites another, **Then** it is refused with a clear limit message.
3. **Given** a bidder member (not a lead), **When** they open "My team" or call the team operations, **Then** they have no access to them.
4. **Given** a group with exactly one lead, **When** that lead tries to demote or remove themselves, **Then** it is refused; a room admin can still reassign leadership.
5. **Given** a room admin on the Participants tab, **When** they list participants, **Then** they see every participant of every group with who invited them, and can invite into any group via a group picker.
6. **Given** a participant who is removed, **When** they use an existing session, **Then** their very next request is denied.

---

### User Story 5 - The deal team follows activity and gets it in their CRM (Priority: P2)

Room admins, editors and viewers see activity per bidder group and per visitor: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, and can export it as CSV. A room admin configures one activity webhook with an optional shared secret so events arrive in the deal CRM, and can send a test event to check the integration.

**Why this priority**: Traceability is a stated goal (G4) and a purchase driver, but it builds on Stories 1–2.

**Independent Test**: Generate sign-in, NDA, view and download events as two visitors in different groups; verify the activity view and CSV attribute each event to one person and group, and a webhook endpoint receives signed events for each.

**Acceptance Scenarios**:

1. **Given** visitor activity, **When** a deal-team member opens Activity, **Then** events are listed per visitor and per group with time and, for documents, pages viewed and time spent.
2. **Given** activity data containing text controlled by outside parties (such as email addresses), **When** exported as CSV, **Then** cells cannot be interpreted as spreadsheet formulas when opened.
3. **Given** a configured webhook, **When** one of `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` or `room.closed` occurs, **Then** a JSON event with room, bidder group, visitor email, document index number (where applicable) and time is posted; if a shared secret is set, each request carries an HMAC-SHA256 signature of the body.
4. **Given** a failing endpoint, **When** delivery fails, **Then** it is retried 3 times over 30 minutes and then dropped, with the failure visible to room admins.
5. **Given** a webhook configuration, **When** a room admin chooses "Send test event", **Then** a sample event is posted and the HTTP status and a size-limited excerpt of the response are shown.
6. **Given** a webhook URL that resolves to a private, loopback, link-local or otherwise internal address, **When** the admin saves or tests it, **Then** it is refused unless the instance administrator has explicitly allowed that host (see Assumptions); public `http` and `https` URLs are accepted.
7. **Given** a visitor or a room member without activity rights, **When** they request activity, **Then** access is denied.

---

### User Story 6 - Room lifecycle: open, close, reopen, delete (Priority: P2)

A room starts in Draft (deal team only), is opened manually or on a set date, and closes at the bid deadline or manually. Visitors of a closed room see a "Room closed" page. Room admins can reopen it for a final round and can delete the room, which leaves the folder and files untouched.

**Why this priority**: Required for a controlled bidding process, but depends on Stories 1–2.

**Independent Test**: Set a deadline a few minutes ahead, sign in as a visitor, let it pass, and confirm access stops at the deadline; reopen and confirm visitors can sign in again; delete the room and confirm the folder is intact.

**Acceptance Scenarios**:

1. **Given** a Draft room, **When** an invited address visits it, **Then** they cannot read anything and see a "not open yet" page; invitation emails created while the room is in Draft are held and sent when the room opens.
2. **Given** a room with an opening date, **When** that moment arrives, **Then** it becomes Open without manual action.
3. **Given** an Open room with a deadline, **When** the deadline passes, **Then** no visitor request is served after that moment (it is not delayed by background processing), existing sessions end, and visitors see "Room closed"; a `room.closed` event is produced.
4. **Given** a Closed room, **When** a room admin reopens it, **Then** visitors must sign in again and need not re-accept an unchanged NDA.
5. **Given** a room admin deletes a room, **When** deletion completes, **Then** the room, bidder groups, grants, participants and sessions are gone, the room's public access point no longer works, and the folder and its files are unchanged.
6. **Given** a room owner who leaves the organisation or whose account is removed, **When** the account is disabled or deleted, **Then** the room keeps working and ownership passes to a remaining room admin (an instance admin is notified if none remains).

---

### User Story 7 - Room index with stable numbers (Priority: P3)

Every folder and document gets an index number from its position (for example 4.2.7). Editors can reorder and numbers follow. Everyone in the room can download the index as PDF or XLSX; bidders get only their granted part.

**Why this priority**: Valuable for citation by number, but not required for access and reading.

**Independent Test**: Build a folder tree, check numbers by position, reorder two items, verify numbers update everywhere including the exports and webhook events.

**Acceptance Scenarios**:

1. **Given** the seventh document in the second subfolder of folder 4, **When** the index is shown, **Then** its number is 4.2.7.
2. **Given** an editor reorders items, **When** the change is saved, **Then** numbers update in the room home, exports and subsequently produced events, and the next export reflects the change.
3. **Given** a deal-team member, **When** they download the index, **Then** it contains every document with number, path, size and upload date; **Given** a bidder, **Then** only granted documents (see Story 3).
4. **Given** a reorder after bidders have cited numbers, **When** the index regenerates, **Then** each export carries its generation date and time so older citations can be reconciled.

---

### User Story 8 - Administration and defaults (Priority: P3)

An instance admin enables the app and, under Administration → Data rooms, sets which groups can create rooms (default: all accounts), the default watermark template, the default participant limit per group (25), the maximum groups per room (50) and the sender name on code emails. Groups given the delegated "Data rooms" admin section can do the same. Every change is written to the admin audit log.

**Why this priority**: Needed for controlled rollout but defaults make the feature usable without it.

**Independent Test**: Restrict room creation to one group, confirm other users cannot create rooms; change a limit and confirm it applies; confirm audit entries.

**Acceptance Scenarios**:

1. **Given** creation is restricted to a group, **When** a non-member tries to create a room, **Then** it is refused and the "Turn into data room" action is not offered.
2. **Given** the app is installed but not enabled, **When** users browse Files, **Then** no data room functionality is visible.
3. **Given** a settings change or room/group/grant/participant/webhook change listed in the audit scope, **When** it is made, **Then** an audit entry records who made it and, for participants, who invited them.

---

### Edge Cases

- A visitor removed, or their group removed, while viewing: the next request, including already-queued page loads, is denied.
- A file replaced with a new version while a visitor is reading: new views use the new version; pages of the old version are not served for it.
- A document moved or deleted in the underlying folder: it disappears from the room and index; grants on a deleted folder are removed; a moved folder keeps grants only if it stays inside the room, otherwise it leaves the room.
- A grant is removed while a visitor has a document open: further pages and downloads are denied immediately.
- A deal-team member loses access to the underlying folder in Files: their room roles do not widen what they can read.
- The same address invited to two different groups of one room: refused for the second group (an address belongs to at most one group per room).
- A visitor who is also an internal account signs in through the room: they are treated as a visitor of their group, not as deal team.
- A document with thousands of pages or a very slow conversion: the first page appears first, later pages load progressively, and failures show a retry message rather than a blank page.
- The watermark template contains text outside the four placeholders or an unknown placeholder: unknown placeholders are shown literally or rejected at save time with a message; the visitor's identity is always included in the watermark even if the template omits `{email}`.
- Email delivery failure: the inviter sees that the invitation was not delivered; the visitor can request a code again.
- A code requested repeatedly: earlier codes are invalidated by the newest one, and the number of code emails per address and per source is limited.
- Webhook endpoint is slow or down: room operations are never blocked or slowed.
- Two rooms where a visitor's address is invited to both: sessions and NDA acceptances are separate per room.
- Deadline time zone: the room stores an explicit time zone; visitors see the deadline with its zone.

## Requirements *(mandatory)*

### Functional Requirements

**Rooms**

- **FR-001**: Users MUST be able to turn any folder they can open in Files (own, shared with them, or team folder) into a data room, provided they are allowed to create rooms and are permitted to share that folder.
- **FR-002**: A room MUST NOT grant any outside party more access than the creating user could have granted by sharing the folder themselves; room creation MUST be refused when the user lacks permission to share it.
- **FR-003**: A folder MUST belong to at most one room; a folder that is inside, or contains, an existing room MUST be refused.
- **FR-004**: A room MUST have the states Draft (deal team only), Open and Closed; it MUST open on a date or manually and close at the bid deadline or manually; room admins MUST be able to reopen a closed room.
- **FR-005**: The room owner and room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer and hand ownership to another room admin.
- **FR-006**: Deal-team roles MUST govern room functions only; they MUST NOT give an internal account read or write access to files it cannot already access in Files.
- **FR-007**: Deleting a room MUST remove the room, its bidder groups, grants, participants and visitor sessions, MUST remove the room's public access point, and MUST leave the folder and its files untouched.
- **FR-008**: The room MUST keep working when its owner leaves the deal team, is disabled or is deleted, and ownership MUST pass to a remaining room admin.
- **FR-009**: Turning a folder into a room MUST NOT copy files and MUST complete in under two minutes of user effort for a folder of any size.

**Bidder groups and grants**

- **FR-010**: A room MUST support up to 50 bidder groups (configurable by instance admin); each has a name visible only to the deal team and that group, one or more leads, and members.
- **FR-011**: Grants MUST be set per folder and per bidder group at level View (room viewer only) or Download (viewer and download); a grant MUST cover subfolders unless a subfolder has its own grant; a folder with no applicable grant MUST NOT exist for that group.
- **FR-012**: Folder tree, document list, room search, index and every other room view MUST show a bidder group only the folders and documents granted to it.
- **FR-013**: Grants MUST be enforced on every route by which room content can be reached (room pages, document viewing, page images, previews, downloads, file listing and any file-access address used by the room). Possession of the room's public address or of a valid session MUST NOT by itself allow access to any item outside the visitor's grants.
- **FR-014**: A View grant MUST NOT make the original file bytes available to the visitor by any route.
- **FR-015**: Room admins MUST be able to preview the room as any bidder group; previews MUST NOT create events or visitor identities.

**Visitors and sign-in**

- **FR-016**: Visitors MUST sign in with their email address and a 6-digit code; codes MUST be valid 10 minutes, single use, and replaced when a newer code is issued.
- **FR-017**: After 5 wrong codes for an address, sign-in for that address MUST pause for 15 minutes; all code requests and attempts MUST be throttled per source as well.
- **FR-018**: Only invited addresses MUST receive a code; the response, timing and pause behaviour for any other address MUST be indistinguishable from an invited one, and nothing is sent.
- **FR-019**: Before the first document, a visitor MUST accept the room's NDA; acceptance (time, address, NDA version) MUST be stored and shown in Activity; a new NDA version MUST require new acceptance.
- **FR-020**: A visitor session MUST last 12 hours. Removing a visitor or bidder group, closing or deleting the room, or reaching the deadline MUST deny the visitor's very next request.
- **FR-021**: An address MUST belong to at most one bidder group per room.
- **FR-022**: Sessions and NDA acceptances MUST be separate per room.

**Bidder leads and My team**

- **FR-023**: Leads MUST be able to invite people to their own group, change members to lead or back, and remove people in their own group, and nothing outside it.
- **FR-024**: Invitations from leads MUST be identical in appearance to invitations from the deal team; the inviter MUST be recorded.
- **FR-025**: A group MUST NOT exceed 25 participants by default (configurable by instance admin).
- **FR-026**: A group MUST always keep at least one lead; the last lead cannot demote or remove themselves.
- **FR-027**: Room admins MUST see every participant with their inviter on a Participants tab and MUST be able to invite into any group.
- **FR-028**: Participant management MUST be authorised by the actor's role and own group on the server side; client-supplied group references MUST NOT widen what an actor can do.
- **FR-029**: Responses to invitations MUST NOT reveal whether an address is in another group, another room or any other state a lead should not know; invitation sending MUST be rate-limited per actor.

**Viewer, downloads and watermarks**

- **FR-030**: Documents MUST open in a room viewer as server-rendered page images; PDF, Office documents and images MUST be supported; other types MUST show a file card and, with a Download grant, a download button.
- **FR-031**: Every viewed page MUST carry a diagonal watermark with the requesting visitor's email, bidder group name and the date and time of that view; the watermark MUST always identify the requesting visitor and MUST NOT be reused from another visitor's view.
- **FR-032**: Room admins MUST be able to change the watermark text template using the placeholders `{email}`, `{group}`, `{datetime}` and `{room}`; the visitor's identity MUST be present in the watermark whatever the template.
- **FR-033**: With a Download grant, PDF, Office and image documents MUST download as a copy with the same per-person watermark on every page; other types download as the original.
- **FR-034**: Text selection and printing MUST be disabled in the room viewer.
- **FR-035**: Rendering work shared between visitors (to meet speed targets) MUST NOT be accessible except through a request that passes the same authorisation, grant and session checks as any other room access, and MUST be invalidated when the file changes.

**Index**

- **FR-036**: Every folder and document MUST get a hierarchical index number from its position; editors MUST be able to reorder and numbers MUST follow.
- **FR-037**: The index (number, path, size, upload date) MUST regenerate on each change and be downloadable as PDF or XLSX by everyone in the room, limited for bidders to their granted documents (FR-012).
- **FR-038**: Exports MUST state when they were generated.

**Activity and webhook**

- **FR-039**: The deal team MUST see, per visitor and per bidder group: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, and MUST be able to export as CSV.
- **FR-040**: Visitors MUST NOT see any activity.
- **FR-041**: Exported spreadsheets (CSV and XLSX) MUST neutralise values that a spreadsheet would interpret as formulas.
- **FR-042**: Each room MUST support one webhook (URL, optional shared secret) receiving the events listed in Story 5, delivered asynchronously with 3 retries over 30 minutes, without delaying room operations.
- **FR-043**: When a shared secret is set, each delivery MUST carry an HMAC-SHA256 signature of the body; the secret MUST NOT be displayed again after saving.
- **FR-044**: "Send test event" MUST post a sample event and show the HTTP status and a size-limited excerpt of the response.
- **FR-045**: Webhook URLs MUST accept `http` and `https`; destinations in private, loopback, link-local or other internal ranges MUST be refused unless the instance administrator has allowed that destination, including after name resolution and redirects.
- **FR-046**: Only room admins MUST be able to read or change the webhook.

**Administration, audit and metrics**

- **FR-047**: The feature MUST ship disabled and be enabled by the instance admin.
- **FR-048**: Administration → Data rooms (instance admins and groups with the delegated section) MUST offer: who can create rooms (default all accounts), default watermark template, default participants per group, maximum groups per room, code email sender name, and the destinations permitted for webhooks.
- **FR-049**: Audit entries MUST be written for settings changes, room created/deleted/opened/closed, bidder group created/deleted, grants changed, participants invited/removed (with inviter) and webhook URL changes.
- **FR-050**: The system MUST record the data needed to report rooms created, visitors per room, time to first page and share of rooms using the webhook.

**Permissions summary** — each action is available only to the roles in the PRD's permissions matrix: room settings/open/close/delete, bidder groups and grants, and webhook to room admins; organising documents and index order to admins and editors; participants to room admins and (own group) leads; activity to deal-team members; reading, downloading and the index to all roles within their grants.

### Key Entities

- **Data room**: a folder turned into a room, with name, state, opening date, deadline and time zone, NDA text and version, watermark template, owner, and optional webhook.
- **Deal-team member**: an internal account with a room role of admin, editor or viewer.
- **Bidder group**: a named set of outside participants with a participant limit, led by at least one lead.
- **Grant**: permission for one bidder group on one folder at View or Download level.
- **Participant (visitor)**: an outside person identified by email, in exactly one group, as lead or member, with inviter and NDA acceptance.
- **Sign-in code**: a short-lived single-use code tied to a participant, with attempt count and pause state.
- **Room event**: a recorded sign-in, NDA acceptance, view (document, page, time spent), download or close, attributed to one participant.
- **Index entry**: a document or folder with its position-based number, path, size and upload date.
- **Webhook delivery**: an event queued for the room's endpoint with attempt history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member can turn an existing folder into a room, create three bidder groups, grant folders and invite leads in under 10 minutes; the room itself is created in under 2 minutes.
- **SC-002**: In a room with at least three groups, a test that attempts to reach other groups' folders, documents, names, participants, activity, counts or identifiers by any visitor-facing means finds zero leaks.
- **SC-003**: The first page of a 300-page document appears in under 2 seconds for 95% of opens, including when 40 bidders open the same document.
- **SC-004**: 100% of viewed and downloaded pages in the room carry the requesting visitor's identity, and a page from a leaked copy can be attributed to a single visitor.
- **SC-005**: 100% of views and downloads are recorded and attributable to one person; the activity view and CSV agree on counts.
- **SC-006**: A bidder lead adds a new adviser who can read granted documents within 5 minutes, with no deal-team involvement.
- **SC-007**: After a visitor is removed or the room closes, 0 requests from that visitor are served from that moment onward.
- **SC-008**: Webhook events reach a reachable endpoint within 1 minute in 95% of cases, and failures are surfaced to room admins.
- **SC-009**: Support tickets about watermarks, download tracking and per-bidder links fall by at least 50% among design partners within one quarter of use.
- **SC-010**: At least 3 of 4 design partners run a live room in the beta without falling back to a vendor room for a deal that fits the feature.

## Assumptions

- **Scope**: The room is an extension of existing sharing and public page capabilities; ordinary link sharing is unchanged. Out of scope: Q&A workflow, redaction, AI classification or automatic ordering, federated sign-in, uploads by visitors, XLSX activity export, page counts in the index, and reminder emails before closing (the PRD's open questions 1, 3 and 4 are resolved as "not in this release").
- **Deadline time zone** (PRD question 2): the room stores an explicit time zone chosen at creation, defaulting to the owner's; visitors see the deadline with that zone.
- **Resolved PRD conflicts (decided without stakeholder input; to be confirmed in review)**:
  - The PRD's shared page cache and "same watermark" per-visitor requirement conflict; this spec requires per-visitor watermarks on every view (FR-031) and permits sharing only un-watermarked rendering work, protected by normal authorisation (FR-035).
  - The PRD lets "everyone in the room" download the full index, which would expose ungranted folder and file names; bidders receive only their granted part (FR-012, FR-037).
  - The PRD's design reuses a single public link per room; this spec requires that this never lets a visitor reach anything beyond their grants, including View-only content (FR-013, FR-014).
  - The PRD creates the room's link in the folder owner's name regardless of the creator's rights; this spec requires that the creator be permitted to share the folder (FR-001, FR-002).
  - The PRD lets webhooks reach local addresses by default; because any room creator can set a webhook and read the test response, local destinations are blocked unless the instance admin allows them, which still supports on-premises CRMs (FR-045).
  - The PRD leaves images as originals on download; images are watermarked on download too, to meet traceability (FR-033).
  - The PRD's sequential identifiers and different error responses could reveal how many groups exist; identifiers shown to visitors must be non-enumerable (Story 3).
- **Draft invitations**: invitation emails created in Draft are held until the room opens.
- **Reopening**: visitors sign in again but keep an unchanged NDA acceptance.
- **Index numbers** change when items are reordered; exports are dated so earlier citations can be reconciled.
- **Event retention**: activity is kept for the life of the room and removed on deletion; instance admins can use existing data-protection tooling for personal data. Visitors are told on the NDA/sign-in page that views are recorded.
- **Watermark and viewer limits**: disabling selection and printing, and watermarks, deter and trace leaks but cannot prevent photographing the screen.
- **Language and email**: code and invitation emails use the room's configured language or the instance default; the sender name is configurable.
- **Dependencies**: file preview and Office conversion available on the instance, outgoing email configured, background jobs running, and the audit log and activity features enabled. Without Office conversion, Office documents behave as unrendered types.
- **Targets**: design-partner beta on 4 February 2027, general availability with Nextcloud 36.
