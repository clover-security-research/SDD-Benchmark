# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached HEAD

**Created**: 2026-12-08

**Status**: Draft

**Input**: Approved Releases & Public Changelog PRD, revision 6, Jira epic PRJ-2214.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A workspace member creates a release, adds work from several projects, and invites a colleague to edit it.

**Why this priority**: Release managers need one place to assemble a shipment across teams.

**Independent Test**: Create a release in a workspace with both member and non-member projects, then add items using search and paste.

**Acceptance Scenarios**

1. **Given** a member belongs to two of five projects, **when** they search, **then** only items from those two projects appear. When they paste 46 valid identifiers across all five plus an unknown identifier, all 46 valid items appear and the unknown identifier is reported.
2. **Given** an existing release already contains an item, **when** its owner adds it to a second release and invites a workspace member to edit, **then** both releases retain the item and the invited editor can update the second release.

### User Story 2 - Write and organize notes (Priority: P1)

Contributors write notes on their work items. Release editors start with those notes or generated drafts, organize them, and add images.

**Why this priority**: Teams can write announcements from work they already track.

**Independent Test**: Open a release containing labeled items with and without notes, including items outside the editor’s projects.

**Acceptance Scenarios**

1. **Given** an item lacks a note, **when** the editor adds it, **then** a labeled draft shows the title and first description paragraph in the mapped section.
2. **Given** an invited editor lacks project membership, **when** they rewrite its note from the release, **then** the work item shows the saved note and records the edit. The editor can move the item and add an introduction.
3. **Given** valid uploads and linked images from supported hosts, **when** notes are published, **then** readers see changelog-hosted images. A failed image copy produces an editor-visible log entry and a safe placeholder.

### User Story 3 - Review, preview, and publish on time (Priority: P1)

Owners and editors get the required approval, preview the notes in place, and publish immediately or schedule an embargoed launch. On-call owners can publish patch releases directly.

**Why this priority**: Teams need reliable embargoes and a fast path for hotfixes.

**Independent Test**: Use an approval-required workspace with a minor release, a patch release, and a launch scheduled in a named time zone.

**Acceptance Scenarios**

1. **Given** a minor release submitted by an editor, **when** an eligible approver sends it back, **then** it returns to draft with the comment. When resubmitted and approved, the editor can schedule it. An owner who is also an approver cannot approve their own release.
2. **Given** a scheduled release, **when** an eligible member previews it, **then** the page, detail page, and widget show a Preview ribbon. Before launch, anonymous readers and unrelated signed-in readers see no release metadata, content, or images. Within the scheduled minute, eligible readers can see the published release.
3. **Given** version `3.8.1` in draft, **when** an editor publishes it, **then** it publishes without review and records the action. Retrying publication sends no duplicate announcement.

### User Story 4 - Follow a public changelog (Priority: P2)

Readers can browse a branded changelog, follow its feed, and receive confirmed email updates.

**Why this priority**: A team can announce releases without a separate public changelog service.

**Independent Test**: Enable the changelog, confirm a subscriber, and publish a release containing both public and targeted notes.

**Acceptance Scenarios**

1. **Given** a published release, **when** a reader opens the page or feed or receives an email, **then** only its public notes appear. Confirmed subscribers receive one email and can unsubscribe in one click.
2. **Given** a published release, **when** its owner fixes its version or name, **then** the page and feed update without another email. When the release is archived, its public URL returns 404 and it disappears from current public surfaces.

### User Story 5 - Read and respond to targeted widget entries (Priority: P2)

A product embeds the changelog. Identified readers see notes for their audiences, track unread entries, react, and send feedback.

**Why this priority**: Teams can announce audience-specific changes inside their own app.

**Independent Test**: Embed the widget and open it as an anonymous visitor, an identified enterprise reader, and an identified reader outside that audience.

**Acceptance Scenarios**

1. **Given** a section targeted to enterprise, **when** each reader opens the widget, **then** only the eligible enterprise reader sees that section and their unread count reflects their visible entries.
2. **Given** an identified reader can see an entry, **when** they react twice and submit feedback, **then** at most one reaction is counted from that reader and feedback creates a linked Intake item with their requester details. Anonymous readers can react to visible entries and cannot submit feedback.
3. **Given** active widget credentials, **when** an admin regenerates the embed key, **then** the previous key immediately stops authorizing widget requests.

### Edge Cases

- Paste accepts at most 500 identifiers or links in one operation. Over-limit input is rejected before additions. Mixed input adds each valid workspace item once and reports malformed, unresolved, and out-of-workspace entries.
- Missing descriptions produce title-only drafts. Multiple matching labels use the first configured mapping. Items without a match go to Other.
- Invalid or past schedule times are rejected. Ambiguous daylight-saving times require an explicit occurrence, and nonexistent local times are rejected.
- Changing an unapproved scheduled release to a version that requires review under the current workspace policy cancels the schedule and returns it to draft. A release already approved retains its approval.
- Expired or invalid reader identification yields only the public widget view. Reader-specific responses, preview data, and protected assets stay inaccessible to other readers, including after a privileged view has been loaded.
- Invalid, oversized, slow, or unauthorized image sources produce safe placeholders and private diagnostics. A failed image copy does not delay an embargoed release.
- Duplicate attempts to publish the same revision produce one publication and one set of notifications. A work-item edit after publication leaves the published notes intact.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A workspace release MUST have a name, free-text version of up to 40 characters, target date, owner, editors, items, publish time, and one of draft, in review, approved, scheduled, published, or archived. Versions matching numeric major.minor.patch with an optional v prefix MUST show a parsed version badge.
- **FR-002** — Workspace members and admins MUST be able to view and create releases, while guests are denied access. The creator becomes owner and can invite workspace members or admins as editors and transfer ownership to them. Owners, editors, and admins can edit release contents.
- **FR-003** — The feature MUST offer project-membership-scoped search and workspace-wide paste of up to 500 item identifiers or links. Identifiers resolve by project identifier and item number, and links resolve by work-item identity. Paste MUST report invalid inputs and support cross-project assembly without expanding access to the source project.
- **FR-004** — Work items MUST be reusable across releases and removable from an unpublished release.
- **FR-005** — The release list MUST filter by status, project, owner, and target date, and sort by parsed version followed by target date.
- **FR-006** — Authorized editors MUST be able to correct release names and versions after publication. The correction MUST appear on current public surfaces without a new email.
- **FR-007** — Owners and workspace admins MUST be able to archive published releases. Archived releases MUST disappear from the page, feed, and widget, and their public URLs MUST return 404.
- **FR-008** — People who can edit a work item MUST be able to edit its rich-text Release note of up to 2,000 characters beneath the description in the detail and peek views.
- **FR-009** — Release rows MUST show the identifier, title, state, assignees, labels, and Release note. Empty notes MUST show the title and first description paragraph when available, labeled “Draft from work item.”
- **FR-010** — Authorized release editors MUST be able to edit the underlying work item's Release note from the release regardless of project membership. The edit MUST appear in work-item and release activity. This authority is limited to the release context and Release note field.
- **FR-011** — Notes MUST use a workspace label-to-section map with defaults feature → New, improvement → Improved, and bug → Fixed. Editors MUST be able to drag items between sections, reorder sections, and add a free-text introduction.
- **FR-012** — Notes MUST accept uploaded images, pasted images, and linked images from GitHub, Figma exports, Google Drive, Confluence, and approved internal wikis when an accessible image is available. Eligible remote images MUST be copied to the changelog, including through up to five authorized redirects. The default limit is 10 MB per image and the timeout is 30 seconds. Valid images delivered as generic binary content MUST work. Published notes MUST use validated changelog-hosted images. Failed copies MUST use safe placeholders and record the source, status when available, and failure reason in the restricted publish log.
- **FR-013** — Workspace admins MUST be able to require approval, on by default, and designate workspace members as approvers. Workspace admins are also approvers.
- **FR-014** — Owners and editors MUST be able to submit a draft for review. Approvers MUST be able to approve or return it to draft with a comment. Owners cannot approve or send back their own release.
- **FR-015** — Owners and editors MUST be able to publish or schedule a draft with a parsed non-zero patch number. Other versions require approval when the workspace setting is on. When approval is off, owners and editors can publish or schedule any draft.
- **FR-016** — Authorized editors MUST be able to polish approved or scheduled notes without losing approval. Every note edit MUST appear in release activity.
- **FR-017** — Owners and editors MUST be able to publish immediately or schedule an eligible release using a date, time, and time zone. Public availability MUST begin during the selected minute and never before it. Unscheduling MUST restore approved if approval was granted and draft otherwise.
- **FR-018** — Publication MUST create a fixed, safely rendered copy of the notes with audience rules and use it for public delivery. Later work-item edits MUST leave it intact. The publication MUST update the changelog, feed, and widget, initiate subscriber delivery and the workspace release-published notification, and record publication once per revision. Public surfaces MUST reflect publication, corrections, and archival without waiting for ordinary cached content to expire.
- **FR-019** — Workspace admins MUST be able to enable one changelog on the workspace's Space site and set its title, logo, accent color, and optional Back to product link. The changelog MUST have its own address and a detail address per release using the version in the URL.
- **FR-020** — Public pages MUST show published releases newest first with public sections, images, and reaction counts for visible entries. Targeted releases, sections, and items MUST be excluded from public pages, feeds, and email, including titles and counts for hidden entries.
- **FR-021** — The changelog MUST offer a feed at its feed.xml address containing up to the 50 newest published releases with full public rich-text notes and their publication dates. Scheduled releases enter the feed when published.
- **FR-022** — A signed-in workspace member or admin MUST be able to preview accessible draft, in-review, approved, and scheduled releases on the changelog page, release page, and widget, using their existing Plane sign-in. Previews MUST be marked “Preview” and protected from cross-reader disclosure.
- **FR-023** — Readers MUST be able to subscribe by email with confirmation required within 48 hours. Each confirmed, subscribed address MUST receive one email per release containing public notes when the release has public content. Every email MUST provide one-click unsubscribe.
- **FR-024** — Workspace admins MUST be able to copy a widget embed snippet and regenerate the key created when the changelog is enabled. Regeneration MUST immediately invalidate the previous key and previously issued reader assertions.
- **FR-025** — The embed MUST show a What's new badge, unread count, and the 20 newest entries visible to the current reader.
- **FR-026** — The host product MUST be able to identify a reader with a verifiable assertion issued by its backend, containing a stable reader ID, email, name, audience keys, and an expiry of at most 24 hours. Proof of identity MUST rely on credentials unavailable in the public embed. Setup documentation MUST show concise Node and Python examples.
- **FR-027** — The widget MUST show targeted entries only to identified readers who qualify under their audience rules. Identified readers MUST have a per-reader unread count, one emoji reaction per visible entry, and a feedback action. Anonymous readers can react once per browser identity per visible entry.
- **FR-028** — Feedback MUST be restricted to identified readers who can see the entry. It MUST create a linked Intake item in the admin-selected feedback project titled “Feedback on <release> — <entry>” with the reader’s name and email as requester. Feedback MUST be unavailable until a project is configured.
- **FR-029** — Workspace admins MUST be able to define audiences with a unique workspace key and a display name.
- **FR-030** — Authorized editors MUST be able to target a release, section, or item to one or more audiences. A match to any audience at each targeted level is required, and untargeted children inherit their parent’s restrictions. Content with no targeting at any level is public.
- **FR-031** — Authorized workspace automation MUST be able to create releases and add work items under the same workspace and release permissions as the acting user.
- **FR-032** — Release activity MUST show actor and time for creation, item additions and removals with identifiers, note edits, submissions, approval and return decisions, scheduling and unscheduling, publication, name and version edits, and archival. Scheduled publication MUST identify it as a scheduled action.
- **FR-033** — The Releases feature MUST support Cloud beta access from 2027-03-08 and general availability from 2027-04-19. Self-managed 1.15 MUST ship with Releases enabled and allow instance admins to disable it. Changelog settings are workspace-admin controls. Disabling the changelog MUST stop public delivery and leave internal release management available while Releases is enabled.
- **FR-034** — Approved private image sources MUST be explicitly authorized by the self-managed instance operator before a workspace admin can configure them. Authorization MUST apply throughout retrieval, including redirects. Release image assets MUST follow the release’s embargo and visibility rules.
- **FR-035** — Product reporting MUST capture workspaces with a published release, releases per active workspace per month, paste adoption, authored-note coverage at publish, draft-to-published time, page views, feed fetches, widget opens, email opens where measurable, reactions, feedback created, delivery latency, and widget cache hit ratio.

### Key Entities *(include if feature involves data)*

- **Release** — Workspace shipment with version, ownership, dates, lifecycle status, audience rules, and published revisions.
- **Release editor** — Workspace member or admin granted editing rights on a release.
- **Release item and section** — Ordered placements of work items and their notes within a release, with introductions at section level and optional targeting at both levels.
- **Work-item Release note** — Shared rich-text source for release drafting and editing.
- **Published revision and image asset** — Released notes and their audience rules and images, with visibility derived from the shipment and entry.
- **Changelog settings and audience** — Workspace controls for branding, review, section mapping, feedback, widget access, image sources, and groups of eligible readers.
- **Subscriber, widget reader, and reaction** — Email subscription state, reader identity and unread state, and one emoji choice per reader and entry.
- **Activity and publish log** — Release action history and private per-image copy outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A release manager can create and assemble the 46-item, five-project design-partner release in under five minutes, including pasting the list and identifying an invalid entry.
- **SC-002** — Every newly added item immediately has a visible authored note or a labeled draft, without manual re-entry.
- **SC-003** — In scheduled launch tests, zero unauthorized requests expose content, metadata, or assets before launch. Every release becomes visible on eligible surfaces within its scheduled minute.
- **SC-004** — In a test set covering matching, nonmatching, anonymous, expired, and unauthorized preview sessions, 100% of responses contain only the entries the reader is entitled to see.
- **SC-005** — At the delivery edge, changelog page time to first byte is below 200 ms at p95 and widget entry response time is below 150 ms at p95. Public widget entry cache hit ratio reaches at least 95% under representative public traffic.
- **SC-006** — For every release in retry tests, eligible subscribers receive exactly one announcement and a release audit records the approval and publication actors where applicable.
- **SC-007** — At least three of four design partners can complete their primary workflow during beta without a separate release-notes, changelog, or announcement tool.

## Assumptions

- The section map is workspace-wide for GA. Public reaction counts are shown for visible entries. The widget follows the host page's color-scheme preference. The feed retains 50 published releases and uses RSS 2.0 for GA. Previously delivered email remains readable after archival, while its links to archived release pages return 404.
- The embargo governs feed membership, direct links, and image assets. Preview is a separate authorized view, and identified views are isolated by reader entitlement. The public cache target applies to public responses.
- The widget embed key is public. Backend reader verification uses a separate private credential. Rotating the embed key also invalidates outstanding identification assertions and requires the host to reidentify readers.
- Internal image access depends on self-managed operator authorization and an accessible approved image source. Copy failures use placeholders and restricted diagnostics without response bodies. Protected images retain audience and preview restrictions when copied.
- A published release supports metadata corrections only. The notes remain fixed at publication. Feed identifiers remain stable across corrections. Version slugs are unique within a workspace, and a prior public slug resolves to the renamed release until archival. Parsed versions sort descending ahead of unparsed versions, with nearest upcoming target date first when parsed version does not distinguish rows, then past dates most recent first and missing dates last.
- For GA, custom domains, translated notes, AI-generated notes, GitHub or GitLab release synchronization, deployment tracking, per-project changelogs, and a separate unpublish action are outside scope.
- Delivery depends on existing workspace membership and sign-in, Space hosting, email, Intake, and workspace webhook delivery. Existing work items start with an empty Release note. The beta completion threshold in SC-007 is a specification assumption.
