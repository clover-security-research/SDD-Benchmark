# Feature Specification: Releases and Public Changelog

**Feature Branch**: `not created (specification-only step)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User-provided approved PRD, “Releases & Public Changelog” (revision 6, 2026-12-03)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A workspace member creates a release, adds work items from multiple projects using search or a pasted list of identifiers and links, invites other workspace members to edit, and sees a usable first draft of release notes without retyping item titles. Release owners and editors can contribute even when they do not belong to every project represented in the release.

**Why this priority**: Creating a release from existing work is the foundation for replacing the current manual process and delivering value to teams with work spread across projects.

**Independent Test**: Create a release with items from multiple projects, paste a mixed list of valid and invalid identifiers, invite an editor who is not a member of one contributing project, and verify successful items and draft notes appear while invalid identifiers are reported for correction.

**Acceptance Scenarios**:

1. **Given** a workspace member can access Releases, **When** they create a release with a name, version, and target date, **Then** they become its owner and can add workspace members as editors.
2. **Given** work items exist in multiple workspace projects, **When** an owner or editor searches for and adds items or pastes up to 500 item identifiers or links, **Then** matching items are added once, unresolved values are identified, and items outside the user's project membership can still be managed in the release.
3. **Given** an added item has a Release note, **When** it appears in the release editor, **Then** that note is shown; when it has none, **Then** a clearly marked draft is composed from the item title and first description paragraph.
4. **Given** a work item belongs to one release, **When** it is added to another release, **Then** it remains in both; **When** an item is removed before publication, **Then** it is removed from that release only.

---

### User Story 2 - Write, review, and publish release notes (Priority: P1)

A release owner and editors organize notes into sections, edit notes and images, submit for review when required, and publish immediately or schedule a release for a chosen time zone. Approvers can approve or return a release with a comment. Patch releases can be published or scheduled directly from draft.

**Why this priority**: Teams need a controlled, dependable way to turn assembled work into accurate customer announcements, including embargoed launches and urgent fixes.

**Independent Test**: Configure approval, submit a release, approve it as a different approver, schedule it in a selected time zone, and verify it becomes public at the chosen time; separately verify a parsed patch release can be published from draft without approval.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** an owner or editor submits a release, **Then** it enters review and only configured approvers or workspace admins can approve or return it with a comment; an owner cannot approve their own release.
2. **Given** a release is approved, **When** its editors make further changes, **Then** approval remains in place and each change is recorded in release activity.
3. **Given** a version parses as a patch release with a non-zero patch component, **When** its owner or editor publishes or schedules it from draft, **Then** no approval is required; major and minor releases follow the workspace approval setting.
4. **Given** an authorized release is scheduled, **When** its publish time arrives, **Then** it becomes public no later than one minute after that time; unscheduling returns it to approved, or to draft for a patch release.
5. **Given** an editor changes a work item's Release note in the release editor, **When** the change is saved, **Then** it updates the work item's Release note and appears in that item's activity.
6. **Given** a published release is renamed or its version is corrected, **When** the edit is saved, **Then** the public release reflects the correction without sending another subscriber email.

---

### User Story 3 - Read and follow the public changelog (Priority: P1)

Anyone can read a workspace's branded changelog, open a release, follow its RSS or Atom feed, and subscribe by email. Public notes include sections, images, and reaction counts, but exclude audience-restricted content. Subscribers confirm their address before receiving one update per published release and can unsubscribe from any email.

**Why this priority**: A public changelog and reliable reader updates are the customer-facing outcome that lets teams replace a separate changelog service.

**Independent Test**: Enable and brand a changelog, publish a release with public and restricted content, and verify the public page and feeds include only public notes; subscribe and confirm an address, publish another release, and verify a single email with an unsubscribe option.

**Acceptance Scenarios**:

1. **Given** a workspace changelog is enabled, **When** a reader opens it, **Then** they see published releases newest first with public sections, images, and reaction counts.
2. **Given** a release has a scheduled publish time in the future, **When** an anonymous reader visits the page or feed before that time, **Then** the release and its content are not visible; after publication, **Then** it appears with its scheduled publication time in the feed.
3. **Given** a reader submits an email to subscribe, **When** they have not confirmed within 48 hours, **Then** no release updates are sent; after confirmation, **Then** they receive one email per published release with no audience-restricted content and a one-click unsubscribe option.
4. **Given** a published release is archived, **When** an anonymous reader visits the changelog, feed, widget, or that release's public page, **Then** the archived release is no longer available there and its release page returns not found.

---

### User Story 4 - Preview and target announcements (Priority: P2)

A signed-in workspace member or admin can preview unpublished releases in the public changelog and widget with a visible preview indicator, subject to their workspace access. Workspace admins define audiences, and release owners or editors can target a release, section, or item so identified product users see only content meant for them.

**Why this priority**: Preview helps teams catch presentation issues before launch, while audience targeting supports plans and beta programs that receive different features.

**Independent Test**: Sign in as a workspace member, preview an unpublished release on the changelog and widget, then identify two product readers with different audience memberships and verify each sees only matching content.

**Acceptance Scenarios**:

1. **Given** a workspace member or admin can open an unpublished release in Plane, **When** they view the changelog, release page, or widget while signed in, **Then** that release is rendered in place with a Preview indicator; a guest or unrelated reader cannot preview it.
2. **Given** an identified reader belongs to an audience targeted by content, **When** they open the widget, **Then** they see that content; a reader outside the audience does not.
3. **Given** an identified reader sees a widget entry, **When** they react or submit feedback, **Then** their unread count is personal, they can record one reaction per entry, and feedback creates a linked item in the workspace's configured feedback project.
4. **Given** a reader is anonymous, **When** they view a public widget entry, **Then** they may react but cannot submit feedback.
5. **Given** a workspace admin regenerates the widget credential, **When** the old credential is used, **Then** it is rejected and the newly displayed embed configuration can be used instead.

---

### User Story 5 - Add release notes while doing project work (Priority: P2)

A project contributor who can edit a work item can write its Release note in the work-item detail or peek view. The note is available to release editors, who can refine it without needing project membership.

**Why this priority**: Capturing customer-facing explanations alongside the work reduces release preparation and prevents teams from having to recreate context later.

**Independent Test**: Edit a work item's Release note as an authorized project contributor, then add the item to a release and confirm the note is present and editable there by a release editor who is not a project member.

**Acceptance Scenarios**:

1. **Given** a user can edit a work item, **When** they enter or update its Release note, **Then** the note is saved, limited to 2,000 characters, and visible in the work-item detail and peek view.
2. **Given** a release item has a Release note, **When** its owner or editor updates that note from the release editor, **Then** the update is reflected on the work item and in its activity.
3. **Given** an item has a label mapped to a changelog section, **When** it is added to a release, **Then** it appears in that section; unmapped items appear in Other, and editors can reorder items, move them between sections, and add a section introduction.
4. **Given** notes contain uploaded, pasted, or linked images, **When** the release is published, **Then** readers can view copied images without their browsers needing access to the original source; any image that cannot be copied is reported to the editor with enough information to investigate.

### Edge Cases

- A pasted list can contain duplicates, malformed values, valid identifiers from different projects, links, and unknown items; valid items are added once and unresolved values remain distinguishable for correction.
- A work item may be in several releases, while the same item may appear only once in a given release.
- A version may be arbitrary text or a semantic `MAJOR.MINOR.PATCH` version optionally prefixed with `v`; only a valid parsed version receives version-based sorting and patch-release behavior.
- If a target publish time passes while a release is not approved, it must not become public until its publishing requirements are met.
- A release may be edited after approval or scheduling; the approval remains, the edit is recorded, and only a release that reaches its publish time is public.
- A public read must not reveal draft, in-review, approved, or scheduled content to anonymous readers, including through feeds, email, or widget responses.
- Preview access depends on the signed-in user's workspace membership and ability to open that release; preview content must not be exposed as anonymous public content.
- A reader may qualify for multiple audiences; content targeted to any audience assigned to that reader is visible, subject to any audience restrictions on its containing release or section.
- If an image source cannot be retrieved or copied, the release remains editable and the failed image is surfaced in the publish results rather than silently treated as copied.
- Archiving removes a published release from current public surfaces; already-sent email cannot be recalled.
- Disabling a workspace changelog prevents public changelog access; only published content is intended for anonymous readers.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a workspace-level Releases area to workspace Members and Admins and MUST deny Guests access to release management.
- **FR-002**: Any workspace Member or Admin MUST be able to create a release with a name, free-text version of up to 40 characters, target date, owner, and status; the creator MUST become the owner.
- **FR-003**: The owner MUST be able to invite any workspace Member or Admin as an editor and transfer ownership; owners, editors, and workspace admins MUST be able to manage release details and contents.
- **FR-004**: The system MUST allow release owners and editors to search and add work items available in their project memberships, and to paste up to 500 work-item identifiers or links for resolution across the workspace.
- **FR-005**: Pasted identifiers MUST resolve by workspace project identifier and item sequence; pasted links MUST resolve by work-item identity. The system MUST report unresolved values and MUST NOT add an item more than once to the same release.
- **FR-006**: A work item MUST be allowed in multiple releases. Owners and editors MUST be able to remove items any time before that release is published.
- **FR-007**: Release lists MUST support filtering by status, project, owner, and target date and MUST sort parseable semantic versions before target date.
- **FR-008**: A version matching `MAJOR.MINOR.PATCH`, optionally prefixed by `v`, MUST be parsed for version badge, sorting, and patch-release rules; non-matching versions MUST remain valid free text.
- **FR-009**: Users who can edit a work item MUST be able to create or update its rich-text Release note, up to 2,000 characters, from the work-item detail and peek views.
- **FR-010**: A release editor MUST show each item's identifier, title, state, assignees, labels, and Release note. If the note is empty, it MUST show a clearly identified draft based on the title and first description paragraph without saving it as a contributor-written note automatically.
- **FR-011**: Owners and editors MUST be able to edit Release notes for items in their release regardless of their membership in the item's project; these edits MUST update the work-item Release note and its activity.
- **FR-012**: Release notes MUST be grouped into sections according to a workspace section map, with default mappings of `feature` to New, `improvement` to Improved, and `bug` to Fixed; unmapped items MUST appear in Other.
- **FR-013**: Owners and editors MUST be able to reorder items, move them between sections, edit section introductions, and include uploaded, pasted, or linked images in notes.
- **FR-014**: Workspace admins MUST be able to configure whether approval is required (on by default) and designate approvers. Workspace admins and designated approvers MUST be able to approve or return submitted releases with a comment, except that an owner MUST NOT approve their own release.
- **FR-015**: Owners and editors MUST be able to submit a release for review. When approval is required, major and minor releases MUST require approval before publishing; a parsed patch release with non-zero patch value MUST be publishable or schedulable directly from draft.
- **FR-016**: Owners and editors MUST be able to publish an eligible release immediately or schedule it using a date, time, and time zone. Scheduled releases MUST publish within one minute of their configured publish time. Unscheduling MUST return the release to approved, or to draft for a patch release.
- **FR-017**: Edits to approved or scheduled releases MUST preserve approval and MUST appear in release activity. Release activity MUST identify the actor and time for creation, item additions and removals, note edits, submissions, approvals and returns, scheduling, publishing, name or version changes, and archiving.
- **FR-018**: Publishing MUST create a stable customer-facing snapshot so later changes to source work items do not alter published notes. Editing a published release MUST update its current public content in place and MUST NOT send another release email.
- **FR-019**: On publication, the release MUST become available on the public changelog, feed, and widget, trigger one update per confirmed subscriber, and produce a workspace release-published notification for integrations.
- **FR-020**: Workspace admins MUST be able to enable the workspace changelog and configure its title, logo, accent color, and optional back-to-product link. The changelog MUST provide a workspace page and individual release pages.
- **FR-021**: Anonymous changelog pages MUST list published releases newest first and include public sections, notes, images, and reaction counts. Audience-restricted content MUST NOT appear on public pages.
- **FR-022**: The public feed MUST provide RSS 2.0 and Atom representations with full public notes for up to the 50 latest releases. A scheduled release MUST remain hidden from anonymous feed readers until it publishes; once live, its feed publication time MUST reflect its scheduled publish time.
- **FR-023**: Signed-in workspace Members and Admins who can open a release MUST be able to preview draft, in-review, approved, and scheduled releases in place on the changelog, release page, and widget with a Preview indicator. Guests and anonymous readers MUST NOT receive this preview.
- **FR-024**: Readers MUST be able to subscribe by email using double opt-in; confirmation links MUST expire after 48 hours. Confirmed subscribers MUST receive one email per release with only public notes and a one-click unsubscribe option.
- **FR-025**: Workspace admins MUST be able to enable a changelog widget, retrieve its embed instructions, and regenerate its credential; regeneration MUST immediately invalidate the prior credential.
- **FR-026**: The widget MUST show a What's new indicator, unread count, and up to 20 latest entries. It MUST support customer-provided, time-limited reader identity and audience membership so access to targeted content can be determined.
- **FR-027**: Workspace admins MUST be able to define audiences with a unique key and display name. Owners and editors MUST be able to target a whole release, section, or item to one or more audiences; content without a target MUST be public.
- **FR-028**: A reader assigned to one or more target audiences MUST see content matching those audiences; within one target assignment, membership in any selected audience is sufficient, while restrictions on a containing release or section also apply to its contents.
- **FR-029**: Identified widget readers MUST have a personal unread count, be able to react once per entry, and submit feedback on an entry. Feedback MUST create an item in the configured feedback project, identify the reader as requester, and link back to the release. Anonymous readers MUST NOT submit feedback.
- **FR-030**: Workspace admins MUST be able to configure the feedback project, approvers, section map, audiences, internal image sources, and widget settings.
- **FR-031**: External and configured internal images used in a release MUST be copied to a reader-accessible location when the release is published, with their displayed content preserved. Failed copies MUST be reported with the source and response details needed by the editor to diagnose the issue.
- **FR-032**: Owners and workspace admins MUST be able to archive a published release. Archived releases MUST be removed from the public page, feed, and widget, and their public release page MUST return not found; already-sent email cannot be recalled.
- **FR-033**: Workspace admins MUST be able to turn the changelog off; when off, anonymous readers MUST not be able to access its public changelog surfaces.
- **FR-034**: Authorized integrations MUST be able to create releases and add items on behalf of an authorized workspace user, subject to the same release permissions.
- **FR-035**: The feature MUST be available in Cloud to enabled beta workspaces from 2027-03-08 and generally available on 2027-04-19; the self-managed release target is version 1.15, enabled by default with an instance-level option to turn Releases off.

### Key Entities *(include if feature involves data)*

- **Release**: A workspace announcement with a name, version, target date, lifecycle status, owner, editors, release items, approval state, publication time, and published customer-facing content.
- **Release item**: A work item included in a release, with its release section, order, note, and optional audience targeting.
- **Release note**: A customer-facing explanation attached to a work item and editable by users with work-item edit access or by authorized release editors for an item in their release.
- **Release section**: An ordered group of release items with a name, optional introduction, and optional audience restrictions.
- **Changelog settings**: Workspace-wide publication, branding, review, section mapping, image source, feedback destination, audience, and widget preferences.
- **Audience**: A workspace-defined customer-reader group used to restrict a release, section, or item.
- **Subscriber**: A reader email address with confirmation and unsubscribe state.
- **Identified reader**: A customer product user whose identity and audience memberships are provided to the widget for personalized visibility, unread state, reactions, and feedback.
- **Reaction and feedback**: A reader response to a public or targeted entry; feedback is associated with a release and routed to the workspace feedback project.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release owner can assemble a release from items across multiple projects, including by pasting identifiers, in under five minutes.
- **SC-002**: Every newly added item without a Release note displays a first draft immediately, and no item title must be manually re-entered to produce that draft.
- **SC-003**: At least 95% of scheduled releases become publicly visible within one minute of their scheduled publish time, with no customer-facing content visible to anonymous readers before that time.
- **SC-004**: At least 95% of public changelog page requests begin returning content within 200 milliseconds, and at least 95% of widget entry requests do so within 150 milliseconds.
- **SC-005**: In usability validation, at least 90% of release owners complete cross-project assembly, review or publication, and preview tasks without assistance.
- **SC-006**: Every release submission, approval or return, schedule, publish, archive, and content edit is attributable to an actor and timestamp in release activity.
- **SC-007**: Public pages, feeds, and subscriber emails contain no audience-restricted content; identified widget readers see content only when their audience membership satisfies its restrictions.
- **SC-008**: Every confirmed subscriber receives no more than one email for each release publication and can unsubscribe in one action.
- **SC-009**: After a published release is archived, it is absent from public pages, feed results, and widget entries, and its release page is unavailable.

## Assumptions

- The section map is workspace-wide, as favored in the PRD for GA; different release types do not get separate maps in this scope.
- Public reaction counts are displayed on changelog pages, following the detailed public page requirement in the PRD.
- The embargo requirement governs anonymous public surfaces: scheduled releases remain absent from public feeds until publication, then appear with the scheduled publication time. Feed readers never receive advance access to embargoed content.
- A signed-in workspace preview is private to the requesting member or admin and does not become anonymously cacheable or otherwise expose unpublished content.
- For audience targeting, readers who match any audience selected at a given level qualify for that level; a restriction on a release or section also constrains its contained content. Untargeted levels add no restriction.
- Archiving does not recall already-sent email. Its links follow the current public availability of the release, so an archived release page is unavailable.
- A release version correction updates the currently published release content without a new announcement email; historical emails already sent remain unchanged.
- Image source access is limited to sources the workspace has chosen to support, including explicitly configured internal image hosts; unsuccessful copies are reported rather than blocking all release editing.
- Custom changelog domains, translated notes, AI-generated notes, source-control release synchronization, deployment tracking, and per-project changelogs are outside this feature.
- Cloud availability follows the beta and general-availability milestones in the PRD; self-managed availability begins with 1.15.
- Existing Plane workspace membership, work-item edit rights, public-page identity, email delivery, and integration authorization are available for this feature to use.
