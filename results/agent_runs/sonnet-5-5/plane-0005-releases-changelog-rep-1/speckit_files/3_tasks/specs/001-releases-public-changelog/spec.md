# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (Doc rev 6) — a workspace-level release object that collects work items from many projects, per-item release notes, review and scheduled publishing, a public changelog page and feed, an in-app 'What's new' widget with audience targeting, and subscriber email."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A release manager who is a workspace Member (not necessarily a member of every contributing project) creates a release with a name, version and target date, then adds work items from any project by searching or by pasting up to 500 identifiers or links copied from a spreadsheet. They invite a product marketer as editor.

**Why this priority**: Nothing else exists without a release that holds items. It is the foundation and the core pain point (modules and cycles bent into releases).

**Independent Test**: Create a release, paste 46 identifiers spanning 5 projects (some unknown), and verify 46 minus the unknown rows appear and the unknown ones are listed for correction.

**Acceptance Scenarios**:

1. **Given** a Member opens Releases, **When** they create a release named `Web`, version `3.8.0`, target date 2027-03-22, **Then** they are the owner and the release is in `draft`.
2. **Given** a release, **When** the owner pastes identifiers (`WEB-1412`, `API-388`) and work-item links, **Then** each resolvable item is added once, duplicates are ignored, and unresolvable entries are listed back for correction without blocking the rest.
3. **Given** a paste of more than 500 entries, **When** submitted, **Then** it is rejected with a clear message and nothing is partially added.
4. **Given** the owner, **When** they invite a workspace Member or Admin as editor or transfer ownership, **Then** the editor can edit the release and the new owner holds owner rights.
5. **Given** a Guest, **When** they try to open Releases, **Then** access is denied.
6. **Given** an item already in `3.8.1`, **When** it is added to `3.7.4`, **Then** it belongs to both releases.

---

### User Story 2 - Write and organize release notes (Priority: P1)

Every work item has a short Release note field. In the release editor each item row shows its identifier, title, state, assignees, labels and Release note; when the note is empty a deterministic draft built from the title and first description paragraph is shown, marked "Draft from work item". Owners and editors can write the note for any item in the release even if not a member of its project. Items are grouped into sections by label via the workspace section map, can be dragged between sections, and sections can have an intro. Notes support images by upload, paste, or image link.

**Why this priority**: The notes are the product; a first draft with no retyping is a stated goal.

**Independent Test**: Add items with and without Release notes, verify drafts and grouping, edit a note as an editor who is not in the item's project, and verify the work item shows the new note and an activity entry.

**Acceptance Scenarios**:

1. **Given** items with labels `feature`, `bug`, and an unmapped label, **When** the release is opened, **Then** they appear under *New*, *Fixed* and *Other*.
2. **Given** an item with an empty Release note, **When** shown in the editor, **Then** a draft from title and first paragraph appears marked "Draft from work item"; saving an edit stores a real note on the work item.
3. **Given** an editor who is not a member of the item's project, **When** they edit its Release note in the editor, **Then** only that field is changed, with activity recorded on the work item; no other access to the project is granted.
4. **Given** a contributor on a work item, **When** they edit the Release note from the work item detail or peek view, **Then** it saves, and notes over 2,000 characters are rejected.
5. **Given** an image link (GitHub, Figma export, Google Drive, Confluence, internal wiki), **When** pasted into a note, **Then** it renders in the editor.

---

### User Story 3 - Review, approve and publish (Priority: P1)

Owners/editors submit a release for review; approvers approve or send it back with a comment. Approved releases are published now or scheduled for a date, time and time zone. Patch releases skip review. Editors may keep polishing while approved or scheduled without re-approval. Scheduled releases go live within the minute they are due.

**Why this priority**: Controlled, embargo-safe publishing is the key requirement of Tidewell and Brightwater.

**Independent Test**: Walk one minor release through draft → in_review → approved → scheduled → published and one patch release through draft → published, and check the activity feed.

**Acceptance Scenarios**:

1. **Given** approval is required and a `3.8.0` release in `draft`, **When** the owner tries to publish, **Then** it is refused until the release is approved.
2. **Given** a release `in_review`, **When** an approver other than its owner approves, **Then** it becomes `approved`; **When** the approver is its owner, **Then** approval is refused.
3. **Given** an approver sends it back with a comment, **Then** it returns to `draft` with the comment visible to editors.
4. **Given** release `3.8.1` in `draft`, **When** the owner or an editor publishes it, **Then** it publishes without review.
5. **Given** an approved release, **When** it is scheduled for 2027-03-22 09:00 Europe/Oslo, **Then** it becomes `scheduled` and goes live at 07:00 UTC, no earlier and within one minute after.
6. **Given** a scheduled release, **When** unscheduled, **Then** it returns to `approved` (or `draft` for patch releases).
7. **Given** approval is switched off, **Then** owners and editors may publish major/minor releases from `draft`.
8. **Given** an approved/scheduled release, **When** editors change notes, **Then** the approval stands and every edit is in the activity feed.

---

### User Story 4 - Public changelog page and feed (Priority: P2)

Admins turn the changelog on and set title, logo, accent colour and optional "Back to product" link. Anyone on the internet can read the changelog page, individual release pages and a feed of the latest 50 published releases.

**Why this priority**: The customer-facing output; depends on publishing.

**Independent Test**: Publish a release; verify it on the page, release page and feed; archive it and verify 404 and removal.

**Acceptance Scenarios**:

1. **Given** the changelog is on, **When** anonymous visitors open the changelog, **Then** published releases show newest first with sections, images and reaction counts, excluding audience-targeted content.
2. **Given** a published release, **When** an editor fixes a typo in name or version, **Then** page and feed update without any new email.
3. **Given** a published release is archived, **Then** it disappears from page, feed and widget and its URL returns "not found".
4. **Given** the changelog is off or a release is not published, **Then** its pages and URLs reveal nothing and return the same "not found" as a non-existent one.
5. **Given** a published release, **When** later edited work items change, **Then** published notes do not change (they reflect what was published).
6. **Given** the feed, **Then** it is valid RSS/Atom with full HTML notes for the last 50 published releases and contains no scheduled, draft or unpublished release.

---

### User Story 5 - Preview unpublished releases in place (Priority: P2)

A signed-in workspace Member or Admin opening the public changelog, a release page or the widget sees draft, in-review, approved and scheduled releases they can open in Plane, rendered as readers will see them, with a "Preview" ribbon.

**Why this priority**: Lets writers verify real rendering before going live.

**Independent Test**: As a signed-in member see the draft with the ribbon; in a private window see nothing of it, including right after a member viewed it.

**Acceptance Scenarios**:

1. **Given** a signed-in member and a draft release, **When** they open the changelog, **Then** the draft shows with a "Preview" ribbon.
2. **Given** a signed-out visitor, a Guest, or a member of another workspace, **Then** no unpublished release or its existence is visible.
3. **Given** a member just viewed a preview, **When** an anonymous visitor loads the same URL, **Then** they never receive preview content.
4. **Given** preview in the widget on a staging app, **Then** the same rules apply.

---

### User Story 6 - Subscriber email updates (Priority: P2)

Readers subscribe with an email on the changelog page (double opt-in, confirmation valid 48 hours). On publish each confirmed subscriber receives one email per release without audience-targeted content, with a one-click unsubscribe.

**Why this priority**: Completes the "replace Headway/Beamer" outcome but is separable.

**Independent Test**: Subscribe, confirm, publish, verify one email; unsubscribe and publish again, verify none.

**Acceptance Scenarios**:

1. **Given** a new email, **When** submitted, **Then** a confirmation email is sent and the address receives updates only after confirmation within 48 hours; an expired link does nothing.
2. **Given** confirmed subscribers, **When** a release publishes, **Then** each receives exactly one email, including when the release is retried.
3. **Given** an email's unsubscribe link, **When** clicked, **Then** the subscriber is unsubscribed immediately with no further steps.
4. **Given** the page's subscribe form, **Then** responses do not reveal whether an address is already subscribed.
5. **Given** a published release is edited, **Then** no email is sent.

---

### User Story 7 - In-app widget with audience targeting (Priority: P2)

Admins copy an embed snippet into the customer's product. The widget shows a "What's new" badge, an unread count and the latest 20 entries. The customer's app can identify the logged-in user with their audiences; identified readers additionally see entries targeted to their audiences, can react (one emoji per entry) and send feedback, which lands as an Intake item in the configured feedback project. Anonymous readers can react but not send feedback.

**Why this priority**: Corvid's core ask; builds on publishing.

**Independent Test**: Target a section to `enterprise`; verify an enterprise-identified reader sees it, a non-enterprise or anonymous reader does not, on any surface, even right after the other has loaded it.

**Acceptance Scenarios**:

1. **Given** a valid widget key, **When** the widget loads, **Then** it shows badge, unread count and up to 20 latest entries.
2. **Given** an invalid or regenerated (old) widget key, **Then** the request is refused immediately, whatever was cached before.
3. **Given** an identity assertion carrying audiences `["enterprise"]`, **Then** the reader sees untargeted entries and `enterprise` entries; expired, malformed, over-24-hour or incorrectly signed assertions are treated as anonymous.
4. **Given** an assertion that was not produced by the customer's backend, **Then** it cannot grant audiences (see Assumption A3).
5. **Given** an identified reader reacts twice to an entry, **Then** exactly one reaction is kept; the changed emoji replaces it.
6. **Given** an identified reader sends feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created with their name and email as requester and the release linked; anonymous feedback is refused.
7. **Given** a widget with an unread count, **When** the reader opens the panel, **Then** their unread count clears per reader.

---

### User Story 8 - Audiences and workspace settings (Priority: P3)

Admins define audiences (key and name), approvers, require-approval, section map, feedback project, internal image hosts and the widget key. Owners and editors target a whole release, a section or an item to audiences; untargeted content is public.

**Why this priority**: Configuration around the other stories; defaults let the rest work.

**Independent Test**: Admin sets each setting; a non-admin is refused; defaults produce a working changelog.

**Acceptance Scenarios**:

1. **Given** a non-admin, **When** they open Changelog settings for editing, **Then** it is refused.
2. **Given** an audience that is deleted, **Then** content targeted to it is never exposed publicly as a result (it stays restricted until retargeted).
3. **Given** the section map is changed, **Then** new groupings apply to unpublished releases and published snapshots remain as published until re-rendered.
4. **Given** the feature is disabled instance-wide, **Then** Releases is hidden and its endpoints are unavailable.

---

### User Story 9 - Images from anywhere, copied at publish (Priority: P3)

When a release publishes, every image not already stored by Plane is copied into Plane storage and the note rewritten to use the copy, so readers never fetch from third-party or internal hosts. Images on workspace-configured internal hosts are copied too. Failures keep the original link and are reported in a per-release publish log.

**Why this priority**: Required by Ostara/Tidewell, but a failure degrades gracefully.

**Independent Test**: Publish a release with a redirecting image link, an image served with a generic content type, an internal-host image, an oversized image and a dead link; check outcomes and log.

**Acceptance Scenarios**:

1. **Given** a link that redirects (up to 5 hops) to the image, **Then** it is copied and the published note uses the copy.
2. **Given** a source that reports a generic type, **Then** it is still accepted when the content is actually a supported image, and is served as the real image type.
3. **Given** a file over the size limit or slow beyond 30 seconds, **Then** the copy fails and the log shows URL and status.
4. **Given** an address on a configured internal host or range, **Then** it is copied; **Given** a private-network address that is *not* configured (including via redirect), **Then** it is refused.
5. **Given** a failure, **Then** the log shows image URL, status and a short excerpt, visible only to owner, editors and admins.
6. **Given** content that is not an image (e.g. HTML, script, active vector content), **Then** it is rejected and never served from the changelog's asset path.

---

### Edge Cases

- Pasted entries: mixed identifiers and links, whitespace/CRLF/duplicates, lowercase identifiers, identifiers of deleted or archived items or projects, unknown projects; paste of exactly 500 vs 501.
- Version text not matching `MAJOR.MINOR.PATCH` (e.g. `2027.04`, `v3.8`): no badge and no patch shortcut; sorting places unparsed versions after parsed ones by target date. Duplicate versions: the second gets a distinct URL slug.
- Version edited so that patch status changes: see Assumption A5.
- Release with zero items, or whose items were all removed or deleted before publish.
- Publish time in the past, or schedule created across DST changes; two beat runs or two workers racing: a release publishes and emails exactly once.
- Publish fails halfway (image copy, email batch): the release is not left half-published and retry produces no duplicate emails.
- Audience-targeted whole release: absent from the page, feed and email entirely.
- Release whose every entry is audience-targeted: public page shows no empty shell leaking titles.
- Owner removed from the workspace or demoted to Guest: ownership falls to an admin; their pending approvals/edit rights end.
- Widget key regenerated while pages are open: old widgets stop receiving data.
- Reader tokens with `exp` in the past, missing claims, unknown audience keys (ignored).
- Same work item note edited concurrently in the editor and in the work item: last write wins and both appear in activity.
- Very large releases (hundreds of items) remain usable.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: System MUST let Members and Admins create releases with name, version (free text, ≤40 characters), target date; creator becomes owner. Guests MUST have no access.
- **FR-002**: System MUST track status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), owner, editors, publish time and items.
- **FR-003**: System MUST parse versions of the form `MAJOR.MINOR.PATCH` (optional `v` prefix) for a version badge and sorting.
- **FR-004**: Owners MUST be able to invite Members/Admins as editors, remove editors, and transfer ownership.
- **FR-005**: Items MUST be addable via a search picker limited to projects the user belongs to, and via paste of up to 500 identifiers or links resolved across the whole workspace; unknown entries MUST be reported back.
- **FR-006**: An item MUST be allowed in several releases and removable until the release is published.
- **FR-007**: The releases list MUST filter by status, project, owner and target date and sort by parsed version then target date.
- **FR-008**: Name and version MUST be editable at any time including after publishing, updating public surfaces in place and sending no email.
- **FR-009**: Archiving (owner or admins) MUST remove a release from all public surfaces; its URL MUST then be "not found".
- **FR-010**: An automated programmatic interface MUST allow CI pipelines to create releases and add items, subject to the same permission checks as the signed-in user owning the credential.

**Release notes**

- **FR-011**: Work items MUST have a Release note (rich text, ≤2,000 characters), shown in detail and peek views, editable by anyone who can edit the item, searchable, with changes in item activity.
- **FR-012**: The release editor MUST show identifier, title, state, assignees, labels and Release note per item; empty notes MUST show a deterministic "Draft from work item" built from title and first description paragraph.
- **FR-013**: Owners and editors MUST be able to edit the Release note of any item in their release regardless of project membership; this MUST NOT grant any other edit or read ability on that work item.
- **FR-014**: Items MUST be grouped by label via the workspace section map (default `feature`→*New*, `improvement`→*Improved*, `bug`→*Fixed*, else *Other*), reorderable between sections, with free-text intros.
- **FR-015**: Notes MUST support images by upload, paste or link.

**Review & publishing**

- **FR-016**: A workspace setting "Require approval before publishing" (default on) MUST govern review; approvers are workspace Admins plus Members listed in settings.
- **FR-017**: Owners/editors MUST be able to submit (`draft`→`in_review`); approvers approve or send back with a comment; the release owner MUST NOT approve their own release.
- **FR-018**: Patch releases (non-zero PATCH) MUST be publishable or schedulable by owner/editors directly from `draft`.
- **FR-019**: Editing notes while `approved` or `scheduled` MUST keep the approval; every edit MUST be in the activity feed.
- **FR-020**: Owners/editors MUST publish now or schedule with date, time and time zone; due releases MUST publish within one minute of their time and never before; unscheduling returns to `approved` (or `draft` for patch releases).
- **FR-021**: Publishing MUST freeze a snapshot of the entries; all public surfaces and emails MUST read only that snapshot, sanitized, never live work-item data. Editing a published release MUST refresh the snapshot.
- **FR-022**: Publishing MUST happen exactly once per release even with concurrent triggers, and MUST emit workspace webhook event `release.published`.
- **FR-023**: System MUST keep a per-release activity feed (create, item add/remove with identifiers, note edits, submit, approve/send back, schedule/unschedule, publish, name/version changes, archive; actor and time) and a publish log with per-image copy results.

**Public changelog**

- **FR-024**: Admins MUST be able to enable the changelog and set title, logo, accent colour and optional back link; page at `/{workspace}/changelog`, release pages at `/{workspace}/changelog/{version-slug}`.
- **FR-025**: The page MUST list published releases newest first with sections, images and reaction counts, excluding audience-targeted content.
- **FR-026**: A feed at `/{workspace}/changelog/feed.xml` MUST contain the last 50 **published** releases with full HTML notes, and MUST NOT include any unpublished release (including scheduled ones).
- **FR-027**: Signed-in workspace Members/Admins MUST see releases they can open in Plane in `draft`, `in_review`, `approved`, `scheduled` states in place with a "Preview" ribbon on the page, release pages and widget; no one else may, and preview content MUST never be stored or served in any shared (cached) form.
- **FR-028**: Public read surfaces MUST be fast and cacheable for anonymous traffic; publish, unpublish, archive and published-edit MUST make changes visible to readers within one minute, and nothing may be visible before publish time.
- **FR-029**: Anonymous readers MUST be able to subscribe by email with double opt-in (48-hour confirmation); every email MUST carry a one-click unsubscribe; emails MUST omit audience-targeted content; each subscriber MUST get one email per release.

**Widget & audiences**

- **FR-030**: Admins MUST see an embed snippet with a widget key generated at enablement, and MUST be able to regenerate it, after which the old key stops working at once.
- **FR-031**: The widget MUST show a badge, unread count and the latest 20 entries visible to the reader.
- **FR-032**: The customer's app MUST be able to identify a reader with a signed, time-limited (≤24 hours) assertion carrying user id, email, name and audiences; only assertions verifiable as issued by the customer MUST affect what the reader sees or who they are.
- **FR-033**: Identified readers MUST see entries for their audiences plus public ones, have per-reader unread counts, react (one per entry), and send feedback.
- **FR-034**: Feedback MUST create an Intake item in the configured feedback project titled `Feedback on <release> — <entry>` with reader name/email as requester and release linked; anonymous feedback MUST be refused; if no feedback project is configured, feedback is unavailable.
- **FR-035**: Admins MUST define audiences (key, name); owners/editors MUST be able to target a release, section or item to one or more; untargeted content is public; audience-targeted content MUST NOT be revealed to readers outside the audience via any surface, including shared caches, feeds, emails, counts or titles.

**Image copy**

- **FR-036**: On publish, every image not already Plane-hosted MUST be copied into Plane storage and the note rewritten to the copy; redirects (≤5), the size limit (default 10 MB, instance-configurable) and 30-second timeout apply.
- **FR-037**: Copied content MUST be verified as an actual supported image regardless of declared type, stored and served with its true type, and unsafe/active formats MUST be rejected.
- **FR-038**: Fetches to private/internal network destinations MUST be refused unless the destination host or address range is on the workspace's internal-image-host list (admin-managed); this MUST hold across every redirect hop and for resolved addresses.
- **FR-039**: Failed copies MUST keep the original link, be logged with URL, status and a ≤200-byte excerpt, and not block publishing.

**Configuration & access**

- **FR-040**: Releases MUST be controlled by a feature flag; instance admins MUST be able to turn the feature off.
- **FR-041**: Only workspace admins may change changelog settings, widget key, audiences, approvers and internal image hosts.
- **FR-042**: The publish beat interval and maximum image size MUST be instance-configurable (defaults 60 s and 10 MB).
- **FR-043**: The system MUST record adoption, quality, reach and performance metrics listed in the PRD.

### Key Entities

- **Release**: named, versioned bundle with status, owner, editors, target/publish times, approval info, audiences, published snapshot and publish log.
- **Release Item**: a work item in a release, with section, order, audiences.
- **Release Section**: named group within a release, with intro, order, audiences.
- **Release Note (on work item)**: short rich-text note on the work item.
- **Changelog Settings** (one per workspace): enablement, branding, widget key, approval rules, approvers, section map, feedback project, internal image hosts.
- **Audience**: key and display name for targeting.
- **Subscriber**: email with confirmation and unsubscribe state.
- **Reaction**: one emoji per reader per entry.
- **Release Activity / Publish Log**: audit trail and per-image copy results.
- **Release Note Image**: stored copy of an image used in public notes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of 46 items across 5 projects, including by paste, in under 5 minutes.
- **SC-002**: 100% of items added to a release show a usable draft note immediately.
- **SC-003**: Scheduled releases become visible to readers within 60 seconds after their time and in 0% of cases before it; in testing, no endpoint, feed, page, widget or email reveals any unpublished release to a non-member.
- **SC-004**: In testing across all surfaces, 0 audience-targeted entries reach readers outside the audience, including immediately after an in-audience reader loaded the same content.
- **SC-005**: Changelog page time-to-first-byte is under 200 ms and widget entry loading under 150 ms for 95% of requests at the edge; widget entries have ≥95% cache hit ratio.
- **SC-006**: At least 95% of image links from the supported sources are copied successfully at publish; every failure appears in the publish log with a diagnosable reason.
- **SC-007**: A patch release is published from creation in under 2 minutes with no approver involved.
- **SC-008**: Every submit, approval, send-back, schedule and publish is attributable in the activity feed (100%).
- **SC-009**: Releases-related support tickets ("turn a module into release notes") fall by 50% within two quarters of GA, and 50% of surveyed design partners drop a separate changelog tool.
- **SC-010**: Changes to a published release are visible to readers within one minute.

## Assumptions

- **A1 (embargo vs. feed)**: PRD FR-21 asks the feed to list scheduled releases, which contradicts Goal 4 (nothing visible before publish time). Decision: embargo wins; the feed contains only published releases. Scheduled releases are visible only in Preview to signed-in members.
- **A2 (preview vs. caching)**: PRD caches reads by request path for all users and also personalizes preview from the session, which could expose previews or audience content to anonymous readers. Decision: preview and audience-specific responses are never shared-cached or CDN-cached; only responses identical for every anonymous reader are cached, and widget key validation happens on every request.
- **A3 (identity assertions)**: PRD signs assertions with the same widget key embedded in public page source, so anyone could forge audiences. Decision: assertions are verified against a separate identity-verification secret shown only to admins, independently regenerable, and used only server-side by the customer; audience-gated content is only served for verified assertions. Forged or unverifiable assertions are treated as anonymous.
- **A4 (image fetching)**: PRD's internal-host copy plus any content type plus redirects could allow reaching private services. Decision: default-deny for private networks except configured internal hosts, re-checked on each redirect; content must be a verified safe image type.
- **A5 (patch bypass)**: A release version may only be changed to a patch version while it has never been submitted for review; otherwise approval cannot be skipped by renaming. Patch eligibility is evaluated at publish time using the current version.
- **A6 (public reaction counts)**: Open question resolved: reaction counts are shown publicly on the page (as FR-20 states).
- **A7 (section map)**: Open question resolved: the section map is workspace-wide.
- **A8 (archiving vs. sent email)**: Archiving does not alter emails already sent.
- **A9 (widget theme)**: The widget follows the host page's light/dark preference rather than shipping separate themes.
- **A10 (feed size)**: The feed keeps 50 releases at launch.
- **A11 (anonymous reactions)**: Anonymous readers are limited to one reaction per entry per browser, rate-limited; identified readers are keyed by verified user id.
- **A12 (private project data)**: Release editors can see item summary fields (identifier, title, state, assignees, labels, note, description excerpt) of any item in their release even if in a private project they don't belong to; public output contains only the written/draft note text prepared by editors, so editors are responsible for the content they publish. Archived or deleted items drop out of unpublished releases but remain in published snapshots.
- **A13 (approval after published edits)**: Edits to a published release do not need re-approval, consistent with FR-019.
- **A14 (owner leaving)**: If an owner loses eligibility, ownership passes to a workspace admin.
- **A15 (scope exclusions)**: Custom domains, translations, AI-written notes, GitHub/GitLab release sync, deployment tracking and per-project changelogs are out of scope.
- **A16 (rollout)**: Cloud beta 2027-03-08 (flagged), GA 2027-04-19, self-managed 1.15 on by default; no data backfill.
- **A17 (language)**: Publicly displayed copy is in a single language per changelog.
