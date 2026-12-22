# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Releases & Public Changelog' (doc rev 6, 2026-12-03; Jira epic PRJ-2214): a workspace-level release object assembled from work items across projects, a per-work-item Release note field, a release editor, review & scheduled publishing, a public changelog page and feed, an embeddable in-app 'What's new' widget with identified readers and audiences, subscriber email, and workspace changelog settings."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release from work items across projects (Priority: P1)

A release manager (workspace Member) opens *Releases* in the workspace, creates a release (name `Web`, version `3.8.0`, target date) and becomes its owner. They add work items with a search picker and by pasting a column of up to 500 work-item identifiers or links copied from a spreadsheet. Plane resolves the pasted list, shows the resolved rows, and lists the entries it could not add so they can be corrected. The owner invites a colleague as an editor.

**Why this priority**: The release object and its item list are the foundation every other story builds on. On its own it already replaces the "module bent into a release" workaround and the spreadsheet.

**Independent Test**: Create a release, add items from three projects by picker and by paste (including some invalid identifiers), invite an editor, and confirm the list, the not-added report and the release activity feed.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with name, version and target date, **Then** the release exists in `draft` status with them as owner, and the activity feed records the creation.
2. **Given** a draft release, **When** the owner pastes 46 identifiers (e.g. `WEB-1412`, `API-388`, `BILL-97`), 3 of which do not exist or are in projects the owner cannot access, **Then** 43 items are added and the 3 entries are listed as "not found or not accessible" with the same message whether the item doesn't exist or isn't accessible.
3. **Given** a pasted list containing the same identifier twice, or an item already in the release, **When** it is submitted, **Then** the item appears only once and the duplicate is reported as "already in release".
4. **Given** a pasted list of more than 500 entries, **When** it is submitted, **Then** it is rejected with a message stating the 500-entry limit and nothing is added.
5. **Given** a work item already in release `3.8.1`, **When** it is added to release `3.7.4`, **Then** it belongs to both releases.
6. **Given** the owner, **When** they invite a workspace Member as editor, transfer ownership, or remove an item before publishing, **Then** each change takes effect and appears in the activity feed with actor and time.
7. **Given** a workspace Guest, **When** they try to open Releases, **Then** access is denied.
8. **Given** the Releases list, **When** a user filters by status, project, owner or target date, **Then** only matching releases are shown, ordered by parsed version (highest first) then target date; releases whose version is not `MAJOR.MINOR.PATCH` sort after parsed ones by target date.

---

### User Story 2 - Write release notes from the work (Priority: P1)

Every work item has a short *Release note* field. Contributors fill it in from the work item while they work. In the release editor, each item row shows identifier, title, state, assignees, labels and the Release note; empty notes show a *Draft from work item* built from the title and the first paragraph of the description. Owners and editors rewrite notes directly in the release editor, including for items in projects they are not members of; the change is saved to the work item and appears in its activity. Items are grouped into sections by label (default `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*, otherwise *Other*); editors drag items between sections, reorder them, add a section intro and add images.

**Why this priority**: Notes drafted from tracked work (no retyping) are the core value proposition; without them there is nothing to publish.

**Independent Test**: With a release containing items from several projects, verify drafts appear for empty notes, edit a note from the work item and from the release editor (as an editor who isn't a project member), move an item between sections, and confirm the work item's field and activity reflect the edit.

**Acceptance Scenarios**:

1. **Given** an item with an empty Release note, **When** it is shown in the release editor, **Then** the row shows a draft composed of its title and the first paragraph of its description, visibly marked *Draft from work item*.
2. **Given** a release editor who is not a member of the item's project, **When** they edit that item's Release note in the release editor, **Then** the note is saved on the work item and the work item's activity records the editor as actor.
3. **Given** the same editor, **When** they try to change any other field of that work item or open it in the project, **Then** they cannot (the release editor grants only the release-row view and Release-note editing for items in the release).
4. **Given** a Release note longer than 2,000 characters (visible text), **When** it is saved, **Then** it is rejected with the limit shown.
5. **Given** an item labelled `bug` and the default section map, **When** it is added, **Then** it appears under *Fixed*; an item with no mapped label appears under *Other*.
6. **Given** a note, **When** the editor uploads an image, pastes an image, or pastes an image link (GitHub, Figma export, Google Drive, Confluence, or an internal wiki), **Then** the image shows in the editor.

---

### User Story 3 - Review, approve and publish (Priority: P1)

An editor submits a release for review. An approver reviews the rendered notes and approves it or sends it back with a comment. Once approved, the owner or an editor publishes it now or schedules it for a date, time and time zone. Scheduled releases go live on the minute. Patch releases (version `X.Y.Z` with Z > 0, e.g. `3.8.1`) can skip review when the workspace allows it, so an on-call engineer can ship a hotfix note at 2am.

**Why this priority**: Controlled, auditable publishing (including embargoed launches) is what makes the public surfaces safe to use.

**Independent Test**: Take a release through draft → in review → sent back → in review → approved → scheduled → published, and a patch release from draft → published, checking permissions at each step and the activity feed.

**Acceptance Scenarios**:

1. **Given** "Require approval" is on and a `3.8.0` release in `draft`, **When** the owner tries to publish, **Then** publishing is refused until the release is approved.
2. **Given** a release `in_review`, **When** an approver who is neither its owner nor one of its editors approves, **Then** status becomes `approved` and the activity feed records approver and time; **When** the owner or an editor tries to approve, **Then** it is refused.
3. **Given** a release `in_review`, **When** an approver sends it back with a comment, **Then** status returns to `draft` and the comment is shown in the activity feed.
4. **Given** an approved release, **When** an editor schedules it for 2027-03-22 09:00 Europe/Oslo, **Then** status is `scheduled` and it becomes public at 09:00:00–09:00:59 Oslo time, not earlier.
5. **Given** a scheduled release, **When** it is unscheduled, **Then** it returns to `approved` (or `draft` for a patch release that skipped review).
6. **Given** an approved or scheduled release, **When** an editor edits note text, section intros or order, **Then** the approval stays in place and every edit appears in the activity feed.
7. **Given** an approved or scheduled release, **When** an editor adds an item, removes an audience restriction (making content public), or changes the version so that it becomes a patch version, **Then** the release returns to `draft` (unscheduled if scheduled) and must be re-approved; the activity feed records why.
8. **Given** approval is required, "patch releases skip review" is on, and a draft release `3.8.1`, **When** the owner or an editor clicks Publish, **Then** it publishes without review and the activity feed marks it "published without review (patch)".
9. **Given** a workspace admin turned "patch releases skip review" off, **When** a patch release is published from draft, **Then** it is refused until approved.
10. **Given** a release is published, **Then** it appears on the changelog page, release page, feed and widget, confirmed subscribers receive exactly one email, the workspace `release.published` webhook event fires once, and the activity feed records the publish.

---

### User Story 4 - Public changelog page, feed and email (Priority: P2)

A workspace admin turns on the changelog and sets title, logo, accent colour and an optional "Back to product" link. Anyone can read the changelog page, individual release pages and the RSS/Atom feed, and subscribe for email updates with double opt-in.

**Why this priority**: The public page is the first customer-facing surface and replaces Headway/Beamer for most teams; it depends on P1 stories.

**Independent Test**: Enable the changelog, publish two releases (one with an audience-targeted section), then check page, release page, feed, subscription confirmation, the publish email and unsubscribe as an anonymous visitor.

**Acceptance Scenarios**:

1. **Given** the changelog is enabled, **When** an anonymous visitor opens the workspace changelog, **Then** published releases are listed newest first with sections, images and reaction counts, and audience-targeted sections/items are absent.
2. **Given** a release that is draft, in review, approved or scheduled, **When** an anonymous visitor requests its release page, the feed, the page, the widget, or any of its images, **Then** nothing about it is returned and the release page responds "not found", indistinguishable from a version that never existed.
3. **Given** the feed, **When** fetched, **Then** it contains at most the 50 most recently published releases with full public notes per item, and never contains unpublished or scheduled releases.
4. **Given** a visitor subscribes with an email, **When** they click the confirmation link within 48 hours, **Then** they are subscribed; after 48 hours the link is rejected. The subscribe response is the same whether or not the address was already subscribed.
5. **Given** a published release, **When** subscriber emails go out, **Then** each confirmed, not-unsubscribed subscriber receives one email without audience-targeted content and with a one-click unsubscribe link that works without signing in.
6. **Given** a published release is archived, **Then** it disappears from page, feed and widget within 1 minute and its URL returns "not found".
7. **Given** a published release whose name or version is corrected, **Then** page and feed show the correction within 1 minute and no new email is sent.
8. **Given** the changelog is disabled, **Then** page, release pages, feed, widget and subscribe all respond "not found".

---

### User Story 5 - Preview unpublished releases in place (Priority: P2)

Before submitting, an editor opens the public changelog while signed in to Plane and sees the draft, in-review, approved and scheduled releases rendered in place with a "Preview" ribbon, exactly as readers will see them. To preview inside the widget on a customer's staging app, they use a short-lived preview link generated from the release editor.

**Why this priority**: Reduces publishing mistakes; not required to publish.

**Independent Test**: As a signed-in workspace Member, open the changelog and see previews; as an anonymous visitor (same network, same URL, immediately after), confirm no preview content appears.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member or Admin, **When** they open the changelog page or a release page, **Then** unpublished releases appear with a "Preview" ribbon.
2. **Given** that preview was just shown, **When** an anonymous visitor or a Guest requests the same URL, **Then** they receive only public content (preview responses are never served from any shared cache).
3. **Given** an editor generates a widget preview link for a release, **When** it is opened within its validity (1 hour) on a page embedding the widget, **Then** the widget shows that release with a "Preview" ribbon; after expiry or when the release is archived it shows nothing extra.

---

### User Story 6 - In-app "What's new" widget with identified readers and audiences (Priority: P2)

A workspace admin copies the widget snippet into their product. The widget shows a "What's new" badge, unread count and the latest 20 entries. The customer's backend identifies logged-in users with a signed token carrying their user id, email, name and audiences, so readers in `enterprise` see entries targeted to `enterprise`, keep a per-reader unread count, react with an emoji and send feedback that lands as an Intake item in the workspace's feedback project.

**Why this priority**: High value for in-app announcement users (Corvid), but builds on published content.

**Independent Test**: Embed the widget on a test page; load anonymously, then identified with and without the `enterprise` audience; react, send feedback; regenerate keys and verify old ones stop working.

**Acceptance Scenarios**:

1. **Given** the snippet with a valid public widget key, **When** the page loads anonymously, **Then** the widget shows up to 20 latest public entries and an unread badge.
2. **Given** a token signed with the workspace's identify secret and `audiences: ["enterprise"]`, **When** the widget loads, **Then** entries targeted to `enterprise` (whole release, section or item) appear in addition to public entries; with no `enterprise` audience they do not.
3. **Given** a token signed with anything other than the current identify secret (including the public widget key), expired, with `exp` more than 24 hours after issue, or malformed, **Then** the reader is treated as anonymous and no targeted content is returned.
4. **Given** an identified reader, **When** they react with an emoji, **Then** at most one reaction per reader per entry is kept (a new emoji replaces the old). **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created in the feedback project with the reader's name and email as requester and the release linked.
5. **Given** an anonymous reader, **When** they react, **Then** the reaction is counted at most once per browser per entry; **When** they try to send feedback, **Then** they are asked to sign in to the customer's product and nothing is created.
6. **Given** a workspace admin regenerates the widget key or the identify secret, **Then** requests using the old value stop working immediately (no cached response is served for the old key beyond 1 minute).
7. **Given** no feedback project is configured, **Then** the feedback action is hidden in the widget.

---

### User Story 7 - Audiences and targeting (Priority: P3)

Workspace admins define audiences (key and display name). Owners and editors target a whole release, a section or a single item to one or more audiences; untargeted content is public.

**Why this priority**: Needed for Corvid-type use, but the changelog is useful without it.

**Independent Test**: Define `enterprise`, target one section of a release, publish, and verify the page, feed and email omit it while identified `enterprise` readers see it in the widget.

**Acceptance Scenarios**:

1. **Given** a release targeted entirely to `beta`, **When** published, **Then** it does not appear on the page, feed or email at all, and appears in the widget only for readers with `beta`.
2. **Given** an audience still used by releases, **When** an admin deletes it, **Then** they are warned with the number of affected releases; targeted content stays hidden from everyone (it does not become public).

---

### User Story 8 - Images in notes that work for readers (Priority: P3)

Editors paste image links from GitHub, Figma exports, Google Drive, Confluence or an internal wiki. At publish, Plane copies each external image into Plane storage so public pages never hotlink third-party or internal URLs. Images on intranet hosts are copied only from hosts the workspace admin configured as internal image hosts, and only on deployments whose instance admin enabled that capability.

**Why this priority**: Important for Ostara/Tidewell adoption, but releases can publish with uploaded images only.

**Independent Test**: Publish a release with an uploaded image, a redirecting public link, an `application/octet-stream` image, an internal-wiki link (with and without the host configured), an HTML page disguised as an image, and an oversized file; check the rendered page and the publish log.

**Acceptance Scenarios**:

1. **Given** a public image link that redirects up to 5 times to a signed storage URL, **When** the release is published, **Then** the image is copied and the public page references the Plane copy.
2. **Given** an image served as `application/octet-stream` whose bytes are a PNG, JPEG, GIF or WebP, **Then** it is copied and served as that image type.
3. **Given** a link whose content is not one of the accepted image formats (e.g. HTML, SVG, script), larger than 10 MB, or slower than 30 s, **Then** it is not copied, the image is omitted from the public render, and the publish log shows the URL, HTTP status and a short failure reason (no response content).
4. **Given** a link (or any redirect hop) that resolves to a private, loopback, link-local or cloud-metadata address that is not within the configured internal image hosts, **Then** the fetch is refused before any request is sent to that address and logged as "blocked destination".
5. **Given** an internal host `wiki.ostara.internal` configured by the workspace admin and allowed by the instance admin, **Then** images from it are copied the same way as public images.

---

### Edge Cases

- Version is free text (≤ 40 characters): `2027.04`, `Web Spring`, `v3.8.0`; only `MAJOR.MINOR.PATCH` with optional `v` is parsed for the badge, sorting and patch detection. Two releases with the same version slug get distinct slugs (suffix `-2`, `-3`).
- Version or name edited after publishing: the release keeps its old URL working as a redirect to the new slug; no new email or webhook.
- A work item in a published release is later deleted, moved, or its note edited: the published release is unaffected (it shows the snapshot taken at publish). Re-rendering a published release after an edit uses current notes and omits items that no longer exist.
- Removing items after publishing is not allowed; to change a published release, editors edit notes/sections (which re-renders) or archive it.
- A scheduled publish time in the past at scheduling time is rejected; a time zone that has a DST gap/overlap resolves to the first valid instant and the resolved UTC time is shown before confirming.
- Publish worker down or delayed: the release stays non-public until it actually publishes; a release is never published twice (no duplicate emails or webhooks), and a release that was unscheduled or archived just before the run is not published.
- Release has no items or all notes are empty: publishing is refused with a message.
- Items still showing *Draft from work item* at publish: the publish/approve dialog lists them so the approver/publisher sees exactly what text will go out.
- Approver is also the owner or an editor: they cannot approve; if the workspace has no other eligible approver, the UI says so.
- An owner is removed from the workspace or demoted to Guest: ownership passes to the workspace admin who handles the removal (or the earliest-joined admin) and the activity feed records it; removed editors lose access.
- Feedback project deleted or archived: feedback is disabled in the widget until an admin picks another project.
- Subscriber email address that bounces or unsubscribes: no further emails; resubscribing requires a new double opt-in.
- Abusive traffic on public endpoints (subscribe, react, feedback): rate-limited per IP and per reader.
- The release editor grants a non-member editor visibility of the item row fields only for items in that release; the search picker never returns items from projects the user cannot access.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: System MUST let workspace Members and Admins create releases with name, version (free text, max 40 characters), optional target date; the creator becomes owner and the status starts at `draft`. Statuses are `draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`.
- **FR-002**: System MUST parse versions matching `MAJOR.MINOR.PATCH` (optional `v` prefix) for a version badge, sorting, and patch detection (PATCH > 0); other versions remain valid but unparsed.
- **FR-003**: The owner MUST be able to invite any workspace Member or Admin as editor, remove editors, and transfer ownership; workspace admins can also transfer ownership.
- **FR-004**: Users MUST be able to add items via a search picker that returns only work items in projects the user can access.
- **FR-005**: Users MUST be able to paste up to 500 work-item identifiers (`PROJ-123`) or work-item links in one action; entries are resolved within the workspace and added only if the work item is in a project the user can access (projects they are a member of, or projects open to all workspace members). Unresolved or inaccessible entries are reported with one indistinguishable "not found or not accessible" message; duplicates are reported as such.
- **FR-006**: A work item MAY belong to several releases; items MAY be removed from a release until it is published.
- **FR-007**: The Releases list MUST support filters by status, project, owner and target date, sorted by parsed version then target date.
- **FR-008**: Name and version MUST be editable at any time, including after publishing; public surfaces update within 1 minute and no new email or webhook is sent.
- **FR-009**: Archiving a published release MUST remove it from page, feed and widget; its URL then returns "not found". Owner and workspace admins can archive.
- **FR-010**: Guests MUST have no access to Releases. The feature is available only where the `releases` feature is enabled for the workspace/instance.

**Release notes**

- **FR-011**: Every work item MUST have a *Release note* field (rich text, max 2,000 visible characters), shown under the description in detail and peek views, editable by anyone who can edit the work item; changes appear in the work item's activity.
- **FR-012**: The release editor MUST show for each item: identifier, title, state, assignees, labels and Release note; empty notes show a draft from the title plus first description paragraph, marked *Draft from work item*.
- **FR-013**: Release owners and editors (and workspace admins) MUST be able to edit the Release note of any item in the release from the release editor regardless of project membership; this grants no other access to the work item.
- **FR-014**: Items MUST be grouped into sections by label using the workspace section map (default `feature`→*New*, `improvement`→*Improved*, `bug`→*Fixed*, unmapped→*Other*; first matching mapping in section-map order wins when an item has several mapped labels). Editors can move and reorder items, add/rename/reorder sections and write a section intro.
- **FR-015**: Notes MUST support uploaded images, pasted images and pasted image links.
- **FR-016**: All note and intro content shown on public surfaces, email and widget MUST be sanitized to a safe subset of formatting (no scripts, event handlers, embedded frames, forms or style injection).

**Review & publishing**

- **FR-017**: Workspace setting "Require approval before publishing" MUST default to on. Approvers are workspace admins plus Members listed in changelog settings.
- **FR-018**: Owners and editors MUST be able to submit (`draft`→`in_review`); approvers approve (`approved`) or send back with a required comment (`draft`). An approver MUST NOT approve a release they own or edit.
- **FR-019**: Workspace setting "Patch releases skip review" (default on) MUST let owners/editors publish or schedule a patch release directly from `draft` when approval is required; when off, patch releases follow normal review. Patch publishes without review are labelled in the activity feed.
- **FR-020**: While `approved` or `scheduled`, editors MAY edit note text, section names/intros and ordering without losing approval. Adding items, widening visibility (removing an audience restriction from a release, section or item), or changing the version so it newly qualifies as a patch MUST return the release to `draft` (unscheduling it) for re-approval.
- **FR-021**: Owners and editors MUST be able to publish now or schedule (date, time, IANA time zone) once approved (or from draft for patch releases when allowed). Scheduled releases MUST become public within the same minute as the scheduled time and never before. Unscheduling returns to `approved` (or `draft` for patch releases that skipped review).
- **FR-022**: Publishing MUST create an immutable published snapshot of the rendered public notes (with audience tags) that all public surfaces and email read from; later work-item edits do not change it. Editing a published release regenerates the snapshot.
- **FR-023**: Publishing MUST be exactly-once per snapshot version: no duplicate emails or webhook events even under retries or concurrent triggers, and a release unscheduled or archived before the publish run MUST NOT be published.
- **FR-024**: Publishing MUST fan out to page, feed, widget, subscriber email (confirmed subscribers only) and the workspace `release.published` webhook event.
- **FR-025**: The release activity feed MUST record with actor and time: creation, item add/remove (with identifiers), note edits, editor/owner changes, submit, approve, send back (with comment), schedule/unschedule, publish (and whether review was skipped), version/name changes, audience changes, archive, and automatic returns to draft.

**Public changelog**

- **FR-026**: Workspace admins MUST be able to enable/disable the changelog and set title, logo, accent colour and optional "Back to product" link (http/https only). Changelog URL: `/{workspace_slug}/changelog`; release pages: `/{workspace_slug}/changelog/{version-slug}` on the Space host.
- **FR-027**: The changelog page MUST list published releases newest first with sections, images and public reaction counts, excluding audience-targeted content.
- **FR-028**: An RSS 2.0/Atom feed MUST list the last 50 published releases with full public notes; it MUST NOT include scheduled or other unpublished releases.
- **FR-029 (Embargo)**: Before a release's publish time, nothing about it (existence, name, version, slug, notes, images, scheduled time) MUST be retrievable by anyone outside the workspace through any surface — page, release page, feed, widget, email, webhook, asset URL, or error messages.
- **FR-030**: Readers MUST be able to subscribe by email with double opt-in (link valid 48 hours); subscribe responses MUST NOT reveal whether an address is already subscribed; every email MUST contain one-click unsubscribe.
- **FR-031**: Public pages, feed and anonymous widget responses MUST be shareable by caches/CDN for up to 5 minutes, but publish, edit of a published release, archive, changelog disable and key rotation MUST make the change visible within 1 minute.
- **FR-032**: Responses that depend on the requester — preview content, identified-reader content (audiences), per-reader unread state and own reactions — MUST NEVER be stored in or served from a cache shared between requesters; audience-specific entry lists MAY be shared only among readers with exactly the same audience set.

**Preview**

- **FR-033**: Signed-in workspace Members and Admins MUST see unpublished (draft, in review, approved, scheduled) releases on the changelog page and release pages, marked "Preview"; Guests and non-members never do.
- **FR-034**: Widget preview MUST use a short-lived (1 hour) preview link created by a release owner/editor from the release editor, scoped to that release; the widget MUST NOT rely on the reader's Plane session from a third-party site.

**Widget**

- **FR-035**: Settings MUST show an embed snippet containing the workspace slug and a public **widget key** (`pcw_` + 32 hex characters) generated when the changelog is enabled; admins can regenerate it and the old key stops working immediately. The widget key is a public identifier, not a secret.
- **FR-036**: The widget MUST show a "What's new" badge, unread count and a panel of the latest 20 entries the reader may see.
- **FR-037**: The customer's app MUST be able to identify a reader with a token signed (HS256) with a separate **identify secret** — shown only to workspace admins, never in the snippet or any public response, regenerable — carrying `sub`, `email`, `name`, `audiences` and `exp` (at most 24 hours after issue). Tokens signed with the widget key or anything else MUST be rejected; invalid tokens degrade to anonymous.
- **FR-038**: Identified readers MUST see entries targeted to any of their audiences, have a per-reader unread count, react (one emoji per reader per entry) and send feedback. Anonymous readers can react (deduplicated per browser) but not send feedback.
- **FR-039**: Feedback MUST create an Intake item in the configured feedback project titled `Feedback on <release> — <entry>`, requester = reader's name and email from the verified token, release linked. Feedback text is plain text, max 5,000 characters.
- **FR-040**: Public write actions (subscribe, react, feedback) MUST be rate-limited per IP and per reader/browser.

**Audiences**

- **FR-041**: Workspace admins MUST be able to create, rename and delete audiences (key: lowercase letters, digits, hyphens, max 50; display name).
- **FR-042**: Owners and editors MUST be able to target a release, a section or an item to one or more audiences; untargeted content is public. Targeted content is excluded from page, feed and email and shown in the widget only to identified readers with a matching audience. Content targeted to a deleted audience stays hidden.

**Images**

- **FR-043**: At publish, each image in the notes not already stored in Plane MUST be copied into Plane storage and served from the changelog's public asset location; public surfaces MUST NOT reference the original URL. Images that fail to copy are omitted from the public render.
- **FR-044**: Image copying MUST follow at most 5 redirects, enforce 10 MB max (instance-configurable) and 30 s timeout, accept only PNG, JPEG, GIF and WebP determined from the content itself (not the declared type), and serve copies with the detected type and no possibility of being rendered as a document.
- **FR-045**: Image fetches MUST be refused — on the initial URL and on every redirect hop, checked against the address actually connected to — for loopback, link-local (including cloud metadata), private and other non-public addresses, unless the destination is within the workspace's internal image hosts; loopback, link-local/metadata and Plane's own service addresses are never allowed.
- **FR-046**: Internal image hosts (hostnames or CIDR ranges) MUST be configurable by workspace admins only when the instance admin has enabled the capability (off by default; not offered on Plane Cloud) and only within the ranges the instance admin permits.
- **FR-047**: The publish log MUST show, per image, the URL, outcome, HTTP status (if any) and a short failure reason; it MUST NOT include response content.
- **FR-048**: Image copies MAY be prepared before the publish time but MUST NOT be publicly retrievable until the release is published.

**Settings & rollout**

- **FR-049**: Workspace admins MUST manage: changelog on/off, branding, section map, approvers, require approval, patch skip review, feedback project, audiences, widget snippet and key, identify secret, internal image hosts (when allowed). All settings changes are recorded with actor and time.
- **FR-050**: Instance admins MUST be able to turn Releases off for the instance; when off, all release and changelog surfaces are unavailable.
- **FR-051**: The public API for CI pipelines MUST allow creating releases and adding items with the same permission rules as the app, acting as the API token's user.

### Key Entities *(include if feature involves data)*

- **Release**: A workspace-level versioned collection of work items with name, version (and parsed parts/slug), status, owner, editors, target date, publish time, approval record (who/when), audiences, published snapshot and snapshot version, publish log.
- **Release Editor**: A workspace Member/Admin invited to edit a release.
- **Release Item**: A work item in a release, with its section, order, who added it and audiences. One per (release, work item).
- **Release Section**: Named group in a release with intro, order and audiences.
- **Release Note (work-item field)**: Short rich-text public note on each work item, plus a plain-text version for search.
- **Changelog Settings**: One per workspace: enabled flag, branding, widget key, identify secret, approval settings, approvers, section map, feedback project, internal image hosts.
- **Changelog Audience**: Key and display name of a reader group defined by the customer.
- **Changelog Subscriber**: Email address, confirmation state and time, unsubscribe time.
- **Changelog Reaction**: One emoji per reader (identified id or anonymous browser id) per entry.
- **Release Note Image**: Copy of an image in Plane storage tied to a release.
- **Release Activity**: Audit entries for a release (actor, action, time, details).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 46 items from 5 projects (via paste) in under 5 minutes in moderated tests.
- **SC-002**: 100% of items added to a release show a note (written or draft) immediately, with no retyping.
- **SC-003**: 100% of published releases have an activity trail showing who submitted, approved (or that review was skipped for a patch) and published.
- **SC-004**: In embargo testing, 0 requests from outside the workspace (page, release URL guess, feed, widget, image URL, email, webhook) reveal anything about a scheduled release before its publish time; 99% of scheduled releases become public within the scheduled minute.
- **SC-005**: In audience testing, 0 audience-targeted entries reach readers without a matching audience, including when requests for different readers hit the same URL back-to-back; 0 forged identify tokens are accepted.
- **SC-006**: Changelog page time-to-first-byte p95 < 200 ms and widget entries p95 < 150 ms at the edge, with ≥ 95% of anonymous widget entry requests served from cache.
- **SC-007**: ≥ 95% of images linked from public hosts (GitHub, Figma, Google Drive, Confluence) and configured internal hosts are copied successfully on first publish; 0 requests reach blocked destinations.
- **SC-008**: Within one quarter of GA, ≥ 20% of eligible workspaces publish at least one release and the related support-ticket volume falls by 50%.
- **SC-009**: In a design-partner survey at GA, at least 3 of 4 partners state they can retire their separate changelog/announcement tool.

## Assumptions

Decisions made without stakeholder input (no one was available to answer questions). Several deliberately tighten the PRD where, as written, it would break its own Goal 4 (embargo) or Goal 5 (audience targeting) or open security holes; these are marked **(deviation)**.

- **Feed and scheduled releases (deviation)**: PRD FR-21 lists scheduled releases in the feed ahead of publish time. That contradicts Goal 4 (embargo) and Tidewell's "not a minute earlier". The feed lists only published releases; feed readers pick them up on their next poll.
- **Identify signing (deviation)**: PRD FR-26 signs identify tokens with the widget key, which is embedded in the public snippet, so anyone could forge tokens with any audiences and read targeted content or file feedback as anyone. A separate admin-only identify secret is used; setup is still a single copy of one value into the customer's backend.
- **Caching (deviation)**: PRD §7.2 caches all reads keyed on path only. Preview and identified responses would then be served to anonymous readers. Shared caching applies only to anonymous, non-preview content (or to identical audience sets); personal state is never shared-cached. Change propagation target is 1 minute.
- **Widget preview (deviation)**: PRD FR-22 reuses the Plane session in the widget on a customer's site. Using ambient Plane credentials from third-party pages is unsafe and unreliable in browsers; widget preview uses a short-lived preview link. Preview on the Space-hosted page uses the Plane session as in the PRD.
- **Image copy safety (deviation)**: PRD §7.3 stores images with whatever type the source reported, echoes the first 200 bytes of failed responses, and lets workspace admins add arbitrary CIDR ranges. This would allow server-side requests into the hosting network and stored content served from Plane's domain. Images are type-checked from their content, the publish log carries no response content, private destinations are blocked unless explicitly configured, and internal hosts require instance-admin enablement (off by default; not on Cloud, whose workers cannot reach customer intranets anyway).
- **Approval integrity (deviation)**: FR-16's "approval stays in place" applies to wording/ordering edits. Changes that widen what is published or who sees it (new items, removed audience restrictions, a version change that turns a release into a patch) require re-approval, otherwise review could be bypassed. Editors, not just owners, cannot approve their own releases. Patch skip-review is a separate workspace setting (default on) so Tidewell-style workspaces can require approval for everything.
- **Cross-project access**: Release owners/editors see limited row fields and edit only the Release note for items in their release regardless of membership (per Brightwater). Adding items, however, is limited to projects the adder can access (member projects or projects open to all workspace members); items from secret projects must be added by someone with access. Not-found and not-accessible are reported identically.
- **Drafts**: Draft text (title + first description paragraph) is published if not edited, as in the PRD; approve and publish dialogs list remaining drafts so nothing goes out unseen.
- **Open question 1**: Section map stays workspace-wide.
- **Open question 2**: Reaction counts are shown publicly on the changelog page (as PRD FR-20 already states).
- **Open question 3**: Archiving does not recall sent emails; links in them return "not found".
- **Open question 4**: The widget follows the host page's `prefers-color-scheme` (light and dark) at GA.
- **Open question 5**: Feed holds 50 releases; the changelog page paginates through all published releases.
- Release names/versions are not unique; version slugs are made unique per workspace.
- One changelog per workspace, one language; no custom domains, AI writing, Git tag sync, deployment tracking or per-project changelogs (PRD non-goals).
- Existing Plane capabilities are reused: Space public pages and session awareness, file storage, Intake, webhooks, transactional email, scheduled background jobs, and the existing workspace roles (Admin, Member, Guest) and API tokens.
- Performance targets are measured at the CDN in front of Space for Cloud; self-managed instances without a CDN are not held to the edge targets.
