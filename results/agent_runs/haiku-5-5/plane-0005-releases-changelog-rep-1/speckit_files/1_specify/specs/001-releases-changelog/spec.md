# Feature Specification: Releases & Public Changelog

**Feature Directory**: `specs/001-releases-changelog`

**Created**: 2026-12-24

**Status**: Draft

**Source**: Product requirements document "Releases & Public Changelog" (PRD rev 6, 2026-12-03; Jira epic PRJ-2214)

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD)" — a workspace-level release object, release notes drafted from work items, review and scheduled publishing, a public changelog page and feed, an in-app "What's new" widget, email updates, and audience targeting.

## Overview

Product teams track work in the product but announce it elsewhere. This feature lets a workspace create **releases** (for example `Web 3.8.0` or `Mobile 2027.04`) that gather work items from any number of projects, draft **release notes** from those items, route the release through the review the workspace requires, and publish it to a customer-facing **changelog** (page, feed, in-app widget and email). Releases can be published immediately or on a precise schedule, and entries can be targeted to groups of the customer's own users.

## Glossary

- **Release**: a named, versioned collection of work items with a status, owner, editors, optional publish time and sections of notes.
- **Release note**: a short rich-text note attached to a work item, used as that item's entry in any release it belongs to.
- **Section**: a group of entries in a release (for example *New*, *Improved*, *Fixed*, *Other*).
- **Changelog**: the workspace's public list of published releases, served outside the product.
- **Audience**: a named group of the customer's own users (for example `enterprise`) used to restrict who can see a section, item or release in the widget.
- **Widget**: an embeddable "What's new" panel that the customer's application shows to its own users.
- **Published snapshot**: the frozen, customer-safe copy of a release's notes created at publish time.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release across projects (Priority: P1)

A release manager who is a member of only some of the projects that contribute to a release creates a release, adds work items to it by searching and by pasting a list of identifiers copied from a spreadsheet, and invites a colleague to help write notes. The release manager does not need membership in every contributing project.

**Why this priority**: Without a release object that collects work items, nothing else in the feature has value. Cross-project assembly by paste is the most-requested capability from design partners.

**Independent Test**: As a workspace Member, create a release, add items from a project the user belongs to using search, then paste 46 identifiers (including items from projects the user does not belong to and two unknown identifiers). Verify that 44 rows are added, the two unknown identifiers are listed for correction, and the release can be opened and edited.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release named `Web` with version `3.8.0` and a target date, **Then** the release is created in `draft` status, the creator is its owner, and it appears in the releases list.
2. **Given** a release, **When** the owner searches for work items, **Then** results include only work items in projects the owner is a member of.
3. **Given** a release, **When** the owner pastes up to 500 work-item identifiers (for example `WEB-1412`) or work-item links, **Then** every identifier that resolves within the workspace is added as an item, and every identifier that does not resolve is listed back for correction without blocking the others.
4. **Given** a paste containing more than 500 entries, **When** the owner submits it, **Then** nothing is added and the owner is told the limit is 500.
5. **Given** a release owner, **When** they invite a workspace Member or Admin as an editor, **Then** that person can edit the release's items, sections and notes; a user who is not invited and is not a workspace Admin cannot.
6. **Given** a work item that already belongs to release `3.8.0`, **When** it is added to release `3.7.4`, **Then** it belongs to both releases and each shows its own entry.
7. **Given** a release that is not yet published, **When** an item is removed from it, **Then** the item is no longer part of the release and the removal is recorded in the release activity feed.
8. **Given** a workspace Guest, **When** they open the workspace, **Then** Releases is not offered to them and release pages are not accessible.

---

### User Story 2 - Write and polish release notes (Priority: P1)

Every work item has a Release note. When a release is assembled, each entry shows the item's note, or, if none exists, a draft built from the item's title and the first paragraph of its description, clearly labelled as a draft. Engineers can write the note from the work item; release editors can write or correct any item's note from inside the release, even when they are not members of that item's project. Notes are grouped into sections by label and can include images.

**Why this priority**: The draft-on-add behaviour is the core time saving promised in Goal 2 and is what makes the release editor useful on day one.

**Independent Test**: Add an item with no Release note to a release; verify that its row shows a draft marked "Draft from work item" built from the title and first paragraph. Edit the note from the release editor as a user who is not a member of the item's project; verify the change is visible on the work item and in its activity.

**Acceptance Scenarios**:

1. **Given** an item with no Release note, **When** it is shown in a release, **Then** its row displays a draft from the title and first paragraph of the description, labelled *Draft from work item*, and the draft is not stored as the note until someone saves it.
2. **Given** a release editor who is not a member of the item's project, **When** they write or edit that item's note in the release editor, **Then** the note is saved on the work item, appears in the work item's activity, and the change is recorded in the release activity feed.
3. **Given** a work item, **When** a user who can edit the work item edits its Release note in the work-item detail or peek view, **Then** the note is saved and appears wherever the item appears in a release.
4. **Given** a Release note longer than 2,000 characters, **When** someone tries to save it, **Then** the save is refused with a message stating the limit.
5. **Given** items with labels `feature`, `improvement`, `bug` and no label, **When** the release is viewed with the default section map, **Then** the items appear under *New*, *Improved*, *Fixed* and *Other* respectively.
6. **Given** a workspace admin has changed the section map, **When** a release is viewed, **Then** grouping follows the new map.
7. **Given** a release editor, **When** they drag an item into another section or add or change a section intro, **Then** the new arrangement is saved for that release.
8. **Given** a release note with an image, **When** an editor uploads an image, pastes an image from the clipboard, or pastes an image link from GitHub, Figma export, Google Drive, Confluence or an internal wiki, **Then** the image is displayed in the editor.

---

### User Story 3 - Review, approve and publish on schedule (Priority: P1)

The owner or editors submit a release for review. Approvers approve the release or send it back with a comment. Once approved, the release can be published immediately or scheduled to the minute in a chosen time zone. Patch releases skip review so that urgent fixes can be published without waiting for an approver. Editing notes after approval does not require re-approval.

**Why this priority**: Review and embargoed publishing are the gating behaviour that the design partners in regulated and launch-sensitive settings require before anything customer-facing goes out.

**Independent Test**: With approval required, submit a minor release, have an approver approve it, schedule it for a time two minutes ahead in a named time zone, edit a note while it is scheduled, and confirm it is publicly visible only from the scheduled minute and that the approval remains in place.

**Acceptance Scenarios**:

1. **Given** approval is required and a release is in `draft`, **When** the owner submits it, **Then** its status becomes `in_review` and the approvers are able to see it.
2. **Given** a release in `in_review`, **When** an approver approves it, **Then** its status becomes `approved` and the approver and time are recorded.
3. **Given** a release in `in_review`, **When** an approver sends it back with a comment, **Then** its status returns to `draft`, the comment is recorded in the activity feed, and the owner can see it.
4. **Given** a release owned by approver Lena, **When** Lena tries to approve it, **Then** the approval is refused.
5. **Given** a release in `approved` status, **When** an editor edits notes, items or sections, **Then** the status remains `approved` and no new approval is required; the edit is recorded in the activity feed.
6. **Given** a patch release such as `3.8.1` in `draft`, **When** the owner or an editor publishes it with approval required, **Then** it is published without review.
7. **Given** a minor release `3.9.0` in `draft` with approval required, **When** someone tries to publish it directly, **Then** the action is refused and the release must be submitted and approved first.
8. **Given** an approved release, **When** the owner schedules publication for a date, time and time zone, **Then** the release status becomes `scheduled` and the scheduled time is shown.
9. **Given** a scheduled release, **When** its publish time passes, **Then** it is published within one minute of that time, and it is not visible to readers before that time.
10. **Given** a scheduled release, **When** someone unschedules it, **Then** its status returns to `approved` (or `draft` for a patch release).
11. **Given** the workspace setting *Require approval before publishing* is off, **When** the owner publishes a release from `draft`, **Then** it is published without review.
12. **Given** a release is published, **When** publishing completes, **Then** the release activity feed shows who published it and when, and the `release.published` webhook event is delivered.
13. **Given** a scheduled publish that is already in progress or has already completed, **When** the scheduler runs again, **Then** the release is not published twice and no duplicate notification or email is sent.

---

### User Story 4 - Public changelog page and feed (Priority: P2)

Anyone on the internet can read the workspace's changelog page, individual release pages and an RSS/Atom feed. The page and feed show only published, non-archived releases and never show content that is restricted to an audience. The feed also lists scheduled releases at their publish time so that feed readers pick them up the moment they go live. Members signed in to Plane can preview unpublished releases in place, marked as a preview.

**Why this priority**: This is the public surface that replaces Headway, Beamer or a Markdown file, and the basis for Goal 7; it depends on the release and publish capabilities of Stories 1–3.

**Independent Test**: Publish one release, schedule another, and keep one in `draft`. Anonymous readers see the published release only; the feed lists the scheduled release at its publish time; a signed-in workspace Member sees the draft with a "Preview" ribbon; archiving the published release makes its page return not found and removes it from the page and feed.

**Acceptance Scenarios**:

1. **Given** the workspace has turned the changelog on and set a title, logo, accent colour and optional back link, **When** an anonymous reader opens the changelog page, **Then** the branding is shown and published releases are listed newest first with their sections, images and reaction counts.
2. **Given** a published release, **When** a reader opens its release page using its version-based address, **Then** the page shows that release's sections and notes.
3. **Given** the changelog is turned off, **When** anyone opens the changelog page or feed, **Then** they see a not-found response.
4. **Given** a reader requests the feed, **When** it loads, **Then** it is a valid RSS 2.0 or Atom document with the last 50 releases, each item containing the full notes as HTML, and scheduled releases appear with their scheduled publish time as the publication date.
5. **Given** a release is in `draft`, `in_review`, `approved` or `scheduled` and a signed-in workspace Member or Admin who can open it in Plane views the changelog page, **When** the page loads, **Then** that release appears in place with a visible "Preview" ribbon, exactly as readers will see it.
6. **Given** the same unpublished release, **When** an anonymous reader or a signed-in user who is not a workspace member views the changelog, **Then** the release does not appear, and its page returns not found.
7. **Given** a published release, **When** its name or version is corrected, **Then** the page and feed show the correction without a new email being sent.
8. **Given** a published release, **When** it is archived, **Then** its page returns not found and it is removed from the page, feed and widget.
9. **Given** a published release whose notes were later changed in Plane's work items, **When** a reader views the changelog, **Then** the page shows the notes as they were at publish time until the release is edited and published again.

---

### User Story 5 - Email updates to subscribers (Priority: P2)

Readers subscribe with their email address on the changelog page. Subscription requires confirmation by a link that expires after 48 hours. When a release is published, each confirmed subscriber receives one email for that release, with audience-restricted content removed. Every email contains a one-click unsubscribe link.

**Why this priority**: Email is one of the four channels that replace the incumbent tools, but it depends on publishing and the public page.

**Independent Test**: Subscribe with an address, confirm within 48 hours, publish a release that contains one audience-restricted section and one public section, and verify the email contains only the public section and an unsubscribe link that works in one click.

**Acceptance Scenarios**:

1. **Given** an anonymous reader, **When** they submit an email on the changelog page, **Then** a confirmation email is sent and the address is not subscribed until confirmed.
2. **Given** a confirmation email, **When** the link is used within 48 hours, **Then** the address becomes a confirmed subscriber.
3. **Given** a confirmation link older than 48 hours, **When** it is used, **Then** the subscription is not confirmed and the reader is offered a new confirmation email.
4. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email for that release.
5. **Given** a release with audience-restricted sections or items, **When** the email is sent, **Then** no restricted content appears in it.
6. **Given** a subscriber clicks the unsubscribe link in an email, **When** the link is used, **Then** no further release emails are sent to that address, without requiring sign-in.
7. **Given** a release with many subscribers, **When** it is published, **Then** emails are sent in batches and every confirmed, non-unsubscribed subscriber receives the email once.

---

### User Story 6 - In-app "What's new" widget for identified readers (Priority: P2)

A customer adds a single script tag to its application. The widget shows a "What's new" badge with an unread count and a panel with the latest 20 entries. The customer's backend can identify each logged-in user to the widget with a signed token that carries the user's audiences, so that audience-targeted entries reach only the right users. Identified readers can react to entries with an emoji, once per entry.

**Why this priority**: The in-app widget replaces the third tool in the workflow, and audience targeting is what Corvid needs before it can adopt the widget.

**Independent Test**: Publish a release with a section targeted to audience `enterprise` and a public section. Load the widget as an anonymous reader and as a reader identified with audience `enterprise`, and as a reader identified with no audiences. Verify each sees the expected entries, and that a reaction is counted once per reader per entry.

**Acceptance Scenarios**:

1. **Given** the changelog is on, **When** the admin opens Settings → Changelog → Widget, **Then** the embed snippet with the workspace identifier and widget key is displayed.
2. **Given** the widget is embedded on a page, **When** it loads, **Then** it shows the "What's new" badge with the number of unread entries and a panel with the latest 20 entries.
3. **Given** a request to the widget with an invalid or missing widget key, **When** it is made, **Then** it is refused and no entries are returned.
4. **Given** a workspace admin regenerates the widget key, **When** a request uses the old key, **Then** it is refused immediately.
5. **Given** a reader identified with audiences `["enterprise"]`, **When** the widget loads, **Then** entries targeted to `enterprise` are included and entries targeted to other audiences are not.
6. **Given** an anonymous reader, **When** the widget loads, **Then** only untargeted entries are included.
7. **Given** an identification token that is expired, has a bad signature, or is older than 24 hours, **When** it is presented, **Then** the reader is treated as anonymous and is not given targeted content.
8. **Given** an identified reader, **When** they react to an entry, **Then** the reaction is recorded; reacting again with the same emoji does not add a second reaction, and an anonymous reader cannot react to an entry as a specific reader.
9. **Given** a widget reader who is a preview-eligible Plane member, **When** the widget loads with the Plane session present, **Then** unpublished releases they can open appear with a "Preview" ribbon.

---

### User Story 7 - Feedback from the widget (Priority: P3)

An identified reader can send feedback on a changelog entry. Feedback becomes a work item in a feedback project chosen by the workspace, so that the product team triages it like other feedback.

**Why this priority**: Useful for closing the loop with customers, but the changelog and widget deliver value without it.

**Independent Test**: As an identified reader, send feedback on an entry; verify an intake item is created in the configured feedback project with the expected title, the reader's name and email, and a link to the release. As an anonymous reader, verify the feedback option is not offered.

**Acceptance Scenarios**:

1. **Given** an identified reader and a configured feedback project, **When** they send feedback on an entry, **Then** an intake item is created in that project titled `Feedback on <release> — <entry>`, with the reader's name and email as requester and the release linked.
2. **Given** an anonymous reader, **When** they view an entry, **Then** the feedback action is not offered to them.
3. **Given** no feedback project is configured, **When** an identified reader tries to send feedback, **Then** the feedback is not created and the reader is told it is unavailable.

---

### User Story 8 - Audiences and workspace administration (Priority: P3)

Workspace admins define audiences and control the whole changelog from one settings area: turning it on, branding, the section map, approvers, the approval requirement, the feedback project, audiences, the widget, and the internal image hosts. Owners and editors can target a release, a section or an item to one or more audiences.

**Why this priority**: Administration is required for every other story, but audiences are only needed by the widget story and can start with a small set.

**Independent Test**: As a workspace admin, define audiences `enterprise` and `beta`, target one section to `enterprise`, and confirm that a Member who is not an admin cannot change the audience list or the widget key.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they define an audience with a key and display name, **Then** it can be used for targeting; keys are unique within the workspace.
2. **Given** a workspace Member who is not an admin, **When** they try to change changelog settings, widget key, audiences, approvers or internal image hosts, **Then** the change is refused.
3. **Given** an owner or editor, **When** they target a section, release or item to audiences, **Then** the targeting applies to what readers see in the widget; untargeted content remains public.
4. **Given** a workspace admin adds a Member as an approver, **When** that Member opens a release in review, **Then** they can approve or send it back.
5. **Given** a workspace admin, **When** they change the section map, **Then** existing releases are grouped according to the new map the next time they are viewed.

---

### User Story 9 - Images from internal and third-party hosts (Priority: P2)

When a release is published, the images in its notes are copied into the product so that readers' browsers never call out to third-party or internal addresses. Images from the workspace's internal image hosts (for example an intranet wiki) are copied as well. If a copy fails, the note still publishes and the editor can see why.

**Why this priority**: Without it, notes from Ostara and Tidewell would ship with broken images, and the public page would leak internal URLs. It is required before publishing is safe for the partner workspaces, so it is P2 rather than P3.

**Independent Test**: Include in a release one image from a public third-party link that redirects, one image from a private address listed as an internal image host, and one image from a host that is not reachable. Publish, then verify the first two render on the public page from the product's own address, the third keeps its original address, and the publish log shows the URL, status code and beginning of the response for the failed one.

**Acceptance Scenarios**:

1. **Given** a note with an image from a public host that redirects, **When** the release is published, **Then** the image is copied and the public page serves it from the product, not the original host.
2. **Given** an image served with a generic content type such as `application/octet-stream`, **When** it is copied, **Then** it is accepted and displayed with the content type the source reported.
3. **Given** an image larger than 10 MB, **When** it is copied, **Then** the copy is refused and the original address is kept.
4. **Given** an image from an internal host that is listed in the workspace's internal image hosts, **When** the release is published, **Then** it is copied and shown on the public page.
5. **Given** an image from an internal host that is not listed, **When** the release is published, **Then** the image is not fetched, keeps its original address, and the publish log records the failure.
6. **Given** a failed image copy, **When** the editor opens the release's publish log, **Then** it shows the image address, the response status and the first 200 bytes of the response.
7. **Given** an image that is already stored in the product, **When** the release is published, **Then** it is not copied again.

---

### Edge Cases

- A pasted identifier matches a work item in a project the user is not a member of: it is added (paste is allowed across projects the user can see in the workspace) only if the user can view that item; otherwise it is reported as unresolved and not revealed.
- A work item is deleted or moved to an archived or inaccessible project while it is in a release: it is removed from the release's public output at next publish and the editor is told it is no longer available.
- A release has no items at publish: publishing is refused with a message asking for at least one item.
- A release has items but none has a note or draft text: publishing is refused until at least one entry has text.
- Two editors change the same note at the same time: the later save is refused with a conflict message showing the other change, rather than silently overwriting.
- A scheduled release's publish time is changed to a time in the past: it publishes at the next scheduler run.
- Two releases are given the same version: the second is allowed but flagged as a duplicate version; the changelog URL uses a unique slug.
- A version that is not `MAJOR.MINOR.PATCH` (for example `2027.04`) is accepted: it appears on the changelog, is sorted after parsed versions by target date, and is not treated as a patch release.
- A release version longer than 40 characters is refused.
- A version such as `v3.8.1` is treated as `3.8.1` for sorting and patch detection.
- An archived release's URL is requested: it returns not found, and archiving does not delete subscribers' emails already sent.
- An unsubscribe link is used after the subscriber has already unsubscribed: it still succeeds without error.
- A reader sends reactions quickly from several tabs: the reaction count is not inflated beyond one per reader per entry.
- The widget is embedded on a page with a very large number of entries: only the latest 20 are returned.
- Feed readers request the feed while a release is being published: the feed shows the release either fully before or fully after the change, never partially.
- An identification token has audiences that do not exist in the workspace: they match nothing and are ignored.
- A Guest user opens a release link directly: access is refused.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: The system MUST let a workspace Member or Admin create a release with a name, a version (free text, at most 40 characters), a target date, a status, an owner, editors, an optional publish time, and a list of items.
- **FR-002**: The system MUST support release statuses `draft`, `in_review`, `approved`, `scheduled`, `published` and `archived`, and MUST allow only the transitions described in FR-019 to FR-024.
- **FR-003**: When a release version matches `MAJOR.MINOR.PATCH` with an optional leading `v`, the system MUST parse it into its numeric parts and use them for the version badge, sorting and patch detection.
- **FR-004**: The creator of a release MUST become its owner. The owner MUST be able to invite any workspace Member or Admin as an editor, remove editors, and transfer ownership to another workspace Member or Admin.
- **FR-005**: Items MUST be addable through a search picker that lists only work items in projects the user is a member of.
- **FR-006**: Items MUST be addable by pasting up to 500 work-item identifiers (for example `WEB-1412`) or work-item links at once. Identifiers MUST be resolved within the workspace by project identifier and sequence number; links MUST be resolved by the work item they point to. Identifiers that cannot be resolved, or that point to items the user cannot view, MUST be listed for correction without blocking the valid ones.
- **FR-007**: An item MUST be able to belong to any number of releases. Items MUST be removable from a release at any time before it is published.
- **FR-008**: The releases list MUST support filtering by status, project, owner and target date, and MUST be sorted by parsed version, then by target date.
- **FR-009**: The name and version of a release MUST be editable at any time, including after publishing. Changes to a published release MUST update its public pages and feed without sending new emails.
- **FR-010**: Archiving a published release MUST remove it from the changelog page, feed and widget, and its release page MUST return not found.
- **FR-011**: Releases MUST NOT be visible to Guests.

**Release notes**

- **FR-012**: Every work item MUST have a *Release note* field of rich text, at most 2,000 characters, shown in the work item's detail and peek views below its description. Anyone who can edit a work item MUST be able to edit its Release note.
- **FR-013**: In a release, each item row MUST show its identifier, title, state, assignees, labels and Release note. When the Release note is empty, the row MUST show a draft built from the title and the first paragraph of the description, labelled *Draft from work item*, and the draft MUST NOT be saved as the note unless someone saves it.
- **FR-014**: Release owners and editors MUST be able to write or edit the Release note of any item in their release from the release editor, whether or not they are members of the item's project. Such changes MUST be saved to the work item and appear in its activity.
- **FR-015**: Notes MUST be grouped into sections by label according to the workspace's section map. The default map is `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*; items with no mapped label MUST go to *Other*.
- **FR-016**: Owners and editors MUST be able to move items between sections, reorder them, and add a free-text intro to each section.
- **FR-017**: Release notes MUST support images added by upload, by pasting an image, or by pasting an image link. Image links from GitHub, Figma exports, Google Drive, Confluence and internal wikis MUST be accepted.

**Review and publishing**

- **FR-018**: The workspace MUST have a setting *Require approval before publishing*, on by default. When it is on, approvers are the workspace Admins plus Members listed as approvers in changelog settings.
- **FR-019**: When approval is required, owners and editors MUST be able to submit a release from `draft` to `in_review`. Approvers MUST be able to approve it (`approved`) or send it back to `draft` with a comment. An approver MUST NOT approve a release they own.
- **FR-020**: A patch release (a release whose version parses with a non-zero patch number, for example `3.8.1`) MUST be publishable or schedulable by its owner or an editor directly from `draft`, without review, even when approval is required.
- **FR-021**: Editing notes, items, sections or audiences of an `approved` or `scheduled` release MUST NOT reset its approval. Every edit MUST be recorded in the release activity feed.
- **FR-022**: Owners and editors MUST be able to publish a release now, or schedule it for a date, time and time zone. Publishing MUST be permitted only from `approved` (or from `draft` for patch releases, or from `draft` when the approval requirement is off).
- **FR-023**: Scheduled releases MUST be published within one minute of their scheduled publish time. A release MUST NOT be visible to any reader before its publish time.
- **FR-024**: Unscheduling a release MUST return it to `approved`, or to `draft` for a patch release.
- **FR-025**: Publishing MUST create a published snapshot of the release (see FR-033), make the release visible on the changelog page, feed and widget, send subscriber emails (FR-037), and deliver the workspace webhook event `release.published`.
- **FR-026**: Publishing MUST be idempotent: the same release MUST NOT be published twice for the same snapshot version, and concurrent scheduled runs MUST NOT produce duplicate emails or webhook events.
- **FR-027**: Publishing MUST be refused when the release has no items or no entry with text, with a message explaining what is missing.

**Activity and logging**

- **FR-028**: Each release MUST have an activity feed recording, with actor and time: creation; item added or removed (with identifier); note edits; submission; approval or send-back (with comment); scheduling and unscheduling; publishing; name or version changes; archiving; editor and owner changes.
- **FR-029**: Each release MUST have a publish log recording, for every image copy attempt that failed, the image address, the response status and the first 200 bytes of the response.

**Public changelog**

- **FR-030**: Workspace admins MUST be able to turn the changelog on or off and set its title, logo, accent colour and an optional *Back to product* link. The changelog MUST be served at `/{workspace_slug}/changelog` and each release at `/{workspace_slug}/changelog/{version-slug}`.
- **FR-031**: The changelog page MUST list only published, non-archived releases, newest first, with their sections, images and reaction counts. Audience-targeted sections and items MUST NOT be shown on the page.
- **FR-032**: The changelog MUST provide an RSS 2.0 or Atom feed at `/{workspace_slug}/changelog/feed.xml` with the last 50 releases and full HTML notes per item. Scheduled releases MUST appear in the feed with their scheduled publish time as the publication date.
- **FR-033**: Publishing MUST store a sanitized, customer-safe snapshot of each release's entries with their audience tags. The changelog page, feed, widget and emails MUST read only the snapshot and MUST NOT reflect later edits to work items until the release is published again.
- **FR-034**: A signed-in workspace Member or Admin MUST see, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, marked with a "Preview" ribbon. Anonymous readers and users who are not workspace members MUST NOT see them.
- **FR-035**: Changelog and feed responses MUST be cacheable by the CDN in front of the public site for at least five minutes, and MUST be refreshed after a publish, unpublish, archive or edit of a published release.

**Email**

- **FR-036**: Readers MUST be able to subscribe with an email address on the changelog page. Subscription MUST require confirmation through a link valid for 48 hours.
- **FR-037**: On publish, each confirmed, non-unsubscribed subscriber MUST receive one email per release containing the release's public notes only (no audience-targeted content). Sends MUST be batched.
- **FR-038**: Every release email MUST include a one-click unsubscribe link that works without sign-in.

**Widget**

- **FR-039**: Settings → Changelog → Widget MUST show an embed snippet containing the public site's widget script location, the workspace identifier and the changelog's widget key (a `pcw_` prefix followed by 32 hexadecimal characters).
- **FR-040**: Workspace admins MUST be able to regenerate the widget key. The old key MUST stop working immediately.
- **FR-041**: The widget MUST show a "What's new" badge with an unread count and a panel with the latest 20 entries visible to the reader.
- **FR-042**: The widget MUST accept an identity token minted by the customer's backend, signed with the widget key, carrying the user's identifier, email, name, audience keys and an expiry of at most 24 hours. Tokens that are expired, unsigned, incorrectly signed or malformed MUST be treated as anonymous.
- **FR-043**: Identified readers MUST see entries targeted to any audience in their token, plus all untargeted entries. Anonymous readers MUST see only untargeted entries.
- **FR-044**: Identified readers MUST have a per-reader unread count and MUST be able to react to an entry with an emoji, one reaction per reader per entry, and to send feedback on an entry. Anonymous readers MUST NOT be able to send feedback.
- **FR-045**: Feedback MUST create an intake item in the workspace's configured feedback project, titled `Feedback on <release> — <entry>`, with the reader's name and email as requester and the release linked. If no feedback project is configured, feedback MUST NOT be created and the reader MUST be told it is unavailable.

**Audiences and administration**

- **FR-046**: Workspace admins MUST be able to define audiences, each with a unique key and a display name.
- **FR-047**: Owners and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content MUST be public.
- **FR-048**: Workspace admins MUST be able to manage in one place: changelog on/off, branding, section map, approvers, the *Require approval* setting, the feedback project, audiences, the widget and its key, and the internal image hosts. Other workspace members MUST NOT be able to change these settings.
- **FR-049**: Workspace admins MUST be able to list internal image hosts as host names or address ranges, used by FR-051.
- **FR-050**: The releases capability MUST be behind a feature flag named `releases`. Instance administrators MUST be able to turn Releases off for their instance.

**Images**

- **FR-051**: When a release is published, every image in its snapshot that is not already stored by the product MUST be copied into the product and served from there, and its address in the snapshot MUST be rewritten to the product's copy. Images from the workspace's internal image hosts MUST be copied in the same way.
- **FR-052**: Image copying MUST follow up to five redirects, MUST accept any response content type and store the image with the type reported by the source, MUST refuse images larger than 10 MB (configurable per instance), and MUST time out after 30 seconds.
- **FR-053**: If an image copy fails, the image MUST keep its original address, the note MUST still publish, and the failure MUST be recorded in the publish log (FR-029).

**Public API**

- **FR-054**: Release creation and item addition MUST also be available through the public API for automated pipelines, authenticated with the existing workspace API key and subject to the same permission rules for the key's user.

**Performance and scale**

- **FR-055**: The changelog page and widget entries MUST meet the performance targets in SC-006 and SC-007 when served through the CDN.
- **FR-056**: The scheduled publish job interval MUST be configurable per instance, with a default of 60 seconds.

### Key Entities

- **Release**: a named and versioned set of work items with a status, owner, editors, target date, publish time, published time, approver and approval time, and sections. Carries its parsed version and its published snapshot.
- **Release editor**: a user invited to edit a specific release. Each user appears at most once per release.
- **Release item**: a link between a release and a work item, with the item's section, position, who added it, and any audience tags. A work item appears at most once per release.
- **Release section**: a named group of items within a release, with an optional intro and audience tags.
- **Changelog settings**: one per workspace; holds whether the changelog is on, branding, the section map, approvers, the approval requirement, the feedback project, internal image hosts and the widget key.
- **Audience**: a named group of the customer's users, identified by a unique key within the workspace.
- **Subscriber**: an email address that has asked for release emails, with confirmation and unsubscribe status.
- **Reaction**: one emoji from one identified reader on one entry of one release.
- **Work item release note**: the rich-text note attached to a work item (up to 2,000 characters), with a plain-text form for search.
- **Activity entry, publish log entry**: records of the release actions in FR-028 and failed image copies in FR-029.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can create a release and add 46 work items from a pasted list, across at least five projects, in under five minutes, including correcting unresolved identifiers.
- **SC-002**: 100% of work items added to a release show a note or a labelled draft immediately, with no extra action required from the user.
- **SC-003**: In a test of 100 scheduled releases, every release becomes visible to readers within 60 seconds of its scheduled time, and none becomes visible earlier.
- **SC-004**: In a test of 100 scheduled or manual publishes, no release produces duplicate subscriber emails or duplicate webhook events.
- **SC-005**: Editing notes of an approved or scheduled release never changes its approval status in any tested case.
- **SC-006**: At the CDN edge, the changelog page responds in under 200 ms at the 95th percentile.
- **SC-007**: At the CDN edge, widget entries respond in under 150 ms at the 95th percentile, and at least 95% of widget entry requests are served from cache.
- **SC-008**: In tests with audience-targeted content, 0 restricted entries are visible to readers outside the target audiences on the page, in the feed, in emails, or in the widget.
- **SC-009**: 100% of images from public third-party links and configured internal image hosts render on the public changelog after publishing, and every failed copy shows its details in the publish log.
- **SC-010**: A team can replace its public changelog and in-app announcement tool for its customers without using any other tool, as measured by at least five design-partner workspaces publishing at least one release each through the product.
- **SC-011**: Every publish, approval, submission and note edit appears in the release activity feed with the actor and time in 100% of tested cases.

## Assumptions

- **Scope and rollout**: This specification covers the feature as described in the PRD for the Cloud beta and general availability and the self-managed 1.15 release. Custom domains, translated notes, AI-written notes, GitHub/GitLab release sync, deployment tracking and per-project changelogs are out of scope.
- **Open question 1 (section map scope)**: The section map is workspace-wide for this release, as the PRD leans; per-release-type maps are deferred.
- **Open question 2 (public reaction counts)**: The changelog page shows reaction counts publicly, as PRD FR-20 states, since the PRD is approved for build. If design partners later require hiding them, this is a display-only change.
- **Open question 3 (archive and sent emails)**: Archiving a release does not retract emails already sent, and archive links in old emails show not found. This matches the PRD's stated expectation.
- **Open question 4 (widget theme)**: The widget follows the host page's light or dark colour-scheme preference for GA; a standalone dark theme is deferred.
- **Open question 5 (feed size)**: The feed lists the last 50 releases, as the PRD specifies. Teams that ship more often than that (for example, about 20 patch releases a month) accept the cap for GA; a larger feed is deferred and can be revisited from real usage.
- **Image limits**: The per-image limit is 10 MB and the timeout is 30 seconds, as stated in the PRD, both configurable per instance.
- **Identity for widget**: Customers mint identity tokens on their own backend; Plane does not manage customer user accounts. One widget key per changelog keeps setup simple, and regeneration is the way to rotate it.
- **Preview**: Preview is available only to workspace Members and Admins who are already signed in to Plane; no new sign-in mechanism is introduced.
- **Email**: Existing transactional email delivery is reused. Double opt-in confirmation and unsubscribe links are the only new email templates.
- **Permissions**: Workspace roles are Admin, Member and Guest as defined in the PRD; Guests have no access to releases. Project permissions apply to the work items shown in search and paste results.
- **Work item release notes**: Notes are plain-text searchable; they are not translated and are one language per changelog.
- **Migration**: New data is added without backfilling existing work items; existing items have no release note until someone writes one or a draft is shown.
- **Dependencies**: The feature depends on the existing workspace roles, project membership, file storage, public Space pages with session awareness, the CDN in front of Space, the intake feature for feedback, the workspace webhook system, the existing email system and the scheduler used for background jobs.
- **Feature flag**: Releases ships behind the `releases` flag; self-managed 1.15 enables it by default.
- **Performance measurement**: Edge timing targets are measured against the production CDN, not local development servers.
