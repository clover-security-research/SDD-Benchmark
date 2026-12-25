# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached checkout · feature directory `001-releases-changelog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: Approved PRD rev 6, PRJ-2214. Teams assemble releases across projects, review notes in Plane and announce the right content to each reader from one workspace changelog.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

Sam manages a Web release spanning five projects and belongs to two. Sam creates Web 3.8.0, sets its target date and invites Priya to edit.

**Why this priority**: A manager can replace the release spreadsheet without joining every contributing project.

**Independent Test**: Assemble a release using a five-project fixture and compare its item list with the source spreadsheet.

**Acceptance Scenarios**:

1. **Given** Sam's project memberships, **when** Sam opens the picker, **then** only items from those two projects appear.
2. **Given** 46 distinct valid workspace references plus an unknown reference and a repeated link, **when** Sam pastes them, **then** 46 rows appear once each and Sam can identify and correct the unresolved reference.
3. **Given** Priya's invitation, **when** Priya removes an item shared with a backport release, **then** the backport still contains it.

### User Story 2 - Draft and polish notes (Priority: P1)

Engineers write notes while working. Priya starts with their words or an immediate draft, arranges sections and adds screenshots.

**Why this priority**: Each linked item produces usable starting text without transcription.

**Independent Test**: Seed a release with a labeled item with a note and an unlabeled item without one. Open its editor as Priya.

**Acceptance Scenarios**:

1. **Given** those items, **when** Priya opens the editor, **then** the first note appears under its mapped heading and the second appears under Other with its draft label.
2. **Given** an included item outside Priya's project memberships, **when** Priya rewrites its note, **then** a contributor sees the new text and actor in the work item. Priya's ordinary project permissions stay intact.
3. **Given** an approved internal wiki screenshot link, **when** the notes publish successfully, **then** the screenshot displays for a reader without wiki access, using a changelog asset.

### User Story 3 - Review, preview and launch on time (Priority: P1)

A release manager previews an embargoed launch, obtains approval and schedules it for 09:00 Europe/Oslo. An on-call editor can ship a patch during the night.

**Why this priority**: Both the customer's launch commitment and the hotfix workflow depend on predictable publication.

**Independent Test**: Use a prepared major release, a patch draft, an approver, a confirmed subscriber and a clock spanning the scheduled minute.

**Acceptance Scenarios**:

1. **Given** a submitted major release, **when** an independent approver sends it back with a comment, **then** the owner sees a draft and the reason. After resubmission and approval an editor can schedule it.
2. **Given** a scheduled release, **when** an editor polishes a note, **then** approval survives, the edit is attributed and an authorized preview shows it with a Preview ribbon. An anonymous reader visiting the same URL sees no trace before launch.
3. **Given** the scheduled instant, **when** publication runs twice, **then** eligible surfaces show the final approved release within the scheduled minute, and each eligible subscriber and webhook destination receives one announcement.
4. **Given** approval is required, **when** an owner publishes draft Web 3.8.1, **then** it goes live directly. Draft Web 3.8.0 requires review.

### User Story 4 - Follow the hosted changelog (Priority: P2)

An admin brands the changelog. A reader browses it, follows its feed and confirms an email subscription.

**Why this priority**: Readers can choose a channel the team already maintains through the release workflow.

**Independent Test**: Use a branded workspace with published, scheduled and audience-only material and two subscribers, one confirmed.

**Acceptance Scenarios**:

1. **Given** these releases, **when** a visitor opens the page or feed, **then** only publicly eligible releases and entries appear, latest first.
2. **Given** a new public release, **when** it publishes, **then** only the confirmed subscriber receives its public notes. After one-click unsubscribe the next release generates no email for that reader.
3. **Given** a published release, **when** the owner corrects its version and later archives it, **then** the correction appears without another announcement and the archived release link returns 404.

### User Story 5 - Reach the right in-app readers (Priority: P2)

Corvid embeds What's new and identifies its customers so Enterprise readers see their own announcements and can send feedback.

**Why this priority**: Teams can retire their in-app announcement tool while keeping customer-specific material private.

**Independent Test**: Open the same widget as an anonymous reader, an identified Enterprise reader and an identified reader without that audience.

**Acceptance Scenarios**:

1. **Given** an Enterprise section, **when** all three readers open the panel in succession, **then** only the Enterprise reader sees its entries or counts them as unread.
2. **Given** an identified reader, **when** they react twice to one entry and send feedback, **then** one current reaction remains and Intake contains a linked request attributed to them.
3. **Given** a signed-in workspace member on staging, **when** they preview a draft in the widget then sign out, **then** the preview disappears and subsequent anonymous visitors cannot retrieve it.

### Edge Cases

- Reject a paste over 500 references before changing the list. Treat other-workspace and missing references alike. Adding the same item twice is harmless.
- Reject a version longer than 40 characters or a note over 2,000 visible characters without losing the previous value. A missing description yields a title-only draft.
- Require an explicit offset for an ambiguous local schedule and correction of a nonexistent local time. Concurrent publish attempts and delivery retries produce one launch.
- Expired, unverifiable or wrong-workspace reader credentials confer no audience access. Hidden entries never contribute headings, counts, images or release metadata to an ineligible response.
- If an image cannot be copied, show the editor a per-image failure and omit the unavailable image from reader output. Readers never fetch the original private URL.

## Requirements *(mandatory)*

### Functional Requirements

The numbers below correspond to the PRD's functional requirements through FR-030.

- **FR-001** Each workspace release records name, free-text version (up to 40 characters), target date, owner, editors, items, status and publication times. Recognize three numeric components with an optional lowercase v for a version badge and numeric ordering.
- **FR-002** Workspace Members and Admins may view Releases in the sidebar and create drafts as owner. The owner may invite Members or Admins as editors and transfer ownership to an eligible successor. Guests cannot access workspace Releases.
- **FR-003** Search offers items from the user's projects. Paste accepts up to 500 workspace identifiers or work-item links, matching project identifier and sequence number or linked item identity respectively. Report unresolved references individually.
- **FR-004** Allow one association per release and item, including backports across releases. Allow removal until publication.
- **FR-005** Filter the list by status, contributing project, owner and target date. Sort by parsed version then target date.
- **FR-006** Owners, editors and workspace admins may edit release details. Permit name and version corrections in every status. Update published display and feed in place without repeat mail, webhook or unread announcement.
- **FR-007** The owner or an admin may archive a published release. Remove it from page, feed and widget and return 404 for its public URL.
- **FR-008** Display the rich-text Release note under the description in work-item detail and peek. Anyone with work-item edit permission may change it within the 2,000-character limit.
- **FR-009** Each release row shows identifier, title, state, assignees, labels and note. For an empty note show the title and first description paragraph immediately, marked “Draft from work item.”
- **FR-010** Owners, invited editors and admins may edit an included item's Release note across project boundaries. Save it to the item and record the edit in item and release activity. This delegation covers the release row and note only.
- **FR-011** Apply the workspace label map, initially feature → New, improvement → Improved and bug → Fixed. Route unmatched items to Other. Allow editors to reorder sections and items, move items and write section introductions.
- **FR-012** Accept uploaded images, pasted images and image links including GitHub, Figma exports, Google Drive, Confluence and permitted internal wikis. Published notes serve validated copies from Plane. Support up to five redirects, a configurable 10 MB default limit per image and a 30-second timeout. Recognize valid images even with a generic source media type. Editors can inspect per-image outcomes and actionable failure reasons.
- **FR-013** Approval defaults on. Workspace admins configure the requirement and additional Member approvers. All workspace admins are approvers.
- **FR-014** Owners and editors submit draft releases for review. An approver other than the owner may approve or return the release to draft with a comment. Record actor and time for each transition.
- **FR-015** Owners and editors may publish or schedule from draft if approval is disabled or the parsed patch component exceeds zero. With approval enabled, every other version, including free text, requires approval.
- **FR-016** Note polishing in approved or scheduled releases preserves approval and schedule. Record every edit. Publish the latest eligible content.
- **FR-017** Owners and editors may publish now, schedule by local date, time and zone, or unschedule before publication. Record the intended instant. Check due releases every minute by default. Unscheduling restores approved status for reviewed releases and draft for those scheduled directly.
- **FR-018** Publication freezes sanitized notes, copied images, ordering and audience rules together. All reader channels use that edition. Later item edits cannot change it. A successful publication updates eligible channels, queues eligible email, emits one workspace release.published event and records activity once per edition.
- **FR-019** Admins may enable one Space changelog per workspace and set title, logo, accent and an optional Back to product link. Readers find it at /{workspace_slug}/changelog and each release at /{workspace_slug}/changelog/{version-slug}.
- **FR-020** List published releases newest first with their public sections, images and aggregate reaction counts for visible entries.
- **FR-021** Provide a syndication feed at /{workspace_slug}/changelog/feed.xml containing the latest 50 publicly eligible releases, full public HTML notes and publication times. Add scheduled releases when they go live.
- **FR-022** On the changelog, release pages and staging widget, reuse workspace sign-in to show drafts, in-review, approved and scheduled releases the member may open, rendered in place with a Preview ribbon. Preview produces no announcements and is visible only in the authorized workspace context.
- **FR-023** Offer double opt-in on the changelog page. Confirmation links expire after 48 hours. Send each confirmed, subscribed address one email per eligible release containing only public notes. Include one-click unsubscribe in every subscriber email.
- **FR-024** On enablement generate a workspace widget key (pcw_ plus 32 hexadecimal characters). Show admins a copyable embed snippet for the Space-hosted changelog-widget.js with workspace and key. Regeneration immediately invalidates the old key, including for previously served entries requests.
- **FR-025** Show a What's new badge, unread count and panel with the latest 20 eligible entries. Require a valid matching workspace and widget key to retrieve entries.
- **FR-026** Support PlaneChangelog.identify(token) for customer-backend assertions carrying reader ID, name, email, audience keys and expiry within 24 hours. Verify identity and audience assignments for the intended workspace. Provide short Node and Python setup examples for customers.
- **FR-027** Track unread entries per identified reader across visits. Allow one current emoji reaction per reader and visible entry. Anonymous readers may react. Only identified readers may send feedback.
- **FR-028** Create an Intake item in the configured workspace feedback project titled “Feedback on <release> — <entry>”, with the feedback text, reader name and email as requester, and a link to the release.
- **FR-029** Admins manage audience keys and display names within their workspace, including the audiences available in the editor.
- **FR-030** Owners, editors and admins can target releases, sections or items to one or more audiences. A reader must match at least one key at each restricted level. Untargeted branches are public. Only the identified widget reader and authorized workspace previews can see targeted material.
- **FR-031** Workspace automation using an existing API key can create releases and add items under the same workspace and release permissions as the key's user.
- **FR-032** Keep actor and time for creation, item additions/removals with identifiers, edits, review decisions, scheduling changes, publication, corrections and archival. Distinguish the scheduling actor from automatic publication.
- **FR-033** Refresh reader-facing copies on publication, correction, withdrawal or archive. Responses shared between visitors must preserve workspace, preview and audience boundaries even when readers visit the same URL in succession.
- **FR-034** Admins configure sections, approvers, audiences, feedback project, widget and permitted internal image hosts or network ranges. Only approved sources may supply private images, including after redirects. Failure diagnostics available to editors must exclude credentials and private response bodies.
- **FR-035** Gate Releases by workspace for Cloud beta on 2027-03-08 and general availability on 2027-04-19. Self-managed 1.15 enables Releases by default with an instance-admin off switch. Existing work items start with empty notes and need no backfill.
- **FR-036** Measure workspaces publishing, releases per active workspace per month, paste usage, handwritten-note share at publication, draft-to-publication time, page views, feed fetches, widget opens, email opens, reactions and feedback. Report edge latency and widget cache hit ratio alongside reach.

### Key Entities

| Entity | Meaning and relationships |
| --- | --- |
| Release | Workspace edition with an owner, invited editors, version, dates, review decision, publication state and ordered sections. |
| Work-item release note | Contributor-editable rich text shared by every release that includes that work item. |
| Section and release item | Section heading and intro, ordered associations to items, and optional audience restrictions at each level. |
| Published snapshot and image assets | Versioned reader edition with frozen content, access rules and copies of images. |
| Changelog settings and audience | Workspace identity, branding, editorial rules, widget configuration, private image sources and named reader groups. |
| Subscriber | Workspace-scoped email subscription with confirmation, expiry and unsubscribe state. |
| Widget reader, reaction and feedback | Customer identity scoped to the workspace, reading history, current reaction per entry and feedback linked to Intake. |
| Release activity and publish log | Attributed changes and publication outcomes, including individual image-copy results. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A release manager belonging to two of five contributing projects can assemble the 46-item partner release in under five minutes. Every valid distinct item appears once.
- **SC-002** Every included item has a handwritten note or a labeled deterministic draft immediately upon addition. An editor can complete the release without manually retyping any title.
- **SC-003** In launch acceptance tests, zero unpublished releases or assets are visible to external readers before the chosen instant. Scheduled releases become available during that minute. Every review, schedule and launch identifies its actor and time.
- **SC-004** In mixed-reader tests, zero restricted entries or associated metadata reach ineligible readers across page, permalink, feed, email and widget. Eligible identified readers see every matching entry within the panel limit.
- **SC-005** At the delivery edge, changelog page time to first byte is below 200 ms at p95 and widget entry reads below 150 ms at p95. Target at least 95% widget-entry cache hits while meeting SC-004.
- **SC-006** In a launch rehearsal, a team can assemble, edit, preview, review and announce one release through all four reader channels using Plane alone. Retrying that launch sends zero duplicate subscriber emails or publication events.

## Assumptions

- The embargo takes precedence over advance feed listing. Use RSS 2.0, retain 50 eligible releases even for daily shippers and expose no scheduled metadata to public feed readers.
- Use one workspace-wide section map for GA. For multiple mapped labels, the first matching rule wins until an editor moves the item. Show aggregate reaction counts publicly for public entries.
- Archiving leaves delivered mail intact. Links in that mail follow the same 404 behavior as other public links. Version corrections keep the original announcement identity and redirect old permalinks until archive. Require a distinct version slug per workspace to prevent ambiguous links.
- The widget follows the host's preferred color scheme. Opening the panel marks displayed entries read. Anonymous reaction identity is local to that browser.
- The embed key is distributed publicly. Customer backends need a separate private signing credential to attest reader identity and audiences. Preview and identified responses must never be reused for another reader. Audience-only launches generate no public listing, feed item or subscriber email.
- Internal image copying depends on operator-authorized connectivity to workspace-approved sources. Failed copies omit the image and expose a safe diagnostic. This resolves the PRD's conflict between retaining a failed source link and preventing reader hotlinks.
- Newest numeric versions sort first, followed by free-text versions, with later target dates first within ties. When a pre-publication version change removes eligibility for direct scheduling, require approval before launch. Post-publication name and version corrections preserve the frozen notes.
- Dependencies include workspace and project membership, work items, Space sessions and hosting, asset storage, Intake, subscriber email delivery, timed publication and workspace webhooks. Enabling Releases makes the workspace workflow available. An admin separately enables customer-facing distribution.
- Scope is one changelog in one language per workspace on the Space host. Custom domains, translations, AI drafting, Git-provider release sync, deployment tracking and per-project changelogs are outside this release.
