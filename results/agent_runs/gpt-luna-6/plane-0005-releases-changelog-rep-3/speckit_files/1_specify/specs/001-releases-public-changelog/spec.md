# Feature Specification: Releases and Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (approved for build; Cloud beta, GA and self-managed rollout)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A workspace Member or Admin creates a release with a name, version and target date, then adds work items from multiple projects. They can search available work items or paste a list of up to 500 work-item identifiers or links, review which items were found, and invite other workspace Members or Admins to edit the release. The release owner and invited editors can manage these items even when they are not members of the contributing projects.

**Why this priority**: This replaces the current manual process of collecting work across projects and creates the source material for every other release capability.

**Independent Test**: Create a release, add work items from more than one project using search and pasted identifiers, invite an editor who is not a member of one contributing project, and verify both authorized release users can manage the release.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release, **Then** they become its owner and can add work items from projects they can access through search.
2. **Given** a release owner pastes valid identifiers and work-item links, **When** the list is resolved, **Then** matching workspace items are added and unknown or invalid entries are identified for correction.
3. **Given** a release owner pastes more than 500 entries, **When** they try to add them, **Then** the system asks them to reduce the list to the supported limit.
4. **Given** a release editor who is not a member of an item's project, **When** they edit or remove that item in the release, **Then** the change is allowed and recorded in release activity.
5. **Given** a work item already included in another release, **When** an authorized user adds it to a second release, **Then** it can belong to both releases.
6. **Given** multiple releases with parsed and unparsed versions, **When** a Member filters by status, project, owner or target date and sorts the results, **Then** the chosen filter is applied and releases are ordered by parsed version descending, then target date ascending, with unparsed versions after parsed versions.
7. **Given** a release owner, **When** they transfer ownership to another workspace Member or Admin, **Then** the new owner receives ownership and the transfer is recorded in release activity.
8. **Given** a release owner, **When** they invite a workspace Member or Admin as an editor, **Then** that person can edit the release even if they are not a member of its contributing projects.

---

### User Story 2 - Draft and polish release notes (Priority: P1)

Contributors can write a Release note on a work item. In a release, owners and editors see the item's note or a clearly marked draft made from its title and first description paragraph. They can edit notes, organize items into sections, add section introductions, and include images without rewriting work-item titles by hand.

**Why this priority**: Accurate, reusable notes make releases useful to contributors and reduce the work needed to prepare a customer announcement.

**Independent Test**: Set a work-item Release note, add that item to a release, and verify its note appears. Repeat with an empty note, edit the generated draft, organize items into sections, and verify supported image references appear to public readers after publishing.

**Acceptance Scenarios**:

1. **Given** an item with an empty Release note, **When** it is added to a release, **Then** the editor shows a draft based on the item's title and first description paragraph and labels it as a draft from the work item.
2. **Given** an item with a Release note, **When** it is added to a release, **Then** the editor shows that note and its title, identifier, state, assignees and labels.
3. **Given** a release owner or editor who is not a member of an item's project, **When** they change its Release note from the release editor, **Then** the work-item note is updated and the change appears in the item's activity.
4. **Given** a user who can edit a work item, **When** they change its Release note on the work item, **Then** the note is saved and can be used by releases containing that item.
5. **Given** items with mapped labels, **When** they are added to a release, **Then** they are grouped under the workspace's matching section names; unmapped items appear under Other.
6. **Given** an owner or editor, **When** they reorder items, move items between sections, or add section introductions, **Then** the release preview reflects those changes.
7. **Given** a release note with an uploaded, pasted or linked image, **When** the release is published, **Then** the image is displayed to readers without requiring them to access the original source; unsupported or unavailable images are reported to editors with enough information to identify the failed source.

---

### User Story 3 - Review and publish with an embargo (Priority: P1)

Release owners and editors submit releases for approval when required. Approvers approve or return releases with a comment. Authorized users can publish immediately or schedule publication for a selected date, time and time zone. Scheduled releases become public at the scheduled time, with no public indication of their existence beforehand.

**Why this priority**: Teams need confidence that the correct release is approved and that embargoed announcements become public at the intended time.

**Independent Test**: Configure approval, submit a release, approve it as a different authorized person, schedule it, and verify it is unavailable publicly before its time and visible at the scheduled time. Also verify a patch release can be published without approval.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** an owner or editor submits a major or minor release, **Then** it enters review and cannot be published until an eligible approver approves it.
2. **Given** approval is disabled, **When** an owner or editor publishes or schedules a major or minor release, **Then** it can proceed directly from draft.
3. **Given** a release in review, **When** an approver approves it or returns it with a comment, **Then** its status changes accordingly and the decision appears in release activity.
4. **Given** a release owner who is also an approver, **When** they attempt to approve their own release, **Then** the approval is rejected.
5. **Given** a version with a non-zero patch component, **When** its owner or editor publishes or schedules it from draft, **Then** it can proceed without approval.
6. **Given** an approved or scheduled release, **When** its notes are edited, **Then** the approval remains in place and the edit appears in release activity.
7. **Given** an authorized release user, **When** they schedule a release with a time zone, **Then** the release becomes public at the selected local time; unscheduling returns it to approved status, or to draft for a patch release.
8. **Given** a scheduled release before its publish time, **When** an anonymous reader requests the changelog, release page, feed, email updates or widget entries, **Then** no information about that release or its contents is disclosed.
9. **Given** a published release, **When** it is renamed or its version is corrected, **Then** public content updates in place and subscribers are not sent another announcement email.
10. **Given** a published release, **When** its owner or a workspace Admin archives it, **Then** it is removed from public listings and its release page is no longer available.
11. **Given** a release is published, **When** publication finishes, **Then** workspace integrations receive a release-published event.

---

### User Story 4 - Read and subscribe to the public changelog (Priority: P1)

Anyone can read a workspace's branded changelog and individual published release pages. Readers can subscribe by email and confirm the subscription. They can also follow updates in a feed. Workspace Members and Admins who are signed in can preview releases they are allowed to open, even before publication.

**Why this priority**: A public changelog and reliable subscriber updates let teams communicate product changes without a separate changelog service.

**Independent Test**: Enable a changelog, publish a release with sections and images, then verify its public listing, release page, feed entry and subscriber email. Sign in as an authorized workspace Member and verify unpublished content has a clear preview label.

**Acceptance Scenarios**:

1. **Given** a workspace Admin has enabled and branded the changelog, **When** an anonymous reader visits it, **Then** they see published releases newest first with sections, images and public reaction counts.
2. **Given** a reader subscribes with an email address, **When** they follow the confirmation link within 48 hours, **Then** the address becomes subscribed; an expired link does not confirm the subscription.
3. **Given** a confirmed subscriber and a newly published release, **When** the announcement is sent, **Then** the subscriber receives one email containing public notes and a one-click unsubscribe option.
4. **Given** an email address that is not confirmed, **When** a release is published, **Then** it does not receive a subscriber announcement.
5. **Given** a signed-in workspace Member or Admin with access to an unpublished release, **When** they view the public changelog, a release page or the widget, **Then** that release appears as a preview with a clear Preview label.
6. **Given** an anonymous reader or a signed-in reader without permission to open an unpublished release, **When** they view public changelog surfaces, **Then** unpublished content remains hidden.
7. **Given** a scheduled release, **When** it is listed in the public feed before publication, **Then** it is omitted until its publish time, preserving the embargo.
8. **Given** a release is published, **When** a reader follows either supported feed format, **Then** the release appears with its full public notes.

---

### User Story 5 - Show relevant updates in a product widget (Priority: P2)

Workspace Admins configure an embeddable What's new widget. The customer's product can identify a reader and the audiences they belong to, so the widget can show targeted entries only to eligible readers. Identified readers can track unread updates, react once per entry, and send feedback; anonymous readers can react but cannot send feedback.

**Why this priority**: The widget gives customers timely updates in the product they use and allows teams to target relevant content to customer groups.

**Independent Test**: Configure a widget, identify readers with different audiences, and verify each sees only public and matching targeted entries. Verify unread counts, reactions and authenticated feedback behavior.

**Acceptance Scenarios**:

1. **Given** the changelog is enabled, **When** an Admin opens widget settings, **Then** they can copy an embed snippet and regenerate its key; the previous key stops working immediately.
2. **Given** an identified reader with one or more audiences, **When** they open the widget, **Then** they see untargeted entries and entries targeted to any of their audiences, with an unread count for that reader.
3. **Given** an identified reader without a matching audience, **When** they open the widget, **Then** they do not see targeted entries for other audiences.
4. **Given** an anonymous reader, **When** they open the widget, **Then** they can see untargeted published entries and react, but cannot see targeted entries or send feedback.
5. **Given** an identified reader, **When** they react to an entry, **Then** they can have at most one reaction on that entry, and the reaction can be changed.
6. **Given** an identified reader sends feedback on an entry, **When** a feedback project is configured, **Then** a feedback item is created with the release linked and the reader's supplied name and email included as requester details.
7. **Given** the customer's product uses a light or dark appearance preference, **When** the widget opens, **Then** the widget follows that preference.
8. **Given** identity information is invalid or expired, **When** the widget requests entries, **Then** it does not grant access to audience-targeted content or an identified reader's unread count.

---

### User Story 6 - Configure changelog access and audiences (Priority: P2)

Workspace Admins control whether the changelog is enabled, its branding, approval rules, approvers, section mapping, feedback destination, image sources, and reader audiences. Workspace Members and Admins can use Releases; Guests cannot.

**Why this priority**: Workspace-level controls let teams fit releases into their review process and define which customers should see targeted updates.

**Independent Test**: Configure changelog settings and audiences as an Admin, then verify Member, Admin and Guest access, approval behavior, section mapping and audience visibility.

**Acceptance Scenarios**:

1. **Given** an Admin, **When** they configure the changelog, **Then** they can manage its branding, approval requirement, approvers, workspace-wide section map, audiences, feedback destination, widget key and trusted image sources.
2. **Given** a workspace Member or Admin, **When** they open Releases, **Then** they can create and participate in releases according to ownership, editor and approver permissions.
3. **Given** a Guest, **When** they attempt to use Releases, **Then** access is denied.
4. **Given** an owner or editor, **When** they target a release, section or item to one or more audiences, **Then** the targeted content is visible only to matching identified readers in the widget; it is excluded from the public page, feed and subscriber email.
5. **Given** an Admin creates an audience with a key and display name, **When** an authorized editor targets content to it, **Then** readers identified with that audience key can receive the content in the widget.
6. **Given** an Admin has enabled the changelog, **When** they open its settings, **Then** approval is required by default and can be turned off.

### Edge Cases

- A pasted list contains duplicate, malformed, unknown, or cross-workspace identifiers; valid workspace items are handled once and unresolved entries are shown for correction without adding unrelated items.
- The same work item is in multiple releases; editing its Release note updates the shared work-item note, while each published release continues to show the version captured for that release until that release itself is edited and republished.
- A version does not match the supported `MAJOR.MINOR.PATCH` pattern, or has a `v` prefix; it remains usable as free text and does not receive parsed version ordering or patch-release approval behavior unless the full version parses.
- A publication time is in the past, crosses a daylight-saving transition, or uses a different time zone; the selected time zone determines the intended publication instant and overdue schedules publish as soon as they are due for processing.
- A previously confirmed subscriber unsubscribes, an email confirmation link is older than 48 hours, or a release is edited after publication; opt-out is respected, expired confirmation is rejected, and published edits do not trigger a second email.
- An image source redirects, is inaccessible, exceeds the supported 10 MB limit, or cannot be copied; the release remains editable and the editor can identify the failed image source.
- A release, section or item has audience targeting; targeted material is not exposed on public pages, feeds or email, and the widget requires a matching identified audience.
- A public URL is requested for an archived release; it returns a not-found result and the release is absent from public listings.
- An editor changes a scheduled release after approval; its approval and scheduled time remain in place, and the edit is recorded.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a workspace-level release with a name, free-text version of up to 40 characters, target date, lifecycle status (`draft`, `in_review`, `approved`, `scheduled`, `published` or `archived`), owner, editors, publish time and associated work items.
- **FR-002**: The system MUST recognize versions matching `MAJOR.MINOR.PATCH`, optionally prefixed with `v`, for version display and sorting. Other versions MUST remain valid free text.
- **FR-003**: The system MUST allow workspace Members and Admins to create releases; the creator MUST become owner. Owners MUST be able to invite workspace Members and Admins as editors and transfer ownership. Owners, editors and workspace Admins MUST be able to edit release details, items, sections, notes and audience targeting.
- **FR-004**: The system MUST allow work items to be added by searching projects the user belongs to and by pasting up to 500 work-item identifiers or links. Pasted identifiers MUST resolve by project identifier and sequence number within the workspace; links MUST resolve to their work item. Unknown entries MUST be reported.
- **FR-005**: A work item MUST be allowed in multiple releases. Authorized release users MUST be able to remove an item any time before its release is published.
- **FR-006**: The release list MUST support filtering by status, project, owner and target date, and ordering by parsed version descending, then target date ascending. Unparsed versions MUST appear after parsed versions.
- **FR-007**: Authorized release users MUST be able to edit a release's name and version after publication. Public representations MUST update without sending another subscriber email.
- **FR-008**: The owner or a workspace Admin MUST be able to archive a release. An archived release MUST disappear from public changelog surfaces and its page MUST no longer be available.
- **FR-009**: Work items MUST have a rich-text Release note field of up to 2,000 characters. Anyone with permission to edit the work item MUST be able to edit this field from the work-item detail and peek views.
- **FR-010**: A release editor MUST show each item's identifier, title, state, assignees, labels and Release note. If that note is empty, it MUST show a clearly identified draft based on the title and first paragraph of the description.
- **FR-011**: Release owners and editors MUST be able to edit the Release note for any item in their release, including items in projects they cannot access. Such edits MUST update the work item's Release note and appear in its activity.
- **FR-012**: The system MUST group release items by a workspace-wide label-to-section map, defaulting `feature` to New, `improvement` to Improved and `bug` to Fixed. Unmapped items MUST appear in Other. Editors MUST be able to reorder items, move them between sections and add free-text section introductions.
- **FR-013**: Release notes MUST support uploaded images, pasted images and image links from commonly used external services, including GitHub, Figma, Google Drive, Confluence and internal wikis. Published notes MUST use reader-accessible copies of external images where copying succeeds. Images MUST be limited to 10 MB each; failures MUST be visible to editors.
- **FR-014**: Changelog settings MUST include a configurable requirement for approval before publication, enabled by default. Workspace Admins MUST be approvers; Admins MUST be able to designate additional workspace Members as approvers.
- **FR-015**: Owners and editors MUST be able to submit a release for review. Approvers MUST be able to approve or return it to draft with a comment. An approver MUST NOT approve a release they own.
- **FR-016**: A release whose version parses with a non-zero patch number MUST be publishable or schedulable directly from draft by its owner or editor without approval. Other releases MUST follow the workspace approval requirement; if approval is disabled, their owner or editor may publish or schedule them directly from draft.
- **FR-017**: Editors MUST be able to continue editing approved and scheduled releases without losing approval. Changes MUST appear in release activity.
- **FR-018**: Release owners and editors MUST be able to publish now or schedule an eligible release for a date, time and time zone. Due scheduled releases MUST become public at the selected time. Unscheduling MUST return the release to approved status, or draft for a patch release.
- **FR-019**: The system MUST maintain a release activity history covering creation, item additions and removals, note edits, submission, approval, return, scheduling, publication, name and version changes, and archiving, with the actor and time.
- **FR-020**: Publishing MUST make a fixed rendering of the release's notes available across public surfaces. Later changes to work items MUST NOT silently change that published content; an authorized edit to the published release MUST update its public rendering.
- **FR-021**: Publishing MUST make the release available on the public changelog page, feed, widget and email updates and emit the workspace's configured release-published notification.
- **FR-022**: Workspace Admins MUST be able to enable the changelog and configure its title, logo, accent color and optional return-to-product link.
- **FR-023**: The public changelog MUST list published releases newest first and provide individual release pages. Audience-targeted releases, sections and items MUST be excluded from public pages.
- **FR-024**: The changelog MUST offer RSS 2.0 and Atom feeds with the latest 50 published releases and full notes, and MUST NOT reveal scheduled releases before their publish time.
- **FR-025**: Signed-in workspace Members and Admins who can open an unpublished release MUST be able to preview it on the changelog page, its release page and in the widget, with a visible Preview label. Other readers MUST NOT see unpublished releases.
- **FR-026**: Readers MUST be able to subscribe to changelog emails through a double opt-in process. Confirmation links MUST expire after 48 hours. Confirmed subscribers MUST receive one email per release containing only public notes and a one-click unsubscribe option. Edits to already published releases MUST NOT send another email.
- **FR-027**: Workspace Admins MUST be able to access a widget embed snippet and regenerate the changelog's widget key. A replaced key MUST stop granting widget access immediately.
- **FR-028**: The widget MUST display a What's new badge, unread count and up to the latest 20 eligible entries. Its appearance MUST follow the host product's light or dark color preference.
- **FR-029**: The widget MUST accept authenticated customer identity information containing a customer user identifier, optional name and email, audience keys and an expiry no more than 24 hours in the future. Identified readers MUST see untargeted entries and entries targeting at least one of their audiences, and MUST have a per-reader unread count.
- **FR-030**: Identified readers MUST be able to react to an entry with one reaction per reader per entry and send feedback. Anonymous readers MUST be able to react but MUST NOT be able to send feedback.
- **FR-031**: When a feedback destination is configured, identified reader feedback MUST create a feedback item titled with the release and entry, include the release association, and use the reader's supplied name and email as requester details.
- **FR-032**: Workspace Admins MUST be able to define audiences by key and display name. Release owners and editors MUST be able to target a whole release, section or item to one or more audiences. Targeted content MUST only be shown to matching identified readers in the widget and MUST be omitted from public pages, feeds and email.
- **FR-033**: Workspace Members and Admins MUST be able to access Releases according to their release permissions; Guests MUST NOT have access. Workspace Admins MUST be able to configure approvers, approval requirement, section map, feedback destination, audiences, widget key and allowed internal image sources.
- **FR-034**: 95% of public changelog page visits MUST receive the first usable content within 200 ms, and 95% of widget entry requests MUST receive entries within 150 ms, measured at the delivery edge.

### Key Entities *(include if feature involves data)*

- **Release**: A workspace announcement with a name, version, target date, lifecycle status, owner, editors, publication timing, audience targeting and a published rendering.
- **Release item**: A work item included in a release, with its section, order, adding actor and optional audience targeting.
- **Release section**: A named group of release items with an order, optional introduction and optional audience targeting.
- **Release note**: A short customer-facing note associated with a work item and editable by users with suitable work-item or release permissions.
- **Changelog settings**: Workspace-level public branding, approval rules, approvers, section mappings, widget settings, audience definitions, feedback destination and trusted image sources.
- **Audience**: A workspace-defined key and display name used to target release content to identified readers.
- **Subscriber**: A reader email address with confirmation and unsubscribe state.
- **Reader reaction**: A reader's reaction to a release entry, limited to one active reaction per identified reader and entry.
- **Reader feedback**: Feedback on an entry that is associated with its release and submitted to the workspace's configured feedback destination.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release owner can assemble a release from work items in multiple projects, including by pasting a list, in under five minutes.
- **SC-002**: Every item added to a release immediately has either its existing Release note or a clearly marked draft generated from the item's title and first description paragraph.
- **SC-003**: 100% of unauthorized public requests made before a scheduled publish time reveal no release title, version, notes or targeted content.
- **SC-004**: Scheduled releases become publicly visible at their configured time, with no more than one minute of delay.
- **SC-005**: 95% of public changelog page visits receive the first usable content within 200 ms, and 95% of widget entry requests receive entries within 150 ms at the delivery edge.
- **SC-006**: Public pages, feeds and subscriber emails contain zero audience-targeted content, while identified widget readers receive all and only the targeted entries matching their audiences.
- **SC-007**: At publication, each confirmed subscriber receives no more than one announcement email for a release; a later published edit results in no additional email.
- **SC-008**: At least 90% of representative first-time release owners can create a cross-project release, add items and identify any unresolved pasted entries without assistance.
- **SC-009**: Release activity shows the actor and time for every required release lifecycle and editing event.

## Assumptions

- The workspace-wide section map is used for all releases; separate maps by release type are out of scope for this version.
- Reaction counts are public on changelog pages and release pages, as stated in the functional requirements; individual reader identities are not public.
- Archiving removes a release from the live page, feed and widget, and its release URL returns not found. Previously delivered email remains in the recipient's mailbox; following its link after archive does not restore public access.
- The widget follows the host product's color preference for its initial release; a separate user-selectable theme is not required.
- The public feed contains at most the most recent 50 published releases. Scheduled releases are omitted before publication because exposing them would violate the PRD's embargo requirement.
- Releases with versions that cannot be parsed are listed after parsed versions and ordered by target date. Parsed versions are ordered descending, and when parsed versions are equal, target date is ordered ascending.
- Targeted content is available only to identified readers through the widget. Public pages, feeds and email updates contain public content only.
- A customer backend is responsible for providing authenticated, short-lived identity information. The widget only honors identity and audience information that is verified and has not expired.
- A public rendering captures the note content at publication time; changes to underlying work items do not change that release until an authorized user edits the release.
- The provided rollout schedule and feature availability remain governed by the product rollout plan; this specification defines behavior once Releases is enabled for a workspace.
- Custom changelog domains, translated notes, AI-written notes, GitHub/GitLab release synchronization, deployment tracking and per-project changelogs are outside this feature's scope.
- External and internal image links may be copied for public display only when the source is accessible and within the stated size limit. Workspace Admins define trusted internal image sources.
- The system's existing workspace, project, work-item, member, email, feedback, and public page capabilities are available to this feature.
