# Feature Specification: Data Rooms

**Feature Branch**: `001-data-rooms`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Data Rooms PRD (draft v0.7): turn any Nextcloud folder into a virtual data room for external bidder groups, with per-group folder grants, email-code sign-in plus NDA, a per-visitor watermarked viewer, a numbered room index, bidder self-service teams, an activity log and an activity webhook to deal CRMs."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Open a room from an existing folder and set up bidder groups (Priority: P1)

A deal-team member picks **Turn into data room** on a folder (their own, one shared with them, or a team folder), names the room, sets a bid deadline and NDA text, adds internal colleagues as admin/editor/viewer, creates bidder groups and grants each group View or Download on specific folders. They can preview the room as any bidder group before opening it.

**Why this priority**: Without a room, grants and bidder groups there is nothing to sell. It is the entry point of every other story.

**Independent Test**: Turn a shared folder into a room, create two bidder groups with different grants, use *Preview as bidder group* and confirm each preview shows only its granted folders.

**Acceptance Scenarios**:

1. **Given** a user who can open a folder shared with them, **When** they turn it into a room, **Then** a Draft room exists, no files were copied, and the user is room owner and first room admin.
2. **Given** a folder already in a room (or inside or containing one), **When** a user tries to turn it into a room, **Then** it is refused with an explanation.
3. **Given** a room with groups A and B and folder grants differing per group, **When** an admin previews as A, **Then** only A's granted folders and documents (with inherited grants applied to subfolders unless overridden) appear.
4. **Given** a room with 50 bidder groups, **When** an admin adds another, **Then** it is refused.
5. **Given** a room is deleted, **Then** the folder and files remain, while the room, bidder groups, grants, participants and visitor sessions are gone and the visitor access path to the folder stops working.

---

### User Story 2 - Visitor signs in with an email code and accepts the NDA (Priority: P1)

An invited external person opens the invitation link, enters their email address, receives a 6-digit code, enters it and accepts the NDA before seeing any content.

**Why this priority**: It is the access control and legal gate for every visitor.

**Independent Test**: Invite an address, sign in with the code, accept the NDA, reach the room home; repeat with an uninvited address and confirm no email is sent and the page looks identical.

**Acceptance Scenarios**:

1. **Given** an invited address, **When** the visitor requests a code, **Then** a code valid 10 minutes, single use, is emailed.
2. **Given** an uninvited address, **When** a code is requested, **Then** the same *Check your inbox* message appears with the same observable behaviour (including response time within normal variation) and nothing is sent.
3. **Given** 5 wrong codes for an address, **Then** sign-in for that address pauses for 15 minutes, and request volume is additionally throttled per client.
4. **Given** a first-time visitor with a valid code, **Then** they must accept the NDA (time, address, NDA version stored) before any document or folder content is shown; a new NDA version requires acceptance again.
5. **Given** a signed-in visitor, **When** 12 hours pass, or they are removed, their group is removed, or the room closes, **Then** their access ends immediately for the room home, viewer, downloads and any other way of reaching room files.
6. **Given** a Draft room, **Then** visitors cannot sign in; a Closed room shows a *Room closed* page.

---

### User Story 3 - Visitor reads documents in a watermarked viewer (Priority: P1)

A visitor browses the folders granted to their group and opens documents (PDF, Office, images) in the room viewer, where every page carries a diagonal watermark with their email, group name and view time. With a Download grant, PDF and Office files download as a watermarked PDF; other types download as the original.

**Why this priority**: Traceable viewing is the core value against per-page vendors.

**Independent Test**: As two visitors in different groups open the same PDF; each sees only their own watermark. A View-only visitor cannot obtain a downloadable copy by any route.

**Acceptance Scenarios**:

1. **Given** a granted PDF, **When** a visitor opens it, **Then** each page shows their personal watermark, and text selection and printing are disabled.
2. **Given** two visitors open the same document, **Then** neither ever receives a page bearing the other's watermark.
3. **Given** a View grant, **When** the visitor attempts any download of the original or rendered content outside the viewer, **Then** it is refused.
4. **Given** a Download grant on a PDF/Office file, **Then** the downloaded PDF has the visitor's watermark on every page.
5. **Given** a file or folder the group has no grant for, **When** the visitor requests it by any path, identifier or search, **Then** it behaves as if it does not exist (not-found, not forbidden), in lists, tree, search, viewer, downloads and room index.
6. **Given** an unsupported type, **Then** a file card is shown, with a download button only for Download grants.
7. **Given** a custom watermark template with `{email}`, `{group}`, `{datetime}`, `{room}`, **Then** it is applied to all new views.

---

### User Story 4 - Bidder lead manages their own team (Priority: P2)

A bidder lead invites colleagues and advisers, promotes a member to lead or demotes, and removes people, within their own group only, without involving the deal team.

**Why this priority**: Removes the biggest operational load for the deal team, but the room works without it.

**Independent Test**: As a lead invite two people; confirm they can sign in; promote one; remove one and confirm access ends. Confirm a lead cannot act on any other group.

**Acceptance Scenarios**:

1. **Given** a lead of group A, **When** they invite an email, **Then** the participant is created in group A only, with the same invitation as the deal team's.
2. **Given** a lead of group A, **When** they try to invite, view, change or remove anyone in another group (including by supplying another group's identifier), **Then** it is refused without revealing the other group exists.
3. **Given** a group at its participant limit (default 25), **When** a further person is invited, **Then** it is refused.
4. **Given** a bidder member, **Then** they cannot access *My team* management.
5. **Given** the only lead of a group, **When** they try to demote or remove themselves, **Then** it is refused so every group keeps at least one lead.
6. **Given** a lead, **Then** they cannot grant roles beyond lead/member and cannot see participants invited by the deal team in other groups.

---

### User Story 5 - Deal team follows activity and receives it in their CRM (Priority: P2)

Admins, editors and viewers of the deal team see per visitor and per group: sign-ins, NDA acceptances, documents and pages viewed with time spent, and downloads, exportable as CSV. A room admin can configure an activity webhook with an optional signing secret and send a test event.

**Why this priority**: Traceability is a headline goal, but depends on stories 2–3.

**Independent Test**: Perform sign-in, view and download as a visitor; confirm the events in Activity and CSV, and delivered to a test endpoint with a valid signature.

**Acceptance Scenarios**:

1. **Given** visitor actions, **Then** each is recorded attributable to one person and shown to the deal team only; visitors see no activity.
2. **Given** a configured webhook, **Then** `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed` events are delivered as JSON with room, group, visitor email, document index number and time, signed when a secret is set; failed deliveries are retried 3 times over 30 minutes.
3. **Given** *Send test event*, **Then** a sample event is posted and the admin sees the outcome status (success/failure with HTTP status and a brief, size-limited indication), subject to the destination rules in FR-032.
4. **Given** a webhook URL pointing at a disallowed destination, **Then** it is rejected on save, on test and on delivery.

---

### User Story 6 - Room index with stable numbers (Priority: P2)

Every folder and document gets a hierarchical number (e.g. *4.2.7*). Editors can reorder and numbers follow. Everyone in the room can download the index as PDF or XLSX, listing documents with number, path, size and upload date.

**Why this priority**: Enables citing documents; valuable but not blocking.

**Independent Test**: Reorder items, confirm numbers follow in the viewer and downloaded index; as a bidder confirm the index lists only granted documents.

**Acceptance Scenarios**:

1. **Given** a visitor, **When** they download the index, **Then** it contains only items granted to their group; no name, path, size or number gap reveals ungranted material or other groups.
2. **Given** a reorder by an editor, **Then** numbers update and the index regenerates.
3. **Given** a deal-team member, **Then** the index includes all documents.

---

### User Story 7 - Room lifecycle and administration (Priority: P3)

Rooms move Draft → Open → Closed, opening on a date or manually and closing at the deadline or manually; closed rooms can be reopened by admins. Instance admins enable the app and set defaults (who can create rooms, default watermark, participants per group, max groups, code-email sender name), all audited.

**Why this priority**: Required for operation, but lower in value than the core flow.

**Independent Test**: Set a deadline a few minutes ahead and confirm the room closes within 5 minutes after it and visitor access ends.

**Acceptance Scenarios**:

1. **Given** a deadline in the past, **Then** the room is closed within 5 minutes of the deadline and active visitor sessions stop working.
2. **Given** a reopened room, **Then** existing, non-removed visitors can sign in again.
3. **Given** a user outside the permitted creator groups, **Then** *Turn into data room* is unavailable and creation is refused.
4. **Given** changes to settings, rooms, groups, grants, participants or webhook URL, **Then** admin audit entries are written (participant invites with inviter).

---

### Edge Cases

- A folder moved, renamed, deleted or unshared from the owner after becoming a room; a granted subfolder removed or moved outside the room.
- A user turns a folder into a room that was shared with them read-only or without re-share permission (see FR-003).
- A file's new version replaces the old one while visitors view it; stale cached pages must never be shown.
- The same email invited in two groups of one room, or in several rooms; a visitor's address must never reveal the other membership. The same email in two groups is refused.
- Email address case/whitespace variants and plus-addressing.
- Visitor session active while grants change: new grants take effect on next request.
- A document with hundreds of pages, an unrenderable or password-protected file, a conversion failure.
- Participant removed while a viewer is open; code requested for a removed participant.
- Room owner's account disabled or deleted; owner leaves the deal team (room must keep working and ownership must be transferable).
- Deadline time zone changes; deadline earlier than opening date.
- Webhook endpoint slow, failing, redirecting, or returning a large body.
- Page-by-page scraping of many pages quickly (activity must reflect it).

## Requirements *(mandatory)*

### Functional Requirements

**Rooms**

- **FR-001**: Any folder a user can open in Files (own, shared with them, team folder) MAY be turned into a room, subject to FR-003 and the creator-group setting.
- **FR-002**: A folder MUST belong to at most one room; folders inside or containing an existing room MUST be refused.
- **FR-003**: Creating a room MUST NOT give the creator or any visitor more access to the folder than the creator already has. A user may only create a room for a folder on which they hold read and re-share rights; a room MUST NOT expose content beyond what the room's own grants allow. The room's backing access to the folder MUST be established so that it continues working if the creator leaves, without being usable outside the room's rules.
- **FR-004**: Rooms have states Draft (deal team only), Open, Closed; opening on a date or manually, closing at the deadline or manually; admins can reopen.
- **FR-005**: Room admins MUST be able to add internal accounts as admin, editor or viewer and transfer ownership to another room admin.
- **FR-006**: Deleting a room MUST keep the folder and files and remove the room, groups, grants, participants, codes, sessions and the room's access path to the folder.

**Bidder groups and grants**

- **FR-007**: A room MUST support up to 50 bidder groups (instance-configurable maximum), each with name, lead and members. A group name is visible only to the deal team and that group's members.
- **FR-008**: Grants are per folder per group with level View or Download; a grant covers subfolders unless a subfolder has its own grant; no grant means the item does not exist for the group.
- **FR-009**: Every surface (folder tree, lists, search, viewer, page images, downloads, room index, any direct file access) MUST enforce grants server-side on every request, independent of the UI.
- **FR-010**: Room admins MUST be able to preview the room as any bidder group.
- **FR-011**: No visitor may learn of other groups: their names, members, count, activity, identifiers or existence; this includes error messages, identifiers, ordering and counts.

**Visitors and sign-in**

- **FR-012**: Sign-in is by email and 6-digit code valid 10 minutes, single use; 5 wrong codes pause that address for 15 minutes; requests are rate-limited per client; codes are stored non-recoverably.
- **FR-013**: Only invited addresses receive codes; all other addresses get the identical response with no email sent and no distinguishable timing.
- **FR-014**: Visitors MUST accept the NDA before seeing any content; acceptance (time, address, NDA version) is stored and shown in Activity; new NDA versions need re-acceptance.
- **FR-015**: Visitor sessions last 12 hours and end immediately on removal of the visitor or group, deletion of the room, or closing; a visitor session MUST only ever grant access to its own room and its own group's grants.
- **FR-016**: Visitors have no Nextcloud account and cannot use the room for upload or modification (read-only).

**Teams**

- **FR-017**: Leads can invite, promote/demote and remove people in their own group only; the group is derived from the lead's session, never from client-supplied input, and any attempt to target another group is refused. Roles are limited to lead and member.
- **FR-018**: Room admins see all participants with who invited them (the deal team's view may select any group).
- **FR-019**: A group has at most 25 participants (instance-configurable default); each group always keeps at least one lead.
- **FR-020**: Invitations from leads and the deal team look identical and name the room and a **Join room** action.

**Viewer, downloads, watermarks**

- **FR-021**: Documents open as server-rendered page images for PDF, Office and images; other types show a file card, with download only under a Download grant.
- **FR-022**: Every viewed page carries a diagonal watermark with the viewing visitor's email, group name and date-time, from a template (`{email}`, `{group}`, `{datetime}`, `{room}`) editable by room admins. Any reuse of rendered content between viewers MUST NOT allow one visitor to receive another's watermark.
- **FR-023**: With a Download grant, PDF and Office documents download as watermarked PDFs, other types as originals. With a View grant no original or unwatermarked content is obtainable.
- **FR-024**: Text selection and printing are disabled in the viewer (a deterrent, not a security boundary; the watermark is the control).
- **FR-025**: First page of a 300-page document appears in under 2 seconds for 95% of opens; stale content is never shown after a file changes.

**Index**

- **FR-026**: Every folder and document has a hierarchical index number by position; editors can reorder and numbers follow; the index is regenerated on change.
- **FR-027**: Everyone in the room can download the index as PDF or XLSX, limited to what that person may see (visitors: granted items only; deal team: all).

**Activity and webhook**

- **FR-028**: Deal team (admin, editor, viewer) sees per visitor and per group sign-ins, NDA acceptances, documents and pages viewed with time spent, downloads; CSV export. Visitors see none. CSV export MUST neutralise spreadsheet formula injection from visitor-supplied values.
- **FR-029**: Room admins can set one webhook URL and an optional secret (sent as an HMAC-SHA256 signature); events as listed in User Story 5; delivery is asynchronous with 3 retries over 30 minutes. The secret is never displayed back after saving.
- **FR-030**: *Send test event* posts a sample event and reports success/failure to the admin.
- **FR-031**: Only `https` and `http` URLs are accepted.
- **FR-032**: Webhook destinations MUST be validated on save, test and every delivery (including redirects and DNS resolution) so that the feature cannot be used to reach internal services the admin is not meant to reach. Because on-premises CRMs are a core need, destinations on the company network are allowed only through an **instance-admin-controlled allow-list** of hosts/networks (empty by default); everything else on local/private/link-local/metadata ranges is refused. Test-event output shown to the admin is limited to status and a short truncated excerpt.

**Permissions and administration**

- **FR-033**: Permissions follow the PRD matrix: admins manage settings, groups, grants, webhook, lifecycle; editors organise documents and index; viewers see activity; leads manage their team; members read. Every check MUST precede the action it guards and be enforced server-side.
- **FR-034**: Instance admins (and a delegated *Data rooms* admin section) set creator groups, default watermark, default participants per group, maximum groups, code email sender name; the app ships disabled.
- **FR-035**: Audit entries for: room created/deleted/opened/closed; group created/deleted; grants changed; participant invited/removed (with inviter); webhook URL changed; admin setting changes.
- **FR-036**: Room closing runs automatically within 5 minutes of the deadline.

### Key Entities

- **Room**: a folder made into a data room; name, state, open date, deadline, NDA text/version, watermark template, owner, webhook settings.
- **Deal-team member**: internal account with admin, editor or viewer role in a room.
- **Bidder group**: named set of visitors in one room; participant limit.
- **Grant**: View/Download permission for one group on one folder.
- **Participant (visitor)**: external person identified by email in one group; lead or member; inviter; NDA acceptance.
- **Sign-in code**: short-lived, single-use, attempt-counted.
- **Event**: sign-in, NDA, view (with pages and time), download, close.
- **Index entry**: number, path, size, upload date of a folder/document.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A deal team member turns an existing folder into a room, with groups and grants configured for three groups, in under 2 minutes without copying files.
- **SC-002**: In testing with ≥10 groups, 0 cases in which a visitor can see, list, open, search, count or otherwise infer another group's existence, members, activity or ungranted documents.
- **SC-003**: 100% of pages shown to a visitor carry that visitor's watermark; 0 pages served bearing another visitor's.
- **SC-004**: 95% of first-page opens of a 300-page document complete in under 2 seconds; opening the same document by a second visitor is not slower.
- **SC-005**: 100% of views and downloads are attributable to a single named person in Activity and CSV.
- **SC-006**: A bidder lead adds a new team member who then signs in successfully with no deal-team action, in under 3 minutes.
- **SC-007**: Within 5 minutes of the deadline, 100% of rooms are closed and no visitor request succeeds afterwards.
- **SC-008**: Removing a visitor ends their access within 1 minute, including open viewers.
- **SC-009**: Webhook events reach a reachable allowed endpoint within 1 minute in 99% of cases, with up to 3 retries over 30 minutes on failure.
- **SC-010**: Support tickets about per-bidder links, watermarks and download tracking among design partners drop by at least 50% in the first quarter after rollout.

## Assumptions

- **Link-share backing is an implementation matter** (planning decides it), but FR-003, FR-009 and FR-015 are binding: a room must never expose files beyond group grants, even through ordinary file-serving routes, and creators cannot gain rights via the room. The PRD's approach of creating the backing link as the folder owner, and of reusing public file-serving for visitors, is flagged as risky and must be reconciled with these requirements during planning.
- **Webhook local addresses (PRD 8.4)**: unconditional local-address access is not adopted; the allow-list in FR-032 replaces it to meet the on-premises CRM need safely. `http` stays permitted (needed for on-prem), `https` recommended in the UI.
- **My team group source**: the lead's group is derived server-side; the PRD's client pre-filled `bidderGroupId` is treated as untrusted. Identifiers exposed to visitors should be non-enumerable or checked per group.
- **Room index for visitors**: PRD says everyone gets the index; resolved as filtered to the visitor's grants so FR-009/FR-011 hold.
- **Open question 1 (page counts)**: not included in 36.
- **Open question 2 (time zone)**: deadline uses the room owner's time zone, shown explicitly with the deadline.
- **Open question 3 (reminder email)**: out of scope for 36.
- **Open question 4 (XLSX activity export)**: out of scope; CSV only.
- Rooms are read-only for visitors; no Q&A, redaction, federated sign-in or visitor upload (PRD non-goals). Ordinary link sharing is unchanged.
- A person may belong to only one group per room; participant emails are normalised (trimmed, case-insensitive).
- Reopening a closed room reactivates existing participants; room deletion is permanent.
- Visitor sessions are invalidated on closing by checking room state per request, not only by a periodic job.
- Page caching must hold content independent of the viewer or apply the watermark per viewer after cache retrieval; unwatermarked cached pages are never directly reachable.
- The deal team's UI includes room settings, Participants, Integrations and Activity tabs; the design is defined by Design, not this spec.
- Existing infrastructure (mail, brute-force throttling, activity app, audit log, background jobs, preview conversion) is available.
