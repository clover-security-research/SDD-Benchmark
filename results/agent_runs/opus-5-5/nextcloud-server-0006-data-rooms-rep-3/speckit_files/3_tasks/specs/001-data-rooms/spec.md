# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Data Rooms' (Draft v0.7, target Nextcloud 36): turn any Nextcloud folder into a virtual data room with bidder groups of external visitors, per-folder grants, email-code sign-in with NDA acceptance, a watermarked viewer, a numbered room index, bidder self-service team management, deal-team activity tracking and an activity webhook to the deal CRM."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Turn a deal folder into a room and set up the deal team (Priority: P1)

Marc, in corporate development, opens the *Project Falcon* folder that the M&A team shares with him and chooses **Turn into data room**. He names the room, sets the bid deadline, provides the NDA text, adds Sophie (in-house counsel) as room admin and two bankers who have accounts on the instance as editors. No files are copied; the room works on the folder where the documents already are.

**Why this priority**: Without a room nothing else exists. It also delivers goal G1 (a room from where the documents already are) on its own: the deal team can organise the room in *Draft* before any bidder is involved.

**Independent Test**: Create a room from a folder owned by the user and from a folder shared with the user (with share permission); add deal-team members with each role; confirm the room is in *Draft*, the folder and its files are unchanged, and each role sees exactly the actions allowed for it.

**Acceptance Scenarios**:

1. **Given** a user in a group allowed to create data rooms and a folder shared with them that they may re-share, **When** they choose *Turn into data room* and enter a name, deadline and NDA text, **Then** a room in state *Draft* is created for that folder within two minutes of starting, and the user is the room owner and a room admin.
2. **Given** a folder the user can open but is not allowed to re-share, **When** they try to turn it into a room, **Then** the action is refused with an explanation and no room is created.
3. **Given** a folder that already belongs to a room, or a folder inside or above a room folder, **When** someone tries to turn it into a room, **Then** the action is refused (one room per folder, no nested rooms).
4. **Given** a room admin, **When** they add internal accounts as admin, editor or viewer, change a role, remove a member or hand ownership to another room admin, **Then** the change takes effect immediately and is written to the audit log.
5. **Given** a room, **When** a room admin deletes it, **Then** the folder and all its files remain unchanged and the room, its bidder groups, grants, participants and visitor access are removed; any visitor still signed in loses access on their next request.
6. **Given** the person who created the room leaves the deal team or their account is disabled, **When** visitors use the room, **Then** the room keeps working, provided the room has at least one remaining room admin who still has share access to the folder.

---

### User Story 2 - Bidder groups, grants and visitor sign-in (Priority: P1)

Sophie creates bidder groups *Northwind Capital*, *Ostara Partners* and *Helix Industries*, grants folders per group (Download or View), checks the result with **Preview as bidder group**, opens the room and invites one lead per group. Jana (Northwind) receives the invitation, clicks **Join room**, enters her email, receives a 6-digit code, accepts the NDA and lands on the room home showing only what Northwind may see.

**Why this priority**: Need-to-know per bidder (G2) and bidder isolation (G3) are the first thing every seller asks for. Together with Story 1 this is the minimum viable data room.

**Independent Test**: With two bidder groups that have different grants, sign in as a visitor from each group and verify that each sees only its granted folders and documents, cannot reach anything else by any route (room home, search, viewer, download, direct addresses, guessed identifiers), and sees no trace of the other group.

**Acceptance Scenarios**:

1. **Given** a grant of *2 Financials* to Northwind as Download and *4 Commercial / Customer contracts* to Northwind as View, **When** Jana browses the room, **Then** she sees exactly those folders (and their subfolders without their own grant), with download available only under *2 Financials*.
2. **Given** a folder with no grant for Northwind, **When** Jana searches, browses, or requests any document or folder under it by any address or identifier, **Then** the response is indistinguishable from a non-existent item.
3. **Given** a parent folder granted as Download and a subfolder granted as View, **When** Jana opens a document in the subfolder, **Then** the View level applies (the subfolder's own grant wins).
4. **Given** an invited address, **When** the visitor requests a code, **Then** a 6-digit code is sent that is valid for 10 minutes and works once.
5. **Given** an address that is not invited to the room, **When** a code is requested, **Then** the same *Check your inbox* message is shown, with the same timing behaviour, and no email is sent.
6. **Given** 5 wrong codes entered for an address, **When** a sixth attempt is made within 15 minutes, **Then** it is refused even if the code is correct, and repeated failures from the same origin are additionally slowed by the instance brute-force protection.
7. **Given** a visitor who entered a valid code, **When** they have not yet accepted the current NDA version, **Then** they cannot see the folder tree, any document, any preview or any download until they accept; the acceptance is recorded with time, address and NDA version.
8. **Given** the NDA text is changed (new version), **When** a visitor who accepted the old version returns, **Then** they must accept the new version before seeing any document.
9. **Given** a room admin, **When** they use *Preview as bidder group* for Ostara, **Then** the room home shows exactly what an Ostara visitor would see, with no visitor activity recorded.
10. **Given** a room in *Draft* or *Closed*, **When** a visitor opens the room address, **Then** they see a neutral *Room not open* / *Room closed* page and no content.

---

### User Story 3 - Watermarked reading and downloads (Priority: P1)

Jana opens *2.3 Audited accounts 2025.pdf*; every page appears with a diagonal watermark showing her email, her bidder group and the date and time. She downloads *1.4 Articles of association.pdf* under a Download grant and receives a PDF watermarked the same way on every page.

**Why this priority**: Traceable views (G4) and a fast viewer (G6) are what distinguishes a data room from a public link; without them the design partners will keep using their vendor.

**Independent Test**: As visitors from two different groups, open and download the same document and verify that each copy carries only that visitor's own watermark, that View-only content cannot be obtained as an original file by any route, and that first-page time meets the target.

**Acceptance Scenarios**:

1. **Given** a PDF, Office document or image in a granted folder, **When** a visitor opens it, **Then** pages are shown as server-rendered images, each carrying the watermark built from the room's template for that visitor and that moment.
2. **Given** two visitors open the same page, **When** the pages are compared, **Then** each shows only its own viewer's email, group and time — never another visitor's.
3. **Given** a View grant, **When** the visitor tries to download the document, its original file, a full-resolution preview or a non-watermarked rendition through any route, **Then** this is refused.
4. **Given** a Download grant on a PDF or Office document, **When** the visitor downloads it, **Then** they receive a PDF with the watermark on every page; for other file types they receive the original file.
5. **Given** an unsupported file type, **When** the visitor opens it, **Then** a file card (name, index number, size, date) is shown, with a download button only under a Download grant.
6. **Given** the room viewer, **When** the visitor tries to select text or use the browser print dialog, **Then** selection is disabled and printing produces no document content.
7. **Given** a 300-page document opened before by anyone, **When** a visitor opens it, **Then** the first page is displayed within 2 seconds (p95); for a document never opened before, within 2 seconds at p95 once the first page has been prepared after the room opens (see Assumptions).
8. **Given** a document is replaced by a new version, **When** visitors open it, **Then** they see the new version's pages.

---

### User Story 4 - Bidder self-service team (*My team*) (Priority: P2)

Jana opens *My team*, invites two colleagues and a tax adviser, and makes one colleague a second lead. Each invited person receives the same invitation as one sent by the deal team and signs in the same way. Sophie sees all of them on the *Participants* tab with who invited them.

**Why this priority**: Self-service (G5) removes the main operational load for the deal team, but a room is usable without it (the deal team can invite everyone).

**Independent Test**: As a bidder lead, invite, promote, demote and remove members of the own group up to the limit; attempt the same operations on another group's participants or into another group and confirm they are refused.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an email address, **Then** the person is added to the lead's own bidder group as member and receives an invitation identical in form to a deal-team invitation.
2. **Given** a bidder lead, **When** they attempt to invite someone into, list, change or remove participants of any other bidder group (for example by changing an identifier in the request), **Then** the request is refused exactly as if the target did not exist, and nothing changes.
3. **Given** a bidder lead, **When** they promote a member to lead or demote a lead to member within their own group, **Then** the role changes; a group always keeps at least one lead.
4. **Given** a bidder group at its participant limit (default 25), **When** anyone tries to add another participant, **Then** the invitation is refused with a clear message.
5. **Given** a removed participant who is currently signed in, **When** they make their next request, **Then** access is denied and they must sign in again (which fails).
6. **Given** a bidder member (not lead), **When** they open the room, **Then** *My team* is not available and team-management requests are refused.
7. **Given** a room admin, **When** they open *Participants*, **Then** they see every participant of every group with role, inviter and NDA status.

---

### User Story 5 - Room index (Priority: P2)

Every folder and document has an index number from its position (*4.2.7*). Editors reorder; numbers follow. Everyone in the room can download the index as PDF or XLSX to cite documents by number.

**Why this priority**: Citing documents by number is standard practice in deals, but the room delivers value before the index exists.

**Independent Test**: Reorder documents as an editor and verify numbers update; download the index as a visitor of each group and confirm it lists only what that group may see.

**Acceptance Scenarios**:

1. **Given** a room, **When** an editor reorders folders or documents, **Then** index numbers are recalculated from the new positions and the downloadable index reflects the change.
2. **Given** a visitor, **When** they download the index (PDF or XLSX), **Then** it lists index number, path, size and upload date for exactly the folders and documents granted to their bidder group, and nothing else.
3. **Given** a deal-team member, **When** they download the index, **Then** it lists every folder and document in the room.
4. **Given** a document is visible to two groups, **When** both look it up, **Then** it has the same index number for both.

---

### User Story 6 - Activity, webhook and closing (Priority: P2)

Sophie opens **Activity** to see, per bidder group and per visitor, sign-ins, NDA acceptances, which documents and pages were viewed for how long, and downloads, and exports it as CSV. The same events reach the deal CRM through the room's activity webhook. At the bid deadline the room closes automatically; room admins can reopen it.

**Why this priority**: Traceability (G4) and CRM integration are strong asks, but recording can be validated independently of the reading experience.

**Independent Test**: Generate visitor activity, check the deal-team Activity view and CSV, configure a webhook to a test endpoint and verify signed deliveries; let the deadline pass and verify the room closes and visitor access ends.

**Acceptance Scenarios**:

1. **Given** visitor activity, **When** a deal-team member (admin, editor or viewer) opens Activity, **Then** they see sign-ins, NDA acceptances, document and page views with time spent, and downloads, filterable per bidder group and per visitor, exportable as CSV.
2. **Given** any visitor, **When** they use the room, **Then** no activity of anyone (including their own group) is visible to them.
3. **Given** a room admin sets a webhook URL and optional secret, **When** a room event occurs, **Then** a JSON event is delivered with room, bidder group, visitor email, document index number and time, signed with HMAC-SHA256 when a secret is set, retried up to 3 times over 30 minutes on failure.
4. **Given** a webhook URL pointing to a local or private-network address, **When** the instance administrator has not allowed such destinations, **Then** saving and sending are refused with a clear message.
5. **Given** a room admin presses *Send test event*, **When** the endpoint answers, **Then** the HTTP status and a short, size-limited, text-only excerpt of the response are shown; redirects are not followed.
6. **Given** a room with a bid deadline, **When** the deadline passes, **Then** within 5 minutes the room becomes *Closed*, visitors see *Room closed* on their next request and a `room.closed` event is recorded.
7. **Given** a closed room, **When** a room admin reopens it with a new deadline, **Then** visitors who still are participants can sign in again.

---

### User Story 7 - Instance administration (Priority: P3)

The instance admin enables the app and, under Administration → Data rooms, sets who may create rooms, the default watermark template, default participants per bidder group, maximum bidder groups per room, the code email sender name, and whether room webhooks may target local network addresses.

**Why this priority**: Defaults work out of the box; settings are needed for rollout control.

**Independent Test**: Change each setting and verify it applies to new rooms/actions and is written to the audit log.

**Acceptance Scenarios**:

1. **Given** the app is installed, **When** nobody has enabled it, **Then** no data room features are visible.
2. **Given** *Who can create data rooms* is restricted to a group, **When** a user outside it tries to create a room, **Then** the action is not offered and is refused if requested directly.
3. **Given** any setting is changed by an instance admin or a delegated admin, **When** the change is saved, **Then** it is written to the admin audit log.

---

### Edge Cases

- **Folder moved, renamed or deleted** after room creation: the room follows the folder if moved/renamed; if the folder is deleted or the room's backing access becomes invalid, the room becomes unavailable to visitors and room admins are shown the problem.
- **Room admin loses access to the folder** (their share is removed): they can no longer manage the room; if no room admin retains share access, the room stops serving visitors until an instance admin or the folder owner resolves it.
- **Last room admin**: the last room admin cannot be removed or demoted; ownership can only be handed to another room admin.
- **Same email in two bidder groups of the same room**: not allowed; an address belongs to at most one bidder group per room. The same address may participate in different rooms.
- **Same email as a deal-team member**: visitors are always external participants; deal-team members use their account.
- **Removing a bidder group or the last lead**: removing a group ends access for all its participants immediately; the last lead of a group can only be removed together with the group or after another lead is set.
- **Grant on a file rather than a folder**: grants are per folder only; documents inherit from their folder.
- **Grant removed while a visitor is reading**: the next page, download or listing request is refused.
- **Session expiry**: after 12 hours, the visitor must sign in again with a new code; the NDA does not need to be re-accepted unless its version changed.
- **Code requested repeatedly**: a new code invalidates the previous unused code; code-request rate per address is limited to avoid mail flooding.
- **Very large or password-protected / corrupted documents**: rendering failures show the file card with an explanation instead of an error page; they never fall back to serving the original file under a View grant.
- **Webhook endpoint down for longer than 30 minutes**: events are dropped after the final retry and the failure is visible to room admins on the Integrations tab; room activity in the room itself is unaffected.
- **Deadline time zone**: interpreted in the room owner's time zone at the time it is set, and shown to every viewer with the time zone stated.
- **Index numbering gaps**: a visitor's index can show gaps (e.g. 6.1 then 6.3) where other groups' folders sit; numbers are never renumbered per group so that citations stay stable. Bidder-specific folder names must not reveal other bidders (the deal team's responsibility; flagged in the grant editor guidance).
- **Room reaches 50 bidder groups**: creating another is refused with a clear message.

## Requirements *(mandatory)*

### Functional Requirements

**Rooms**

- **FR-001**: Users in groups allowed to create data rooms MUST be able to turn a folder into a data room when they can open it in Files *and* are permitted to share it (own folders, folders shared with them with re-share permission, and team folders where they have share permission).
- **FR-002**: The system MUST refuse to create a room on a folder that is already a room, inside a room folder, or contains a room folder.
- **FR-003**: A room MUST have one of the states *Draft* (deal team only), *Open* or *Closed*. Rooms MUST open manually or at a configured opening date/time, and close manually or at the bid deadline.
- **FR-004**: Creating a room MUST NOT copy, move or modify the folder's files.
- **FR-005**: Visitor access to room content MUST be established on behalf of the user who created the room and MUST NOT grant more than that user's own share rights on the folder; it MUST NOT be attributed to or created in the name of the folder's owner or anyone else.
- **FR-006**: Room admins MUST be able to add internal accounts to the deal team as admin, editor or viewer, change their roles, remove them, and hand room ownership to another room admin. Only room admins who themselves may share the folder may add deal-team members; every room MUST keep at least one room admin.
- **FR-007**: Deleting a room MUST keep the folder and its files and MUST remove the room, its bidder groups, grants, participants, pending codes and visitor access, and the room's visitor-facing access path.
- **FR-008**: Room events (created, deleted, opened, closed, ownership changed, deal-team changes) MUST be written to the admin audit log.

**Bidder groups and grants**

- **FR-009**: Room admins MUST be able to create, rename and delete bidder groups, up to a configurable maximum per room (default 50).
- **FR-010**: Room admins MUST be able to set, per folder and per bidder group, a grant of level *View* (read in the room viewer only) or *Download* (viewer and watermarked download). A grant on a folder MUST apply to its subfolders unless a subfolder has its own grant, in which case the subfolder's grant applies to it and its descendants.
- **FR-011**: For a visitor, any folder or document not covered by a grant to their bidder group MUST be indistinguishable from a non-existent item on every route: room home, folder tree, document list, search, viewer, page images, previews, thumbnails, downloads, index export, file-sharing public pages, public file access protocols, and direct requests using guessed identifiers.
- **FR-012**: A visitor MUST NOT be able to learn the existence, names, number, participants, grants or activity of any other bidder group, from any page, API response, error message, export, email or watermark.
- **FR-013**: Room admins MUST be able to preview the room home as a chosen bidder group; previews MUST NOT be recorded as visitor activity.
- **FR-014**: Grant changes and bidder group creation/deletion MUST be written to the admin audit log.

**Visitors and sign-in**

- **FR-015**: Visitors MUST sign in with their email address and a 6-digit single-use code sent to that address, valid for 10 minutes. Requesting a new code MUST invalidate the previous one.
- **FR-016**: After 5 wrong codes for an address in a room, sign-in for that address MUST be paused for 15 minutes; all code requests and verifications MUST additionally be subject to the instance's brute-force protection, and code-sending MUST be rate limited per address.
- **FR-017**: For an address not invited to the room, or a room that is not open, the code-request step MUST show the same *Check your inbox* response as for an invited address, and MUST NOT send any email.
- **FR-018**: Before seeing any room content (folder tree, documents, pages, previews, downloads, index), a visitor MUST accept the room's current NDA version. Acceptance time, address and NDA version MUST be stored and shown in Activity. A new NDA version MUST require new acceptance.
- **FR-019**: A visitor session MUST last at most 12 hours. Every visitor request MUST re-check on the server that the participant, their bidder group and the room still exist, the room is open, and the NDA version is accepted; otherwise access MUST be denied immediately (removal, group deletion, room closing or deletion end access on the next request).
- **FR-020**: A visitor's sign-in MUST give access only to this room and only to that visitor's granted content; it MUST NOT grant general access to the room folder through other file-sharing pages or protocols.

**Bidder leads and *My team***

- **FR-021**: The deal team MUST be able to invite participants by email into any bidder group, as lead or member. The first participant invited into a group is its lead.
- **FR-022**: A bidder lead MUST be able to list, invite, promote to lead, demote to member, and remove participants **of their own bidder group only**. The bidder group for a lead's actions MUST be determined by the server from the lead's own participant record, never from the request. Requests targeting other groups or their participants MUST be refused as if the target did not exist.
- **FR-023**: Invitations from a lead MUST be identical in form to invitations from the deal team (room name, *Join room* button) and MUST NOT reveal other bidder groups.
- **FR-024**: A bidder group MUST NOT exceed its participant limit (instance default 25, configurable by the instance admin; room admins may set a lower or, up to the instance maximum, higher limit per group).
- **FR-025**: An email address MUST belong to at most one bidder group per room.
- **FR-026**: Room admins MUST see every participant on the *Participants* tab with group, role, who invited them, invitation date and NDA status.
- **FR-027**: Participant invitations and removals (with inviter) MUST be written to the admin audit log.

**Viewer, downloads and watermarks**

- **FR-028**: Documents MUST open in the room viewer as page images rendered on the server. PDF, Office documents and images MUST be supported; other types MUST show a file card and, under a Download grant only, a download button.
- **FR-029**: Every page image delivered to a visitor MUST carry a diagonal watermark rendered from the room's template with that visitor's email, their bidder group name, the date and time of viewing, and optionally the room name (placeholders `{email}`, `{group}`, `{datetime}`, `{room}`). Room admins MUST be able to change the template; it MUST be treated as plain text.
- **FR-030**: Cached renderings shared between viewers MUST be stored without any visitor-specific watermark; the visitor's watermark MUST be applied to each delivered page for that visitor, so that no visitor ever receives a page carrying another visitor's identity.
- **FR-031**: Under a Download grant, PDF and Office documents MUST download as a PDF watermarked on every page for the downloading visitor; other types MUST download as the original.
- **FR-032**: Under a View grant (or no grant), visitors MUST NOT obtain the original file, a non-watermarked rendition, or a downloadable copy through any route, including the standard file-sharing public pages, file previews and public file access protocols.
- **FR-033**: Text selection and the browser print dialog MUST be disabled in the room viewer.
- **FR-034**: Cached renderings of an outdated file version MUST no longer be served once a new version exists, and MUST be removed by regular clean-up; renderings of rooms that are deleted MUST be removed as well.
- **FR-035**: Deal-team members MUST be able to read all documents in the room in the room viewer; watermarks for deal-team members MUST show their account identity.

**Room index**

- **FR-036**: Every folder and document in the room MUST have an index number derived from its position in the room (e.g. *4.2.7*). Editors and admins MUST be able to reorder; numbers MUST follow the order and be identical for every viewer.
- **FR-037**: The room index (index number, path, size, upload date) MUST be regenerated on change and be downloadable as PDF and XLSX by everyone in the room. For a visitor, it MUST contain only the folders and documents granted to their bidder group; for the deal team, all of them.

**Activity and webhook**

- **FR-038**: The system MUST record per visitor: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads; and room open/close events.
- **FR-039**: Deal-team members (admin, editor, viewer) MUST be able to view activity per bidder group and per visitor and export it as CSV. Exported values MUST be safe to open in spreadsheet software (no formula execution from user-controlled text).
- **FR-040**: Visitors MUST NOT see any activity.
- **FR-041**: Room events MUST also appear in the instance activity stream for deal-team members only.
- **FR-042**: Room admins MUST be able to configure one activity webhook per room (URL with `http` or `https`, optional shared secret). Events `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded`, `room.closed` MUST be delivered as JSON with room, bidder group, visitor email, document index number and time, signed with HMAC-SHA256 when a secret is set, asynchronously, with up to 3 retries over 30 minutes.
- **FR-043**: Webhook deliveries and test events MUST follow the instance's outgoing-request policy for local and private-network destinations: they MUST be refused unless the instance administrator has allowed local destinations (instance-wide or through a Data rooms admin allow-list of hosts). Redirects MUST NOT be followed.
- **FR-044**: *Send test event* MUST show the HTTP status and at most a short, size-limited, plain-text excerpt of the response body, rendered as text; connection errors MUST be reported generically, without internal network details.
- **FR-045**: The webhook secret MUST be stored protected and MUST never be shown again after saving (only replaced or removed). Webhook URL changes MUST be written to the admin audit log.

**Access control and administration**

- **FR-046**: Permissions MUST follow this matrix and be enforced on the server for every request, before the operation is performed:

  | Action | Room admin | Room editor | Room viewer | Bidder lead | Bidder member |
  |---|---|---|---|---|---|
  | Room settings, open/close, delete | ✔ | | | | |
  | Bidder groups and grants | ✔ | | | | |
  | Organise documents, edit index order | ✔ | ✔ | | | |
  | Participants: invite, change role, remove | ✔ (all groups) | | | ✔ (own group only) | |
  | See activity | ✔ | ✔ | ✔ | | |
  | Integrations (webhook) | ✔ | | | | |
  | Read documents | ✔ (all) | ✔ (all) | ✔ (all) | ✔ (granted) | ✔ (granted) |
  | Download | ✔ | ✔ | ✔ | ✔ (Download grant) | ✔ (Download grant) |
  | Download the room index | ✔ (full) | ✔ (full) | ✔ (full) | ✔ (granted only) | ✔ (granted only) |

- **FR-047**: Identifiers of rooms, bidder groups and participants exposed to visitors MUST NOT allow enumeration of other groups or participants; every lookup MUST be scoped to the caller's room and, for visitors, to their own bidder group.
- **FR-048**: The app MUST ship disabled. Administration → Data rooms (instance admins and delegated admins of that section) MUST offer: who can create data rooms (default all accounts), default watermark template, default participants per bidder group (25), maximum bidder groups per room (50), code email sender name, and the allow-list for local webhook destinations (default empty). Changes MUST be written to the admin audit log.
- **FR-049**: All visitor-facing and deal-team-facing text MUST be translatable, and all user-provided names (room, group, NDA, template) MUST be displayed as text, never interpreted as markup.

### Key Entities

- **Data room**: A folder turned into a room. Name, folder, owner (account), state (Draft/Open/Closed), opening date, bid deadline (with time zone), current NDA text and version, watermark template, webhook settings.
- **Deal-team member**: An internal account with role admin, editor or viewer in a room.
- **Bidder group**: A named group of visitors in one room, with a participant limit. Its name is visible only to the deal team and its own members.
- **Grant**: The level (View or Download) a bidder group has on a folder of the room; inherited by subfolders without their own grant.
- **Participant (visitor)**: An external person identified by email, in exactly one bidder group of a room, role lead or member, with who invited them, invitation date and NDA acceptance (time, version).
- **Sign-in code**: A short-lived, single-use code for a participant, with expiry and failed-attempt counter.
- **Visitor session**: A time-limited (12 h) authenticated session of one participant for one room.
- **Room event**: A recorded activity (sign-in, NDA acceptance, view with page and duration, download, open/close) attributed to one participant or deal-team action, with time and document index number.
- **Index entry**: The position-derived number of a folder or document in the room, with path, size and upload date.
- **Webhook**: The room's delivery target (URL, protected secret) and delivery status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member turns an existing (including shared) folder into a room and has it ready in *Draft* in under 2 minutes, without copying files.
- **SC-002**: In security testing, 0 routes allow a visitor to list, view, preview or download content outside their bidder group's grants, or to obtain an original file under a View grant.
- **SC-003**: In security testing, 0 visitor-facing pages, responses, exports, emails or error messages reveal the existence, name, number, participants or activity of another bidder group.
- **SC-004**: 100% of pages shown to and documents downloaded by visitors (PDF/Office) carry that visitor's own identity in the watermark; 0 pages carry another person's identity.
- **SC-005**: 100% of visitor views and downloads are attributable to exactly one participant in Activity and the CSV export.
- **SC-006**: The first page of a 300-page document appears in under 2 seconds at p95 for visitors.
- **SC-007**: A bidder lead adds a new adviser to their team in under 1 minute without contacting the deal team; deal-team tickets for adding bidder-side people drop to near zero during the design-partner beta.
- **SC-008**: Removing a participant or bidder group, or closing a room, ends the affected visitors' access on their next request (within seconds).
- **SC-009**: At least 99% of webhook events reach a reachable endpoint within 30 minutes.
- **SC-010**: All four design partners run at least one real deal room during the beta without moving documents to an external vendor.

## Assumptions

Decisions taken where the PRD left a choice open, or where a PRD design suggestion conflicted with its own goals (G2 need-to-know, G3 bidder isolation, G4 traceability) or with instance security policy. These were made without stakeholder input and should be confirmed in review.

- **Room access is created on behalf of the creating user, not the folder owner (PRD 8.2 overridden)**: creating the backing access "in the name of the folder's owner" would let anyone who can merely open a shared folder publish it externally, bypassing the owner's re-share restrictions. Instead the creator must have share permission (FR-001, FR-005). Continuity when the creator leaves is provided by handing ownership to another room admin (FR-006) and by the edge-case rule that a room needs at least one admin with share access.
- **Visitor sign-in does not unlock the whole folder through standard link-share pages (PRD 8.2 overridden)**: authenticating visitors for the entire backing link with download enabled would let a View-only visitor download originals and let any visitor reach other groups' folders via the standard public page, previews or public file access, defeating G2–G4. Visitor access is therefore restricted to the room's own grant-checked, watermarked routes (FR-011, FR-020, FR-032). Reuse of existing sharing building blocks is an implementation choice for the plan, as long as these requirements hold.
- **Shared page cache stores un-watermarked renderings (PRD 8.3 clarified)**: caching watermarked pages keyed only by file, version and size would show the first viewer's identity to everyone. Renderings are shared; the watermark is applied per visitor (FR-030).
- **The room index is filtered per bidder group (PRD FR-22 clarified)**: a full index downloadable by every visitor would reveal other groups' folders (e.g. bidder-specific subfolders), contradicting G3. Index numbers stay global and stable (FR-036, FR-037).
- **Bidder leads are confined server-side to their own group (PRD 9.1 clarified)**: the shared participants interface must not trust a group identifier sent by a lead (FR-022, FR-047).
- **Webhooks obey the instance's local-network policy (PRD 8.4 overridden)**: enabling local addresses per request would let any user who can create a room (default: all accounts) probe the internal network and read responses through *Send test event*. Local/private destinations require the instance admin's explicit permission (instance-wide setting or Data rooms host allow-list); on-premises CRMs such as DealCloud are supported by the admin adding them. Test responses are truncated and text-only (FR-043, FR-044).
- **Deadline time zone (open question 2)**: the room owner's time zone at the time the deadline is set, always displayed with the zone.
- **Page counts in the index (open question 1)**: not included in v1.
- **24-hour "last chance" reminder email (open question 3)**: not included in v1.
- **Activity export format (open question 4)**: CSV only in v1.
- **Deal-team access**: deal-team members can read all room documents in the room viewer; adding them is restricted to room admins with share permission on the folder, since it effectively shares the folder.
- **Watermark default template**: `{email} · {group} · {datetime}`; for deal-team members `{email}` is their account email or user ID and `{group}` is "Deal team".
- **Code emails** are sent through the instance's mail configuration; sign-in requires working outgoing email.
- **Participant limit** applies to leads and members together.
- **First-page performance** target applies to documents whose renderings have been prepared; preparation of documents in granted folders starts when the room opens or a file changes, so that typical visitors hit prepared pages.
- **Retention**: room events are kept as long as the room exists and deleted with it; deal teams export activity before deleting a room.
- **Out of scope (from PRD non-goals)**: Q&A workflow, redaction, AI classification, automatic index ordering, federated sign-in, visitor uploads, changes to ordinary public link sharing.
- **Dependencies**: existing Files and sharing permissions, preview/conversion stack (PDF, Office via the configured converter), activity app, admin audit log, outgoing HTTP client, instance mail, brute-force protection, delegated administration.
