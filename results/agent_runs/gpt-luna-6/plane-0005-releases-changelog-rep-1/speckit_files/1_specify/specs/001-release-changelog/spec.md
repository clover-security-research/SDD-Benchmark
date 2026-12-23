# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-release-changelog`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Approved product requirements document, “Releases & Public Changelog” (revision 6).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release across projects (Priority: P1)

A workspace Member or Admin creates a release, adds work items from multiple projects, assigns editors, and prepares a single release without needing membership in every contributing project. The owner can find items, paste a list of up to 500 work-item identifiers or links, and correct any entries Plane cannot resolve.

**Why this priority**: Collecting work from across projects is the foundation for producing release notes in Plane and replaces manual spreadsheet collection.

**Independent Test**: Create a release, add items from multiple projects by search and paste, and verify that resolved items appear once while invalid entries are reported for correction.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release and add items from multiple projects, **Then** the release is created with them as owner and each selected item appears in the release.
2. **Given** a release editor pastes a list of valid identifiers and links mixed with unknown entries, **When** Plane resolves the list, **Then** valid work items are added and unknown entries are identified without preventing the valid items from being added.
3. **Given** a release owner, **When** they invite a workspace Member as an editor or transfer ownership, **Then** the invited person can edit the release and the new owner is recorded.
4. **Given** an item already belongs to another release, **When** an editor adds it to this release, **Then** it remains in both releases.

---

### User Story 2 - Draft and polish release notes (Priority: P1)

Contributors can write a short Release note on a work item. Release owners and editors see that note while assembling a release, can edit it there even if they do not belong to the item's project, and can arrange notes into sections with optional introductions and images.

**Why this priority**: Release notes turn tracked work into customer-facing information without requiring teams to retype every title or work-item description.

**Independent Test**: Add work items with and without Release notes to a release, edit notes as a release editor who lacks project membership, and verify drafts, sections, and images in the rendered release.

**Acceptance Scenarios**:

1. **Given** a work item with a Release note, **When** an editor adds it to a release, **Then** the note appears with the item's identifier, title, state, assignees, and labels.
2. **Given** a work item without a Release note, **When** an editor views it in a release, **Then** a clearly marked draft is shown using the title and first paragraph of its description.
3. **Given** a release owner or editor who cannot edit the source project, **When** they change the item's Release note in the release, **Then** the work item's Release note is updated and the change is recorded on the item.
4. **Given** an item with labels covered by the workspace section map, **When** it is added to a release, **Then** it is grouped under the mapped section; an unmapped item is placed under “Other.”
5. **Given** a release editor, **When** they move an item between sections, add section text, or include an image from an upload, pasted image, or image link, **Then** the rendered release reflects those changes.
6. **Given** an image hosted on an external or administrator-designated internal image host, **When** the release is published, **Then** the public copy displays the image without depending on the reader's access to the source host; if copying fails, the editor can see a useful failure detail.

---

### User Story 3 - Review, schedule, and publish a release (Priority: P1)

Release owners and editors submit releases for approval when required, approvers approve or return them with a comment, and authorized owners or editors publish immediately or schedule a release for a specific time and time zone. Patch releases can bypass review as described below.

**Why this priority**: Review and precise scheduling let teams coordinate launches and honor embargoes, while patch releases retain a fast path for urgent fixes.

**Independent Test**: Exercise both a review-required release and a patch release, including approval, return, scheduling, unscheduling, and publication at the configured time.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** an owner or editor submits a major or minor release, **Then** it enters review and can be approved or returned with a comment only by an authorized approver.
2. **Given** an approver owns a release, **When** they try to approve it, **Then** approval is refused.
3. **Given** a version that parses as a patch release with a non-zero patch number, **When** its owner or editor publishes or schedules it from draft, **Then** it does not require approval.
4. **Given** an approved release or an eligible patch release, **When** an owner or editor schedules it with a date, time, and time zone, **Then** it becomes public at that scheduled time and not earlier.
5. **Given** a scheduled release, **When** an authorized editor unschedules it, **Then** it returns to its prior eligible state: approved when approval was required, or draft for a patch release.
6. **Given** a release is approved or scheduled, **When** an editor continues to polish its notes, **Then** approval remains in place and the edits appear in the release activity history.
7. **Given** any release activity, **When** an owner or workspace admin views its history, **Then** creation, item changes, note edits, review decisions, scheduling, publishing, renaming, version changes, and archiving show the actor and time.

---

### User Story 4 - Read and preview the public changelog (Priority: P1)

Anyone can read a workspace's enabled changelog and release pages, subscribe to release updates, or follow its feed. Signed-in workspace Members and Admins can preview releases they are allowed to open in Plane before publication.

**Why this priority**: A public changelog gives customers and partners a reliable source for shipped changes, while preview lets teams review the reader experience before launch.

**Independent Test**: Enable a changelog, publish and schedule releases, inspect its public pages and feed as an anonymous reader, and inspect permitted drafts as a signed-in workspace Member.

**Acceptance Scenarios**:

1. **Given** an enabled changelog, **When** a reader opens it, **Then** they see published releases newest first with their public sections, images, and reaction counts, using the workspace branding and optional return-to-product link.
2. **Given** a published release, **When** a reader opens its release page or feed, **Then** the published notes are available at a stable release URL and in the feed's full note content.
3. **Given** a scheduled release, **When** an anonymous reader checks the page or feed before its publish time, **Then** no information about that release is exposed; once its publish time arrives, it appears on the public surfaces.
4. **Given** a signed-in workspace Member or Admin who can open an unpublished release in Plane, **When** they view the changelog, release page, or widget, **Then** the release is rendered in place with a “Preview” indicator; other readers do not see it.
5. **Given** an email address submitted for updates, **When** its owner confirms using the link within 48 hours, **Then** the address is subscribed; after a release is published, the subscriber receives one email without audience-targeted content and can unsubscribe with one action.
6. **Given** a published release is archived, **When** readers revisit the changelog, feed, widget, or release URL, **Then** the archived release is removed and its public release URL is unavailable.
7. **Given** a published release's name or version is corrected, **When** public readers revisit its page and feed, **Then** they see the correction in place and subscribers do not receive another announcement email.

---

### User Story 5 - Show relevant updates in a customer's app (Priority: P2)

Workspace admins set up an embeddable “What's new” widget. A customer's app can identify a reader and the audiences they belong to, so that reader sees applicable targeted updates, has an individual unread count, can react, and can send feedback.

**Why this priority**: The widget and audience controls let teams replace separate in-app announcement tools and share restricted updates only with the intended customer groups.

**Independent Test**: Configure a widget, identify test readers with different audience memberships, and verify visible entries, unread counts, reactions, and feedback permissions for each reader.

**Acceptance Scenarios**:

1. **Given** an enabled changelog, **When** a workspace admin opens widget settings, **Then** they can copy the embed instructions and regenerate the widget credential; the previous credential stops working immediately.
2. **Given** a customer app identifies a reader with valid, unexpired identity information and audience memberships, **When** the reader opens the widget, **Then** the latest 20 eligible entries and that reader's unread count are shown.
3. **Given** a targeted release, section, or item, **When** an identified reader belongs to any audience assigned to that content, **Then** they can see it in the widget; readers outside those audiences cannot.
4. **Given** anonymous or identified readers, **When** they react to an entry, **Then** each reader can have at most one reaction per entry; only identified readers can send feedback.
5. **Given** an identified reader submits feedback, **When** it is accepted, **Then** a feedback item is created in the configured workspace feedback project with the reader's contact details and the related release.

---

### User Story 6 - Configure release and changelog access (Priority: P2)

Workspace admins control whether the changelog is enabled, its branding, approval requirements and approvers, section mappings, audiences, feedback destination, and approved internal image hosts. Members and Admins can use Releases; Guests cannot.

**Why this priority**: Workspace-level controls let each team apply its own review process, branding, and audience rules while protecting release work from unauthorized access.

**Independent Test**: Configure the workspace settings as an Admin, verify the resulting release and public behavior, and confirm access is denied to Guests and unauthorized users.

**Acceptance Scenarios**:

1. **Given** a workspace Admin, **When** they configure changelog settings, **Then** the selected branding, section map, approvers, approval requirement, feedback destination, audiences, and internal image hosts govern the workspace changelog.
2. **Given** approval requirements have not been changed, **When** a release is submitted, **Then** approval is required by default.
3. **Given** a workspace Guest or a user without release-level permission, **When** they attempt to access or modify releases, **Then** access is denied; workspace Members, Admins, owners, editors, and approvers receive only the permissions defined for their role.

### Edge Cases

- A pasted list contains more than 500 entries, duplicate identifiers, malformed links, unknown work items, or items from another workspace.
- A release has an unparseable version, a version with a `v` prefix, or versions with equal parsed values; it still remains usable and is sorted using the specified fallback fields.
- An editor removes an item before publication, or the same item is included in multiple releases.
- A release is edited after approval, scheduled, or published; an archived release is later revisited through a previously shared link.
- Approval is disabled, an approver is also the owner, or a release is a patch version with a non-zero patch component.
- A scheduled time falls in a daylight-saving transition, has already passed, or is changed or cancelled near its scheduled time.
- A public page, feed, email, or anonymous widget request encounters audience-targeted material; none of that material may be disclosed through the public surface.
- An identity credential is expired or invalid, the reader has no matching audience, or an anonymous reader attempts to send feedback.
- An image link redirects, is inaccessible, exceeds the allowed image size, or fails to copy; publication remains reviewable and reports the failure to the editor.
- A subscriber does not confirm within 48 hours, unsubscribes, or an email delivery is retried; unconfirmed or unsubscribed addresses do not receive release emails, and a subscriber receives no duplicate email for one release.
- The workspace changelog is disabled, its widget credential has been regenerated, or a published release is archived; public access follows the current setting and credential state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Workspace Members and Admins MUST be able to create a release with a name, free-text version of up to 40 characters, target date, owner, editors, publish time, and associated work items. The creator MUST become its owner. A release MUST have one of these statuses: draft, in review, approved, scheduled, published, or archived.
- **FR-002**: The system MUST recognize versions in `MAJOR.MINOR.PATCH` form, optionally prefixed with `v`, for version display, sorting, and patch-release behavior; releases with other versions MUST remain usable.
- **FR-003**: A release owner MUST be able to invite any workspace Member or Admin as an editor and transfer ownership. Guests MUST NOT have access to Releases.
- **FR-004**: Release owners and editors MUST be able to find work items in projects they belong to and add them to a release.
- **FR-005**: Release owners and editors MUST be able to paste up to 500 work-item identifiers or links at once. Identifiers MUST resolve within the workspace by project identifier and item sequence; links MUST resolve to the linked work item. Unresolved entries MUST be reported without discarding resolved entries.
- **FR-006**: A work item MUST be allowed in multiple releases. It MUST be removable from a release any time before that release is published.
- **FR-007**: The release list MUST support filtering by status, project, owner, and target date, and sorting by parsed version followed by target date.
- **FR-008**: Owners, editors, and workspace Admins MUST be able to edit a release's name and version after publication. Changes MUST update public content in place and MUST NOT trigger a new subscriber email.
- **FR-009**: An owner or workspace Admin MUST be able to archive a release. An archived release MUST be removed from the public changelog, feed, and widget, and its public release URL MUST become unavailable.
- **FR-010**: Each work item MUST have an optional rich-text Release note of no more than 2,000 characters. Anyone who can edit that work item MUST be able to edit its Release note from the item detail and peek view.
- **FR-011**: Each release item MUST show its identifier, title, state, assignees, labels, and Release note. If the Release note is empty, the release MUST show a clearly identified draft made from the work-item title and first description paragraph.
- **FR-012**: Release owners and editors MUST be able to write or edit the Release note of any item in their release even when they lack membership in its project. Those changes MUST update the work item's Release note and activity.
- **FR-013**: Items MUST be grouped according to a workspace-wide label-to-section map, with unmapped items placed in “Other.” The default mappings MUST be `feature` to “New,” `improvement` to “Improved,” and `bug` to “Fixed.” Editors MUST be able to reorder items, move them between sections, and add free-text section introductions.
- **FR-014**: Release notes MUST support uploaded images, pasted images, and pasted image links, including images from common hosted design, file-sharing, source-control, and internal wiki services.
- **FR-015**: Workspace Admins MUST be able to configure which internal image hosts are eligible for image copying. Published notes MUST use publicly accessible copies where available; failures MUST retain the source link and provide editors with the image URL, response status, and a brief response detail.
- **FR-016**: Workspace Admins MUST be able to enable or disable the changelog and configure its title, logo, accent color, optional return-to-product link, section map, approvers, approval requirement, feedback destination, audiences, widget credential, and internal image hosts.
- **FR-017**: The workspace MUST require approval by default. Workspace Admins MUST be approvers, and Admins MUST be able to designate additional workspace Members as approvers.
- **FR-018**: Owners and editors MUST be able to submit a release for review. Approvers MUST be able to approve or return a submitted release with a comment. An approver MUST NOT approve a release they own.
- **FR-019**: A patch release whose parsed patch number is greater than zero MUST be publishable or schedulable directly from draft by its owner or editor without approval. Other releases MUST follow the workspace approval requirement.
- **FR-020**: Owners and editors MUST be able to publish an eligible release immediately or schedule it with a date, time, and time zone. Scheduled releases MUST become public at the scheduled time and remain private before it. Unscheduling MUST return an approved release to approved status and a patch release to draft.
- **FR-021**: Editors MUST be able to continue editing an approved or scheduled release without losing its approval. All release changes and workflow actions MUST be recorded with the actor and time in the release activity history.
- **FR-022**: A published release MUST represent the notes as they stood at publication, so later changes to source work items do not silently alter public notes. Editing a published release MUST update its public content in place.
- **FR-023**: Publishing MUST make eligible release content available on the public changelog, release page, feed, and widget; send one update to each confirmed subscriber; and record the publication in release activity.
- **FR-024**: The public changelog MUST list published releases newest first with sections, images, and reaction counts. It MUST offer branded release pages at stable version-based paths.
- **FR-025**: The public feed MUST provide the latest 50 published releases with full notes. Scheduled releases MUST remain absent from the public feed until their publish time to preserve the embargo.
- **FR-026**: Signed-in workspace Members and Admins who can access an unpublished release in Plane MUST be able to preview draft, in-review, approved, and scheduled releases on the public changelog, release page, and widget with a visible Preview indicator. Other readers MUST NOT see those releases.
- **FR-027**: Readers MUST be able to subscribe to changelog emails through double opt-in. Confirmation links MUST remain valid for 48 hours. Each confirmed subscriber MUST receive one email per published release without audience-targeted content and MUST be able to unsubscribe with one action.
- **FR-028**: Workspace Admins MUST be able to obtain an embeddable “What's new” widget for the workspace. The widget credential MUST be generated when the changelog is enabled and MUST be regenerable; regeneration MUST immediately invalidate the former credential.
- **FR-029**: The widget MUST show a “What's new” badge, unread count, and up to the latest 20 eligible entries. Its customer app integration MUST support identifying a reader with a signed, time-limited credential that expires within 24 hours and includes reader identity and audience membership.
- **FR-030**: Workspace Admins MUST be able to define audiences with a unique key and display name. Owners and editors MUST be able to target an entire release, section, or item to one or more audiences.
- **FR-031**: An identified reader MUST see entries targeted to at least one of their audiences and MUST have a per-reader unread count. An entry, section, or release targeted to an audience MUST NOT be shown to readers outside its assigned audiences.
- **FR-032**: Untargeted release content MUST be public. Audience-targeted content MUST NOT appear on the public changelog page, feed, or subscriber email; it MUST appear only in the widget for identified readers with a matching audience.
- **FR-033**: Readers MUST be able to add at most one emoji reaction per entry. Only identified readers MUST be able to send feedback. Accepted feedback MUST create an item in the configured workspace feedback project with the reader's name and email and a link to the related release.
- **FR-034**: For readers, the public changelog page MUST return its initial content within 200 milliseconds at the 95th percentile, and eligible widget entries MUST be available within 150 milliseconds at the 95th percentile.
- **FR-035**: Authorized workspace integrations MUST be able to create releases and add work items under the permissions of the represented workspace user. When a release is published, the workspace MUST be notified through its configured release-published event subscription.

### Key Entities *(include if feature involves data)*

- **Release**: A workspace-level planned or published delivery, with a name, version, target date, owner, editors, status, items, approval and schedule history, and audience targeting.
- **Release item**: A work item associated with a release, including its section, order, note, and audience targeting.
- **Release note**: A contributor-authored or release-editor-authored summary attached to a work item and used when preparing a release.
- **Release section**: A named, ordered grouping of release items with an optional introduction and audience targeting.
- **Changelog settings**: Workspace preferences for public branding, approvals, sections, audiences, widget access, feedback, and trusted image hosts.
- **Audience**: A workspace-defined customer group identified by a key and display name, used to target release content.
- **Subscriber**: A reader email address with confirmation and unsubscribe status for changelog updates.
- **Reader reaction and feedback**: A reader's emoji response or identified-reader comment about a published entry.
- **Published release content**: A stable rendering of release notes and audience rules at publication, updated only when the release itself is intentionally edited.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release owner can create a release and populate it with 50 valid pasted work-item identifiers in under five minutes, with unresolved entries clearly identified.
- **SC-002**: Every item added to a release displays either its existing Release note or an immediately available, clearly labeled draft derived from the work item.
- **SC-003**: A scheduled release is visible on public surfaces at its scheduled minute and has no publicly visible information before that minute.
- **SC-004**: In audience access checks, readers outside a targeted audience receive zero targeted entries through the changelog page, feed, email, or widget.
- **SC-005**: For readers, the public changelog initial response is within 200 milliseconds at the 95th percentile and widget entries are within 150 milliseconds at the 95th percentile.
- **SC-006**: A confirmed subscriber receives exactly one email for each published release, with one-step unsubscribe available in every email.
- **SC-007**: A reader can identify the release owner, reviewer, and publication history from the activity record, including actor and time for each recorded action.

## Assumptions

- The section map is workspace-wide, rather than varying by release type, following the PRD's stated preference for GA.
- Public reaction counts are displayed on the changelog page, following the functional requirement that public pages show reaction counts.
- Embargo requirements take precedence over the conflicting feed detail in the PRD: scheduled release information is not exposed in a public feed before its publish time.
- Existing workspace roles and work-item permissions determine access as stated in the PRD; release-level ownership, editor, and approver permissions supplement them.
- A patch release is determined from a version that parses as `MAJOR.MINOR.PATCH` with a non-zero patch number; unparseable versions follow the normal approval requirement.
- The public feed contains the latest 50 published releases. The widget follows the host app's color-scheme preference when no explicit theme choice is available.
- Archiving removes a release from public discovery surfaces, but does not recall email already delivered to a subscriber.
- Custom changelog domains, translated notes, AI-generated notes, external source-control release synchronization, deployment tracking, and project-specific changelogs are outside this feature's scope.
- The Cloud rollout follows the PRD's beta and GA milestones; self-managed availability follows the stated 1.15 release and instance-level feature control.
