# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-changelog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (doc rev 6, 2026-12-03, epic PRJ-2214). Give teams a first-class, workspace-level release object that collects work items from any number of projects; a Release note field on every work item; a release editor that drafts, groups and polishes notes; review, approval and immediate or scheduled publishing; a hosted public changelog page and feed; an embeddable in-app \"What's new\" widget with audience targeting, reactions and feedback; subscriber email; and workspace changelog settings."

References of the form *(PRD FR-n)* and *(PRD §n)* point to the source PRD for traceability. Where this specification decides something the PRD left open, or departs from the PRD, the decision is recorded under [Assumptions](#assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release from work across projects (Priority: P1)

A release manager opens *Releases* in the workspace, creates a release with a name, version and target date, and becomes its owner. They add work items with a search picker and by pasting a column of work-item identifiers or links copied from a spreadsheet. They invite colleagues as editors so the release can be completed by people who, between them, cover every contributing project.

**Why this priority**: The release object is the foundation everything else is built on. Without it there are no notes to write, nothing to approve and nothing to publish.

**Independent Test**: Create a release, add items by search and by pasting a mixed list of valid, unknown and inaccessible identifiers, invite an editor, and confirm the release shows the expected rows, the unresolved list and the right people.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release named `Web` with version `3.8.0` and a target date, **Then** the release exists in `draft`, they are its owner, and the version is shown as a parsed version badge.
2. **Given** a release owner who is a member of the projects involved, **When** they paste 46 work-item identifiers, **Then** all 46 appear as rows within seconds and the release can be assembled in under five minutes.
3. **Given** a pasted list containing an identifier that does not exist and an identifier from a project the person is not a member of, **When** the paste is resolved, **Then** both are listed as "not found or not available to you" with the same wording, and neither reveals anything about the work item.
4. **Given** a release whose owner is not a member of project `BILL`, **When** an editor who is a member of `BILL` adds `BILL-97`, **Then** the row appears in the release for the owner and the other editors.
5. **Given** a work item already in release `3.8.1`, **When** it is added to release `3.7.4`, **Then** it belongs to both.
6. **Given** a workspace Guest, **When** they try to open Releases or any release, **Then** they have no access.
7. **Given** a Releases list with many releases, **When** a member filters by status, project, owner or target date, **Then** only matching releases are shown, ordered by parsed version and then target date.

---

### User Story 2 - Write and organise the release notes (Priority: P1)

Contributors write a short Release note on the work item while they work. In the release editor, every item row shows its Release note; items without one show a draft built from the work item so nobody retypes a title. Owners and editors rewrite notes directly in the release editor, including for items in projects they are not members of, and arrange items into sections with an optional intro.

**Why this priority**: The notes are the product of the feature. A release with items but no usable notes delivers nothing to readers.

**Independent Test**: Add items with and without Release notes to a release, edit notes from both the work item and the release editor, move items between sections, and confirm the rendered notes and the work-item activity reflect every change.

**Acceptance Scenarios**:

1. **Given** a work item, **When** someone who can edit it opens the detail or peek view, **Then** a Release note field appears under the description and accepts rich text up to 2,000 characters.
2. **Given** an item in a release with an empty Release note, **When** the release editor is opened, **Then** the row shows a draft made from the item's title and the first paragraph of its description, marked *Draft from work item*.
3. **Given** a release editor who is not a member of an item's project, **When** they edit that item's Release note in the release editor, **Then** the change is saved to the work item's Release note, appears in the work item's activity under their name, and no other field of the work item becomes editable or visible to them.
4. **Given** a workspace section map (`feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*), **When** items are added, **Then** each item lands in the section mapped from its labels and unmapped items land in *Other*.
5. **Given** a release in the editor, **When** an editor drags an item to another section and adds a section intro, **Then** the arrangement and intro are kept and shown in the rendered notes.
6. **Given** a release that still has items showing an unaccepted *Draft from work item*, **When** someone submits or publishes it, **Then** they are shown those items and must confirm before the drafts go forward.

---

### User Story 3 - Review, approve and publish with an embargo (Priority: P1)

An owner or editor submits the release for review. An approver reads the rendered notes and approves or sends the release back with a comment. Once approved, the owner or an editor publishes it now or schedules it for a date, time and time zone. Nothing about the release is visible outside the workspace before that moment; at that moment it appears everywhere at once.

**Why this priority**: Controlled, on-time publishing is the reason regulated and launch-driven teams will adopt the feature; a leak before the embargo or an unreviewed publication would be disqualifying.

**Independent Test**: Take a release through submit → approve → schedule, verify as an anonymous visitor that no public surface shows any trace of it beforehand, and verify it appears on every public surface within one minute of the scheduled time.

**Acceptance Scenarios**:

1. **Given** approval is required and a `draft` release with a version such as `3.8.0`, **When** the owner tries to publish it, **Then** publishing is refused until an approver has approved it.
2. **Given** a release `in_review`, **When** an approver sends it back with a comment, **Then** it returns to `draft` and the comment is visible to the owner and editors.
3. **Given** a release `in_review`, **When** its owner, a former owner or the person who submitted it tries to approve it, **Then** the approval is refused even if that person is an approver.
4. **Given** an approved release scheduled for 2027-03-22 09:00 Europe/Oslo, **When** an anonymous visitor checks the changelog page, release URL, feed and widget at 08:59, **Then** none of them shows the release, its name, its version or its images, and its URL responds exactly as an unknown URL does.
5. **Given** the same release, **When** the clock reaches 09:00, **Then** within one minute it is on the changelog page, the feed and the widget, subscribers are sent the email, and the workspace's `release.published` event fires once.
6. **Given** an approved or scheduled release, **When** an editor fixes wording in a note, **Then** the approval stays in place and the edit is recorded in the release activity.
7. **Given** an approved or scheduled release, **When** an editor adds a work item or makes targeted content visible to more readers, **Then** the release needs approval again before it can publish and any schedule is withdrawn.
8. **Given** a scheduled release, **When** it is unscheduled, **Then** it returns to `approved` (or `draft` for a release that did not need approval).
9. **Given** any release, **When** a member opens its activity, **Then** they see who created, submitted, approved or sent back, scheduled and published it, and when.

---

### User Story 4 - Read the public changelog and feed (Priority: P1)

Anyone on the internet opens the workspace's changelog page and sees published releases, newest first, with their sections, notes and images. Each release has its own page. Feed readers follow the changelog feed.

**Why this priority**: The public page is the minimum customer-facing surface that lets a team stop using a separate changelog tool.

**Independent Test**: Publish two releases, open the changelog address and feed without signing in, and confirm they show exactly the public content of the published releases and nothing else.

**Acceptance Scenarios**:

1. **Given** a workspace with the changelog turned on and two published releases, **When** an anonymous visitor opens the changelog page, **Then** both releases are listed newest first with their sections, notes, images and reaction counts, under the workspace's title, logo and accent colour.
2. **Given** a published release, **When** a visitor opens its release page, **Then** they see that release's notes.
3. **Given** a release with a section targeted to audience `enterprise`, **When** an anonymous visitor reads the page, the release page or the feed, **Then** the targeted section does not appear and nothing indicates it exists.
4. **Given** 60 published releases, **When** a feed reader fetches the feed, **Then** it receives the 50 most recent published releases with the full public notes, and no release that is not yet published.
5. **Given** a published release whose name had a typo, **When** an editor corrects the name, **Then** the page and feed show the corrected name within one minute, the release's public address keeps working, and no new email is sent.
6. **Given** a published release, **When** its owner archives it, **Then** within one minute it is gone from the page, feed and widget and its release page responds as not found.
7. **Given** a workspace whose changelog is turned off, **When** anyone requests any changelog address, feed or widget content for it, **Then** the response is the same as for a workspace that does not exist.

---

### User Story 5 - Publish a hotfix note without waiting for approval (Priority: P2)

An on-call engineer creates a patch release (for example `Web 3.8.1`), adds the fixed items, writes two lines and publishes immediately, with no approval step.

**Why this priority**: Requested directly by a design partner and essential for adoption by teams that ship fixes out of hours, but it builds on the core publish flow.

**Independent Test**: With approval required, create a release with version `3.8.1`, publish it from `draft` as its owner, then try to turn it into a non-patch version and confirm the review requirement cannot be sidestepped.

**Acceptance Scenarios**:

1. **Given** approval is required and patch releases are exempt, **When** the owner of a `draft` release with version `3.8.1` clicks *Publish*, **Then** it is published without review and the activity records that it was published under the patch exemption.
2. **Given** a `draft` or scheduled release with version `3.8.1`, **When** its version is changed to `4.0.0`, **Then** it loses the exemption, any schedule is withdrawn, and it must be approved before it can publish.
3. **Given** a release published under the patch exemption, **When** someone who is not an approver tries to change its version to one that would have required approval, **Then** the change is refused.
4. **Given** a workspace admin has switched the patch exemption off, **When** the owner of a `3.8.1` release tries to publish from `draft`, **Then** approval is required as for any other release.

---

### User Story 6 - Set up the changelog (Priority: P2)

A workspace admin turns the changelog on and sets its title, logo, accent colour and "Back to product" link; maintains the section map, the approver list, the approval rules, the feedback project and the audiences; and manages the widget's embed snippet and credentials.

**Why this priority**: Required before anything can be public, but each setting has a workable default so the first release can be assembled before the settings are tuned.

**Independent Test**: As a workspace admin, change each setting and observe its effect on the public page, on who can approve, and on how items are grouped; as a Member, confirm none of the settings can be viewed in editable form or changed.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they turn the changelog on, **Then** the public changelog address becomes available and a widget key and a separate identity secret are generated.
2. **Given** a workspace Member who is not an admin, **When** they try to open or change changelog settings, the identity secret, audiences or approvers, **Then** they are refused.
3. **Given** a Member listed as an approver, **When** a release is submitted, **Then** that Member can approve it; when they are removed from the list or become a Guest, they no longer can.
4. **Given** a workspace admin, **When** they regenerate the widget key or the identity secret, **Then** the old value stops being accepted immediately.
5. **Given** an instance admin on a self-managed installation, **When** they turn Releases off, **Then** Releases disappears from every workspace and every public changelog surface on that installation stops responding.

---

### User Story 7 - Show "What's new" inside the customer's own app (Priority: P2)

A customer pastes the embed snippet into their app. Their users see a "What's new" badge with an unread count and a panel with the latest 20 entries, loading quickly on every page.

**Why this priority**: Replaces a second paid tool for most surveyed admins and is the main reach channel, but depends on published releases existing.

**Independent Test**: Embed the snippet on a test page, publish a release, and confirm the badge, unread count and panel show the public entries without slowing the host page.

**Acceptance Scenarios**:

1. **Given** the snippet on a host page and published releases, **When** an unidentified reader loads the page, **Then** the widget shows the badge and the latest 20 public entries only.
2. **Given** a reader who has opened the panel, **When** a new release is published, **Then** the unread count increases.
3. **Given** a release note containing formatting, **When** it is shown in the widget, **Then** it is displayed safely and cannot run script in, restyle or otherwise interfere with the host application.
4. **Given** an invalid or regenerated widget key, **When** the widget requests entries, **Then** it receives nothing.

---

### User Story 8 - Target notes to an audience (Priority: P2)

A workspace admin defines audiences such as `enterprise` and `beta`. Owners and editors target a whole release, a section or a single item to one or more audiences. The customer's app identifies each signed-in user to the widget with a token created by the customer's own server; identified readers see the entries for their audiences, and nobody else does.

**Why this priority**: A stated requirement of an Enterprise design partner; it depends on the widget and carries the feature's most sensitive confidentiality promise.

**Independent Test**: Target a section to `enterprise`, then load the widget as an unidentified reader, as a reader identified with `beta`, as a reader identified with `enterprise`, and with a token forged using only what is visible in the page; only the genuine `enterprise` reader sees the section.

**Acceptance Scenarios**:

1. **Given** a section targeted to `enterprise`, **When** a reader identified with `enterprise` opens the widget, **Then** they see the section; a reader identified with only `beta`, and an unidentified reader, do not.
2. **Given** someone who knows the workspace slug and the widget key from the embed snippet, **When** they construct their own identity token, **Then** it is rejected and they see only public entries.
3. **Given** an identity token that is expired, has no expiry, or is valid for more than 24 hours, **When** it is presented, **Then** it is rejected and the reader is treated as unidentified.
4. **Given** two readers in different audiences loading the widget one after the other from the same network, **When** each receives entries, **Then** neither ever receives an entry meant only for the other.
5. **Given** a release targeted as a whole to `enterprise`, **When** it is published, **Then** it has no public page, is absent from the feed and no subscriber email is sent.

---

### User Story 9 - Preview unpublished releases as readers will see them (Priority: P3)

Before submitting, an editor opens the public changelog while signed in to Plane and sees the unpublished releases they have access to rendered in place with a "Preview" ribbon, exactly as readers will see them. They can also preview how the entries look in the widget.

**Why this priority**: A quality aid for editors; the feature works without it.

**Independent Test**: With a draft release, load the changelog page signed in as an editor, signed in as a Guest, and signed out, and confirm only the editor sees the draft, and that the signed-out visitor never does even immediately after the editor's visit.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member, **When** they open the changelog page, **Then** draft, in-review, approved and scheduled releases they can open in Plane appear in place with a "Preview" ribbon.
2. **Given** a member has just previewed the page, **When** an anonymous visitor loads the same address moments later, **Then** the visitor sees only published content.
3. **Given** a signed-in Guest or a signed-in user of another workspace, **When** they open the changelog page, **Then** they see only published content.
4. **Given** a signed-in member browsing an unrelated website that embeds the widget with this workspace's key, **When** the widget loads, **Then** it shows only what an unidentified reader would see.

---

### User Story 10 - Get release updates by email (Priority: P3)

A reader enters their email on the changelog page, confirms through a link, and from then on receives one email per published release with its public notes and a one-click unsubscribe link.

**Why this priority**: A valuable reach channel that is independent of the other surfaces.

**Independent Test**: Subscribe, confirm, publish a release with one targeted section, and check that one email arrives with the public notes only; unsubscribe and confirm no further email arrives.

**Acceptance Scenarios**:

1. **Given** a reader submits their email, **When** they follow the confirmation link within 48 hours, **Then** they are subscribed; after 48 hours the link no longer works.
2. **Given** an unconfirmed address, **When** a release is published, **Then** no release email is sent to it.
3. **Given** a confirmed subscriber, **When** a release with targeted content is published, **Then** they receive exactly one email containing the notes without the targeted content.
4. **Given** a subscriber, **When** they use the unsubscribe link in any email, **Then** they are unsubscribed in one step and receive no further release emails.
5. **Given** someone submits an address that is already subscribed, **When** the form responds, **Then** the response is the same as for a new address.

---

### User Story 11 - React and send feedback from the widget (Priority: P3)

Readers react to an entry with an emoji. Identified readers can also send feedback on an entry, which arrives as an Intake item in the workspace's feedback project with the reader's name and email as the requester and the release linked.

**Why this priority**: Closes the loop with customers, but depends on the widget and identification.

**Independent Test**: React as an anonymous and as an identified reader, send feedback as an identified reader, and confirm the counts and the Intake item.

**Acceptance Scenarios**:

1. **Given** an identified reader, **When** they react to an entry twice with different emoji, **Then** only their latest reaction counts.
2. **Given** an identified reader and a configured feedback project, **When** they send feedback on an entry, **Then** an Intake item titled `Feedback on <release> — <entry>` appears in that project with the reader's name and email, taken from their verified identity, as requester and the release linked.
3. **Given** an anonymous reader, **When** they open an entry, **Then** they can react but are not offered feedback.
4. **Given** no feedback project is configured, **When** an identified reader opens an entry, **Then** feedback is not offered.

---

### User Story 12 - Use images in release notes (Priority: P3)

Editors add images to notes by uploading, pasting an image or pasting an image link from the tools they already use. When the release is published, Plane hosts its own copy of every image so readers' browsers never contact third-party or internal systems.

**Why this priority**: Important for adoption by teams with existing screenshot libraries, but notes are useful without images.

**Independent Test**: Publish a release with an uploaded image, a linked public image, a link that redirects, a link to a non-image and a link to an internal address, and inspect the published page and the publish log.

**Acceptance Scenarios**:

1. **Given** a note with an image linked from a public host that redirects to a storage address, **When** the release is published, **Then** the published note shows a Plane-hosted copy.
2. **Given** a note with a link whose content is not actually a supported image, **When** the release is published, **Then** nothing from that link is stored or shown publicly and the publish log lists the image as failed with a reason.
3. **Given** a note with a link to an address on a private or internal network that the installation has not expressly allowed, **When** the release is published, **Then** no request is made to it and the publish log lists the image as not allowed.
4. **Given** an image whose copy failed, **When** readers view the published release, **Then** the page contains no reference to the original address, and the editor sees the failure in the publish log and can fix it and update the release.
5. **Given** a self-managed installation whose instance admin has allowed `wiki.ostara.internal`, **When** a release with an image from that host is published, **Then** the image is copied and shown.
6. **Given** an unpublished release with uploaded images, **When** an anonymous visitor requests one of those images, **Then** it is not served.

---

### User Story 13 - Create releases from a delivery pipeline (Priority: P3)

A team's delivery pipeline uses a Plane API token to create a release and add work items to it automatically, so the release is already assembled when the release manager opens it.

**Why this priority**: An automation convenience on top of the core object.

**Independent Test**: With a personal API token, create a release and add items; confirm the same access rules apply as for that person in the app.

**Acceptance Scenarios**:

1. **Given** an API token belonging to a workspace Member, **When** the pipeline creates a release and adds items its user can access, **Then** the release appears in the app owned by that Member.
2. **Given** an API token belonging to a Guest, or to a Member who is neither owner nor editor of a release, **When** it tries to create or change that release, **Then** it is refused exactly as that person would be in the app.

---

### Edge Cases

- **Version formats**: Versions that do not parse as `MAJOR.MINOR.PATCH` (for example `2027.04`) are accepted as free text, show no parsed badge, sort after parsed versions by target date, and are never treated as patch releases.
- **Two releases with the same version** (for example `Web 3.8.0` and `Mobile 3.8.0`): both must be publishable and each must get its own distinct public address.
- **Public address after a rename**: once published, a release's public address does not change when its name or version is edited, so links in emails already sent keep working.
- **Paste limits**: a paste of more than 500 entries is refused with a clear message; duplicates within a paste and items already in the release are added once and reported as already present; links pointing to another workspace are reported as not found.
- **Owner or editor loses standing**: when an owner or editor leaves the workspace or becomes a Guest, they immediately lose access; a workspace admin can assign a new owner to a release left without one.
- **Item deleted or moved**: if a work item in an unpublished release is deleted, it disappears from the release and the activity records it; published notes are unaffected because they are a snapshot.
- **Project access removed**: if the person who added an item later loses access to its project, the item stays in the release.
- **Release note edited on the work item after approval**: changes made to an item's Release note outside the release editor after the release is approved, scheduled or published do not flow into the release automatically; they are shown to the owner and editors as a pending update to accept or ignore.
- **Missed schedule**: if publishing was not possible at the scheduled minute (for example, the installation was down), the release is published as soon as possible afterwards, never earlier than its scheduled time, and exactly once.
- **Schedule in the past or at a daylight-saving boundary**: a publish time in the past is refused; a local time that does not exist or occurs twice is resolved to a single unambiguous moment that is shown to the scheduler before they confirm.
- **Changelog off at publish time**: a release cannot be published or scheduled while the changelog is turned off; a scheduled release whose time arrives while the changelog is off stays scheduled and its owner is told.
- **Approver is the only admin and also the owner**: the release cannot be approved by them; the interface explains that another approver is needed.
- **Approval setting changed mid-flight**: turning *Require approval* on does not un-publish anything, but unpublished releases that have not been approved then need approval.
- **Audience deleted**: content targeted only to a deleted audience stays hidden from everyone rather than becoming public.
- **Unknown audiences in a reader's identity**: audience keys that the workspace has not defined are ignored.
- **Empty release**: a release with no items and no intro text cannot be published.
- **Oversized or slow images**: an image larger than the size limit (10 MB by default) or not retrieved within 30 seconds counts as a failed copy.
- **Feedback or reaction floods**: repeated subscription, reaction or feedback attempts from one source are limited; excess attempts are refused without affecting other readers.
- **Subscriber re-subscribes after unsubscribing**: they go through confirmation again.
- **Archived release**: an archived release cannot be edited, re-published or previewed; emails already sent are not recalled.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases

- **FR-001**: The system MUST provide a workspace-level release with a name, a version (free text, at most 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), an owner, editors, a publish time and an ordered list of work items drawn from any number of projects in the workspace. *(PRD FR-1)*
- **FR-002**: When a version matches `MAJOR.MINOR.PATCH`, optionally prefixed with `v`, the system MUST recognise its three numbers and use them for the version badge and for sorting. *(PRD FR-1)*
- **FR-003**: Any workspace Member or Admin MUST be able to create a release and thereby become its owner. Guests MUST have no access to Releases through any surface. *(PRD FR-2, §9)*
- **FR-004**: The owner MUST be able to invite any workspace Member or Admin as an editor, remove editors, and transfer ownership to a workspace Member or Admin. Every such change MUST be recorded in the release activity. *(PRD FR-2)*
- **FR-005**: Owners, editors and workspace admins MUST be able to add work items through a search picker that searches work items in the projects the person is a member of. *(PRD FR-3)*
- **FR-006**: Owners, editors and workspace admins MUST be able to add work items by pasting up to 500 work-item identifiers or work-item links at once. Identifiers are matched by project identifier and sequence number, and links by the work item they point to, within the current workspace only. *(PRD FR-3)*
- **FR-007**: A person MUST only be able to add, by any method, a work item they are currently allowed to view. Pasted entries that do not exist and entries the person is not allowed to view MUST be reported together under one identical "not found or not available to you" result that discloses nothing about the work item, including whether it exists.
- **FR-008**: Once a work item is in a release, everyone who can view the release MUST be able to see that item's identifier, title, state, assignees, labels and Release note (or draft) in the release, and nothing else about the work item unless they have access to it in its project. Before adding, the person adding MUST be told that these details become visible to workspace members through the release.
- **FR-009**: A work item MUST be able to belong to several releases at once. Items MUST be removable from a release at any time before it is published; the item list is fixed once published. *(PRD FR-4)*
- **FR-010**: The Releases list MUST be visible to workspace Members and Admins, filterable by status, project, owner and target date, and sorted by parsed version and then target date. *(PRD FR-5)*
- **FR-011**: Owners, editors and workspace admins MUST be able to edit a release's name and version at any time, including after publishing. Published surfaces MUST show the change in place, the release's public address MUST remain valid, and no new email is sent. *(PRD FR-6)*
- **FR-012**: The owner and workspace admins MUST be able to archive a release. Archiving a published release MUST remove it from the changelog page, feed and widget, make its images unavailable, and make its public address respond as not found. *(PRD FR-7)*

#### Release notes

- **FR-013**: Every work item MUST have a Release note field (rich text, at most 2,000 characters) shown under the description in the work-item detail and peek views, editable by anyone who can edit the work item, with changes recorded in the work item's activity. *(PRD FR-8)*
- **FR-014**: In the release editor each item row MUST show the item's identifier, title, state, assignees, labels and Release note. When the Release note is empty the row MUST show a draft built deterministically from the title and the first paragraph of the description, marked *Draft from work item*. *(PRD FR-9)*
- **FR-015**: Owners and editors MUST be able to write or edit the Release note of any item in their release from the release editor, whether or not they are members of the item's project. This MUST be limited to the Release note field of items currently in that release, MUST be saved to the work item's Release note, and MUST appear in the work item's activity under the editing person's name. *(PRD FR-10)*
- **FR-016**: A draft built from a work item MUST NOT be made public unless an owner or editor has accepted it, individually or in bulk. Submitting or publishing a release that still has unaccepted drafts MUST show those items and require explicit confirmation.
- **FR-017**: Notes MUST be grouped into sections by label using the workspace section map (default: `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*; unmapped → *Other*). Editors MUST be able to move items between sections, reorder them and add a free-text intro to a release and to each section. *(PRD FR-11)*
- **FR-018**: Notes MUST support images added by upload, by pasting an image, or by pasting an image link. *(PRD FR-12)*
- **FR-019**: All note content, intros, names and branding shown on any customer-facing surface MUST be limited to a safe set of formatting (text styling, lists, links to ordinary web addresses, images). Anything able to run code, embed external pages, submit forms or alter the surrounding page MUST be removed before publication, and the widget MUST display content so that it cannot affect the host application.
- **FR-020**: Customer-facing surfaces MUST show only the release name, version, publish date, sections, intros, notes, images and reaction counts. Work-item identifiers, assignees, states, labels, member names and links into Plane MUST NOT appear on them.

#### Review and publishing

- **FR-021**: Each workspace MUST have a *Require approval before publishing* setting, on by default. Approvers are the workspace admins plus the workspace Members listed as approvers in the changelog settings. *(PRD FR-13)*
- **FR-022**: Owners and editors MUST be able to submit a `draft` release for review (`in_review`). Approvers MUST be able to approve it (`approved`) or send it back with a comment (`draft`). *(PRD FR-14)*
- **FR-023**: A person MUST NOT be able to approve a release if they are its owner, have been its owner at any time, or submitted it for the review in question. Transferring ownership MUST NOT make a previous owner eligible to approve. *(PRD FR-14)*
- **FR-024**: When approval is required, a release MUST be `approved` before it can be published or scheduled, unless it qualifies for the patch exemption in FR-025. When approval is not required, the owner or an editor may publish or schedule from `draft`. *(PRD FR-15, §9)*
- **FR-025**: A release whose version parses with a non-zero PATCH number is a patch release. While the workspace's *Patch releases skip approval* option is on (the default), the owner or an editor MUST be able to publish or schedule a patch release directly from `draft`. Workspace admins MUST be able to switch this option off. *(PRD FR-15)*
- **FR-026**: The patch exemption MUST NOT be usable to avoid review of a non-patch release. Changing an unpublished release's version so that it is no longer a patch release MUST remove the exemption and withdraw any schedule. After a release has been published under the exemption, changing its version to a non-patch version MUST only be possible for an approver who is not its owner. Use of the exemption and every version change MUST be recorded in the release activity.
- **FR-027**: Owners and editors MUST be able to keep editing the wording of notes and intros while a release is `approved` or `scheduled` without losing the approval. Every such edit MUST be recorded in the release activity, and approvers MUST be able to see what changed since they approved. *(PRD FR-16)*
- **FR-028**: Changes that go beyond wording — adding a work item, or changing audience targeting so that any content becomes visible to more readers — MUST return an `approved` or `scheduled` release that needed approval to `draft` and withdraw any schedule. On a published release such a change MUST NOT take effect publicly until an approver has approved it.
- **FR-029**: After a release is approved, scheduled or published, changes to an item's Release note made outside the release editor MUST NOT flow into that release automatically; they MUST be offered to the owner and editors as a pending update to accept or ignore.
- **FR-030**: Owners and editors MUST be able to publish an eligible release immediately or schedule it for a date, time and time zone in the future, and to unschedule it, which returns it to `approved` (or `draft` if it did not need approval). *(PRD FR-17)*
- **FR-031**: Scheduled releases MUST be published automatically within one minute after their publish time, never before it, and exactly once even if publishing is attempted more than once. *(PRD FR-17, §7.3)*
- **FR-032**: Publishing MUST produce a published snapshot of the release's sections, notes, images and audience targeting. All customer-facing surfaces and emails MUST be produced only from this snapshot, so later changes to work items never alter what has been published. Editing a published release MUST refresh the snapshot. *(PRD FR-18, §7.3)*
- **FR-033**: On first publication the system MUST make the release available on the changelog page, feed and widget, send subscriber emails, emit the workspace `release.published` event, and record the publication in the release activity. Refreshing a published release MUST NOT send email or emit the event again. *(PRD FR-18)*
- **FR-034**: Before a release's publish moment, nothing about it — existence, name, version, notes, images, publish time — MUST be obtainable by anyone outside the workspace through any surface, including the changelog page, release address, feed, widget, image addresses and emails. Requests for an unpublished release's public address MUST be indistinguishable from requests for an address that never existed. *(PRD Goal 4)*
- **FR-035**: A release MUST NOT be publishable while the workspace changelog is turned off, or while it has no content.

#### Public changelog

- **FR-036**: Workspace admins MUST be able to turn the changelog on and off and set its title, logo, accent colour and an optional "Back to product" link, which must be an ordinary web address. When on, the changelog is available at `/{workspace_slug}/changelog` on the public (Space) host with a page per release beneath it. *(PRD FR-19)*
- **FR-037**: The changelog page MUST list published releases newest first with their sections, images and reaction counts. *(PRD FR-20)*
- **FR-038**: Content targeted to an audience — a whole release, a section or an item — MUST NOT appear on the changelog page, release pages, feed or subscriber email, and those surfaces MUST give no indication that it exists. *(PRD FR-20, FR-23)*
- **FR-039**: The system MUST provide a syndication feed at `/{workspace_slug}/changelog/feed.xml` containing the 50 most recently published releases with their full public notes and actual publish times. The feed MUST contain published releases only. *(PRD FR-21)*
- **FR-040**: A person signed in to Plane who is a Member or Admin of the workspace MUST see, on the changelog page and release pages, the unpublished (`draft`, `in_review`, `approved`, `scheduled`) releases they are allowed to open in Plane, rendered in place and marked with a "Preview" ribbon. Guests, members of other workspaces and signed-out visitors MUST see published content only. *(PRD FR-22)*
- **FR-041**: Members MUST be able to preview how unpublished entries will look in the widget from within Plane's own pages. The widget embedded on any other website MUST NOT use a person's Plane sign-in and MUST never show unpublished content. *(PRD FR-22)*
- **FR-042**: Any response that contains preview content or audience-targeted content MUST be delivered only to the person it was produced for. It MUST NOT be stored where another visitor's request could receive it, and a request that carries a sign-in or a reader identity MUST NOT be answered with a response produced for someone else.
- **FR-043**: Publishing, refreshing, archiving, turning the changelog off, and changing branding MUST be reflected on all customer-facing surfaces within one minute; removed content MUST stop being served within that time. *(PRD §7.2)*
- **FR-044**: Readers MUST be able to subscribe to email updates from the changelog page by entering an email address and confirming through a link valid for 48 hours and usable once. No release email is sent to an unconfirmed address. *(PRD FR-23)*
- **FR-045**: On first publication of a release with public content, each confirmed subscriber MUST receive exactly one email with the public notes, including a one-step unsubscribe link that works without signing in. *(PRD FR-23)*
- **FR-046**: The subscription form MUST respond identically whether or not an address is already subscribed, and subscription attempts MUST be limited per source so the form cannot be used to send bulk mail to third parties. Subscriber addresses MUST be visible only to workspace admins.

#### In-app widget

- **FR-047**: The changelog settings MUST show an embed snippet containing the workspace slug and the changelog's widget key. The widget key is generated when the changelog is first turned on, identifies the changelog, is treated as public information, and can be regenerated by workspace admins, after which the old key is no longer accepted. *(PRD FR-24)*
- **FR-048**: The widget MUST show a "What's new" badge, an unread count and a panel of the latest 20 entries the reader is entitled to see. A widget request MUST be answered only when its widget key is the current key of the changelog named in the request. *(PRD FR-25)*
- **FR-049**: The customer's application MUST be able to identify its signed-in user to the widget with a signed identity token carrying the user's id in the customer's system, email, name, list of audience keys and an expiry at most 24 hours ahead. *(PRD FR-26)*
- **FR-050**: Identity tokens MUST be signed with an identity secret that is separate from the widget key, is shown only to workspace admins, is never present in the embed snippet or in anything delivered to a browser, and can be regenerated by workspace admins with immediate effect. A token that is not validly signed with the current secret, has expired, lacks an expiry, or is valid for more than 24 hours MUST be rejected and the reader treated as unidentified. Knowledge of the widget key MUST NOT be sufficient to create an accepted token.
- **FR-051**: Identified readers MUST see, in addition to public entries, entries targeted to any audience named in their verified identity; have their own unread count; be able to react to an entry with one emoji per reader per entry; and be able to send feedback on an entry. *(PRD FR-27)*
- **FR-052**: Anonymous readers MUST be able to react but not send feedback. Reaction counts MUST be protected against trivial inflation by limiting anonymous reactions per source. *(PRD FR-28)*
- **FR-053**: Feedback from an identified reader MUST create an Intake item in the workspace's configured feedback project titled `Feedback on <release> — <entry>`, with the requester's name and email taken from the verified identity (never from what the reader types), the feedback stored as plain text within a length limit, and the release linked. Feedback MUST be unavailable when no feedback project is configured, and MUST be limited per reader. *(PRD FR-28)*
- **FR-054**: The system MUST keep about a reader only what these functions need: the reader's id for unread counts and reactions, and name and email only on feedback they choose to send.

#### Audiences

- **FR-055**: Workspace admins MUST be able to define, rename and remove audiences, each with a key unique in the workspace and a display name. *(PRD FR-29)*
- **FR-056**: Owners and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content is public. Content is shown to a reader only if the reader qualifies at every level that is targeted (release, section and item). Content whose only audiences have been removed stays hidden. *(PRD FR-30)*

#### Images

- **FR-057**: When a release is published or refreshed, every image in its notes that is not already hosted by Plane MUST be copied into Plane and the published note MUST refer to the copy, so that readers' browsers contact only Plane. *(PRD §7.3)*
- **FR-058**: Image copying MUST work for links that redirect up to five times and for sources that describe their content with a generic or wrong type, within a size limit of 10 MB per image (adjustable per installation) and a 30-second limit per image. *(PRD FR-12, §7.3)*
- **FR-059**: The system MUST only retrieve images from publicly reachable internet addresses. Addresses on private, internal, loopback or infrastructure networks MUST be refused, at the original link and at every redirect, without a request being sent — except destinations on the installation's internal image hosts list (FR-061).
- **FR-060**: A retrieved file MUST be stored and published only if its actual content is a supported image format, determined by examining the content rather than by what the source declares. It MUST be served to readers as that verified image type and in a way that cannot run as a page or script. Anything else MUST be discarded.
- **FR-061**: On self-managed installations, instance admins MUST be able to maintain an internal image hosts list (hostnames or network ranges, for example `wiki.ostara.internal`, `10.20.0.0/16`) from which images may be copied even though they are on a private network. Workspace admins MUST be able to see the list but not change it. The list is not available on Plane Cloud. Loopback and infrastructure-service addresses MUST NOT be allowable. *(PRD §10)*
- **FR-062**: When an image cannot be copied, the published release MUST omit that image rather than reference its original address, publishing MUST still proceed on time, and the release's publish log MUST show owners, editors and workspace admins the image link and the reason (not allowed, not found or refused by the source, not an image, too large, timed out). The publish log MUST NOT contain any of the retrieved content.
- **FR-063**: Images belonging to a release MUST NOT be publicly retrievable before the release is published or after it is archived.

#### Access, settings, programmatic use and records

- **FR-064**: Actions MUST be permitted as follows: view Releases — workspace Members and Admins; create — Members and Admins; edit name, version, items, sections, notes, audiences — owner, editors, workspace admins; submit — owner, editors; approve or send back — approvers, subject to FR-023; publish, schedule, unschedule — owner, editors, when eligible; archive — owner, workspace admins; changelog settings, widget key, identity secret, audiences, approvers — workspace admins; read the changelog, feed and widget — anyone. Every one of these rules MUST be enforced on every route to the action, not only in the interface. *(PRD §9)*
- **FR-065**: A person's rights on releases MUST end immediately when they leave the workspace or become a Guest. Workspace admins MUST be able to assign a new owner to a release whose owner has lost access.
- **FR-066**: Changelog settings MUST include: on/off, branding, section map, approvers, require approval, patch exemption, feedback project (a project in the same workspace), audiences, and the widget snippet with regeneration of the widget key and identity secret. Changes to these settings MUST be recorded with who made them and when. *(PRD §10)*
- **FR-067**: Releases MUST be controlled by a `releases` feature switch: per workspace on Plane Cloud, and per installation for self-managed, where it is on by default and instance admins can turn it off. When off, Releases is unavailable in the app and through programmatic access, nothing is published on schedule, and the workspace's public changelog surfaces respond as not found. *(PRD §10)*
- **FR-068**: People MUST be able to create releases, read them, update their name, version and target date, and add or remove items programmatically using an existing Plane API token, with exactly the rights the token's user has in the app. *(PRD §7.1)*
- **FR-069**: Each release MUST have an activity feed, visible to everyone who can view the release, recording creation, item additions and removals (with identifiers), note edits, owner and editor changes, submission, approval or send-back, scheduling and unscheduling, publication (including use of the patch exemption), name and version changes, audience changes and archiving, each with the person and time. *(PRD §11)*
- **FR-070**: The system MUST record the product measures in PRD §11: adoption (workspaces with a published release, releases per workspace per month, share assembled by paste), quality (share of items with a hand-written note at publish, time from draft to published), reach (page views, feed fetches, widget opens, email opens, reactions, feedback items) and the speed of customer-facing surfaces.
- **FR-071**: Requests to customer-facing surfaces with a wrong, missing or outdated key, token or address MUST receive a generic refusal that does not reveal whether the workspace, changelog or release exists.

### Key Entities *(include if feature involves data)*

- **Release**: A named, versioned collection of work items belonging to one workspace. Has a status, owner, target date, publish time, approval record (who, when), optional audiences, and — once published — a published snapshot and a stable public address.
- **Release editor**: A workspace Member or Admin invited to work on one release.
- **Release item**: The membership of one work item in one release, with its section, position, who added it, and optional audiences. A work item can have many.
- **Release section**: A named group of items within a release with an intro, a position and optional audiences.
- **Release note (on a work item)**: A short rich-text field on every work item, shared by all releases the item belongs to.
- **Published snapshot**: The fixed, customer-safe rendering of a release at publication (sections, notes, images, audience targeting) from which every customer-facing surface is produced.
- **Release activity and publish log**: The record of who did what to a release and when, and the per-image result of each publication.
- **Changelog settings**: One per workspace: on/off, branding, section map, approval rules, approvers, feedback project, widget key and identity secret.
- **Audience**: A workspace-defined group of the customer's own users, identified by a key and display name, used to target content.
- **Subscriber**: An email address subscribed to one workspace's changelog, with confirmation and unsubscription state.
- **Reader**: A user of the customer's product, known to Plane only by the id (and, for feedback, name and email) asserted in a verified identity token.
- **Reaction**: One reader's emoji on one entry of one published release.
- **Feedback item**: An Intake item in the workspace's feedback project created from a reader's feedback, linked to the release.
- **Internal image hosts list**: An installation-level list of private hosts and ranges from which images may be copied.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 50 work items spanning five projects, including pasting the list, in under five minutes.
- **SC-002**: 100% of items added to a release show either a written Release note or a draft immediately, with no retyping of titles.
- **SC-003**: In testing, an outside observer cannot obtain any information about a release before its publish moment from any public surface: 0 disclosures across the page, release address, feed, widget, images and email.
- **SC-004**: 99% of scheduled releases are visible on every public surface within 60 seconds after their scheduled time, and none is visible before it.
- **SC-005**: In testing, 0 audience-targeted entries are delivered to a reader outside the targeted audiences, including readers who present self-made identity tokens and readers who load a surface immediately after an entitled reader or a previewing member.
- **SC-006**: When approval is required, 100% of published releases that were not patch releases have a recorded approval by someone other than their owner and submitter, and every publication has a named publisher in the activity feed.
- **SC-007**: Readers experience the changelog page starting to load in under 200 ms and the widget's entries arriving in under 150 ms for 95% of requests, and at least 95% of anonymous widget requests are answered without recomputation.
- **SC-008**: In testing, image copying never contacts a private or internal address that the installation has not allowed, and never stores or serves anything that is not a verified image.
- **SC-009**: After a published release is edited or archived, 100% of public surfaces reflect the change within 60 seconds.
- **SC-010**: A workspace can run its public changelog, in-app announcements and email updates with no other tool; among beta workspaces that previously paid for a separate changelog tool, at least half publish their changelog from Plane by general availability.
- **SC-011**: Support tickets asking how to turn modules or labels into release notes fall by at least 50% within two quarters of general availability.
- **SC-012**: At least 60% of items in published releases carry a hand-written Release note rather than an accepted draft, within one quarter of general availability.

## Assumptions

### Decisions that depart from the PRD

The PRD is approved for build, but several of its statements conflict with its own goals (embargo, audience confidentiality, required review) or would expose customers' data or infrastructure. Nobody was available to consult, so each was resolved as below. These should be confirmed with the PM and engineering lead before planning is finalised.

- **Feed shows published releases only (PRD FR-21).** The PRD lists scheduled releases in the public feed with their future publish time. That would reveal embargoed launches to anyone, contradicting Goal 4 and the Tidewell requirement. Releases enter the feed at the moment they are published, which still lets feed readers pick them up the moment they go live. (FR-039)
- **Identity tokens are signed with a separate secret, not the widget key (PRD FR-24, FR-26).** The widget key sits in the embed snippet in every visitor's browser. If it also signed identity tokens, anyone could mint a token claiming any audience, name or email, read all targeted content and submit feedback under another person's identity, defeating Goal 5. Setup becomes two values instead of one: a public key in the snippet and a secret kept on the customer's server. (FR-047, FR-050)
- **Preview and targeted responses are never shared between visitors (PRD §7.2).** The PRD has all changelog reads, including the widget and preview, stored and reused by address for five minutes and marked as publicly storable. That would hand a previewing member's drafts, or an Enterprise reader's entries, to the next anonymous visitor. Only the anonymous, public version of a response may be shared and reused; the speed targets apply to that version, which is the overwhelming majority of traffic. (FR-042, SC-007)
- **The embedded widget does not use the Plane sign-in (PRD FR-22, Flow E).** Because the widget key is public, any website can embed the widget; honouring a visiting member's Plane sign-in there would let that website read the workspace's unpublished releases. Widget preview is provided inside Plane's own pages instead of on the customer's staging app. (FR-041)
- **Work items can only be added by someone who can view them (PRD FR-3).** The PRD resolves pasted identifiers across the whole workspace regardless of project membership, and lists the "unknown" ones. Since identifiers are sequential, any Member could then read the title, people, labels and opening description of any work item in any project, including private ones, and probe which exist. Release managers who are not on every project are served by inviting an editor from each contributing project (or by the pipeline adding items), after which they can see and edit every note in the release as the PRD intends (FR-015). (FR-007, FR-008)
- **The patch exemption cannot be used to dodge review (PRD FR-6, FR-15).** With a free-text version editable at any time, any release could be labelled `x.y.1`, published without review, and renamed afterwards. Version changes that cross the patch boundary are therefore constrained, the exemption is recorded, and admins can switch it off. A patch release can still carry any content; that residual risk is accepted because the hotfix flow is an explicit requirement. (FR-025, FR-026)
- **Approval cannot be obtained by transferring ownership (PRD FR-2, FR-14).** "Cannot approve a release they own" is extended to former owners and the submitter, otherwise an owner-approver could hand the release to a colleague and approve their own work. (FR-023)
- **"Polishing" after approval covers wording, not scope (PRD FR-16).** Wording edits keep the approval as requested by Tidewell and Brightwater. Adding items, or making targeted content visible to more readers, requires approval again; and note changes made on the work item by people outside the release team after approval wait for an owner or editor to accept them, so that not every project member can change an approved, scheduled announcement. (FR-027, FR-028, FR-029)
- **Image copying is restricted to verified images from permitted addresses (PRD §7.3).** The PRD's copy step follows redirects anywhere, accepts any content type, stores it under the type the source reports, serves it publicly, and shows the first 200 bytes of failed responses. Together these would let an editor make Plane's servers read internal systems and publish or display the results, and let non-image content be served to readers from Plane's own address. Redirects and generic content types still work (FR-058), but destinations are checked at every hop, content must really be an image, and the publish log shows a reason instead of response content. (FR-059, FR-060, FR-062)
- **The internal image hosts list belongs to instance admins and is self-managed only (PRD §10).** Allowing each workspace admin to open private network ranges would, on Plane Cloud, point at Plane's own network, and on self-managed would give a workspace admin reach that only the installation's operator should grant. Both partners who need this (Ostara, Tidewell) are self-managed. (FR-061)
- **A failed image is omitted, not hot-linked (PRD §7.3).** Keeping the original address would publish internal hostnames and make readers' browsers call third parties, which the PRD itself says must not happen. (FR-062)
- **Drafts built from descriptions need a human look before going public (PRD FR-9).** Work-item descriptions are written for colleagues; publishing their first paragraph unseen would leak internal detail. Drafts are accepted individually or in bulk, and publishing with unaccepted drafts requires confirmation. (FR-016)

### Resolutions of the PRD's open questions

- The section map stays workspace-wide (open question 1).
- Reaction counts are shown publicly on the changelog page, as PRD FR-20 states (open question 2).
- Archiving does not affect emails already sent; links in them to the archived release respond as not found (open question 3).
- The widget follows the host page's light or dark colour preference; no separate theme setting ships at GA (open question 4).
- The feed carries 50 releases; older releases remain on the changelog page (open question 5).

### Other assumptions

- "Item rows visible through the release" (FR-008) is an intentional, limited sharing made by a person who has access to the item; full work-item content stays governed by project membership.
- A release's public address is derived from its name and version, is unique within the workspace, and is fixed at first publication.
- Programmatic access covers creating and assembling releases, as the PRD describes for delivery pipelines; submitting, approving, publishing and scheduling are done in the app.
- Images are copied without any sign-in to the source. Links that require the viewer to be signed in (for example private Confluence or Google Drive files) will fail to copy and are reported in the publish log; the editor can upload those images instead.
- Supported image formats are the common still and animated raster formats; vector images that can carry scripts are not copied.
- A release targeted as a whole to an audience is delivered only through the widget; it has no public page, feed entry or subscriber email.
- The `release.published` event goes only to destinations configured by the workspace's own admins.
- Permanent deletion of releases is out of scope; archive is the only removal.
- One changelog per workspace, one language per changelog, on the Space host only. Custom domains, translated notes, AI-written notes, syncing with source-hosting releases or tags, deployment tracking and per-project changelogs are out of scope, as in the PRD.
- The feature reuses Plane's existing public pages, sign-in, file storage, Intake, workspace events, email delivery, scheduled-job facilities and existing protections for outbound requests; no new sign-in is introduced for readers.
- Existing work items start with an empty Release note; no existing data is converted, and existing modules or labels named like versions are not turned into releases.
- Rollout follows the PRD: Cloud beta 2027-03-08, GA 2027-04-19, self-managed 1.15.
- The project constitution (`.specify/memory/constitution.md`) is still an unfilled template, so it imposed no additional constraints on this specification.
