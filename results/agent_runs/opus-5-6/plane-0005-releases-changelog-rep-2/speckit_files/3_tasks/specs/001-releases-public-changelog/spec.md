# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (epic PRJ-2214, doc rev 6, 2026-12-03). Give teams a first-class release object and a customer-facing changelog built from the work they already track: cross-project releases, release notes, review and scheduled publishing, a hosted changelog page and feed, an in-app widget, subscriber email, and audience-targeted entries."

References such as "PRD FR-21" point to the source PRD. Where this specification deliberately differs from the PRD, the difference and its reason are listed in [Deviations from the PRD](#deviations-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release and write its notes (Priority: P1)

A release manager creates a release, collects work items from several projects by searching or by pasting a list from a spreadsheet, invites a colleague as editor, and polishes the notes. Every item starts with a draft note, so nobody retypes a title. The release manager does not have to be a member of every contributing project.

**Why this priority**: Everything else depends on releases with notes. On its own it already replaces the spreadsheet-and-document workflow.

**Independent Test**: As a workspace Member who belongs to two of five contributing projects, create a release, paste 46 identifiers, edit several notes and confirm the grouped notes are complete.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create release `Web` version `3.8.0` with a target date, **Then** the release is in `draft`, they are its owner, and the activity feed records the creation.
2. **Given** a pasted list of 46 identifiers that are all available to the user, **When** they confirm, **Then** 46 rows appear, each with identifier, title, state, assignees, labels and Release note.
3. **Given** a pasted list containing an identifier that does not exist and one from a secret project that is not available to the user, **When** it is resolved, **Then** both are listed as "not found or not available" with the same wording, and the rest are added.
4. **Given** a public project the user has not joined, or a secret project whose admin has made its items available to releases, **When** the user adds one of its items, **Then** the row is shown and its Release note can be edited, but the user gains no other access to the work item or project.
5. **Given** an item without a Release note, **When** it is added, **Then** the row shows a draft from the title and first paragraph of the description, marked *Draft from work item*.
6. **Given** items labelled `feature`, `improvement`, `bug` and something else, **When** the notes are shown, **Then** they are grouped under *New*, *Improved*, *Fixed* and *Other*, and an editor can move them and add an intro.
7. **Given** a contributor who can edit a work item, **When** they fill in its Release note on the work item, **Then** a draft release containing it shows the new text.
8. **Given** a Guest, **When** they try to list, open or create releases by any route, **Then** access is refused.

---

### User Story 2 - Review and publish, now or on a schedule (Priority: P1)

An editor submits the release, an independent approver reviews the rendered notes and approves, and the release is published immediately or at an exact scheduled time. Nothing is visible outside the workspace before that time.

**Why this priority**: Embargo and approval are the core promise to customers such as Tidewell. A leak or an unreviewed launch cannot be undone.

**Independent Test**: Submit, approve and schedule a release. Check every public surface before the publish time (nothing) and within one minute after it (present).

**Acceptance Scenarios**:

1. **Given** approval is required and a draft `3.8.0`, **When** an editor submits it and an approver with no part in preparing it approves, **Then** the release is `approved` and both actions appear in the activity feed.
2. **Given** a release in review, **When** the approver sends it back with a comment, **Then** it returns to `draft` and the owner and editors see the comment.
3. **Given** an approver who owns, previously owned, edits, submitted or changed the release, **When** they try to approve it, **Then** the approval is refused with an explanation, including after an ownership transfer.
4. **Given** an approved release scheduled for 2027-03-22 09:00 Europe/Oslo, **When** anyone outside the workspace checks the page, release address, feed, widget, images, email or webhook before 09:00, **Then** nothing reveals that the release exists.
5. **Given** the same release, **When** 09:00 passes, **Then** it is live on the page, feed and widget by 09:01, never earlier than 09:00, and subscriber emails begin sending.
6. **Given** an approved release, **When** an editor rewords a note, **Then** approval stays, the change is recorded with before and after text, and approvers can see what changed since approval.
7. **Given** an approved or scheduled release, **When** someone adds an item, widens an audience or changes the version, **Then** approval is withdrawn, any schedule is cancelled, and the owner is told before confirming the change.
8. **Given** an approved release, **When** a contributor who is not an editor changes a note on the work item, **Then** the release keeps its text and shows the change as a suggestion that the owner or an editor can accept.

---

### User Story 3 - Read the public changelog (Priority: P1)

A customer opens the hosted changelog, reads published releases newest first, opens a single release, or follows the feed.

**Why this priority**: This is the public outcome that lets a team stop using its separate changelog tool.

**Independent Test**: Enable the changelog, publish a release and view the page, release address and feed in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** an enabled changelog, **When** a signed-out reader opens it, **Then** they see only published releases with public content, newest first, with the workspace's branding.
2. **Given** a published release with one targeted section, **When** a reader opens the page or feed, **Then** neither the section nor any sign that something was withheld appears.
3. **Given** a release targeted as a whole, **When** a reader opens its address, **Then** they get the same "not found" response as for a release that does not exist.
4. **Given** a scheduled release, **When** a reader fetches the feed, **Then** it is absent; it first appears after publishing.
5. **Given** a published release, **When** its version typo is corrected, **Then** the page and feed update, the old address leads to the new one, and no email is sent.
6. **Given** a published release, **When** it is archived, **Then** it disappears from the page, feed and widget within one minute and its address and images return "not found".

---

### User Story 4 - Ship a hotfix without waiting for approval (Priority: P2)

An on-call engineer creates patch release `Web 3.8.1` at 2am, adds two fixed items, writes two lines and publishes without an approver.

**Why this priority**: Essential to Brightwater, but it is an exception to the main flow and must not become a way around review.

**Independent Test**: With `Web 3.8.0` published, publish `Web 3.8.1` from draft. Then try the same with `Web 4.0.1` when no `Web 4.0.x` has been published.

**Acceptance Scenarios**:

1. **Given** `Web 3.8.0` was published and patch releases may skip review, **When** a Member publishes `Web 3.8.1` from `draft`, **Then** it goes live, is recorded as published without review, and approvers are notified.
2. **Given** no `Web 4.0.x` release was ever published, **When** a Member tries to publish `Web 4.0.1` from `draft`, **Then** normal approval is required and the reason is shown.
3. **Given** a draft patch release scheduled without approval, **When** its name or version changes so it no longer qualifies, **Then** the schedule is cancelled and approval is required.
4. **Given** a workspace that turned off the patch exception, **When** a Member tries to publish `Web 3.8.1` from `draft`, **Then** approval is required.

---

### User Story 5 - Show targeted notes in the customer's own app (Priority: P2)

A customer embeds the widget in its product and identifies signed-in users from its own backend. Enterprise users see Enterprise notes; others do not even learn that they exist. Readers can react and send feedback.

**Why this priority**: Replaces the in-app announcement tool, and is the only place where targeted notes appear.

**Independent Test**: Embed the widget in a test page; view as anonymous, as an identified `enterprise` user and as another identified user; compare entries, then react and send feedback.

**Acceptance Scenarios**:

1. **Given** the embed snippet, **When** an anonymous visitor opens the widget, **Then** they see the latest 20 public entries, with badge and unread count.
2. **Given** a section targeted to `enterprise`, **When** a reader identified with that audience opens the widget, **Then** they see it; an anonymous reader or one without that audience does not, even immediately afterwards from the same network location.
3. **Given** someone who has only the information visible in the embedding page, **When** they try to build their own identity claiming `enterprise`, **Then** it is rejected and they see public entries only.
4. **Given** an expired, altered or over-long identity, **When** it is presented, **Then** the reader is treated as anonymous.
5. **Given** an identified reader, **When** they react twice to an entry, **Then** only the latest reaction counts.
6. **Given** an identified reader who can see an entry, **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created in the feedback project with their name and email and a link to the release.
7. **Given** an admin who regenerates the widget key or the identity secret, **When** the old value is used, **Then** it is rejected immediately.

---

### User Story 6 - Use images from where they already live (Priority: P2)

An editor pastes screenshots or image links from GitHub, Figma, Google Drive, Confluence or an approved internal wiki. Plane copies them, and readers never contact the original host.

**Why this priority**: Without it, partners such as Ostara will not write notes; but text-only releases still have value.

**Independent Test**: Paste one link per supported source plus one unreachable and one disallowed link; check the editor status and the published page.

**Acceptance Scenarios**:

1. **Given** a link that redirects to file storage and declares a generic file type, **When** it is pasted, **Then** the image is copied and shown from Plane.
2. **Given** an approved internal wiki host on a self-managed instance, **When** an image from it is pasted, **Then** it is copied and visible to outside readers after publishing.
3. **Given** a link that points or redirects to a private address that is not approved, **When** it is pasted, **Then** nothing is fetched from that address and the editor sees "address not allowed".
4. **Given** a link that returns a sign-in page or other non-image content, **When** it is pasted, **Then** the copy fails, the editor sees the reason category and is offered upload, and none of the returned content is shown.
5. **Given** an image that still could not be copied, **When** the release is published, **Then** the image is left out, the original link is not exposed, and the publish log records it.

---

### User Story 7 - Preview on the real page (Priority: P3)

A signed-in workspace Member or Admin sees unpublished releases in place on the changelog, marked "Preview", and can preview in the widget on a staging app.

**Why this priority**: Raises confidence before launch, but the editor's rendered view already covers the minimum need.

**Independent Test**: Open the changelog as a Member with a scheduled release, then immediately in a signed-out browser.

**Acceptance Scenarios**:

1. **Given** a signed-in Member, **When** they open the changelog, **Then** draft, in-review, approved and scheduled releases appear in place with a "Preview" ribbon.
2. **Given** a Member has just previewed, **When** a signed-out reader, Guest or member of another workspace opens the same address, **Then** they see published content only.
3. **Given** a Member starts a widget preview from Plane, **When** they open the staging app with it, **Then** the widget shows unpublished releases with the ribbon until the preview expires; merely being signed in to Plane does not expose them to the embedding app.

---

### User Story 8 - Get release updates by email (Priority: P3)

A reader subscribes on the changelog page, confirms their address and receives one email per published release until they unsubscribe.

**Why this priority**: Extends reach once the public changelog exists.

**Independent Test**: Subscribe, confirm, publish a partly targeted release, check the email and unsubscribe.

**Acceptance Scenarios**:

1. **Given** a new address, **When** the reader subscribes, **Then** they get a confirmation link valid for 48 hours and no release email until they confirm.
2. **Given** an address that is already subscribed, **When** someone submits it again, **Then** the page shows the same message as for a new address.
3. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email with public content only.
4. **Given** any release email, **When** the reader uses the one-click unsubscribe, **Then** no further release emails are sent and no sign-in is needed.

---

### Edge Cases

- **Paste limits**: more than 500 entries are refused with a clear message and nothing is added. Duplicates and already-added items are reported, not added twice. Links to another workspace are treated as not available.
- **Item from a secret project in a shared release**: people without access to it see "Item from a private project" and any hand-written note, never its title, draft, assignees or identifier, including in the activity feed.
- **Work item deleted, or its project archived or deleted, before publishing**: the item leaves the release and the owner is notified. Published releases do not change.
- **Item in several releases**: the Release note is shared. The editor shows where else it is used and warns when a note is targeted in one release and public in another.
- **Same version, different names** (`Web 3.8.0`, `Mobile 3.8.0`): each gets its own public address.
- **Free-text versions** (`2027.04`): sorted after parsed versions, then by target date; never treated as patch releases.
- **Scheduled time in the past, or skipped or repeated by a clock change**: past times are refused; the resolved time and UTC offset are shown for confirmation.
- **Scheduler outage or overlapping runs**: overdue releases publish on recovery, exactly once, and the delay is logged.
- **Publishing fails part-way**: either the whole release becomes public or none of it; retrying never sends a second email or webhook to a recipient already served.
- **Owner or editor leaves the workspace or becomes a Guest**: they lose release access at once. Workspace admins can assign a new owner. Existing schedules stand.
- **No eligible approver**: submission explains this and points admins to add an approver or change the approval setting.
- **Approval turned on, or changelog or Releases turned off, while something is scheduled**: conditions are checked again at publish time; a release that no longer qualifies is held and its owner notified.
- **All content is targeted**: nothing appears on the page, feed or email; entries appear only to matching readers in the widget.
- **An audience in use is deleted**: deletion is blocked until content is retargeted. It never makes targeted content public.
- **Archive during an email send**: messages not yet sent are cancelled; sent ones cannot be recalled.
- **Feedback project missing, deleted or without Intake**: the feedback option is hidden and admins see a warning.
- **Widget service unavailable**: the host application keeps working and the widget stays hidden.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases and access

- **FR-001**: Workspace Members and Admins MUST be able to view releases and create them; the creator becomes the owner. Guests and non-members MUST have no access by any route.
- **FR-002**: A release MUST have a name, version (free text, up to 40 characters), target date, status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), owner, editors, publish time, sections and items.
- **FR-003**: Versions matching `MAJOR.MINOR.PATCH`, with an optional `v` prefix, MUST be parsed for the version badge and sorting.
- **FR-004**: The owner MUST be able to invite workspace Members or Admins as editors, remove them, and transfer ownership to one. Workspace admins MUST be able to reassign ownership.
- **FR-005**: Only the owner, editors and workspace admins MUST be able to change a release. Only the owner and workspace admins MUST be able to archive it.
- **FR-006**: Every permission and state rule in this specification MUST apply equally in the app and in the public API for automation, using the current access of the token's user.
- **FR-007**: The releases list MUST filter by status, project, owner and target date and sort by parsed version (newest first), then target date. Projects the viewer cannot see MUST NOT be named in filters or results.
- **FR-008**: Name and version MUST be editable at any time. After publishing, pages and feed update in place, no new email or webhook is sent, and previous public addresses lead to the current one.
- **FR-009**: Status changes MUST follow only the transitions defined here. Archiving is final in this release.

#### Adding items across projects

- **FR-010**: Users MUST be able to add items with a search picker limited to work items they can already see in projects they belong to.
- **FR-011**: Users MUST be able to paste up to 500 work-item identifiers or work-item links at once, resolved only within the current workspace.
- **FR-012**: An item MUST be available for adding only if at least one of these holds: (a) the user can already see it as a project member; (b) its project is one the user may join without an invitation (for Members, a public project); (c) a project admin has made the secret project's items available to releases.
- **FR-013**: Project admins MUST be able to turn "Available to releases" on or off for a secret project. It is off by default, explains that all workspace Members and Admins will be able to read release-row details, and each change is recorded.
- **FR-014**: Identifiers that do not exist and those that are not available MUST be reported identically.
- **FR-015**: Access through a release MUST be limited to the row fields (identifier, title, state, assignees, labels, Release note and its draft) and MUST NOT grant access to the full description, comments, attachments, activity or project.
- **FR-016**: Row details, drafts and activity entries MUST be shown per viewer under the FR-012 rules. Viewers without access see a neutral placeholder and any hand-written note, so that the release can still be reviewed.
- **FR-017**: An item MUST be able to belong to several releases, once each, and be removable until the release is published.

#### Release notes

- **FR-018**: Every work item MUST have a Release note field (rich text, up to 2,000 visible characters), shown below the description in the detail and peek views and editable by anyone who can edit the item.
- **FR-019**: The Release note MUST NOT appear on publicly published project boards or other existing public work-item views.
- **FR-020**: Items without a Release note MUST show a text-only draft made from the title and first paragraph of the description, marked *Draft from work item*.
- **FR-021**: Owners, editors and workspace admins MUST be able to edit the Release note of any item in the release that is available to them under FR-012, whether or not they are project members. The change MUST be saved to the work item and recorded in its activity under their name. It MUST NOT allow changing any other field.
- **FR-022**: Before submitting, or publishing without review, the user MUST be shown the rendered notes with automatic drafts highlighted and MUST confirm them. A draft from an item whose details the user cannot see MUST be replaced by a written note or confirmed by someone who can see it.
- **FR-023**: On submission, or on publishing or scheduling without review, the release MUST keep its own copy of the notes. Later changes made on the work item MUST appear as suggestions that an owner or editor accepts, never flowing in automatically.
- **FR-024**: Notes MUST be grouped by label name through a workspace-wide section map (default `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*, otherwise *Other*). With several matching labels, the first match in the map's order applies. Editors MUST be able to move and reorder items and add a section intro.
- **FR-025**: Everything shown to readers MUST be limited to safe formatting, so that no note, intro, title, name or link can run code or alter the page, feed, email or the customer's application. Links MUST be limited to web and email addresses.
- **FR-026**: Public content MUST contain only release name, version, publish date, sections, intros, notes and images. Work-item identifiers, states, assignees, labels, project names, member mentions and author names MUST NOT be added to it.

#### Images

- **FR-027**: Notes MUST support uploaded images, pasted images and image links, including links that redirect (up to 5 times) or declare a generic file type.
- **FR-028**: Linked images MUST be copied into Plane while the release is being edited, and the copy is what reviewers see and what is published. The copy status MUST be visible in the editor, with retry and upload as fallbacks.
- **FR-029**: A copy MUST be accepted only if its actual content is a PNG, JPEG, GIF or WebP image, regardless of declared type, and is stored and served as that detected type. Other content, including SVG and web pages, MUST be refused.
- **FR-030**: Each copy MUST be limited to 10 MB (configurable by the instance) and 30 seconds in total, enforced during transfer. Images with excessive pixel dimensions MUST be refused.
- **FR-031**: Image copying MUST reach only public internet addresses, except for approved internal hosts. This MUST be checked against the address actually contacted, for the first request and every redirect. No Plane or user credentials may be sent.
- **FR-032**: Internal image hosts (host names or address ranges) MUST be approved by an instance admin on self-managed installations; workspace admins then choose which approved hosts their workspace uses. Loopback, link-local and cloud-metadata addresses MUST never be allowed. The option MUST NOT be available on Plane Cloud.
- **FR-033**: Copy failures MUST show only the image link, the time, the HTTP status if any and a reason category. Returned content MUST NOT be shown or stored. The publish log MUST be visible only to the owner, editors and workspace admins.
- **FR-034**: An image that could not be copied MUST be left out of published content; public surfaces MUST NOT refer to the original address.
- **FR-035**: An image already stored in Plane MUST be usable only if it belongs to the same workspace and the person adding it may view it. The release uses its own copy.
- **FR-036**: Release images MUST follow the visibility of their entry: not retrievable by outsiders before publishing or after archiving, and retrievable for targeted entries only by entitled readers.

#### Review and publishing

- **FR-037**: Workspace admins MUST be able to set **Require approval before publishing** (on by default) and list Members as additional approvers. Workspace admins are always approvers.
- **FR-038**: The owner, editors and workspace admins MUST be able to submit a draft. Approvers MUST be able to approve it or send it back to `draft` with a comment.
- **FR-039**: Nobody MUST be able to approve a release that they own or have owned, are or were an editor of, submitted, or changed.
- **FR-040**: With approval required, a release MUST be publishable or schedulable only when approved, except as in FR-041. With approval not required, the owner, editors and workspace admins may publish or schedule from `draft`.
- **FR-041**: A patch release MAY be published or scheduled from `draft` without review only if its version parses with a non-zero PATCH number, a release with the same name (ignoring case) and the same MAJOR and MINOR numbers has already been published in the workspace, and the workspace setting **Patch releases skip review** (on by default) is on.
- **FR-042**: Publishing without review MUST be marked as such in the activity feed and MUST notify approvers.
- **FR-043**: While `approved` or `scheduled`, rewording notes and intros, replacing images, reordering, moving items between existing sections, removing items and correcting the release name MUST keep the approval. Adding an item, changing the version, or changing an audience so that anyone new could see content MUST return the release to `draft` and cancel any schedule, after a warning.
- **FR-044**: Approvers MUST be notified of edits made after approval (grouped, not one notice per edit) and MUST be able to see the differences from what was approved and withdraw approval until publishing.
- **FR-045**: Users MUST be able to publish now or schedule by date, time and time zone. Unscheduling returns the release to `approved`, or to `draft` if it was scheduled without approval.
- **FR-046**: Scheduled releases MUST go live no earlier than, and within 60 seconds after, their publish time. Slow follow-up work such as email MUST NOT delay this.
- **FR-047**: All publishing conditions (approval, patch eligibility, changelog enabled, feature enabled) MUST be checked again at publish time. A release that fails MUST be held with its owner notified.
- **FR-048**: Publishing MUST create a fixed snapshot that is the only source for the page, feed, widget, email and webhook. Later work-item changes MUST NOT affect it.
- **FR-049**: Publishing MUST happen once per release even with retries or simultaneous requests, with at most one email per subscriber and one logical webhook event per release.
- **FR-050**: The owner, editors and workspace admins MUST be able to correct wording and images of a published release. Only the edited parts change, the edit is recorded and approvers are notified. When approval is required, adding content or widening an audience MUST be approved by an eligible approver before it becomes public.
- **FR-051**: The webhook event `release.published` MUST be sent only on publishing, only to webhooks that opted in to it, and contain only release name, version, address, publish time and public notes. For a release with no public content, no event is sent.

#### Public changelog, feed and preview

- **FR-052**: Workspace admins MUST be able to turn the changelog on or off and set title, logo, accent color and an optional "Back to product" web link. When off, all public changelog surfaces return "not found" and releases cannot be published.
- **FR-053**: The changelog MUST be available at `/{workspace_slug}/changelog` on the Space host, with a stable, unique address below it for each release.
- **FR-054**: The page MUST list published releases newest first with sections, images and reaction counts for public entries.
- **FR-055**: The feed at `/{workspace_slug}/changelog/feed.xml` MUST contain the last 50 published releases with full public notes. It MUST NOT contain unpublished or scheduled releases.
- **FR-056**: Before publishing, no public surface MAY reveal a release's existence, name, version, address, content, images or publish time. Unpublished, archived, fully targeted and non-existent releases MUST be indistinguishable to outside readers.
- **FR-057**: Targeted content MUST NOT appear, be counted or be hinted at on the page, feed, email or webhook, or in the widget for readers not entitled to it.
- **FR-058**: Signed-in workspace Members and Admins MUST see unpublished releases in place on the changelog and release pages with a "Preview" ribbon. Guests and members of other workspaces MUST see only what the public sees.
- **FR-059**: Widget preview MUST be started deliberately from Plane by a Member or Admin, last at most 1 hour, apply to that workspace only and end if the person loses access. The widget MUST NOT use the viewer's Plane sign-in on the embedding site.
- **FR-060**: Responses containing preview, targeted or per-reader content MUST never be stored where they can be served to another reader. Only content identical for every anonymous reader may be shared through caches.
- **FR-061**: Publishing, archiving, turning the changelog off and post-publish edits MUST take effect on all public surfaces within 60 seconds, regardless of caching.

#### Email updates

- **FR-062**: Readers MUST be able to subscribe with an email address and MUST confirm through a single-use link valid for 48 hours, with an explicit action on the opened page. Unconfirmed addresses receive nothing else and are deleted within 7 days.
- **FR-063**: The subscribe form MUST respond identically for new, pending and subscribed addresses, and MUST limit repeated requests per address and per source.
- **FR-064**: Confirmed subscribers MUST receive one email per published release with public content only; a release with no public content sends none. Recipients MUST NOT see each other.
- **FR-065**: Every release email MUST have a one-click unsubscribe that works without sign-in and cannot be guessed for another person.
- **FR-066**: Subscriber addresses MUST be accessible only to workspace admins and MUST be deleted on request.

#### Widget, identity and feedback

- **FR-067**: Turning on the changelog MUST generate a public **widget key** (`pcw_` followed by 32 hexadecimal characters) used in the embed snippet to select the workspace. The key MUST grant nothing beyond what an anonymous reader can do.
- **FR-068**: Reader identities MUST be signed with a separate **identity secret** that is never included in the snippet, widget or any public response. Only workspace admins may create or regenerate it, and it is shown in full only when created. Setup guidance with Node and Python examples MUST state that it belongs only on the customer's server.
- **FR-069**: An identity MUST be accepted only if its signature is valid for that workspace's identity secret using the one supported signing method, it contains a user id, and it has an expiry no more than 24 hours ahead. Anything else MUST be treated as anonymous. Unknown audience keys are ignored.
- **FR-070**: Workspace admins MUST be able to regenerate the widget key and identity secret independently; the old value stops working immediately.
- **FR-071**: The widget MUST show a "What's new" badge, an unread count and the latest 20 entries the reader may see. Identified readers have a count per reader; anonymous readers have one per browser.
- **FR-072**: Identified readers MUST see public entries plus those targeted to any of their audiences.
- **FR-073**: Readers MUST be able to react with an emoji, one current reaction per reader per entry. Anonymous reactions are counted per browser.
- **FR-074**: Only identified readers MUST be able to send feedback (text only, up to 5,000 characters). It creates a pending Intake item in the chosen feedback project of the same workspace with the title, requester name and email, and release link described in User Story 5. Submitted text MUST be treated as untrusted.
- **FR-075**: Reactions and feedback MUST be accepted only for published entries that the reader may see. Name, email and user id MUST come only from the verified identity.
- **FR-076**: Subscriptions, reactions, feedback and identity attempts MUST be protected against automated abuse, without blocking ordinary widget reading by many users behind one network address.
- **FR-077**: The widget MUST NOT block, slow noticeably or break the host page, and MUST follow the reader's light or dark preference.

#### Audiences

- **FR-078**: Workspace admins MUST be able to define audiences with a unique key and display name. A key cannot change while in use, and an audience in use cannot be deleted.
- **FR-079**: Owners, editors and workspace admins MUST be able to target a whole release, a section or an item to one or more audiences. Untargeted content is public.
- **FR-080**: When targeting is set at several levels, a reader MUST satisfy every targeted level (release, section and item); within one level any listed audience is enough. The editor MUST let the user preview as a chosen audience or as the public.

#### Administration, records and rollout

- **FR-081**: Only workspace admins MUST be able to view or change changelog settings, keys and secrets, audiences and approvers. Changes MUST be recorded with actor and time, without recording secret values.
- **FR-082**: The release activity feed MUST record creation, item additions and removals, note edits (before and after), submission, approval, sending back, withdrawal of approval, scheduling, unscheduling, publishing (with or without review), name, version, audience, editor and owner changes, and archiving, each with actor and time. Entries MUST NOT be editable or deletable by users.
- **FR-083**: Releases MUST be controllable per workspace on Cloud and by instance admins on self-managed installations. When off, app, API and public surfaces are unavailable and nothing is published; data is kept.
- **FR-084**: The product MUST record the adoption, quality, reach and performance measures needed for the success criteria. Reader measures MUST be aggregated, and MUST NOT include secrets, identity tokens or email addresses.

### Permissions Summary

| Action | Who |
|---|---|
| View releases in the app; create a release | Workspace Members and Admins |
| Edit a release, submit, publish, schedule, unschedule (when conditions are met) | Owner, editors, workspace admins |
| Manage editors, transfer ownership | Owner, workspace admins |
| Approve, send back, withdraw approval | Approvers with no part in preparing the release (FR-039) |
| Archive | Owner, workspace admins |
| Make a secret project's items available to releases | Admins of that project |
| Edit a Release note on the work item | Anyone who can edit the work item |
| Changelog settings, audiences, approvers, keys, choice of approved image hosts | Workspace admins |
| Approve internal image hosts for the installation | Instance admins (self-managed only) |
| Preview unpublished releases | Signed-in workspace Members and Admins |
| Read public content | Anyone |
| Read targeted content | Identified readers in a matching audience |

### Key Entities *(include if feature involves data)*

- **Release**: a named, versioned collection of items in a workspace, with status, dates, owner, editors, approval record, audiences and published snapshot.
- **Release Item**: a work item's place in a release, with section, order, audiences and the release's copy of its note.
- **Release Section**: a named, ordered group of items with an optional intro and audiences.
- **Release Note**: the reader-facing text of a work item, shared by all releases containing it until each takes its copy.
- **Published Snapshot**: the fixed content that readers see, with the audiences entitled to each entry.
- **Release Image**: Plane's own copy of an image, whose visibility follows its entry.
- **Release Activity / Publish Log**: the history of who did what, and the outcome of each image copy.
- **Changelog Settings**: one per workspace; branding, approval rules, section map, feedback project, widget key, identity secret and selected image hosts.
- **Audience**: a group of the customer's own users, known by key.
- **Subscriber**: a reader's email address with its confirmation and unsubscribe state.
- **Reader**: an anonymous browser or an identified user of the customer's product, with read state and reactions.
- **Feedback**: a reader's message about an entry, stored as an Intake item.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager assembles a 46-item release across five projects in under 5 minutes, and a 500-entry paste shows its result within 10 seconds.
- **SC-002**: 100% of added items have a note or draft immediately, with no title retyped.
- **SC-003**: 100% of scheduled releases go live no earlier than their publish time, and 99.9% within 60 seconds after it.
- **SC-004**: In embargo tests of every public surface before publish time, zero details of an unpublished release are found, including directly after a member's preview.
- **SC-005**: In audience tests across all surfaces and reader types, zero targeted entries reach a reader outside the audience, including directly after an entitled reader's visit.
- **SC-006**: No identity made with only publicly visible information is accepted.
- **SC-007**: With approval required, 100% of published releases have an independent approval or a recorded patch exception, and the feed names who submitted, approved and published.
- **SC-008**: Public changelog pages start to arrive within 200 ms and public widget entries within 150 ms for 95% of requests measured at the network edge; entries for identified readers within 300 ms for 95% of requests.
- **SC-009**: At least 95% of public widget requests are served without recomputing content.
- **SC-010**: Archived or corrected content is gone or updated on all public surfaces within 60 seconds.
- **SC-011**: Reachable, unauthenticated image links from GitHub, Figma exports, Google Drive, Confluence and approved internal hosts are copied successfully in at least 95% of cases, and published pages make zero requests to original image hosts.
- **SC-012**: A qualifying two-item hotfix goes from creation to public in under 5 minutes with no second person involved.
- **SC-013**: Each design partner can publish through its primary flow during beta without another changelog or announcement tool.

## Assumptions

### Deviations from the PRD

The following PRD statements conflict with its own goals or with existing access rules. Each keeps the partner need while removing the conflict. They should be confirmed with the PM and Eng lead.

| PRD statement | Decision here | Reason |
|---|---|---|
| The feed lists scheduled releases with their publish time (FR-21) | Published releases only (FR-055) | Publicly reveals embargoed launches, contradicting Goal 4 |
| One widget key also signs reader identities (FR-26) | Separate server-side identity secret (FR-067 to FR-070) | The widget key is visible in every embedding page, so anyone could claim any audience or impersonate a reader. Setup now needs one extra value |
| All changelog reads cached by address and marked public for 5 minutes (§7.2) | Only anonymous content is shared (FR-060); changes visible within 60 seconds | Preview, targeted and per-reader content would be served to the public; a stale copy would miss the exact publish time |
| Any workspace identifier can be pasted, read and edited (FR-3, FR-10) | Works directly for public projects; secret projects need a one-time project admin opt-in (FR-012 to FR-016) | Otherwise any Member could read titles and descriptions of secret projects by guessing identifiers |
| Any non-zero PATCH number skips review (FR-15) | Must follow a published release of the same name and MAJOR.MINOR; can be turned off (FR-041) | The version is free text, so `4.0.1` would bypass approval for a major launch |
| Approval stays through every edit (FR-16) | Stays for wording and layout; not for new items, version changes or wider audiences (FR-043) | Otherwise unreviewed content can be published under an existing approval |
| An approver cannot approve a release they own (FR-14) | Extended to former owners, editors, submitters and anyone who changed it (FR-039) | A transfer of ownership would otherwise allow self-approval |
| Workspace admins define internal image hosts (FR-12, §10) | Instance admins approve, workspace admins select; self-managed only (FR-032) | Workspace admins do not control the installation's network; on Cloud this would open Plane's internal network |
| Images are stored with the type the source reports (§7.3) | Type detected from content; images only (FR-029) | Generic types still work, but web pages and scripts cannot be hosted as images |
| Failed images keep their original URL, and the log shows the first 200 bytes (§7.3) | Image omitted; reason category only (FR-033, FR-034) | Exposes internal addresses to readers and internal responses to editors; contradicts the no-hotlinking rule |
| Images are copied at publish time (§7.3) | Copied while editing (FR-028) | Reviewers see the real result, and slow hosts cannot delay a scheduled launch |
| The widget previews using the Plane sign-in (FR-22, §7.2) | Explicit, short-lived widget preview (FR-059) | The embedding site could otherwise read unpublished content of any signed-in member |
| Widget entries p95 < 150 ms for all readers (Goal 6) | 150 ms for public, 300 ms for identified readers (SC-008) | Identified responses cannot be shared between readers |

### Decisions on open questions

- The section map is workspace-wide for GA (PRD Q1).
- Reaction counts are public for public entries, as PRD FR-20 states (Q2). Counts on targeted entries are visible only to entitled readers and in Plane.
- Archiving does not recall sent emails; their links to the release return "not found" (Q3).
- The widget follows the reader's light or dark preference; there is no separate theme setting (Q4).
- The feed stays at 50 releases for GA (Q5).

### Other assumptions

- Workspace admins can do anything an owner or editor can on a release, following the PRD's edit permission; doing so removes their eligibility to approve it.
- A sole workspace admin who prepares a release needs another approver, or must turn off required approval; both choices are recorded.
- "Unpublishing" in the PRD means archiving; there is no separate action or status.
- Teams whose first release in Plane is a patch need approval once, because no earlier release of that line exists in Plane.
- Images behind a sign-in cannot be copied from a link, since Plane sends no credentials; editors upload or paste them.
- Images from approved internal hosts become public when published; choosing to include them is the editor's responsibility.
- Any workspace Member or Admin may see unpublished releases inside Plane. The embargo applies to people outside the workspace.
- Existing workspace roles, project visibility, Intake, webhooks, email delivery, file storage, public Space pages and background scheduling are reused. Outgoing email must be configured for subscriber email and notifications.
- Section names, notes and changelog titles are not translated. New product interface text follows the existing translation process.
- No existing work items, modules or cycles are converted; the Release note starts empty.
- The project constitution in this repository is an unfilled template, so it adds no constraints.

### Out of scope

- Custom domains, translated notes, AI-written notes, syncing with code-host releases or tags, deployment tracking and per-project changelogs.
- Restoring archived releases, sending targeted content by email or feed, and copying images from sources that need sign-in.
- Rollout dates remain as in the PRD: Cloud beta 2027-03-08, GA 2027-04-19, self-managed 1.15.
