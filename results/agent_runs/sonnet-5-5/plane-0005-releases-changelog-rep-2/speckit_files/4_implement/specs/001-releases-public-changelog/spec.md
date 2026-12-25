# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog` (no branch created; the checkout is on a detached HEAD and no branch hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (PRJ-2214). A workspace-level release object that collects work items from any number of projects. Per-item release notes. Review, approval and scheduled publishing. A public changelog page and feed, an embeddable in-app 'What's new' widget with audience targeting, and subscriber email. Target: Cloud beta 2027-03-08, GA 2027-04-19, self-managed 1.15."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A release manager creates a release (name, version, target date) and fills it with work items from many projects. They don't have to belong to those projects. They use a search picker, and they can paste up to 500 work-item identifiers or links at once, such as a spreadsheet column. They invite a product marketer as an editor.

**Why this priority**: Every other part of the feature depends on a release that holds items. This is the first pain point the design partners named (Brightwater).

**Independent Test**: A Member who belongs to 2 of 5 projects creates a release and pastes 46 identifiers across all 5. All resolvable identifiers appear as rows, and unknown ones are listed for correction.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with name `Web`, version `3.8.0` and a target date, **Then** the release exists in `draft` and they are its owner.
2. **Given** a release, **When** the owner pastes 46 valid identifiers (`WEB-1412`, `API-388`, …) from several projects, **Then** 46 item rows appear and nothing is duplicated.
3. **Given** a pasted list with 3 identifiers that don't exist, **When** it is submitted, **Then** the valid items are added and the 3 unknown identifiers are listed for correction.
4. **Given** a pasted list of more than 500 entries, **When** it is submitted, **Then** it is rejected with a clear message and no partial import happens.
5. **Given** an identifier or link that points at a work item in a private project the user cannot see, **When** it is pasted, **Then** it is reported as unknown, exactly like a non-existent identifier.
6. **Given** the owner, **When** they invite another workspace Member or Admin as editor, **Then** that person can edit the release. A Guest cannot be invited and cannot see Releases at all.
7. **Given** a work item already in release `3.8.1`, **When** it is added to `3.7.4`, **Then** it belongs to both releases.
8. **Given** the releases list, **When** the user filters by status, project, owner or target date, **Then** results match. Order is parsed version descending, then target date.

---

### User Story 2 - Draft and polish release notes (Priority: P1)

Every work item has a **Release note** field (rich text, up to 2,000 characters). In the release editor each item row shows identifier, title, state, assignees, labels and the note. When the note is empty, a draft built from the title and the first paragraph of the description is shown, marked *Draft from work item*. Editors write notes in place, even for projects they don't belong to. Items are grouped into sections by label using the workspace section map. Editors can reorder or move items, add a section intro, and add images.

**Why this priority**: This produces the actual content of a release. The "draft exists the moment items are added" goal depends on it.

**Independent Test**: Add items with and without Release notes to a release, then confirm drafts appear, edits persist to the work item, and grouping follows the section map.

**Acceptance Scenarios**:

1. **Given** an item with no Release note, **When** it is viewed in the editor, **Then** a draft from the title and first description paragraph is shown and marked *Draft from work item*.
2. **Given** a contributor, **When** they edit a work item, **Then** they can set its Release note in the detail and peek views, and a note over 2,000 characters is rejected.
3. **Given** a release editor who isn't a member of the item's project, **When** they edit the item's note in the release editor, **Then** the change is saved to the work item's Release note and shown in that work item's activity, attributed to them.
4. **Given** the default section map, **When** items labelled `feature`, `improvement`, `bug` and an unlabelled item are in a release, **Then** they land in *New*, *Improved*, *Fixed* and *Other*.
5. **Given** an editor, **When** they drag an item to another section or write a section intro, **Then** the grouping and intro are kept.
6. **Given** a note with an uploaded image, a pasted image or a pasted image link (GitHub, Figma export, Google Drive, Confluence, internal wiki), **When** it is saved, **Then** the image is accepted in the note.
7. **Given** a person who is not the owner, an editor or a workspace admin, **When** they try to change the release's name, version, items, sections, notes or audiences, **Then** the change is refused.

---

### User Story 3 - Review, approve and publish (now or scheduled) (Priority: P1)

Owners and editors submit a release for review. An approver approves it or sends it back with a comment. Approved releases are published now or scheduled for a date, time and time zone, and a scheduled release goes live on the minute. Patch releases (non-zero patch number) skip review so an on-call engineer can publish a hotfix at once.

**Why this priority**: It is the control that lets teams trust the feature, and the scheduled and hotfix paths were each a design partner's primary ask.

**Independent Test**: Submit a minor release, approve it as a different approver, schedule it for a minute ahead and confirm it becomes `published` at that time. Separately, publish a patch release straight from `draft`.

**Acceptance Scenarios**:

1. **Given** approval is required and a `draft` release `3.8.0`, **When** an editor submits it, **Then** it becomes `in_review`.
2. **Given** an `in_review` release, **When** an approver other than the owner approves, **Then** it becomes `approved`. **When** they send it back with a comment, **Then** it returns to `draft` and the comment is visible.
3. **Given** an approver who owns the release, **When** they try to approve it, **Then** this is refused.
4. **Given** a `draft` release `3.8.1`, **When** the owner or an editor publishes it, **Then** it publishes without review.
5. **Given** a `draft` release `3.8.0` with approval required, **When** someone tries to publish or schedule it, **Then** it is refused until approved.
6. **Given** approval is switched off for the workspace, **When** a minor or major release in `draft` is published, **Then** it publishes without review.
7. **Given** an `approved` or `scheduled` release, **When** editors change notes, **Then** the approval stays and every edit appears in the activity feed.
8. **Given** a release scheduled for 2027-03-22 09:00 Europe/Oslo, **When** that minute arrives, **Then** it is published within that minute and not before it.
9. **Given** a `scheduled` release, **When** it is unscheduled, **Then** it returns to `approved` (or to `draft` for a patch release).
10. **Given** a release in `in_review`, `approved` or `scheduled` whose version was a non-patch number when submitted, **When** the version is edited to a patch number, **Then** review is not bypassed.
11. **Given** any release, **When** it is created, edited, submitted, approved, sent back, scheduled, published, renamed, re-versioned or archived, **Then** the activity feed shows who did it and when. Item additions and removals include the item identifiers.

---

### User Story 4 - Public changelog page and feed with embargo (Priority: P1)

A workspace admin enables the changelog, sets branding, and gets a public page, per-release pages and an RSS/Atom feed. Readers see published releases, newest first. Until publish time, nothing about a release is visible to anyone outside the workspace.

**Why this priority**: This is the customer-facing outcome, and the embargo requirement is a hard commitment to the design partners.

**Independent Test**: Publish one release and schedule another. Check the page, a release page and the feed as an anonymous reader: only the published one appears. Archive the published one and its page returns "not found".

**Acceptance Scenarios**:

1. **Given** the changelog is enabled with a title, logo, accent colour and optional "Back to product" link, **When** an anonymous reader opens the changelog page, **Then** it lists published releases newest first with sections, images and reaction counts, using that branding.
2. **Given** a published release, **When** a reader opens its release page, **Then** they see its notes.
3. **Given** a release is `draft`, `in_review`, `approved` or `scheduled`, **When** an anonymous reader requests the page, its release page URL, the feed or the widget, **Then** no trace of it appears. This includes its title, version, existence and scheduled time.
4. **Given** the changelog is disabled, **When** a reader requests any changelog surface, **Then** they get "not found".
5. **Given** a published release with audience-targeted sections or items, **When** it is shown on the page, in the feed or in email, **Then** the targeted content is omitted.
6. **Given** the feed, **When** it is fetched, **Then** it contains the last 50 published releases with full notes per release.
7. **Given** a published release, **When** its name or version is edited, **Then** the page and feed show the change without delay and no new email is sent.
8. **Given** a published release, **When** it is archived, **Then** it disappears from the page, feed and widget immediately and its URL returns "not found".
9. **Given** a release published or changed, **When** a reader loads the page, **Then** they see the new state within seconds, not after a multi-minute delay.
10. **Given** a published release with notes, **When** a work item's Release note or description is later edited, **Then** the published release does not change.

---

### User Story 5 - Publish safely: snapshot and image handling (Priority: P1)

On publish, the system freezes the release's content into a snapshot. All customer-facing surfaces read only the snapshot. Images from outside Plane are copied into Plane so readers never load content from third-party or internal hosts. If a copy fails, the editor can see why.

**Why this priority**: Without it, published notes would leak later edits, show broken images (Ostara, Tidewell) or make readers' browsers call external hosts. Copying images from arbitrary addresses is also the riskiest part of the feature, so its safety rules are required.

**Independent Test**: Publish a release containing a GitHub image link, a Figma export link, an internal wiki image and an unreachable link. The first three are served from Plane and the last keeps its original address, with a failure entry in the publish log.

**Acceptance Scenarios**:

1. **Given** a note with an image link that redirects (up to 5 hops) to its real location, **When** the release is published, **Then** the image is copied and the published note points to the Plane-hosted copy.
2. **Given** a host that reports a generic content type, **When** the content is a valid supported image, **Then** it is copied and served as the correct image type.
3. **Given** a link whose content is not a supported image (for example a web page, script or document), **When** publishing, **Then** it is not copied and it is logged as a failure.
4. **Given** an image larger than 10 MB or slower than 30 s, **When** publishing, **Then** the copy is abandoned and logged.
5. **Given** an image hosted on a private-network address that is **not** on the workspace's internal image hosts list, **When** publishing, **Then** it is not fetched. This holds at every redirect hop, and the cloud metadata address is never fetchable even if listed.
6. **Given** an admin has listed `wiki.ostara.internal` and `10.20.0.0/16` as internal image hosts, **When** a release with images from those hosts is published, **Then** those images are copied.
7. **Given** a failed copy, **When** the editor opens the publish log, **Then** they see the image address, the HTTP status or failure reason, and the image keeps its original address. The log never shows content returned by the remote server.
8. **Given** a release is published again after an edit, **When** it is re-rendered, **Then** nothing is duplicated, nothing is re-announced, and images already copied are reused.
9. **Given** a single release, **When** two publish attempts race (for example "publish now" at the scheduled minute), **Then** it is published exactly once and notified exactly once.

---

### User Story 6 - Preview unpublished releases in place (Priority: P2)

A signed-in workspace Member or Admin who opens the public changelog or widget sees unpublished releases they can open in Plane, rendered with a "Preview" ribbon, before they submit.

**Why this priority**: It lets editors check the real page, but it isn't needed to publish.

**Independent Test**: Sign in to Plane, open the public changelog, and confirm a draft release shows with a ribbon. Open it signed out and confirm it is gone.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member with access to a draft release, **When** they open the changelog page, a release page or the widget, **Then** the draft, in-review, approved and scheduled releases appear with a "Preview" ribbon.
2. **Given** an anonymous reader or a Guest, **When** they open the same surfaces, **Then** no unpublished content appears.
3. **Given** a preview was viewed by a Member, **When** an anonymous reader (or another viewer) loads the page afterwards, **Then** they never receive that preview content, including through shared or edge caches.

---

### User Story 7 - Email updates for subscribers (Priority: P2)

Readers subscribe with their email on the changelog page (double opt-in). When a release is published, each confirmed subscriber gets one email with the notes minus audience-targeted content, and a one-click unsubscribe.

**Why this priority**: It completes "replace Headway/Beamer", but the page and feed work without it.

**Independent Test**: Subscribe, confirm, publish a release, and confirm one email arrives. Unsubscribe with one click and publish another to confirm nothing is sent.

**Acceptance Scenarios**:

1. **Given** a reader submits an email, **When** the confirmation link is opened within 48 hours, **Then** they become a confirmed subscriber. After 48 hours the link no longer works.
2. **Given** an unconfirmed address, **When** a release is published, **Then** nothing is sent to it.
3. **Given** a confirmed subscriber, **When** a release is published, **Then** they get exactly one email for it, without audience-targeted content.
4. **Given** a release edited or re-rendered after publication, **When** the change is saved, **Then** no additional email is sent.
5. **Given** any email sent, **When** the subscriber uses its unsubscribe link, **Then** one click unsubscribes them with no sign-in, and no later email is sent.
6. **Given** a very large subscriber list, **When** a release is published, **Then** all subscribers are emailed, in batches.
7. **Given** repeated subscribe requests for the same or another person's address, **When** they arrive, **Then** at most one confirmation is outstanding per address, requests are rate limited, and the response does not reveal whether an address is already subscribed.

---

### User Story 8 - In-app "What's new" widget with audiences (Priority: P2)

A customer embeds a script on their app's pages. It shows a "What's new" badge, an unread count and a panel with the latest 20 entries. The customer's backend can identify the logged-in user so they see entries targeted to their audiences. Identified readers can react with an emoji and send feedback.

**Why this priority**: This replaces the in-app announcement tool, and Corvid needs audience-restricted entries. It builds on a working publish pipeline.

**Independent Test**: Embed the widget on a test page. An anonymous visitor sees only untargeted entries. A visitor identified with audience `enterprise` also sees the `enterprise` section.

**Acceptance Scenarios**:

1. **Given** the embed snippet from settings, **When** the page loads, **Then** the widget shows a badge, an unread count and the latest 20 published entries.
2. **Given** an anonymous visitor, **When** the widget loads, **Then** audience-targeted entries are not included.
3. **Given** an identity token signed with the workspace's widget **secret**, with a valid expiry of at most 24 hours, **When** the widget sends it, **Then** the reader sees entries for any audience in their `audiences` claim and has a personal unread count.
4. **Given** a token that is expired, has an expiry over 24 hours away, is unsigned or is signed with the wrong secret, **When** the widget sends it, **Then** it is ignored and the reader is treated as anonymous.
5. **Given** an identified reader, **When** they react to an entry, **Then** they have at most one reaction on it, and changing it replaces it.
6. **Given** an anonymous reader, **When** they react, **Then** it works. **When** they try to send feedback, **Then** that isn't offered.
7. **Given** an identified reader sends feedback on an entry, **When** it is submitted, **Then** an intake item titled `Feedback on <release> — <entry>` appears in the workspace's feedback project. The requester is the reader's name and email, and the release is linked.
8. **Given** an admin regenerates the widget key, **When** the old key is used afterwards, **Then** it stops working at once, including where responses would otherwise be cached.
9. **Given** two readers in different audiences, **When** they load the widget, **Then** each sees only their own audience content, including when responses are cached at the edge.
10. **Given** the widget is on every page of a customer's app, **When** it loads, **Then** it is small and doesn't block page rendering.

---

### User Story 9 - Audience targeting (Priority: P2)

Admins define audiences (key and display name). Owners and editors target a whole release, a section or one item to one or more audiences. Untargeted content is public.

**Why this priority**: It enables Corvid's Enterprise-only notes and depends on the widget (Story 8).

**Independent Test**: Define `enterprise`, target one section of a release to it, publish, and confirm the page, feed and email omit it while the widget shows it only to `enterprise` readers.

**Acceptance Scenarios**:

1. **Given** an admin, **When** they create an audience with key `enterprise` and name "Enterprise plan", **Then** owners and editors can pick it as a target.
2. **Given** a duplicate key, **When** an admin creates it, **Then** it is rejected.
3. **Given** a section targeted to `enterprise`, **When** the release is published, **Then** it is shown only to widget readers identified with `enterprise`.
4. **Given** a whole release targeted to an audience, **When** it is published, **Then** it is absent from the page, feed and email, and shown in the widget only to that audience.
5. **Given** an audience that is deleted while content targets it, **When** the content is later published, **Then** it stays hidden from the public surfaces. It never becomes public by accident.

---

### User Story 10 - Changelog administration and automation (Priority: P2)

Workspace admins configure the changelog in one settings area: enable it, set branding, edit the section map, set approvers and the approval requirement, pick the feedback project, define audiences, get the widget snippet and regenerate keys, and list internal image hosts. CI pipelines can create releases and add items through the public API using an API key, subject to the same permission rules. Instance admins can switch Releases off for a self-managed instance.

**Why this priority**: Without settings, nothing is configurable. Automation is lower urgency.

**Independent Test**: As admin, enable the changelog, add an approver, then confirm that user can approve. As a non-admin, confirm settings are unavailable.

**Acceptance Scenarios**:

1. **Given** a non-admin, **When** they open changelog settings or change them, **Then** they are refused.
2. **Given** an admin turns the changelog on for the first time, **When** it is enabled, **Then** a widget key and a signing secret are generated.
3. **Given** a Member added to the approvers list, **When** they open an `in_review` release they don't own, **Then** they can approve it.
4. **Given** a workspace Admin who is not listed, **When** they open an `in_review` release, **Then** they can approve it, since admins are always approvers.
5. **Given** a CI pipeline with a valid API key, **When** it creates a release and adds items, **Then** it works as the key's user and is bound by the same owner/editor rules. A key belonging to a Guest cannot use it.
6. **Given** the instance admin turns Releases off, **When** a user looks for Releases, **Then** the feature is hidden and its public surfaces return "not found".
7. **Given** the webhook subscribers of a workspace, **When** a release publishes, **Then** a `release.published` event is delivered once.

### Edge Cases

- Release version isn't `MAJOR.MINOR.PATCH` (for example `2027.04`, `beta`): no parsed version, no patch fast path, release sorts after parsed versions by target date. A `v` prefix is accepted. Max 40 characters. Two releases can't share the same version slug in a workspace.
- Two scheduled releases on the same minute: both publish.
- Publish time in the past when scheduling: refused (use *Publish now*).
- Scheduled release is archived or unscheduled before its time: it doesn't publish.
- A work item is deleted before its release is published: it drops out of the release and the activity feed records it. A published snapshot is never altered by work-item deletion.
- An item's project is deleted or archived after the item was added: the item is handled as a removed item.
- Editing a published release's notes, sections or audiences re-renders the snapshot. A work-item edit alone does not.
- Items can be removed from a release only before it is published. After publishing, content changes only through edits of notes, sections, audiences, name or version (which re-render the snapshot), or by archiving.
- Pasted input contains duplicates, blank lines, mixed case identifiers, trailing spaces or both identifiers and links: normalised, deduplicated, and the result reports counts of added, already present and unknown.
- Owner is removed from the workspace or deactivated: ownership falls to the workspace admins until transferred.
- Editor loses Member/Admin status (downgraded to Guest or removed): loses editing rights immediately.
- A notes field with scripts or unsafe markup: sanitised on publish. Published output never executes author-supplied scripts.
- Empty release (no items) is published: refused with a message.
- Widget key unknown or wrong, or workspace without an enabled changelog: no information about the workspace is revealed.
- Changelog has no published releases: shows a friendly empty state and a valid empty feed.
- Identity token claims missing `sub`, or audiences with unknown keys: reader treated as anonymous (missing `sub`), unknown keys ignored.
- Reaction/feedback abuse: reactions and feedback are rate limited, and feedback text length is bounded.
- Timezones around DST changes: a scheduled time that doesn't exist or occurs twice is resolved deterministically and shown back to the user in their chosen zone before they confirm.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: System MUST let workspace Members and Admins (not Guests) create a release with name, version (free text, max 40 characters), target date, and have status values `draft`, `in_review`, `approved`, `scheduled`, `published` and `archived`. The creator is the owner.
- **FR-002**: System MUST parse versions of the form `MAJOR.MINOR.PATCH`, with an optional `v` prefix, into a version badge and a sort order. Other versions are kept as typed.
- **FR-003**: Owners MUST be able to invite any workspace Member or Admin as an editor, remove editors, and transfer ownership.
- **FR-004**: System MUST let owners and editors add items using a search picker limited to the work items in projects the user belongs to.
- **FR-005**: System MUST let owners and editors paste up to 500 work-item identifiers (project identifier and sequence number) or work-item links in one action, and resolve them across the workspace. Items in projects the user could not otherwise see MUST be treated as unknown.
- **FR-006**: System MUST report the outcome of a paste (added, already present, unknown) and list unknown entries for correction.
- **FR-007**: A work item MUST be allowed in several releases, and items MUST be removable before the release is published.
- **FR-008**: System MUST provide a releases list with filters (status, project, owner, target date), sorted by parsed version, then target date.
- **FR-009**: Name and version MUST be editable at any time, including after publishing. Public surfaces update in place and no new email is sent.
- **FR-010**: Archiving (by the owner or a workspace admin) MUST remove a published release from all public surfaces immediately, and its URL MUST return "not found".
- **FR-011**: Releases MUST be visible in the app only to workspace Members and Admins.

**Release notes**

- **FR-012**: System MUST add a **Release note** rich-text field (max 2,000 characters) to every work item, visible and editable in the work-item detail and peek views by anyone who can edit the work item, and searchable.
- **FR-013**: The release editor MUST show, per item: identifier, title, state, assignees, labels and Release note. When the note is empty it MUST show a draft built from the title and first description paragraph, marked *Draft from work item*.
- **FR-014**: Owners and editors MUST be able to edit the Release note of any item in their release from the release editor, whether or not they belong to the item's project. The change MUST be stored on the work item and appear in its activity, attributed to the editor.
- **FR-015**: Items MUST be grouped into sections by label using a workspace section map (default `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*), with unmapped items in *Other*. Editors MUST be able to move items between sections, reorder them and write a free-text section intro.
- **FR-016**: Notes MUST support images by upload, paste and image link, including links to GitHub, Figma exports, Google Drive, Confluence and internal wikis.
- **FR-017**: Before publishing, the editor MUST show which entries are still unreviewed drafts taken from work items, so that internal description text isn't published unnoticed.

**Review and publishing**

- **FR-018**: System MUST provide a workspace setting *Require approval before publishing* (default on). Approvers are all workspace admins plus Members listed in changelog settings.
- **FR-019**: Owners and editors MUST be able to submit a release (`draft` → `in_review`). Approvers MUST be able to approve (`approved`) or send back with a comment (`draft`). An approver MUST NOT approve a release they own.
- **FR-020**: Patch releases (version parses with a non-zero patch number) MUST be publishable or schedulable by the owner or an editor directly from `draft`. Major and minor releases follow FR-019 when approval is required. Whether a release is a patch release MUST be decided so that editing the version after submission cannot bypass a review that was already required.
- **FR-021**: Edits to notes while a release is `approved` or `scheduled` MUST leave the approval in place, and every edit MUST be recorded in the activity feed.
- **FR-022**: Owners and editors MUST be able to publish now or schedule (date, time, time zone) once the release is eligible, and to unschedule (back to `approved`, or `draft` for patch releases). The owner, editors and approvers see the time in the chosen zone.
- **FR-023**: Scheduled releases MUST be published automatically within the minute of their publish time and never before it. Missed times (for example during an outage) MUST be published at the first opportunity.
- **FR-024**: Publishing MUST be idempotent: a release is published and announced once even with concurrent triggers.
- **FR-025**: Publishing MUST create a frozen snapshot of sanitised notes with audience tags. All public surfaces and emails MUST read only that snapshot. Editing a published release's notes, sections, audiences, name or version MUST re-render the snapshot.
- **FR-026**: Publishing MUST update all public surfaces, send subscriber email and deliver the `release.published` webhook event, and record the publish in the activity feed.

**Image copy at publish**

- **FR-027**: At publish, every image in a release not already hosted by Plane MUST be copied into Plane's storage and the published note MUST point to the copy.
- **FR-028**: Copying MUST follow up to 5 redirects, enforce a size limit (default 10 MB, instance-configurable) and a 30-second timeout, and accept hosts that report a generic content type provided the content is a supported image.
- **FR-029**: Copying MUST only fetch publicly routable addresses, or addresses on the workspace's *internal image hosts* list (hostnames or address ranges, admin-managed). The check MUST apply to the resolved address at every redirect hop. Addresses that expose instance or cloud-provider metadata MUST never be fetchable.
- **FR-030**: Copied images MUST be served safely: only recognised image types, and never in a form that lets the content run as a page or script.
- **FR-031**: When a copy fails, the image MUST keep its original address and the release MUST show a publish log entry with the image address and the HTTP status or failure reason. The log MUST NOT show response content from the remote host.

**Public changelog**

- **FR-032**: Admins MUST be able to enable the changelog and set title, logo, accent colour and an optional "Back to product" link. Addresses: `/{workspace_slug}/changelog` and `/{workspace_slug}/changelog/{version-slug}`, on the public site host.
- **FR-033**: The changelog page MUST list published releases newest first with sections, images and reaction counts, omitting audience-targeted content.
- **FR-034**: System MUST provide a feed at `/{workspace_slug}/changelog/feed.xml` with the last 50 published releases and full notes, omitting audience-targeted content.
- **FR-035**: Releases that are not yet published, including scheduled ones, MUST NOT appear on the page, feed, widget or via their direct URL for anyone but eligible previewers.
- **FR-036**: Public reads MUST be fast (see Success Criteria) and MUST become current within seconds of publish, edit or archive.
- **FR-037**: Previews for signed-in workspace Members and Admins MUST show draft, in-review, approved and scheduled releases they can open in Plane, with a "Preview" ribbon, on the page, release pages and the widget. Preview content MUST never be stored in or served from any shared cache, and MUST NOT be shown to anonymous readers or Guests.

**Email**

- **FR-038**: Readers MUST be able to subscribe by email with double opt-in. Confirmation links MUST expire after 48 hours.
- **FR-039**: On publish, each confirmed subscriber MUST get one email per release without audience-targeted content, in batches of 500, with a one-click unsubscribe link in every email. Editing a published release MUST NOT send email.
- **FR-040**: Subscribe, confirm and unsubscribe MUST be rate limited and MUST NOT reveal whether an address is already subscribed.

**Widget**

- **FR-041**: Admins MUST get an embed snippet carrying the workspace and a public **widget key** (`pcw_` + 32 hex characters, generated when the changelog is enabled). They MUST be able to regenerate it, after which the old key stops working immediately.
- **FR-042**: The widget MUST show a "What's new" badge, unread count and a panel of the latest 20 entries.
- **FR-043**: The customer's backend MUST be able to identify a reader with a signed token (claims: user id, email, name, audiences, expiry of at most 24 hours). Tokens MUST be verified against a separate widget **signing secret** known only to workspace admins and the customer's backend, and not to the page's visitors. Admins MUST be able to regenerate the secret. Invalid, expired or over-long tokens MUST be treated as anonymous.
- **FR-044**: Identified readers MUST see entries targeted to any audience in their token, have a personal unread count, be able to react with an emoji (one reaction per reader per entry) and be able to send feedback. Anonymous readers MUST be able to react but not send feedback.
- **FR-045**: Feedback MUST create an item in the workspace's feedback project (intake) titled `Feedback on <release> — <entry>`, with the reader's name and email as requester and the release linked. Reader-supplied text MUST be length-limited and safely displayed.
- **FR-046**: Responses that depend on who the reader is (audience, identity, preview) MUST NOT be shared across readers by any cache. Only responses that are identical for all readers may be cached publicly.
- **FR-047**: The widget MUST NOT significantly slow down or break the host page, and MUST follow the host page's light or dark colour preference.
- **FR-048**: The settings page MUST show a short example of minting the identity token in Node and Python.

**Audiences**

- **FR-049**: Admins MUST be able to create, rename and delete audiences with unique keys.
- **FR-050**: Owners and editors MUST be able to target a release, a section or an item to one or more audiences. Untargeted content is public. Targeted content MUST never be exposed to the public page, feed or email, even if the audience is later deleted.

**Administration, access and operations**

- **FR-051**: Only workspace admins MUST be able to change changelog settings, widget key and secret, audiences, approvers, internal image hosts, the section map and the feedback project.
- **FR-052**: Access rules MUST follow this table:

| Action | Who |
|---|---|
| View Releases in the app | Workspace Members and Admins |
| Create a release | Workspace Members and Admins |
| Edit name, version, items, sections, notes, audiences | Owner, editors, workspace admins |
| Edit an item's Release note from the work item | Anyone who can edit the work item |
| Submit for review | Owner, editors |
| Approve / send back | Approvers, not on their own releases |
| Publish / schedule / unschedule | Owner, editors, once approved (patch releases: from `draft`) |
| Archive | Owner, workspace admins |
| Read changelog, feed, widget | Anyone |
| Preview unpublished releases | Signed-in workspace Members and Admins |

- **FR-053**: An external automation interface MUST allow creating releases and adding items with an API key, applying the same permission rules to the key's user.
- **FR-054**: The feature MUST be controllable by a feature flag. It is on by default for self-managed 1.15 and can be switched off by instance admins. On Cloud it is enabled for beta workspaces from 2027-03-08 and for everyone at GA.
- **FR-055**: The release activity feed MUST record release creation, item add/remove (with identifiers), note edits, submit, approve/send back, schedule, publish, name/version changes and archive, each with actor and time.
- **FR-056**: System MUST record usage measures: published releases per workspace, share of releases assembled by paste, share of items with hand-written notes at publish, time from draft to published, page views, feed fetches, widget opens, email opens, reactions, feedback items, edge response times and cache hit ratio.
- **FR-057**: Existing work items MUST remain unchanged on upgrade (no backfill).

### Key Entities

- **Release**: A named, versioned collection of work items with a target date, status, owner, editors, publish time, approval details, audience targets, a frozen published snapshot and a publish log.
- **Release Item**: A work item's membership in a release, with its section, order and audience targets. A work item can have many.
- **Release Section**: A named group within a release with an intro, order and audience targets.
- **Release Editor**: A Member or Admin granted editing rights on one release.
- **Release Note**: The customer-facing text stored on a work item.
- **Changelog Settings** (one per workspace): enabled state, branding, public widget key, widget signing secret, approval requirement, approvers, section map, feedback project and internal image hosts.
- **Audience**: A named group (key and display name) of the customer's own users.
- **Subscriber**: An email address with confirmation and unsubscribe state.
- **Reaction**: One emoji by one reader on one entry of one release.
- **Published Snapshot**: The sanitised, audience-tagged content that readers see.
- **Release Image**: A copy of an external image stored by Plane.
- **Activity Entry**: Who did what and when on a release.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 46 items from five projects, by paste, and invite an editor in under 5 minutes.
- **SC-002**: A pasted list of 500 identifiers is resolved and shown in under 10 seconds.
- **SC-003**: 100% of items added to a release show a draft note immediately with no retyping.
- **SC-004**: 0 unpublished releases (draft, in review, approved or scheduled) are ever visible to anonymous readers across the page, feed, widget, direct URL or any cache.
- **SC-005**: 99% of scheduled releases are live within 60 seconds of their publish time, and 0% go live before it.
- **SC-006**: The changelog page responds to the first byte in under 200 ms for 95% of requests, and widget entries in under 150 ms for 95% of requests, as measured at the edge.
- **SC-007**: At least 95% of widget entry requests are served from the edge without reaching the application.
- **SC-008**: After publish, edit or archive, readers see the change within 30 seconds.
- **SC-009**: 0 audience-targeted entries are delivered to readers outside the target audiences, including with a forged or tampered identity token.
- **SC-010**: At least 95% of external images from supported sources are copied successfully at publish, and 100% of failures show a reason in the publish log.
- **SC-011**: 0 requests from the publish process reach private-network or metadata addresses that are not on the admin's allowed list.
- **SC-012**: A patch release can be created, written and published in under 3 minutes with no approval wait.
- **SC-013**: Each subscriber receives exactly one email per published release, and 100% of unsubscribe links work in one click.
- **SC-014**: Within two quarters of GA, at least 30% of workspaces with a published release use the public changelog and feedback surfaces in place of a separate tool, and release-related support tickets fall by 50%.

## Assumptions

- **Decisions on PRD conflicts (made without stakeholder input)**:
  - **Embargo vs feed**: The PRD's feed requirement to list scheduled releases with their scheduled time contradicts the embargo goal. The feed lists **published releases only**. Newsrooms get releases when they go live (the feed refreshes within seconds).
  - **Widget key vs signing secret**: The PRD uses one key both as public embed value (visible to every visitor) and as the HS256 secret for identity tokens. Anyone could then forge a token and read any audience's content. The spec splits these: a **public widget key** in the snippet and a **private signing secret** for tokens, each regenerable.
  - **Caching vs audiences and preview**: The PRD's cache keyed on request path alone would share audience-targeted and preview responses across readers. The spec requires that reader-dependent responses are never publicly cached, and that the audience-neutral content (the same for everyone) is what gets cached. Key regeneration takes effect immediately even for cached responses.
  - **Image copy safety**: The PRD asks the worker to accept any content type, fetch from any address and log the first 200 bytes of failures. The spec requires content to be a supported image, blocks private and metadata addresses unless the admin lists them, re-checks every redirect, and logs only status and a reason, not remote content.
  - **Patch-release bypass**: The version rule is kept, but a version edit after submission cannot be used to skip review.
  - **Unseen projects**: Paste resolves identifiers across the workspace as Brightwater needs, but items in projects the user can't see are reported as unknown.
- Open questions from the PRD are resolved as follows: the section map is **workspace-wide**; **reaction counts are shown publicly** on the changelog page (as FR-20 of the PRD says); archiving does **not** affect emails already sent; the widget **follows the host page's colour preference** with no separate dark theme at GA; the feed keeps **50 releases** for GA.
- Scope is the PRD's flows A–F and requirements. One language per changelog. The changelog lives on the Space host, with no custom domains (planned for 1.16).
- Out of scope: translated notes, AI-written notes, syncing GitHub/GitLab releases or tags, deployment tracking, per-project changelogs.
- The "published snapshot" and "publish log" are visible to release owners, editors and admins.
- Anonymous readers' reactions are tied to a per-browser identifier and are best-effort. Identified readers' reactions are tied to their user id.
- The audience claim list in a token only matters for keys that exist as audiences. Unknown keys are ignored.
- The instance already provides outgoing email, background job scheduling, file storage with public asset serving, intake, webhooks, public (Space) pages that can read the Plane session, and API keys. These are assumed available and are reused.
- The feedback project must be set before feedback is offered. If it isn't, readers see no feedback option.
- Release approver self-approval is refused even for admins. A sole admin who owns a release needs another approver, or turns the approval setting off.
- Deleting work items removes them from unpublished releases. Published snapshots are not altered.
- Database migration needs no backfill and existing data is unchanged.
