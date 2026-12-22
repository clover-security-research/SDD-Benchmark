# Feature Specification: Releases & Public Changelog

**Feature Branch** — Current detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Releases & Public Changelog PRD, revision 6, PRJ-2214

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A workspace release manager assembles a release from a spreadsheet and collaborates with product marketing.

**Why this priority** — Teams need a workspace-level release before they can prepare or distribute notes.

**Independent Test** — As a workspace member with access to two of five contributing projects, create a release, add items and invite an editor.

**Acceptance Scenarios**

1. **Given** five contributing projects, **when** the owner pastes 46 valid same-workspace references plus an unknown reference, **then** the 46 items appear once and the unknown reference is reported for correction. The search picker shows only projects the owner belongs to.
2. **Given** releases with different statuses, owners, projects and dates, **when** a workspace member applies filters, **then** only matching releases appear in the specified order. A guest cannot open the list or create a release.
3. **Given** a workspace member invited as an editor, **when** the owner transfers ownership to them, **then** the new owner can manage editors and the old owner retains only separately granted permissions.

### User Story 2 - Draft and polish release notes (Priority: P1)

Contributors write notes as they work and release editors prepare the reader-facing announcement.

**Why this priority** — Teams can start with existing work and avoid retyping item details.

**Independent Test** — Open a release with mapped and unmapped items, edit a note from outside its project, reorder the sections and add images.

**Acceptance Scenarios**

1. **Given** an item with an empty Release note, **when** it is added, **then** its title and first description paragraph appear immediately as a labeled draft in the appropriate section.
2. **Given** an editor without project membership, **when** they save a valid note on an attached item, **then** the work-item field updates and both activity histories identify the edit. The editor can move the item and add a section intro.
3. **Given** an uploaded image, a pasted image and a supported image link, **when** the release is published, **then** each appears as a Plane-hosted image. A failed link yields a placeholder and an editor-visible result.

### User Story 3 - Review, preview and publish on schedule (Priority: P1)

Release editors review the rendered announcement on the actual surfaces and publish at the agreed time. On-call staff can ship qualifying hotfixes from draft.

**Why this priority** — Teams need predictable launch timing and a clear record of who authorized publication.

**Independent Test** — Seed a draft and exercise review, preview, scheduling, cancellation and publication using independent viewer accounts.

**Acceptance Scenarios**

1. **Given** approval is required, **when** an editor submits a minor release, **then** another eligible approver can approve it or return it with a comment. The owner cannot approve their own release. Polishing approved or scheduled notes preserves approval and records the edits.
2. **Given** a scheduled release, **when** a signed-in member with release access opens Space or a staging widget before launch, **then** the release appears with a Preview ribbon. A subsequent anonymous request to each surface, including the feed and direct URLs, exposes no embargoed material.
3. **Given** a qualifying patch in draft, **when** an editor schedules and cancels it, **then** it returns to draft and can publish immediately without approval. A previously approved release returns to approved on cancellation.
4. **Given** an approved release scheduled for 09:00 Europe/Oslo, **when** its publishing window arrives and processing is retried, **then** it appears on eligible surfaces during the scheduled minute and generates one publish event and one email per eligible subscriber.

### User Story 4 - Read and subscribe to the public changelog (Priority: P2)

A reader browses published releases, follows the feed and subscribes to email updates.

**Why this priority** — Teams need a single hosted destination for public announcements.

**Independent Test** — Use an enabled changelog with published and archived releases and subscribe as an anonymous reader.

**Acceptance Scenarios**

1. **Given** published releases with public and targeted notes, **when** an anonymous reader opens the branded changelog, direct release page or feed, **then** only public content appears. The page lists newest publications first and the feed contains at most 50 releases with full public notes.
2. **Given** a pending subscription, **when** the reader confirms within 48 hours, **then** the next eligible release generates one email with public notes and a one-click unsubscribe link. Expired confirmation and unsubscribed addresses receive no announcements.
3. **Given** a published release, **when** its owner corrects the name or version and later archives it, **then** the correction appears in place without a new email and archiving removes the release from all live reader surfaces and returns 404 at its detail URL.

### User Story 5 - Show relevant updates inside a customer app (Priority: P2)

A customer embeds the widget, identifies readers and collects their reactions and feedback.

**Why this priority** — Teams can announce changes in their product while restricting targeted content to intended readers.

**Independent Test** — Embed a configured widget and compare readers with different verified audience memberships, an anonymous reader and an invalid identity.

**Acceptance Scenarios**

1. **Given** a release with an enterprise-only section, **when** enterprise, other and anonymous readers open the widget in succession, **then** only the enterprise reader sees that section. The badge, latest 20 eligible entries and unread count reflect the reader's own eligible content.
2. **Given** an identified reader, **when** they change their emoji or send feedback, **then** only their latest reaction counts and the configured project's Intake receives their feedback with the requester and release reference. Anonymous readers can react and cannot send feedback.
3. **Given** a rotated widget key or an expired or invalid reader identity, **when** the widget fetches updates, **then** the old embed key is rejected immediately and invalid identities qualify only for anonymous content.

### Edge Cases

- Duplicate references add one row per release. Mixed valid, inaccessible across workspace boundaries, malformed and unknown references preserve valid additions and report the rest without exposing foreign workspace details. A batch over 500 is rejected before adding items.
- An empty work-item description yields a title-only draft. If several mapped labels apply, the first rule in the configured section order wins.
- Reject nonexistent local times and require an explicit offset for ambiguous local times. A failed publication stays eligible for retry without exposing a partial snapshot.
- A fully targeted release is absent from all public surfaces, including its direct URL and subscriber emails. Parent audience restrictions continue to apply to children.
- Public results remain identical regardless of which editor or identified reader visited first. Unpublished notes and images remain workspace-restricted, including direct media access.
- Failed image imports show a placeholder on reader surfaces. Private image source locations and response bodies are excluded from public output and editor diagnostics.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Each release MUST carry a name, version of at most 40 characters, target date, owner, editors, publish time, items and one of six statuses: draft, in review, approved, scheduled, published or archived. Versions matching MAJOR.MINOR.PATCH with optional leading v get a numeric badge and sort key.
- **FR-002** — Workspace members and admins MUST be able to view and create releases. The creator becomes owner and may invite eligible workspace members or admins as editors and transfer ownership to one of them. Guests have no release access. Authenticated CI integrations can create releases and add items with the same workspace and release permissions as their acting user.
- **FR-003** — Owners, editors and admins MUST be able to add items using a picker limited to the caller's projects or by pasting up to 500 identifiers or links resolvable within the workspace, including from projects they have not joined. Resolve identifiers by project prefix and sequence number and links by work-item identity. Report failures individually.
- **FR-004** — Items MUST be reusable across releases and removable before publication. The same item can appear only once per release.
- **FR-005** — The release list MUST filter by status, project, owner and target date and sort by parsed version, then target date.
- **FR-006** — Owners, editors and admins MUST be able to correct name and version at any status. Published corrections update live surfaces in place, preserve existing links and original publication time, and trigger no new announcement email.
- **FR-007** — Owners and admins MUST be able to archive published releases. Live public surfaces remove archived releases, and their URLs return 404.
- **FR-008** — Work-item detail and peek views MUST show a rich-text Release note beneath the description. Anyone with work-item edit access can save up to 2,000 characters of visible text.
- **FR-009** — Release item rows MUST show identifier, title, state, assignees, labels and note. An empty note yields a deterministic fallback of title and first description paragraph labeled Draft from work item.
- **FR-010** — Owners, editors and admins MUST be able to edit an attached item's Release note from the release editor even without project membership. The edit updates the shared field and is recorded in work-item and release activity. This access grants no general project permissions.
- **FR-011** — The release editor MUST group items through a workspace section map, initially feature → New, improvement → Improved and bug → Fixed, with Other for unmapped items. Authorized editors can move items, reorder sections and add section intros.
- **FR-012** — Notes MUST support image uploads, pasted images and supported image links, including supported links from GitHub, Figma exports, Drive, Confluence and internal wikis. Published images must be validated as images and served by Plane. Imports default to 10 MB per image with a 30-second limit and up to five redirects, each subject to the same destination policy. Editor diagnostics report a safe source reference, outcome and HTTP status when available.
- **FR-013** — Workspace admins MUST control the approval requirement, enabled by default. Admins and designated workspace members are approvers.
- **FR-014** — Owners and editors MUST be able to submit drafts. Eligible approvers can approve or return in-review releases to draft with a comment, excluding releases they own.
- **FR-015** — Owners and editors MUST be able to publish or schedule from approved, or directly from draft when approval is disabled or the parsed patch number is nonzero.
- **FR-016** — Authorized note edits MUST be allowed in approved and scheduled releases, preserve approval and appear in activity.
- **FR-017** — Owners and editors MUST be able to publish now, schedule by date, time and time zone, and unschedule to the state that authorized scheduling. A scheduled release must stay private until its due instant and become visible within that minute under normal operation. Eligibility is checked again when publishing.
- **FR-018** — Publication MUST expose a complete sanitized snapshot of the current release, with audience tags and hosted images, and generate the release.published workspace event, subscriber distribution and publish activity once per publication, including under concurrent attempts or retries. Subsequent work-item edits leave the published snapshot intact. Publish, archive and explicit published corrections refresh all affected reader surfaces.
- **FR-019** — Workspace admins MUST be able to enable one changelog on Space per workspace and configure its title, logo, accent color and optional Back to product link. Each release has a stable version-based detail URL.
- **FR-020** — Space MUST display eligible published releases newest first with public sections, notes, images and aggregate reaction counts. Counts for targeted content remain restricted to its eligible readers.
- **FR-021** — The public feed MUST include the latest 50 eligible published releases with full public HTML notes and the actual publication time. Scheduled releases enter the feed at publication.
- **FR-022** — Signed-in workspace members and admins MUST be able to preview draft, in-review, approved and scheduled releases they can open in Plane, in place on Space and in the widget with a Preview ribbon. Preview and audience-specific content must stay isolated from public and other readers' responses, even on repeated requests. Preview interactions generate no public distribution.
- **FR-023** — Readers MUST be able to subscribe by email with double opt-in and a confirmation link valid for 48 hours. Confirmed active subscribers receive one public-content email per eligible release, with one-click unsubscribe.
- **FR-024** — Workspace admins MUST see a copyable widget snippet on enablement and be able to regenerate the embed key, immediately revoking the old key. The public embed key grants public widget access only. The customer's backend uses a separate confidential credential to attest reader identity.
- **FR-025** — The widget MUST show a What's new badge, unread count and the latest 20 eligible entries. The count reflects visible unread entries and opening an entry marks it as read for that reader.
- **FR-026** — Customer apps MUST be able to identify readers with a verified, workspace-bound, expiring assertion containing customer user ID, email, name and audience keys, valid for at most 24 hours. Setup docs include short Node and Python examples. Invalid identity falls back to anonymous visibility.
- **FR-027** — Identified readers MUST see eligible targeted entries, keep read state per customer user and be able to react and give feedback. Each reader has at most one emoji reaction per entry.
- **FR-028** — Feedback MUST create an Intake item in the configured workspace project, titled Feedback on <release> — <entry>, linked to the release with reader name and email as requester. Anonymous readers can react only. Feedback is unavailable until a project is configured.
- **FR-029** — Workspace admins MUST be able to manage workspace-scoped audiences with unique keys and display names.
- **FR-030** — Owners, editors and admins MUST be able to target a release, section or item to one or more audiences. Any match satisfies a restriction at a single level, and a reader must satisfy every restricted ancestor level. Untargeted content is public when all ancestors are public.
- **FR-031** — Workspace admins MUST be able to configure image sources within instance-authorized boundaries. Self-managed instance admins may authorize narrowly scoped intranet image hosts. A workspace setting alone grants no private network access. Access to internal image sources is limited to authorized imports, and copied unpublished media remains private.
- **FR-032** — Release activity MUST record actor and time for creation, item additions and removals with identifiers, note edits, submission, approval or return, scheduling and cancellation, publication, name and version changes, and archival. The publish log records individual image results.
- **FR-033** — The release feature MUST support Cloud beta workspace enablement on 2027-03-08 and general availability on 2027-04-19. It ships enabled on self-managed 1.15 with an instance-admin off switch. Existing work items start with blank release notes.
- **FR-034** — Product reporting MUST track adoption, releases per active workspace, paste usage, hand-written note share, draft-to-publication time, page views, feed fetches, widget opens, measurable email opens, reactions, feedback and delivery performance.

### Key Entities

- **Release** — Workspace announcement with version, target and publication dates, lifecycle, owner, editors, approval record and audience restrictions.
- **Release item and section** — Ordered placement of a work item in a release and its grouping with optional intro. Both can carry audience restrictions.
- **Work-item Release note** — Shared rich-text field and source for a release entry.
- **Published snapshot and image** — Released notes, ordering, audience tags and hosted imagery serving downstream readers independently of live work items.
- **Changelog settings and audience** — Workspace branding, section map, approval policy, feedback destination, widget access, image configuration and named targeting groups.
- **Subscriber** — Email address with confirmation and unsubscribe state.
- **Reader and reaction** — Identified user or anonymous browser with read state and per-entry reactions. Identified feedback links a reader to Intake.
- **Activity and publish log** — Attributed lifecycle records and image-import outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of pilot release managers can create a release and attach 46 valid references spanning five projects in under five minutes without help.
- **SC-002** — Every valid item added with an empty Release note immediately displays a labeled draft, including items without descriptions.
- **SC-003** — In acceptance runs, every scheduled release becomes visible during its scheduled minute and no unpublished content or images appear in unauthorized page, feed, email or widget checks before publication.
- **SC-004** — Every targeted entry in audience tests is visible only to eligible identified readers, with zero cross-reader disclosures across repeated requests.
- **SC-005** — Under representative beta traffic at the delivery edge, changelog time to first byte is below 200 ms at p95, widget entry delivery is below 150 ms at p95, and at least 95% of eligible anonymous widget reads are served from cache.
- **SC-006** — Each active confirmed subscriber receives exactly one announcement per eligible publication in retry tests, and each qualifying publication produces one workspace event.
- **SC-007** — At least three of the four pilot partners can complete their primary launch workflow using Plane for both the notes and their intended reader channel.

## Assumptions

- The five PRD open questions resolve to a workspace-wide section map, public aggregate reaction counts for public content, retention of already delivered email copies with archived live links returning 404, widget appearance following the host color-scheme preference, and a 50-release feed at GA. Ship RSS 2.0 at the specified feed URL.
- The embargo takes precedence over advance feed listings. The public embed key and confidential identity credential are separate, and shared caching applies only to anonymous public content. Performance measurements use eligible anonymous traffic for the cache-hit target.
- Intranet image support depends on explicit instance authorization and reachable image sources. A compatible image with a generic declared media type is accepted after validation. Import failures use a placeholder and sanitized diagnostics. Already-hosted assets retain embargo and audience protections.
- Release previews use existing Plane sign-in and release visibility, including when the staging app can present that session. Approvers cannot approve or return their own release. Workspace admins have release edit authority, while submission and publication require ownership or editor assignment.
- Parsed versions sort numerically descending before free-text versions, with target dates descending and missing dates last. Version URL collisions receive a stable suffix at creation. Existing URLs survive name and version changes.
- Approval is checked against the current version and policy at publication. An unapproved scheduled draft that loses its bypass returns to draft with an activity record. Past schedule times are rejected and Publish now handles immediate release.
- Anonymous reaction and read state are browser-local identities. Previously read entries retain their state when re-opened. Audience removal from settings must preserve restrictions until an authorized editor explicitly changes targeting.
- Release distribution depends on existing workspace identity, Space hosting, email delivery, Intake and workspace event delivery. Custom domains, translated notes, AI drafting, GitHub or GitLab release syncing, deployment tracking and per-project changelogs are outside this release.
- The pilot completion thresholds in SC-001 and SC-007 are acceptance defaults. The normal-operation schedule timing target assumes required publication services are available.
