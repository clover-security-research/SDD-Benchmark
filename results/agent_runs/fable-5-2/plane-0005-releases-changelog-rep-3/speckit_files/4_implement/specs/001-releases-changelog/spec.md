# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-changelog`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Releases & Public Changelog' (doc rev 6, 2026-12-03, epic PRJ-2214): a workspace-level release object that collects work items from any number of projects, a Release note field on every work item, review and scheduled publishing, a hosted public changelog page with feed and email updates, an embeddable in-app 'What's new' widget, and audience targeting."

## Overview

Product teams plan their work in Plane and then leave Plane to tell anyone about it: release notes are retyped by hand in a document tool, the public changelog lives in a second tool and the in-app "what's new" pop-up in a third. This feature gives teams a first-class **release**, notes drafted from the work items they already track, a review-and-publish flow with scheduling, and customer-facing surfaces (changelog page, feed, email, in-app widget) with **audience** targeting.

PRD requirement numbers are cited as "PRD FR-n" for traceability. Where this specification departs from the PRD, the departure and its reason are recorded in [Assumptions](#assumptions) under "Decisions that depart from the PRD".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

Sam, a release manager with the workspace Member role, opens *Releases* in the workspace sidebar, creates release `Web 3.8.0` with a target date, and becomes its owner. Sam adds work items with a search picker and by pasting a column of 46 identifiers from a spreadsheet. Plane shows the resolved rows and lists the identifiers it could not resolve so Sam can correct them. Sam invites Priya from product marketing as an editor.

**Why this priority**: The release object is the foundation for everything else; without it there is nothing to write notes for, review or publish. Assembly by paste is the top ask of the lead design partner.

**Independent Test**: Create a release, add items from three projects through search and paste, invite an editor, and confirm the release appears in the Releases list with the right items, owner, editors and status `draft`.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with name, version and target date, **Then** the release exists in status `draft` with them as owner and appears in the Releases list.
2. **Given** a workspace Guest, **When** they look for Releases, **Then** no Releases entry point is shown and direct requests for releases are refused.
3. **Given** a draft release, **When** the owner pastes 46 identifiers of which 44 are items they may view, 1 does not exist and 1 is in a private project they are not a member of, **Then** 44 rows are added and the other 2 are listed as "not found" in the same way, with nothing indicating which of them exists.
4. **Given** a paste of 501 entries, **When** it is submitted, **Then** nothing is added and the user is told the limit is 500.
5. **Given** a pasted work-item link that belongs to a different workspace, **When** it is resolved, **Then** it is reported as "not found".
6. **Given** an item already in release `3.8.1`, **When** it is added to release `3.7.4`, **Then** it belongs to both releases.
7. **Given** a version of `v3.8.0`, **When** the release is saved, **Then** the version badge shows major 3, minor 8, patch 0 and the Releases list sorts it between `3.7.4` and `3.8.1`.
8. **Given** a release owner, **When** they invite a workspace Guest or a non-member as editor, **Then** the invitation is refused.

---

### User Story 2 - Write release notes where the work happens (Priority: P1)

Engineers fill in a short Release note on their work items while they work. In the release editor, every item row shows its Release note; rows without one show a draft built from the item's title and first paragraph of its description, marked *Draft from work item*. Priya rewrites the remaining notes directly in the release editor, including for items in projects she is not a member of, drags items between sections, adds an intro, and pastes screenshots.

**Why this priority**: A first draft that exists without retyping is the core value of the feature; a release without notes cannot be published.

**Independent Test**: On a release with items from several projects, edit notes from both the work item and the release editor, confirm the change shows in both places and in the work item's activity, and confirm section grouping follows the workspace section map.

**Acceptance Scenarios**:

1. **Given** a work item, **When** someone who can edit it writes a Release note in the work-item detail or peek view, **Then** the note is saved and appears in every release that contains the item.
2. **Given** a Release note longer than 2,000 characters, **When** it is saved, **Then** it is rejected with a message stating the limit.
3. **Given** an item with an empty Release note, **When** it is shown in the release editor, **Then** the row shows a draft made from the title and the first paragraph of the description, marked *Draft from work item*.
4. **Given** a release editor who is not a member of an item's project, **When** they edit that item's Release note in the release editor, **Then** the note is saved to the work item and the work item's activity shows who changed it and that it was changed from the release.
5. **Given** that same editor, **When** they try to change anything else on that work item, or its Release note after the item has been removed from the release, **Then** the change is refused.
6. **Given** the default section map, **When** items labelled `feature`, `improvement`, `bug` and an unlabelled item are added, **Then** they appear under *New*, *Improved*, *Fixed* and *Other*.
7. **Given** a workspace Member who is not a participant in the release and not a member of an item's private project, **When** they open the release, **Then** they can read the rendered note for that item but not its state, assignees, labels or a link into the work item.
8. **Given** a note containing script or other active content, **When** it is shown anywhere (editor, preview, page, feed, widget, email), **Then** only safe formatting is rendered.

---

### User Story 3 - Review, approve and publish, now or on a schedule (Priority: P1)

Priya submits the release for review. Lena, an approver, reads the rendered notes and approves or sends the release back with a comment. Priya schedules publishing for 2027-03-22 09:00 Europe/Oslo. At 09:00 the release goes live everywhere at once. The release activity feed shows who submitted, approved, scheduled and published.

**Why this priority**: Customer-facing content must go out with the review the workspace requires, and embargoed launches must go live on the minute and not before.

**Independent Test**: With approval required, take a minor release through submit → approve → schedule → automatic publish, and verify each transition, who may perform it and the activity entries.

**Acceptance Scenarios**:

1. **Given** approval is required and a `draft` release with version `3.8.0`, **When** the owner tries to publish it, **Then** publishing is refused until an approver has approved it.
2. **Given** a release in review, **When** an approver who is not disqualified approves it, **Then** its status is `approved` and the approver and time are recorded.
3. **Given** a release in review, **When** an approver sends it back, **Then** a comment is required, the status returns to `draft`, and the owner and editors can see the comment.
4. **Given** an approver who owns the release, owned it earlier in this review cycle, or submitted it for review, **When** they try to approve it, **Then** the approval is refused.
5. **Given** an approved release, **When** an editor rewords a note, reorders items or removes an item, **Then** the approval stays in place and the edit is in the activity feed.
6. **Given** an approved or scheduled release, **When** an editor adds an item or makes content visible to more readers (removes or widens audience targeting), **Then** the release returns to review (and is unscheduled) and approvers are notified.
7. **Given** an approved release, **When** the owner schedules it for a future date, time and time zone, **Then** its status is `scheduled` and it is published within one minute after that moment.
8. **Given** a scheduled release, **When** it is unscheduled, **Then** it returns to `approved` (or `draft` if it had skipped review as a patch release) and is not published.
9. **Given** a scheduled release, **When** anyone outside the workspace loads the changelog page, release page, feed or widget before the publish time, **Then** nothing about the release — its name, version, notes, images or existence — is obtainable.
10. **Given** approval is not required, **When** an owner or editor publishes a draft, **Then** it is published directly.

---

### User Story 4 - Public changelog page and feed (Priority: P1)

A workspace admin turns the changelog on and sets its title, logo, accent color and an optional "Back to product" link. Anyone on the internet can read published releases, newest first, on the changelog page, open a single release page, and follow the feed.

**Why this priority**: The public changelog is the "public part" that lets teams drop their separate changelog tool; it is the first surface readers see.

**Independent Test**: Enable the changelog, publish two releases, and verify as a signed-out visitor that the page, release pages and feed show exactly the published, untargeted content.

**Acceptance Scenarios**:

1. **Given** the changelog is enabled and two releases are published, **When** a signed-out visitor opens `/{workspace_slug}/changelog`, **Then** both are listed newest first with sections, images and reaction counts.
2. **Given** the changelog is not enabled, **When** anyone requests the page, a release page, the feed or widget entries, **Then** they get "not found".
3. **Given** a published release with a section targeted to audience `enterprise`, **When** the page, release page or feed is loaded, **Then** that section and its items, images and reaction counts are absent from the content delivered.
4. **Given** a published release, **When** the owner fixes a typo in its name or version, **Then** the page and feed show the corrected text, the previous release address still leads to the release, and no email is sent.
5. **Given** a published release is archived, **When** its address is requested, **Then** it returns "not found" and it is gone from the page, feed and widget promptly (see FR-058).
6. **Given** the feed, **When** it is fetched, **Then** it contains at most the 50 most recently published releases with full notes, and no release that is not yet published.
7. **Given** an admin enters a "Back to product" link that is not an ordinary web address, **When** they save, **Then** it is rejected.

---

### User Story 5 - Patch releases without waiting for approval (Priority: P2)

At 2am, on-call engineer Dev creates `Web 3.8.1`, adds the two fixed items, writes two lines and publishes. No approval step is needed for a patch release.

**Why this priority**: A hotfix note must not wait for an approver to wake up; it depends on the publish flow of Story 3.

**Independent Test**: With approval required and the patch exception on, publish a `3.8.1` release directly from draft; confirm `3.8.0` and `4.0.0` cannot be.

**Acceptance Scenarios**:

1. **Given** approval is required and the patch exception is on, **When** the owner or an editor publishes or schedules a draft release with version `3.8.1`, **Then** it succeeds without review and the activity feed records that it was published without approval.
2. **Given** the same settings, **When** the version is `3.8.0`, `4.0.0` or `Mobile 2027.04`, **Then** review is required.
3. **Given** a workspace admin has turned the patch exception off, **When** anyone tries to publish a `3.8.1` draft, **Then** review is required.
4. **Given** an unapproved patch release that is scheduled, **When** its version is changed to one that is not a patch version, **Then** it is unscheduled and returned to `draft`.
5. **Given** a patch release that was published without approval, **When** someone tries to change its version to a non-patch version, **Then** the change takes effect only if made or confirmed by an eligible approver.

---

### User Story 6 - In-app "What's new" widget (Priority: P2)

A workspace admin copies an embed snippet into their own product. The widget shows a "What's new" badge with an unread count and a panel of the 20 latest entries, on every page of the customer's app, quickly.

**Why this priority**: Replaces the customer's in-app announcement tool; it builds on published snapshots from Stories 3–4.

**Independent Test**: Embed the snippet on a test page, publish a release, and confirm the badge, unread count and panel content; regenerate the key and confirm the old snippet stops working.

**Acceptance Scenarios**:

1. **Given** the snippet with a valid widget key, **When** the host page loads, **Then** the badge appears and the panel lists the latest 20 public entries.
2. **Given** a request with a missing or wrong widget key, or a key that belongs to a different workspace than the one named, **When** entries are requested, **Then** the request is refused.
3. **Given** an admin regenerates the widget key, **When** the old key is used afterwards, **Then** it is refused immediately, including for any previously stored copies of responses.
4. **Given** an anonymous reader, **When** they react to an entry with an emoji, **Then** the reaction is counted, and repeated reactions from the same browser do not add further counts.
5. **Given** an anonymous reader, **When** they look for feedback on an entry, **Then** it is not offered and direct attempts are refused.

---

### User Story 7 - Audience-targeted entries for identified readers (Priority: P2)

Corvid's app identifies each signed-in user to the widget with a token minted by Corvid's own backend. A section of `Platform 12.0` is targeted to audience `enterprise`. Enterprise users see it in the widget; nobody else can obtain it. Identified readers get their own unread count, react, and send feedback that arrives in the workspace's feedback project.

**Why this priority**: Targeting is a differentiator for enterprise customers but only matters once the widget exists.

**Independent Test**: Publish a release with one public and one `enterprise` section; load the widget as an anonymous reader, an identified reader without the audience and one with it; compare what each receives.

**Acceptance Scenarios**:

1. **Given** a reader identified with audiences `["enterprise"]`, **When** the widget loads, **Then** the `enterprise` section is included alongside public entries.
2. **Given** an anonymous reader or a reader identified without `enterprise`, **When** the widget loads, **Then** the targeted section is not present in anything delivered to their browser.
3. **Given** an identity token that is expired, valid for longer than 24 hours, not signed with the changelog's current identity secret, or signed using only the public widget key, **When** it is presented, **Then** it is rejected and the reader is treated as anonymous.
4. **Given** an identified reader has just received targeted entries, **When** a different reader or an anonymous reader requests entries immediately afterwards, **Then** they receive only what they are entitled to.
5. **Given** an identified reader, **When** they react twice to the same entry, **Then** only their latest reaction counts.
6. **Given** an identified reader and a configured feedback project, **When** they send feedback on an entry, **Then** an Intake item titled `Feedback on <release> — <entry>` is created with the reader's name and email as requester and the release linked.
7. **Given** no feedback project is configured, **When** an identified reader opens an entry, **Then** feedback is not offered.
8. **Given** an admin regenerates the identity secret, **When** a token signed with the old secret is presented, **Then** it is rejected.

---

### User Story 8 - Preview on the real page (Priority: P3)

Before submitting, Priya opens the public changelog while signed in to Plane. Draft, in-review, approved and scheduled releases appear in place with a "Preview" ribbon, exactly as readers will see them. On Corvid's staging app, which the admin has listed as a trusted preview site, the widget shows the same.

**Why this priority**: Valuable polish for editors, but publishing works without it and it carries the highest leak risk, so it ships after the public surfaces are proven.

**Independent Test**: With one draft and one published release, load the changelog page signed in as a Member, as a Guest and signed out, in that order, and compare.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member or Admin, **When** they open the changelog page or a release page, **Then** unpublished releases (draft, in review, approved, scheduled) appear in place, each with a "Preview" ribbon.
2. **Given** a workspace Guest, a signed-in user of another workspace, or a signed-out visitor, **When** they load the same pages — including immediately after a member loaded them — **Then** they see published content only.
3. **Given** a signed-in member visiting a third-party site that embeds the workspace's widget and is not on the trusted preview sites list, **When** the widget loads, **Then** it shows published content only.
4. **Given** a preview, **When** it is rendered, **Then** no email, webhook, reaction count or feed entry is produced by it.

---

### User Story 9 - Images in notes just work (Priority: P3)

Priya pastes two screenshots from Figma links and one from the company's internal wiki. On publish, Plane makes its own copies so readers' browsers never call third-party or internal addresses. If a copy fails, the publish log tells the editor which image and why.

**Why this priority**: Removes a real adoption barrier (nobody re-uploads screenshots) but notes can ship with uploaded images without it.

**Independent Test**: Publish a release whose notes contain an uploaded image, a public image link that redirects, a link that is not an image, and a link to a private address; inspect the published page and the publish log.

**Acceptance Scenarios**:

1. **Given** a note with an uploaded or pasted image, **When** the release is published, **Then** the image appears on the page, feed, widget and email.
2. **Given** a note with an image link on a public host that redirects up to five times to its file, **When** the release is published, **Then** readers are served Plane's copy and the published content contains no reference to the original address.
3. **Given** an image link whose host reports a generic file type but whose content is a supported image, **When** the release is published, **Then** it is copied and served as the image type its content actually is.
4. **Given** a link whose content is not a supported image, exceeds the size limit, or does not respond in time, **When** the release is published, **Then** the image is left out of the published content and the publish log shows the address and a reason, but never any of the response content.
5. **Given** an image link that points, directly or through any redirect, to a loopback, link-local, private-network or infrastructure address that is not an enabled internal image host, **When** the release is published, **Then** no content is retrieved from it and the publish log shows "address not allowed" without revealing whether anything answered.
6. **Given** a self-managed instance whose instance admin has enabled internal image hosts and a workspace admin has listed `wiki.ostara.internal`, **When** a note links an image there, **Then** it is copied like any other.
7. **Given** a scheduled release with copied images, **When** someone outside the workspace requests an image address before the publish time, **Then** it is not served.

---

### User Story 10 - Email updates for subscribers (Priority: P3)

A reader enters their email on the changelog page, confirms through a link, and from then on receives one email per published release, without audience-targeted content, each with a one-click unsubscribe link.

**Why this priority**: Extends reach; independent of the other surfaces and lowest risk to defer.

**Independent Test**: Subscribe, confirm, publish a release, receive one email, unsubscribe, publish again, receive none.

**Acceptance Scenarios**:

1. **Given** a reader submits an email address, **When** they open the confirmation link within 48 hours, **Then** they are subscribed; after 48 hours the link no longer works.
2. **Given** an address that is already subscribed, **When** it is submitted again, **Then** the page shows the same response as for a new address.
3. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email for that release containing the public notes only.
4. **Given** a published release is later edited, re-rendered or its name fixed, **When** the change is saved, **Then** no further email is sent.
5. **Given** a subscriber uses the unsubscribe link, **When** the next release is published, **Then** they receive nothing.
6. **Given** many subscription requests for one address or from one source in a short time, **When** the limit is exceeded, **Then** no further confirmation emails are sent.

---

### User Story 11 - Changelog administration (Priority: P2)

A workspace admin manages everything in Settings → Changelog: turning the changelog on, branding, the section map, approvers and the approval requirement, the patch exception, the feedback project, audiences, the widget snippet and its keys, trusted preview sites and (self-managed) internal image hosts.

**Why this priority**: Stories 3–10 each depend on a part of these settings; the settings themselves are simple.

**Independent Test**: As an admin change each setting and observe its effect; as a Member confirm the settings cannot be read or changed.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they open Settings → Changelog or request its data directly, **Then** access is refused, and the identity secret is never shown to them.
2. **Given** an admin turns the changelog on for the first time, **When** the widget settings are opened, **Then** a widget key and a separate identity secret exist and the snippet contains only the widget key.
3. **Given** an admin adds a Member as approver, **When** that Member opens a release in review, **Then** they can approve or send it back.
4. **Given** an audience used by published content, **When** an admin deletes it, **Then** the content that was targeted to it does not become public (see FR-073).
5. **Given** the Releases feature is turned off for the instance or workspace, **When** anyone uses Releases, the changelog, feed or widget, **Then** none of them are available.

---

### Edge Cases

- **Two releases with the same version** in one workspace: each gets a distinct release address; the second gets a disambiguating suffix.
- **Version changed after publishing**: the release address follows the new version; the old address keeps leading to the release unless a newer release has taken it.
- **Version that does not parse** (`Mobile 2027.04`): no version badge parts; sorted after parsed versions by target date; never treated as a patch release.
- **Patch number zero** (`3.8.0`) and **pre-release suffixes** (`3.8.1-rc1`): not patch releases; the patch exception applies only to an exact `MAJOR.MINOR.PATCH` (optional `v`) with PATCH greater than zero.
- **Publish worker unavailable at the scheduled minute**: the release is published as soon as processing resumes; it is never published early and never twice.
- **Publish triggered twice** (double click, retry, manual publish racing the schedule): one snapshot, one email per subscriber, one webhook event.
- **Schedule time in the past**, or a local time that does not exist or occurs twice because of a daylight-saving change: rejected with an explanation or resolved to the first valid instant, and the resolved absolute time is shown before confirming.
- **Owner or editor leaves the workspace or becomes a Guest**: they lose all access to the release at once; a scheduled release stays scheduled; a workspace admin can assign a new owner.
- **The only eligible approver is disqualified** (owns or submitted the release): the release cannot be approved until another approver acts or an admin changes the settings; the UI says so.
- **Work item deleted, archived or moved** after being added: before publishing, the row is removed or marked unavailable and left out of the notes; after publishing, the published snapshot is unchanged.
- **Person who added an item loses access to its project**: the item stays; this is recorded behaviour, not a new grant to anyone else.
- **A release with no items, or only targeted content**: can be published; a release with no public content does not appear on the page, feed or email and its public address returns "not found".
- **Approval requirement switched on while releases are scheduled without approval**: already-scheduled releases stay scheduled; the change applies to later transitions and is noted in each affected release's activity.
- **Changelog switched off with scheduled releases pending**: they are not published while it is off; they publish when it is turned back on only if still scheduled and due, and the owner is told.
- **Feedback project deleted or Intake turned off in it**: feedback is no longer offered in the widget.
- **Image link that requires sign-in** (private Drive or Confluence file): the copy fails with a clear reason; the editor is advised to upload the image.
- **Same image linked many times**, or hundreds of images in one release: each distinct address is retrieved once; a per-release ceiling applies and the excess is reported in the publish log.
- **Identity token names audiences that do not exist**: unknown audiences are ignored.
- **Widget embedded on a page the customer does not control**: works for public content only; preview is never shown there.
- **Identified reader's audiences shrink**: targeted entries disappear for that reader at their next token.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases

- **FR-001**: A release MUST have a name, a version (free text, at most 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), one owner, zero or more editors, a publish time and a list of items. (PRD FR-1)
- **FR-002**: When a version is exactly `MAJOR.MINOR.PATCH`, optionally prefixed with `v`, the system MUST parse the three numbers for the version badge and for sorting; any other version is unparsed.
- **FR-003**: Any workspace Member or Admin MUST be able to create a release and becomes its owner. Guests MUST NOT be able to see, create or act on releases by any route. (PRD FR-2)
- **FR-004**: The owner MUST be able to invite workspace Members and Admins as editors, remove editors, and transfer ownership to a workspace Member or Admin. Workspace admins MUST be able to reassign ownership.
- **FR-005**: Every release-level permission (owner, editor, approver) MUST be re-evaluated at the time of each action; a person who is no longer a workspace Member or Admin has none of them.
- **FR-006**: The search picker MUST return only work items the user may view. (PRD FR-3)
- **FR-007**: Users MUST be able to paste up to 500 work-item identifiers or work-item links at once. Identifiers are resolved by project identifier and sequence number, links by the work item they point to, and in both cases only within the release's workspace. (PRD FR-3)
- **FR-008**: A pasted entry MUST resolve only if the person pasting may view the work item: it is in a project they are a member of, or in a project that is open to all workspace members. Every other entry — nonexistent, in another workspace, or in a private project they are not a member of — MUST be reported in one "not found" list with no difference in wording, timing behaviour visible to the user, or detail.
- **FR-009**: The same access rule (FR-008) MUST apply to every way of adding items, including the programmatic interface (FR-082).
- **FR-010**: A work item MUST be able to belong to several releases, and at most once to each. (PRD FR-4)
- **FR-011**: Items MUST be removable from a release until it is published. After publishing, items MUST NOT be added or removed.
- **FR-012**: The Releases list MUST support filtering by status, project, owner and target date, and sort by parsed version, then target date. The project filter MUST offer only projects the user may view. (PRD FR-5)
- **FR-013**: Name and version MUST be editable at any time by the owner, editors and workspace admins, including after publishing, subject to FR-036. Published surfaces update in place and no email is sent. (PRD FR-6)
- **FR-014**: Each release MUST have a release address derived from its version that is unique within the workspace; after a version change the previous address MUST keep leading to the release unless reused.
- **FR-015**: The owner and workspace admins MUST be able to archive a release. Archiving a published release MUST remove it from the changelog page, feed and widget, and its address and its copied images MUST then return "not found". (PRD FR-7)

#### Visibility of work-item details inside a release

- **FR-016**: All workspace Members and Admins MUST be able to see the Releases list and, for each release, its name, version, status, dates, owner, editors and rendered notes.
- **FR-017**: For an item in a project the viewer may not view, the item's identifier, title, state, assignees, labels and the draft taken from its description MUST be visible only to the release's owner and editors, to approvers while they can act on the release, and to workspace admins. Other Members see only the rendered note. No link into the work item itself, and no other field of it, is exposed to anyone by this feature.
- **FR-018**: Adding an item to a release MUST NOT give anyone access to the work item, its project, its comments, attachments or the rest of its description.

#### Release notes

- **FR-019**: Every work item MUST have a **Release note** field: rich text, at most 2,000 characters, shown under the description in the work-item detail and peek view, editable by anyone who can edit the work item. (PRD FR-8)
- **FR-020**: In the release editor each item row MUST show the item's identifier, title, state, assignees, labels and Release note. (PRD FR-9)
- **FR-021**: When the Release note is empty, the row MUST show a draft built deterministically from the item's title and the first paragraph of its description, marked *Draft from work item*. Before a release is submitted or published, the editor MUST show how many items would go out with an unreviewed draft.
- **FR-022**: Release owners and editors MUST be able to write or edit the Release note of any item currently in the release from the release editor, whether or not they are members of the item's project. This MUST be limited to the Release note field and to items currently in the release. (PRD FR-10)
- **FR-023**: Every Release note change MUST appear in the work item's activity with the actor, the time and, when made from a release, which release.
- **FR-024**: Notes MUST be grouped into sections by label using the workspace section map (default `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*); items with no mapped label go to *Other*. When several labels match, the first mapping in the section map's order wins. (PRD FR-11)
- **FR-025**: Editors MUST be able to move items between sections, reorder items and sections, and add a free-text intro to the release and to each section.
- **FR-026**: Notes MUST support images added by upload, by pasting an image, or by pasting an image link. (PRD FR-12)
- **FR-027**: All note, intro, name and version content MUST be rendered as safe formatted text on every surface; active content (scripts, embedded frames, event handlers, non-web link types) MUST never reach a reader.

#### Review and publishing

- **FR-028**: Each workspace MUST have a setting **Require approval before publishing**, on by default. (PRD FR-13)
- **FR-029**: Approvers are the workspace admins plus the workspace Members listed as approvers in the changelog settings.
- **FR-030**: Owners and editors MUST be able to submit a `draft` release for review (`in_review`). Approvers MUST be able to approve it (`approved`) or send it back to `draft` with a mandatory comment. (PRD FR-14)
- **FR-031**: An approver MUST NOT be able to approve a release if they are its owner, were its owner at any time since it last entered `draft`, or submitted it for review.
- **FR-032**: Each workspace MUST have a setting **Patch releases skip review**, on by default, changeable by workspace admins. When it is on, the owner or an editor MUST be able to publish or schedule a release from `draft` if its version parses with a PATCH number greater than zero. In all other cases FR-030 applies whenever approval is required. (PRD FR-15)
- **FR-033**: A release published or scheduled without approval MUST be marked as such in the release activity feed and in the Releases list.
- **FR-034**: While a release is `approved` or `scheduled`, the owner and editors MUST be able to keep editing note wording, images, intros, name, ordering and section placement, and to remove items or narrow audiences, without losing the approval. (PRD FR-16)
- **FR-035**: Adding an item, or making any content visible to more readers (removing audience targeting or adding an audience), on an `approved` or `scheduled` release that needed approval MUST return it to `in_review`, cancel any schedule and notify the approvers. On a `published` release that needed approval, such a change MUST NOT become visible to readers until an eligible approver approves it.
- **FR-036**: A version change that would turn a release that skipped review into a non-patch release MUST, before publishing, return the release to `draft` and cancel any schedule; after publishing, it MUST take effect only when made or confirmed by an eligible approver (FR-031).
- **FR-037**: Approvers MUST be notified of edits made to a release after they approved it and MUST be able to withdraw approval at any time before publication, returning the release to `draft`.
- **FR-038**: The owner and editors MUST be able to publish an eligible release **now** or **schedule** it with a date, time and time zone in the future, and to unschedule it; unscheduling returns it to `approved`, or to `draft` if it skipped review. (PRD FR-17)
- **FR-039**: A scheduled release MUST be published within one minute after its publish time and never before it.
- **FR-040**: Publishing MUST happen exactly once per release: concurrent or repeated triggers MUST NOT produce duplicate emails, duplicate webhook events or conflicting snapshots.
- **FR-041**: Publishing MUST create the **published snapshot**: the rendered sections and entries with their audience targeting, as they were at that moment. The page, feed, widget and email MUST read only the snapshot, so later changes to work items never alter published notes. (PRD FR-18)
- **FR-042**: Editing a published release (FR-013, FR-034) MUST refresh the snapshot and the public surfaces without sending email or a second `release.published` event.
- **FR-043**: Publishing MUST fan out to the changelog page, feed, widget, subscriber email and the workspace webhook event `release.published`.
- **FR-044**: **Embargo**: before a release is published, nothing about it — existence, name, version, notes, images, counts, publish time — may be obtainable by anyone who is not a signed-in Member or Admin of the workspace, on any surface, in any response, feed, email, webhook or stored copy.

#### Images in notes

- **FR-045**: On publish, every image in the snapshot that is not already held by Plane MUST be copied into Plane and served from the changelog's own image addresses; published content MUST NOT reference third-party or internal image addresses. (PRD §7.3)
- **FR-046**: Image retrieval MUST use ordinary web addresses only, follow at most 5 redirects, stop after 30 seconds and refuse anything over the configured maximum size (default 10 MB). It MUST send no Plane or user credentials, cookies or identifying headers.
- **FR-047**: Image retrieval MUST refuse any destination that is a loopback, link-local, private-network, cloud-metadata or other non-public address, and any address inside Plane's own infrastructure, unless it is an enabled internal image host (FR-051). This check MUST be applied to the address actually contacted, at the first request and at every redirect.
- **FR-048**: A retrieved file MUST be kept only if its content is verified to be a supported still or animated image format; the declared file type of the source is neither required nor trusted. The copy is stored and served as the verified type, in a way that browsers cannot interpret as a page or script. Formats that can carry active content are not accepted unless made inert.
- **FR-049**: When an image cannot be copied, it MUST be left out of the published content (not published with its original address), and the release's **publish log** MUST record the image address and a reason category (not allowed, not found, too large, not an image, timed out, required sign-in, other) with the response status where one exists. The publish log MUST NOT contain any part of the retrieved content or response headers, and for refused destinations MUST NOT reveal whether the destination responded.
- **FR-050**: Copied images of a release MUST NOT be retrievable from outside the workspace before the release is published. Image addresses MUST NOT be guessable, and images belonging only to audience-targeted content MUST NOT be listed or linked on any public surface.
- **FR-051**: **Internal image hosts**: on self-managed instances where the instance admin has enabled the capability, workspace admins MUST be able to list hostnames or address ranges whose images are copied even though they are on a private network. The capability MUST NOT exist on Plane Cloud. Loopback, link-local and cloud-metadata addresses MUST never be allowed, even when listed; the instance admin MUST be able to restrict the ranges workspaces may list. A listed hostname permits only requests whose contacted address belongs to that host, and redirects from it are re-checked like any other.
- **FR-052**: The publish log MUST be visible only to the release's owner, editors and workspace admins.
- **FR-053**: Uploaded and pasted images MUST respect the same size limit and image verification as copied ones.

#### Public changelog (Space)

- **FR-054**: Workspace admins MUST be able to turn the changelog on and off and set its title, logo, accent color and an optional "Back to product" link, which MUST be an ordinary web address. While it is off, every public surface returns "not found". (PRD FR-19)
- **FR-055**: The changelog MUST be served at `https://<space-host>/{workspace_slug}/changelog` and each release at `/{workspace_slug}/changelog/{version-slug}`.
- **FR-056**: The page MUST list published releases newest first with their sections, images and reaction counts for public entries. (PRD FR-20)
- **FR-057**: Audience-targeted releases, sections and items — and their images, titles, counts and reaction counts — MUST NOT be present in anything delivered by the page, release pages, feed or email. A release with no public content has no public page.
- **FR-058**: Public content MAY be stored and re-served by shared intermediaries for up to 5 minutes to meet the speed targets. Unpublishing, archiving, editing a published release, disabling the changelog and regenerating the widget key MUST take effect for readers without waiting for that period wherever Plane controls the stored copy, and in no case later than 5 minutes.
- **FR-059**: Only responses that are identical for every anonymous reader may be stored or re-served by shared intermediaries. Any response that includes preview content, audience-targeted content or anything specific to one reader (unread counts, own reactions) MUST be marked private, MUST NOT be stored in any shared store, and MUST NOT be served to anyone else. A request carrying a sign-in or an identity token MUST NOT be answered from, or populate, the shared store unless the response is the anonymous one.
- **FR-060**: A feed in RSS 2.0 and Atom form MUST be available at `/{workspace_slug}/changelog/feed.xml` with the 50 most recently published releases and their full public notes; each entry's date is the time it was actually published. The feed MUST contain published releases only. (PRD FR-21, modified)
- **FR-061**: **Preview**: a person signed in to Plane as a Member or Admin of the workspace MUST see draft, in-review, approved and scheduled releases in place on the changelog page and release pages, each with a "Preview" ribbon, rendered as readers will see them. Guests, members of other workspaces and signed-out visitors MUST NOT. (PRD FR-22)
- **FR-062**: In the widget, preview MUST be shown only when the embedding site is on the workspace's **trusted preview sites** list, maintained by workspace admins; on every other site a signed-in member's Plane session MUST have no effect on what the widget returns. Requests from other sites MUST NOT be able to change anything in Plane using that session.
- **FR-063**: Previews MUST NOT appear in the feed, MUST NOT trigger email or webhooks, and MUST NOT accept reactions or feedback.
- **FR-064**: Readers MUST be able to subscribe with an email address on the changelog page using double opt-in; the confirmation link is single-use, cannot be guessed and expires after 48 hours. (PRD FR-23)
- **FR-065**: On publish, each confirmed subscriber MUST receive one email per release containing the public notes only, with a one-click unsubscribe link that cannot be guessed and works without signing in.
- **FR-066**: Subscription requests MUST be limited per address and per source, and the response MUST be the same whether or not the address is already subscribed. Subscriber addresses MUST be visible to workspace admins only and used only for changelog email.

#### In-app widget

- **FR-067**: Settings → Changelog → Widget MUST show an embed snippet containing the workspace and the changelog's **widget key** (`pcw_` followed by 32 hexadecimal characters), created when the changelog is first turned on. Workspace admins MUST be able to regenerate it; the old key stops working immediately. (PRD FR-24)
- **FR-068**: The widget key identifies the changelog and is public by nature (it is visible in the customer's page). It MUST NOT be accepted as proof of anything else: not as a reader's identity, not as a signing secret, and not for any action beyond what an anonymous reader may do.
- **FR-069**: The widget MUST show a "What's new" badge, an unread count and a panel of the latest 20 entries the reader is entitled to. Entry requests MUST carry the widget key, and the key MUST belong to the workspace named in the request. (PRD FR-25)
- **FR-070**: **Identify**: the customer's application MUST be able to identify its signed-in user to the widget with a token created by the customer's backend, carrying the user's id in the customer's product, email, name, list of audience keys and an expiry at most 24 hours after issue. The token MUST be signed with the changelog's **identity secret** — a separate secret shown only to workspace admins, never included in the embed snippet or sent to browsers, and regenerable independently of the widget key. (PRD FR-26, modified)
- **FR-071**: A token MUST be accepted only if its signature, signing method, expiry and lifetime are valid for the current identity secret; otherwise the reader is treated as anonymous. Unknown audience keys are ignored. The widget documentation MUST include short Node and Python examples that sign on the server.
- **FR-072**: Identified readers MUST see entries targeted to any audience in their token, have a per-reader unread count, be able to react with one emoji per entry, and be able to send feedback on an entry. (PRD FR-27)
- **FR-073**: Entitlement to targeted content MUST be decided by Plane for each request; content a reader is not entitled to MUST NOT be sent to their browser in any form. Deleting an audience MUST NOT make content targeted to it public: the content stays hidden until an editor retargets it.
- **FR-074**: Anonymous readers MUST be able to react but not send feedback. Reactions and feedback MUST be rate-limited per reader and per source, and feedback limited in length. (PRD FR-28)
- **FR-075**: Feedback MUST create an Intake item in the workspace's configured feedback project titled `Feedback on <release> — <entry>`, with the reader's name and email from the verified token as requester and the release linked. Reader-supplied text MUST be treated as untrusted content wherever it is shown in Plane. When no usable feedback project is configured, feedback is not offered.
- **FR-076**: The widget MUST NOT be able to read or alter the host page beyond its own badge and panel, and MUST NOT send the host page's data anywhere.

#### Audiences

- **FR-077**: Workspace admins MUST be able to create, rename and delete audiences, each with a key unique in the workspace and a display name. (PRD FR-29)
- **FR-078**: Owners and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content is public. When targeting is set at several levels, a reader sees an item only if they satisfy every level that is targeted. (PRD FR-30)
- **FR-079**: The release editor MUST show clearly, before submit and before publish, which content is public and which is targeted, and to whom.

#### Administration, access and audit

- **FR-080**: The actions below MUST be limited to the people shown, and enforced on every route by which the action can be requested (app, programmatic interface, Space, widget), not only in the interface:

  | Action | Who |
  |---|---|
  | View Releases in the app | Workspace Members and Admins (subject to FR-017) |
  | Create a release | Workspace Members and Admins |
  | Edit a release: name, version, items, sections, notes, audiences | Owner, editors, workspace admins |
  | Edit an item's Release note from the work item | Anyone who can edit the work item |
  | Invite/remove editors, transfer ownership | Owner (workspace admins may reassign ownership) |
  | Submit for review | Owner, editors |
  | Approve / send back / withdraw approval | Eligible approvers (FR-029, FR-031) |
  | Publish / schedule / unschedule | Owner, editors — once approved, or from draft under FR-032, or when approval is not required |
  | Archive | Owner, workspace admins |
  | View the publish log | Owner, editors, workspace admins |
  | Changelog settings, widget key, identity secret, audiences, approvers, trusted preview sites, internal image hosts, subscribers | Workspace admins |
  | Read the published changelog, feed, widget | Anyone |
  | Preview unpublished releases on Space | Signed-in workspace Members and Admins |

- **FR-081**: Settings → Changelog MUST let workspace admins manage: enable/disable, branding, section map, approvers, require approval, patch releases skip review, feedback project, audiences, widget snippet with key regeneration, identity secret with regeneration, trusted preview sites and, where available, internal image hosts.
- **FR-082**: A programmatic interface for build pipelines MUST allow creating releases and adding items using existing personal API tokens, with exactly the permissions of the token's user, including FR-008 and all release-level checks.
- **FR-083**: The **release activity feed** MUST record, with actor and time: creation, items added and removed (with identifiers), note edits, section and audience changes, editor and ownership changes, submit, approve, send back, approval withdrawn, schedule, unschedule, publish (including whether approval was skipped and why), name and version changes, post-publication edits, and archive. Entries cannot be edited or deleted by workspace users.
- **FR-084**: Changes to changelog settings — approvers, approval requirement, patch exception, key and secret regeneration, trusted preview sites, internal image hosts — MUST be recorded with actor and time, visible to workspace admins.
- **FR-085**: Releases MUST be controlled by a feature switch `releases`: on Cloud, enabled per workspace during beta and for everyone at general availability; on self-managed, on by default, with instance admins able to turn it off. When off, no Releases surface, public or internal, is available.
- **FR-086**: Instance operators MUST be able to configure the maximum image size (default 10 MB) and the scheduled-publish check interval (default 60 seconds).
- **FR-087**: The product MUST measure: workspaces with at least one published release, releases per active workspace per month, share of releases assembled by paste, share of items with a hand-written note at publish, time from draft to published, page views, feed fetches, widget opens, email open rate, reactions, feedback items created, and public-surface response times. Measurements MUST NOT include note content, reader emails or tokens.

### Key Entities *(include if feature involves data)*

- **Release**: A workspace-level announcement unit. Name, version (and parsed major/minor/patch where applicable), release address, status, owner, editors, target date, publish time, published time, approver and approval time, whether review was skipped, audiences, published snapshot, publish log.
- **Release editor**: A workspace Member or Admin granted edit rights on one release.
- **Release item**: The membership of one work item in one release, with its section, position, who added it, and audiences. One per (release, work item).
- **Release section**: A named, ordered group within a release with an optional intro and audiences.
- **Release note (work-item field)**: Rich text of at most 2,000 characters on a work item, shared by every release that contains the item.
- **Published snapshot**: The frozen, safe rendering of a release's sections and entries with their audience targeting; the only source for public surfaces.
- **Publish log**: Per-publish record of image copy outcomes (address, reason, status); no retrieved content.
- **Changelog settings** (one per workspace): enabled flag, title, logo, accent color, back link, widget key, identity secret, require approval, patch releases skip review, approvers, section map, feedback project, trusted preview sites, internal image hosts.
- **Audience**: A named group of the customer's own users, with a key and display name.
- **Subscriber**: An email address with confirmation state and unsubscribe state for one workspace's changelog.
- **Reaction**: One emoji from one reader (identified by the customer's user id, or an anonymous browser) on one entry of one release.
- **Release note image**: Plane's own copy of an image used in release notes, tied to a release and subject to its publication state.
- **Release activity entry**: An append-only record of an action on a release with actor and time.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 50 work items from five projects, including by pasting a list, in under five minutes.
- **SC-002**: 100% of items show a note or a draft the moment they are added; no title is retyped to produce a first draft.
- **SC-003**: For every published release, the activity feed answers who submitted, approved (or why approval was skipped) and published it.
- **SC-004**: In embargo testing, zero unpublished releases are observable from outside the workspace through any surface (page, release address, feed, widget, image addresses, email, stored copies) before their publish time.
- **SC-005**: 99% of scheduled releases are live on all surfaces within 60 seconds after their scheduled time, and none before it.
- **SC-006**: In audience testing, zero targeted entries are delivered to readers outside the targeted audiences, including readers who present tokens not signed with the identity secret and readers who load a surface right after an entitled reader or a previewing member.
- **SC-007**: For anonymous public content, the changelog page starts responding in under 200 ms and widget entries arrive in under 150 ms for 95% of requests measured at the network edge; at least 95% of anonymous widget entry requests are served without recomputation.
- **SC-008**: In image testing, zero requests reach non-public addresses other than enabled internal image hosts, and no retrieved content other than verified images is ever stored, displayed or logged.
- **SC-009**: Published pages, feeds, widget entries and emails contain zero references to third-party or internal image addresses.
- **SC-010**: At least 60% of items in published releases carry a hand-written Release note within three months of general availability.
- **SC-011**: Within six months of general availability, 25% of Business-plan workspaces with more than 10 members have published at least one release, and "how do I turn a module into release notes" support tickets fall by 50%.
- **SC-012**: A workspace can run its public changelog and in-app announcements with no other tool: each of the page, feed, email, widget, targeting and scheduling flows can be completed end to end by a design partner without help.

## Assumptions

### Decisions that depart from the PRD

The PRD's goals 4 (embargo) and 5 (readers see only what is meant for them) and the existing project-access model take precedence where individual PRD details conflict with them. Each item below should be confirmed with the PRD author; `/speckit-clarify` can revisit them.

1. **The feed lists published releases only** (FR-060). PRD FR-21 asks for scheduled releases in the feed with a future date, which would disclose embargoed releases to anyone and contradicts Goal 4. Feed readers still pick releases up as soon as they are published.
2. **Identity tokens are signed with a separate identity secret, not the widget key** (FR-068, FR-070). The widget key sits in the customer's page source, so anyone could mint a token claiming any audience, name or email, defeating Goal 5 and allowing forged feedback. Setup becomes two values instead of one.
3. **Shared caching applies only to anonymous public responses** (FR-059). PRD §7.2 stores all changelog reads, including the widget entry read, by address alone while the same reads vary by preview session and identity token; that would serve drafts and targeted entries to the public. Speed targets (SC-007) are therefore stated for anonymous content; personalised reads are expected to be fast but are not shared.
4. **Widget preview only on trusted preview sites** (FR-062). Honouring a member's Plane session on any embedding site would let an arbitrary website obtain a workspace's unpublished releases through a visiting member's browser.
5. **Pasted identifiers resolve only to items the person may view** (FR-008), not to every item in the workspace. Otherwise any Member could read titles, assignees and description excerpts of private-project items by pasting guessed identifiers, and publish them. The Brightwater need is still met: release owners and editors can edit notes for any item in the release regardless of project membership (FR-022), and items from private projects are added by any owner or editor who is a member of that project.
6. **Item details from projects a viewer cannot access are limited to release participants** (FR-017); other Members see rendered notes only.
7. **Image copying is restricted and verified** (FR-046–FR-049): non-public destinations are refused at every redirect, content must be a real image regardless of its declared type (this still accepts hosts that report a generic type), and the publish log shows a reason and status rather than the first 200 bytes of the response. The PRD's behaviour would let a user read content from internal services through the publish log or the public image address.
8. **Internal image hosts is self-managed only, gated by the instance admin** (FR-051). On Cloud, "private network" means Plane's own infrastructure. Both partners who need it (Ostara, Tidewell) are self-managed.
9. **An image that cannot be copied is left out, not published with its original address** (FR-049). Keeping the address would contradict the PRD's own no-hotlinking rule and expose internal hostnames to readers.
10. **Approval is kept for polishing but not for new or wider content** (FR-035, FR-037). PRD FR-16 keeps approval through any edit; adding items or widening audience after approval would make the approval meaningless for Tidewell's "approval before anything customer-facing goes out".
11. **Patch exception is a setting (default on) and cannot be used to re-label** (FR-032, FR-036), and **self-approval is blocked for submitters and recent owners** (FR-031). Otherwise the approval requirement could be bypassed by publishing as `x.y.1` and renaming, or by transferring ownership before approving.
12. **Items cannot be added to or removed from a published release** (FR-011); the PRD only states removal before publishing.

### Open questions from the PRD, resolved

- The section map stays workspace-wide (not per release type).
- Reaction counts are shown publicly on the changelog page for public entries, as PRD FR-20 states.
- Archiving does not recall emails already sent; links in them to the archived release return "not found".
- The widget follows the host page's light/dark preference; no separate theme setting at GA.
- The feed holds 50 releases; this is revisited after beta for teams shipping daily.

### Other assumptions

- Out of scope: custom changelog domains, translated notes, AI-written notes, syncing source-control releases or tags, deployment tracking, per-project changelogs.
- Workspace roles (Admin, Member, Guest), project membership, project visibility (open to workspace vs private), Intake, webhooks, personal API tokens, email delivery, file storage and Space public pages exist and are reused as they are.
- "May view a work item" means what Plane already allows that person in the app, including any narrower rules for project guests.
- One changelog per workspace, in one language.
- Anonymous reactions are de-duplicated per browser on a best-effort basis; counts are indicative, not audited.
- Image links that need sign-in (private Drive, Confluence or Figma files) cannot be copied; editors upload those images. Supported formats are common web image formats (PNG, JPEG, GIF, WebP).
- A release contains at most a few hundred images; a ceiling per release is set during planning.
- The `release.published` webhook goes to the workspace's own configured endpoints and carries release identity and public metadata; whether it includes targeted note content is decided in planning, defaulting to no.
- Subscriber emails are sent in batches; delivery within 15 minutes of publication is acceptable.
- Cloud beta 2027-03-08, general availability 2027-04-19, self-managed 1.15; no existing data needs converting.
