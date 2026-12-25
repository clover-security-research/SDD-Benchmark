# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (doc rev 6, 2026-12-03). A workspace-level release object that collects work items from any number of projects, release notes drafted from those items, review and (scheduled) publishing, a public changelog page and feed, an in-app 'What's new' widget with audience targeting, subscriber email, and workspace settings."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A release manager creates a release (name, version, target date) and fills it with work items from many projects, including projects they are not a member of. They add items with a search picker and by pasting a column of up to 500 identifiers or links copied from a spreadsheet. They invite a colleague as an editor.

**Why this priority**: Without a release that holds items, nothing else in the feature exists. Cross-project assembly by non-members is the first design-partner requirement (Brightwater).

**Independent Test**: A workspace Member who belongs to 2 of 5 projects creates a release, pastes 46 identifiers across all 5 projects, and sees 46 rows plus a list of any unrecognised identifiers, then invites an editor.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with name `Web`, version `3.8.0` and a target date, **Then** the release is created in `draft` status with them as owner.
2. **Given** a release and a pasted list of 46 valid identifiers from five projects, **When** the user confirms the paste, **Then** 46 item rows appear, each resolved by project identifier and sequence number, even for projects the user is not a member of.
3. **Given** a pasted list containing unknown identifiers, duplicates and items already in the release, **When** it is confirmed, **Then** valid new items are added, and unknown, duplicate and already-present entries are listed separately so the user can correct them.
4. **Given** a pasted list of more than 500 entries, **When** it is submitted, **Then** nothing is added and the user is told the limit.
5. **Given** work-item links pasted instead of identifiers, **When** confirmed, **Then** each link resolves to its work item; links from another workspace are reported as unresolved.
6. **Given** a work item already in release `3.8.1`, **When** it is added to `3.7.4`, **Then** it appears in both releases.
7. **Given** an unpublished release, **When** the owner or an editor removes an item, **Then** the item leaves the release but remains untouched as a work item.
8. **Given** a Guest, **When** they try to open Releases, **Then** access is denied.

---

### User Story 2 - Write and polish release notes (Priority: P1)

Contributors write a short Release note on a work item while they work. In the release editor, owners and editors see every item with its identifier, title, state, assignees, labels and note. Items without a note show a draft built from the title and the first paragraph of the description. Editors rewrite notes in place (even in projects they don't belong to), group items into sections, drag items between sections, add an intro, and add images.

**Why this priority**: Notes are the content of the changelog and remove the manual copy-paste that motivates the feature.

**Independent Test**: Add items with and without Release notes to a release; confirm drafts appear for the empty ones, edit one note from the release editor as a non-member of that item's project, and confirm the note and its activity entry appear on the work item.

**Acceptance Scenarios**:

1. **Given** a work item, **When** a user who can edit it opens detail or peek view, **Then** a Release note field (rich text, max 2,000 characters) is shown under the description and can be edited.
2. **Given** an item with no Release note, **When** it appears in the release editor, **Then** a draft from its title and first description paragraph is shown, labelled *Draft from work item*.
3. **Given** a release editor who is not a member of the item's project, **When** they edit the item's note in the release editor, **Then** the change is saved to the work item's Release note field and recorded in its activity.
4. **Given** the default section map, **When** items labelled `feature`, `improvement`, `bug` and an unlabelled item are in a release, **Then** they are grouped under *New*, *Improved*, *Fixed* and *Other*.
5. **Given** an editor, **When** they drag an item to another section or add an intro to a section, **Then** the change is saved and reflected in rendered notes.
6. **Given** a note, **When** an editor uploads an image, pastes an image, or pastes an image link, **Then** the image is embedded in the note.
7. **Given** a note over 2,000 characters, **When** saved, **Then** it is rejected with a clear message.

---

### User Story 3 - Review and publish, including hotfixes (Priority: P1)

Owners and editors submit a release for review; approvers approve it or send it back with a comment. Once approved, the owner or an editor publishes it immediately. Patch releases (non-zero PATCH, such as `3.8.1`) skip review and can be published straight from `draft`. When the workspace turns approval off, any release can be published from `draft`. Every step appears in the release activity feed.

**Why this priority**: Governed publishing is required for any customer-facing release; the hotfix path is a named Brightwater requirement.

**Independent Test**: Submit a minor release as an editor, approve as a different approver, publish it; separately create `Web 3.8.1` as a Member and publish it from `draft` with no approval.

**Acceptance Scenarios**:

1. **Given** approval is required and a `draft` release `3.8.0`, **When** an owner or editor tries to publish it, **Then** it is refused until the release is `approved`.
2. **Given** a `draft` release, **When** an owner or editor submits it, **Then** it becomes `in_review`.
3. **Given** an `in_review` release, **When** an approver approves it, **Then** it becomes `approved`; **When** they send it back with a comment, **Then** it returns to `draft` and the comment is visible to the owner and editors.
4. **Given** a release the user owns, or whose review they submitted, **When** that user is an approver, **Then** they cannot approve it.
5. **Given** a `draft` release with version `3.8.1`, **When** the owner publishes it, **Then** it publishes without review.
6. **Given** an `approved` or `scheduled` release, **When** an editor changes notes, **Then** the approval is retained and each edit is recorded in the activity feed.
7. **Given** a release has been approved, **When** an editor adds a new item to it or changes its audience targeting, **Then** the release returns to `in_review` (see Assumptions, decision D4).
8. **Given** any release, **When** it is created, edited, submitted, approved, sent back, scheduled, published, renamed, re-versioned or archived, **Then** the activity feed records the action with actor and time (item additions and removals include identifiers).

---

### User Story 4 - Public changelog page and feed (Priority: P1)

A workspace admin turns the changelog on and sets title, logo, accent colour and an optional "Back to product" link. Anyone on the internet can then read a changelog page listing published releases newest first with sections, images and reaction counts, open an individual release page, and subscribe to a feed.

**Why this priority**: This is the customer-facing output of the feature and the replacement for Headway/Beamer.

**Independent Test**: Enable the changelog, publish a release, load the public page, release page and feed anonymously, and confirm only published, public content appears.

**Acceptance Scenarios**:

1. **Given** the changelog is enabled, **When** an anonymous visitor opens the workspace's changelog address, **Then** published releases are listed newest first with sections, images and reaction counts, styled with the configured branding.
2. **Given** a published release, **When** a visitor opens its release page address (based on the version), **Then** it shows that release's notes.
3. **Given** a release with audience-targeted sections or items, **When** an anonymous visitor views the page, release page or feed, **Then** targeted content is absent.
4. **Given** a feed request, **When** served, **Then** it contains the 50 most recently published releases with full HTML notes and **never** includes unpublished or scheduled releases (decision D1).
5. **Given** the changelog is turned off, **When** anyone requests the page, release page, feed or widget data, **Then** they receive "not found".
6. **Given** a published release is archived, **When** its page is requested, **Then** it returns "not found" and it disappears from the list, feed and widget.
7. **Given** an owner corrects the name or version of a published release, **When** saved, **Then** the page and feed update without a new email.

---

### User Story 5 - Scheduled, embargoed publishing (Priority: P2)

An owner or editor schedules an approved release for a date, time and time zone (for example 2027-03-22 09:00 Europe/Oslo). Nothing about it is visible outside the workspace before then. At the scheduled minute it appears on the page, feed and widget, and subscribers are emailed.

**Why this priority**: Embargo is the whole point for Tidewell, but immediate publishing delivers value first.

**Independent Test**: Schedule a release one minute ahead; before the time, anonymous page, release page, feed, widget and email show nothing; after the time, all show it within one minute.

**Acceptance Scenarios**:

1. **Given** a scheduled release, **When** anyone outside the workspace requests the page, release page address, feed or widget before the publish time, **Then** nothing reveals that the release exists (including cached responses).
2. **Given** a scheduled release whose time arrives, **When** one minute passes, **Then** the release is published and visible on page, feed and widget, and email goes to subscribers.
3. **Given** a scheduled release, **When** an owner or editor unschedules it, **Then** it returns to `approved` (or `draft` for a patch release) and does not publish.
4. **Given** a time in the past, **When** an owner tries to schedule it, **Then** it is rejected and "Publish now" is offered.
5. **Given** two concurrent publish attempts (scheduled run and manual), **When** both execute, **Then** the release is published, emailed and announced exactly once.
6. **Given** the changelog is turned off (or Releases disabled for the instance) when a release's time arrives, **When** the time passes, **Then** the release is not published, is flagged as overdue to the owner and admins, and requires a manual publish or reschedule (decision D8).

---

### User Story 6 - Images from external and internal sources (Priority: P2)

Editors paste image links from GitHub, Figma exports, Google Drive, Confluence and internal wikis. When the release is published, those images are copied into Plane so readers never load images from third-party or internal hosts. Failures are visible to the editor in a publish log.

**Why this priority**: Required by Ostara and Tidewell; broken screenshots make notes unusable, but text-only releases still work without it.

**Independent Test**: Publish a release with an image from a redirecting external host, an image from a configured internal host, and a broken link; confirm the first two are served from Plane and the third shows a failure entry in the publish log.

**Acceptance Scenarios**:

1. **Given** an image link that redirects (up to 5 times) to its real location, **When** published, **Then** the image is copied and served from Plane.
2. **Given** a host that reports an unspecific content type, **When** the downloaded file is genuinely an image of a supported format, **Then** it is accepted.
3. **Given** an image over the size limit (default 10 MB), taking over 30 s, or not actually an image, **When** published, **Then** it is not copied and a log entry records why.
4. **Given** an internal image host or address range configured by a workspace admin on a self-managed instance, **When** a note references an image there, **Then** it is copied like any other.
5. **Given** a link pointing at a private or internal address that is *not* configured, or at a never-allowed address (loopback, link-local/cloud metadata), **When** published, **Then** it is not fetched.
6. **Given** a copy fails, **When** the release publishes, **Then** the public output contains no hotlink to the original URL; the release publishes and the publish log shows URL (credentials redacted), status and reason (decision D5).

---

### User Story 7 - Preview on the real page (Priority: P2)

Before submitting, a workspace Member or Admin opens the public changelog while signed in to Plane and sees draft, in-review, approved and scheduled releases rendered in place with a "Preview" ribbon, exactly as readers will see them.

**Why this priority**: Lets editors verify rendering, but not required for publishing.

**Independent Test**: As a signed-in member, load the changelog page and see a draft with a ribbon; as an anonymous visitor immediately afterwards, see no trace of it.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member/Admin, **When** they open the changelog page or a release page, **Then** unpublished releases (draft, in review, approved, scheduled) appear with a "Preview" ribbon.
2. **Given** an anonymous visitor or a user who is not a member of the workspace (including Guests), **When** they request the same address, **Then** they see nothing unpublished, including right after a member has previewed.
3. **Given** a preview in the widget on a customer's staging app, **When** a member supplies a short-lived preview code generated in Plane, **Then** the widget shows previews for the code's lifetime (decision D7).

---

### User Story 8 - Email updates (Priority: P2)

Readers subscribe with their email on the changelog page, confirm via a link valid 48 hours, and receive one email per newly published release (excluding audience-targeted content), each with a one-click unsubscribe.

**Why this priority**: One of the three delivery channels; independent from the page and widget.

**Independent Test**: Subscribe, confirm, publish a release, receive one email without targeted content, and unsubscribe in one click.

**Acceptance Scenarios**:

1. **Given** a visitor submits their email, **When** they click the confirmation link within 48 hours, **Then** they become a confirmed subscriber; after 48 hours the link is rejected.
2. **Given** an unconfirmed address, **When** a release is published, **Then** no release email is sent to it.
3. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email for it, without audience-targeted content, with a one-click unsubscribe.
4. **Given** edits (name, version, notes) to an already published release or archiving it, **When** saved, **Then** no new email is sent.
5. **Given** an already-subscribed or invalid email, **When** submitted, **Then** the response does not reveal whether the address is subscribed.
6. **Given** a flood of subscribe requests, **When** limits are exceeded, **Then** further requests are throttled.

---

### User Story 9 - In-app "What's new" widget with audiences (Priority: P2)

A customer embeds a single snippet in their product. Readers see a "What's new" badge, an unread count and the latest 20 entries. The customer's backend can identify logged-in users with a signed token carrying their id, email, name and audiences; those readers also see entries targeted to their audiences. Admins define audiences; owners and editors target a whole release, a section or an item to one or more audiences; untargeted content is public.

**Why this priority**: Replaces the in-app announcement tool and delivers the Corvid requirement; depends on published content.

**Independent Test**: Target a section to `enterprise`, load the widget anonymously, as an identified non-enterprise user and as an identified enterprise user; only the last sees the section.

**Acceptance Scenarios**:

1. **Given** the changelog is enabled, **When** an admin opens widget settings, **Then** they see the embed snippet containing the workspace and the public widget key, and can regenerate the key; after regeneration the old key stops working immediately, even if responses were cached.
2. **Given** a valid snippet, **When** the widget loads, **Then** it shows the badge, unread count and latest 20 published entries visible to the reader.
3. **Given** a missing or invalid widget key, **When** entries are requested, **Then** the request is rejected and no entries are returned.
4. **Given** a valid identify token (signed with the changelog's identity secret, expiry ≤ 24 h), **When** the widget requests entries, **Then** the reader sees public entries plus those targeted to any audience in their token.
5. **Given** a token that is expired, has a bad signature, an expiry over 24 h out, or an unexpected signing algorithm, **When** presented, **Then** it is ignored and the reader is treated as anonymous.
6. **Given** audience-targeted content, **When** a reader outside the audience (or anonymous) requests entries, **Then** the targeted content is not present in the response at all, including via shared caches.
7. **Given** an identified reader, **When** they read entries, **Then** the unread count is tracked per reader.
8. **Given** an audience key in a token that is not defined in the workspace, **When** presented, **Then** it grants nothing.

---

### User Story 10 - Reactions and feedback (Priority: P3)

Readers react to an entry with an emoji (one per reader per entry). Identified readers can also send feedback on an entry, which lands as an Intake item in the workspace's feedback project with the reader as requester and the release linked.

**Why this priority**: Engagement layer on top of the widget.

**Independent Test**: Identified reader sends feedback; an Intake item titled `Feedback on <release> — <entry>` appears in the feedback project; an anonymous reader's feedback attempt is refused but their reaction is recorded once.

**Acceptance Scenarios**:

1. **Given** a reader, **When** they react twice to the same entry, **Then** only one reaction counts (changing it replaces the earlier one).
2. **Given** an anonymous reader, **When** they react, **Then** the reaction is accepted; **When** they try to send feedback, **Then** it is refused.
3. **Given** an identified reader and a configured feedback project, **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created with their name/email as requester and the release linked.
4. **Given** no feedback project is configured (or Intake is unavailable), **When** the widget renders, **Then** the feedback control is hidden.
5. **Given** excessive requests from one reader or address, **When** limits are exceeded, **Then** they are throttled.

---

### User Story 11 - Workspace configuration and CI automation (Priority: P3)

Admins configure the changelog (enable, branding, section map, approvers, require-approval, feedback project, audiences, widget, internal image hosts). Release managers' CI pipelines can create releases and add items using the existing public API credentials. Instance admins can turn Releases off.

**Why this priority**: Configuration with defaults works for most workspaces; automation is a convenience.

**Independent Test**: As an admin change the section map and approvers and see them take effect; from a CI token create a release and add items.

**Acceptance Scenarios**:

1. **Given** a non-admin, **When** they open changelog settings, **Then** access is denied.
2. **Given** an admin adds a Member as approver, **When** a release is in review, **Then** that Member can approve it (unless they own or submitted it).
3. **Given** require-approval is turned off, **When** an owner or editor wants to publish a `draft`, **Then** no approval is needed.
4. **Given** a CI pipeline with an API token, **When** it creates a release and adds items, **Then** the token's user becomes the owner and the same permission rules apply.
5. **Given** an instance admin turns Releases off, **When** users navigate, **Then** Releases, settings and public changelog surfaces are unavailable, and existing data is preserved.

---

### Edge Cases

- **Version parsing**: `3.8.1`, `v3.8.1` parse; `2027.04`, `3.8.1-rc1` and free text do not and are treated as non-patch (so review applies when required) and sorted after parsed versions by target date.
- **Two releases with the same version** (`Web 3.8.0` and `Mobile 3.8.0`): page addresses must stay unique; the system disambiguates the second deterministically using the name and shows the final address to the owner.
- **Editing the version** changes the release page address; the old address returns "not found".
- **Changing version after submission** is evaluated at publish/schedule time: a release whose current version is a patch release may skip review; the change is logged.
- **Work item deleted, archived or moved** after being added: the row is flagged in drafts; published snapshots are unaffected.
- **Item edits after publishing** never change published notes; only editing the release does.
- **A release with no visible entries** for a reader (all content targeted elsewhere or empty) is not shown to that reader and no email is sent for it.
- **Daylight-saving gaps/overlaps**: a nonexistent local time is rejected; an ambiguous time asks for confirmation of which instant.
- **Approver loss/lockout**: if the sole approver owns the release, an admin can approve if they did not own or submit it, or turn approval off.
- **Owner leaves the workspace**: admins can reassign ownership.
- **Concurrent edits to one note**: last save wins, the second editor is warned the content changed.
- **Pasted identifiers**: case-insensitive project identifier, surrounding whitespace, blank lines and spreadsheet delimiters tolerated.
- **Archived release**: can be restored by owner or admin to `published` without a new email.
- **Release note HTML** is sanitised; scripts and unsafe markup never reach readers.
- **Large subscriber lists** are emailed in batches without delaying page, feed or widget availability.
- **Instance with a CDN/shared caches**: responses that depend on who is asking (preview, audience, identify) are never served to anyone else.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: A release MUST have a name, version (free text, max 40 characters), target date, status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), owner, editors, publish time and items.
- **FR-002**: When a version matches `MAJOR.MINOR.PATCH` (optional `v` prefix), the system MUST parse it for a version badge and sorting.
- **FR-003**: Any workspace Member or Admin MUST be able to create a release and become its owner; the owner MUST be able to invite any workspace Member or Admin as an editor and transfer ownership. Guests MUST have no access to Releases.
- **FR-004**: The system MUST support adding items by search picker (limited to projects the user is a member of) and by paste of up to 500 identifiers or work-item links (resolved across the whole workspace regardless of project membership).
- **FR-005**: Paste MUST report unresolved, duplicate and already-present entries and MUST reject over-limit submissions.
- **FR-006**: A work item MUST be allowed in any number of releases; items MUST be removable until the release is published.
- **FR-007**: The releases list MUST filter by status, project, owner and target date and sort by parsed version then target date.
- **FR-008**: Name and version MUST remain editable at any time; edits to a published release MUST update page and feed in place and MUST NOT send email.
- **FR-009**: Archiving (owner or workspace admin) MUST remove a release from page, feed and widget and make its address return "not found"; owner or admin MUST be able to restore it.
- **FR-010**: Release page addresses MUST be unique within a workspace.

**Release notes**

- **FR-011**: Every work item MUST have a Release note (rich text, max 2,000 characters), shown in detail and peek views, editable by anyone who can edit the work item, searchable, and with changes recorded in the work item's activity.
- **FR-012**: In the release editor each item row MUST show identifier, title, state, assignees, labels and Release note, or a draft from title and first description paragraph labelled *Draft from work item* when the note is empty.
- **FR-013**: Release owners, editors and workspace admins MUST be able to edit any included item's Release note from the release editor regardless of project membership, with the change written to the work item and its activity. This exception MUST apply only to the Release note field.
- **FR-014**: Items MUST be grouped into sections by label using the workspace section map (default `feature`→*New*, `improvement`→*Improved*, `bug`→*Fixed*; unmapped→*Other*); editors MUST be able to move items between sections, reorder, and add a free-text intro per section.
- **FR-015**: Notes MUST support uploaded images, pasted images and pasted image links, including links from GitHub, Figma exports, Google Drive, Confluence and internal wikis.
- **FR-016**: Text taken from a work item description MUST NOT be published unless an editor has accepted or edited it; an item with no accepted note MUST publish with its title only (decision D6).

**Review and publishing**

- **FR-017**: A workspace setting *Require approval before publishing* MUST exist (default on). Approvers MUST be workspace admins plus Members listed in changelog settings.
- **FR-018**: Owners and editors MUST be able to submit a `draft` for review; approvers MUST be able to approve or send back with a comment (back to `draft`). A user MUST NOT approve a release they own or whose review they submitted.
- **FR-019**: A release whose parsed PATCH is non-zero MUST be publishable or schedulable directly from `draft`. Other releases MUST follow review when approval is required, evaluated at the moment of publish or schedule.
- **FR-020**: Editors MUST be able to continue editing while `in_review`, `approved` or `scheduled`; note edits retain approval, and every edit is recorded. Adding items or changing audience targeting on an `approved` or `scheduled` release MUST return it to `in_review` and cancel any schedule.
- **FR-021**: Owners and editors MUST be able to publish now or schedule with date, time and time zone; scheduled releases MUST publish within one minute after the scheduled instant and never before. Unscheduling MUST return the release to `approved` (or `draft` for patch releases). Past times MUST be rejected.
- **FR-022**: Publishing MUST be idempotent and safe under concurrency: one publish, one set of emails, one webhook event, one activity entry.
- **FR-023**: Publishing MUST freeze a published snapshot of sanitised notes with their audience tags; page, feed, widget and email MUST read only this snapshot. Editing a published release MUST regenerate the snapshot.
- **FR-024**: Publishing MUST make the release available on page, feed and widget, send subscriber email, and emit the workspace webhook event `release.published`.
- **FR-025**: Publishing and scheduling MUST be unavailable while the changelog is off; scheduled releases that come due while it is off (or Releases disabled for the instance) MUST NOT publish, MUST be flagged overdue to owner and admins, and MUST require manual action.
- **FR-026**: The system MUST provide a release activity feed recording create, item add/remove (with identifiers), note edits, submit, approve/send back, schedule/unschedule, publish, name/version changes, archive/restore, with actor and time.

**Image handling at publish**

- **FR-027**: At publish, every image not already hosted by Plane MUST be copied into Plane storage and served from Plane; the public output MUST NOT contain hotlinks to external or internal hosts.
- **FR-028**: Copying MUST follow up to 5 redirects, enforce a size limit (default 10 MB, instance-configurable) and a 30 s timeout, and MUST accept a response only if its content is a supported image format regardless of declared content type. The stored type MUST be the verified image type; non-image and active-content formats (such as HTML or scripts) MUST be refused.
- **FR-029**: Before every request, including each redirect, the destination address MUST be checked: loopback, link-local, cloud-metadata and Plane-internal addresses are never fetchable; other private ranges are fetchable only if they match the workspace's internal image hosts (hostnames or address ranges), which only workspace admins on self-managed instances can set. On Plane Cloud this setting MUST be unavailable.
- **FR-030**: When a copy fails, the image MUST be omitted or replaced with a placeholder in public output; the publish log, visible to owners, editors and admins, MUST show the image URL (credentials and query tokens redacted), the HTTP status and a short reason. Response body content MUST NOT be stored or shown.

**Public changelog**

- **FR-031**: Workspace admins MUST be able to enable the changelog and set title, logo, accent colour and optional "Back to product" link. The changelog MUST be served at a per-workspace address with a sub-address per release version.
- **FR-032**: The page MUST list published releases newest-published first with sections, images and reaction counts, and MUST omit audience-targeted content.
- **FR-033**: A feed (RSS 2.0 or Atom) MUST list the 50 most recently published releases with full HTML notes, MUST omit audience-targeted content, and MUST NOT list unpublished or scheduled releases.
- **FR-034**: Signed-in workspace Members and Admins MUST see draft, in-review, approved and scheduled releases on page and release pages with a "Preview" ribbon. Guests and non-members MUST NOT. Preview responses MUST never be shared with or cached for other visitors.
- **FR-035**: Public read surfaces MUST be fast and cacheable for anonymous requests and MUST be invalidated whenever a release is published, edited after publishing, archived or restored, or when changelog branding, audiences or the widget key change.
- **FR-036**: Anonymous readers MUST be able to subscribe by email with double opt-in (confirmation valid 48 hours). On publish each confirmed subscriber MUST receive one email per release, minus audience-targeted content, containing a one-click unsubscribe. Subscribe, confirm and unsubscribe MUST be rate-limited and MUST NOT reveal whether an address is already subscribed.

**Widget and audiences**

- **FR-037**: Admins MUST see an embed snippet (workspace and public widget key) in settings; the widget key MUST be generated when the changelog is enabled and regenerable, with the old key rejected immediately.
- **FR-038**: The widget MUST show a "What's new" badge, unread count and the latest 20 entries visible to the reader, and MUST follow the host page's light/dark preference.
- **FR-039**: Widget data requests MUST be validated against the current widget key on every request, even when cached content exists.
- **FR-040**: The customer's backend MUST be able to identify a user by a signed token (standard JWT, HMAC-SHA256) with claims `sub`, `email`, `name`, `audiences` and `exp` (≤ 24 hours). The signing secret MUST be a per-changelog **identity secret**, separate from the public widget key, shown only to admins and regenerable. Invalid, expired, over-long-lived or differently-signed tokens MUST result in anonymous treatment.
- **FR-041**: Admins MUST be able to define audiences (key and display name). Owners and editors MUST be able to target a release, section or item at one or more audiences; untargeted content is public. Identified readers MUST see content targeted to any audience in their token that is defined in the workspace.
- **FR-042**: Audience-targeted content MUST NOT be present in any response, cache entry or email served to a reader outside the audience.
- **FR-043**: Readers MUST be able to react with an emoji, one per reader per entry. Anonymous readers are deduplicated per browser; identified readers per user id.
- **FR-044**: Identified readers MUST be able to send feedback on an entry, creating an Intake item in the configured feedback project titled `Feedback on <release> — <entry>` with the reader as requester and the release linked. Anonymous readers MUST NOT be able to send feedback. Without a feedback project, the control MUST be hidden. Feedback and reactions MUST be rate-limited and size-limited.
- **FR-045**: Widget preview on third-party hosts MUST use a short-lived (max 1 hour) preview code generated by a signed-in member in Plane; responses to preview requests MUST NOT be shared.

**Administration, rollout and measurement**

- **FR-046**: Changelog settings (enable, branding, section map, approvers, require-approval, feedback project, audiences, widget key, identity secret, internal image hosts) MUST be limited to workspace admins.
- **FR-047**: Releases MUST be behind a feature switch (beta workspaces from 2027-03-08, all at GA 2027-04-19; on by default in self-managed 1.15) that instance admins can turn off. When off, all Releases and public changelog surfaces are unavailable and data is preserved.
- **FR-048**: Instance configuration MUST provide the image size limit (default 10 MB) and the scheduled-publish check interval (default 60 s).
- **FR-049**: The existing public API credentials MUST allow CI pipelines to create releases and add items, with the token's user as actor and the same permission checks as the app.
- **FR-050**: The system MUST record events needed for the metrics in Success Criteria: published-release counts, paste-assembled releases, notes hand-written at publish, page/feed/widget usage, email opens, reactions and feedback created.
- **FR-051**: All new UI text MUST follow Plane's existing localisation practice; changelog content itself is single-language.

### Key Entities

- **Release**: A workspace-level named, versioned collection of items with status, owner, editors, target and publish times, audiences, published snapshot, and activity and publish log.
- **Release Item**: A work item's membership in a release, with section, order, who added it, and optional audiences.
- **Release Section**: A named group in a release with intro, order and optional audiences.
- **Release Note**: The customer-facing text field on a work item.
- **Changelog Settings**: Per-workspace configuration (enablement, branding, approval policy, approvers, section map, feedback project, internal image hosts, widget key, identity secret).
- **Audience**: A named reader group (key, display name) defined by admins.
- **Subscriber**: An email with confirmation and unsubscribe state.
- **Reaction**: One reader's emoji on one entry of one release.
- **Published Snapshot**: The frozen, sanitised rendering of a release with audience tags.
- **Publish Log**: Per-image copy results of a publish.
- **Release Note Image**: A stored copy of an image used in a published note.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 46 items across 5 projects, including by paste, in under 5 minutes in 90% of timed trials.
- **SC-002**: 100% of items added to a release have a draft or note shown immediately, without retyping titles.
- **SC-003**: 100% of published releases show who submitted, approved and published them in the activity feed (patch releases and approval-off workspaces show submit/approve as not required).
- **SC-004**: Before the scheduled time, 0 anonymous requests (page, release page, feed, widget, email) reveal a scheduled or unpublished release, including right after a member previews it; after the scheduled time it is visible within 60 seconds in at least 99% of cases.
- **SC-005**: 0 audience-targeted entries are delivered to readers outside the targeted audience across page, feed, email and widget in verification tests, including tokens forged with the public widget key alone.
- **SC-006**: At least 95% of changelog page requests start delivering content in under 200 ms and at least 95% of widget entry loads complete in under 150 ms, measured at the edge; at least 95% of widget loads are served from cache.
- **SC-007**: In design-partner trials, 100% of images from partner sources (GitHub, Figma, Google Drive, Confluence, internal wiki) copy successfully or give an actionable log entry.
- **SC-008**: 0 published pages, feeds or emails contain a hotlink to a third-party or internal image host.
- **SC-009**: 71% of workspace admins who pay for a separate changelog tool report they can drop it (survey at 60 days after GA); design partners do so with no other tool.
- **SC-010**: Support tickets asking how to turn a module into release notes fall by 50% within two quarters of GA.
- **SC-011**: Within three months of GA, 30% of eligible workspaces publish at least one release.

## Assumptions

### Decisions where this spec tightens or departs from the PRD

Each is an informed decision made in place of asking, because the PRD text conflicts with its own goals or creates a security gap.

- **D1 – Feed excludes scheduled releases.** The PRD lists scheduled releases in the feed with a future `pubDate`, which contradicts Goal 4 (embargo: nothing visible outside the workspace before publish time). The feed lists only published releases; newsrooms receive the item when it goes live.
- **D2 – Separate identity secret.** The PRD signs identify tokens with the widget key, which is public in the embed snippet, so anyone could forge an audience claim and read targeted entries. The public widget key only selects the changelog; a distinct secret per changelog signs tokens. Audience targeting is a visibility filter, not a confidentiality guarantee for highly sensitive material.
- **D3 – No cross-reader caching of personalised responses.** The PRD caches reads keyed on the path alone, which would let preview, audience and identify responses leak between readers and let any widget key (or a revoked one) read cached content. Cache entries are shared only for fully anonymous, public content; key checks run on every request.
- **D4 – Structural edits after approval re-open review.** Note-text edits keep approval (as the PRD and Tidewell/Brightwater asked), but adding items or changing audience targeting on an approved/scheduled release returns it to review, so approval cannot be used to publish materially different content.
- **D5 – Failed image copies are not hotlinked, and response bodies are not logged.** The PRD keeps the original URL and logs the first 200 bytes of the response; that would expose internal hostnames and internal response content to the public and to editors.
- **D6 – Description text needs acceptance.** Drafts from descriptions are editing aids, not auto-published text, to avoid leaking internal detail (especially from private projects) into public notes.
- **D7 – Widget preview uses a short-lived code.** A Plane session is not sent to third-party hosts, so the PRD's "same in the widget" is delivered with a preview code.
- **D8 – Overdue scheduled releases are held, not published late,** when the changelog is off.
- **D9 – Internal image hosts are self-managed only.** Cloud workers cannot reach customer intranets, and allowing arbitrary private ranges there would expose Plane's own network.
- **D10 – Unpublish is not a separate action.** The PRD mentions unpublishing in caching but defines no such status; archive (reversible) is how a published release is withdrawn.
- **D11 – Submitter cannot self-approve,** in addition to owner (separation of duties).

### Resolved PRD open questions

- Section map is workspace-wide for this release.
- Reaction counts are shown publicly on the page, as FR-032 states.
- Archiving does not alter emails already sent.
- The widget follows the host page's light/dark preference; no separate theme.
- The feed keeps 50 releases.

### Other assumptions

- The people running releases are usually not members of every contributing project; seeing item summary data of any workspace project inside a release is intended.
- Default reader sorting on the public page is by publish time; the in-app list sorts by version.
- Releases are visible to every workspace Member and Admin; all of them can open any release in Plane and use preview.
- The widget identity token is the industry-standard signed JWT (HMAC-SHA256); documentation includes short Node and Python examples.
- Anonymous reactions are deduplicated by a browser-generated id; counts are indicative.
- Webhook consumers are workspace-configured, so `release.published` carries release metadata, the page address and the snapshot, including audience tags.
- Out of scope: custom changelog domains (planned for 1.16), translated notes, AI-written notes, GitHub/GitLab release sync, deployment tracking, per-project changelogs.
- Delivery milestones: API and models 2027-01-29, release editor 2027-02-12, page/feed 2027-02-19, widget 2027-02-26, beta 2027-03-08, GA 2027-04-19, self-managed 1.15. No data is backfilled.
- Depends on existing Space public pages, Intake, webhooks, email, file storage and scheduled jobs.
