# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Releases & Public Changelog' (rev 6, 2026-12-03): a workspace-level release object that collects work items from any number of projects, a per-work-item Release note field, a release editor, review/approval and scheduled publishing, a public changelog page and feed on Space, an embeddable in-app 'What's new' widget with identified readers and audience targeting, and subscriber email updates."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A release manager who is a workspace Member creates a release (name, version, target date) and becomes its owner. They add work items from several projects, using a search picker or by pasting up to 500 work-item identifiers or links copied from a spreadsheet. Identifiers that can't be resolved are listed so the user can fix them. The owner invites other workspace Members as editors.

**Why this priority**: The release object and its item list are the base for everything else (notes, publishing, changelog). On its own it already replaces the "module bent into a release" workaround.

**Independent Test**: Create a release, add items from three projects by picker and by paste (including some invalid identifiers), invite an editor, and check that the list, the unresolved-identifier report and the releases list (filters and sorting) are correct.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create release `Web` / `3.8.0` / 2027-03-22, **Then** the release exists in `draft` with that Member as owner, and the version is recognised as major 3, minor 8, patch 0.
2. **Given** a draft release, **When** the owner pastes 46 identifiers of which 44 are valid and accessible to them and 2 are not, **Then** 44 items are added and the 2 identifiers are listed as "not found" without saying whether they exist.
3. **Given** a pasted list with more than 500 entries, **When** it is submitted, **Then** it is rejected with a message stating the 500-entry limit, and nothing is added.
4. **Given** an item already in release `3.8.1`, **When** it is added to release `3.7.4`, **Then** it belongs to both.
5. **Given** a Guest of the workspace, **When** they try to open Releases, **Then** access is denied.
6. **Given** several releases, **When** the list is viewed, **Then** it can be filtered by status, project, owner and target date and is sorted by parsed version, then target date.

---

### User Story 2 - Write and polish release notes (Priority: P1)

Each work item has a Release note field (rich text, at most 2,000 characters) that contributors fill in on the work item itself. In the release editor, every item row shows identifier, title, state, assignees, labels and Release note. Items with no note show a draft built from the title and the first paragraph of the description, marked "Draft from work item". Items are grouped into sections by label using the workspace section map. Owners and editors can edit any item's note from the editor, drag items between sections, add section intros and add images.

**Why this priority**: Goal 2 (nobody retypes a title) is the main value of the feature. Without notes there is nothing to publish.

**Independent Test**: Add labelled items to a release and check the default sections (New / Improved / Fixed / Other) and the drafts. Edit a note from the editor as an editor who is not a member of that item's project, then confirm the work item shows the change in its field and its activity.

**Acceptance Scenarios**:

1. **Given** an item with no Release note, **When** it is added to a release, **Then** its row shows a draft made from its title and first description paragraph, labelled "Draft from work item".
2. **Given** items labelled `feature`, `bug` and an unmapped label, **When** they are added, **Then** they appear under *New*, *Fixed* and *Other*.
3. **Given** a release editor who is not a member of an item's project, **When** they edit that item's note in the editor, **Then** the work item's Release note is updated and its activity records the editor as the actor.
4. **Given** a note longer than 2,000 characters, **When** it is saved, **Then** the save is rejected with a length error.
5. **Given** a note with an uploaded image, a pasted image and a pasted image link, **When** the release is published, **Then** all three show on the public changelog without loading anything from the original external URL.

---

### User Story 3 - Review, approve and publish now or on schedule (Priority: P1)

Owners and editors submit a release for review. Approvers (workspace admins plus Members listed in settings) approve it or send it back with a comment. An approver can't approve a release they own, edit or submitted. Once approved, the release is published now or scheduled for a date, time and time zone. Scheduled releases go live within the minute of their publish time, and nothing about them is visible outside the workspace before then. Patch releases (non-zero patch number) can skip review when the workspace allows it.

**Why this priority**: Goals 3 and 4 (governed publishing, embargo) are hard requirements from design partners. Publishing is what makes notes reach anyone.

**Independent Test**: Run a minor release through submit → send back → resubmit → approve → schedule, then check that it is invisible on every public surface until the scheduled minute and visible right after. Separately, publish a patch release directly from draft.

**Acceptance Scenarios**:

1. **Given** approval is required and a draft `3.8.0` release, **When** an editor tries to publish, **Then** publishing is refused until the release is approved.
2. **Given** an in-review release, **When** an approver sends it back with a comment, **Then** it returns to `draft` and the comment and actor appear in the activity feed.
3. **Given** an approver who owns, edits or submitted a release, **When** they try to approve it, **Then** the action is refused.
4. **Given** an approved release scheduled for 2027-03-22 09:00 Europe/Oslo, **When** a public reader requests the changelog page, release page, feed or widget at 08:59, **Then** the release appears nowhere and its release page responds as if it did not exist. **When** they request again at 09:01, **Then** it appears everywhere.
5. **Given** a draft `3.8.1` patch release and the patch exemption on, **When** the owner clicks Publish, **Then** it publishes without approval.
6. **Given** a scheduled release, **When** it is unscheduled, **Then** it returns to `approved` (or `draft` for a patch release published under the exemption).
7. **Given** an approved release, **When** an editor changes note wording or section intros, **Then** the approval stays. **When** an editor adds or removes items, changes audience targeting, or changes the version so it is no longer a patch, **Then** the release returns to `in_review` (see FR-031).

---

### User Story 4 - Public changelog page and feed (Priority: P2)

A workspace admin turns on the changelog and sets title, logo, accent color and an optional "Back to product" link. Anyone on the internet can read the changelog page (published releases, newest first), each release page and an RSS/Atom feed of the last 50 published releases. Audience-targeted content never appears on these surfaces. Editing a published release's name or version updates the pages and feed in place, with no new email. Archiving removes the release, and its URL then returns "not found".

**Why this priority**: This is the first customer-facing surface and replaces Headway/Beamer for the public page (Goal 7). It depends on Stories 1–3.

**Independent Test**: Enable the changelog, publish two releases (one with an audience-targeted section), and check the page, release page and feed as an anonymous reader. Then archive one release and check that it is gone everywhere.

**Acceptance Scenarios**:

1. **Given** the changelog is enabled and a release is published, **When** an anonymous reader opens the changelog URL, **Then** they see the release with its sections, images and (per FR-044) reaction count, and no audience-targeted sections or items.
2. **Given** a published release, **When** its version is corrected from `3.8.O` to `3.8.0`, **Then** the page and feed show the new value within the cache window, and no new subscriber email is sent.
3. **Given** a published release, **When** it is archived, **Then** it disappears from the page, feed and widget, and its release URL returns "not found".
4. **Given** the changelog is disabled, **When** anyone requests its page, feed or widget entries, **Then** they get "not found".

---

### User Story 5 - In-app widget with identified readers and audiences (Priority: P2)

A workspace admin copies an embed snippet into their product. The widget shows a "What's new" badge, an unread count and the latest 20 entries. The customer's backend can identify a logged-in user to the widget with a signed token that lists that user's audiences. Identified readers also see entries targeted to their audiences, have their own unread count, can react with one emoji per entry, and can send feedback. Feedback becomes an Intake item in the workspace's chosen feedback project.

**Why this priority**: In-app announcements are the second tool partners want to drop, and audience targeting is Corvid's main requirement (Goal 5). It depends on publishing.

**Independent Test**: Embed the widget on a test page, define the audience `enterprise`, publish a release with an enterprise-only section, and compare an anonymous session, a non-enterprise session and an enterprise session. Then try a token signed with the wrong secret, an expired token and a token with a lifetime over 24 h.

**Acceptance Scenarios**:

1. **Given** a release with a section targeted to `enterprise`, **When** an identified reader whose token lists `enterprise` opens the widget, **Then** they see the section. **When** an anonymous or non-enterprise reader opens it, **Then** they don't.
2. **Given** someone who has only the public widget key from a customer's page source, **When** they build an identify token claiming `enterprise`, **Then** the token is rejected, because tokens must be signed with a separate, admin-only identify secret, and no targeted content is returned.
3. **Given** an identify token that has expired, has a lifetime over 24 h, or uses any signing algorithm other than the one allowed, **When** it is presented, **Then** it is rejected and the reader is treated as anonymous.
4. **Given** an identified reader, **When** they react twice to the same entry, **Then** only one reaction from them is kept.
5. **Given** an identified reader, **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created in the feedback project with their name and email as requester and the release linked. **Given** an anonymous reader, **When** they try to send feedback, **Then** it is refused.
6. **Given** an admin regenerates the widget key or the identify secret, **When** the old value is used, **Then** it stops working immediately.

---

### User Story 6 - Preview unpublished releases on the real page (Priority: P3)

A workspace Member who is signed in to Plane opens the public changelog or the widget and sees the unpublished releases they can open in Plane (draft, in review, approved, scheduled), rendered in place with a "Preview" ribbon. Nobody else sees them.

**Why this priority**: Useful for quality, but not required to publish.

**Independent Test**: In two browsers (one signed in as a release editor, one anonymous), load the changelog page and widget one after the other in both orders, and confirm the anonymous browser never receives preview content, even right after the signed-in one loaded it.

**Acceptance Scenarios**:

1. **Given** a signed-in editor of a draft release, **When** they open the changelog page, **Then** the draft appears with a "Preview" ribbon.
2. **Given** a signed-in editor just loaded a preview, **When** an anonymous reader loads the same URL a moment later, **Then** the anonymous reader gets no preview content (preview responses are never stored in shared caches).
3. **Given** a signed-in workspace Member who cannot open a particular release in Plane, **When** they view the changelog, **Then** that release does not appear as a preview.

---

### User Story 7 - Email updates to subscribers (Priority: P3)

Readers subscribe with their email on the changelog page and confirm by a link that is valid for 48 hours. When a release is published, each confirmed subscriber gets one email with the public (non-targeted) notes and a one-click unsubscribe link.

**Why this priority**: Rounds out "replace Headway/Beamer", but the page, feed and widget deliver most of the reach.

**Independent Test**: Subscribe, try the confirmation link after 48 hours (it fails), confirm with a fresh link, publish a release, receive exactly one email without targeted content, and unsubscribe with one click.

**Acceptance Scenarios**:

1. **Given** an unconfirmed subscriber, **When** a release is published, **Then** they get no email.
2. **Given** a confirmed subscriber, **When** a release is published, **Then** they get exactly one email for it, even if publishing is retried.
3. **Given** a confirmed subscriber, **When** they click the unsubscribe link, **Then** they get no further emails, with no sign-in needed.
4. **Given** repeated subscribe requests for one address or from one source, **When** they exceed the rate limit, **Then** no more confirmation emails are sent.

---

### User Story 8 - Changelog settings and administration (Priority: P2)

Workspace admins manage the changelog in Settings → Changelog: enable/disable, branding, section map, approvers, require approval, patch exemption, feedback project, audiences, the widget snippet and keys, and image import settings.

**Why this priority**: Required to turn on the public surfaces. Defaults keep the release editor usable before an admin has configured anything.

**Independent Test**: As a workspace admin, change each setting and check its effect. As a Member, confirm none of the settings can be read or changed where they are admin-only.

**Acceptance Scenarios**:

1. **Given** a workspace Member who is not an admin, **When** they try to change changelog settings, audiences, approvers, keys or image settings, **Then** the change is refused.
2. **Given** a "Back to product" link that is not an `http`/`https` URL, **When** it is saved, **Then** it is rejected.

---

### Edge Cases

- **Paste input**: identifiers mixed with links, duplicates, blank lines, whitespace, lowercase prefixes (`web-1412`), and links to other workspaces. Duplicates are collapsed. Other-workspace links and inaccessible items are reported as "not found", with no detail.
- **Version strings**: `v3.8.0`, `3.8`, `2027.04`, `3.8.0-beta.1` and free text. Only `MAJOR.MINOR.PATCH` with an optional `v` prefix is parsed. Unparsed versions sort after parsed ones (by target date), and they are never treated as patch releases.
- **Version slug collisions**: e.g. `Web 3.8.0` and `Mobile 3.8.0`. Release-page slugs must be unique within the workspace, so a collision gets a distinguishing suffix. If an admin edits a published version, the old slug still resolves (redirects) to the new one.
- **Late beat task**: the scheduler is late or down at the publish minute. The release publishes on the next run. It never publishes early, and it never publishes twice (including concurrent runs).
- **Published release with no visible content**: every item and section is audience-targeted. If the whole release is targeted, it is left off the public page, feed and email, and appears in the widget only for matching readers. If only its contents are targeted, the public page shows the name, version and intro with no entries.
- **Image import**: the source returns HTML, SVG, a file over 10 MB, times out, redirects more than 5 times, or redirects to a disallowed address. The import fails for that image. The publish log shows the URL, the HTTP status (if any) and a fixed failure category. The image is left out of the public snapshot and is not hotlinked (see FR-036).
- **Deleted item**: a work item in an unpublished release is deleted or moved to another workspace. It drops out of the release, and the activity feed records this. Published snapshots don't change.
- **Ownership transfer**: the owner is removed from the workspace. Ownership passes to the workspace admin who removed them, or (if removed by system) to the first workspace admin, and this is recorded in activity.
- **Removed approver**: an approver listed in settings is demoted to Guest or removed. They immediately lose approval rights.
- **Disabled feedback project**: the feedback project is deleted, archived or has Intake turned off. Feedback is refused with a clear message, and admins see a warning in settings.
- **Unknown audience keys**: a token lists audiences that don't exist in the workspace. Unknown keys are ignored.

## Requirements *(mandatory)*

### Functional Requirements

**Releases**

- **FR-001**: The system MUST let any workspace Member or Admin create a release with a name, a version (free text, at most 40 characters) and an optional target date. The creator becomes its owner. Releases are workspace-level and can contain work items from any project in the workspace.
- **FR-002**: Each release MUST have exactly one status: `draft`, `in_review`, `approved`, `scheduled`, `published` or `archived`. Changes between statuses MUST happen only through the transitions defined in FR-024–FR-033.
- **FR-003**: When a version matches `MAJOR.MINOR.PATCH`, with an optional `v` prefix, the system MUST record the three numbers for a version badge and for sorting. A release is a *patch release* only if its version parses and PATCH is non-zero.
- **FR-004**: The owner MUST be able to invite or remove editors (workspace Members or Admins only) and transfer ownership to another workspace Member or Admin. Guests can't be owners or editors.
- **FR-005**: Users MUST be able to add items through a search picker that searches work items in the projects the user can access.
- **FR-006**: Users MUST be able to paste up to 500 work-item identifiers (e.g. `WEB-1412`) or work-item links in one action. Each entry is resolved within the release's workspace. Only work items the pasting user is allowed to view resolve: items in projects they belong to, or in projects open to all workspace members. Items in projects with restricted membership, items in other workspaces and nonexistent items all show up the same way, as "not found". The response does not say which of these applies.
- **FR-007**: A work item MUST be allowed in any number of releases, at most once per release. Items can be removed from a release until it is published.
- **FR-008**: The releases list MUST support filters for status, contributing project, owner and target date range, and be sorted by parsed version (descending), then target date. Releases without a parsed version come after the others.
- **FR-009**: Owners, editors and workspace admins MUST be able to edit the name and version at any time, including after publishing. For a published release this updates the public page, release page, feed and widget in place, sends no new subscriber email, and does not fire a new "published" event. FR-031 applies when the edit changes whether the release is a patch release.
- **FR-010**: The owner or a workspace admin MUST be able to archive a release. An archived release disappears from the changelog page, feed and widget, and its release page responds "not found".
- **FR-011**: Releases and every release action MUST be unavailable to workspace Guests, and to everyone when the `releases` feature is off for the workspace or instance.

**Release notes**

- **FR-012**: Every work item MUST have a Release note field: rich text, at most 2,000 characters of text content, shown in work-item detail and peek view below the description. Anyone who can edit the work item can edit it, and edits appear in the work item's activity.
- **FR-013**: In the release editor, each item row MUST show the identifier, title, state, assignees, labels and Release note. When the note is empty, the row shows a draft made only from the title and the first paragraph of the description, marked "Draft from work item". Drafts are built deterministically, with no generated or AI text.
- **FR-014**: Owners and editors of a release MUST be able to write or edit the Release note of any item in that release from the release editor, even if they are not members of the item's project. This permission covers only the Release note field of items in that release. It does not grant access to any other field, comment or attachment of the item, or to the item outside the release editor. Each edit is written to the work item's Release note, shown in the work item's activity with the real actor, and recorded in the release activity feed.
- **FR-015**: Users who are not project members MUST see only the fields listed in FR-013 for items in releases they own or edit. They MUST NOT see other work-item data through the release editor.
- **FR-016**: When an item is added, the system MUST place it in a section using the workspace section map from label to section. The default map is `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*. Items with no mapped label go to *Other*. If an item has labels mapped to more than one section, the first matching entry in the section map order wins.
- **FR-017**: Owners and editors MUST be able to move items between sections, reorder items and sections, rename and add sections, and write a free-text intro per section and for the whole release.
- **FR-018**: Notes MUST support images by upload, by pasting an image, and by pasting an image link. Images uploaded to a release or note before publishing MUST NOT be reachable by anyone outside the workspace until the release is published.
- **FR-019**: All note HTML that appears on public surfaces (page, release page, feed, widget, email) MUST first be sanitized to an allowlist of formatting elements, images and links. Links may use only `http`, `https` and `mailto`. Scripts, event handlers, inline frames, forms and style-based injection MUST be removed.

**Audiences**

- **FR-020**: Workspace admins MUST be able to create, rename and delete audiences, each with a unique key and a display name (e.g. `enterprise` / "Enterprise plan").
- **FR-021**: Owners and editors MUST be able to target a whole release, a section or a single item to one or more audiences. Untargeted content is public. Content targeted at more than one level is visible only to readers who match at every level where targeting is set.
- **FR-022**: Audience-targeted content MUST NOT appear on the public changelog page, release pages, feed or subscriber email. It MUST NOT be sent to any widget request that doesn't carry a valid identify token whose audiences match it. This applies to response bodies and to anything cached or delivered from shared caches.
- **FR-023**: Deleting an audience that is in use MUST require confirmation. Content targeted only at the deleted audience stays hidden from the public. It does not become public.

**Review & publishing**

- **FR-024**: Workspace setting "Require approval before publishing" MUST default to on. Approvers are workspace admins plus Members an admin lists as approvers.
- **FR-025**: Owners and editors MUST be able to submit a `draft` release for review (`in_review`).
- **FR-026**: Approvers MUST be able to approve an `in_review` release (`approved`, with approver and time recorded), or send it back to `draft` with a required comment.
- **FR-027**: An approver MUST NOT be able to approve a release they currently own or edit, or one they submitted for the review being decided. This also applies to workspace admins.
- **FR-028**: When approval is required, owners and editors MUST be able to publish or schedule only `approved` releases. When approval is not required, they can publish or schedule from `draft`.
- **FR-029**: Workspace setting "Patch releases skip approval" MUST default to on. While it is on, owners and editors can publish or schedule a patch release (FR-003) straight from `draft`. When an admin turns it off, patch releases follow FR-028.
- **FR-030**: While a release is `approved` or `scheduled`, owners and editors MUST be able to keep editing note wording, section names, intros and image placement without losing the approval. Every such edit is recorded in the release activity feed, and the approver who approved can see what changed since approval.
- **FR-031**: For a release that needed approval (approval required and not published under the patch exemption), any of the following changes made after approval or publication MUST withdraw the approval and return the release to `in_review`, cancelling any schedule: adding or removing items; changing audience targeting; changing the version so the release is no longer a patch release. For a published release, such a change MUST NOT unpublish it. Instead the updated content stays unpublished until it is approved again. A version that changes from patch to non-patch on a release published under the patch exemption MUST be refused while approval is required.
- **FR-032**: Owners and editors MUST be able to publish now or schedule for a date, time and IANA time zone. A scheduled release MUST go live no earlier than its publish time and within 60 seconds after it. The scheduler MUST publish each release exactly once, even when scheduler runs overlap or are retried.
- **FR-033**: Unscheduling MUST return the release to `approved`, or to `draft` if it was scheduled under the patch exemption.
- **FR-034**: Publishing MUST create a published snapshot of the release's sections, entries, sanitized HTML and audience tags at that moment. All public surfaces and emails MUST read only from the snapshot. Later edits to work items MUST NOT change published notes. Editing a published release through the release editor MUST produce a new snapshot version, subject to FR-031.
- **FR-035**: Publishing MUST also: refresh the public page, feed and widget; queue one email per confirmed subscriber; send the workspace event `release.published` to configured webhooks; and record the publish in the release activity feed.

**Image import at publish**

- **FR-036**: When publishing, the system MUST copy every image whose source isn't already a Plane asset into workspace-owned storage that is publicly served for the changelog, and point the snapshot at the copy. Public surfaces MUST NOT hotlink third-party or internal URLs. If an image can't be copied, it MUST be left out of the public snapshot and shown as a failure in the publish log, with no fallback to the original URL.
- **FR-037**: Image fetching MUST follow up to 5 redirects, stop after 30 seconds, and stop at the configured maximum size (default 10 MB). Sources with any declared content type (e.g. `application/octet-stream`) MUST be accepted. The stored type MUST come from inspecting the bytes: only common raster image formats (PNG, JPEG, GIF, WebP) are accepted, and anything else, including SVG and HTML, is rejected. Copied images MUST be served with their verified type and with content-type sniffing disabled.
- **FR-038**: By default, image fetching MUST only connect to public internet addresses. It MUST refuse loopback, link-local (including cloud metadata addresses), private, multicast and reserved ranges, and the instance's own internal services. This check MUST apply to the address actually connected to for the first request and for every redirect hop.
- **FR-039**: Workspace admins MUST be able to list internal image hosts (hostnames or CIDR ranges) whose images may be fetched despite being on a private network. This MUST only be possible when an instance administrator has turned the capability on and set the instance-wide address ranges workspaces may choose from. It is off by default and is not offered on the multi-tenant Cloud. Even when allowed, loopback, link-local/metadata addresses and the instance's own services stay blocked.
- **FR-040**: The publish log MUST record, for each image: the source URL, the outcome, the HTTP status when there is one, the size, and a failure category from a fixed list (e.g. timeout, too large, not an image, blocked address, too many redirects, HTTP error). It MUST NOT store or show response body content from the fetched source.

**Public changelog**

- **FR-041**: Workspace admins MUST be able to enable or disable the changelog and set title, logo, accent color and an optional "Back to product" link (`http`/`https` only). The changelog is served at `/{workspace_slug}/changelog` on the Space host, and release pages at `/{workspace_slug}/changelog/{version-slug}`.
- **FR-042**: The changelog page MUST list published releases newest first with sections, entries and images. Pages for unpublished, scheduled, archived or nonexistent releases MUST give the same "not found" response to the public.
- **FR-043**: The feed MUST be offered as RSS 2.0 and Atom at `/{workspace_slug}/changelog/feed.xml` (Atom format available on request). It MUST contain the 50 most recently published releases with full sanitized public HTML. It MUST NOT list scheduled or other unpublished releases or their publish times. A scheduled release enters the feed when it is published.
- **FR-044**: The public page MUST show the number of reactions per release (resolving open question 2). Who reacted is never shown.
- **FR-045**: Public read responses that are the same for every reader MUST be cacheable by shared caches and the CDN for at most 5 minutes. Publishing, unpublishing, archiving and editing a published release MUST invalidate the affected cached content so that the change appears within 60 seconds. Responses that depend on the reader (preview, identified widget reader, per-reader unread counts and reactions) MUST NOT be stored in shared caches or served to other readers. Shared-cache keys MUST NOT depend only on the URL when the response varies by reader.

**Preview**

- **FR-046**: A reader signed in to Plane as a workspace Member or Admin MUST see, on the changelog page, release pages and widget, the unpublished releases they can open in Plane, marked with a "Preview" ribbon. No one else, including Guests, sees any preview content or any sign that unpublished releases exist.

**Subscriber email**

- **FR-047**: Readers MUST be able to subscribe with an email address on the changelog page through double opt-in. The confirmation link is valid for 48 hours and can be used once. Subscribe requests MUST be rate-limited per address and per source. The response MUST NOT reveal whether an address is already subscribed.
- **FR-048**: Each confirmed, not-unsubscribed subscriber MUST get exactly one email per published release, containing only public, non-targeted content. Republishing, retries and in-place edits MUST NOT send more emails.
- **FR-049**: Every email MUST contain a one-click unsubscribe link that works without signing in and can't be guessed or reused across subscribers.

**Widget**

- **FR-050**: Settings MUST show the embed snippet with the workspace slug and the changelog's public **widget key** (`pcw_` + 32 hex characters), created when the changelog is first enabled. The widget key identifies the changelog, is expected to be public, and grants no access beyond public content.
- **FR-051**: The changelog MUST have a separate **identify secret**, also created when the changelog is enabled. Only workspace admins can see it, and it is never included in the embed snippet or in any public response. Admins MUST be able to regenerate the widget key and the identify secret separately. Old values MUST stop working immediately.
- **FR-052**: The widget MUST show a "What's new" badge, an unread count and the latest 20 entries. It loads entries using the workspace slug and widget key. Requests whose key doesn't match the workspace's current widget key MUST be rejected.
- **FR-053**: The customer's app MUST be able to identify a reader by passing a token issued by the customer's backend and signed with the identify secret using one fixed HMAC algorithm (HS256). Claims: `sub`, `email`, `name`, `audiences`, `exp`. The system MUST reject tokens with any other or missing algorithm, a bad signature, a missing `sub` or `exp`, an expired `exp`, or a lifetime over 24 hours. A rejected token MUST be treated as no identity. The settings/docs page MUST show short Node and Python examples for issuing tokens.
- **FR-054**: Identified readers MUST see public entries plus entries targeted to audiences in their token, have a per-reader unread count, and be able to react with one emoji per entry (a new reaction replaces their old one). Anonymous readers MUST be able to react, rate-limited per source. Anonymous reactions are counted but not deduplicated per person.
- **FR-055**: Identified readers MUST be able to send feedback on an entry. The feedback becomes an Intake item in the configured feedback project, titled `Feedback on <release> — <entry>`, with the reader's name and email from the token as requester and a link to the release. Feedback MUST be rate-limited per reader and per widget key. Anonymous readers MUST NOT be able to send feedback. When no feedback project is configured, or it can't accept Intake items, feedback is unavailable.
- **FR-056**: The widget MUST adapt its colors to the host page's light or dark preference (resolving open question 4).

**Permissions & audit**

- **FR-057**: Release-level permissions MUST be enforced the same way in the app, the public API for CI pipelines (which acts as the API token's user), Space and the widget endpoints, as follows:
  - View releases: workspace Members/Admins.
  - Create: Members/Admins.
  - Edit content (name, version, items, sections, notes, audiences): owner, editors, workspace admins.
  - Submit: owner, editors.
  - Approve or send back: approvers, subject to FR-027.
  - Publish, schedule, unschedule: owner, editors, subject to FR-028/FR-029.
  - Archive: owner, workspace admins.
  - Changelog settings, keys, secrets, audiences, approvers, image hosts: workspace admins.
- **FR-058**: The release activity feed MUST record, with actor and time: creation; item add/remove (with identifiers); note edits; section changes; audience changes; submit; approve; send back (with comment); schedule/unschedule; publish; approval withdrawn (with reason); name/version changes; ownership/editor changes; archive. The feed also includes the publish log from FR-040.
- **FR-059**: Instance administrators MUST be able to turn the Releases feature off instance-wide. On Cloud, the feature MUST be controllable per workspace for the beta rollout.

### Key Entities

- **Release**: A named, versioned announcement unit in a workspace. Holds name, version and parsed version parts, a unique public slug, status, owner, target date, publish time and time zone, publish timestamp, approval record (who, when), audience targeting, and the current published snapshot and its version.
- **Release Editor**: A workspace Member or Admin the owner has invited to edit a release.
- **Release Item**: A work item's membership in a release: its section, its order, who added it, and its audience targeting. Unique per release and work item.
- **Release Section**: A named group of items in a release, with an intro, an order and audience targeting.
- **Published Snapshot**: An unchangeable rendering of a release at publish time (entries, sanitized HTML, audience tags, copied image references). The only source for public surfaces.
- **Publish Log Entry**: The per-image import outcome for a publish (URL, outcome, status, size, failure category).
- **Release Activity**: An audit entry for any release action (actor, time, action, details).
- **Work Item Release Note**: A new rich-text field on every work item (at most 2,000 characters), plus a plain-text form for search.
- **Changelog Settings**: One per workspace: enabled flag, branding, public widget key, admin-only identify secret, require-approval flag, patch-exemption flag, approver list, section map, feedback project, internal image hosts.
- **Audience**: A workspace-defined key and display name for a group of the customer's own users.
- **Subscriber**: An email address with confirmation token and expiry, confirmed time, unsubscribe time and unsubscribe token.
- **Reaction**: An emoji on a published entry, from an identified reader (one per reader per entry) or anonymous.
- **Release Note Image**: A stored copy of an image used in published notes, served publicly for the changelog.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a 50-item release from at least five projects, by picker and paste, in under 5 minutes.
- **SC-002**: 100% of items added to a release have visible note content right away: their Release note or a "Draft from work item" draft.
- **SC-003**: 100% of published major and minor releases in workspaces requiring approval have a recorded approval by someone other than their owner, editors and submitter. The activity feed names the submitter, approver and publisher of every release.
- **SC-004**: In embargo testing, no public surface (page, release page, feed, widget, email, image URL) exposes any content, title, version or existence of a release before its publish time. 99% of scheduled releases go live within 60 seconds after their publish time.
- **SC-005**: In audience testing, 0 targeted entries reach anonymous readers, non-matching identified readers, the public page, the feed or email. This includes requests with forged identify tokens and requests made right after a matching reader's request.
- **SC-006**: For anonymous readers, measured at the edge, the changelog page's time to first byte is under 200 ms and widget entries load in under 150 ms, both at the 95th percentile. At least 95% of anonymous widget-entry requests are served from cache.
- **SC-007**: At least 95% of images pasted from GitHub, Figma exports, Google Drive and Confluence links (and from allowed internal hosts on self-managed instances) appear on the published page without the reader's browser contacting the original host.
- **SC-008**: Security testing shows that image import can't be used to reach blocked internal addresses or to read their responses, and that public surfaces can't be made to run script through note content, branding fields or imported files.
- **SC-009**: Within one quarter of GA, at least 30% of workspaces that had a version-named module or label publish at least one release. Design partners confirm they can retire their separate changelog/announcement tool.

## Assumptions

- **Embargo beats feed pre-announcement (PRD FR-21)**: The PRD asks for scheduled releases in the feed with a future `pubDate`. That would reveal embargoed releases early and break Goal 4 and Tidewell's requirement. Decision: the feed lists only published releases (FR-043).
- **Separate identify secret (PRD FR-26)**: The PRD signs identify tokens with the widget key, but that key is embedded in customers' public pages. Anyone could then forge a token claiming any audience, which breaks Goal 5. Decision: the public widget key stays the copy-paste embed value, and a separate admin-only identify secret signs tokens (FR-050/FR-051). Setup still means copying the snippet, plus one secret for the customer's backend.
- **Reader-dependent responses are not shared-cached (PRD §7.2)**: The PRD caches all changelog reads by URL path only and marks them publicly cacheable. Preview and identified-reader responses use the same URLs, so drafts or targeted content could then be served to anonymous readers. Decision: only reader-independent responses are shared-cached (FR-045). The performance targets apply to anonymous reads.
- **Image import hardening (PRD §7.3, §10)**: Several PRD choices are tightened to prevent server-side request forgery and stored script injection: following redirects, accepting any content type, allowing CIDR ranges set by workspace admins, and showing the first 200 bytes of failed responses. Decisions: the stored type is checked from the bytes, raster formats only (FR-037); internal addresses are blocked at every hop unless an instance admin allows them, never on multi-tenant Cloud, and never for loopback or metadata (FR-038/FR-039); the publish log shows no response bodies (FR-040). Failed images are dropped rather than hotlinked (FR-036), which matches the PRD's no-hotlinking rule.
- **Paste resolves only items the user can view (PRD FR-3)**: Resolving any identifier in the workspace would let any Member find out about and pull in items from restricted projects. Decision: paste resolves items in the user's projects and in projects open to all workspace members (FR-006). That covers Brightwater's case as long as the contributing projects are open to the workspace. Restricted-project items must be added by a member of that project, for example a co-editor.
- **Cross-project note editing is narrow (PRD FR-10)**: Release owners and editors can edit only the Release note field of items in their release, and see only the editor row fields (FR-014/FR-015).
- **Closing approval-bypass paths (PRD FR-15/FR-16)**: Taken together, the PRD rules would let someone publish a patch version without approval and then rename it to a major version, or get approval and then swap the items. Decision: note wording edits keep the approval (the partners' request), while adding or removing items, retargeting audiences, or a patch→non-patch version change withdraws it (FR-031). Owners, editors and the submitter can't approve their own release (FR-027). The patch exemption is a workspace setting, on by default, so Brightwater gets hotfixes while Tidewell can turn it off (FR-029).
- **Open questions resolved**: (1) The section map stays workspace-wide. (2) Reaction counts are shown publicly, without who reacted. (3) Archiving doesn't touch already-sent emails, and links in them return "not found". (4) The widget follows the host page's light/dark preference. (5) The feed holds 50 releases, and the full history stays on the changelog page.
- **Anonymous reactions** are counted but rate-limited rather than deduplicated per person, because there is no stable identity for them.
- **Release-level slugs** are built from name and version (e.g. `web-3-8-0`) and are unique per workspace.
- **Out of scope** (per the PRD): custom domains, translated notes, AI-written notes, syncing GitHub/GitLab releases, deployment tracking, per-project changelogs.
- **Dependencies**: existing Space public pages and Plane session on Space, file storage and public asset serving, Intake, webhook delivery, transactional email, the scheduled-task runner, and the feature-flag / instance-admin feature toggles.
- **Rollout**: Cloud beta from 2027-03-08 behind the `releases` flag, GA 2027-04-19, self-managed 1.15 (on by default, can be turned off by instance admins). The schema change needs no backfill.
