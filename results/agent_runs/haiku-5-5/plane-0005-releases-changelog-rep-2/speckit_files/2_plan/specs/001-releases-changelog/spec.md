# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-changelog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Releases & Public Changelog (PRD rev 6, approved for build; cloud beta 2027-03-08, GA 2027-04-19, self-managed 1.15)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release quickly (Priority: P1)

A release manager who is a member of only some of the projects that contribute to a release creates a release (name, version, target date), becomes its owner, and gathers work items from any projects in the workspace. Items are added either one at a time through a search picker or by pasting a list of up to 500 work-item identifiers (for example `WEB-1412`) or work-item links copied from a spreadsheet. Identifiers that cannot be resolved are listed so they can be corrected. The owner then invites a product marketer as an editor.

**Why this priority**: This is the core object of the feature. Without assembling releases from work items across projects, no other part of the feature has value. It directly addresses the #2 feedback-board request and the "modules bent into releases" problem.

**Independent Test**: A workspace member who belongs to two of five projects creates a release, pastes a list of 46 identifiers spanning all five projects plus two unknown identifiers, and checks that 46 items appear with the two unknown identifiers listed for correction. The whole task takes under five minutes.

**Acceptance Scenarios**:

1. **Given** a workspace member with no membership in project "API", **When** they create a release and paste identifiers including `API-388`, **Then** the item appears in the release and each item row shows its identifier, title, state, assignees, labels and release note.
2. **Given** a paste containing 46 valid identifiers and 2 identifiers that do not exist in the workspace, **When** the paste is applied, **Then** 46 items are added and the 2 unknown identifiers are listed with an explanation and can be corrected and re-pasted.
3. **Given** a paste of 501 identifiers, **When** the user submits it, **Then** the system refuses the paste and tells the user the limit is 500 without adding any items.
4. **Given** a work item already in release "Web 3.8.0", **When** the owner adds it to release "Web 3.7.4", **Then** it belongs to both releases and each release keeps its own section placement.
5. **Given** a release owner, **When** they invite a workspace member as an editor, **Then** the invitee can add or remove items, write notes, and reorder sections, but cannot change ownership.

---

### User Story 2 - Draft and polish release notes in one place (Priority: P1)

As soon as items are added, the release already has a readable draft of its notes. Each item without a hand-written release note shows a draft built from its title and the first paragraph of its description, clearly marked "Draft from work item". Engineers write release notes on the work item itself. Release owners and editors can write or correct the note of any item in the release directly in the release editor, even when they are not members of that item's project; the change is stored on the work item and appears in its activity. Notes are grouped into sections by label (feature → New, improvement → Improved, bug → Fixed, unmapped → Other), items can be dragged between sections, and each section can have a free-text intro. Notes accept images that are uploaded, pasted, or linked from GitHub, Figma exports, Google Drive, Confluence and internal wikis.

**Why this priority**: Writing notes is the work customers and partners asked for; a draft that exists immediately is what makes the feature save time compared with copying titles by hand.

**Independent Test**: Add ten items with no release notes and confirm that all ten show drafts marked as such. Edit one note in the release editor as a non-member of that item's project and confirm the work item shows the new note and an activity entry. Add one uploaded image, one pasted image and one image link from each of the listed hosts and confirm all render.

**Acceptance Scenarios**:

1. **Given** a work item with no release note and a description whose first paragraph is "Adds SSO login.", **When** it is added to a release, **Then** its row shows "Adds SSO login." marked "Draft from work item".
2. **Given** an item labelled `bug`, **When** the release is viewed, **Then** the item appears under the section "Fixed"; an item with no mapped label appears under "Other".
3. **Given** an editor who is not a member of project "BILL", **When** they edit the release note of a BILL item in the release editor, **Then** the note is saved on the work item and an activity entry records the change.
4. **Given** a release note longer than 2,000 characters, **When** the user saves it, **Then** the system rejects it and keeps the user's text.
5. **Given** a note containing an image link from a Figma export, a Google Drive share link, a GitHub user-content link, a Confluence page image and an internal wiki image on an allowed internal host, **When** the release is previewed, **Then** all five images display.
6. **Given** a note containing an image link the system cannot fetch, **When** the release is previewed, **Then** the image is shown as unavailable and the editor sees an explanation.

---

### User Story 3 - Review, approve and publish on schedule (Priority: P1)

Owners and editors submit a major or minor release for review. An approver (a workspace admin, or a member listed as an approver) reviews the rendered notes and approves the release or sends it back with a comment. Approval covers the release as a whole: editors can keep polishing notes while the release is approved or scheduled without triggering a new review. The owner or an editor can publish now or schedule publishing for a date, time and time zone at minute precision. A scheduled release goes live at its publish time and not earlier; subscribers receive the email at that time. Every action (create, item add and remove, note edits, submit, approve or send back, schedule, unschedule, publish, name or version change, archive) appears in the release activity feed with actor and time.

**Why this priority**: Embargoed launches are the reason Tidewell Health would adopt the feature. A publish path that is reviewed, scheduled and auditable is a must-have for every workspace that requires approval.

**Independent Test**: Submit a minor release from a member account, approve it from an approver account, schedule it for 09:00 in Europe/Oslo the next morning, and confirm that nothing about it is visible to an anonymous visitor before 09:00 and that it is visible at 09:00 within one minute.

**Acceptance Scenarios**:

1. **Given** a draft minor release and the workspace requires approval, **When** the owner submits it, **Then** its status becomes "in review" and the owner cannot publish it until it is approved.
2. **Given** a release in review, **When** an approver who is not its owner approves it, **Then** its status becomes "approved" and the activity feed shows the approver and time.
3. **Given** a release in review that an approver owns, **When** that approver tries to approve it, **Then** the approval is refused.
4. **Given** an approver sends a release back with a comment, **When** the owner views it, **Then** the status is "draft" and the comment is visible on the release activity feed.
5. **Given** an approved release, **When** an editor changes a note, **Then** the release stays approved and no new review is required.
6. **Given** an approved release scheduled for 09:00 Europe/Oslo, **When** the time is 08:59:59, **Then** no public page, feed entry, widget entry, or email shows the release.
7. **Given** the same release at 09:00 Europe/Oslo, **When** the publish time passes, **Then** the release appears on the changelog page, the feed and the widget within one minute and subscribers are emailed once.
8. **Given** a scheduled release, **When** the owner unschedules it, **Then** it returns to "approved" (or "draft" for a patch release) and is not published.
9. **Given** the workspace turned "Require approval before publishing" off, **When** the owner publishes a minor release from "draft", **Then** it is published without review.

---

### User Story 4 - Hotfix a patch release without waiting for approval (Priority: P2)

An on-call member creates a patch release (for example `Web 3.8.1`), adds two fixed items, writes short notes and publishes it immediately. A patch release is identified by a non-zero patch number in its version and skips review, even when the workspace requires approval.

**Why this priority**: Brightwater's hotfix flow depends on it, but it only matters once releases and publishing exist (User Stories 1–3).

**Independent Test**: With approval required, create release `Web 3.8.1` as a member, add two items, write two notes and publish. The release is published without any approver action and is recorded in the activity feed as published by that member.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** a member publishes release `3.8.1` directly from draft, **Then** it is published without review.
2. **Given** a release with version `v3.8.0` (non-zero minor, zero patch), **When** the owner publishes it from draft with approval required, **Then** the review step applies.
3. **Given** a version that does not match the `MAJOR.MINOR.PATCH` pattern (for example `2027.04`), **When** the release is created, **Then** it is accepted, sorted after parsed versions by target date, and does not count as a patch release.

---

### User Story 5 - Public changelog page and feed (Priority: P1)

Anyone on the internet can open the workspace's changelog page on Space (`/{workspace_slug}/changelog`), read published releases newest first with their sections, images and reaction counts, open an individual release page, and subscribe to an RSS or Atom feed of the last 50 published releases with full notes. The page is branded with the title, logo, accent colour and optional "Back to product" link that a workspace admin sets. Archiving a published release removes it from the page, feed and widget, and its URL returns not found. Editing a published release's name or version updates the public pages in place without sending a new email.

**Why this priority**: This is the customer-facing replacement for Headway/Beamer. It is the public half of the feature and the basis for Goal 7.

**Independent Test**: Publish two releases and keep one in draft. As an anonymous visitor, open the changelog page, the release pages and the feed. Confirm both published releases appear newest first, the draft appears nowhere, and archiving one removes it from all three with a not-found response on its URL.

**Acceptance Scenarios**:

1. **Given** two published releases and one draft, **When** an anonymous visitor opens the changelog page, **Then** the two published releases appear newest first and the draft does not appear.
2. **Given** a published release, **When** the owner corrects its version from `3.8.0` to `3.8.0-rc` (within the 40-character limit), **Then** the public page shows the new name without any subscriber email being sent.
3. **Given** a published release is archived, **When** a visitor opens its release page or the feed, **Then** the release page returns not found and the feed no longer lists it.
4. **Given** more than 50 published releases, **When** the feed is requested, **Then** it contains the 50 most recent, each with full HTML notes.
5. **Given** a visitor requests a changelog page for a workspace that has not turned the changelog on, **When** the request is made, **Then** the visitor sees a not-found response.
6. **Given** a release whose notes include an image that was copied at publish time, **When** a visitor views it, **Then** the image loads from the changelog's own storage and no reader's browser contacts the original host.

---

### User Story 6 - Subscribe to email updates (Priority: P2)

A reader enters an email address on the changelog page. A confirmation email with a link valid for 48 hours is sent; only confirmed subscribers receive release emails. On publish, each confirmed subscriber receives one email per release containing the notes without audience-targeted content. Every email has a one-click unsubscribe link that takes effect immediately.

**Why this priority**: Email is part of the Goal 7 replacement, but readers can use the page and feed without it.

**Independent Test**: Subscribe with a test address, confirm within 48 hours, publish a release and verify one email arrives with no targeted content, then unsubscribe through the link and publish again to verify no email is sent.

**Acceptance Scenarios**:

1. **Given** a new email subscription, **When** the reader does not confirm within 48 hours, **Then** the address receives no release emails and the confirmation link no longer works.
2. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email for that release.
3. **Given** a release published with a section targeted to audience `enterprise`, **When** emails are sent, **Then** the email excludes that section and its items.
4. **Given** an unsubscribed reader, **When** a release is published, **Then** no email is sent to them.
5. **Given** a publish of 1,200 subscribers, **When** emails are queued, **Then** each subscriber receives one email and no subscriber receives a duplicate, even if publishing is retried.

---

### User Story 7 - Preview unpublished releases on the real page (Priority: P2)

A signed-in workspace member opens the public changelog and sees, in place and marked with a "Preview" ribbon, the draft, in-review, approved and scheduled releases they are allowed to open in Plane. Anonymous visitors never see these releases, and neither the page nor any shared cache serves preview content to anyone else.

**Why this priority**: Preview lets a team check the page before submitting, but the feature works without it.

**Independent Test**: As an anonymous visitor, load the changelog page and feed; as a workspace member, load the same page. The member sees the draft with a Preview ribbon; the anonymous visitor does not. Then request the same page anonymously again through the shared cache and confirm the draft is still absent.

**Acceptance Scenarios**:

1. **Given** a draft release and a signed-in workspace member who can open it, **When** they view the changelog page, **Then** the draft appears with a "Preview" ribbon.
2. **Given** the same draft, **When** an anonymous visitor views the page or feed, **Then** the draft does not appear.
3. **Given** a member's preview page has been requested, **When** an anonymous visitor requests the same address moments later, **Then** the visitor does not receive any preview content.
4. **Given** a guest workspace user, **When** they view the changelog page, **Then** they see only published releases.

---

### User Story 8 - In-app "What's new" widget with audiences (Priority: P2)

A developer pastes one snippet from Settings → Changelog → Widget into their app. The widget shows a "What's new" badge with an unread count and a panel of the latest 20 entries, and loads quickly on every page. The customer's backend can identify each logged-in user with a signed identity token; identified users see entries targeted to any audience listed in their token, a per-reader unread count, can react with one emoji per entry, and can send feedback. Feedback becomes an intake item in the workspace's configured feedback project, titled `Feedback on <release> — <entry>`, that records the reader's name and email and links to the release. Anonymous readers see only untargeted entries, can react but cannot send feedback.

**Why this priority**: The widget is Corvid's primary requirement and is a Goal 7 replacement, but it depends on releases, publishing and audiences.

**Independent Test**: Embed the widget in a test page with one public release and one release section targeted to `enterprise`. An anonymous visitor sees only the public entries. A visitor identified with a token listing `enterprise` sees the section too. Send feedback as the identified visitor and confirm an intake item is created in the feedback project.

**Acceptance Scenarios**:

1. **Given** the embed snippet with the current widget key, **When** the page loads, **Then** the badge shows the number of entries the reader has not yet seen and the panel lists the latest 20 published entries.
2. **Given** a section targeted to `enterprise`, **When** an anonymous reader opens the widget, **Then** that section is not shown.
3. **Given** a reader identified with an identity token whose audiences include `enterprise`, **When** they open the widget, **Then** the section is shown.
4. **Given** an identity token that has expired or whose signature does not verify, **When** the widget loads, **Then** the reader is treated as anonymous and sees only public entries.
5. **Given** an identified reader, **When** they react to an entry with an emoji twice, **Then** the reaction counts once and they may change it to a different emoji.
6. **Given** an identified reader who sends feedback on an entry, **When** the feedback is submitted, **Then** an intake item titled `Feedback on <release> — <entry>` appears in the feedback project with the reader's name and email as requester and the release linked.
7. **Given** a workspace with no feedback project configured, **When** a reader opens an entry, **Then** the feedback action is hidden.
8. **Given** a workspace admin regenerates the widget key, **When** the old key is used, **Then** the widget shows no entries and the new key works immediately.
9. **Given** the widget is installed on a page, **When** the page loads, **Then** the widget entries are returned within 150 ms at the 95th percentile at the edge (see Success Criteria).

---

### User Story 9 - Audiences and targeting (Priority: P2)

Workspace admins define audiences (a key and a display name, for example `enterprise`, `beta`, `customer-globex`). Owners and editors target a whole release, a section, or a single item to one or more audiences. Untargeted content is public. A targeted section or item is visible only in the widget to identified readers in one of its audiences, and is excluded from the public page, feed and emails.

**Why this priority**: Targeting is Corvid's Enterprise use case and the basis of Goal 5, but the base widget and page work without it.

**Independent Test**: Create audiences `enterprise` and `beta`. Target a section of a published release to `enterprise` and one item to `beta`. Check the page, feed, email and widget for anonymous and identified readers in each audience.

**Acceptance Scenarios**:

1. **Given** a section targeted to `enterprise`, **When** the public page, feed and an email are generated, **Then** the section and all its items are absent.
2. **Given** an item targeted to `beta` inside an untargeted section, **When** an anonymous reader views the widget, **Then** the section appears without that item.
3. **Given** an item targeted to both `beta` and `enterprise`, **When** a reader identified with only `beta` views the widget, **Then** the item appears.
4. **Given** an audience that is deleted, **When** it was used on an item, **Then** the item becomes public only if it has no other audiences, and the owner is shown a notice.

---

### User Story 10 - Images copied for public pages (Priority: P2)

When a release is published, every image in its notes that is not already a Plane asset is copied into the changelog's own storage so that readers' browsers never call third-party or internal hosts. Images from the workspace's internal image hosts (hostnames or address ranges such as `wiki.ostara.internal` or `10.20.0.0/16`) are copied too. Redirects are followed (up to 5). Copies are limited to 10 MB and 30 seconds each. If a copy fails, the image keeps its original link and the publish log of the release shows the image address, the HTTP status and the first 200 bytes of the response, so the editor can fix it.

**Why this priority**: Ostara and Tidewell cannot ship release notes without it, but it is a publish-time enhancement on top of User Story 3.

**Independent Test**: Publish a release with an image from a public host that redirects twice, an image from an allowed internal host, and an image from a private address that is not allowed. Confirm the first two are served from the changelog's storage, the third keeps its original link, and the publish log shows its status and response excerpt.

**Acceptance Scenarios**:

1. **Given** an image on a public host that redirects to a signed storage URL, **When** the release is published, **Then** the image is copied and the page references the copy.
2. **Given** a host that serves an image with the content type `application/octet-stream`, **When** it is copied, **Then** the image is accepted if its content is a recognised image format, and stored with that format.
3. **Given** an image larger than 10 MB, **When** it is copied, **Then** the copy is abandoned, the original link is kept, and the publish log records the failure.
4. **Given** an image host that does not respond within 30 seconds, **When** it is copied, **Then** the copy fails and the publish log records it.
5. **Given** an image link that points at a private or loopback address that is not on the internal image hosts list, **When** the release is published, **Then** the system does not fetch it, keeps the original link, and the publish log records the refusal.
6. **Given** an image link whose redirect leads to a private address, **When** the release is published, **Then** the redirect is refused and the failure is logged.
7. **Given** a copy fails, **When** the release is published, **Then** publishing still succeeds and the release is public.

---

### User Story 11 - Browse and filter releases; admin configuration (Priority: P3)

Members open a Releases list in the workspace sidebar, filter by status, project, owner and target date, and see releases sorted by parsed version and then target date. Workspace admins configure the changelog in Settings → Changelog: turn it on, set branding, the section map, approvers, the require-approval setting, the feedback project, audiences, the widget snippet with a regenerate-key action, the identity secret, and internal image hosts. Instance administrators can turn the feature off for a self-managed instance.

**Why this priority**: The list and settings are needed for day-to-day use, but releases can be created and published through the other stories first.

**Independent Test**: As a member, filter the list by status and sort; as an admin, turn on the changelog, configure each setting, and confirm a non-admin cannot change them.

**Acceptance Scenarios**:

1. **Given** releases `2.9.0`, `3.8.0`, `3.8.1` and `2027.04`, **When** the list is sorted by version, **Then** `3.8.1` precedes `3.8.0`, which precedes `2.9.0`, and `2027.04` is placed after parsed versions.
2. **Given** a guest user, **When** they open the workspace, **Then** no Releases entry appears and direct access is refused.
3. **Given** a member who is not an admin, **When** they open Changelog settings, **Then** they cannot change any setting.
4. **Given** the feature turned off by the instance administrator, **When** any user opens Releases, **Then** the feature is not shown and public changelog pages return not found.

---

### Edge Cases

- A release is edited while it is scheduled: the publish time is unchanged, and the release publishes with the latest notes at the time.
- Two editors publish the same release at the same moment, or the scheduler runs twice for the same release: the release is published exactly once and each subscriber is emailed once.
- A scheduled release's publish time falls in a daylight-saving transition: the release publishes at the local wall-clock time the owner chose, using the chosen time zone.
- A work item is deleted after being added to a release: it is removed from the release, the release activity shows the removal, and published snapshots are not altered.
- A work item's release note is changed after the release was published: the public page and feed keep the published text until the release is edited or re-published.
- The same identifier is pasted twice, or an item already in the release is pasted again: it is added once and the duplicate is reported.
- A reader's identity token lists more audiences than exist: unknown audience keys are ignored.
- The widget key is regenerated while a reader's panel is open: the next request fails and the widget shows the feed with a notice to reload; no content from the old key is served after regeneration.
- A release is archived while subscribers hold its email: the email stays as sent; its web link returns not found.
- A release with many items (500) and large images is published: publishing completes and the publish log reports every image result.
- A release note contains a script tag or unsafe HTML: the published page shows the text without executing it.
- A reader views the changelog when no release has been published: the page shows an empty state, not an error.
- A patch release with a version such as `3.8.1-beta` is entered: it is treated as a patch release only if the patch number parses as non-zero; the suffix is ignored for sorting.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: A release MUST have a name, a version (free text, at most 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), an owner, a list of editors, a publish time (when scheduled), and a list of items.
- **FR-002**: When a version matches `MAJOR.MINOR.PATCH` (optionally prefixed with `v`), the system MUST parse it into numeric parts and use them for the version badge and for sorting. Versions that do not match MUST still be accepted and are sorted after parsed versions.
- **FR-003**: Any workspace member or admin (not a guest) MUST be able to create a release, and the creator MUST become its owner.
- **FR-004**: The owner MUST be able to invite any workspace member or admin as an editor, remove editors, and transfer ownership.
- **FR-005**: Items MUST be addable through a search picker that searches work items in projects the user belongs to, and through paste of up to 500 work-item identifiers (`PROJECT-123`) or work-item links in one action.
- **FR-006**: Pasted identifiers MUST be resolved within the workspace by project identifier and sequence number; pasted links MUST be resolved to their work item. Unresolvable entries MUST be listed with the reason, and the user MUST be able to correct and re-submit them.
- **FR-007**: Workspace members and admins MUST be able to add items from any project in the workspace, including projects they do not belong to, so that release managers need not be members of every contributing project. (See Assumptions.)
- **FR-008**: An item MUST be able to belong to several releases at once, and each release keeps its own section placement and audiences.
- **FR-009**: An item MUST be removable from a release at any time before the release is published. After publishing, the item list of that release is locked.
- **FR-010**: Duplicate additions MUST be ignored and reported.
- **FR-011**: The Releases list MUST filter by status, project, owner and target date, and sort by parsed version and then target date.
- **FR-012**: Name and version MUST be editable at any time, including after publishing. Such edits MUST update public pages and the feed in place and MUST NOT send any email.
- **FR-013**: Archiving a published release MUST remove it from the changelog page, feed and widget; its release page MUST then return not found. Archiving MUST be allowed to the owner and workspace admins.

**Release notes**

- **FR-014**: Every work item MUST have a Release note field (rich text, at most 2,000 characters), shown in the work-item detail and peek views under the description. Anyone who can edit the work item MUST be able to edit it.
- **FR-015**: In the release editor, each item row MUST show the item's identifier, title, state, assignees, labels and release note. When the release note is empty, the row MUST show a draft made from the title and the first paragraph of the description, marked "Draft from work item".
- **FR-016**: Release owners and editors MUST be able to write or edit the release note of any item in their release from the release editor, regardless of their membership in that item's project. Each change MUST be stored on the work item and appear in its activity.
- **FR-017**: Items MUST be grouped into sections by label using the workspace's section map. The default map is `feature` → New, `improvement` → Improved, `bug` → Fixed; unmapped items go to Other. Owners and editors MUST be able to drag items between sections, reorder sections, and add a free-text intro to each section.
- **FR-018**: Release notes MUST support images through upload, paste, or a pasted image link. Links from GitHub, Figma exports, Google Drive, Confluence and internal wikis MUST be supported.
- **FR-019**: A release note or section intro that contains unsafe markup MUST be sanitised before it is shown anywhere public.

**Review and publishing**

- **FR-020**: The workspace MUST have a setting "Require approval before publishing", on by default.
- **FR-021**: Approvers MUST be the workspace admins plus members listed as approvers in Changelog settings.
- **FR-022**: When approval is required, owners and editors MUST be able to submit a major or minor release for review (`draft` → `in_review`). Approvers MUST be able to approve it (`approved`) or send it back to `draft` with a comment. An approver MUST NOT approve a release they own.
- **FR-023**: A patch release (a version whose parsed patch number is non-zero, for example `3.8.1`) MUST skip review regardless of the approval setting; the owner or an editor MUST be able to publish or schedule it directly from `draft`.
- **FR-024**: Editing notes, sections, intro, targeting or the name of an approved or scheduled release MUST NOT revoke its approval. Each edit MUST appear in the release activity feed.
- **FR-025**: The owner or an editor MUST be able to publish a release now, or schedule publishing for a date, time and time zone with minute precision. A scheduled release MUST NOT be visible anywhere outside the workspace before its publish time, and MUST become visible within one minute after its publish time.
- **FR-026**: The owner or an editor MUST be able to unschedule a scheduled release. It MUST return to `approved` (or `draft` for a patch release).
- **FR-027**: Publishing MUST be idempotent: a release is published once per publish, and retried or concurrent publish attempts MUST NOT produce duplicate emails or duplicate webhook events.
- **FR-028**: Publishing MUST store a frozen snapshot of the release's sections, items, notes and audience tags. Public pages, feed, widget and emails MUST read only this snapshot, never live work items, so that later edits to work items do not change published notes unless the release is edited or re-published.
- **FR-029**: Publishing MUST fire the workspace webhook event `release.published` once per publish.
- **FR-030**: The release activity feed MUST record: create, item add and remove (with identifiers), note edits, submit, approve or send back (with comments), schedule, unschedule, publish, name or version change, and archive; each entry MUST show the actor and time.

**Public changelog**

- **FR-031**: Workspace admins MUST be able to turn the changelog on, and set its title, logo, accent colour and an optional "Back to product" link. Turning the changelog on MUST generate its widget key.
- **FR-032**: The changelog MUST be served at `/{workspace_slug}/changelog`, with each release at `/{workspace_slug}/changelog/{version-slug}`. Version slugs MUST be unique within the workspace; a clash MUST be refused at save time with a clear message.
- **FR-033**: The changelog page MUST list published releases newest first, each with its sections, images and reaction counts. It MUST NOT show audience-targeted sections or items.
- **FR-034**: An RSS 2.0 or Atom feed MUST be served at `/{workspace_slug}/changelog/feed.xml` with the 50 most recent published releases, each with full HTML notes.
- **FR-035**: Scheduled, approved, in-review and draft releases MUST NOT appear in the public feed or anywhere else public before their publish time. (See Assumptions: this overrides the PRD's request to list scheduled releases in the feed.)
- **FR-036**: A signed-in workspace member MUST see, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they are allowed to open in Plane, rendered in place with a "Preview" ribbon. Anonymous visitors and guests MUST NOT see them.
- **FR-037**: Preview content MUST NOT be served from any shared cache, and responses containing preview content MUST be marked as private.
- **FR-038**: Readers MUST be able to subscribe with their email on the changelog page. Subscription MUST use double opt-in with a confirmation link valid for 48 hours.
- **FR-039**: On publish, each confirmed, non-unsubscribed subscriber MUST receive exactly one email per release, with the notes excluding audience-targeted content, and a one-click unsubscribe link. Unsubscribing MUST take effect immediately.
- **FR-040**: Email sends MUST be batched; a publish of any size MUST reach every eligible subscriber exactly once.

**Widget and identity**

- **FR-041**: Settings → Changelog → Widget MUST show a copy-ready embed snippet containing the workspace identifier and the widget key. Workspace admins MUST be able to regenerate the widget key; the old key MUST stop working immediately.
- **FR-042**: The widget MUST show a "What's new" badge with the unread count and a panel of the latest 20 published entries visible to the reader.
- **FR-043**: The customer's backend MUST be able to issue an identity token for a logged-in user, containing the user's id, email, name, a list of audience keys and an expiry of at most 24 hours. The token MUST be signed with a secret that is shown only to workspace admins and is never exposed in the embed snippet or the page source. (See Assumptions: this overrides the PRD's choice of the public widget key as signing key.)
- **FR-044**: The widget MUST accept the identity token from the host page. A token whose signature does not verify or that has expired MUST be ignored and the reader treated as anonymous.
- **FR-045**: Identified readers MUST see entries targeted to any audience in their token, and anonymous readers MUST see only untargeted entries.
- **FR-046**: Readers MUST have a per-reader unread count, and MUST be able to react with one emoji per entry, changing it at will; a reaction counts once per reader per entry.
- **FR-047**: Identified readers MUST be able to send feedback on an entry. Feedback MUST create an intake item in the workspace's feedback project, titled `Feedback on <release> — <entry>`, with the reader's name and email as the requester and the release linked. Anonymous readers MUST NOT be able to send feedback.
- **FR-048**: If no feedback project is configured, the feedback action MUST be hidden.
- **FR-049**: The widget MUST load without blocking the host page and MUST NOT require the host page to load any other resource from Plane.

**Audiences**

- **FR-050**: Workspace admins MUST be able to define audiences, each with a key and a display name. Keys MUST be unique within the workspace.
- **FR-051**: Owners and editors MUST be able to target a whole release, a section, or a single item to one or more audiences. Untargeted content is public.
- **FR-052**: Targeted content MUST be excluded from public pages, the public feed, and emails, whatever the reader's identity.

**Images**

- **FR-053**: On publish, every image referenced in the release's notes that is not already a Plane-hosted asset MUST be copied into the changelog's own storage and the reference MUST be rewritten to the copy. Public pages MUST NOT cause readers' browsers to request third-party or internal hosts.
- **FR-054**: The copy MUST follow up to 5 redirects, MUST be abandoned after 10 MB or 30 seconds, and MUST be accepted when the content is a recognised image format (PNG, JPEG, GIF or WebP), regardless of the content type the host declares. The copy MUST keep the format the content was recognised as. (See Assumptions.)
- **FR-055**: Image copies MUST NOT fetch addresses in private, loopback or link-local ranges unless they belong to the workspace's internal image hosts; a redirect that leads to such an address MUST be refused.
- **FR-056**: Internal image hosts (hostnames and address ranges) MUST be configurable by workspace admins, and images from them MUST be copied even though they are on a private network.
- **FR-057**: If a copy fails, the image MUST keep its original link, publishing MUST still succeed, and the release's publish log MUST show the image address, the HTTP status (or the failure reason) and the first 200 bytes of the response.
- **FR-058**: The publish log MUST be visible to the owner, editors and workspace admins.

**Permissions**

- **FR-059**: Guests MUST NOT have access to Releases in any form. Guests MAY read the public changelog like any reader.
- **FR-060**: Editing a release's name, version, items, sections, notes and audiences MUST be allowed to the owner, its editors and workspace admins.
- **FR-061**: Editing an item's release note from the work item MUST be allowed to anyone who can edit that work item.
- **FR-062**: Submitting for review MUST be allowed to the owner and editors; approving or sending back MUST be allowed to approvers who are not the owner.
- **FR-063**: Publishing, scheduling and unscheduling MUST be allowed to the owner and editors, once the release is approved or, for a patch release, when in draft or approved.
- **FR-064**: Changelog settings, the widget key, identity secret, audiences, approvers, feedback project and internal image hosts MUST be changeable only by workspace admins.

**Rollout and configuration**

- **FR-065**: The feature MUST be controlled by a feature flag named `releases`. Instance administrators MUST be able to turn it off for a self-managed instance, after which the Releases area and changelog pages are hidden.
- **FR-066**: The maximum image size (default 10 MB) and the publish schedule interval (default 60 seconds) MUST be configurable at the instance level.
- **FR-067**: The feature MUST be delivered with its data changes in a single migration with no backfill of existing work items.

**Metrics and logging**

- **FR-068**: The system MUST record, per workspace and per period, the number of published releases, releases per active workspace, the share of releases assembled by paste, the share of items with a hand-written release note at publish, and the time from draft to published.
- **FR-069**: The system MUST record changelog page views, feed fetches, widget opens, email open rate, reactions and feedback items created.

### Key Entities *(include if feature involves data)*

- **Release**: A named, versioned set of changes with a status, owner, editors, target date, optional publish time, and a frozen publish snapshot. Has parsed version parts for sorting and a unique version slug within the workspace.
- **Release item**: A link between a release and a work item, with its section placement, sort order, the person who added it, and optional audience targets. Unique per release and work item; one work item can have many release items.
- **Release section**: A named group of items within a release, with an optional intro, sort order and optional audience targets.
- **Release editor**: A workspace member granted edit rights on one release.
- **Release activity entry**: A record of one action on a release (or a work-item note edit made from it), with actor and time.
- **Publish log entry**: A record of one image copy result during publish: image address, status, and response excerpt.
- **Changelog settings**: The single workspace-level configuration of the changelog: enabled state, branding, widget key, identity secret, approval setting, approvers, section map, feedback project and internal image hosts.
- **Audience**: A workspace-defined reader group identified by a key and display name.
- **Subscriber**: A reader's email address with its confirmation and unsubscribe state.
- **Reaction**: One reader's emoji on one entry of one release, where the reader is identified or anonymous.
- **Work item release note**: The rich-text release note attached to each work item (at most 2,000 characters).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager who is a member of only some of the contributing projects can assemble a 46-item release across five projects in under five minutes, including by pasting a list of identifiers.
- **SC-002**: Immediately after items are added, 100% of items without a hand-written note show a draft; no user needs to retype a work-item title to get a release note started.
- **SC-003**: During a scheduled embargo test, zero releases, entries, feed items, widget entries or emails are visible to anyone outside the workspace before the scheduled publish time, across all tested visitor types (anonymous, guest, identified reader, subscriber).
- **SC-004**: Scheduled releases become visible to all public readers within one minute of their publish time in 100% of tested cases.
- **SC-005**: Readers identified for an audience see its targeted entries, and readers without that audience do not, in 100% of tested cases, including attempts with expired or forged identity tokens.
- **SC-006**: The changelog page responds in under 200 ms at the 95th percentile, and widget entries in under 150 ms at the 95th percentile, measured at the content delivery edge.
- **SC-007**: At least 95% of widget entry requests are served from the edge cache under normal load.
- **SC-008**: Images from the internal image hosts and from public hosts (GitHub, Figma exports, Google Drive, Confluence and internal wikis) display on the published page in 95% of tested cases; every failed image is listed in the publish log with a reason.
- **SC-009**: A patch release can be published in under one minute by a member without any approver action, even when approval is required.
- **SC-010**: Every subscriber in a publish of 1,200 subscribers receives exactly one release email, and unsubscribed readers receive none.
- **SC-011**: The release activity feed shows an entry with actor and time for 100% of the listed actions (create, item add or remove, note edit, submit, approve or send back, schedule, unschedule, publish, name or version change, archive).
- **SC-012**: A team can run its public changelog, in-app "What's new" widget and subscriber emails with no other tool, as confirmed in design-partner review.

## Assumptions

The PRD left the following open or underspecified. Each decision below is the one used in this specification. Where a decision overrides an explicit PRD statement, the override is marked.

- **Scope of this release**: Custom domains, translated notes, AI-written notes, GitHub/GitLab release sync, deployment tracking and per-project changelogs are out of scope, as the PRD states.
- **Embargo overrides PRD feed rule (overrides PRD FR-21)**: The PRD asks for scheduled releases to be listed in the public feed with their publish time as `pubDate`. That conflicts with the embargo goal (Goal 4) and with Tidewell's requirement that nothing appears before 09:00. Decision: the public feed lists only published releases. Scheduled releases are visible only to members in preview (FR-036). Product should confirm; the alternative would need an explicit per-release opt-in.
- **Identity signing secret (overrides PRD FR-26)**: The PRD signs identity tokens with the widget key. The widget key is public in the embed snippet and in page source, so anyone could mint a token claiming any audience and see embargoed or targeted content. Decision: a separate per-changelog identity secret, shown to admins only and rotatable. The widget key remains public and only identifies the workspace and changelog. The docs example keeps the three-line pattern with the secret kept on the customer's backend.
- **Preview and shared caches**: The PRD asks for public read caching with a shared 5-minute TTL and CDN caching. Because preview content depends on the viewer's session, any response that includes preview content is private and never stored in a shared cache. Anonymous responses are cached normally; the widget and page must vary by viewer so drafts cannot leak.
- **Image acceptance**: The PRD requires accepting any declared content type. Decision: the declared type is not used to reject, but the content must be a recognised raster image (PNG, JPEG, GIF, WebP). SVG and other types are not copied, because they can carry active content on the changelog's origin. The copy keeps the format detected from the content.
- **Outbound fetch restrictions**: Publishing fetches user-supplied addresses. Decision: private, loopback and link-local addresses are refused unless they belong to the internal image hosts list, and redirects are re-checked on each hop. This prevents the publish worker being used to reach internal services.
- **Cross-project item access**: Decision: workspace members and admins can add any workspace item to a release (per Brightwater), and release notes can be edited across projects (FR-016). Product and security should confirm this for projects that are restricted to a subset of members; if they are, item resolution must respect that restriction.
- **Item list lock after publish**: Decision: after publishing, items cannot be added or removed, but notes, sections, intros, audiences, name and version remain editable (name/version per FR-012; notes per the snapshot rule in FR-028).
- **Approval and patch releases**: Patch releases skip review regardless of the approval setting (the PRD does not say whether the setting applies to them). With approval off, minor and major releases publish directly from draft.
- **Section map scope (PRD open question 1)**: Decision: workspace-wide for GA, as the PRD leans.
- **Reaction counts on the public page (PRD open question 2)**: Decision: counts are shown publicly, as FR-20 of the PRD states. The design partners were split 2–2; this can be turned off later with no data change.
- **Archived releases and sent email (PRD open question 3)**: Decision: archiving does not change emails already sent; their web links return not found.
- **Widget theme (PRD open question 4)**: Decision: at GA the widget follows the host page's light or dark preference and uses the configured accent colour; no separate dark theme is shipped.
- **Feed length (PRD open question 5)**: Decision: the feed keeps the 50 most recent releases for GA. The changelog page itself lists all published releases with pagination, so the feed limit does not hide history.
- **Anonymous reactions**: Anonymous readers are identified only by a browser-stored token, so one reaction per browser per entry is the limit; they cannot send feedback.
- **Version slug uniqueness**: Version slugs are unique per workspace; a clash is refused on save rather than silently suffixed.
- **Identity token claims**: Unknown audience keys in a token are ignored; the token's expiry cannot be longer than 24 hours.
- **Email**: Confirmation emails are sent immediately on subscription. Subscribers receive release emails only; there are no scheduled or edit notifications. Emails are sent at the publish moment, not when a release is scheduled.
- **Webhook**: `release.published` fires once per publish, not when a schedule is created.
- **Time zones**: Scheduling uses the time zone the owner chose and minute precision; daylight-saving transitions follow that time zone's wall clock.
- **Deleted work items and audiences**: A deleted work item is removed from its releases without changing published snapshots. A deleted audience no longer targets anything; items left with no audience become public and the owner is notified.
- **Guests**: Guests may read the public changelog like anyone else but have no access to Releases in the app.
- **Default values**: Image size 10 MB, copy timeout 30 s, redirect limit 5, schedule interval 60 s, paste limit 500 identifiers, release note limit 2,000 characters, version limit 40 characters, subscription confirmation 48 hours, identity token maximum lifetime 24 hours.
- **Milestones**: The PRD milestones (API and models 2027-01-29, editor 2027-02-12, Space page and feed 2027-02-19, widget and identity 2027-02-26, beta 2027-03-08, GA 2027-04-19) are planning inputs, not requirements of this specification.
- **Dependencies**: Existing workspace membership and roles, work items with identifiers and labels, Space public pages and the Plane session they read, file storage for images, Intake for feedback, the webhook system, the email system, and the scheduling system for periodic publishing are all reused. The feature flag system is reused.
