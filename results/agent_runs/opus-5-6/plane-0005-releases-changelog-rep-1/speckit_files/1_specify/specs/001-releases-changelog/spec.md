# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-changelog`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Releases & Public Changelog (doc rev 6, 2026-12-03, epic PRJ-2214)". Teams get a workspace-level release object that collects work items from any project, release notes drafted from those items, review and scheduled publishing, and a public changelog (hosted page, feed, in-app widget, subscriber email) with content targeted to audiences.

References such as "PRD FR-21" point to the source PRD. Where this specification departs from the PRD, the change and its reason are listed in [Departures from the PRD](#departures-from-the-prd).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release from many projects (Priority: P1)

Sam, a release manager, creates the release `Web 3.8.0`, adds work items by searching and by pasting a column of identifiers from a spreadsheet, and invites Priya as an editor. Sam belongs to only two of the five contributing projects.

**Why this priority**: Every other story needs a release with items in it. It also replaces the misuse of modules and labels as releases.

**Independent Test**: Create a release, paste a mixed list of valid and invalid identifiers from several projects, and check the resulting rows, the list of unresolved entries and the access of the invited editor.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with a name, version and target date, **Then** it is saved as `draft` with them as owner.
2. **Given** a list of 46 valid identifiers from five projects that are open to releases, **When** Sam pastes it, **Then** 46 rows appear, including items from projects Sam is not a member of.
3. **Given** a pasted list containing unknown identifiers, **When** it is resolved, **Then** the valid items are added and the others are listed for correction.
4. **Given** an identifier from a secret project that Sam is not a member of and that is not open to releases, **When** Sam pastes it, **Then** it is listed exactly as an unknown identifier would be, and nothing reveals that the item exists.
5. **Given** a link to a work item in another workspace, **When** it is pasted, **Then** it is listed as unresolved.
6. **Given** a workspace Guest, **When** they try to open Releases, **Then** access is refused.

---

### User Story 2 - Write the release notes (Priority: P1)

Engineers fill in a short Release note on their work items. In the release editor, items without a note show a draft built from the work item. Priya rewrites notes, arranges sections, and adds images from Figma and the internal wiki.

**Why this priority**: Removing the retyping of work-item titles is the core value of the feature.

**Independent Test**: Add items with and without Release notes to a release, edit them from both the work item and the release editor, and check the text, sections and activity in both places.

**Acceptance Scenarios**:

1. **Given** an item with an empty Release note, **When** it is added to a release, **Then** its row shows a draft marked *Draft from work item*.
2. **Given** an item in a project open to releases that Priya is not a member of, **When** Priya edits its note in the release editor, **Then** the note is saved on the work item and appears in its activity under Priya's name, and Priya gains no other access to the item.
3. **Given** items labelled `feature`, `improvement`, `bug` and `chore`, **When** they are added with the default section map, **Then** they are grouped under *New*, *Improved*, *Fixed* and *Other*.
4. **Given** a release that has been submitted, **When** anyone changes the note from the work item itself or from another release, **Then** the release's text does not change and its editors are offered the new text.
5. **Given** a pasted image link that Plane cannot copy, **When** the editor views the release, **Then** the image is flagged with a reason and an option to upload it instead.

---

### User Story 3 - Review, schedule and publish (Priority: P1)

Priya submits the release, Lena approves it, and Priya schedules it for 09:00 Europe/Oslo. It goes live at 09:00 and not before.

**Why this priority**: Embargo and approval are the main reasons that Tidewell and similar customers would adopt the feature.

**Independent Test**: Take a minor release through submit, approve and schedule while polling every public surface as an anonymous reader. Nothing appears before the scheduled time, and the release appears within a minute after it.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** an owner or editor tries to publish an unapproved major or minor release, **Then** publishing is refused.
2. **Given** a release in review, **When** an eligible approver sends it back with a comment, **Then** it returns to `draft` with the comment in its activity.
3. **Given** an approver who owns the release, or who owned it earlier or submitted it, **When** they try to approve it, **Then** approval is refused.
4. **Given** an approved or scheduled release, **When** an editor rewords a note, **Then** the approval and schedule are kept and the edit is recorded.
5. **Given** a scheduled release, **When** an editor adds an item or makes targeted content visible to more readers, **Then** they are warned first and, if they continue, the release is unscheduled and returns to review.
6. **Given** a release scheduled for 09:00, **When** any public surface is read at 08:59, **Then** nothing about the release is present.
7. **Given** the same release, **When** the surfaces are read at 09:01, **Then** the page, feed and widget all show it.

---

### User Story 4 - Publish a hotfix without waiting (Priority: P1)

On-call engineer Dev creates `Web 3.8.1` at 2am, adds two items, writes two lines and publishes.

**Why this priority**: Brightwater cannot adopt the approval workflow without it.

**Independent Test**: With approval required, publish `3.8.1` directly from `draft`, then try to use the same path to publish a major or minor version.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** Dev publishes a `3.8.1` release from `draft`, **Then** it is published and the activity feed records that it skipped review as a patch release.
2. **Given** an unapproved patch release that is scheduled, **When** its version is changed to `4.0.0`, **Then** it is unscheduled and returns to `draft`.
3. **Given** a published patch release that was never approved, **When** its owner changes the version to `4.0.0`, **Then** the change does not take effect until an eligible approver confirms it.

---

### User Story 5 - Read the public changelog (Priority: P1)

Anyone on the internet can read the workspace's changelog page and release pages, or follow the feed.

**Why this priority**: This is the customer-facing outcome that replaces Headway, Beamer and similar tools.

**Independent Test**: Publish releases with public and targeted content, then read the page, release pages and feed as an anonymous reader.

**Acceptance Scenarios**:

1. **Given** published releases, **When** a reader opens the changelog, **Then** releases appear newest first with sections, images and reaction counts.
2. **Given** a release with a targeted section, **When** a reader opens the page or feed, **Then** the section is absent and nothing hints that it exists.
3. **Given** a published release with a typo in its version, **When** the owner corrects it, **Then** the page and feed update in place, the old address leads to the new one, and no email is sent.
4. **Given** a published release, **When** it is archived, **Then** it disappears from the page, feed and widget, and its address returns "not found".
5. **Given** an address for an unpublished release, **When** an anonymous reader opens it, **Then** the response is the same as for a release that never existed.

---

### User Story 6 - Show "What's new" inside the customer's app (Priority: P2)

Corvid embeds the widget. It shows an unread badge and recent entries, and Enterprise users also see Enterprise-only notes.

**Why this priority**: This replaces a second paid tool, but the hosted changelog already delivers value without it.

**Independent Test**: Embed the widget in a test app and read it anonymously, as a user in `enterprise`, as a user in no audience, and with a forged identity.

**Acceptance Scenarios**:

1. **Given** an anonymous user, **When** the widget loads, **Then** it shows the latest 20 public entries and an unread count.
2. **Given** a user identified by the customer's backend with audience `enterprise`, **When** the widget loads, **Then** public entries and `enterprise` entries are shown.
3. **Given** an identity signed with anything visible in the customer's page source, including the widget key, **When** it is presented, **Then** it is rejected and only public entries are returned.
4. **Given** an Enterprise user has just loaded entries, **When** an anonymous or differently targeted user makes the same request, **Then** they never receive the Enterprise entries.
5. **Given** an admin regenerates the widget key, **When** the old key is used, **Then** the request is refused.

---

### User Story 7 - Copy images from anywhere, safely (Priority: P2)

Jonas at Ostara pastes screenshots from GitHub, Figma, Google Drive, Confluence and the internal wiki, and readers see them without contacting any of those systems.

**Why this priority**: Ostara says nobody will write notes without this. Plain upload works as a fallback.

**Independent Test**: Publish a release with images from redirecting hosts, a permitted internal host, a forbidden internal address and a non-image file, then check what readers receive and what the publish log shows.

**Acceptance Scenarios**:

1. **Given** an image link that redirects to temporary storage and is labelled as generic binary data, **When** the release is published, **Then** readers get a copy served by Plane.
2. **Given** the instance admin has permitted `wiki.ostara.internal` and the workspace admin has enabled it, **When** a note uses an image from it, **Then** the image is copied.
3. **Given** a link that leads, directly or through a redirect, to an internal address that is not permitted, **When** the release is published, **Then** no request reaches that address and the image is left out of the public notes.
4. **Given** a link that returns a web page or script labelled as an image, **When** the release is published, **Then** nothing is stored or served from it.
5. **Given** a failed copy, **When** the editor opens the publish log, **Then** it shows the link and a reason, but none of the content that was returned.

---

### User Story 8 - Preview before publishing (Priority: P2)

Priya opens the public changelog while signed in to Plane and sees unpublished releases in place with a "Preview" ribbon. She can also preview them in the widget on her company's staging app.

**Why this priority**: It raises confidence in review, but the editor's rendered view covers the basic need.

**Independent Test**: Open the changelog as a Member, then as an anonymous reader and a Guest, and compare. Load the widget on a staging site with and without a preview pass.

**Acceptance Scenarios**:

1. **Given** a signed-in workspace Member, **When** they open the changelog, **Then** draft, in-review, approved and scheduled releases appear with a "Preview" ribbon.
2. **Given** a Member has just viewed a preview, **When** an anonymous reader opens the same address, **Then** they see only published content.
3. **Given** a workspace Guest or a member of another workspace, **When** they open the changelog, **Then** they see only published content.
4. **Given** a Member's preview pass for a release, **When** the staging app gives it to the widget, **Then** that release appears with the ribbon until the pass expires.
5. **Given** a signed-in Member visits an unrelated website that embeds the widget, **When** the widget loads, **Then** no unpublished content is returned.

---

### User Story 9 - Get updates by email (Priority: P2)

A reader subscribes on the changelog page, confirms their address and receives one email per release.

**Why this priority**: It is needed to replace competing tools, but it depends on the public changelog.

**Independent Test**: Subscribe, confirm, publish a partly targeted release, check the email, then unsubscribe.

**Acceptance Scenarios**:

1. **Given** a reader submits an address, **When** they confirm within 48 hours, **Then** they are subscribed. After 48 hours the link no longer works.
2. **Given** a confirmed subscriber, **When** a release is published, **Then** they receive exactly one email, without targeted content.
3. **Given** a release targeted as a whole, **When** it is published, **Then** no subscriber email is sent.
4. **Given** any changelog email, **When** the recipient uses the unsubscribe link, **Then** they are unsubscribed with one click and without signing in.

---

### User Story 10 - React and send feedback (Priority: P3)

Readers react to entries with an emoji, and identified readers send feedback that arrives as Intake items.

**Why this priority**: It closes the loop with customers but is not required to publish a changelog.

**Independent Test**: React and send feedback as anonymous and identified readers, then check the counts and the resulting Intake item.

**Acceptance Scenarios**:

1. **Given** a reader has reacted to an entry, **When** they pick another emoji, **Then** the reaction is replaced and not added to.
2. **Given** an identified reader, **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` is created with their verified name and email and a link to the release.
3. **Given** an anonymous reader, **When** they try to send feedback, **Then** it is refused.
4. **Given** the feedback project also has a public board, **When** an anonymous visitor reads the board, **Then** no requester name or email is visible.

---

### User Story 11 - Configure the changelog (Priority: P2)

A workspace admin turns the changelog on and sets branding, approvers, approval, sections, audiences, the widget, the feedback project and image hosts.

**Why this priority**: The defaults are enough for a first release, except for turning the changelog on, which stories 5, 6 and 9 need.

**Independent Test**: Change each setting as an admin and check its effect. Confirm that a Member cannot see or change the settings.

**Acceptance Scenarios**:

1. **Given** a workspace Member who is not an admin, **When** they try to open or change changelog settings, **Then** they are refused and never see the identity signing secret.
2. **Given** an audience used by any release, **When** an admin tries to delete it, **Then** deletion is refused with a list of where it is used, and the content stays targeted.
3. **Given** a Cloud workspace, **When** an admin opens changelog settings, **Then** internal image hosts are not offered.

### Edge Cases

- **Paste limits**: more than 500 entries are refused with a clear message and nothing is added. Duplicates within the list, or already in the release, are ignored and counted.
- **Work item deleted**: before publishing, it leaves the release and the removal is recorded. After publishing, the published notes are unaffected.
- **Item moved out of a targeted section**: if this makes the content visible to more readers, it is treated as broadening the audience (FR-027).
- **Several matching labels**: the first match in section-map order decides the section.
- **Two products with the same version**: `Web 3.8.0` and `Mobile 3.8.0` have different public addresses.
- **Missed schedule**: if publishing was unavailable at the scheduled time, the release goes out as soon as service resumes, once.
- **Publish pressed twice, or at the scheduled moment**: the release is published once, with one email per subscriber and one webhook event.
- **Daylight-saving change**: a schedule keeps the local time chosen. A local time that does not exist is refused; an ambiguous one uses the first occurrence.
- **Owner leaves the workspace or becomes a Guest**: they lose access. A workspace admin can assign a new owner, and an existing schedule still runs.
- **Sole admin with approval required**: they cannot approve their own major or minor release. They can add an approver or turn the setting off, and that change is recorded.
- **Changelog off when a release is published**: the release becomes `published`, but no public surface shows it and no email is sent. It appears if the changelog is turned on later, without an email.
- **Releases turned off by an instance admin**: all changelog surfaces return "not found" and schedules are paused. Schedules that lapse meanwhile need to be confirmed again by an owner or editor.
- **Archived while email is being sent**: unsent emails are cancelled.
- **Expired or invalid identity in the widget**: the widget falls back to public entries and continues to work.
- **Unknown audience in an identity**: it is ignored.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases

- **FR-001**: A release MUST have a name, a version (free text, up to 40 characters), a target date, a status (`draft`, `in_review`, `approved`, `scheduled`, `published`, `archived`), an owner, editors, a publish time and a list of work items.
- **FR-002**: Versions matching `MAJOR.MINOR.PATCH`, with an optional `v` prefix, MUST be parsed for the version badge and for sorting. Other versions MUST be accepted and sorted after parsed ones.
- **FR-003**: Workspace Members and Admins MUST be able to view releases in the app and create them. The creator becomes the owner. Guests MUST have no access.
- **FR-004**: The owner MUST be able to invite workspace Members and Admins as editors, remove them and transfer ownership. A workspace admin MUST be able to reassign ownership when the owner can no longer act.
- **FR-005**: The owner, editors and workspace admins MUST be able to edit a release's name, version, items, sections, notes and audiences, subject to the review rules in FR-024 to FR-029.
- **FR-006**: Users MUST be able to add items with a search that covers only work items they can already see.
- **FR-007**: Users MUST be able to add up to 500 items at once by pasting work-item identifiers or links. Entries MUST be resolved only within the release's workspace.
- **FR-008**: Each project MUST have a setting, controlled by its project admins, that says whether it is **open to releases**. It MUST default to on for projects any workspace Member can join, and off for secret projects.
- **FR-009**: A pasted item MUST be added only if its project is open to releases or the person adding it can already see the item. Every other entry MUST be reported with the same "not found or not available" result as an unknown identifier.
- **FR-010**: An item MUST be able to belong to several releases. Items MUST be addable and removable only before the release is published.
- **FR-011**: The releases list MUST offer filters by status, project, owner and target date, and sort by parsed version and then target date.
- **FR-012**: The name and version MUST be editable at any time, subject to FR-028. After publishing, public surfaces MUST update in place, earlier public addresses MUST lead to the current one, feed readers MUST NOT see a new entry, and no email MUST be sent.
- **FR-013**: The owner and workspace admins MUST be able to archive a release. An archived release, its images and its previous addresses MUST stop being publicly available.
- **FR-014**: The API-key interface MUST allow automation to create releases and add items under the same rules, including FR-009, as the key's user has in the app.

#### Release notes

- **FR-015**: Work items MUST have a **Release note** field (rich text, up to 2,000 visible characters), shown under the description in the detail and peek views and editable by anyone who can edit the work item.
- **FR-016**: Release notes MUST NOT appear on any anonymous or public surface other than through a published release. This includes existing public project boards.
- **FR-017**: Each row in the release editor MUST show the item's identifier, title, state, assignees, labels and Release note. For an item in a project that is not open to releases, people who cannot otherwise see the item MUST be shown only its identifier, title and Release note. The person adding such an item MUST be told this before confirming.
- **FR-018**: An empty Release note MUST be shown as a draft made from the title and the first paragraph of the description, marked *Draft from work item*. Where FR-017 limits what a person sees, or the item's project is not open to releases, the draft MUST use the title only.
- **FR-019**: Submitting, scheduling or publishing a release that still contains automatic drafts MUST require the user to confirm a list of the affected items.
- **FR-020**: The owner, editors and workspace admins MUST be able to edit the Release note of any item in the release from the release editor, whether or not they belong to its project. This MUST grant no other access to the item. The change MUST be saved on the work item and recorded in its activity under the editor's name.
- **FR-021**: From the first time a release is submitted, scheduled or published, it MUST hold its own copy of its notes. Changes made afterwards outside that release's editor, including from the work item or another release, MUST NOT alter it. They MUST be offered to its editors to accept.
- **FR-022**: Notes MUST be grouped into sections by label name using the workspace section map (default: `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*, everything else → *Other*). Editors MUST be able to move items between sections, reorder sections and add a free-text introduction.
- **FR-023**: Public notes MUST be made safe to display on every surface, including inside a customer's own app: no scripts, no active content, and no styling that affects the surrounding page. Public output MUST contain only the release's name, version, dates, sections, introductions, notes, images and reaction counts. It MUST NOT contain work-item identifiers, member mentions, links into the private workspace or audience names.

#### Review and publishing

- **FR-024**: Workspaces MUST have a setting **Require approval before publishing**, on by default. Approvers are workspace admins and the Members listed as approvers.
- **FR-025**: Owners and editors MUST be able to submit a release for review. Approvers MUST be able to approve it or send it back to `draft` with a comment. Nobody may approve a release that they own, have owned at any time, or submitted.
- **FR-026**: While a release is `approved` or `scheduled`, wording changes, image changes, reordering, removing items and narrowing audiences MUST keep the approval and schedule.
- **FR-027**: Where approval is required, adding an item to an `approved` or `scheduled` release, or making content visible to more readers, MUST return it to `in_review` and cancel its schedule. The user MUST be warned before the change is applied. Patch releases that skip review are exempt.
- **FR-028**: Releases whose version currently parses with a non-zero PATCH number MUST be publishable and schedulable directly from `draft` by the owner or an editor. The need for approval MUST be evaluated against the current version both when scheduling and when publishing. If a version change means a scheduled release now needs an approval it does not have, the release MUST be unscheduled and returned to `draft`.
- **FR-029**: On a published release, wording corrections and narrowing audiences MUST take effect immediately. Where approval is required, broadening an audience, or changing a never-approved patch release to a version that would have needed approval, MUST take effect only after confirmation by a person eligible to approve it.
- **FR-030**: Owners and editors MUST be able to publish now, or schedule a date, time and time zone. Unscheduling MUST return the release to `approved`, or to `draft` if it was never approved.
- **FR-031**: Scheduled releases MUST become public no earlier than their publish time and no later than 60 seconds after it on the page, feed and widget. Slow image copying MUST NOT delay this.
- **FR-032**: Before its publish time, nothing about a release MUST be available outside the workspace through any surface, including the feed, images, webhooks, email, error messages, page metadata and stored copies of responses. Only the preview access in FR-046 to FR-048 is exempt.
- **FR-033**: Publishing MUST create a fixed published version of the notes, from which all public surfaces read. Later work-item changes MUST NOT alter it; only explicit edits to the release may.
- **FR-034**: Publishing MUST happen once per release however it is triggered, with one email per subscriber and one `release.published` webhook event. The event MUST contain public content only, plus a flag showing whether targeted content exists.
- **FR-035**: Each release MUST have an activity feed with actor and time for: creation, items added and removed (with identifiers), note edits, submission, approval, send-back, scheduling, unscheduling, publishing, review skipped as a patch release, name, version, owner, editor and audience changes, and archiving. People without access to an item MUST NOT learn more about it from the feed than FR-017 allows.

#### Images

- **FR-036**: Notes MUST support uploaded images, pasted images and pasted image links. Links that redirect up to 5 times or that report a generic content type MUST work.
- **FR-037**: Public surfaces MUST NOT load images from any address other than Plane's. Linked images MUST be copied, starting as soon as practical after they are added so that problems are visible before publishing.
- **FR-038**: Copying MUST be refused for any address on a private, internal or otherwise non-public network, unless it is covered by FR-040. The check MUST apply to the address actually contacted, at every redirect.
- **FR-039**: A copied image MUST be accepted only if its actual content is PNG, JPEG, GIF or WebP, whatever type the source reports, and MUST be served as that detected type. Limits are 10 MB per image (configurable per instance) and 30 seconds per image.
- **FR-040**: On self-managed instances, the instance admin MUST be able to permit a list of internal hostnames or address ranges, and workspace admins MUST be able to enable entries from that list for their workspace. This MUST NOT be available on Cloud. Addresses of the server itself, link-local addresses and cloud metadata services MUST never be permitted.
- **FR-041**: If a copy fails, the image MUST be left out of the public notes and never linked to its original address. The publish log MUST show the link and a reason, and for public hosts the response status. It MUST NOT show returned content or distinguish between refused internal addresses. The log MUST be visible only to people who can edit the release, who MUST be able to retry or upload a replacement.
- **FR-042**: An image already stored in Plane MUST be published only if it belongs to the release or to a work item in it. References to any other stored file MUST be treated as failed copies.
- **FR-043**: A published image MUST be available only under the same conditions as the entry containing it. Images from unpublished or archived releases MUST NOT be publicly available, and images in targeted entries MUST be reachable only through time-limited links issued to readers entitled to the entry.

#### Public changelog, feed and preview

- **FR-044**: Workspace admins MUST be able to turn the changelog on and off and set its title, logo, accent color and an optional web link back to their product. It MUST be served at `/{workspace_slug}/changelog` on the Space host, with one readable address per release that is unique within the workspace.
- **FR-045**: The page MUST list published releases newest first with sections, images and reaction counts. A feed at `/{workspace_slug}/changelog/feed.xml` MUST contain the full notes of the latest 50 published releases. Both MUST leave out all targeted content without hinting at it, and neither MUST ever contain unpublished releases.
- **FR-046**: Signed-in workspace Members and Admins MUST see unpublished releases in place on the changelog and release pages, exactly as readers would, with a "Preview" ribbon. Archived releases are excluded.
- **FR-047**: To preview in the widget, a Member or Admin MUST be able to create a **preview pass** for a release they can open. A pass covers that release only, expires within 24 hours, can be revoked, and stops working when its creator loses access.
- **FR-048**: The widget MUST NOT use a visitor's Plane sign-in to decide what to show, so that no third-party website can obtain unpublished content through a signed-in member's browser.
- **FR-049**: Responses containing preview, targeted or reader-specific content MUST never be stored for reuse by, or delivered to, anyone not entitled to them. Only responses containing solely published, untargeted content may be shared between readers.
- **FR-050**: Publishing, editing, archiving, and turning the changelog off MUST be reflected on the page, feed and widget within 60 seconds for any new visit, despite any stored copies.

#### Email updates

- **FR-051**: Readers MUST be able to subscribe by email with double opt-in, using a confirmation link valid for 48 hours. The response MUST NOT reveal whether an address is already subscribed.
- **FR-052**: On first publication, each confirmed subscriber MUST receive one email with the untargeted notes. No email MUST be sent if no untargeted content exists.
- **FR-053**: Every email MUST contain an unguessable, one-click unsubscribe link that needs no sign-in. Automated link scanning MUST NOT confirm or cancel a subscription.
- **FR-054**: Subscriber addresses MUST be visible only to workspace admins. Unconfirmed addresses MUST be deleted within 7 days.

#### Widget, identity and audiences

- **FR-055**: Turning the changelog on MUST generate a **widget key** (`pcw_` + 32 hexadecimal characters) used in the embed snippet. It identifies the changelog only, MUST be treated as public, and MUST grant access to nothing beyond published, untargeted content. Requests whose key and workspace do not match MUST be refused.
- **FR-056**: Turning the changelog on MUST also generate a separate **identity signing secret**, for use only on the customer's servers. It MUST be shown only to workspace admins, with a warning never to place it in a page or app, and MUST never appear in the snippet, the widget or any public response.
- **FR-057**: Workspace admins MUST be able to regenerate the widget key and the signing secret independently. The old value MUST stop working immediately, and the change MUST be recorded with actor and time.
- **FR-058**: The widget MUST show a "What's new" badge, an unread count and a panel of the latest 20 entries the reader may see. It MUST NOT delay or break the page that hosts it.
- **FR-059**: The customer's app MUST be able to identify a reader with a token signed with the identity signing secret, containing the user id, email, name, audiences and expiry. Tokens MUST be rejected if they are expired, valid for more than 24 hours, signed for another workspace or not signed as documented. Rejection MUST fall back to anonymous access.
- **FR-060**: Workspace admins MUST be able to define audiences with a key and display name. Keys MUST NOT change after creation, and an audience in use MUST NOT be deletable.
- **FR-061**: Owners and editors MUST be able to target a release, section or item to one or more audiences. Where several levels are targeted, a reader MUST match at least one audience at every targeted level. If targeting cannot be evaluated, the content MUST be hidden.
- **FR-062**: Targeted content MUST be shown only in the widget and only to identified readers in the matching audiences. The page, feed, email and webhook MUST never contain it.
- **FR-063**: Identified readers MUST have an unread count that follows them across devices. Anonymous readers' unread count is kept on their device.

#### Reactions and feedback

- **FR-064**: Readers MUST be able to react with one emoji from a fixed set per entry, and to change or remove it. Readers MUST be able to react only to entries they can see.
- **FR-065**: Identified readers MUST be able to send plain-text feedback of up to 2,000 characters on an entry they can see. It MUST create an Intake item in the configured feedback project with the name and email from the verified identity and a link to the release. Without a configured project that accepts Intake, the feedback option MUST be hidden.
- **FR-066**: Feedback MUST be treated as untrusted text, and requester names and emails MUST NOT appear on any public board.
- **FR-067**: Public actions (subscribing, reacting, sending feedback) and public reads MUST be rate limited so that they cannot be used to flood a workspace, its Intake or third-party inboxes.

#### Settings, rollout and measurement

- **FR-068**: Only workspace admins MUST be able to view or change changelog settings: enablement, branding, section map, approvers, approval requirement, feedback project, audiences, widget key, signing secret and internal image hosts. Changes to approvers and the approval requirement MUST be recorded with actor and time.
- **FR-069**: Releases MUST be controlled by a rollout switch: per workspace during the Cloud beta, and on by default for self-managed instances, where the instance admin can turn it off.
- **FR-070**: The product MUST measure the adoption, quality, reach and performance metrics in PRD §11 without recording note contents, signing secrets, identity tokens or reader emails.
- **FR-071**: All new app text MUST be available in every language the app supports. Changelog content is in one language per changelog.

### Key Entities

- **Release**: a versioned announcement in a workspace, with status, owner, dates, approval record, optional audiences and, once published, a fixed published version.
- **Release editor**: a workspace member invited to work on a release.
- **Release item**: the link between a release and a work item, with its section, order, optional audiences, the person who added it and the release's held copy of the note.
- **Release section**: a named, ordered group with an optional introduction and audiences.
- **Release note**: the short customer-facing text stored on a work item and reused across releases.
- **Published version**: the fixed content read by public surfaces: entries, images and internal targeting information.
- **Release activity and publish log**: the history of actions on a release, and the outcome of each image copy.
- **Changelog settings**: a workspace's branding, approval rules, section map, widget key, signing secret, feedback project and enabled image hosts.
- **Audience**: a workspace-defined group of the customer's own users, identified by a fixed key.
- **Subscriber**: an email address with its confirmation and unsubscribe state.
- **Reader state**: for an identified reader, the customer's user id and what they have already read.
- **Reaction**: one reader's emoji on one entry.
- **Preview pass**: a short-lived, revocable permission to see one unpublished release in the widget.
- **Project release setting**: whether a project's items may be added to releases by people outside the project.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A release manager can assemble a release of about 50 items from five projects, including projects they are not a member of, in under 5 minutes.
- **SC-002**: Every added item shows a usable note or draft immediately, with no retyping of titles.
- **SC-003**: 100% of scheduled releases are public within 60 seconds after their scheduled time, and none is visible at any earlier moment on any surface.
- **SC-004**: In testing across all public surfaces, no targeted entry, or hint of one, reaches a reader outside its audiences, including readers who hold everything visible in the customer's page source.
- **SC-005**: Every published major or minor release in a workspace requiring approval has a recorded approval by someone other than its owner or submitter.
- **SC-006**: An on-call engineer can create and publish a two-item patch release in under 3 minutes with no other person involved.
- **SC-007**: 95% of changelog page visits begin to show content in under 200 ms, and 95% of widget entry requests are answered in under 150 ms, measured at the network edge.
- **SC-008**: At least 95% of anonymous widget entry requests are served without regenerating the content.
- **SC-009**: Reading any public surface causes a reader's browser to load no note image from a third-party or internal host.
- **SC-010**: No attempt to use image links to reach a non-permitted internal address, or to learn what is there, succeeds.
- **SC-011**: No workspace Member can use releases to read a work item in a secret project that has not been opened to releases or deliberately shared by someone with access.
- **SC-012**: All four design partners can run their public changelog and in-app announcements at GA without another tool.

## Assumptions

### Departures from the PRD

The PRD is marked as approved, but some of its requirements conflict with its own goals or would expose customer data. Nobody was available to decide, so the following decisions were made. The PM and engineering lead should confirm them before the design-partner review on 2027-01-12.

| # | PRD says | This specification says | Reason |
|---|----------|-------------------------|--------|
| D1 | FR-21: the feed lists scheduled releases with a future date | The feed lists published releases only (FR-045) | Listing them publishes embargoed notes early and breaks Goal 4. Feed readers still get releases within a minute of going live. |
| D2 | FR-26: identities are signed with the widget key | A separate, server-only signing secret (FR-056) | The widget key is in the customer's page source, so any visitor could forge an identity and read targeted notes (Goal 5). Setup needs a second value to copy. |
| D3 | §7.2: all reads are stored for 5 minutes by address and marked public | Only published, untargeted responses may be shared (FR-049), and changes show within 60 seconds (FR-050) | The same address returns different content to members and identified readers, so previews and targeted notes would leak. A 5-minute copy would also miss the on-the-minute goal. |
| D4 | FR-22: the widget shows previews based on the Plane sign-in | Previews in the widget use a preview pass (FR-047, FR-048) | The widget runs on other companies' sites. Relying on the sign-in would let any such site read a member's drafts. Browsers also generally withhold that sign-in there. The hosted page works as the PRD describes. |
| D5 | FR-3, FR-9: any Member can paste any identifier and see the item | Works for projects open to releases; secret projects need an opt-in or a person with access (FR-008, FR-009, FR-017) | Otherwise any Member could read every secret project by pasting guessed identifiers. Brightwater's flow works unchanged for non-secret projects and needs one setting for each secret one. |
| D6 | §10: workspace admins list internal image hosts | The instance admin permits hosts, workspace admins enable them, and Cloud has none (FR-040) | On Cloud, a customer could otherwise direct Plane's servers at Plane's own internal network. Ostara and Tidewell are self-managed and keep the capability. |
| D7 | §7.3: images are stored with the type the source reports | The actual content decides, and only common image formats are accepted (FR-039) | Otherwise web pages or scripts could be served from Plane's address. Hosts that report a generic type still work. SVG is not supported. |
| D8 | §7.3: a failed image keeps its original link, and the log shows the first 200 bytes of the response | The image is left out, and the log shows a reason only (FR-041) | The original link contradicts the PRD's own no-hotlinking rule and exposes internal hostnames. Response excerpts would let an editor read internal systems. |
| D9 | FR-16: approval stays in place through later edits | True for polishing. Adding items or widening the audience returns the release to review (FR-026, FR-027) | The partners asked not to re-approve wording changes. New content that no approver has seen would break Goal 3. |
| D10 | FR-15, FR-6: patch releases skip review, and versions can change at any time | The exemption follows the current version (FR-028, FR-029) | Otherwise a release could be published as `3.8.1` and renamed `4.0.0` to avoid review. |
| D11 | FR-14: approvers cannot approve releases they own | Previous owners and the submitter are excluded too (FR-025) | Transferring ownership would otherwise allow self-approval. |
| D12 | FR-10: notes live only on the work item until publishing | A submitted release holds its own copy (FR-021) | Otherwise anyone who can edit the work item, or who adds it to their own release, could silently change approved or scheduled text. |

### PRD open questions

- **Section map**: workspace-wide, not per release type.
- **Reaction counts**: shown publicly on the changelog page, as PRD FR-20 states.
- **Archiving and email**: emails already sent are unaffected. Their links to an archived release return "not found".
- **Widget theme**: follows the reader's light or dark preference, and the customer can fix one theme.
- **Feed length**: 50 releases, about ten weeks for Corvid at its current rate.

### Other assumptions

- Release titles, notes and activity are visible to all workspace Members and Admins, as the PRD states. Unpublished releases are therefore confidential to the workspace, not to a smaller group.
- "Can edit the work item" and "can see the work item" follow existing project rules, including restricted project guests.
- A release's public address is based on its name and version, because the version alone is not unique across products.
- Images behind a sign-in, for example on a private Confluence, cannot be copied from a link because Plane holds no credentials for them. The editor is told and can upload or paste the image instead.
- Submitting, approving, scheduling and publishing through the API-key interface are out of scope. The PRD describes that interface only for creating releases and adding items.
- Anonymous reactions are limited per browser, so counts are indicative and not exact.
- There is no separate "unpublish" action; archiving serves that purpose. Restoring an archived release is out of scope.
- Audience membership comes from the customer's own system. Plane does not verify it beyond the token's signature.
- Existing work items need no backfill. An empty Release note shows an automatic draft.

### Out of scope

Custom domains, translated notes, AI-written notes, syncing GitHub or GitLab releases, deployment tracking and per-project changelogs.

### Dependencies

- Existing Plane capabilities: project roles and visibility, public Space pages, file storage, Intake, webhooks, email delivery, scheduled jobs and the existing protections for outbound requests to customer-supplied addresses.
- Those outbound protections include a trusted-host option that skips address checks entirely. FR-038 and FR-040 are stricter, so planning must not reuse that option unchanged.
- This codebase has no per-workspace rollout switch or instance feature page today, so FR-069 includes creating what it needs.
- The project constitution is still an unfilled template, so it adds no constraints to this specification.
- Milestones: Cloud beta 2027-03-08, GA 2027-04-19, self-managed 1.15.
