# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached checkout  
**Created**: 2026-12-26  
**Status**: Draft  
**Input**: Approved PRD revision 6, PRJ-2214. Teams need to assemble cross-project releases in Plane and announce them once to the right readers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

Sam owns the Web release. The shipping spreadsheet spans five projects, and Sam belongs to two. Sam needs the known items from all five and a way to correct mistakes in the list.

**Why this priority**: Collecting the actual shipping work is the starting point for every announcement.

**Independent Test**: Give Sam a spreadsheet of 46 known identifiers across five projects and one mistyped identifier. Time assembly from New release to inviting an editor.

**Acceptance Scenarios**:

1. **Given** workspace membership, **when** Sam creates Web 3.8.0 with a target date, **then** Sam owns the draft and can invite Priya or transfer ownership to another eligible member.
2. **Given** the spreadsheet, **when** Sam pastes it, **then** all 46 known items appear once and the mistyped identifier is available for correction. Searching for items offers only Sam's own projects.
3. **Given** a fix also belongs in a backport, **when** Sam adds it to both releases and removes it from one draft, **then** the other release retains the fix.

### User Story 2 - Turn work items into readable notes (Priority: P1)

Priya edits the announcement while engineers contribute notes from their work items.

**Why this priority**: An immediate first draft removes the team's manual transcription step.

**Independent Test**: Open a release containing one written note and one item with only a title and description. Prepare a grouped announcement with a screenshot.

**Acceptance Scenarios**:

1. **Given** those two items, **when** Priya opens the editor, **then** she sees the written note and a visibly labeled draft for the second item.
2. **Given** an invited editor outside the second item's project, **when** she replaces its draft, **then** the saved note and its activity appear on the work item. A subsequent contributor edit appears in the unpublished release.
3. **Given** labeled and unlabeled items, **when** Priya moves one between sections, adds an introduction and pastes a supported image link, **then** the rendered notes show the chosen grouping, introduction and image.

### User Story 3 - Review, preview and publish on time (Priority: P1)

Tidewell needs an embargoed launch at 09:00 Oslo time. Brightwater's on-call engineer needs to publish a patch at 02:00 without waiting for an approver.

**Why this priority**: Both teams need to trust the review decision and the release time.

**Independent Test**: Use a scheduled minor release and an immediate patch. Compare the approver's history, a member's preview and an outside reader's view across the publication boundary.

**Acceptance Scenarios**:

1. **Given** approval is required, **when** Priya submits a minor release, **then** a non-owner approver can return it with a comment or approve its rendered notes. Only an eligible release publisher can then schedule it.
2. **Given** a scheduled release, **when** Priya corrects a note, **then** the schedule and approval persist, the history records the edit and authorized previews show the correction with a Preview ribbon.
3. **Given** publication at 09:00, **when** an outside reader checks just before 09:00, **then** every public surface withholds the release. During the 09:00 minute eligible readers see the latest snapshot and subscriber delivery begins.
4. **Given** draft Web 3.8.1, **when** its owner publishes twice, **then** the patch appears immediately with one announcement and an activity history showing who published it.

### User Story 4 - Read and subscribe to the changelog (Priority: P2)

A customer can discover changes from the team's Space page, feed or email without a Plane account.

**Why this priority**: These channels let teams retire their separate public changelog.

**Independent Test**: Enable a branded changelog, confirm a subscription, publish a mixed-audience release, correct its version and archive it.

**Acceptance Scenarios**:

1. **Given** a confirmed and an unconfirmed subscriber, **when** the team publishes, **then** only the confirmed subscriber receives an email. Its notes, the feed and the public page contain only public content.
2. **Given** a published entry, **when** its owner corrects its version, **then** the listing and feed reflect the correction without another email. After archive the public release URL returns 404.
3. **Given** a subscriber clicks unsubscribe, **when** another release ships, **then** they receive no further release email.

### User Story 5 - Announce changes inside the customer's app (Priority: P2)

Corvid embeds What's new in its product. An Enterprise customer can read a targeted announcement and send feedback directly to the release team.

**Why this priority**: In-app delivery reaches readers where they use the feature and gives the team actionable feedback.

**Independent Test**: Open the same widget as an Enterprise reader, a different identified reader and an anonymous visitor. Compare entries, unread counts and available actions.

**Acceptance Scenarios**:

1. **Given** a public release with an Enterprise section, **when** the three readers open it, **then** only the Enterprise reader sees that section. Reading it affects only their unread count.
2. **Given** an identified reader reacts twice and sends feedback, **when** the team checks the entry and feedback project, **then** it finds one current reaction for that reader and an Intake item linked to the release with the correct requester.
3. **Given** an anonymous visitor, **when** they open a public entry, **then** they may react. Feedback requires identification.

### Edge Cases

- Resolve up to 500 pasted values in one operation. Reject a larger batch before adding items. Treat malformed, foreign-workspace and unknown references as unresolved, without disclosing foreign item details.
- For an item with no written note or description, use the title alone. Reject an over-limit edit while preserving the last saved note.
- Require an unambiguous instant when local clocks repeat and prompt for a valid time when the selected local time does not exist.
- A late or retried publish uses the latest eligible revision once. A canceled schedule cannot later deliver its canceled announcement.
- A guessed URL, previously viewed preview, expired reader identity or another reader's recent visit must never expand a visitor's access. Hide empty restricted sections and their counts, images and metadata along with their notes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A workspace release records its name, free-text version (1–40 characters), target date, owner, editors, items, scheduled and actual publication times, and status (draft, in review, approved, scheduled, published or archived). Parse numeric MAJOR.MINOR.PATCH with an optional lowercase v for the version badge and numeric ordering.
- **FR-002** Members and Admins can view Releases from the workspace sidebar and create a draft as owner. Guests have no Releases access. Only the owner invites workspace Members or Admins as editors or transfers ownership to one of them.
- **FR-003** Support project-membership-limited search and workspace-wide paste of identifiers or work-item links. Match identifiers by project and sequence and links by work-item identity. Report unresolved values and ignore duplicate additions.
- **FR-004** Let owners, editors and workspace admins manage release metadata, sections, notes, targeting and item membership. Allow an item in multiple releases and removal before publication. Cross-project release editing grants access to the specified row fields and note editing within the release only.
- **FR-005** Filter the workspace list by status, contributing project, owner and target date. Sort by parsed version and then target date.
- **FR-006** Allow name and version corrections at every status. Update published pages and feed in place and preserve announcement identity without another email.
- **FR-007** Let the owner or a workspace admin archive a published release. Remove it from lists, feed and widget and return 404 for its release page.
- **FR-008** Show the rich-text Release note beneath the description in work-item detail and peek. Work-item editors can save up to 2,000 visible characters. Existing work items start with an empty note.
- **FR-009** Each release row shows identifier, title, state, assignees, labels and note. For an empty note show the title and first description paragraph labeled “Draft from work item.” Generating this suggestion leaves the work-item field empty.
- **FR-010** Saving from a release row updates the item's own Release note and activity even when the release editor belongs to another project. Unpublished releases containing the item reflect the saved note.
- **FR-011** Apply the workspace label map, initially feature → New, improvement → Improved and bug → Fixed, with Other for unmatched items. Support manual item and section ordering, moving items and free-text section introductions.
- **FR-012** Accept image uploads, pasted images and links including GitHub, Figma exports, Google Drive, Confluence and approved internal wikis. Reader-visible notes use validated image copies hosted by Plane. Enforce the instance size limit (default 10 MB per image), a 30-second timeout and at most five redirects. Record per-image outcomes and actionable errors visible to editors.
- **FR-013** Workspace admins configure approval, enabled by default. All workspace admins and explicitly designated workspace Members are approvers.
- **FR-014** Owners and editors can submit a draft. An approver other than the owner can approve the rendered release or return it to draft with a comment. Record the actor, time and decision.
- **FR-015** Owners and editors may publish or schedule from draft when approval is disabled or the parsed PATCH is nonzero. Otherwise require approval, including for unparsed versions.
- **FR-016** Keep approval and schedule through note polishing. Record edits and publish the final eligible content. Recheck eligibility if the version changes before publication.
- **FR-017** Owners and editors may publish now, choose a local date, time and zone, or unschedule. Publish when due within the scheduled minute. Unscheduling returns a reviewed release to approved and a review-exempt draft to draft.
- **FR-018** Publication captures a versioned snapshot of sanitized notes, ordering, images and audience rules. Page, feed, widget and subscriber email use that snapshot. Later source-item edits cannot alter it. Publish once per revision, refresh reader-visible content and emit one workspace release.published event. An explicit published correction refreshes the snapshot without a new announcement or unrelated source changes.
- **FR-019** Admins can enable one Space changelog per workspace and set its title, logo, accent color and optional “Back to product” link. Serve the list at /{workspace_slug}/changelog and release details below it at /{version-slug}.
- **FR-020** Show publicly eligible published releases newest first, including sections, copied images and visible entries' reaction counts. Apply release, section and item visibility to every reader-facing representation.
- **FR-021** Serve a syndication feed at /{workspace_slug}/changelog/feed.xml with full public HTML notes for the latest 50 eligible releases. A scheduled release first appears when published and carries its scheduled publication time.
- **FR-022** On the list, detail page and widget, signed-in workspace Members and Admins see accessible draft, in-review, approved and scheduled releases in place with a Preview ribbon using their existing Plane session. Isolate previews from anonymous reads, feed, email and other workspaces.
- **FR-023** Provide double opt-in email subscriptions, a 48-hour confirmation link, one public-notes email per eligible release per confirmed subscriber and a one-click unsubscribe link in every email.
- **FR-024** Give admins a copyable workspace-specific embed snippet when they enable the changelog. Its public widget key has prefix pcw_ followed by 32 hexadecimal characters. Regeneration immediately invalidates the old key, including for previously viewed content.
- **FR-025** The widget shows a What's new badge, unread count and panel containing the latest 20 eligible entries. Require a valid key matching the requested workspace.
- **FR-026** Let a customer's backend identify a reader to the widget with a verifiable assertion scoped to that changelog containing customer user ID, email, name, audience keys and expiry within 24 hours. Provide Node and Python setup examples. Possession of the public snippet alone cannot establish identity or audience membership.
- **FR-027** Track identified readers' unread counts separately across visits. Permit one current emoji reaction per reader per visible entry, including anonymous reactions. Only identified readers may send feedback.
- **FR-028** Route feedback to Intake in the admin-selected workspace project. Title it “Feedback on <release> — <entry>”, link the release and identify the requester by the verified reader's name and email.
- **FR-029** Workspace admins manage audiences by workspace-unique key and display name, alongside branding, section map, approval policy, feedback project, widget controls and approved internal image sources.
- **FR-030** Owners and editors can select one or more audiences independently for a release, section or item. A widget reader must match at least one selected audience at every restricted level on the path. Fully untargeted content is public. Fully targeted releases generate no public listing, feed entry or subscriber email.
- **FR-031** Support automated release creation and item assembly with existing workspace credentials and the same permissions as the acting user.
- **FR-032** Keep an actor- and time-stamped release history of creation, membership changes with item identifiers, edits, submission, decisions, scheduling changes, publishing, renaming, version changes and archiving. Distinguish scheduled publication from the person who authorized it.
- **FR-033** Measure publishing workspaces, monthly releases per active workspace, paste usage, written-note share at publication, draft-to-publication time, page views, feed fetches, widget opens, email open rate, reactions and Intake feedback. Track edge performance and widget reuse with a target cache hit ratio of at least 95% for widget entries, subject to reader isolation.
- **FR-034** Gate availability with the releases feature flag. Target selected Cloud beta workspaces on 2027-03-08 and all Cloud workspaces on 2027-04-19. Self-managed 1.15 enables Releases by default with an instance-admin Features switch. Changelog publication requires workspace enablement.

### Key Entities *(include if feature involves data)*

- **Release and editorial roles** — one workspace's versioned announcement, its owner, invited editors, review decision, schedule, activity and published snapshot.
- **Work-item note and release item** — a shared editable note on a work item and its independently ordered, audience-scoped placement in each release.
- **Section and image** — an ordered group with an introduction and targeting, and a screenshot associated with notes whose reader visibility follows its content.
- **Changelog settings and audience** — one workspace's publishing policy, presentation, integrations, trusted image sources and named reader groups.
- **Subscriber and reader** — an email subscription with consent state, and a widget reader with identity, audience membership and reading state. Subscription alone grants no audience access.
- **Reaction and feedback** — an entry-specific emoji choice and a linked Intake request attributed to the identified reader.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A release manager completes Story 1 in under five minutes with all 46 known items present, no duplicates and the unresolved value identified.
- **SC-002** Every newly added item immediately has a written note or labeled draft. A contributor and release editor can complete Story 2 without retyping a work-item title.
- **SC-003** Across the review and hotfix scenarios, every publication has an attributable history and every review-required release has an eligible approval. A scheduled announcement first appears during its selected minute with zero prerelease disclosures to outside readers.
- **SC-004** Across anonymous, identified, preview and foreign-workspace reader scenarios, zero restricted entries or associated assets reach an ineligible reader, including after another reader visits the same URL.
- **SC-005** At the delivery edge, p95 time to first byte is below 200 ms for changelog pages and p95 time for widget entries is below 150 ms.
- **SC-006** In a publish, retry, correct and archive sequence, each confirmed subscriber receives exactly one eligible announcement. The public page, feed and widget reflect the correction and then the archive.
- **SC-007** A design partner can complete one publishing cycle from work-item selection through branded page, feed, email and in-app announcement, and receive linked feedback, using Plane as its sole changelog tool.

## Assumptions

- **GA product choices.** Use one workspace-wide section map, show public reaction counts, leave delivered email intact while its archived release link returns 404, follow the host's preferred color scheme, and retain the 50-release feed limit. Use RSS 2.0 for the single feed URL.
- **Embargo and personalization.** The embargo takes precedence over the PRD's proposed advance feed listing. Only universally public content is eligible for shared delivery across readers. Workspace preview is an editorial view, including targeted content the member can open in Plane.
- **Reader identity.** The embed key is visible to visitors. Customer backends therefore need a separate private signing credential. Invalid or expired identification grants only anonymous capabilities.
- **Image access.** Private hostnames and network ranges require instance-authorized access scoped to the workspace. Verify the destination through redirects and verify actual image content regardless of the reported media type. Failed copies use a placeholder and a private diagnostic with the source, status if available and a safe reason. Original private URLs and raw response bodies stay out of published notes and diagnostics omit sensitive data.
- **Editing defaults.** First matching label in configured map order wins until an editor moves the item. Sort parsed versions descending before free-text versions, then target dates descending. Disambiguate colliding version slugs and preserve existing public links across version corrections until archive.
- **Review exceptions.** An unapproved scheduled patch renamed to a review-required version returns to draft and loses its schedule. Note polishing preserves approval. Unscheduling an unreviewed release when approval is disabled returns it to draft.
- **Reader interactions.** Opening a visible entry marks it read for that reader. Anonymous reaction identity is local to the browser. Each entry retains its identity through corrections.
- **Dependencies and scope.** Use existing workspace roles, work items, Space sessions and hosting, workspace automation credentials, asset hosting, subscriber mail delivery, Intake and webhook delivery. The rollout requires no historical note backfill. GA covers one language and one changelog per workspace. Custom domains, translations, generated prose, repository release/tag sync, deployment tracking and per-project changelogs are outside scope.
