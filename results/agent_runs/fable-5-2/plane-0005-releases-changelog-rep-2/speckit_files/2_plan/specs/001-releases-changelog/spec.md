# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-changelog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Releases & Public Changelog' (doc rev 6, 2026-12-03; Jira epic PRJ-2214): a workspace-level release object that collects work items across projects, a Release note field on every work item, review and (scheduled) publishing, a hosted public changelog page and feed, an embeddable in-app 'What's new' widget, subscriber email, and audience targeting."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release from work across projects (Priority: P1)

A release manager (workspace Member) opens *Releases* in the workspace sidebar, creates a release with a name, version and target date, and becomes its owner. They add work items with a search picker and by pasting a column of work-item identifiers or links copied from a spreadsheet. Items that cannot be added are listed so they can be corrected. The owner invites a colleague as an editor.

**Why this priority**: Without a release object that holds work items, nothing else in the feature exists. It also replaces the widespread workaround of bending modules and labels into releases.

**Independent Test**: Create a release, add items from two projects with the picker and by pasting a list, invite an editor, and confirm the release appears in the Releases list with the right items, owner, editor and status `draft`.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with name `Web`, version `3.8.0` and a target date, **Then** the release exists in status `draft`, they are its owner, and the version shows as a parsed version badge.
2. **Given** a draft release and a pasted list of 46 identifiers from projects the user may add from, **When** the list is submitted, **Then** all 46 items appear as rows and the paste is completed in a single action.
3. **Given** a pasted list containing identifiers that do not exist and identifiers from a private project the user is not a member of, **When** the list is submitted, **Then** both kinds are returned together in one "could not be added" list with no indication of which exist.
4. **Given** a pasted list of more than 500 entries, **When** it is submitted, **Then** nothing is added and the user is told the limit.
5. **Given** an item already in release `3.8.1`, **When** it is added to release `3.7.4`, **Then** it belongs to both releases.
6. **Given** a release owner, **When** they invite a workspace Member as an editor, **Then** that person can edit the release; **When** they try to invite a Guest, **Then** the invitation is refused.
7. **Given** a workspace Guest, **When** they try to open Releases or any release, **Then** access is denied.
8. **Given** the Releases list, **When** the user filters by status, project, owner or target date, **Then** only matching releases are shown, sorted by parsed version and then target date.

---

### User Story 2 - Write and polish the release notes (Priority: P1)

Every work item has a *Release note* field that contributors fill in from the work item while they work. In the release editor each item row shows that note; when it is empty the row shows a draft built from the work item, clearly marked as a draft. Editors rewrite notes directly in the release editor, group them into sections, add an intro, and include images by uploading, pasting an image or pasting an image link.

**Why this priority**: The value of the feature is that a first draft exists the moment items are added and nobody retypes a title. Without notes there is nothing to publish.

**Independent Test**: Fill in a Release note on one work item, leave another empty, add both to a release, and confirm the first shows the written note, the second shows a marked draft, both are grouped into the expected sections, and an edit made in the release editor shows on the work item and in its activity.

**Acceptance Scenarios**:

1. **Given** a work item the user can edit, **When** they open it in the detail or peek view, **Then** a Release note field appears under the description and accepts rich text up to 2,000 characters.
2. **Given** a release item with an empty Release note, **When** the release editor shows it, **Then** the row shows a draft made from the title and first paragraph of the description, marked *Draft from work item*.
3. **Given** a release editor who is not a member of an item's project, **When** they edit that item's Release note in the release editor, **Then** the change is saved to the work item's Release note, recorded in the work item's activity with the editor as actor, and no other field of the work item is changed.
4. **Given** the default section map, **When** items labelled `feature`, `improvement` and `bug` and an unlabelled item are added, **Then** they appear under *New*, *Improved*, *Fixed* and *Other*.
5. **Given** a release in the editor, **When** an editor drags an item to another section or adds an intro, **Then** the arrangement is kept and used when the notes are rendered.
6. **Given** a note containing script or other active content, **When** it is rendered anywhere (editor preview, page, feed, widget, email), **Then** only safe formatting is shown.

---

### User Story 3 - Review, approve and publish on schedule under embargo (Priority: P1)

An editor submits the release for review. An approver reads the rendered notes and approves it or sends it back with a comment. The editor publishes immediately or schedules publishing for a date, time and time zone. At the scheduled minute the release goes live everywhere at once, and not before.

**Why this priority**: Customer-facing content must go out with the review the workspace requires, and embargoed launches depend on nothing being visible before the publish time.

**Independent Test**: With approval required, submit a release, approve it as a different person, schedule it a few minutes ahead, confirm that no public surface shows any trace of it before the scheduled time, and confirm it is live on every surface within one minute after.

**Acceptance Scenarios**:

1. **Given** a draft release and approval required, **When** the owner or an editor submits it, **Then** its status becomes `in_review` and approvers are notified.
2. **Given** a release in review, **When** an approver who is not its owner, an editor of it, or its submitter approves it, **Then** it becomes `approved` with the approver and time recorded.
3. **Given** a release in review, **When** its owner, one of its editors or its submitter tries to approve it, **Then** the approval is refused even if that person is an approver.
4. **Given** a release in review, **When** an approver sends it back with a comment, **Then** it returns to `draft` and the comment is visible to the owner and editors.
5. **Given** a major or minor release that is not approved and approval is required, **When** anyone tries to publish or schedule it, **Then** the action is refused.
6. **Given** an approved release scheduled for 09:00 Europe/Oslo, **When** an unauthenticated reader requests the changelog page, the release page, the feed or the widget at 08:59, **Then** the release's name, version, notes, images and existence are not revealed on any of them.
7. **Given** the same release, **When** the time reaches 09:00, **Then** it appears on the page, feed and widget within one minute and subscribers are sent the email.
8. **Given** a scheduled release, **When** the owner unschedules it, **Then** it returns to `approved` (or to `draft` if it never needed approval).
9. **Given** an approved release, **When** an editor rewords a note, **Then** the approval stays in place, the edit appears in the release activity, and the release is marked as edited since approval.
10. **Given** an approved or scheduled release, **When** an editor adds or removes an item, or changes audience targeting, **Then** the release returns to `in_review` (and is unscheduled) and approvers are notified.

---

### User Story 4 - Readers follow the public changelog page and feed (Priority: P1)

A workspace admin turns the changelog on and sets its title, logo, accent color and an optional "Back to product" link. Anyone on the internet can open the changelog page, open a single release page, and follow the feed. Published releases appear newest first with sections and images.

**Why this priority**: The public changelog is the "public part" that lets teams drop a separate changelog tool.

**Independent Test**: Enable the changelog, publish one release, and confirm an unauthenticated visitor sees it on the changelog page, on its own release page and in the feed, with branding applied and images loading from Plane.

**Acceptance Scenarios**:

1. **Given** an enabled changelog with published releases, **When** an anonymous reader opens the page, **Then** published releases are listed newest first with their sections, images and reaction counts.
2. **Given** a published release with a section targeted to an audience, **When** an anonymous reader views the page, release page or feed, **Then** the targeted section and its items are absent.
3. **Given** the feed, **When** it is fetched, **Then** it contains at most the 50 most recently published releases with full notes and contains no release that is not published.
4. **Given** a published release, **When** an editor fixes a typo in its name or version, **Then** the page and feed show the correction, the previous release address leads to the corrected one, and no new email is sent.
5. **Given** a published release, **When** its owner or a workspace admin archives it, **Then** it disappears from the page, feed and widget, and its address reports "not found".
6. **Given** a workspace whose changelog is turned off, **When** anyone requests the page, a release page, the feed or the widget, **Then** all report "not found".

---

### User Story 5 - Ship a hotfix note without waiting for approval (Priority: P2)

An on-call engineer creates a patch release (for example `Web 3.8.1`), adds the fixed items, writes two lines and publishes straight away, in workspaces that have chosen to let patch releases skip review.

**Why this priority**: Hotfix notes at 2am must not wait for an approver, but this is an exemption from a control and must be an explicit workspace choice.

**Independent Test**: With the patch exemption enabled, publish a `3.8.1` release directly from draft as a Member; with it disabled, confirm the same action is refused until the release is approved.

**Acceptance Scenarios**:

1. **Given** approval required and the patch exemption enabled, **When** an owner or editor publishes or schedules a release whose version parses with a non-zero patch number, **Then** it is published or scheduled directly from `draft`, and approvers are notified that it went out without review.
2. **Given** approval required and the patch exemption disabled, **When** the same action is attempted, **Then** it is refused until the release is approved.
3. **Given** a scheduled patch release that skipped review, **When** its version is changed so that it is no longer a patch release, **Then** it is unscheduled, returns to `draft` and needs approval.
4. **Given** a version that does not parse as `MAJOR.MINOR.PATCH` (for example `2027.04`), **When** publishing is attempted without approval, **Then** it is treated as a major/minor release and refused.

---

### User Story 6 - Show "What's new" inside the customer's own app (Priority: P2)

A workspace admin copies an embed snippet from Changelog settings into their product. Their users see a "What's new" badge with an unread count and a panel with the latest entries. The widget loads quickly on every page.

**Why this priority**: In-app announcements are the second tool teams pay for today; it depends on publishing being in place.

**Independent Test**: Embed the snippet in a test page, publish a release, and confirm the badge, unread count and latest entries appear; regenerate the widget key and confirm the old snippet stops working.

**Acceptance Scenarios**:

1. **Given** an enabled changelog, **When** an admin opens the Widget settings, **Then** a ready-to-paste embed snippet with the changelog's widget key is shown.
2. **Given** a page embedding the snippet, **When** it loads, **Then** the widget shows the badge, an unread count and the 20 most recent public entries.
3. **Given** an admin regenerates the widget key, **When** a page with the old key loads, **Then** the widget receives no entries.
4. **Given** a widget key and a workspace that do not belong together, **When** entries are requested, **Then** none are returned.

---

### User Story 7 - Target notes to audiences; readers react and send feedback (Priority: P2)

A workspace admin defines audiences such as `enterprise` and `beta`. Editors target a whole release, a section or one item to one or more audiences. The customer's app identifies its signed-in users to the widget with a token signed by the customer's own server. Identified readers in a targeted audience see the targeted entries; nobody else does. Readers react with an emoji; identified readers can also send feedback, which arrives in the workspace's feedback project.

**Why this priority**: Enterprise-only notes are a named design-partner requirement, and exposing them to the wrong readers would be a serious breach of customer trust.

**Independent Test**: Target a section to `enterprise`, load the widget as an anonymous reader, as an identified reader without the audience and as an identified reader with it, and confirm only the last sees the section; confirm a token not signed with the signing secret is ignored.

**Acceptance Scenarios**:

1. **Given** a section targeted to `enterprise`, **When** an identified reader whose verified identity lists `enterprise` opens the widget, **Then** the section is shown.
2. **Given** the same section, **When** an anonymous reader or an identified reader without `enterprise` opens the widget, **Then** the section is not shown and nothing indicates it exists.
3. **Given** an identity token that is expired, has no expiry, has an expiry more than 24 hours after issue, or is not validly signed with the changelog's identity signing secret, **When** it is presented, **Then** the reader is treated as anonymous.
4. **Given** an identity token signed with the widget key shown in the embed snippet, **When** it is presented, **Then** it is rejected.
5. **Given** an identified reader, **When** they react to an entry twice, **Then** only their latest reaction is kept for that entry.
6. **Given** an identified reader and a configured feedback project, **When** they send feedback on an entry, **Then** an Intake item titled `Feedback on <release> — <entry>` is created in that project with the reader's verified name and email as requester and the release linked.
7. **Given** an anonymous reader, **When** they try to send feedback, **Then** it is refused; they can still react.
8. **Given** a response that contained audience-targeted entries for one reader, **When** a different reader makes the same request, **Then** they receive only what they are entitled to see.

---

### User Story 8 - Preview unpublished releases on the real page (Priority: P2)

Before submitting, an editor opens the public changelog while signed in to Plane and sees unpublished releases rendered in place with a "Preview" ribbon, exactly as readers will see them.

**Why this priority**: Seeing notes in their real setting removes most review round-trips, but it is a convenience on top of publishing.

**Independent Test**: As a signed-in workspace Member open the changelog page and see a draft with a Preview ribbon; open the same address signed out, immediately afterwards, and confirm no trace of the draft.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member or Admin, **When** they open the changelog page or a release page, **Then** draft, in-review, approved and scheduled releases appear in place with a "Preview" ribbon.
2. **Given** a member has just viewed a preview, **When** an anonymous reader requests the same address, **Then** the response contains only published content.
3. **Given** a signed-in Guest or a person who is not in the workspace, **When** they open the changelog, **Then** they see only published content.
4. **Given** a member who wants to preview in the widget on another site, **When** they enable widget preview from Plane, **Then** that browser shows unpublished releases in the widget with a "Preview" ribbon for a limited time; a third-party site cannot obtain unpublished content merely because its visitor is signed in to Plane.

---

### User Story 9 - Subscribe to changelog updates by email (Priority: P3)

A reader enters their email on the changelog page, confirms through a link, and receives one email per published release. Every email lets them unsubscribe in one click.

**Why this priority**: Email is one more channel; the changelog is usable without it.

**Independent Test**: Subscribe with an address, confirm via the link, publish a release and receive one email without audience-targeted content; unsubscribe and receive none for the next release.

**Acceptance Scenarios**:

1. **Given** a reader submits their email, **When** they have not confirmed, **Then** they receive only a confirmation message and no release emails.
2. **Given** a confirmation link older than 48 hours or already used, **When** it is opened, **Then** the subscription is not confirmed and the reader can ask for a new link.
3. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email for it, containing the public notes only.
4. **Given** a published release whose name is later edited or which is re-rendered, **When** the change is saved, **Then** no further email is sent.
5. **Given** any release email, **When** the reader uses the unsubscribe link, **Then** they are unsubscribed without signing in and receive no further emails.
6. **Given** an address that is already subscribed, **When** it is submitted again, **Then** the page responds exactly as it does for a new address.

---

### User Story 10 - Configure and roll out the changelog (Priority: P3)

A workspace admin manages Settings → Changelog: on/off, branding, section map, approvers, approval rules, feedback project, audiences and the widget. Instance administrators can turn the whole Releases feature off, and on self-managed installations decide which internal hosts images may be copied from.

**Why this priority**: Sensible defaults make the feature usable without configuration; these settings refine it.

**Independent Test**: As an admin change each setting and observe its effect; as a Member confirm the settings are not available.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they try to view or change Changelog settings, the widget key, the identity signing secret, audiences or approvers, **Then** access is denied.
2. **Given** an admin lists a Member as an approver, **When** a release is submitted, **Then** that Member can approve it.
3. **Given** the Releases feature is turned off for the instance or not enabled for the workspace, **When** anyone uses Releases in the app or requests any public changelog surface, **Then** it is unavailable.
4. **Given** a self-managed instance whose administrator has allowed `wiki.example.internal`, **When** a release with an image from that host is published, **Then** the image is copied into Plane and shown to readers.

---

### Edge Cases

- **Duplicate versions**: two releases whose versions produce the same public address. The second is refused at save with a clear message; addresses are unique per workspace among non-archived releases.
- **Unparseable versions** (`2027.04`, `Spring launch`): no version badge; sorted after parsed versions by target date; never eligible for the patch exemption.
- **Pasted list** with duplicates, blank lines, mixed separators, identifiers in different letter case, links to other workspaces, or items already in the release: duplicates and existing items are ignored without error; foreign links are reported as "could not be added".
- **Work item deleted, archived or moved** after being added: it leaves draft releases (recorded in release activity); published notes are unaffected because they are a fixed copy.
- **Member loses access**: an owner, editor or approver who is removed from the workspace or becomes a Guest immediately loses all release abilities; a workspace admin can reassign ownership. A scheduled release stays scheduled.
- **Ownership transfer during review**: the previous owner still cannot approve that submission.
- **Approval turned off or on** while releases are in review: releases in review can be published directly once approval is off; turning it on never un-publishes anything.
- **Schedule in the past**, an invalid time zone, or a daylight-saving gap: past times are refused; the stored publish moment is unambiguous and shown back to the user in the chosen zone.
- **Publishing worker unavailable at the scheduled time**: the release is published as soon as processing resumes; it is never published early and never twice (one email per subscriber).
- **Publish triggered twice** (double click, scheduler overlap): exactly one publication, one email per subscriber, one webhook event.
- **Image cannot be copied** (too large, not an image, timeout, sign-in required, destination not allowed): the image is omitted from published content, the rest publishes, and the publish log explains which image and why.
- **Image address that redirects** to an internal or otherwise disallowed destination: treated as not allowed.
- **Release with no publicly visible content** (entirely audience-targeted): no public page, no feed entry, no email; it appears only in the widget for readers in the audience.
- **Audience deleted** while content is targeted to it: the content stays hidden from everyone outside the remaining audiences and never becomes public by deletion; editors are shown a warning.
- **Unknown audience keys** in a reader's identity: ignored.
- **Feedback project not configured**, removed, or without Intake: the feedback action is not offered.
- **Abuse of public inputs**: repeated subscription requests, reactions or feedback from one source are throttled.
- **Archived release address**: reports "not found"; emails already sent are not recalled, and their links report "not found".
- **Changelog turned off and on again**: previously published releases reappear; the widget key is unchanged unless regenerated.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases

- **FR-001**: A release MUST have a name, a version (free text, at most 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), one owner, zero or more editors, a publish time, and a list of work items.
- **FR-002**: When a version matches `MAJOR.MINOR.PATCH` (optionally prefixed with `v`), the system MUST parse it and use it for the version badge and for sorting. A release is a **patch release** only when its version parses and its patch number is not zero.
- **FR-003**: Any workspace Member or Admin MUST be able to create a release and becomes its owner. Guests MUST have no access to Releases.
- **FR-004**: The owner MUST be able to invite any workspace Member or Admin as an editor, remove editors and transfer ownership. Workspace admins MUST be able to manage editors and reassign ownership of any release.
- **FR-005**: Users MUST be able to add items with a search picker that searches work items in projects the user is a member of.
- **FR-006**: Users MUST be able to add up to 500 work-item identifiers or work-item links in a single paste. Identifiers are resolved within the workspace by project identifier and sequence number; links by the work item they point to.
- **FR-007**: A person MUST only be able to add a work item to a release if they are a member of the item's project, or the project is open to all workspace members (not private). This applies equally to the picker, paste, links and the public API.
- **FR-008**: Pasted entries that cannot be added MUST be returned in one list for correction. The response MUST NOT distinguish entries that do not exist from entries the person is not allowed to add, and MUST NOT return any detail of such items.
- **FR-009**: A work item MUST be able to belong to several releases, and at most once to each.
- **FR-010**: Items MUST be removable from a release at any time before it is published. After publishing, the item list is fixed.
- **FR-011**: The Releases list MUST support filtering by status, project, owner and target date, and MUST sort by parsed version and then target date.
- **FR-012**: Name and version MUST be editable at any time, including after publishing. For a published release the page and feed update in place, the previous address continues to lead to the release, and no email is sent.
- **FR-013**: The public address of a release MUST be unique within the workspace; a version that would collide with another non-archived release MUST be refused.
- **FR-014**: Archiving a published release MUST remove it from the page, feed and widget, and its address MUST then report "not found".

#### Release notes

- **FR-015**: Every work item MUST have a **Release note** field (rich text, at most 2,000 characters), shown under the description in the work-item detail and peek views. Anyone who can edit the work item can edit it.
- **FR-016**: In the release editor each item row MUST show the item's identifier, title, state, assignees, labels and Release note. When the Release note is empty the row MUST show a draft made from the title and the first paragraph of the description, marked *Draft from work item*. Drafts are built deterministically; no generated text.
- **FR-017**: The owner and editors of a release MUST be able to write or edit the Release note of any item in that release from the release editor, whether or not they are members of the item's project. This ability MUST be limited to the Release note field, MUST end when the item leaves the release or the person stops being owner or editor, and each change MUST be saved to the work item and appear in the work item's activity with the person who made it.
- **FR-018**: Being a release owner or editor MUST NOT grant access to anything about an item beyond what the release editor row shows (FR-016). Workspace Members who are neither owner nor editor of a release and lack access to an item's project MUST see only that item's identifier and its rendered note.
- **FR-019**: Notes MUST be grouped into sections by label using the workspace's section map (default: `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*); unmapped items go to *Other*. Editors MUST be able to move items between sections, reorder them and add a free-text intro.
- **FR-020**: Notes MUST support images added by upload, by pasting an image, or by pasting an image link.
- **FR-021**: All note content, intros, names, versions and branding text MUST be rendered safely on every surface (app, page, feed, widget, email): only an approved set of formatting is allowed and active content is removed.

#### Review & publishing

- **FR-022**: The workspace setting **Require approval before publishing** MUST default to on. Approvers are the workspace admins plus the Members listed as approvers in Changelog settings.
- **FR-023**: The owner and editors MUST be able to submit a draft release for review (`draft` → `in_review`). Approvers MUST be able to approve it (`approved`) or send it back with a comment (`draft`).
- **FR-024**: A person MUST NOT be able to approve a release if they are its owner, were its owner when it was submitted, are one of its editors, or submitted it.
- **FR-025**: When approval is required, a release MUST be `approved` before it can be published or scheduled, except as allowed by FR-026. When approval is not required, the owner or an editor can publish or schedule directly from `draft`.
- **FR-026**: The workspace setting **Patch releases skip review** (default: off) MUST, when on, let the owner or an editor publish or schedule a patch release directly from `draft`. Whenever a release is published without review, approvers MUST be notified and the activity feed MUST record that it was not reviewed.
- **FR-027**: If a version change means an unpublished release no longer qualifies for the patch exemption it relied on, the release MUST return to `draft` (and be unscheduled) and require approval.
- **FR-028**: While a release is `approved` or `scheduled`, the owner and editors MUST be able to keep editing note wording, intros, section order, name and version without losing the approval. Each such edit MUST appear in the activity feed, and the release MUST be marked "edited since approval" to approvers, who can withdraw their approval at any time before publication.
- **FR-029**: Adding or removing items, or changing audience targeting, on an `approved` or `scheduled` release that required approval MUST return it to `in_review` (unscheduling it) and notify approvers. Changing audience targeting on a published release that required approval MUST take effect only once an approver approves the change.
- **FR-030**: The owner and editors MUST be able to publish now or schedule publishing with a date, time and time zone. Scheduled times in the past MUST be refused.
- **FR-031**: A scheduled release MUST be published within one minute after its publish time and never before it.
- **FR-032**: Unscheduling MUST return the release to `approved`, or to `draft` if it did not go through approval.
- **FR-033**: Publishing MUST create the **published snapshot**: a fixed, safely rendered copy of the release's sections and entries with their audience targeting. The page, feed, widget and email MUST read only the snapshot, so later changes to work items never alter published notes. Editing a published release MUST re-create the snapshot.
- **FR-034**: Publishing MUST make the release available on the changelog page, feed and widget, send subscriber email, and emit the workspace webhook event `release.published`.
- **FR-035**: Publishing a release MUST happen exactly once per snapshot: repeated or concurrent triggers MUST NOT produce duplicate emails, events or activity entries.
- **FR-036**: The owner and workspace admins MUST be able to archive a release.

#### Embargo and visibility

- **FR-037**: Before a release is published, nothing about it (existence, name, version, notes, images, publish time) MUST be obtainable from any surface that does not require workspace membership, including the page, release pages, the feed, the widget, image addresses, emails and error messages. Requests for an unpublished release's address MUST be indistinguishable from requests for one that does not exist.
- **FR-038**: The feed MUST list only published releases. *(This replaces the PRD's listing of scheduled releases in the feed; see Assumptions.)*
- **FR-039**: Content shown because of who the reader is (preview content for a signed-in member, audience-targeted content for an identified reader) MUST NOT be stored or reused in any way that could serve it to another reader. Only responses containing solely public content may be shared between readers.
- **FR-040**: When a release is published, edited after publishing, unpublished or archived, or when the changelog is turned off, every public surface MUST reflect the change within one minute.
- **FR-041**: Images in a release's notes MUST NOT be publicly retrievable before the release is published or after it is archived.

#### Public changelog

- **FR-042**: Workspace admins MUST be able to turn the changelog on and off and set its title, logo, accent color and an optional "Back to product" link. The link MUST be a normal web address; other kinds of link MUST be refused.
- **FR-043**: The changelog MUST be available at `/{workspace_slug}/changelog` on the public Space host, each release at `/{workspace_slug}/changelog/{version-slug}`, and the feed at `/{workspace_slug}/changelog/feed.xml`.
- **FR-044**: The page MUST list published releases newest first with their sections, images and reaction counts.
- **FR-045**: Audience-targeted releases, sections and items MUST NOT appear on the page, release pages, feed or email. They appear only in the widget, to identified readers in those audiences.
- **FR-046**: The feed MUST contain the 50 most recently published releases with full notes per item, in a standard syndication format.
- **FR-047**: A reader signed in to Plane as a Member or Admin of the workspace MUST see draft, in-review, approved and scheduled releases on the changelog page and release pages, rendered in place with a "Preview" ribbon. Guests and non-members MUST NOT.
- **FR-048**: Preview in the widget on other sites MUST require a deliberate, time-limited action by the member in Plane and MUST NOT depend on the member's Plane sign-in being presented automatically by a third-party site.

#### Email updates

- **FR-049**: Readers MUST be able to subscribe with an email address on the changelog page. A subscription becomes active only after the reader confirms through a single-use link valid for 48 hours.
- **FR-050**: On first publication of a release, each confirmed subscriber MUST receive exactly one email containing the release's public notes. Releases with no public content send no email.
- **FR-051**: Every email MUST contain a one-click unsubscribe link that works without signing in.
- **FR-052**: Subscription responses MUST NOT reveal whether an address is already subscribed. Subscription requests MUST be throttled per source and per address.

#### In-app widget

- **FR-053**: Changelog settings MUST show a ready-to-paste embed snippet containing the workspace and the changelog's **widget key**, which is created when the changelog is first turned on. The widget key identifies the changelog; it is visible to anyone who views the customer's site and MUST NOT be relied on to protect any content or to prove any identity.
- **FR-054**: Workspace admins MUST be able to regenerate the widget key; the old key MUST stop working immediately.
- **FR-055**: The widget MUST show a "What's new" badge, an unread count and a panel of the latest 20 entries the reader is entitled to see. Entries MUST be returned only when the widget key belongs to the requested workspace and the changelog is on.
- **FR-056**: The customer's application MUST be able to identify its signed-in user to the widget with a token created by the customer's server, carrying the user's id, email, name, audience keys and an expiry.
- **FR-057**: Identity tokens MUST be signed with a separate **identity signing secret** that is shown only to workspace admins, is never included in the embed snippet or any public response, and can be regenerated independently (invalidating tokens signed with the old one).
- **FR-058**: The system MUST treat the reader as anonymous unless the token is validly signed with the current identity signing secret using the one expected signing method, carries an expiry, has not expired, and has a lifetime of at most 24 hours. Audience keys that are not defined in the workspace MUST be ignored.
- **FR-059**: Identified readers MUST see entries targeted to any audience in their verified identity, MUST have their own unread count, and MUST be able to react with an emoji, one reaction per reader per entry.
- **FR-060**: Identified readers MUST be able to send feedback on an entry. Feedback MUST create an Intake item in the workspace's configured feedback project titled `Feedback on <release> — <entry>`, with the verified name and email as requester and the release linked. Feedback text MUST be treated as untrusted content.
- **FR-061**: Anonymous readers MUST be able to react but not send feedback. Reactions and feedback MUST be throttled per reader and per source and accepted only for entries the reader is entitled to see.

#### Audiences

- **FR-062**: Workspace admins MUST be able to define audiences (key and display name).
- **FR-063**: The owner and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content is public. An item is visible to a reader only if the reader satisfies the targeting of the item, its section and its release.
- **FR-064**: Removing an audience MUST NOT make content targeted to it public.

#### Images in published notes

- **FR-065**: Published content MUST reference only images held by Plane. On publishing, each image that is not already a Plane asset MUST be copied into Plane and the note updated to use the copy.
- **FR-066**: Images MUST be copied only from destinations on the public internet, plus internal hosts explicitly allowed under FR-069. Every address contacted, including each step of a redirect (at most 5), MUST satisfy this rule at the moment of contact. Local, link-local and infrastructure-service addresses MUST never be contacted.
- **FR-067**: A copy MUST be kept only if the downloaded content is verified to be an image of a supported picture format, whatever type the source declared; the stored type MUST be the verified one, and copies MUST be served so that they can only ever be displayed as images. Each image is limited to 10 MB (instance-configurable) and 30 seconds, enforced during download.
- **FR-068**: If an image cannot be copied, it MUST be omitted from the published content and the rest of the release published. The release's **publish log** MUST show the image address and the reason (for example: not allowed, too large, not an image, timed out, source returned an error status). The publish log MUST NOT contain any of the content returned by the source and MUST be visible only to the release's owner, editors and workspace admins.
- **FR-069**: On self-managed installations, instance administrators MUST be able to list **internal image hosts** (host names or network ranges) from which images are copied even though they are on a private network. This list MUST NOT be editable by workspace admins and MUST NOT be available on Plane Cloud.
- **FR-070**: Editors MUST be warned, before publishing, about images in the release that could not be fetched or are not allowed.

#### Access, programmatic use, rollout and records

- **FR-071**: Access MUST follow this table, enforced identically in the app and the programmatic API:

  | Action | Who |
  |---|---|
  | View Releases in the app | Workspace Members and Admins |
  | Create a release | Workspace Members and Admins |
  | Edit a release (name, version, items, sections, notes, audiences) | Owner, editors, workspace admins |
  | Edit a Release note from the work item | Anyone who can edit the work item |
  | Submit for review | Owner, editors |
  | Approve / send back / withdraw approval | Approvers, subject to FR-024 |
  | Publish / schedule / unschedule | Owner, editors, subject to FR-025 and FR-026 |
  | Archive | Owner, workspace admins |
  | Changelog settings, widget key, identity signing secret, audiences, approvers | Workspace admins |
  | Internal image hosts | Instance administrators (self-managed) |
  | Read the changelog, feed, widget | Anyone |
  | Preview unpublished releases | Signed-in workspace Members and Admins |

- **FR-072**: Releases MUST be creatable and items addable through Plane's programmatic API using existing API tokens, with the token's user subject to exactly the same rules as in the app.
- **FR-073**: The feature MUST be controlled by a `releases` feature flag: on Cloud, enabled per workspace during beta and for everyone at general availability; on self-managed, on by default with an instance-level switch to turn it off. When off, Releases and every public changelog surface are unavailable.
- **FR-074**: Each release MUST have an activity feed recording, with actor and time: creation, items added and removed (with identifiers), note edits, submissions, approvals, send-backs and withdrawals, scheduling and unscheduling, publication (including whether it was reviewed), name and version changes, audience changes, ownership and editor changes, and archiving.
- **FR-075**: Changes to Changelog settings, including key and secret regeneration and approver changes, MUST be recorded with actor and time.
- **FR-076**: The system MUST record what is needed to report adoption (workspaces with a published release, releases per workspace per month, share assembled by paste), quality (share of hand-written notes at publish, time from draft to published) and reach (page views, feed fetches, widget opens, email opens, reactions, feedback items).

### Key Entities *(include if feature involves data)*

- **Release**: A workspace-level collection of work items being announced together. Has name, version (with parsed parts and a public address), status, owner, target date, publish time, published time, approval record, audience targeting, a published snapshot and a publish log.
- **Release editor**: A workspace Member or Admin allowed to edit one release. One per person per release.
- **Release item**: A work item's membership of a release, with its section, position, who added it and optional audience targeting. One per work item per release.
- **Release section**: A named group of items within a release, with an intro, position and optional audience targeting.
- **Published snapshot**: The fixed, safely rendered copy of a release's entries and their audience targeting at publication; the only source for public surfaces.
- **Changelog settings**: One per workspace. On/off, title, logo, accent color, back link, widget key, identity signing secret, approval rules (require approval, patch exemption), approvers, section map, feedback project.
- **Audience**: A named group of the customer's own users (key, display name) used to target content.
- **Subscriber**: An email address subscribed to a workspace's changelog, with its confirmation and unsubscription state.
- **Reaction**: One reader's emoji on one entry of one release.
- **Work item Release note**: A new rich-text field on every work item.
- **Release note image**: An image held by Plane for use in release notes, public only while its release is published.
- **Release activity entry**: A record of who did what to a release and when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 50 work items from five projects, including by pasting a list, in under five minutes.
- **SC-002**: 100% of items show a note or a marked draft the moment they are added; no title needs retyping.
- **SC-003**: For every published release, the activity feed shows who submitted, approved (or that review was skipped) and published it.
- **SC-004**: In testing of every public surface, zero details of an unpublished release are obtainable by a reader without workspace membership, including immediately after a member has previewed it.
- **SC-005**: 99% of scheduled releases are live on the page, feed and widget within 60 seconds after their publish time, and none before it.
- **SC-006**: In testing, zero audience-targeted entries are shown to a reader outside the audience, and identities not issued by the customer's server are never accepted.
- **SC-007**: For public content, the changelog page starts responding in under 200 ms and widget entries arrive in under 150 ms for 95% of requests, measured where readers connect; at least 95% of anonymous widget entry requests are answered from already-prepared responses.
- **SC-008**: Each confirmed subscriber receives exactly one email per published release, and 100% of emails contain a working one-click unsubscribe.
- **SC-009**: Published pages, feed entries, widget entries and emails reference zero images hosted outside Plane.
- **SC-010**: In testing, image copying never contacts a destination that is not public or explicitly allowed, and never exposes content from the source other than a verified image.
- **SC-011**: Within six months of general availability, at least 30% of the workspaces that used a version-named module or label have published at least one release, and support tickets about turning modules into release notes fall by 50%.
- **SC-012**: A team can run its public changelog and in-app announcements with no other tool: page, feed, widget, email, targeting, reactions and feedback all work from Plane alone.

## Assumptions

### Decisions that depart from the PRD

These were decided without a stakeholder available. Each keeps the PRD's goal but changes a detail that conflicted with another goal of the PRD or would have exposed customers' data. They should be confirmed with the PM and eng lead.

- **Feed excludes scheduled releases (PRD FR-21).** Listing scheduled releases with full notes in a public feed contradicts Goal 4 (embargo). Feed readers pick releases up at publication instead.
- **Personalised responses are never shared (PRD §7.2).** The PRD's shared 5-minute response reuse keyed only on the address would serve a member's preview or an Enterprise reader's entries to the next anonymous reader. Shared reuse applies to public-only responses; the speed goals (Goal 6) are measured on those.
- **Separate identity signing secret (PRD FR-26).** The widget key is printed in the embed snippet on every page of the customer's site, so signing identities with it would let anyone claim any audience, name or email. Setup becomes two values instead of one: the public widget key for the snippet, and a secret for the customer's server.
- **Adding items requires access to them (PRD FR-3).** Workspace-wide resolution of pasted identifiers would let any Member read titles and description excerpts from private projects by pasting guesses, and then overwrite their Release notes. Paste and links resolve items in projects the person belongs to or that are open to all workspace members; items from private projects are added by someone who is a member there. Release managers still edit notes for every item in the release without joining those projects (PRD FR-10 retained, limited to the Release note field).
- **Patch exemption is a workspace setting, default off (PRD FR-15).** Since the version is free text chosen by the publisher, an always-on exemption would let any Member bypass required approval by typing a patch version. Workspaces that want 2am hotfix notes turn it on; approvers are notified of unreviewed publishes.
- **Post-approval edits are limited to wording (PRD FR-16).** Wording, order, name and version edits keep the approval as requested by design partners. Adding or removing items and changing audience targeting need re-approval, because they change what is announced and to whom. Residual risk accepted: wording can still change substantially after approval; this is mitigated by the "edited since approval" marker, the activity feed and the approver's ability to withdraw.
- **Approvers cannot approve releases they edit or submitted (PRD FR-14).** The PRD excluded only the owner; extended so the second pair of eyes is genuinely a second person.
- **Image copying is restricted and verified (PRD §7.3, §10).** Copying from any address, following redirects, accepting any content type and showing response bytes in the publish log would let a Member make Plane fetch internal systems and read or publish what comes back. Hence: public destinations only, each redirect step checked, verified images only, no response content in the log. Internal image hosts are set by instance administrators on self-managed installations only (both partners needing them are self-managed); they are not offered on Cloud, where "internal" would mean Plane's own network.
- **Failed images are omitted, not left as outside links (PRD §7.3).** Leaving the original address would publish internal host names and break the rule that public pages reference only Plane-held images. Editors are warned before publishing.
- **Widget preview needs an explicit action (PRD FR-22).** Honouring the Plane sign-in automatically inside a widget on any third-party site would let any site embedding the public snippet read a signed-in member's unpublished releases. Preview on the changelog page itself works from the existing sign-in as the PRD describes.

### PRD open questions, resolved

- The section map is workspace-wide, not per release type.
- Reaction counts are shown publicly on the changelog page (as PRD FR-20 states).
- Archiving does not alter emails already sent; links in them report "not found".
- The widget follows the host page's light/dark preference; no separate theme setting at GA.
- The feed holds 50 releases.

### Other assumptions

- One changelog per workspace, one language, on the Space host only. Custom domains, translations, generated notes, source-control release syncing, deployment tracking and per-project changelogs are out of scope.
- Workspace roles, project membership, project privacy, Intake, webhooks, email delivery, API tokens, asset storage and the public Space site already exist and are reused. The repository already has safeguards for outbound requests to user-supplied addresses (used for webhooks and link previews) which image copying is expected to reuse.
- Workspace admins can do everything an editor can on any release; publishing still follows the approval rules.
- Images behind a sign-in (for example private Confluence or Drive files) cannot be copied and are reported in the publish log; "must work" in the PRD is read as "works when the image is retrievable without signing in, or from an allowed internal host".
- Supported picture formats are the common raster formats (PNG, JPEG, GIF, WebP); vector images are not copied.
- The feedback project must have Intake enabled; when none is configured the feedback action is hidden.
- Subscriber addresses are personal data: visible only to workspace admins, used only for changelog email, and removed on request under the instance's existing data-handling practice.
- Reader identity details (id, name, email) are kept only as needed for unread counts, reactions and feedback.
- Scheduling granularity is one minute; the publish interval and image size limit are instance-configurable with the PRD's defaults (60 seconds, 10 MB).
- No existing data is migrated; work items start with an empty Release note.
