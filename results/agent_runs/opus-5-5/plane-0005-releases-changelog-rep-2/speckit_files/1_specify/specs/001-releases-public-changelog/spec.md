# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Releases & Public Changelog' (rev 6, 2026-12-03; Jira epic PRJ-2214): a workspace-level Release object collecting work items across projects, a per-work-item Release note field, a release editor, review & publishing (now or scheduled), a public changelog page + feed on Space, an embeddable in-app 'What's new' widget with reader identification and audiences, and subscriber email."

## Overview

Product teams plan their work in Plane, but then use other tools to tell people about it. Release notes are written in a separate document by copying work-item titles. The public changelog runs on a separate product, and the in-app "What's new" pop-up is a third tool. This feature adds:

- a first-class **Release** that collects work items from any number of projects in a workspace;
- a **Release note** on every work item, plus a release editor that drafts, groups and polishes notes;
- **review and publishing** (approval, publish now, or schedule to the minute);
- a **public changelog** (hosted page, release pages, feed, subscriber email) and an **embeddable in-app widget**;
- **audiences**, so targeted entries reach only the readers they are meant for.

The PRD conflicts with its own goals in several places, mainly Goal 4 (embargo) and Goal 5 (readers see only what is meant for them), and it contains details that would expose private data. Where that happens, this spec keeps the PRD's intent and changes the mechanism. Each such decision is marked **[Decision]** in the requirements, and the reasoning is recorded under *Assumptions & Decisions*.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A release manager (workspace Member) creates a release with a name, a version and a target date, and becomes its owner. They add work items from several projects, either with a search picker or by pasting a column of identifiers or links from a spreadsheet. They then invite a colleague as an editor.

**Why this priority**: Every other part of the feature (notes, review, publishing, changelog) depends on a release that holds items. It also has value on its own as an internal release-tracking object, replacing modules and labels that are currently bent into "releases".

**Independent Test**: Create a release and add items from three projects by picker and by paste (including unknown and inaccessible identifiers). Then confirm the release list, filters, sorting and item rows, with no publishing involved.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create release "Web" with version `3.8.0` and target date 2027-03-22, **Then** the release exists in `draft` status, they are its owner, and the version is recognised as 3.8.0 for the badge and for sorting.
2. **Given** a draft release, **When** the owner pastes 46 identifiers (e.g. `WEB-1412`, `API-388`, `BILL-97`) mixed with work-item links, **Then** each identifier or link that resolves to a work item the owner can view is added as a row. Every entry that did not resolve is listed for correction under one message, "not found or not accessible", without saying which of the two applies.
3. **Given** a paste of more than 500 entries, **When** it is submitted, **Then** it is rejected with a message stating the 500-entry limit, and nothing is added.
4. **Given** a work item already in release `3.8.1`, **When** it is added to release `3.7.4`, **Then** it appears in both releases. Adding it a second time to the same release has no effect.
5. **Given** a release owner, **When** they invite a workspace Member as an editor, **Then** that person can edit the release. **When** the owner tries to invite a workspace Guest, **Then** the invitation is refused.
6. **Given** several releases, **When** a user views the Releases list, **Then** they can filter by status, project, owner and target date. The list is sorted by parsed version (newest first), then by target date. Releases whose version does not parse are placed after those that do, sorted by target date.
7. **Given** a workspace Guest, **When** they try to open Releases, **Then** they cannot see the section or any release.

---

### User Story 2 - Write and polish release notes (Priority: P1)

Engineers write the Release note of a work item while working on it. The owner and editors see every item's note in the release editor, with an automatic draft wherever no note exists yet. They rewrite notes, group items into sections, add an intro text and include images.

**Why this priority**: Goal 2 of the PRD is that a first draft exists the moment items are added, so nobody retypes titles. Notes are the content that every customer-facing surface shows.

**Independent Test**: Add items with and without Release notes. Check the drafts, edit notes from both the work item and the release editor, and check section grouping and images, without publishing.

**Acceptance Scenarios**:

1. **Given** a work item, **When** anyone who can edit that work item opens its detail or peek view, **Then** they see and can edit a "Release note" field under the description. The field holds rich text of up to 2,000 characters.
2. **Given** an item in a release with an empty Release note, **When** the editor views the release, **Then** the row shows the item's identifier, title, state, assignees, labels, and a draft made from the title and the first paragraph of the description, marked *Draft from work item*.
3. **Given** a release editor who is not a member of the item's project, **When** they edit that item's Release note in the release editor, **Then** the change is saved to the work item's Release note and appears in the work item's activity with the editor as the actor. The editor gains no other access to the item or its project.
4. **Given** the default section map (`feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*), **When** items are added, **Then** each item is placed in the section mapped from its labels, and unmapped items go to *Other*. **When** an editor drags an item to another section or writes a section intro, **Then** the change is kept.
5. **Given** a note, **When** an editor uploads an image, pastes an image, or pastes an image link (GitHub, Figma export, Google Drive, Confluence, internal wiki), **Then** the image appears in the editor preview.

---

### User Story 3 - Review, approve and publish, now or on a schedule (Priority: P1)

The editor submits the release for review. An approver reviews the rendered notes and approves it. The editor then schedules publication for an exact local time, and at that minute the release appears everywhere at once.

**Why this priority**: Goal 3 (required review, with an audit trail) and Goal 4 (embargo, live on the minute) are the core promises to regulated and press-sensitive customers such as Tidewell.

**Independent Test**: In a workspace that requires approval, take one release through submit → send back → resubmit → approve → schedule → automatic publish. Check status changes, the activity feed, and visibility at, before and after the scheduled minute.

**Acceptance Scenarios**:

1. **Given** a workspace with "Require approval before publishing" on (the default) and a `draft` release with version `3.8.0`, **When** the owner or an editor submits it, **Then** its status becomes `in_review`, and publish and schedule are unavailable until it is approved.
2. **Given** an `in_review` release, **When** an approver who is neither its owner nor one of its editors approves it, **Then** its status becomes `approved` and the approver and time are recorded. **When** the release's owner or an editor tries to approve it, **Then** the action is refused, even if that person is an approver.
3. **Given** an `in_review` release, **When** an approver sends it back with a comment, **Then** the status returns to `draft` and the comment is shown in the release activity.
4. **Given** an `approved` release, **When** an editor schedules it for 2027-03-22 09:00 Europe/Oslo, **Then** its status becomes `scheduled`, and it publishes within the minute that starts at 09:00 Oslo time. **Before** that minute, nothing about it (title, version, notes, existence) is visible on any public surface (page, release page, feed, widget, email, webhook, public asset URLs).
5. **Given** a `scheduled` release, **When** an editor unschedules it, **Then** it returns to `approved`. A patch release that skipped review returns to `draft`.
6. **Given** an `approved` or `scheduled` release, **When** an editor changes its notes, **Then** the approval stays in place, the edit is recorded in the release activity, and the release shows approvers a "changed since approval" indicator with a view of what changed.
7. **Given** a scheduled release whose publish time has passed, **When** the automatic publisher and a manual "Publish now" act at the same moment, **Then** the release is published exactly once: one snapshot, one set of emails, one webhook event.
8. **Given** any release, **When** it is created, has items added or removed, has notes edited, is submitted, approved, sent back, scheduled, unscheduled, published, renamed or archived, **Then** the release activity feed records the actor, the time, and the details (including identifiers of items added or removed).

---

### User Story 4 - Ship a patch release without waiting for approval (Priority: P2)

An on-call engineer creates a hotfix release `Web 3.8.1`, adds the two fixed items, writes two lines and publishes it immediately. Approval is required for the workspace, but not for patch releases.

**Why this priority**: Brightwater asked for this explicitly: hotfix notes at 2am cannot wait for an approver. It is a variation on Story 3, not a new surface.

**Independent Test**: With approval required, create releases `3.8.1`, `3.8.0` and `2027.04`, and check which ones can be published straight from `draft`.

**Acceptance Scenarios**:

1. **Given** approval is required and a `draft` release with version `3.8.1` (or `v3.8.1`), **When** its owner or an editor clicks *Publish* or *Schedule*, **Then** the release publishes, or is scheduled, without going through review.
2. **Given** approval is required and a release with version `3.8.0`, `2027.04` or `Spring launch`, **When** an editor tries to publish from `draft`, **Then** the action is refused and the release must be submitted for review.
3. **Given** a patch release that skipped review, **When** its version is later edited to one that is not a patch (e.g. `3.9.0`) before it is published, **Then** it loses the patch exemption: a scheduled release is unscheduled back to `draft` and must go through review.
4. **Given** a workspace admin turns off "Allow patch releases without approval", **When** an editor tries to publish a `3.8.1` release from `draft`, **Then** the action is refused.

---

### User Story 5 - Readers read the public changelog, feed and email (Priority: P1)

An admin turns on the workspace changelog and sets its branding. Anyone on the internet can then read published releases on the changelog page and release pages, follow the feed, and subscribe to email updates.

**Why this priority**: Goal 7 is to replace Headway and Beamer. The public changelog is the main customer-facing result of the feature.

**Independent Test**: Enable the changelog, publish two releases (one with an audience-targeted section), and check the page, release pages, feed, subscription flow and email as an anonymous reader.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they enable the changelog and set a title, logo, accent color and "Back to product" link, **Then** the changelog is served at `/{workspace_slug}/changelog` on the Space host with that branding. Each release is served at `/{workspace_slug}/changelog/{version-slug}`.
2. **Given** published releases, **When** an anonymous reader opens the changelog page, **Then** the releases are listed newest first with their sections and images. Sections and items targeted to an audience are not shown.
3. **Given** the feed URL, **When** a feed reader fetches it, **Then** it receives the last 50 *published* releases with full note HTML (without audience-targeted content). Scheduled, draft, in-review, approved and archived releases are never included.
4. **Given** a reader, **When** they subscribe with their email, **Then** they get a confirmation email. The subscription becomes active only if they confirm within 48 hours.
5. **Given** confirmed subscribers, **When** a release is published, **Then** each subscriber gets exactly one email for that release, without audience-targeted content, and with a one-click unsubscribe link that works without signing in.
6. **Given** a published release, **When** its name or version is edited, **Then** the page and feed show the new name or version within the cache window (5 minutes at most), and no new email is sent.
7. **Given** a published release, **When** the owner or a workspace admin archives it, **Then** it disappears from the page, feed and widget, and its URL returns "not found".
8. **Given** a workspace whose changelog is disabled, **When** anyone requests its changelog page, feed or widget entries, **Then** they get "not found".

---

### User Story 6 - In-app "What's new" widget with identified readers and audiences (Priority: P2)

A customer embeds the widget in their own product. Their backend identifies each signed-in user to the widget. Users then see a badge, an unread count and the latest entries, including entries targeted to their audiences. They can react with an emoji and send feedback, which arrives in Plane as an Intake item.

**Why this priority**: Corvid needs it, and it completes the "replace Beamer" promise. It builds on the published releases from Stories 3 and 5.

**Independent Test**: Embed the snippet in a test page. Load it anonymously, then as an identified reader in the `enterprise` audience, then with a forged identity. Check entries, unread counts, reactions and feedback.

**Acceptance Scenarios**:

1. **Given** an enabled changelog, **When** a workspace admin opens the widget settings, **Then** they see a copy-paste embed snippet containing the workspace slug and the public **widget key**. In a separate area that is never part of the snippet, they can reveal the secret **identify secret**.
2. **Given** the snippet on a page, **When** an anonymous visitor loads it, **Then** the widget shows a "What's new" badge, an unread count (kept in the browser), and the latest 20 public entries.
3. **Given** the customer's backend signs an identify token with the identify secret, with claims `sub`, `email`, `name`, `audiences: ["enterprise"]` and an expiry of 24 hours or less, **When** the widget sends it, **Then** the reader also sees entries targeted to `enterprise`, and has an unread count kept per reader.
4. **Given** an identify token signed with the public widget key, signed with a different algorithm, unsigned, expired, or valid for more than 24 hours, **When** the widget sends it, **Then** it is ignored, the reader is treated as anonymous, and no targeted entry is returned.
5. **Given** an identified reader in `enterprise`, **When** that reader's entries are returned, **Then** no other reader (anonymous, or in a different audience) is ever served that response, including from any cache.
6. **Given** an identified reader, **When** they react to an entry with an emoji, **Then** at most one reaction per reader per entry is kept (a new reaction replaces the old one). **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created in the configured feedback project. The item shows the reader's name and email as the requester and links to the release.
7. **Given** an anonymous reader, **When** they react, **Then** the reaction is accepted, limited to one per browser per entry and rate-limited. **When** they try to send feedback, **Then** they are asked to sign in through the host product, and nothing is created.
8. **Given** a workspace admin regenerates the widget key or rotates the identify secret, **When** a request uses the old value, **Then** it is rejected immediately.

---

### User Story 7 - Preview unpublished releases on the real page (Priority: P3)

Before submitting, an editor opens the public changelog while signed in to Plane. The unpublished releases they can open in Plane appear in place with a "Preview" ribbon, exactly as readers will see them. The same applies in the widget on a staging app.

**Why this priority**: Useful for quality, but not needed to publish. It also carries the highest risk of leaking embargoed content, so it is built after the public surfaces are stable.

**Independent Test**: Open the same changelog URL as a signed-in workspace member and as an anonymous reader, at the same time and repeatedly. Only the member sees the preview entries, and the anonymous reader never receives them.

**Acceptance Scenarios**:

1. **Given** a workspace Member who is signed in and can open release `3.9.0` (draft) in Plane, **When** they visit the changelog page, release page or widget, **Then** `3.9.0` appears in place with a "Preview" ribbon.
2. **Given** the member has just loaded a preview, **When** an anonymous reader or a Guest loads the same URL from any location, **Then** they never see the preview content. Preview responses are never stored in a shared cache or a CDN, and are marked as private and not cacheable.
3. **Given** a signed-in workspace Guest, **When** they visit the changelog, **Then** they see only the public content.

---

### User Story 8 - Workspace changelog settings and audiences (Priority: P2)

Workspace admins configure the changelog: enable it, set the branding, the section map, approvers, approval rules, the feedback project, audiences, the widget key and identify secret, and the image sources allowed for internal hosts.

**Why this priority**: These settings are needed by Stories 3, 5 and 6, but each has a sensible default.

**Independent Test**: As an admin, change each setting and check its effect. As a Member, check that every setting is read-only or hidden.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they define audience `enterprise` ("Enterprise plan"), **Then** owners and editors can target a whole release, a section or a single item to it.
2. **Given** a workspace Member who is not an admin, **When** they try to change any changelog setting, **Then** the change is refused.
3. **Given** a feedback project, **When** the admin selects it, **Then** only a project in which the admin is a member can be selected.

---

### Edge Cases

- **Version edge cases**: `v3.8.0` and `3.8.0` parse the same way. `3.8.0-rc.1`, `2027.04` and `Spring` do not parse as patch releases. They sort after parsed versions and never get the patch exemption. Versions longer than 40 characters are refused. Two releases with the same version slug in one workspace are refused, so release URLs stay unique.
- **Version edited after publishing**: the old release URL redirects to the new one. The feed item keeps a stable identifier, so feed readers do not treat it as a new entry.
- **Item removed from a project, deleted or archived** while it is in an unpublished release: the release row is marked as unavailable and is left out of the snapshot. A published snapshot is not affected.
- **Item removed after publishing**: not allowed (FR-004). Notes are corrected by editing the published release, which re-renders the snapshot.
- **Editor loses workspace membership** or is demoted to Guest: they immediately lose access to the release. An owner who leaves keeps the release until an admin transfers ownership; admins can always edit and archive it.
- **Approver demoted or removed from the approver list** after approving: the approval stays as a historical fact, and new approvals are checked against current roles.
- **Scheduled time in the past** when scheduling: refused, with an offer to publish now. **Daylight-saving transitions**: the scheduled moment is stored as an absolute instant, computed from the chosen local time and time zone. A local time that does not exist is refused, and an ambiguous one asks the user to choose.
- **Publisher outage**: if publishing is delayed (for example the worker is down at 09:00), the release publishes as soon as the worker recovers. It still never publishes early.
- **Image copy fails** (timeout, too large, blocked address, not an image): the image is removed from the published snapshot and replaced with its alt text, never left as a hotlink. The publish log shows the URL and the reason in a structured form. Publishing goes ahead.
- **Image link points to a disallowed address** (loopback, link-local or cloud-metadata ranges, private ranges not on the internal-hosts list), directly or after a redirect: it is not fetched.
- **Malicious note content** (script tags, event handlers, `javascript:` links, inline SVG with script): removed when the snapshot is rendered. The public pages, feed, email and widget show only sanitized content.
- **Changelog disabled while releases are published**: all public surfaces return "not found". Turning it back on restores them without re-sending email.
- **Widget key used on an unexpected site**: the key is public by design and only gives access to public entries. Identified content requires a valid token signed with the identify secret.
- **Subscriber abuse**: repeated subscription requests for the same email or from the same source are rate-limited. Only one confirmation email is sent per email address within any 10-minute window.
- **Feedback project deleted or no longer chosen**: the feedback action is hidden in the widget, and admins see a warning in settings.
- **Very large release** (more than 500 items): the editor stays usable. The paste limit applies to each paste, not to the release.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases

- **FR-001**: The system MUST provide a workspace-level **Release** with a name, a version (free text, max 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), an owner, editors, a publish time, and a list of work items.
- **FR-002**: When the version matches `MAJOR.MINOR.PATCH` (with an optional `v` prefix), the system MUST parse it for the version badge and for sorting. Any other version MUST be kept as typed and treated as unparsed.
- **FR-003**: Any workspace Member or Admin MUST be able to create a release, and the creator MUST become its owner. The owner MUST be able to invite workspace Members or Admins (never Guests) as editors, remove editors, and transfer ownership to another workspace Member or Admin. Workspace admins MUST be able to transfer ownership of any release.
- **FR-004**: Owners and editors MUST be able to add items with a **search picker** that searches work items in projects the user is a member of.
- **FR-005**: Owners and editors MUST be able to **paste** up to 500 work-item identifiers (e.g. `WEB-1412`) or work-item links at once. Identifiers are resolved within the workspace by project identifier and sequence number; links are resolved by work-item id. **[Decision]** A pasted entry MUST resolve only if the person pasting is allowed to view that work item. Every entry that does not resolve MUST be listed under a single "not found or not accessible" result, so the paste cannot be used to find out whether items exist in private projects.
- **FR-006**: A work item MUST be able to belong to several releases, but only once per release. Items MUST be removable from a release at any time before it is published, and MUST NOT be removable once it is published.
- **FR-007**: The Releases list MUST support filters by status, project, owner and target date, and MUST be sorted by parsed version, then by target date.
- **FR-008**: Name and version MUST be editable at any time, including after publishing. For a published release, the public pages and feed MUST update in place, and no new email or webhook announcement MUST be sent.
- **FR-009**: Archiving a published release MUST remove it from the changelog page, feed and widget, and its URL MUST then return "not found". Only the owner or a workspace admin can archive.
- **FR-010**: Workspace Guests MUST NOT have access to Releases in any form.

#### Release notes

- **FR-011**: Every work item MUST have a **Release note** field: rich text of up to 2,000 characters, shown in the work-item detail and peek view under the description, and editable by anyone who can edit the work item. Changes MUST appear in the work item's activity.
- **FR-012**: In the release editor, each item row MUST show the identifier, title, state, assignees, labels and Release note. When the note is empty, the row MUST show a draft made from the title and the first paragraph of the description, marked *Draft from work item*. Drafts MUST be generated deterministically, without AI.
- **FR-013**: **[Decision]** Owners and editors MUST be able to write and edit the Release note of any item in their release from the release editor, even if they are not members of the item's project. This permission MUST cover only the Release note field of items in that release; it MUST NOT give access to any other field, comment, attachment or project. For items in projects the viewer is not a member of, the release editor MUST show only the fields listed in FR-012. The change MUST be saved on the work item and recorded in its activity with the actual actor.
- **FR-014**: Items MUST be grouped into sections using the workspace **section map** from labels to sections (default `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*), with unmapped items in *Other*. Editors MUST be able to move items between sections, reorder sections and items, and add a free-text intro for the release and for each section.
- **FR-015**: Notes MUST support images by upload, by pasting an image, and by pasting an image link, including links from GitHub, Figma exports, Google Drive, Confluence and the workspace's configured internal hosts.

#### Review and publishing

- **FR-016**: The workspace setting **Require approval before publishing** MUST default to on. Approvers are the workspace admins plus the Members listed as approvers in the changelog settings.
- **FR-017**: Owners and editors MUST be able to submit a release for review (`draft` → `in_review`). Approvers MUST be able to approve it (→ `approved`) or send it back with a required comment (→ `draft`). **[Decision]** An approver MUST NOT be able to approve or send back a release they own **or edit**.
- **FR-018**: **Patch releases** (a parsed version whose PATCH number is not zero) MAY be published or scheduled directly from `draft` by the owner or an editor, even when approval is required. **[Decision]** This exemption MUST be controlled by a workspace setting, "Allow patch releases without approval" (default on). It MUST be checked again whenever the version changes before publishing; a release that loses the exemption MUST be unscheduled back to `draft`. The release activity MUST show that the release was published without approval.
- **FR-019**: When approval is not required, owners and editors MUST be able to publish or schedule any release directly from `draft`.
- **FR-020**: Owners and editors MUST be able to keep editing notes, sections, items and audiences while a release is `approved` or `scheduled`, without losing the approval. **[Decision]** The release MUST record every such edit in its activity and MUST show approvers a "changed since approval" indicator, with the difference between the approved content and the current content.
- **FR-021**: Owners and editors MUST be able to **publish now** or **schedule** a release (date, time, time zone) once it is allowed to publish (FR-017 to FR-019). Scheduled releases MUST be published automatically within the minute of their publish time, and MUST NOT become visible on any public surface before that time. Unscheduling MUST return the release to `approved`, or to `draft` for a patch release that skipped review.
- **FR-022**: Publishing MUST be exactly-once for each version of a release's content. Automatic and manual publishing happening at the same moment MUST produce one snapshot, one email per subscriber and one webhook event.
- **FR-023**: Publishing MUST create a **published snapshot** of the release (sanitized content for each entry, plus audience tags). All public surfaces (page, release page, feed, widget, email) MUST read only the snapshot, never live work items. Editing a published release MUST re-render the snapshot.
- **FR-024**: Publishing MUST notify the public surfaces (so readers see the update within the cache window), send subscriber emails, emit the workspace webhook event `release.published`, and write the release activity entry.
- **FR-025**: The release activity feed MUST record, with actor and time: create, item add/remove (with identifiers), note edits, submit, approve, send back (with comment), schedule, unschedule, publish (stating whether approval was skipped), name or version changes, ownership and editor changes, and archive.

#### Images in published notes

- **FR-026**: When a snapshot is rendered, every image whose source is not already a Plane asset MUST be copied into Plane storage and served from the changelog's public asset path. Public surfaces MUST NOT hotlink third-party or internal URLs.
- **FR-027**: **[Decision]** Image copying MUST be safe to run on the server:
  - it MUST only fetch `http`/`https` URLs;
  - it MUST check the resolved address of the first request and of every redirect (at most 5 redirects);
  - it MUST refuse loopback, link-local, cloud-metadata, multicast and unspecified addresses at all times;
  - it MUST refuse other private or reserved ranges unless the host or range is on the workspace's **internal image hosts** list;
  - it MUST enforce the 10 MB maximum size (configurable per instance) and a 30-second timeout.
- **FR-028**: **[Decision]** A copied file MUST be stored only if its content is actually a supported raster image (PNG, JPEG, GIF, WebP). The type the source declares MAY be ignored, and the stored type MUST be the detected type, never the declared one. SVG, HTML and all other types MUST be refused. Copied images MUST be served with headers that stop browsers from interpreting them as anything other than an image.
- **FR-029**: **[Decision]** When an image copy fails, the image MUST be removed from the public snapshot (alt text is kept). The **publish log** in the release MUST record the image URL, the result (HTTP status code or a failure category such as "timeout", "too large", "blocked address", "not an image") and the time. The publish log MUST NOT record the response body.
- **FR-030**: Only workspace admins MUST be able to edit the internal image hosts list. Every change to it MUST be recorded with actor and time. Cloud-metadata and loopback addresses MUST be refused even if they are listed. The instance administrator MUST be able to turn internal image hosts off for the whole instance (default: off on Cloud, on for self-managed).

#### Public changelog (Space)

- **FR-031**: Workspace admins MUST be able to enable or disable the changelog and set a title, logo, accent color and an optional "Back to product" link. The changelog MUST be served at `/{workspace_slug}/changelog` on the Space host, with release pages at `/{workspace_slug}/changelog/{version-slug}`.
- **FR-032**: The changelog page MUST list published releases newest first, with their sections, images and a reaction count for each entry. Audience-targeted releases, sections and items MUST NOT appear on the page, release pages, feed or email.
- **FR-033**: **[Decision]** The system MUST provide a feed (RSS 2.0, with an Atom alternative) at `/{workspace_slug}/changelog/feed.xml` containing the last 50 **published** releases, with full sanitized note content. The feed MUST NOT list scheduled or any other unpublished releases.
- **FR-034**: Readers MUST be able to subscribe by email with double opt-in, using a confirmation link valid for 48 hours. On publish, each confirmed subscriber MUST receive one email per release, without audience-targeted content. Every email MUST include a one-click unsubscribe that works without signing in. Subscription requests MUST be rate-limited.
- **FR-035**: The public surfaces MUST meet the performance targets in SC-005 and SC-006. **[Decision]** Responses shared through caches or the CDN MUST contain only public, published content. Any response whose content depends on the reader (preview, identified reader, audiences, per-reader unread state) MUST NOT be stored in any shared cache, and MUST be marked private and not cacheable.
- **FR-036**: Publishing, unpublishing, archiving, editing a published release, disabling the changelog and changing its branding MUST make the public surfaces reflect the change within 5 minutes at most.

#### Preview

- **FR-037**: A reader who is signed in to Plane as a workspace Member or Admin MUST see, on the changelog page, release pages and widget, the draft, in-review, approved and scheduled releases they can open in Plane, in place, with a "Preview" ribbon. Preview content MUST NOT be shown to Guests, anonymous readers or members of other workspaces, and MUST NOT appear in the feed or email.

#### In-app widget

- **FR-038**: The widget settings MUST show an embed snippet containing the workspace slug and the public **widget key** (`pcw_` + 32 hex characters), which is generated when the changelog is enabled. Workspace admins MUST be able to regenerate the key, and the old key MUST stop working immediately.
- **FR-039**: The widget MUST show a "What's new" badge, an unread count, and a panel with the latest 20 entries the reader may see.
- **FR-040**: **[Decision]** The customer's backend MUST be able to identify a reader with a signed token containing `sub`, `email`, `name`, `audiences` and an expiry of at most 24 hours. The token MUST be signed with a separate server-side **identify secret**, never with the public widget key. The identify secret MUST be shown only to workspace admins, kept out of the embed snippet, and rotatable (the old secret stops working immediately). Tokens MUST be refused if they use any signing method other than the one required, are unsigned, have expired, last longer than 24 hours, or name another workspace. A refused token MUST make the reader anonymous. The docs MUST show minimal Node and Python examples that sign the token on the server.
- **FR-041**: Identified readers MUST see entries targeted to any audience in their token, MUST have a per-reader unread count, MUST be able to leave one emoji reaction per entry (replaceable), and MUST be able to send feedback on an entry.
- **FR-042**: Feedback MUST create an Intake item in the configured feedback project, titled `Feedback on <release> — <entry>`, with the reader's name and email as the requester and the release linked. Anonymous readers MAY react (one per browser per entry, rate-limited) but MUST NOT be able to send feedback. Feedback MUST be rate-limited per reader and per workspace, and the feedback content MUST be treated as untrusted and sanitized.

#### Audiences

- **FR-043**: Workspace admins MUST be able to create, rename and delete audiences (key plus display name). Keys MUST be unique per workspace.
- **FR-044**: Owners and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content is public. A targeted release MUST appear only in the widget, and only to identified readers in a matching audience. **[Decision]** Deleting an audience MUST NOT make content public that was targeted only to it. That content MUST remain hidden from everyone until it is re-targeted.

#### Access and governance

- **FR-045**: Permissions MUST follow this table:

  | Action | Who |
  |---|---|
  | View Releases in the app | Workspace Members and Admins |
  | Create a release | Workspace Members and Admins |
  | Edit name, version, items, sections, notes, audiences | Owner, editors, workspace admins |
  | Edit a Release note from the work item | Anyone who can edit the work item |
  | Submit for review | Owner, editors |
  | Approve / send back | Approvers, except on releases they own or edit |
  | Publish / schedule / unschedule | Owner, editors, once allowed to publish (FR-017 to FR-019) |
  | Archive | Owner, workspace admins |
  | Changelog settings, widget key, identify secret, audiences, approvers, internal image hosts | Workspace admins |
  | Read the changelog, feed and widget (public content) | Anyone |
  | Preview unpublished releases on Space | Signed-in workspace Members and Admins |

- **FR-046**: Programmatic access (workspace API keys, e.g. for CI pipelines that create releases and add items) MUST apply the same release-level rules as the person the key belongs to. That includes FR-005 (only items they can view) and FR-017 (no approving their own or edited releases).
- **FR-047**: The feature MUST be behind a `releases` feature flag (Cloud: beta workspaces from 2027-03-08, everyone at GA). Self-managed 1.15 ships it on, and instance admins MUST be able to turn it off.

### Key Entities *(include if feature involves data)*

- **Release**: a named, versioned collection of work items in a workspace. It has a status, an owner, a target date, a publish time, the approver and approval time, a parsed version (if any), a version slug, audience targeting, and the published snapshot with its version.
- **Release editor**: a workspace Member or Admin invited to edit a release (one record per person per release).
- **Release item**: a work item in a release. It has a section, an order, audience targeting, and who added it. Unique per release.
- **Release section**: a named group in a release (New, Improved, Fixed, Other, or custom), with an intro text, an order and audience targeting.
- **Release note (on a work item)**: rich text of up to 2,000 characters on each work item, with a plain-text copy for search.
- **Published snapshot**: the frozen, sanitized content of a published release, which every public surface reads.
- **Publish log**: per-publish results, including the outcome of each image copy.
- **Release activity**: the audit trail of every action on a release.
- **Changelog settings** (one per workspace): enabled, branding, widget key, identify secret, approval required, patch exemption, approvers, section map, feedback project, internal image hosts.
- **Changelog audience**: a key and display name for a group of the customer's own users.
- **Changelog subscriber**: an email address with its confirmation and unsubscribe state.
- **Changelog reaction**: one emoji per reader (identified reader id, or anonymous browser id) per entry.
- **Release note image**: an image copied into Plane storage for a published release, served from the changelog's public asset path.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 50 items from 5 projects (picker plus one paste) in under 5 minutes.
- **SC-002**: 100% of items added to a release show either a written Release note or a draft immediately, without anyone retyping a title.
- **SC-003**: 100% of published releases have an activity trail showing who submitted, approved (or why approval was skipped) and published them.
- **SC-004**: Scheduled releases become visible on every public surface within 60 seconds after their publish time. In embargo testing, 0 public requests made before the publish time return any part of the release (page, release page, feed, widget, email, asset URL, webhook).
- **SC-005**: Changelog page time to first byte is under 200 ms at p95, measured at the edge, for public (anonymous) reads.
- **SC-006**: Public widget entries load in under 150 ms at p95, measured at the edge, with a cache hit ratio of at least 95% for anonymous widget reads. Identified readers' entries load in under 400 ms at p95.
- **SC-007**: In audience and preview testing, 0 responses served to anonymous readers or to readers outside an audience contain targeted or unpublished content, including when requests alternate with identified or signed-in readers on the same URLs.
- **SC-008**: At least 95% of image links from the supported sources (GitHub, Figma, Google Drive, Confluence, configured internal hosts) are copied and shown on the published page without the editor re-uploading anything. 0 image fetches reach a blocked address class.
- **SC-009**: Within 3 months of GA, at least 30% of beta workspaces that turned on the changelog have published 3 or more releases, and at least 25% of releases are assembled with paste.
- **SC-010**: Support tickets about turning modules into release notes fall by 50% in the two quarters after GA.

## Assumptions

### Decisions on PRD conflicts *(security and embargo)*

1. **Feed lists only published releases** (changes PRD FR-21). Listing scheduled releases with a future `pubDate` would show titles and notes before the embargo, which goes against Goal 4 and Tidewell's main requirement. Scheduled releases appear in the feed within the publish minute instead.
2. **A separate identify secret** (changes PRD FR-26). The widget key appears in every customer's page source. If it were also the signing key for identify tokens, anyone could forge tokens with any `audiences` value and read all targeted content (against Goal 5), and could also send feedback as any person. The key stays public, and a separate secret, shown only to admins and rotatable, signs tokens. Setup stays a copy-paste: the snippet holds the key, and the backend example holds the secret.
3. **No shared caching of reader-dependent responses** (changes PRD §7.2). A cache keyed on the path alone, ignoring who is asking, would store a preview or an identified reader's response and then serve it to anonymous readers, leaking embargoed and targeted content. Shared caches and the CDN serve only anonymous public responses. Identified and preview responses are computed per request and marked private. The targets for identified readers in SC-006 are set to match.
4. **Safe image copying** (changes PRD §7.3). The PRD accepts any declared content type and stores that type. It also logs the first 200 bytes of failed responses and allows fetching private networks. Combined, these would let a note author make the server fetch internal services (including cloud metadata), read their responses through the publish log, and host HTML or script on a public Plane URL. The spec keeps the partners' needs (redirects, `application/octet-stream`, internal wikis on an admin-managed list) but checks every address, refuses dangerous ranges always, detects the real image type, logs only status or category, and drops failed images instead of hotlinking them.
5. **Approvers cannot approve releases they edit** (extends PRD FR-14). Otherwise an editor who is also an approver could approve their own work, and review would mean nothing.
6. **Patch exemption is a setting and is re-checked** (extends PRD FR-15). Because the version is free text and editable, someone could avoid review by labelling a release `4.0.1` and renaming it later. The exemption is re-checked whenever the version changes, recorded in the activity, and can be turned off by admins (it defaults to on, as in the PRD).
7. **Edits after approval stay approved but are visible** (keeps PRD FR-16). Approvers get a "changed since approval" indicator with the differences, so Tidewell can audit the edits without re-approving on every comma.
8. **Cross-project note editing is narrow** (keeps PRD FR-10). Release editors can edit only the Release note field of items in their release, and see only the fields listed in FR-012. Paste resolves only items the paster can view, so items from private projects enter a release only through someone who can see them. Failures are reported uniformly, so paste cannot confirm whether private items exist.
9. **Deleting an audience fails closed**: content targeted only to a deleted audience stays hidden and does not become public.

### Decisions on the PRD's open questions

- **Section map** stays workspace-wide for GA (open question 1).
- **Reaction counts** are shown publicly on the changelog page, as PRD FR-20 states (open question 2). Admins can hide them with a branding toggle.
- **Archived releases** are not removed from emails already sent, but their links return "not found" (open question 3).
- **Widget theme** follows the host page's light/dark preference, with an admin override (open question 4).
- **Feed size** is fixed at 50 for GA (open question 5). The changelog page itself is paginated, so older releases remain reachable.

### Other assumptions

- The changelog is in one language per workspace. Custom domains, translations, AI-written notes, Git provider release sync, deployment tracking and per-project changelogs are out of scope (PRD non-goals).
- An anonymous reader's unread state and reaction identity are kept in the reader's browser; nothing personal is stored server-side for anonymous readers.
- "Within the minute" means a release is visible no later than 60 seconds after its publish time, and never before it.
- The release-note rich text uses the same editor and sanitization rules as other Plane rich-text fields, with images limited to the types in FR-028.
- Existing Plane capabilities are reused: Space public pages and session reading, file storage and public asset serving, Intake, webhooks, transactional email, and background scheduling.
- Rate limits (subscription, reactions, feedback) use reasonable defaults: 5 subscription requests per email address per hour, 60 reactions per reader per hour, and 10 feedback items per reader per hour. These can be tuned per instance.
- One migration adds the new data and the Release note field, with no backfill.
