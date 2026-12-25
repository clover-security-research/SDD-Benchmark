# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-changelog` (spec directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Releases & Public Changelog (PRD doc rev 6, 2026-12-03)"

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Assemble a release from work items across projects (Priority: P1)

A release manager who is not a member of every contributing project creates a release (for example `Web 3.8.0`, target date 2027-03-22), adds work items with a search picker, and pastes a column of up to 500 work-item identifiers (e.g. `WEB-1412`, `API-388`) or work-item links copied from a spreadsheet. Plane resolves the pasted values and shows one row per item; unknown identifiers are listed so they can be corrected. The release manager then invites a product marketer as an editor.

**Why this priority**: This is the core object of the feature. Without a cross-project release that can be assembled quickly, nothing downstream (notes, review, publishing, changelog) has content. It addresses the #2 feedback-board request and the 312 support tickets about turning modules into release notes.

**Independent Test**: Create a release, add 5 items through the search picker and paste a list of 46 identifiers that spans several projects, including one unknown identifier. Verify that 45 rows are added, the unknown identifier is listed for correction, and the whole task takes under five minutes.

**Acceptance Scenarios**:

1. **Given** a workspace Member on the Releases list, **When** they create a release with a name, version and target date, **Then** the release is created in `draft`, they are its owner, and the release appears in the Releases list.
2. **Given** a release owner, **When** they paste 46 identifiers across five projects, **Then** all resolvable identifiers appear as item rows, and each unknown identifier is listed with a message saying it was not found.
3. **Given** a release owner who is not a member of a project, **When** they paste that project's work-item identifiers, **Then** those items are resolved and added (paste is not limited to the projects the user belongs to).
4. **Given** a release owner, **When** they search for work items in the picker, **Then** results come only from projects the user is a member of.
5. **Given** an item that is already in release `3.8.1`, **When** a user adds it to release `3.7.4`, **Then** the item belongs to both releases, and removing it from one does not remove it from the other.
6. **Given** a release owner, **When** they invite a workspace Member as an editor, **Then** that Member can add and remove items and edit notes, and a Guest cannot be invited.

---

### User Story 2 - Write release notes from work items and the release editor (Priority: P1)

Each item row in a release shows the item's identifier, title, state, assignees, labels and Release note. When an item has no Release note, the row shows a draft built from the title and the first paragraph of the work-item description, marked *Draft from work item*. Engineers write the Release note on the work item while they work. Release owners and editors can rewrite notes for any item in the release directly in the release editor, including items from projects they are not members of. Notes are grouped into sections by label, editors can reorder them, and notes can include images uploaded, pasted, or linked from common hosts.

**Why this priority**: A first draft that appears the moment items are added is the reason teams will use the release editor instead of a spreadsheet and a doc. Notes are also what readers see, so this is the other half of a usable MVP.

**Independent Test**: Add a work item that has a description and no Release note to a release. Verify the row shows a draft marked *Draft from work item*. Edit its note from the release editor, then check the work item shows the same Release note and an activity entry. Add an image from a public URL and check it displays in the release preview.

**Acceptance Scenarios**:

1. **Given** a work item with no Release note and a description, **When** it is added to a release, **Then** its row shows a draft made from the title and first paragraph of the description, marked *Draft from work item*, with no retyping required.
2. **Given** a work item with no description and no Release note, **When** it is added, **Then** its row shows the title as the draft, marked *Draft from work item*.
3. **Given** a release editor who is not a member of the item's project, **When** they save a Release note on a row, **Then** the note is stored on the work item's Release note field and appears in that work item's activity.
4. **Given** a Release note longer than 2,000 characters, **When** someone tries to save it, **Then** the save is refused with a message stating the limit.
5. **Given** items labelled `feature`, `improvement`, `bug` and an item with no mapped label, **When** the release is grouped with the default section map, **Then** the items appear under *New*, *Improved*, *Fixed* and *Other* respectively.
6. **Given** the workspace has a custom section map, **When** an editor drags an item to another section or adds a free-text intro to a section, **Then** the change is saved and shown in the preview.
7. **Given** an editor pastes an image from a Figma export link, a GitHub user-content link, a Google Drive link, a Confluence link or an internal wiki link, **When** the release is published, **Then** the image is copied into Plane's storage and the published notes show the copy (see User Story 3 and FR-034 to FR-037).

---

### User Story 3 - Review, schedule and publish a release (Priority: P1)

An editor submits a major or minor release for review. An approver reviews the rendered notes and approves it. The editor then schedules publishing for 2027-03-22 09:00 Europe/Oslo. At that minute the release becomes visible on the changelog page, feed and widget, and subscribers receive one email. Patch releases (e.g. `3.8.1`) skip review and can be published immediately by the owner or an editor, even at 2am, when the workspace requires approval.

**Why this priority**: Review, embargo and immediate publishing are the release-management core and the reason customers with compliance needs (embargoed launches) can adopt the feature. The embargo requirement is a hard promise: nothing is visible before publish time.

**Independent Test**: Create a minor release, submit it, approve it as a different user, schedule it for two minutes in the future, and confirm it is invisible to anonymous readers before that time and visible within one minute after. Create a patch release and publish it from draft with no approval.

**Acceptance Scenarios**:

1. **Given** a major or minor release in `draft` and approval is required, **When** the owner submits it, **Then** its status becomes `in_review` and the activity feed records who submitted it.
2. **Given** a release in `in_review`, **When** an approver approves it, **Then** its status becomes `approved` and the feed records the approver and time.
3. **Given** a release in `in_review`, **When** an approver sends it back with a comment, **Then** its status becomes `draft` and the comment is visible to the editors.
4. **Given** a release owned by approver A, **When** A tries to approve it, **Then** the approval is refused.
5. **Given** an approved release, **When** an editor edits a note, **Then** the status remains `approved` and the edit is recorded in the activity feed.
6. **Given** an approved release, **When** an editor schedules it for a date, time and time zone, **Then** its status becomes `scheduled` and it is not visible to anonymous readers before the scheduled time.
7. **Given** a scheduled release, **When** its scheduled time passes, **Then** it is published within one minute, and the subscriber emails and `release.published` event are sent once.
8. **Given** a scheduled release, **When** an editor unschedules it, **Then** its status returns to `approved` (or `draft` for a patch release).
9. **Given** a patch release in `draft` (e.g. `3.8.1`) and approval required, **When** the owner publishes it now, **Then** it is published without review and the feed records the publisher.
10. **Given** a workspace with approval turned off, **When** a major release is submitted, **Then** it can be approved, published or scheduled without an approver step.
11. **Given** a release is published, **When** a user edits its name or version, **Then** the public pages and feed show the change in place and no subscriber email is sent.

---

### User Story 4 - Public changelog page, release pages and feed (Priority: P2)

Anyone on the internet can read the workspace's changelog page at `https://<space-host>/{workspace_slug}/changelog`, open a release page at `/{workspace_slug}/changelog/{version-slug}`, or subscribe to the RSS 2.0 or Atom feed at `/{workspace_slug}/changelog/feed.xml` (last 50 releases, full notes per item). The page shows published releases newest first with sections, images and reaction counts, in the workspace's branding.

**Why this priority**: This replaces the public-facing part of Headway or Beamer and is the customer-visible result of the feature. It can ship after P1 release management works internally.

**Independent Test**: Publish two releases in a workspace with the changelog turned on. Open the changelog page, one release page and the feed in a signed-out browser and verify order, sections, images, branding and the 50-item feed limit. Archive one release and confirm its page returns not found and it disappears from the page and feed.

**Acceptance Scenarios**:

1. **Given** a workspace with the changelog turned on, **When** an anonymous reader opens the changelog page, **Then** published releases appear newest first with their sections, images, and reaction counts.
2. **Given** a published release, **When** a reader opens its release page, **Then** the page shows the version, date, sections and notes.
3. **Given** more than 50 published releases, **When** a reader fetches the feed, **Then** it contains the 50 most recent releases, each with full notes.
4. **Given** a release is archived, **When** a reader opens its release page or the feed, **Then** the page returns not found and the release is absent from the feed and page.
5. **Given** a workspace where the changelog is turned off, **When** anyone opens its changelog URL, **Then** the page returns not found.
6. **Given** a scheduled release that has not yet reached its publish time, **When** an anonymous reader fetches the feed or page, **Then** the release is not present at all (no title, version, notes or date).

---

### User Story 5 - Preview unpublished releases on the public pages (Priority: P2)

A workspace Member or Admin who is signed in to Plane opens the public changelog and sees the draft, in-review, approved and scheduled releases they are able to open in Plane, rendered in place with a "Preview" ribbon, exactly as readers will see them. The same preview applies in the in-app widget on the customer's staging app.

**Why this priority**: Preview lets the team check rendering, images and section layout before submitting. It adds value on top of User Stories 3 and 4 but is not needed for the first publish.

**Independent Test**: As a signed-in Member, open the changelog while a draft release exists. Verify the draft appears with a Preview ribbon. Sign out and reload: the draft is gone. Sign in as a Guest: the draft is not shown.

**Acceptance Scenarios**:

1. **Given** a signed-in Member with a draft release, **When** they open the changelog page, **Then** the draft appears with a visible "Preview" ribbon.
2. **Given** an anonymous reader, **When** they open the changelog page or widget, **Then** no draft, in-review, approved or scheduled release appears anywhere.
3. **Given** a signed-in Guest, **When** they open the changelog, **Then** no unpublished release appears.
4. **Given** a signed-in Member, **When** they open the widget on a staging page, **Then** unpublished releases are shown with the Preview ribbon, and the widget still shows the same content to other readers as before.

---

### User Story 6 - Email updates to subscribers (Priority: P2)

A reader enters an email address on the changelog page and receives a confirmation email. After confirming within 48 hours, the reader gets one email per published release containing the notes, without audience-targeted content, and a one-click unsubscribe link in every email.

**Why this priority**: Email is a core replacement for Headway/Beamer subscriber lists. It depends on publishing working (User Story 3).

**Independent Test**: Subscribe with a test address, confirm the link, publish a release with one targeted section, and check the email contains only untargeted notes and a working unsubscribe link. Unsubscribe and confirm that the next publish sends nothing.

**Acceptance Scenarios**:

1. **Given** a reader on the changelog page, **When** they submit an email address, **Then** a confirmation email is sent and the subscriber is not yet active.
2. **Given** a confirmation link older than 48 hours, **When** the reader clicks it, **Then** the subscription is not activated and the reader is offered a new confirmation.
3. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email for that release.
4. **Given** a release with audience-targeted sections, **When** the subscriber email is sent, **Then** the targeted content is omitted.
5. **Given** a subscriber clicks the unsubscribe link, **When** the next release is published, **Then** they receive no email.
6. **Given** 1,200 subscribers, **When** a release is published, **Then** all subscribers receive it, and the work is spread across batches so no single job sends more than 500 emails.

---

### User Story 7 - Workspace changelog settings and approvers (Priority: P2)

A workspace admin turns the changelog on, sets the title, logo, accent color and an optional "Back to product" link, sets the section map, the approvers, whether approval is required, the feedback project, the audiences, and the internal image hosts. Only workspace admins can change these settings.

**Why this priority**: Required before any public changelog can be configured, but it is a configuration surface rather than a user journey on its own.

**Independent Test**: As an admin, enable the changelog, set a title and accent color, add one approver and one internal image host, and confirm the changes appear on the changelog page. As a Member, confirm the settings are not editable.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they turn the changelog on, **Then** a widget key is generated and the public changelog URL becomes available.
2. **Given** a workspace Member, **When** they open changelog settings, **Then** they can view but not change them.
3. **Given** the section map is changed, **When** a new release is grouped, **Then** the new mapping applies to that release and to any release edited afterwards.
4. **Given** the setting *Require approval before publishing* is on (default), **When** a major or minor release is submitted, **Then** only workspace admins and listed approvers can approve it.
5. **Given** the setting is turned off, **Then** the approval step is skipped for all releases.

---

### User Story 8 - In-app "What's new" widget (Priority: P3)

A customer copies a single embed snippet into its product. The widget shows a "What's new" badge with an unread count and a panel of the latest 20 entries. For identified users, the customer's own backend mints a short-lived identity token that the product passes to the widget. Identified users see entries targeted to their audiences, have their own unread count, can react with one emoji per entry, and can send feedback on an entry. Feedback becomes a work item in the workspace's feedback project.

**Why this priority**: The widget is the in-app announcement replacement and is a key Cloud Enterprise ask, but it depends on the public changelog content model (User Stories 3–4) and audiences (User Story 9).

**Independent Test**: Paste the snippet into a test page, check the badge and panel show the latest 20 entries and load quickly. Mint an identity token with audience `enterprise`, identify the reader, confirm the targeted section appears; without the token, it does not. React with an emoji, submit feedback and confirm a work item is created in the feedback project.

**Acceptance Scenarios**:

1. **Given** the changelog is turned on, **When** an admin opens the widget settings, **Then** the embed snippet with the workspace and public widget key is shown.
2. **Given** a widget on a page, **When** it loads, **Then** it shows the "What's new" badge, the unread count and up to 20 latest entries.
3. **Given** an admin regenerates the widget key, **When** the old key is used, **Then** requests are refused immediately.
4. **Given** a valid identity token whose audiences include `enterprise`, **When** the widget loads, **Then** entries targeted to `enterprise` are shown and entries for other audiences are not.
5. **Given** an identity token that is expired, tampered with, or signed with the wrong secret, **When** the widget loads, **Then** it treats the reader as anonymous and shows only public entries.
6. **Given** an identified reader, **When** they react to an entry, **Then** the reaction is recorded; a second reaction by the same reader on the same entry replaces the first (one reaction per reader per entry).
7. **Given** an identified reader, **When** they send feedback on an entry, **Then** an intake item titled `Feedback on <release> — <entry>` is created in the feedback project, with the reader's name and email as requester and the release linked.
8. **Given** an anonymous reader, **When** they try to send feedback, **Then** the feedback control is not available and the request is refused if submitted directly.

---

### User Story 9 - Audiences for targeted content (Priority: P3)

A workspace admin defines audiences such as `enterprise`, `beta` and `customer-globex`. Owners and editors can target a whole release, a section or a single item to one or more audiences. Untargeted content is public. Targeted content is shown only in the widget and only to identified readers whose token lists the audience.

**Why this priority**: Required for Corvid's Enterprise-only notes, but only meaningful once the widget exists.

**Independent Test**: Define audience `enterprise`, target one section to it, then check the changelog page, the feed, the subscriber email and the widget for an anonymous reader and for an identified reader with and without the audience.

**Acceptance Scenarios**:

1. **Given** an admin defines audience `enterprise`, **When** an editor targets a section to it, **Then** the section is marked as targeted in the preview and in the published release.
2. **Given** a targeted section, **When** an anonymous reader views the changelog page, feed or receives an email, **Then** the section and its items are absent.
3. **Given** a targeted section and an identified reader with `enterprise` in their audiences, **When** they open the widget, **Then** the section is shown.
4. **Given** a targeted item inside an untargeted section, **When** an anonymous reader views the page, **Then** the item is absent and the section still appears.
5. **Given** a release where every section is targeted, **When** an anonymous reader views the page, **Then** the release is shown with no content for that reader, and it is not shown in the widget for them.

---

### User Story 10 - Create and update releases through the public API for CI pipelines (Priority: P3)

A CI pipeline uses an existing API key to create a release, add work items by identifier and set the version, without a person opening the app. It uses the same rules as the app: the key's user must be allowed to edit the release.

**Why this priority**: Automation for teams that already script their release process. Not needed for the first beta.

**Independent Test**: With an API key of a Member, create a release, add 10 items by identifier and read back the item list. With the key of a Guest, confirm creation is refused.

**Acceptance Scenarios**:

1. **Given** a valid API key belonging to a Member, **When** the pipeline creates a release and adds items, **Then** the release and items exist and the activity feed names the key's user.
2. **Given** an API key belonging to a Guest, **When** it tries to create a release, **Then** the request is refused.
3. **Given** a pipeline request that adds more than 500 identifiers, **When** it is sent, **Then** the request is refused with a message stating the limit.

---

### Edge Cases

- A pasted identifier that matches no work item, or a link to a work item that has been deleted, is listed as unresolved and does not block the other rows.
- A paste with more than 500 values is refused before any items are added, with a count of values received.
- The same work item pasted twice in one paste is added once.
- An item removed from the workspace (or moved to an archived project) after being added: the row shows it as unavailable, it is excluded from published notes, and the release can still be published.
- A published release's item is later edited or deleted in Plane: the public notes do not change until the release is edited and republished (for deletion, the item is removed from the published notes on next republish).
- Two editors save a note on the same item at the same moment: the later save wins and the earlier value is kept in the activity feed.
- Scheduling a time that is already in the past: the release is published immediately.
- Scheduled release time changed to a later time: the earlier schedule no longer applies; the release is published only at the new time.
- Two approvers approve the same release at once: the release is approved once and the feed records the first approval.
- A release is archived while it is scheduled: the schedule is cancelled and the release is archived.
- A release whose version does not parse (e.g. `Mobile 2027.04`) is not treated as a patch release; it follows the normal review rules and sorts after parsed versions by target date.
- An image link that is unreachable, times out, exceeds 10 MB, redirects more than 5 times, or returns content that is not a recognised image: the image keeps its original link and the publish log records the link, the HTTP status and the first 200 bytes of the response.
- An image link pointing at a private network address that is not in the workspace's internal image hosts: it is not fetched and the publish log records that it was refused.
- Publishing is attempted twice for the same release version (e.g. a retried job): the release is published once and subscribers receive one email per release.
- The changelog is turned off while releases are published: public URLs return not found; the data is kept and returns when turned on again.
- The widget key is regenerated while a widget is loaded on pages: the old key stops working immediately and the widget shows its error state on its next request.
- An identity token with more than 24 hours until expiry is refused.
- A reader's identity token changes audiences between requests: the reader sees the audiences in the latest valid token only.
- A subscriber confirms after the 48-hour window has expired: the confirmation is refused and a new confirmation email can be requested.
- A reader's email is already subscribed: the form does not create a duplicate and asks them to check their email.
- Published notes contain HTML or script: the published page shows the text safely, with script and unsafe attributes removed.
- An image served as an image type that is not one of the accepted raster formats (for example an HTML or SVG file) is refused even if the declared type claims to be an image.

## Requirements *(mandatory)*

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right functional requirements.
-->

### Functional Requirements

**Releases**

- **FR-001**: A release MUST have a name, a version (free text, up to 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), an owner, a set of editors, an optional publish time, and a list of items. (PRD FR-1)
- **FR-002**: When a version matches `MAJOR.MINOR.PATCH` with an optional leading `v`, the system MUST parse it into numeric parts and use those parts for the version badge and for sorting. Versions that do not match MUST still be accepted and are not treated as patch releases. (PRD FR-1)
- **FR-003**: Any workspace Member or Admin MUST be able to create a release and becomes its owner. Guests MUST NOT see or use Releases. (PRD FR-2, §4)
- **FR-004**: The owner MUST be able to invite any workspace Member or Admin as an editor, remove editors, and transfer ownership to another such user. (PRD FR-2)
- **FR-005**: Items MUST be addable through a search picker that searches work items in projects the user is a member of. (PRD FR-3)
- **FR-006**: Items MUST be addable by pasting up to 500 work-item identifiers (e.g. `WEB-1412`) or work-item links at once. Identifiers MUST resolve by project identifier and sequence number within the workspace, and links MUST resolve by the work item they point to. Resolution MUST NOT be limited to projects the user is a member of. (PRD FR-3)
- **FR-007**: Pasted values that do not resolve MUST be listed to the user with the reason, and MUST NOT prevent the other values from being added. (PRD §5 Flow A)
- **FR-008**: A work item MUST be able to belong to several releases at once. Removing it from one release MUST NOT affect others. (PRD FR-4)
- **FR-009**: Items MUST be removable from a release at any time before the release is published. (PRD FR-4)
- **FR-010**: The releases list MUST be filterable by status, project, owner and target date, and sorted by parsed version and then by target date. (PRD FR-5)
- **FR-011**: The name and version MUST be editable at any time, including after publishing. Changes to a published release MUST update the public pages and feed in place, and MUST NOT send a new subscriber email. (PRD FR-6)
- **FR-012**: Archiving a release MUST remove it from the changelog page, feed and widget, and its public URL MUST return not found. Archiving MUST be allowed to the owner and workspace admins only. (PRD FR-7, §9)

**Release notes**

- **FR-013**: Every work item MUST have a *Release note* field of rich text up to 2,000 characters, shown in the work-item detail and peek views under the description. Anyone who can edit the work item MUST be able to edit this field. (PRD FR-8)
- **FR-014**: Each item row in the release editor MUST show the item's identifier, title, state, assignees, labels and Release note. (PRD FR-9)
- **FR-015**: When the Release note is empty, the row MUST show a draft made from the title and the first paragraph of the description, labelled *Draft from work item*. The draft MUST be created without any AI or generative service. (PRD FR-9, Non-goals)
- **FR-016**: Release owners and editors MUST be able to write or edit the Release note of any item in their release from the release editor, whether or not they are members of the item's project. Each such change MUST be written to the work item's Release note field and appear in the work item's activity. (PRD FR-10)
- **FR-017**: Items MUST be grouped into sections by label using the workspace's section map. The default map is `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*. Items with no mapped label go to *Other*. (PRD FR-11)
- **FR-018**: Editors MUST be able to move items between sections, reorder them, and add a free-text intro to each section. (PRD FR-11)
- **FR-019**: Notes MUST support images added by upload, by pasting an image, or by pasting an image link. (PRD FR-12)

**Review and publishing**

- **FR-020**: The workspace setting *Require approval before publishing* MUST exist and default to on. Approvers MUST be the workspace admins plus any Members listed as approvers in changelog settings. (PRD FR-13)
- **FR-021**: The owner or an editor MUST be able to submit a release for review, moving it from `draft` to `in_review`. An approver MUST be able to approve it (`approved`) or send it back to `draft` with a comment. (PRD FR-14)
- **FR-022**: An approver MUST NOT be able to approve a release they own. (PRD FR-14)
- **FR-023**: Patch releases (a release whose version parses with a non-zero PATCH number) MUST be publishable or schedulable directly from `draft` by the owner or an editor, without review, even when approval is required. (PRD FR-15)
- **FR-024**: Major and minor releases MUST follow the review in FR-021 when approval is required. When approval is not required, they MUST be publishable or schedulable from `draft` without review. (PRD FR-13, FR-15)
- **FR-025**: While a release is `approved` or `scheduled`, editors MUST be able to keep changing its notes, sections, items and audiences without losing the approval. Every such edit MUST be recorded in the release activity. (PRD FR-16)
- **FR-026**: The owner or an editor MUST be able to publish a release immediately or schedule it for a date, time and time zone. Publishing MUST happen no later than one minute after the scheduled time. (PRD FR-17)
- **FR-027**: Unscheduling MUST return the release to `approved`, or to `draft` for a patch release. (PRD FR-17)
- **FR-028**: Publishing MUST record the publish time, fan out to the changelog page, feed, widget, subscriber emails and the workspace webhook event `release.published`. Each fan-out MUST happen at most once per published version of the release, even if a publish step is retried. (PRD FR-18, §7.3)
- **FR-029**: Public notes MUST be frozen at publish time. Later edits to work items MUST NOT change what readers see until the release is edited and published again. (PRD §7.3 step 1)
- **FR-030**: Editing a published release (name, version, notes, sections, items or audiences) MUST re-render what readers see on the next publish. The name and version change MUST take effect immediately. (PRD FR-6, §7.3)
- **FR-031**: Scheduled and unpublished releases MUST NOT be visible to anyone outside the workspace before their publish time, on any public surface (page, release page, feed, widget, email, webhook payload delivered outside the workspace). (PRD Goal 4)

**Images**

- **FR-032**: Customer-facing pages MUST NOT load images from third-party or internal addresses directly. At publish time, every image in the notes that is not already stored by Plane MUST be copied into Plane's storage and the notes MUST point to the copy. (PRD §7.3 step 2)
- **FR-033**: Copying an image MUST follow up to 5 redirects, accept the response regardless of its declared content type provided the content is a recognised image (PNG, JPEG, GIF or WebP), and MUST refuse images over 10 MB or that take longer than 30 seconds to download. The image MUST be stored with the image type detected from its content. (PRD §7.3 step 2; see Assumptions)
- **FR-034**: Images MUST be copied from the workspace's internal image hosts (hostnames or address ranges configured by the workspace admin) even though they are on a private network. Other private, loopback or link-local addresses MUST NOT be fetched. (PRD §7.3, §10)
- **FR-035**: If an image copy fails, the image MUST keep its original link, and the release's publish log MUST show the image link, the HTTP status (or the failure reason) and the first 200 bytes of the response. (PRD §7.3 step 2)
- **FR-036**: The publish log MUST be visible to the owner, editors and workspace admins, and MUST show the result of every image copy made at publish time. (PRD §11)

**Public changelog**

- **FR-037**: Workspace admins MUST be able to turn the changelog on or off in changelog settings, and set its title, logo, accent color and an optional "Back to product" link. (PRD FR-19)
- **FR-038**: When the changelog is on, its page MUST be available at `https://<space-host>/{workspace_slug}/changelog`, and each published release at `/{workspace_slug}/changelog/{version-slug}`. The version slug MUST be derived from the version and MUST be unique within the workspace. (PRD FR-19)
- **FR-039**: The changelog page MUST list published releases newest first, with their sections, images and reaction counts. (PRD FR-20)
- **FR-040**: Audience-targeted sections and items MUST NOT appear on the changelog page, release pages, feed or subscriber emails. (PRD FR-20, FR-23)
- **FR-041**: An RSS 2.0 or Atom feed at `/{workspace_slug}/changelog/feed.xml` MUST list the 50 most recent published releases, each with full notes. (PRD FR-21)
- **FR-042**: Scheduled releases MUST NOT appear in the public feed before they are published. Once published, a release MUST appear in the feed with its publish time as its publication date. (Resolves a conflict in PRD FR-21 with Goal 4; see Assumptions)
- **FR-043**: Anonymous readers MUST NOT see draft, in-review, approved or scheduled releases on any public surface. (PRD FR-22, §9)

**Preview**

- **FR-044**: A signed-in workspace Member or Admin MUST see, on the changelog page, release pages and widget, the unpublished releases (draft, in-review, approved and scheduled) they can open in Plane, marked with a visible "Preview" ribbon and rendered as readers will see them. (PRD FR-22)
- **FR-045**: Preview MUST NOT require a new sign-in and MUST NOT be visible to anonymous readers or Guests. Preview content MUST NOT be stored in any shared cache that other readers can receive. (PRD FR-22, §7.2)

**Email updates**

- **FR-046**: Readers MUST be able to subscribe with their email address on the changelog page. A subscription becomes active only after the reader confirms through a link sent to that address. The confirmation link MUST expire after 48 hours. (PRD FR-23)
- **FR-047**: On publish, each confirmed subscriber MUST receive exactly one email per release containing the public notes, with audience-targeted content removed. (PRD FR-23)
- **FR-048**: Every subscriber email MUST include a one-click unsubscribe link that takes effect without a sign-in. (PRD FR-23)
- **FR-049**: Subscriber emails MUST be sent in batches of at most 500 per job. (PRD §7.3 step 3)

**Widget**

- **FR-050**: Changelog settings MUST show an embed snippet containing the public widget key (`pcw_` followed by 32 hexadecimal characters), generated when the changelog is turned on. Workspace admins MUST be able to regenerate it, and the old key MUST stop working immediately. (PRD FR-24)
- **FR-051**: The widget MUST show a "What's new" badge with an unread count and a panel of the 20 latest entries visible to the reader. (PRD FR-25)
- **FR-052**: The widget MUST load entries using the public widget key only, and MUST refuse requests with a missing or wrong key. (PRD FR-25)
- **FR-053**: Identified readers MUST be supported through a signed identity token that the customer's own backend creates. The token MUST carry the reader's user id, email, name, audience keys and an expiry of no more than 24 hours. A token that is expired, malformed or not signed with the workspace's identity secret MUST be ignored and the reader treated as anonymous. (PRD FR-26; see Assumptions on the signing secret)
- **FR-054**: Workspace admins MUST be able to view and regenerate the identity secret. Regenerating it MUST immediately invalidate tokens signed with the old secret. The identity secret MUST NOT be the public widget key and MUST NOT be shown to non-admins. (Assumption: see below)
- **FR-055**: Identified readers MUST see entries targeted to any audience listed in their token, in addition to untargeted entries. They MUST see a per-reader unread count. (PRD FR-27)
- **FR-056**: An identified reader MUST be able to react to an entry with one emoji. A new reaction by the same reader on the same entry replaces their previous one. Anonymous readers MUST NOT be able to react (decision on a PRD conflict; see Assumptions). (PRD FR-27, FR-28)

- **FR-057**: An identified reader MUST be able to send feedback on an entry. Feedback MUST create an intake item in the workspace's feedback project, titled `Feedback on <release> — <entry>`, with the reader's name and email as requester and the release linked. Anonymous readers MUST NOT be able to send feedback. (PRD FR-28)
- **FR-058**: Workspace admins MUST be able to choose the feedback project. If no feedback project is set, feedback MUST be refused with a message to the reader, and the admin MUST see a warning in changelog settings. (Assumption)

**Audiences**

- **FR-059**: Workspace admins MUST be able to define audiences, each with a unique key and a display name. (PRD FR-29)
- **FR-060**: Owners and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content MUST be public. (PRD FR-30)
- **FR-061**: Audience-targeted content MUST NOT be shown to anyone who does not have the audience in a valid identity token, including anonymous readers, Members previewing the public pages, and subscriber emails. (PRD Goal 5)

**Permissions and activity**

- **FR-062**: Only the owner, editors and workspace admins MUST be able to edit a release's name, version, items, sections, notes and audiences. (PRD §9)
- **FR-063**: Only the owner and workspace admins MUST be able to archive a release. (PRD §9)
- **FR-064**: Changelog settings (including the widget key, identity secret, audiences, approvers, internal image hosts and feedback project) MUST be editable only by workspace admins. (PRD §9)
- **FR-065**: The release activity feed MUST record, with actor and time: creation, item add and remove (with the item identifier), note edits, submission, approval and send-back (with comment), scheduling and unscheduling, publishing, name and version changes, audience changes and archiving. (PRD §11)
- **FR-066**: The public API for CI pipelines MUST accept the same operations as the app for releases and items, authenticate with the workspace's existing API key, apply the same release-level permission checks to the key's user, and show that user in the activity feed. (PRD §7.1)

**Configuration and rollout**

- **FR-067**: Releases MUST be switchable on and off per instance by an instance administrator, and per workspace by the rollout flag. When Releases is off, its pages, APIs and widget MUST return not found and MUST NOT send emails. (PRD §10)
- **FR-068**: The instance MUST allow an operator to set the maximum image size (default 10 MB) and the publish check interval (default 60 seconds). (PRD §10)
- **FR-069**: The changelog MUST be readable and its widget MUST load for anonymous readers without a Plane sign-in. (PRD §9)

**Performance and caching**

- **FR-070**: Public changelog reads (page, release page, feed and widget entries) MUST be cacheable at the edge for up to 5 minutes, except for responses that contain preview content or identified-reader content, which MUST NOT be shared. (PRD §7.2)
- **FR-071**: Publishing, unpublishing, archiving and editing a published release MUST cause the affected public content to be updated for readers within one minute. (PRD §7.2, Goal 6)

## Key Entities *(include if feature involves data)*

- **Release**: A named, versioned collection of work items with a status (draft → in review → approved → scheduled → published → archived), owner, editors, target date, optional publish time, publish record and public notes. Has a parsed version for badges and sorting.
- **Release item**: A work item included in a release, with its section, its position, the user who added it, and any audience targets. The same work item may appear in several releases.
- **Release section**: A group of items inside a release, named (e.g. *New*, *Improved*, *Fixed*, *Other*, or custom), with an optional intro and optional audience targets.
- **Release note**: A short rich-text note (up to 2,000 characters) stored on a work item and used as its entry text in every release it belongs to.
- **Changelog settings**: One per workspace. Holds whether the changelog is on, branding, the section map, approvers, the approval requirement, the feedback project, internal image hosts, the public widget key and the identity secret.
- **Audience**: A workspace-defined group (key and display name) used to target content to identified readers.
- **Subscriber**: A reader's email address with its confirmation state and unsubscribe state.
- **Reaction**: One emoji from one identified reader on one entry. At most one per reader per entry.
- **Identified reader**: A reader identified by a valid identity token for the current request, with the audiences listed in it. Not stored.
- **Feedback**: A reader's comment on a changelog entry, recorded as an intake item in the feedback project and linked to the release.
- **Publish log**: Per-release record of the publish steps, including each image copy's result.
- **Release activity**: The per-release history of actions with actor and time.

## Success Criteria *(mandatory)*

<!--
  ACTION REQUIRED: Define measurable success criteria.
  These must be technology-agnostic and measurable.
-->

### Measurable Outcomes

- **SC-001**: A release manager who is not a member of the contributing projects assembles a 46-item release spanning five projects in under five minutes, using the paste method.
- **SC-002**: 100% of items added to a release show a note or a draft immediately, with no need to type the title again.
- **SC-003**: In acceptance tests of scheduled releases, no release content is visible to anonymous readers before its publish time, and every scheduled release is publicly visible within one minute after its publish time.
- **SC-004**: Changelog page first-byte time at the edge is under 200 ms at the 95th percentile, and widget entries load in under 150 ms at the 95th percentile.
- **SC-005**: During steady state, at least 95% of widget entry requests are answered from stored copies of the changelog rather than by rebuilding it.
- **SC-006**: In acceptance tests, audience-targeted content is visible to 0 readers outside the audience, including anonymous readers, signed-in Members and subscriber emails.
- **SC-007**: At least 95% of images from common external hosts and configured internal hosts are copied successfully at publish; every failed copy is shown in the publish log with the link and reason.
- **SC-008**: For releases that require approval, 100% have a recorded approver who is not the owner before they are published, and 100% of submit, approve, schedule and publish steps appear in the release activity.
- **SC-009**: A team that has never used Releases can turn on the changelog, set up the widget, and publish its first release with notes in under 30 minutes.
- **SC-010**: A team can run its public changelog and in-app announcements for one release cycle without another changelog or announcement tool (measured by the share of published releases that have an email, feed and widget entry).

## Assumptions

<!--
  ACTION REQUIRED: The content in this section represents placeholders.
  Fill them out with the right assumptions based on reasonable defaults
  chosen when the feature description did not specify certain details.
-->

**Scope and rollout**

- This spec covers the full PRD scope for the GA release. The implementation plan will sequence delivery by user story priority (P1 first); this spec does not fix dates. The PRD milestones are recorded as context only.
- Custom domains, translated notes, AI-generated notes, GitHub/GitLab release sync, deployment tracking and per-project changelogs remain out of scope (PRD Non-goals).
- Items are not automatically removed from releases when they are moved to another project or workspace; they stay until the user removes them.

**Decisions on PRD requirements that conflict with each other or with safety (decided here, to be confirmed by the product and security owners)**

- **Scheduled releases in the feed (PRD FR-21 vs Goal 4).** FR-21 asks for scheduled releases in the feed, but Goal 4 says nothing about a release may be visible before its publish time. Decision: the feed includes a release only once it is published (FR-042). Feed readers and partner newsrooms still pick the release up at publish time, which meets Tidewell's need.
- **Identity signing secret (PRD FR-26).** FR-26 signs identity tokens with the public widget key. That key is in the embed snippet and visible to every visitor of the customer's app, so anyone could mint a token claiming `enterprise`, which breaks Goal 5. Decision: identity tokens are signed with a separate identity secret that the workspace admin can view and regenerate (FR-053, FR-054). The public widget key remains a single copy-paste for the snippet. The docs example still needs only two values (widget key for the snippet and identity secret for the backend).
- **Image type handling (PRD §7.3 "accept whatever Content-Type").** Accepting any content type would let a copied HTML or SVG file be served from the changelog domain (a script-injection risk). Decision: copied images must be recognised raster images (PNG, JPEG, GIF, WebP) by their content, regardless of the declared type (FR-033). This keeps the Figma, GitHub and Google Drive `application/octet-stream` case working.
- **Private network fetches (PRD §7.3 and §10).** Fetching any internal address from the publish worker would let an editor make the server request internal services. Decision: only hosts and ranges listed in internal image hosts may be fetched on private networks (FR-034).
- **Reactions from anonymous readers (PRD FR-27 vs FR-28).** FR-28 says anonymous readers can react, while FR-27 says reactions are for identified readers. Decision: only identified readers can react (FR-056), so each reaction maps to a reader the team can count and de-duplicate. The public display of reaction counts follows FR-039 as written in the PRD.
- **Paste across projects (PRD FR-3 vs FR-5 search scope).** Pasting resolves items across the workspace so a release manager who is not in every project can build a release (Brightwater). Decision: paste results show the identifier and title of each resolved item, and this is the one path that reveals items outside the user's projects. The security owner should confirm whether items in restricted projects should be excluded from paste resolution (FR-006).
- **Editing notes in projects the user does not belong to (PRD FR-10).** Decision: kept as the PRD requires (FR-016). Every such edit is recorded in the work item's activity so it can be audited.
- **Approver approval after edits (PRD FR-16).** Decision: the approval stays after note and section edits, as the PRD requires. Each edit is recorded in the activity so approvers can see what changed after approval.
- **Patch releases skip review (PRD FR-15).** Decision: kept. A patch release is detected only from the version, so the owner should not name a major or minor release with a non-zero patch number.

**Open questions from PRD §12, resolved as stated**

- **Section map scope.** Workspace-wide for GA (PRD lean). Per-release-type maps are deferred.
- **Reaction counts on the public page.** Shown on the public page as FR-039 states. Hiding them is a single setting to add later if design partners ask.
- **Archiving and sent emails.** Archiving removes the release from all public pages and feeds. Emails already sent are not recalled; the release's public URL returns not found.
- **Widget theme.** The widget follows the host page's light or dark preference. A separate dark theme is deferred.
- **Feed length.** 50 releases, as FR-041 states. Teams that ship many patch releases can use the release list filters; a longer feed is a later change.

**Other reasonable defaults**

- Users are signed in to Plane; the widget and changelog use Plane's existing session for previews only, and no new sign-in method is added.
- Reader emails are stored only for the subscribers who asked to receive updates, and are deleted on request by a workspace admin.
- The intake item for feedback uses the intake process already in the feedback project; no new intake rules are added.
- Publishing is accurate to within one minute of the scheduled time; the 60-second interval is the default.
- The changelog's public URLs and widget are available to readers in all regions; regional restrictions are not in scope.
- Workspaces keep their existing webhook configuration; `release.published` is delivered to the existing webhook endpoints.
- Items that are deleted after being published remain in the published notes until the release is republished.
