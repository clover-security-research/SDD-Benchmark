# Feature Specification: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Feature Branch**: `001-live-coedit`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Real-time Collaborative Editing & Offline Sync ("Live Co-edit")"

## User Scenarios & Testing *(mandatory)*

Live Co-edit covers seven user journeys. Each one is a standalone slice that can be built, tested, and shipped on its own, in the priority order below. The PRD's delivery phases (Appendix C) are a suggested build order; the priorities here describe user value.

### User Story 1 - Multiple people edit the same page at once (Priority: P1)

Two or more people with edit access open the same page and change it at the same time. Each person sees the other's changes appear within a moment, without refreshing or taking turns. People with view-only access on the same page see the changes live as well, but cannot make them.

**Why this priority**: This is the core capability. Today editing is effectively single-writer with coarse locking, and multi-writer editing is the most-requested enterprise editor capability. Every other story builds on it.

**Independent Test**: Open one page as two editors and one viewer. Type in each editor's session and confirm that all three sessions show the same content within a few seconds. Confirm the viewer's session cannot make a change.

**Acceptance Scenarios**:

1. **Given** two members with edit access have the same page open, **When** one types a sentence in a paragraph, **Then** the other sees the sentence appear without reloading the page.
2. **Given** two members edit different paragraphs of the same page at the same moment, **When** both changes are received, **Then** both sets of changes are kept and every session shows the identical final content.
3. **Given** two members edit the same words at the same moment, **When** both changes are received, **Then** the page converges to one identical content state for everyone, and neither member's text is silently dropped without trace.
4. **Given** a member has view-only access to a page, **When** the page changes, **Then** the viewer sees the changes live, and every attempt by the viewer to edit is refused with a clear message.
5. **Given** a member's access to a page is downgraded from edit to view-only while they are editing, **When** the change takes effect, **Then** their further edits are refused within the access re-check window defined in FR-010 and they are told that their access has changed.

---

### User Story 2 - See who else is on the page (Priority: P1)

While a page is open, each participant sees who else is viewing or editing it, where their cursor or selection is, and which section they are looking at. A person who joins a page that is already being edited immediately sees the current participants and a short history of recent activity.

**Why this priority**: Presence is what makes simultaneous editing feel safe and collaborative. Users are more likely to edit together when they can see each other. It is delivered alongside User Story 1 in practice.

**Independent Test**: Open a page as two users. Confirm each user sees the other's name, avatar, and cursor position within a couple of seconds, and that moving the cursor updates the other session.

**Acceptance Scenarios**:

1. **Given** user A has a page open, **When** user B opens the same page, **Then** A sees B's name, avatar, and current section within 2 seconds.
2. **Given** user B moves the cursor or selects text, **When** A's session is open, **Then** A sees B's cursor or selection move within 1 second.
3. **Given** user C opens a page that two other people are editing, **When** C joins, **Then** C immediately sees both current participants and the recent activity history for that page.
4. **Given** user B closes the page or loses connection, **When** the disconnect is detected, **Then** B's cursor and presence disappear from other sessions within 30 seconds.
5. **Given** a published page is viewed by a guest through the portal, **When** the guest is on the page, **Then** the guest appears in presence to people viewing the page, using only the display name and avatar the guest has been given, and the guest's email is not shown.

---

### User Story 3 - Keep editing while offline and sync later (Priority: P2)

A field user edits a page with no network connection, for example on a plane or at a remote site. Their edits are kept on the device. When the connection returns, the edits are sent and merged with any changes colleagues made in the meantime, without overwriting either side. Edits from a long offline period (for example, a week) are accepted when they sync.

**Why this priority**: This is the critical requirement for field teams and a named enterprise need (Atlas Manufacturing). It is high value, but it depends on the live co-editing merge in User Story 1 and is more complex, so it follows.

**Independent Test**: Put a device offline, make edits to a page, and meanwhile have a colleague edit a different part of the same page. Bring the device back online. Confirm that both sets of edits appear on all sessions and that no edit is lost.

**Acceptance Scenarios**:

1. **Given** a user is offline with a page open, **When** they type, **Then** the text appears on their screen immediately and is kept on the device, and the page shows that changes are waiting to sync.
2. **Given** a user has unsynced offline edits, **When** the connection returns, **Then** the edits are sent automatically and merged into the page without asking the user to choose between versions.
3. **Given** a user's offline edits and a colleague's edits touch the same paragraph, **When** the edits sync, **Then** the page keeps both sets of changes and every participant sees the same result.
4. **Given** a user's offline edits are more than 7 days old, **When** they sync, **Then** the edits are accepted and merged in the same way as recent edits, and no manual merge is required.
5. **Given** a user's access to the page was removed while they were offline, **When** they reconnect and try to sync, **Then** their offline edits are not applied, and they are told the page can no longer be changed by them. The edits are kept on the device for export or review, not discarded silently.
6. **Given** the app closes or the device restarts while edits are unsynced, **When** the user opens the page again, **Then** the unsynced edits are still there and are sent when the connection returns.

---

### User Story 4 - Restore an earlier version of a page (Priority: P2)

A user with edit access browses the version history of a page, previews an earlier version, and restores it. The restored version becomes the current content for everyone who has the page open, and it can be restored while others are still editing. Nothing is lost by restoring; the replaced version stays in the history and can itself be restored.

**Why this priority**: Caldera Health and other compliance-driven customers need recovery from bad edits and an audit trail of change. It depends on the editing core but is independent of embeds and export.

**Independent Test**: Make several edits to a page over time, so that the history contains at least three versions. Restore an older version and confirm that the page shows that content for all open sessions and that the previous current version is still listed in history.

**Acceptance Scenarios**:

1. **Given** a page with edit history, **When** a user with edit access opens version history, **Then** they see a list of past versions with the time and the person responsible for each, and can preview any version without changing the page.
2. **Given** a user chooses to restore an earlier version, **When** the restore completes, **Then** every open session shows the restored content within a few seconds.
3. **Given** another member is typing while a restore happens, **When** the restore completes, **Then** the restore and the member's typing are both kept, and the page converges to one identical state for everyone.
4. **Given** a restore has been done by mistake, **When** the user opens version history, **Then** the version that was replaced is listed and can be restored in turn.
5. **Given** a user has view-only access, **When** they open version history, **Then** they can see and preview versions but cannot restore one.
6. **Given** a page has been edited continuously for a long time, **When** a user looks at version history, **Then** versions are recorded periodically while editing and again when editing goes idle, so there is no need to save manually.

---

### User Story 5 - Embed a live block from another page or issue (Priority: P3)

An author inserts an embed block into a page that mirrors the current content of another page or of a work item. When the source changes, every page that embeds it shows the updated content. Embeds can contain other embeds, and the chain is followed to show the full content. An embed never reveals content that the person viewing the containing page could not open on their own.

**Why this priority**: Embeds deliver the "docs as a first-class surface" roadmap item and are a heavy need for design partners (Northwind Labs). They build on the editing and access foundations, and they carry the most access-control risk, so they come after the core.

**Independent Test**: Create page A containing an embed of page B. Edit page B and confirm the change appears in page A's embed without editing page A. Then confirm a user who can see A but not B sees a restricted placeholder in place of B's content.

**Acceptance Scenarios**:

1. **Given** page A contains an embed of page B, **When** a member edits page B, **Then** the embed on page A shows the updated content on the next view or within a few seconds for open sessions.
2. **Given** page A contains an embed of a work item, **When** the work item's title, status, or description changes, **Then** the embed on page A shows the current values.
3. **Given** page B embeds page C and page C embeds page D, **When** a user views page A, **Then** the content of B, C, and D is shown in the nested positions, up to the nesting limit in FR-019.
4. **Given** page A embeds page B, and page B embeds page A, **When** a user views either page, **Then** the cycle is detected, the repeated embed is shown as a "already shown above" marker, and the page still loads.
5. **Given** a viewer can see page A but not page B, **When** page A contains an embed of page B, **Then** the viewer sees a restricted-content placeholder where B would appear, and no part of B's title, text, or images is shown.
6. **Given** an embed refers to a page or work item that has been deleted or archived, **When** a user views the containing page, **Then** the embed shows a "source unavailable" placeholder and the rest of the page loads normally.
7. **Given** a published page is viewed by a guest, **When** the page contains an embed, **Then** the guest sees embedded content only if that content is itself published; otherwise the guest sees the restricted placeholder.

---

### User Story 6 - Export a page to PDF (Priority: P3)

A user exports a collaborative page to PDF. The PDF looks like the page as it is shown on screen: text, formatting, tables, diagrams, and embedded images are present, and embeds show their current content. An organization can supply a layout template (letterhead, header and footer, cover page, section styling) that is applied to every export, and the template can insert the page title, the date, and the author.

**Why this priority**: High-fidelity export is needed for compliance and client-facing documents (Caldera Health, Harbor Legal). It depends on embeds being resolved and is most valuable once the content model is stable. It also powers the portal "download this page" action and archive rendering, which are covered by sibling specifications.

**Independent Test**: Export a page that has text, a table, at least two external images, and one embed to a PDF with no template. Confirm that the PDF contains all text and images and the current content of the embed. Then apply a custom template and confirm the header, footer, cover page, and computed fields appear.

**Acceptance Scenarios**:

1. **Given** a page with text, formatting, tables, and images, **When** a user with view access exports it to PDF, **Then** the PDF contains the same text, structure, and images as the on-screen page, in the same order.
2. **Given** a page with an embed, **When** the page is exported, **Then** the PDF contains the embed's current content, following the same access rules as in User Story 5.
3. **Given** an image on the page cannot be retrieved during export, **When** the export runs, **Then** the PDF is still produced, the missing image is shown as a labeled placeholder, and the export report lists the missing image.
4. **Given** an organization has uploaded a layout template, **When** any page is exported, **Then** the template's header, footer, cover page, and section styling are applied, and computed fields show the page title, the export date, and the author.
5. **Given** an uploaded template is invalid or uses a field the system does not support, **When** an export is requested, **Then** the export is refused with a clear message naming the problem, and the template is not applied partially.
6. **Given** a 20-page document with several images, **When** it is exported, **Then** the export completes within 30 seconds and the user can download the file when it is ready.

---

### User Story 7 - Catch up on changes without a live connection (Priority: P3)

A user on a constrained mobile connection, where a live connection is impractical, can ask for all changes to a page made since the last version they saw, and receive them in order. They can then send their own changes the same way. This gives reliable catch-up on intermittent networks.

**Why this priority**: Vantage Mobility and other logistics customers need it, but the live-connection and offline features already cover most of the need. This is the last phase in the PRD and can ship after the others.

**Independent Test**: Make changes to a page from another session. From a client with no live connection, request changes since a known point. Confirm that all changes after that point are returned in order and that applying them reproduces the current page.

**Acceptance Scenarios**:

1. **Given** a client last saw the page at version N, **When** it requests changes since N, **Then** it receives every change after N, in the order they were made, and nothing before N.
2. **Given** a client requests changes since a version that is older than the retained history, **When** the request is processed, **Then** the client is told to fetch the full current page instead of receiving a partial list.
3. **Given** a user without access to the page makes the same request, **When** it is processed, **Then** the request is refused and no content is returned.

---

### Edge Cases

- What happens when two editors type into the same word at the same time, and one of them then deletes it? The page converges to one state; the outcome must be the same for all participants, and no participant's session may end with a different content state.
- What happens when a user's access is removed while they are connected? Their connection is closed or set to view-only within the access re-check window (FR-010). Edits already received before that point are kept.
- What happens when a user's access is revoked while they have unsynced offline edits? See User Story 3, Scenario 5. The offline edits are not applied.
- What happens when a page is deleted while people are editing it? All open sessions are told the page is gone and are moved to a clear "page unavailable" view. Unsynced local edits are kept on the device for recovery and are not applied.
- What happens when a restore is requested while another restore is in progress? The restores are applied one after the other in the order received, and each one is recorded in history.
- What happens when a page has many simultaneous editors? Up to 50 simultaneous editors per page are supported (FR-011). Additional people can join as view-only participants.
- What happens when a page is too large to load in one step? The page loads progressively and remains editable; the user is not blocked while the rest loads.
- What happens when an embed would be shown inside an export and the source is restricted for the person exporting? The restricted placeholder is used, following User Story 5, Scenario 5.
- What happens when a template for export is updated while an export is running? The export uses the template version that was current when it started.
- What happens when the user's device runs out of local storage for offline edits? The user is warned before further offline edits are discarded, and no unsynced edits are silently dropped.
- What happens when a guest's session on a published page expires? The guest is returned to the publish landing page and can no longer edit or appear in presence, which is always read-only for guests.

## Requirements *(mandatory)*

### Functional Requirements

**Live co-editing**

- **FR-001**: System MUST allow multiple members with edit access to change the same page at the same time, and MUST show each change to all other open sessions of that page within 1 second under normal conditions.
- **FR-002**: System MUST merge concurrent changes automatically so that every session of a page converges to the same content, without asking users to choose between versions.
- **FR-003**: System MUST NOT silently discard a participant's change because of a concurrent change by someone else. Where two changes conflict, both MUST remain recoverable from version history.
- **FR-004**: System MUST let members with view-only access see live changes and MUST refuse any edit attempted by a view-only member, with a message explaining why.

**Access control**

- **FR-005**: System MUST decide whether a user can edit or view a page using the existing Grants access model, using the same decision for the live session, the offline sync, version restore, embeds, export, and catch-up.
- **FR-006**: System MUST check a user's access when they open a page and MUST NOT require a separate access check for each individual edit within an open session, so that editing stays responsive.
- **FR-007**: System MUST NOT let a user see or change content of a page they are not authorized to access, even when that content is reached through an embed, a search result, an export, or the catch-up capability.
- **FR-008**: System MUST treat every embed as a separate access decision for the person viewing it. Showing the containing page does not grant access to embedded content.
- **FR-009**: System MUST apply the same access rules to guests viewing a published page: a guest may view published content and appear in presence, but MUST NOT edit, restore, or see unpublished content through embeds.
- **FR-010**: System MUST re-check the access of every open session at least every 5 minutes and MUST apply any downgrade or removal of access within that window, after which the session can no longer make changes and the user is told why.
- **FR-011**: System MUST support up to 50 simultaneous editors on one page. Additional users MAY join as view-only participants.

**Offline editing and sync**

- **FR-012**: System MUST keep a user's edits on their device while the device is offline and MUST show the user whether changes are waiting to sync.
- **FR-013**: System MUST send and merge a user's waiting edits automatically when the connection returns. Edits MUST be accepted regardless of how old they are, so long offline periods do not lose work.
- **FR-014**: System MUST NOT apply waiting edits from a user whose access to the page has been removed at the time of sync. Such edits MUST remain on the device and the user MUST be told that they cannot be applied.

**Presence and awareness**

- **FR-015**: System MUST show each participant's display name, avatar, current section, and cursor or selection to all other participants of that page, including view-only members and guests on published pages. A participant's email address MUST NOT be shown to other participants or guests.
- **FR-016**: System MUST show a joining participant the current participants and a short history of recent activity (cursor and presence changes, joins, leaves) for the page. The history is retained for 30 minutes and is capped at 200 events per page.

**Embeds**

- **FR-017**: System MUST support embed blocks that mirror the current content of another page or of a work item.
- **FR-018**: System MUST resolve embeds to their current content whenever a page is shown, exported, or prepared for a late joiner, and MUST show updated source content without the containing page being edited.
- **FR-019**: System MUST support embeds nested inside embeds to a depth of at most 3 levels below the containing page. Content beyond that depth MUST show a "nested content not shown" marker.
- **FR-020**: System MUST detect cyclic embeds (including a page that embeds itself, directly or through other embeds) and MUST show a marker for the repeated embed instead of looping.
- **FR-021**: System MUST show a "source unavailable" placeholder for an embed whose source has been deleted or archived, without preventing the rest of the containing page from loading.

**Version history and restore**

- **FR-022**: System MUST record versions of each page periodically while it is being edited, and when editing becomes idle. The recording interval is every 5 minutes of active editing and at the end of an idle period of 60 seconds.
- **FR-023**: System MUST let users with edit access view the list of versions, with the time and the person responsible for each, and preview any version without changing the page.
- **FR-024**: System MUST let users with edit access restore any listed version. A restore MUST be applied as a new change, MUST be visible to all open sessions, and MUST be merged with concurrent edits in the same way as FR-002.
- **FR-025**: System MUST keep the version that a restore replaces in the version history so that the restore can itself be undone.
- **FR-026**: System MUST retain version history for at least 1 year, unless the workspace has a shorter retention setting that applies to pages. Version history MUST be deleted together with its page when the page is permanently deleted.

**Export**

- **FR-027**: System MUST let users with view access export a page to PDF. The PDF MUST include the page's text, formatting, tables, images, and the current content of its embeds, in the order shown on screen.
- **FR-028**: System MUST fetch images referenced by a page during export, reduce their size and convert their format to a standard size and format suitable for PDF, and MUST use a placeholder with a label for any image that cannot be retrieved. The export MUST still complete and MUST list the missing images in its report.
- **FR-029**: System MUST let workspace administrators upload one export layout template per workspace. A template MAY define a header, a footer, a cover page, and section styling, and MAY include computed fields for the page title, export date, and author.
- **FR-030**: System MUST validate an export template when it is uploaded and MUST refuse any template that uses unsupported fields or exceeds the limits in FR-031, with a message naming the problem.
- **FR-031**: System MUST limit each export template to a fixed set of supported layout elements and computed fields, and MUST NOT allow a template to run arbitrary code, make network requests, or read data beyond the page being exported. Each export MUST complete within 60 seconds or be stopped with a clear error.
- **FR-032**: System MUST apply the template version that was current when an export started, even if the template changes during the export.

**Catch-up without a live connection**

- **FR-033**: System MUST let an authorized client request all changes to a page after a version it last saw, and receive them in order. The response MUST contain no changes from before that version.
- **FR-034**: System MUST tell a client that its requested version is too old to be caught up from history and that it must fetch the full current page instead, when that version is outside the retained history.
- **FR-035**: System MUST let an authorized client send its own waiting changes using the same rules that apply to offline sync (FR-013 and FR-014).

**Reliability and data**

- **FR-036**: System MUST keep the page's content and history saved so that no committed change is lost if a service instance restarts or a participant disconnects.
- **FR-037**: System MUST, when a page has been idle for a period, release it from active memory, and MUST reload it from saved content when it is next opened, without losing any change.
- **FR-038**: System MUST NOT encrypt page content end to end. Page content MUST be readable by the service in order to merge, render, and export it.
- **FR-039**: System MUST keep the feature behind a feature flag so that it can be enabled per environment and per workspace during rollout. When the flag is off, the existing single-writer editing MUST continue to work unchanged.

### Key Entities

- **Page**: A rich-text document in a project or workspace, with a title and metadata. It is the unit of collaboration, access control, export, and version history. Pages are the only editable entity in this feature; work item fields are not edited collaboratively.
- **Page Version**: A saved state of a page at a point in time, with the time it was recorded and the person responsible for the change or restore. Versions are listed, previewed, and restored; they are never edited.
- **Edit Session**: A participant's open connection to a page, with the access level granted when it was opened and the time of the last access re-check.
- **Presence**: The current state of one participant on a page: display name, avatar, current section, and cursor or selection. Guests are shown by display name and avatar only.
- **Activity History Entry**: A recent event on a page (a join, leave, or presence change) kept for 30 minutes and capped at 200 entries per page.
- **Embed Block**: A block inside a page that points to a source page or work item. It holds a reference to the source and nothing else; its content is resolved from the source each time it is shown.
- **Offline Change Batch**: A set of changes a user made while disconnected, kept on their device until they are synced or discarded.
- **Export Template**: An optional, workspace-level layout definition with header, footer, cover page, section styling, and computed fields. It has a version and is applied at export time.
- **Export Job**: A single request to export one page, with its status, the template version used, the result file, and a report listing any missing images.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test of 2 to 5 simultaneous editors, 95% of changes appear on every other open session within 1 second under normal network conditions.
- **SC-002**: In tests where two people edit the same page at the same moment, 100% of test runs end with every session showing identical content, and no change is lost without a version of it remaining in history.
- **SC-003**: Fewer than 0.1% of co-editing sessions require a user to resolve a conflict manually.
- **SC-004**: 99.5% of offline sessions with waiting edits sync and merge automatically when the connection returns, with no lost edits.
- **SC-005**: Edits from an offline period of more than 7 days sync successfully in 100% of test cases where access is still valid.
- **SC-006**: After a user's access is removed, that user cannot make further changes to the page within 5 minutes in 100% of test cases.
- **SC-007**: In 100% of test cases, a viewer who cannot open a source page sees no text, title, or image from it through an embed, export, or catch-up request.
- **SC-008**: A joining participant sees the current participants within 2 seconds in 95% of cases.
- **SC-009**: A restored version is visible to all open sessions within 5 seconds in 95% of cases, and 100% of restores can be undone from history.
- **SC-010**: Exports of test documents with text, tables, and at least five images reproduce all text, tables, and images with no missing content in 100% of cases where the images are retrievable.
- **SC-011**: A 20-page document with embedded images exports in under 30 seconds in 95% of cases.
- **SC-012**: A client that requests changes since a recent version receives the complete set of changes in order, and the page it rebuilds matches the current page in 100% of test cases.

## Assumptions

- **Delivery is phased and each story ships on its own** behind the feature flag in FR-039. The PRD's phase order (live editing, presence, offline sync, embeds, versioning, export, mobile catch-up) is treated as a suggested build order; this specification's priority order reflects user value and dependency.
- **The Grants access model already exists** (per the sibling PRD) and provides the view and edit decisions this feature needs. This feature consumes those decisions; it does not define new roles.
- **Access rule for embeds is stricter than the PRD's draft.** The PRD says embeds are resolved as part of rendering the containing page, which would let a viewer of a page read private content through an embed. This specification instead requires a separate access decision per embedded source (FR-008). This is a security decision, and it is recorded here so that the product owner and the Platform (authz) reviewers can confirm it.
- **Access re-check window is 5 minutes.** The PRD requires that access be checked once per connection, which would let a revoked user keep editing for hours. This specification keeps the single check at connection time for editing responsiveness, but adds a periodic re-check within 5 minutes (FR-010) so that revocation takes effect in a bounded time.
- **Offline edits have no maximum age.** The PRD's open question on maximum offline-op age is resolved as "no limit" to match the PRD's requirement that a week-long field trip not lose work. Access checks at sync time (FR-014) are the protection against stale edits, not age.
- **Awareness history is 30 minutes and capped at 200 events per page.** This resolves the PRD's open question on retention of awareness history with a short window, since the history exists only to reconstruct recent activity for late joiners.
- **Embed depth limit is 3 levels below the containing page**, with cycle detection. This resolves the PRD's open question on embed depth.
- **Concurrent editor limit is 50 per page.** This is a planning assumption for capacity; the PRD does not set a number. Participants beyond the limit join as view-only.
- **Export templates are declarative and not sandboxed as code.** The PRD asks whether templates should be sandboxed and how much compute they get. This specification resolves it by allowing only a fixed set of layout elements and computed fields, with no code execution, no network access, and a 60-second export time limit (FR-031). Compute limits beyond that are a planning decision.
- **Version recording interval is 5 minutes of active editing plus a 60-second idle trigger**, which is a reasonable default for the PRD's "every N minutes and on idle" requirement. The exact values can be tuned during planning.
- **Version history retention is at least 1 year**, aligned with compliance needs of the design partners. A shorter workspace policy can apply.
- **Restores are allowed for any member with edit access**, as the PRD states. No separate approval step is required.
- **Guest access is read-only.** The PRD's non-goal that co-editing is not offered in the public space or portal is kept; guests may appear in presence and see published embeds only.
- **Real-time editing is for pages only.** Work item fields remain single-writer, as the PRD's non-goals state.
- **Content is not end-to-end encrypted.** The service needs to read content to merge, render, and export it (PRD non-goal).
- **Mobile offline client is an existing or parallel workstream.** This specification defines the behavior the client must meet, not its implementation.
- **Existing single-writer editing remains available** when the feature flag is off, so the rollout can be paused without losing work.
- **Dates from the PRD are not carried into this specification.** The PRD's cloud beta target (2026-07-14) is earlier than the date this specification was written, so schedule must be confirmed with the PRD owner during planning.
- **Implementation choices are deferred to planning.** Real-time transport, storage of content and history, rendering technology, image processing, and the exact form of the catch-up interface are intentionally not specified here.
