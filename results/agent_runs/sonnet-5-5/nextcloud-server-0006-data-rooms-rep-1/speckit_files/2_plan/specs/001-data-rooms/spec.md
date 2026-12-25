# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Data Rooms (draft v0.7). Turn any Nextcloud folder into a virtual data room for outside bidders: bidder groups with per-folder grants, email-code sign-in and NDA acceptance, watermarked viewer and downloads, a numbered room index, bidder-led team management, activity reporting and an activity webhook to the deal CRM. Targeted at Nextcloud 36, new bundled app `datarooms`."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing deal folder and separate bidders (Priority: P1)

A deal-team member opens a folder they can already see in Files (their own, shared with them, or a team folder), turns it into a data room, names it, sets a bid deadline and NDA text, adds colleagues to the deal team, creates bidder groups and decides per folder which group may see it and at which level (View or Download). They can preview the room as any bidder group before opening it.

**Why this priority**: Without rooms and per-group grants there is nothing to sell. Bidder separation is "the first thing every seller asks" and is the core of the value proposition.

**Independent Test**: Create a room from a shared folder, create two bidder groups with different grants, use *Preview as bidder group* for each and confirm each sees only its granted folders and documents and no trace of the other group.

**Acceptance Scenarios**:

1. **Given** a user who can open a folder shared with them and who is allowed to share it, **When** they choose *Turn into data room* and supply a name and deadline, **Then** a room in *Draft* state exists for that folder, the user is its owner and first room admin, and no files were copied.
2. **Given** a folder already belonging to a room, or lying inside or containing a room folder, **When** a user tries to turn it into a room, **Then** the request is refused with a clear explanation.
3. **Given** a user who can only read a folder and may not share it, **When** they try to turn it into a room, **Then** the request is refused.
4. **Given** grants *1 Corporate* = Download for groups A, B and *4 Contracts* = View for group A only, **When** a member of group B browses, searches or requests any document in *4 Contracts*, **Then** the folder, its documents, and their names do not appear and any direct request for them fails as if they did not exist.
5. **Given** a grant on a folder, **When** a subfolder has no grant of its own, **Then** it inherits the parent's grant; **When** the subfolder has its own grant, **Then** that grant wins (including a lower level).
6. **Given** a room admin deletes the room, **When** deletion completes, **Then** the folder and files are untouched, while the room, groups, grants, participants and visitor sessions are gone and no access path to the folder for visitors remains.
7. **Given** a room in *Draft*, **When** anyone who is not on the deal team tries to enter, **Then** they cannot reach any content.

---

### User Story 2 - Visitor signs in with an email code, accepts the NDA and reads watermarked documents (Priority: P1)

An invited bidder clicks *Join room* in the invitation email, enters their email address, receives a 6-digit code, enters it, accepts the NDA, and lands on a room home showing only what their group may see. Documents open in a viewer showing page images, each carrying a diagonal watermark with the visitor's identity. Where they have a Download grant, PDF and Office documents download as watermarked PDFs.

**Why this priority**: This is how every external person gets in and what makes views traceable (G4). Without it the room is unusable and unsafe.

**Independent Test**: Invite one address, sign in with the code, accept the NDA, open a PDF and download another, and confirm watermark content on viewer pages and the downloaded file.

**Acceptance Scenarios**:

1. **Given** an invited address, **When** the visitor requests a code, **Then** a 6-digit code is emailed, valid for 10 minutes and usable once.
2. **Given** an address that was not invited, **When** it requests a code, **Then** the page shows the identical *Check your inbox* message, nothing is sent, and the response cannot be distinguished from the invited case by content or noticeably by timing.
3. **Given** 5 wrong codes for an address, **When** a further attempt is made, **Then** sign-in for that address is paused for 15 minutes (even with the correct code), and repeated requests are also rate limited per client.
4. **Given** a first-time visitor who has signed in, **When** they try to open any document before accepting the NDA, **Then** access is withheld until acceptance; acceptance records time, address and NDA version.
5. **Given** the NDA text changes to a new version, **When** a visitor returns, **Then** they must accept again before reading.
6. **Given** a signed-in visitor, **When** they try to reach, by any route (room home, viewer, previews, direct file links, file-transfer endpoints, search, index), a document or folder their group has no grant for, or download a document with only a View grant, **Then** it is refused. Grants are enforced on every route, not only in the room home.
7. **Given** a room whose underlying sharing mechanism has a public address, **When** someone without a completed sign-in and NDA acceptance opens that address by any route, **Then** they get no content.
8. **Given** a visitor viewing a document, **When** pages are shown, **Then** every page carries a diagonal watermark built from the room's template (email, group name, date and time of viewing, room name) with that visitor's own values, and a page rendered for one visitor is never shown to another.
9. **Given** a document type that cannot be rendered (not PDF, Office or image), **When** the visitor opens it, **Then** they see a file card and, with a Download grant, a download button; the original file is downloaded.
10. **Given** a visitor session older than 12 hours, **When** they make any request, **Then** they must sign in again.
11. **Given** a visitor removed from the room, their group deleted, or the room closed, **When** they make their next request (even with a live session), **Then** access is refused.
12. **Given** the room viewer, **Then** text selection and the browser print dialog are disabled (a deterrent only, not a guarantee against capture).

---

### User Story 3 - Bidder lead manages their own team (Priority: P2)

A bidder lead opens *My team*, invites colleagues and advisers, promotes a member to lead (or back), and removes people, without involving the deal team. Invitation emails look the same as those sent by the deal team. The deal team sees all participants with who invited them.

**Why this priority**: Removes the biggest support burden (every adviser addition becoming a ticket), but the room is usable without it.

**Independent Test**: As a lead, invite two people and a third, promote one, remove one; confirm each can or cannot sign in accordingly, and the deal team's participants list shows the inviter.

**Acceptance Scenarios**:

1. **Given** a bidder lead, **When** they invite an address, **Then** the invitee becomes a member of the lead's own group only, regardless of any group value the client sends.
2. **Given** a bidder lead, **When** they list, change or remove participants, **Then** only participants of their own group are visible or modifiable; identifiers of participants or groups elsewhere in the room, even if guessed, give no access and no information.
3. **Given** a bidder member (not lead), **When** they attempt any team management action, **Then** it is refused.
4. **Given** a group has reached its participant limit (default 25), **When** anyone tries to add another, **Then** it is refused with the reason.
5. **Given** a lead invites an address that already belongs to another group of the same room, **When** the invite is processed, **Then** the lead learns nothing about the other group, and no cross-group membership is created.
6. **Given** a lead demotes or removes themselves or the last remaining lead, **Then** the group is never left without a lead unless the deal team does so.
7. **Given** a room admin, **When** they open *Participants*, **Then** they see every participant across all groups, their role and who invited them, and can invite, change roles and remove for any group.

---

### User Story 4 - Deal team follows activity, feeds the CRM and closes the room (Priority: P2)

The deal team sees per bidder group and per visitor: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, and can export these as CSV. A room admin configures one activity webhook (URL, optional shared secret), tests it, and receives events in the deal CRM. The room closes automatically at the deadline or manually, and can be reopened.

**Why this priority**: Traceability (G4) and CRM integration are key selling points, but a room can run without them on day one.

**Independent Test**: Perform sign-in, view and download as a visitor; confirm the activity list, CSV and a received webhook call with a valid signature; then pass the deadline and confirm visitors see *Room closed*.

**Acceptance Scenarios**:

1. **Given** visitor actions, **When** a deal-team member opens Activity, **Then** they see sign-ins, NDA acceptances, views (document, pages, time spent) and downloads, each attributable to one person and group; visitors see no activity at all.
2. **Given** activity containing values like `=HYPERLINK(...)` in an email address or name, **When** exported as CSV, **Then** spreadsheet applications will not execute them as formulas.
3. **Given** a configured webhook, **When** `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` or `room.closed` happens, **Then** a JSON event with room, bidder group, visitor email, document index number and time is delivered, signed with HMAC-SHA256 if a secret is set, retried up to 3 times over 30 minutes on failure.
4. **Given** *Send test event*, **When** pressed, **Then** a sample event is sent and the admin sees the HTTP status and response (truncated to a safe size) so they can fix field mappings.
5. **Given** a webhook URL pointing to a host on the company's own network, **When** an instance administrator has permitted internal destinations, **Then** delivery works; **When** they have not (default), **Then** saving or testing such a URL is refused with an explanation. Internal destinations, loopback and cloud-metadata addresses are never reachable by default.
6. **Given** a deadline passes, **When** within 5 minutes, **Then** the room becomes *Closed*, active sessions end, visitors see a *Room closed* page, and a `room.closed` event is emitted.
7. **Given** a closed room, **When** a room admin reopens it, **Then** existing participants can sign in again.
8. **Given** a room admin uses *Preview as bidder group*, **When** they browse, **Then** they see exactly that group's view, and nothing is recorded as that group's visitor activity.

---

### User Story 5 - Room index with citable numbers (Priority: P3)

Every folder and document gets an index number from its position (e.g. *4.2.7*). Editors can reorder and numbers follow. Everyone in the room can download the index as PDF or XLSX to cite documents by number.

**Why this priority**: Valuable for professional use and citation, but secondary to access control and viewing.

**Independent Test**: Reorder two documents as an editor; confirm numbers update and the exported index of a bidder lists only that bidder's documents.

**Acceptance Scenarios**:

1. **Given** a room, **When** an editor reorders items, **Then** numbers follow the new order and the index is regenerated.
2. **Given** a bidder, **When** they view or download the index, **Then** it lists only folders and documents their group may see, with index number, path, size and upload date, and nothing from which the existence, number, names or grants of other groups' content can be inferred.
3. **Given** a deal-team member, **When** they download the index, **Then** it lists every document, with downloads available as PDF and XLSX.

---

### Edge Cases

- A file in the room is replaced by a new version: cached renderings of the old version are never served, and new views show the new content.
- A granted document is deleted, moved or renamed in the folder: the room stays consistent, grants follow the item where reasonable and never widen access.
- A new folder is added under a granted folder: it inherits the grant; a new folder under an ungranted folder stays invisible.
- The room owner leaves or is disabled: the room keeps working, ownership can be handed to another room admin.
- The same email is invited to two groups of one room: not allowed (see assumptions), so sign-in always resolves to one group.
- A visitor requests codes repeatedly to harass an invitee or lock them out: requests are rate limited per client and address; the pause for wrong codes does not lock out the invited address from *requesting* new codes indefinitely beyond the stated pause.
- Folder owned by a team folder or other non-personal owner, or on storage that cannot be shared: room creation either works with the same guarantees or is refused with a clear reason.
- A 300-page document opened by 40 bidders at once.
- Document that cannot be converted (corrupt, password-protected, too large): the visitor sees a clear failure state; no original content leaks.
- Deadline time zone differs between owner and viewers: the deadline is shown with its time zone.
- Webhook endpoint down for longer than 30 minutes: events are dropped after the third retry and the failure is visible to room admins.
- A room is closed or deleted while a download is in progress.

## Requirements *(mandatory)*

### Functional Requirements

**Rooms**

- **FR-001**: Any folder a user can open in Files, including their own, shared with them and team folders, MUST be convertible into a data room by a user who is permitted to create rooms and who holds sharing rights on that folder. Files MUST NOT be copied.
- **FR-002**: A folder MUST belong to at most one room, and rooms MUST NOT be nested (a folder inside or containing a room folder is refused).
- **FR-003**: Rooms MUST have states *Draft* (deal team only), *Open* and *Closed*. They open on a set date or manually and close at the bid deadline or manually. Room admins can reopen a closed room.
- **FR-004**: Room owners and admins MUST be able to add internal accounts to the deal team as admin, editor or viewer and hand ownership to another room admin. Deal-team roles MUST NOT grant any file permission the account does not already have in Files.
- **FR-005**: Deleting a room MUST keep the folder and files and remove the room, its groups, grants, participants, codes and sessions, and every public access path created for it.
- **FR-006**: The room's access MUST NOT depend on the room owner remaining in the deal team or at the company.
- **FR-007**: Creating a room MUST NOT give anyone more access to the folder than the creator was entitled to, and MUST respect restrictions on the folder (for example a received share that forbids resharing or downloads).

**Bidder groups and grants**

- **FR-008**: A room MUST support up to 50 bidder groups (instance-configurable), each with a name (visible only to the deal team and that group), a lead and members.
- **FR-009**: Grants MUST be set per folder and per group with level View (viewer only) or Download (viewer and download). A grant covers subfolders unless a subfolder has its own grant. No grant means the folder does not exist for that group.
- **FR-010**: Each group MUST see only its granted folders and documents in the folder tree, document lists, search, index and any direct request. No screen, message, count, error or export visible to a bidder may reveal other groups, their members, their activity, or how many groups exist.
- **FR-011**: Room admins MUST be able to preview the room as any bidder group without creating visitor activity.
- **FR-012**: Every room and object identifier accepted by the system (rooms, groups, participants, files) MUST be authorised against the caller's role and room on every request; knowing or guessing an identifier MUST NOT grant access or reveal existence.

**Visitors and sign-in**

- **FR-013**: Visitors (no Nextcloud account) MUST sign in with their email address and a 6-digit single-use code valid for 10 minutes. After 5 wrong codes for an address, sign-in for it pauses for 15 minutes. All attempts are subject to rate limiting.
- **FR-014**: Only invited addresses receive codes; all other addresses MUST receive the same *Check your inbox* page, with nothing sent. Codes MUST NOT be stored or logged in recoverable form.
- **FR-015**: Visitors MUST accept the room's NDA before any document is accessible; acceptance (time, address, NDA version) is stored and shown in Activity; a new NDA version requires new acceptance.
- **FR-016**: Visitor sessions MUST last at most 12 hours. Removing a visitor, deleting their group or closing the room MUST end access at their next request.
- **FR-017**: The room MUST be unreachable for anyone who has not completed sign-in and NDA acceptance, through every route into the underlying files, not just the room's own pages.

**Teams**

- **FR-018**: Bidder leads MUST be able to invite people (into their own group only), promote members to lead or demote them, and remove people. Invitation emails are the same whether sent by a lead or the deal team.
- **FR-019**: Leads and members MUST NOT see or affect any other group; members MUST NOT manage the team. The group a lead invites into MUST be determined by the server from the lead's identity, never from client-supplied input.
- **FR-020**: Room admins MUST see all participants with their inviter. A group MUST have at most 25 participants (instance default, configurable) and MUST always keep at least one lead when changes are made by a lead.
- **FR-021**: An email address MUST belong to at most one group per room.

**Viewer, downloads, watermarks**

- **FR-022**: Documents MUST open in a room viewer as server-rendered page images for PDF, Office documents and images; other types show a file card, plus a download button with a Download grant.
- **FR-023**: Every page MUST carry a diagonal watermark with the viewing visitor's email, group name and viewing date/time, from a template the deal team can change (placeholders `{email}`, `{group}`, `{datetime}`, `{room}`). Watermarks MUST be applied per viewer; shared or cached renderings MUST NOT contain any visitor's identity and MUST NOT be served without a prior permission check.
- **FR-024**: With a Download grant, PDF and Office documents MUST download as a PDF with the same watermark on every page; other types download unchanged. Without a Download grant no downloadable copy may be obtained by any route.
- **FR-025**: Text selection and printing from the room viewer MUST be disabled.
- **FR-026**: Rendering MUST be reused across visitors so the first page of a 300-page document is shown in under 2 seconds (p95), and stale renderings of replaced files MUST be removed.

**Index**

- **FR-027**: Every folder and document MUST have an index number from its position; editors can reorder and numbers follow.
- **FR-028**: The index (index number, path, size, upload date) MUST be regenerated on each change and be downloadable as PDF and XLSX by everyone in the room, each seeing only what they may see (FR-010). Index numbers shown to a bidder MUST NOT reveal the existence or number of other groups' content.

**Activity and integrations**

- **FR-029**: The deal team (admins, editors, viewers) MUST see per visitor and per group: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads; export as CSV with spreadsheet formula injection neutralised. Visitors see none of it.
- **FR-030**: A room admin MUST be able to configure one webhook (URL, optional secret used for an HMAC-SHA256 signature header) for `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`, including room, group, visitor email, document index number and time. The secret MUST NOT be readable after being saved.
- **FR-031**: Webhook deliveries MUST be queued, retried 3 times over 30 minutes, and not delay visitors. *Send test event* MUST show HTTP status and a size-limited response.
- **FR-032**: Webhook URLs MUST accept `http` and `https`. Destinations on internal or private networks MUST be refused unless an instance administrator has explicitly allowed them; loopback, link-local and cloud-metadata addresses MUST remain refused. The same applies to redirects and to the test event.

**Administration, audit, permissions**

- **FR-033**: The feature MUST ship disabled. Instance admins and holders of a delegated *Data rooms* admin section MUST be able to set who can create rooms (default all accounts), default watermark template, default participants per group (25), maximum groups per room (50), the code email sender name and whether internal webhook destinations are allowed; changes are written to the audit log.
- **FR-034**: Room created/deleted/opened/closed, group created/deleted, grants changed, participant invited/removed (with inviter) and webhook URL changed MUST be written to the audit log, never including secrets or codes.
- **FR-035**: Room permissions MUST follow this matrix. Admin: everything. Editor: organise documents and index order, see activity, read everything. Viewer: see activity, read everything. Lead: manage own team, read and download granted documents, download own index. Member: read and download granted documents, download own index. Only admins manage settings, groups, grants, webhook, open/close/delete.

### Key Entities

- **Room**: A folder in a lifecycle (Draft/Open/Closed) with name, owner, opening date, bid deadline with time zone, NDA text and version, watermark template and at most one webhook.
- **Deal-team member**: An internal account with a room role (admin, editor, viewer).
- **Bidder group**: A named set of external participants with its own grants and participant limit; its existence is hidden from other groups.
- **Grant**: Permission of one group on one folder (View or Download), inherited by subfolders unless overridden.
- **Participant (visitor)**: An external person identified by email, belonging to one group as lead or member, with inviter and NDA acceptance record.
- **Sign-in code**: A short-lived, single-use proof of control of an email address with an attempt counter.
- **Room event**: A recorded sign-in, NDA acceptance, view (document, page, duration), download or closure, tied to one participant.
- **Index entry**: A document or folder with its number, path, size and upload date.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal-team member can turn an existing folder into a room, with name and deadline, in under 2 minutes without copying any file.
- **SC-002**: In a room with at least 3 groups, an access-control test suite probing every visitor-reachable route with documents and folders outside the group's grants and with View-only documents finds 0 successful accesses and 0 responses that reveal other groups.
- **SC-003**: 100% of pages shown to or downloaded by a visitor carry that visitor's watermark; 0 pages carry another visitor's identity.
- **SC-004**: The first page of a 300-page document is visible in under 2 seconds for 95% of opens, including with 40 bidders opening the same document.
- **SC-005**: 100% of views and downloads are attributable in Activity to exactly one named person and group.
- **SC-006**: A bidder lead can add a new adviser in under 1 minute without contacting the deal team, and support tickets for adding bidder participants drop to near zero for design partners.
- **SC-007**: Removed visitors, deleted groups and closed rooms lose access within the next request, and deadline-based closing completes within 5 minutes of the deadline in 100% of cases.
- **SC-008**: Webhook events reach a reachable endpoint within 1 minute in 99% of cases, and unreachable endpoints are retried per the schedule.
- **SC-009**: Design partners can run a real sale (6-10 bidder groups) without issuing any ordinary public link.
- **SC-010**: Within the beta, the share of lost or delayed deals tagged for data rooms and design-partner use of external vendor rooms for documents already in Nextcloud decreases, as tracked by the product team.

## Assumptions

- **Scope**: Excluded from this release: Q&A workflow, redaction, AI classification and automatic ordering, federated bidders, visitor uploads, and any change to ordinary public links.
- **Open question 1 (page counts in the index)**: Not included in this release because regeneration cost on very large rooms is unquantified.
- **Open question 2 (deadline time zone)**: The deadline is stored with an explicit time zone, defaulting to the room owner's; it is shown to everyone with that zone.
- **Open question 3 (24-hour reminder email)**: Not included in this release.
- **Open question 4 (XLSX activity export)**: CSV only in this release.
- **Room creation rights**: Creating a room requires being allowed to create rooms and having sharing rights on the folder; a user with read-only access cannot create one. This closes a route where someone could expose a folder they could not otherwise share.
- **Public access path**: The PRD's design reuses an ordinary link share. The reviewed concern is that such a link is by itself an open door to the whole folder. This specification requires that it never serves content without sign-in and NDA acceptance (FR-017) and never bypasses per-group grants or View-only (FR-009, FR-010, FR-024). How this is achieved is a planning decision.
- **Rendering cache**: The PRD caches finished, watermarked pages for reuse by all visitors. That would show one bidder's email to another and conflict with G3/G4. The assumption is that only unwatermarked renderings may be shared, and watermarks applied per viewer.
- **Index numbering and bidder separation**: Numbers shown to bidders are computed over what their group can see so gaps never reveal other groups' content. The deal team's activity, exports and webhook events carry the room-wide number, and the group-visible number where relevant.
- **Webhook network access**: The PRD enables internal destinations for all rooms. Because any account may create a room by default, that would let arbitrary users probe the internal network and read responses. Internal destinations are therefore an explicit instance-administrator opt-in, off by default, which on-premises partners (Hanseatic, Albis) switch on. Plain `http` is allowed as the PRD requires; admins are told it is unencrypted.
- **Email uniqueness**: An address can only be in one group per room, so sign-in resolves to a single group. A lead inviting an address already used elsewhere gets a neutral failure; the deal team can resolve it.
- **Sign-in lockout**: Lockout is per address and temporary as specified; it can be triggered by third parties, which is accepted, mitigated by per-client rate limiting, and visible in Activity.
- **Deal-team access to files**: Deal-team roles only control room features; accounts still need file access in Files to organise documents.
- **Team folders and non-personal owners**: Rooms from team folders are supported if the same guarantees can be met; otherwise creation is refused with a reason (finalised at planning).
- **Viewer protections**: Disabling selection and print is a deterrent; screen capture cannot be prevented, which is why watermarks are mandatory.
- **Dependencies**: Existing Nextcloud capabilities for sharing, public pages and viewer, file previews (Office conversion requires the converter be installed; if absent, Office documents fall back to the file card), activity, audit log, email and outbound HTTP.
- **Personal data**: Visitor emails and activity are personal data processed on behalf of the deal team; room deletion removes the room's visitor data.
