# Feature Specification: Releases & Public Changelog

**Feature Branch**: `001-releases-public-changelog`

**Created**: 2026-12-26

**Status**: Draft

**Input**: PRD "Releases & Public Changelog", doc rev 6 (2026-12-03), Jira epic PRJ-2214. References such as "PRD FR-10" or "PRD §7.3" point to that document. Where this specification differs from the PRD, the difference and its reason are listed under [Changes from the PRD](#changes-from-the-prd).

## User Scenarios & Testing *(mandatory)*

**Terms used throughout**

- **Release team**: the release's owner, its editors, workspace admins and, once the release has been submitted for review, its approvers.
- **Entry**: one item's note as it appears in a release.
- **Targeted**: limited to one or more audiences. Everything else is **public**.
- **Patch release**: defined in FR-029.
- **Published content**: the fixed copy of a release that readers see (FR-041).

### User Story 1 - Assemble a release from many projects (Priority: P1)

Sam, a release manager, creates `Web 3.8.0`, adds work items with the search picker, pastes 46 identifiers from a spreadsheet, and invites Priya as an editor. Sam belongs to only two of the five contributing projects.

**Why this priority**: Everything else depends on a release existing with items in it. It already replaces the spreadsheet and the misuse of modules as releases.

**Independent Test**: Create a release, add items by search and by paste from several projects, and check the rows, the list of unresolved identifiers and what each kind of member can see.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** they create a release with a name, version and target date, **Then** it is a `draft` and they are its owner.
2. **Given** 46 pasted identifiers from five projects whose items Sam may add, **When** Sam confirms, **Then** 46 rows appear, each with a draft note.
3. **Given** a paste containing an identifier that does not exist and one from a secret project Sam cannot access and that is not open to releases, **When** it is resolved, **Then** both are listed with the same "not found or not available to you" message and nothing about the second item is revealed.
4. **Given** a secret project whose project admin has opened it to releases, **When** Sam, who is not a member, pastes its identifiers, **Then** the items are added.
5. **Given** a release containing an item from a secret project, **When** a workspace Member outside the release team and outside that project opens the release, **Then** they see only that some items are hidden, not the item's identifier, title or note.
6. **Given** a workspace Guest, **When** they try to open Releases by any route, **Then** access is denied.

---

### User Story 2 - Write and polish release notes (Priority: P1)

Engineers fill in the Release note on their work items. Priya sees every item's note or a draft made from the work item, rewrites what needs work, arranges sections and adds screenshots.

**Why this priority**: Notes are the content readers get. Without them a release is only a list.

**Independent Test**: Add items with and without notes, edit from both the work item and the release editor, move items between sections, add images, and check the results in both places.

**Acceptance Scenarios**:

1. **Given** an item with an empty Release note, **When** it is added, **Then** its row shows a draft from the title and first description paragraph, marked *Draft from work item*.
2. **Given** Priya is an editor but not a member of an item's project, **When** she edits its Release note in the release editor, **Then** the work item's Release note changes, the change is in the work item's activity under her name, and she gains no other access to that work item or project.
3. **Given** items labelled `feature`, `improvement`, `bug` and `chore`, **When** added under the default section map, **Then** they appear in *New*, *Improved*, *Fixed* and *Other*.
4. **Given** an image link that cannot be copied, **When** Priya pastes it, **Then** she is told promptly which image failed and why, well before the release is published.
5. **Given** entries still marked *Draft from work item*, **When** someone tries to submit, schedule or publish, **Then** they must first accept those drafts, one by one or all at once, or rewrite them.

---

### User Story 3 - Review, schedule and publish under embargo (Priority: P1)

Priya submits the release, Lena approves what she sees rendered, and Priya schedules it for 2027-03-22 09:00 Europe/Oslo. It goes live at 09:00 and not before.

**Why this priority**: Embargo and approval are the reason Tidewell would adopt this, and a leak or an unapproved publication cannot be undone.

**Independent Test**: Take a release through every status with different people, and probe every public surface before and after its publish time.

**Acceptance Scenarios**:

1. **Given** approval is required, **When** an editor submits a non-patch release and an eligible approver approves, **Then** it becomes `approved` and can be published or scheduled.
2. **Given** an approver who owns, edits, submitted or has changed the content of the release, **When** they try to approve it, **Then** they are refused.
3. **Given** a release scheduled for 09:00, **When** anyone outside the workspace checks the changelog page, its future address, the feed, the widget, image addresses or email at 08:59, **Then** nothing shows that the release exists.
4. **Given** the same release, **When** 09:00 passes, **Then** it is on the page, feed and widget within 60 seconds and subscriber emails begin to go out.
5. **Given** an approved release, **When** an editor rewords a note, **Then** the approval stays, the change is in the activity feed and approvers can see what changed since approval.
6. **Given** an approved release, **When** an editor adds an item or makes targeted content visible to more people, **Then** it returns to `draft` and needs approval again.
7. **Given** an approved release, **When** an engineer changes an included work item's Release note from the work item, **Then** the release content does not change until an editor accepts the new text.

---

### User Story 4 - Read the public changelog (Priority: P1)

Anyone can open the workspace's changelog, read published releases and follow the feed.

**Why this priority**: This is the customer-facing result. Stories 1–4 together are the smallest product that replaces an external changelog page.

**Independent Test**: Publish releases with public and targeted content, then read the page, release pages and feed as an anonymous visitor.

**Acceptance Scenarios**:

1. **Given** the changelog is on, **When** an anonymous reader opens it, **Then** published releases appear newest first with branding, sections, images and reaction counts.
2. **Given** a release with a targeted section, **When** it is read on the page, feed or email, **Then** neither the section, its heading, nor any hint of it is present.
3. **Given** a release with no public content, **When** a reader opens its address, **Then** they get "not found", and it is absent from the list, feed and email.
4. **Given** a published release, **When** its version is corrected, **Then** the page and feed update, the previous address redirects to the new one, and no email is sent.
5. **Given** a published release, **When** it is archived, **Then** within 60 seconds it is gone from all surfaces and its address returns 404.

---

### User Story 5 - Publish a hotfix at 2am (Priority: P2)

Dev, on call, creates `Web 3.8.1`, adds two items, writes two lines and publishes without waiting for an approver.

**Why this priority**: Brightwater needs it, but it is a shortcut through Stories 1–4.

**Independent Test**: Publish a genuine patch release directly from draft, then try to use the same path for releases that do not qualify.

**Acceptance Scenarios**:

1. **Given** `Web 3.8.0` is published and the patch fast path is on, **When** Dev publishes draft `Web 3.8.1`, **Then** it goes live without approval, the activity feed records "published without review", and approvers are notified.
2. **Given** no published `Web 9.0.x` release, **When** someone tries to publish `Web 9.0.1` directly, **Then** they are told it needs approval and why.
3. **Given** a workspace whose admins turned the fast path off, **When** anyone tries to publish a patch release from draft, **Then** normal review applies.
4. **Given** a release `in_review`, **When** its version is changed so that it would count as a patch release, **Then** the pending review is still required.

---

### User Story 6 - Preview on the real page (Priority: P2)

Before submitting, Priya opens the public changelog while signed in to Plane and sees unpublished releases in place with a "Preview" ribbon. She can also preview one in the widget on a staging app.

**Why this priority**: It builds confidence before publishing, but releases can be reviewed in the editor without it.

**Independent Test**: Compare what a release team member, another Member, a Guest, a member of another workspace and an anonymous visitor see at the same addresses, in every visiting order.

**Acceptance Scenarios**:

1. **Given** Priya is signed in, **When** she opens the changelog, **Then** releases she can open in Plane appear with a "Preview" ribbon, laid out as readers will see them.
2. **Given** Priya has just loaded a preview, **When** an anonymous reader loads the same address, **Then** they see only published content, and the reverse order also gives each the right view.
3. **Given** Priya creates a widget preview code for one release, **When** she enters it in the widget on a staging app, **Then** that release alone is previewed there until the code expires or is revoked.
4. **Given** a signed-in Plane member visits a third-party site that embeds the widget, **When** no preview code is used, **Then** neither the widget nor that site can obtain any unpublished content.

---

### User Story 7 - "What's new" widget with targeted entries (Priority: P2)

Corvid embeds the widget. Its backend vouches for each logged-in user, so Enterprise users see Enterprise-only entries.

**Why this priority**: It completes the replacement of Headway/Beamer, and depends on publishing.

**Independent Test**: Embed the widget in a sample app and compare results for anonymous readers, readers with different audiences, and altered or expired identity tokens.

**Acceptance Scenarios**:

1. **Given** the snippet is on a page, **When** an anonymous visitor opens it, **Then** they see a badge, an unread count and up to 20 of the latest public entries.
2. **Given** a reader whose valid token lists `enterprise`, **When** they open the widget, **Then** entries targeted to `enterprise` are included; readers without that audience never receive them.
3. **Given** someone who knows only what is in the page source, including the widget key, **When** they create their own identity token, **Then** it is rejected and they see public entries only.
4. **Given** an admin regenerates the widget key, **When** the old key is used, **Then** it is refused immediately, including for content that was recently served with it.
5. **Given** two readers with different audiences request entries one after the other, **When** each response arrives, **Then** neither ever contains the other's targeted entries.

---

### User Story 8 - Subscribe to email updates (Priority: P3)

A reader subscribes on the changelog page, confirms, and gets one email per release.

**Why this priority**: Valuable reach, but the page, feed and widget already deliver the news.

**Independent Test**: Subscribe, confirm, publish, correct the release, unsubscribe and publish again.

**Acceptance Scenarios**:

1. **Given** a submitted address, **When** the confirmation link is used within 48 hours, **Then** the subscription is active; after 48 hours the link does nothing and offers a new request.
2. **Given** a confirmed subscriber, **When** a release is published and later corrected, **Then** they receive exactly one email, with public content only.
3. **Given** any update email, **When** the reader uses its one-click unsubscribe, **Then** no further emails are sent.
4. **Given** an address already subscribed, **When** it is submitted again, **Then** the page's response is the same as for a new address.

---

### User Story 9 - React and send feedback (Priority: P3)

Readers react to entries. Identified readers send feedback that lands in the team's Intake.

**Why this priority**: It closes the loop with customers but is not needed to publish.

**Independent Test**: React and send feedback as anonymous and identified readers, and check counts and Intake items.

**Acceptance Scenarios**:

1. **Given** a reader has reacted to an entry, **When** they choose another emoji, **Then** it replaces the first.
2. **Given** an identified reader, **When** they send feedback, **Then** an Intake item titled `Feedback on <release> — <entry>` appears in the feedback project with their verified name and email and a link to the release.
3. **Given** an anonymous reader, **When** they view an entry, **Then** they can react but not send feedback.

---

### User Story 10 - Configure the changelog (Priority: P2)

Workspace admins turn the changelog on and manage branding, sections, approvals, audiences, the widget, feedback and image settings.

**Why this priority**: Defaults let the core flow work once the changelog is on; the rest is adjusted later.

**Independent Test**: Change each setting as an admin and see its effect; attempt the same as a Member.

**Acceptance Scenarios**:

1. **Given** a workspace admin, **When** they turn the changelog on, **Then** its public address works and a widget key exists.
2. **Given** a Member, including a listed approver, **When** they try to view or change these settings, **Then** they are refused.
3. **Given** a self-managed instance whose instance admin permitted `wiki.ostara.internal`, **When** a workspace admin adds it as an internal image host, **Then** images from it are copied; a host the instance admin did not permit is refused.
4. **Given** a Cloud workspace, **When** an admin opens image settings, **Then** internal image hosts are not available.

### Edge Cases

**Assembling**

- More than 500 pasted lines: nothing is added and the limit is stated. Duplicates and items already in the release are counted once and reported.
- A link to another workspace or another site is treated as unresolved.
- An item becomes inaccessible to the person who added it: it stays in the release; release team access is unchanged.
- A work item or project is deleted or archived: the entry is flagged in unpublished releases and must be removed or kept deliberately; published content is unaffected.
- One item is in several releases: its note is shared, but approved, scheduled and published releases keep their own text (FR-021).

**Review and publishing**

- Content changes while an approver is reading: the approval is refused and the approver is shown the new content.
- No one is eligible to approve: the release team is told, and a workspace admin can add an approver.
- Unschedule or edit at the moment of publishing: exactly one wins; the release is never half-published.
- The publisher is delayed or restarted: due releases publish as soon as it recovers, once, and never early.
- A scheduled time falls in a daylight-saving gap or repeats: the gap is rejected; for a repeated time the earlier one is used and shown with its offset.
- A scheduled time in the past is rejected.
- The owner leaves the workspace: scheduled releases still publish and an admin can assign a new owner.
- The changelog or Releases is turned off with releases scheduled: they are held, the owner is notified, and they need rescheduling. Turning it back on never publishes overdue releases by itself.

**Reading**

- Two releases have the same version, such as `Web 3.8.0` and `Mobile 3.8.0`: each gets its own address.
- A version has no characters usable in an address, or matches a reserved word such as the feed's: a safe unique address is generated.
- An identity token has expired, lasts too long, or was made for another workspace: the reader is treated as anonymous.
- A token lists unknown audiences: they are ignored.
- The Plane service is slow or down: the widget fails quietly and the host page is unaffected.

**Images**

- A login page is returned instead of an image: the copy fails with "not an image".
- The source redirects to a private address, or changes address between check and download: the copy is refused.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases

- **FR-001**: Workspace Members and Admins MUST be able to create a release with a name, version (free text, up to 40 characters) and optional target date. The creator becomes its owner. Guests MUST have no access to Releases.
- **FR-002**: A release MUST have one status: `draft`, `in_review`, `approved`, `scheduled`, `published` or `archived`. Only the transitions in this specification are allowed.
- **FR-003**: Versions matching `MAJOR.MINOR.PATCH`, with an optional `v`, MUST be recognised for the version badge and sorting. Other versions are accepted and sort after recognised ones.
- **FR-004**: The owner MUST be able to invite and remove editors and transfer ownership, only to active workspace Members or Admins. Workspace admins MUST be able to assign a new owner. A person who is demoted to Guest or leaves the workspace loses all release rights at once.
- **FR-005**: The owner, editors and workspace admins MUST be able to edit a release's name, version, items, sections, notes and audiences. Every action MUST be checked against the person's current workspace role and release role, whichever surface it comes from.
- **FR-006**: The Releases list MUST filter by status, project, owner and target date, and sort by recognised version (newest first) then target date. Project filters and item counts MUST NOT reveal projects or items the viewer cannot access.
- **FR-007**: The owner and workspace admins MUST be able to archive a release in any status. Restoring an archived release returns it to `draft`, subject to the usual review.

#### Adding items

- **FR-008**: The search picker MUST search only work items in projects the person belongs to, applying existing work-item visibility rules.
- **FR-009**: Release owners, editors and workspace admins MUST be able to paste up to 500 work-item identifiers or links at once, resolved only within the release's workspace.
- **FR-010**: A pasted item MUST resolve only if at least one is true: (a) the person can already view it through project membership; (b) its project is public within the workspace, so any Member could join it; (c) its project is secret and a project admin has turned on **Allow in releases** for it.
- **FR-011**: **Allow in releases** MUST be a project setting controlled by project admins, off by default for secret projects, with a plain explanation of what release teams will see.
- **FR-012**: Items that do not resolve MUST be returned for correction with one identical message, whether they do not exist or are not available. The rest of the paste MUST still be usable.
- **FR-013**: Each row MUST show the release team the item's identifier, title, state, assignees, labels and Release note or draft. Being on a release team MUST NOT give access to comments, attachments, the full description, other fields or the project itself.
- **FR-014**: When someone adds an item from a secret project, they MUST be told that the release team will see the fields in FR-013.
- **FR-015**: Members outside the release team MUST see an item, its note and related activity only if they can access its project or the content is already published publicly. Otherwise they see only a count of hidden items.
- **FR-016**: An item MUST be able to belong to several releases, once in each. Items can be added or removed until the release is published, subject to FR-032.

#### Release notes

- **FR-017**: Work items MUST have a **Release note** (rich text, up to 2,000 visible characters), shown under the description in detail and peek views, and editable by anyone who can edit the work item.
- **FR-018**: The Release note MUST NOT appear on published project boards or any other public surface except as published release content.
- **FR-019**: Owners, editors and workspace admins MUST be able to edit the Release note, and only that field, of any item in the release, regardless of project membership. The change MUST be saved to the work item and recorded in its activity with the actor and the release.
- **FR-020**: Items without a Release note MUST show a draft from the title and first description paragraph, marked *Draft from work item*. Drafts MUST be accepted or replaced by the release team before submitting, scheduling or publishing; accepting all at once is allowed after they are displayed. Accepting saves the text as the item's Release note.
- **FR-021**: While a release is `draft` or `in_review`, its entries follow the work items' Release notes. From approval, or from scheduling when no approval is needed, the release MUST keep its own text. Later changes made on the work item or through another release MUST be offered to the release team to accept or ignore, never applied automatically.
- **FR-022**: Items MUST be placed in sections using the workspace's label-to-section map (default `feature` → *New*, `improvement` → *Improved*, `bug` → *Fixed*, others → *Other*). When several labels match, the first match in the map's order applies. Editors can move items, reorder, add, rename and remove sections, and write an intro.
- **FR-023**: Notes, intros and all other text shown to readers MUST be made safe before display, so that no author, reader or copied content can run code or alter the page on the changelog, in feeds, in email or in a customer's app.

#### Review and approval

- **FR-024**: Workspaces MUST have a **Require approval before publishing** setting, on by default. Approvers are workspace admins plus Members listed by an admin.
- **FR-025**: Owners and editors submit a release for review; an approver approves it or sends it back to `draft` with a comment. Approvers can also withdraw approval from an `approved` or `scheduled` release, with a comment.
- **FR-026**: A person MUST NOT approve a release if they own it, are or were its editor since it was last in `draft`, submitted it, or changed its content in the current review round. Transferring ownership or leaving the editor list MUST NOT get around this.
- **FR-027**: Approvers MUST review the complete rendered content, including targeted parts with their audiences and images. An approval applies to exactly the content shown.
- **FR-028**: When approval is not required, owners and editors MUST be able to publish or schedule directly from `draft`.
- **FR-029**: A **patch release** is one whose recognised version has a non-zero PATCH number and whose workspace already has a published release with the same name and the same MAJOR.MINOR.
- **FR-030**: Workspaces MUST have a **Patch releases skip approval** setting, on by default and shown next to the approval setting. When on, owners and editors can publish or schedule a patch release from `draft`. This MUST be recorded as "without review" and approvers MUST be notified when it is scheduled or published.
- **FR-031**: Editors can keep changing wording, images, order and sections of an `approved` or `scheduled` release without losing approval. Approvers MUST be notified that content changed after approval and be able to compare it with what was approved.
- **FR-032**: Adding an item, making any content visible to more readers, or changing the version so that the release no longer qualifies for the path it took MUST return an `approved` or `scheduled` release that needs review to `draft`, with a warning first. Removing items or narrowing audiences does not.
- **FR-033**: Changing a version to a patch version MUST NOT remove a review that has already been requested or sent back.

#### Scheduling and publishing

- **FR-034**: Owners and editors MUST be able to publish now or schedule a date, time and time zone once the release is entitled to be published. Before confirming, they see the final rendered content, audiences and any image problems.
- **FR-035**: Unscheduling returns a release to `approved` if it was approved, otherwise to `draft`.
- **FR-036**: Before a release's publish time, public surfaces MUST NOT reveal that it exists. This covers the page, addresses, feed, widget, images, email, error messages and search-engine metadata. The only exceptions are the previews in FR-055 to FR-058.
- **FR-037**: A scheduled release MUST be visible on the page, feed and widget within 60 seconds after its publish time and never before it. Caching MUST NOT delay this or extend the visibility of removed content beyond FR-046.
- **FR-038**: At the publish time the system MUST check again that the release is entitled to publish under the current approval settings. If it is not, it is held and the owner and editors are notified.
- **FR-039**: Publishing MUST happen exactly once per release even if attempted concurrently or retried. Retrying MUST NOT duplicate emails, webhook events or activity.
- **FR-040**: Publishing requires the changelog to be turned on.
- **FR-041**: Publishing MUST create fixed published content with its audience targeting. All reader surfaces MUST use only this content. Later work-item changes MUST NOT alter it.
- **FR-042**: Publishing MUST update the page, feed and widget, email subscribers, send the `release.published` webhook event and record activity. The webhook event MUST be opt-in per webhook, and its payload MUST mark which content is targeted.
- **FR-043**: Name and version MUST be editable after publishing. The page and feed update, previous addresses redirect to the current one, and no email or webhook publication event is repeated.
- **FR-044**: Owners and editors MUST be able to correct wording, images and sections of a published release. Changes stay private until they choose **Update published notes**, are shown for confirmation first, and are recorded and notified to approvers as in FR-031.
- **FR-045**: After publishing, items MUST NOT be added and audiences MUST NOT be widened. Editors can hide an entry or narrow its audience.
- **FR-046**: Archiving, hiding, narrowing or turning the changelog off MUST take effect on the page, feed, widget, images and any unsent emails within 60 seconds. Archived release addresses return 404.

#### Images

- **FR-047**: Notes MUST support uploaded, pasted and linked images. Linked images MUST be copied into Plane; readers' browsers MUST never be sent to the original location.
- **FR-048**: Copying MUST start when the image is added, and finish or fail before the release can be scheduled or published. Publishing MUST NOT wait for third-party sites.
- **FR-049**: Copying MUST follow at most 5 redirects, accept at most 10 MB per image by default (configurable per instance) and stop after 30 seconds in total. A release can contain up to 100 images.
- **FR-050**: The system MUST decide whether a file is an image from its actual content, not from what the source declares. PNG, JPEG, GIF and WebP are accepted and served as the detected type. Everything else, including SVG and web pages, is rejected. The same rule applies to uploads.
- **FR-051**: Copying MUST refuse private, local and otherwise internal network addresses unless FR-053 permits them. The check MUST apply to the address actually contacted, at the first request and at every redirect.
- **FR-052**: The system MUST NOT send any user's or Plane's credentials to image sources.
- **FR-053**: On self-managed instances, workspace admins MUST be able to list internal image hosts (hostnames or address ranges), but only within hosts and ranges that the instance admin has permitted. None are permitted by default. Machine-local addresses, cloud metadata addresses and Plane's own internal services MUST never be reachable this way. Cloud MUST NOT offer this setting.
- **FR-054**: A failed image MUST be left out of published content, showing its alternative text if any. The release team sees the pasted address, the response status and a plain reason in the publish log, never any part of the response body or addresses discovered through redirects. Publishing with failed images requires explicit confirmation.

#### Preview

- **FR-055**: On the changelog and release pages, signed-in workspace Members and Admins MUST see the unpublished releases they can open in Plane, in place, with a "Preview" ribbon, laid out as readers will see them. FR-015 applies to what each member sees.
- **FR-056**: Previews MUST be decided for each request from the person's current session and role. They MUST never be stored where another reader could receive them, nor indexed by search engines.
- **FR-057**: The widget MUST NOT use a visitor's Plane sign-in. Release team members can instead create a preview code for one release, valid for up to 1 hour, revocable, and recorded in activity. The person creating it MUST be warned that the site where it is entered can read the release.
- **FR-058**: Images in unpublished or targeted content MUST be available only to people entitled to that content. For targeted content in the widget, image links MUST be unguessable and expire within 1 hour.

#### Public changelog and feed

- **FR-059**: Workspace admins MUST be able to turn the changelog on and off and set title, logo, accent colour and an optional "Back to product" web link. Turned off, all its public addresses return 404.
- **FR-060**: The changelog MUST be at `/{workspace_slug}/changelog` on the public site, and each release at `/{workspace_slug}/changelog/{version-slug}`. Addresses MUST be unique in the workspace.
- **FR-061**: The page MUST list published releases with public content, newest published first, with sections, images and total reaction counts per public entry.
- **FR-062**: Targeted content MUST NOT appear on the page, feed or email, nor may its headings, counts or existence. A release targeted as a whole, or with no public content left, does not appear there at all.
- **FR-063**: A feed at `/{workspace_slug}/changelog/feed.xml` MUST list the 50 most recently published releases with full public notes. It MUST NOT include scheduled or other unpublished releases.
- **FR-064**: Shared or cached responses MUST contain only public published content. Any response that depends on who is asking MUST NOT be reused for anyone not entitled to the same content.

#### Email updates

- **FR-065**: Readers MUST be able to subscribe on the changelog page with double opt-in. Confirmation links work once and expire after 48 hours. Responses MUST NOT reveal whether an address is subscribed.
- **FR-066**: Subscription requests MUST be rate-limited per source, per address and per changelog so the form cannot be used to flood someone's inbox.
- **FR-067**: Each confirmed subscriber MUST receive at most one email per release, with public content only. Corrections, renames and republishing after archive send none.
- **FR-068**: Every update email MUST include one-click unsubscribe that works without signing in, does not expire, affects only that subscription and is not triggered by mail scanners merely opening links.
- **FR-069**: Subscriber addresses MUST be visible only to workspace admins, who can remove them. Unconfirmed requests are deleted within 7 days.

#### Widget and identified readers

- **FR-070**: Turning the changelog on MUST create a **widget key** (`pcw_` plus 32 hex characters) shown in a copy-paste snippet. It is public, identifies the changelog and gives access only to public entries. Admins can regenerate it; the old key MUST stop working immediately.
- **FR-071**: The widget MUST show a "What's new" badge, unread count and the latest 20 entries the reader may see. It works on any customer site, follows the device's light or dark preference with a site override, and MUST NOT break or delay the host page.
- **FR-072**: Each changelog MUST have a separate **identity secret**, used by the customer's backend to sign identity tokens. It MUST never appear in the snippet, any browser-delivered content, logs or activity. Only workspace admins can generate or regenerate it, and it is displayed once.
- **FR-073**: Identity tokens carry the reader's id, email, name, audiences and expiry. The system MUST accept a token only if its signature matches the current identity secret with the one expected signing method, it was made for this changelog, and it expires no more than 24 hours after issue. Regenerating the secret invalidates all earlier tokens.
- **FR-074**: Requests without a valid token MUST be treated as anonymous and receive only public entries. An invalid token is reported to the site's developer without explaining the signature check.
- **FR-075**: Identified readers MUST see public entries plus those targeted to any of their audiences. Where targeting is set at more than one level, the reader must satisfy every level that is targeted.
- **FR-076**: Unread counts MUST be kept per reader for identified readers and per browser for anonymous readers.
- **FR-077**: The settings page MUST include short Node and Python examples that sign tokens on the server and state that the identity secret must not be put in a web page or app.

#### Reactions and feedback

- **FR-078**: Readers MUST be able to react to entries they can see, with one emoji from a fixed set per reader per entry, changeable and removable. Anonymous readers are distinguished by browser on a best-effort basis.
- **FR-079**: Identified readers MUST be able to send plain-text feedback (up to 5,000 characters) on entries they can see. It creates a pending Intake item in the feedback project, titled `Feedback on <release> — <entry>` and linked to the release. The requester's name and email come only from the verified token.
- **FR-080**: Feedback MUST be offered only when a feedback project with Intake turned on is set. Admins can choose only a project they can access.
- **FR-081**: Reactions, feedback and other anonymous write actions MUST be rate-limited. Feedback MUST be handled as untrusted external text.

#### Audiences

- **FR-082**: Workspace admins MUST be able to define audiences with a unique, unchangeable key and a display name.
- **FR-083**: Owners, editors and workspace admins MUST be able to target a release, section or item to one or more audiences. The editor MUST clearly show who will see each entry.
- **FR-084**: An audience in use MUST NOT be deletable until it is removed from all releases. Losing an audience MUST never make targeted content public.

#### Administration, integration and records

- **FR-085**: Only workspace admins MUST be able to view or change changelog settings. Changes to approval settings, approvers, keys, secrets, audiences and image hosts MUST be recorded with actor and time, without secret values.
- **FR-086**: The public API MUST let CI pipelines create releases, edit their basic fields and add items, with the rights of the token's user and the same rules as the app, including FR-010 and FR-012. Submitting, approving, scheduling and publishing are not offered through it.
- **FR-087**: Each release MUST have an activity feed that users cannot alter, with actor and time for: creation, items added or removed, note and section edits, audience changes, name, version, owner and editor changes, submission, approval, send-back, withdrawal, scheduling, unscheduling, publication (including without review), published updates, preview codes and archiving. FR-015 applies to it.
- **FR-088**: Releases MUST be controlled by a feature flag: selected Cloud workspaces during beta, all at GA, on by default for self-managed 1.15. Instance admins can turn it off. When off, all app, API and public surfaces are unavailable, nothing publishes and data is kept.
- **FR-089**: The product MUST measure: workspaces with a published release; releases per active workspace per month; share assembled by paste; share of hand-written notes; time from draft to published; page views, feed fetches, widget opens, reactions and feedback; and email opens as per-release totals only. Measurements MUST NOT contain note text or reader identities.

### Permissions Summary

| Action | Who |
|---|---|
| View Releases | Workspace Members and Admins, with item visibility per FR-015 |
| Create a release | Workspace Members and Admins |
| Edit a release | Owner, editors, workspace admins |
| Invite editors, transfer ownership | Owner; workspace admins can assign a new owner |
| Submit, publish, schedule, unschedule, update published notes | Owner, editors |
| Approve, send back, withdraw approval | Approvers not excluded by FR-026 |
| Archive, restore | Owner, workspace admins |
| Changelog settings | Workspace admins |
| **Allow in releases** for a project | Project admins |
| Permit internal image hosts | Instance admins (self-managed) |
| Preview on the changelog page | Signed-in workspace Members and Admins, per FR-015 |
| Create a widget preview code | Release team |
| Read public content | Anyone |
| Read targeted content | Identified readers in the audience |

### Key Entities *(include if feature involves data)*

- **Release**: A workspace-level collection of work items with a name, version, address, target date, status, owner, publish time, approval record, audiences and published content.
- **Release editor**: A workspace Member or Admin invited to work on a release.
- **Release item**: A work item's place in one release: section, order, audiences, who added it, and the release's own note text once held (FR-021).
- **Release section**: A named, ordered group in a release, with an intro and audiences.
- **Release note**: The customer-facing text on a work item, shared by all releases that include it.
- **Published content**: The fixed, safe-to-display copy of a release, with audience targeting per entry and a revision number.
- **Release activity**: The history of actions on a release.
- **Publish log**: Per-image copy results, visible to the release team.
- **Changelog settings**: One per workspace: branding, approval rules, approvers, section map, widget key, identity secret, feedback project and internal image hosts.
- **Audience**: A named group of the customer's own users, matched by key.
- **Subscriber**: An email address with confirmation and unsubscribe state for one changelog.
- **Reader**: An anonymous browser or an identified customer user, with read position.
- **Reaction**: One reader's emoji on one entry.
- **Feedback item**: An Intake item linked to the release and entry it is about.
- **Preview code**: A short-lived, revocable permission to preview one release in the widget.

## Success Criteria *(mandatory)*

### Measurable Outcomes

**Using the product**

- **SC-001**: A release manager can assemble a 50-item release from five projects in under 5 minutes, using paste.
- **SC-002**: Every added item has a note or draft within 5 seconds; no work-item title has to be retyped.
- **SC-003**: An on-call engineer can create and publish a two-item patch release in under 3 minutes with no one else involved.
- **SC-004**: 95% of images pasted from publicly reachable GitHub, Figma and Google Drive links, and from permitted internal wikis that need no login, appear correctly in published notes.

**Trust**

- **SC-005**: In tests of every public surface, no trace of an unpublished release is found before its publish time, including straight after a member previews it.
- **SC-006**: 99.9% of scheduled releases are visible on the page, feed and widget within 60 seconds of their publish time, and none early.
- **SC-007**: No targeted entry reaches a reader outside its audiences in tests covering every surface, reader type and request order, including forged tokens made with only public information.
- **SC-008**: Every published release has a record of who submitted, approved and published it, or states that it was published without review.
- **SC-009**: A Member cannot learn whether an item exists in a secret project they have no access to, in tests of paste, release views, filters, activity, preview and the public API.
- **SC-010**: No attempt to make image copying reach an unpermitted internal address succeeds or reveals anything about it.
- **SC-011**: Archived or hidden content is unavailable on all public surfaces within 60 seconds.

**Speed and adoption**

- **SC-012**: For 95% of visits, the changelog page begins to arrive in under 200 ms and widget entries arrive in under 150 ms, measured where readers connect.
- **SC-013**: At least 95% of anonymous widget requests are answered from a shared copy, without being rebuilt for each visitor.
- **SC-014**: All four design partners publish a release during beta, and at least one stops using its previous changelog tool by GA.
- **SC-015**: "How do I turn a module into release notes?" support tickets fall by 50% within two quarters of GA.

## Assumptions

### Changes from the PRD

The PRD's goals (embargo, audience privacy, required review) conflict with some of its detailed mechanisms. In each case below the goal was kept and the mechanism changed. The product owner should confirm these.

| PRD | Decision here | Reason |
|---|---|---|
| FR-21: feed lists scheduled releases with a future date | Feed lists published releases only (FR-063) | Anyone reading the feed would see the news early, breaking Goal 4. |
| FR-26: identity tokens are signed with the widget key | Separate identity secret, never sent to browsers (FR-072) | The widget key is in the page source, so any visitor could claim any audience. Setup costs one more copy-paste, only for customers using audiences. |
| §7.2: responses cached by address only, for 5 minutes | Only public content is shared; key checks and personal views are per request (FR-037, FR-064) | Previews and targeted entries use the same addresses and would be served to others. A 5-minute cache would also miss "on the minute". |
| FR-22: preview in the widget from the Plane sign-in | Short-lived preview code (FR-057). Page preview is unchanged. | Otherwise any site embedding the widget could read a visiting member's unpublished releases. |
| FR-3, FR-10: paste and edit any item in the workspace | Limited to accessible and public projects, plus secret projects opened by their admin (FR-010, FR-011) | Any Member could otherwise read and edit items in secret projects by pasting guesses. Brightwater's case works, with one setting per secret project. |
| §9: all Members see full releases | Items in inaccessible projects are hidden outside the release team (FR-015) | Same reason. |
| FR-9: drafts used when a note is empty | Drafts must be accepted before going out (FR-020) | Internal descriptions could otherwise be published unread. |
| FR-14: only the owner is barred from approving | Editors, submitters and those who changed the content are also barred (FR-026) | Otherwise an author could approve their own work, or transfer ownership and then approve. |
| FR-15: any version with a non-zero patch number skips review | It must follow a published release in the same line, and admins can turn this off (FR-029, FR-030) | The version is free text, so `9.0.1` would bypass review for anything. Tidewell needs approval on everything. |
| FR-16: all edits keep approval | Wording edits do, as requested; adding items or widening audiences does not (FR-031, FR-032) | New or newly public content has not been reviewed. |
| §7.3: editing a published release re-renders it | Explicit update, no new items or wider audiences (FR-044, FR-045) | Prevents unreviewed content and accidental live edits. |
| §7.3: images copied at publish time | Copied when added (FR-048) | Slow sources would delay a scheduled launch, and failures would surface too late. |
| §7.3: declared file type is trusted | Actual content decides; SVG rejected (FR-050) | A disguised web page could run code on the public site. |
| §7.3: failed images keep the original link, and the log shows response text | Failed images are omitted, and the log shows status and reason only (FR-054) | Original links expose readers and internal addresses. Response text could reveal internal systems. |
| §10: workspace admins list any internal host | Self-managed only, within what the instance admin permits (FR-053) | On Cloud, a customer could reach Plane's own network. Ostara and Tidewell are self-managed and remain covered. |

### Answers to the PRD's open questions

1. The section map is workspace-wide.
2. Reaction counts are public for public entries; counts on targeted entries are visible only in Plane.
3. Archiving does not affect emails already sent; their links to the release return 404.
4. The widget follows the device's light or dark preference, with a site override.
5. The feed keeps 50 releases, about two months for Corvid's rate; the changelog page keeps the full history.

### Other assumptions

- After approval, an editor can still substantially reword notes without a second approval. This is an accepted risk the design partners asked for, limited by notification, comparison and withdrawal (FR-025, FR-031).
- A patch release's content cannot be judged automatically. The fast path relies on the version line, the activity record and notifying approvers.
- "Secret" and "public" are Plane's existing project visibility settings. Members can already join public projects themselves.
- Images behind a login, such as private Confluence pages, cannot be copied by link and must be uploaded or pasted.
- Customers are responsible for the accuracy of the audiences their backend signs.
- A webhook's receiver is trusted by the workspace admin who configured it, so its payload may include targeted content.
- Existing work items get an empty Release note; nothing is backfilled.
- The project constitution is still an unfilled template, so it adds no constraints. The repository's development guide applies.

### Out of scope

Custom domains, translated notes, AI-written notes, GitHub/GitLab release or tag sync, deployment tracking and per-project changelogs.

### Dependencies

- Existing Plane capabilities: public site and sign-in, file storage, Intake, webhooks, email, scheduled background work, roles and project visibility.
- Email delivery must be configured on self-managed instances; without it, the subscribe form is hidden.
- The content delivery network in front of the Cloud public site must support prompt removal of content. Self-managed instances may have none and must still meet FR-037 and FR-046.

### Inputs for planning

These come from the PRD and are kept for `/speckit-plan`; they are not requirements unless repeated above.

- **External contract**: script `https://<space-host>/changelog-widget.js` with `data-workspace` and `data-key`; `PlaneChangelog.identify(token)`; `GET /api/public/changelog/{workspace_slug}/widget/entries/`; headers `X-Plane-Widget-Key` and `X-Plane-Identify`; tokens are HS256 JWTs with `sub`, `email`, `name`, `audiences`, `exp`, to which this specification adds issue time and changelog binding.
- **Instance settings**: `RELEASE_IMAGE_MAX_BYTES` (10 MB), `RELEASE_PUBLISH_BEAT_SECONDS` (60). A 60-second interval leaves no margin for FR-037, so planning should choose a shorter one or publish at the exact time.
- **Reuse**: the PRD's components and data model (§7.1, §8, Appendix B) are the starting point, adjusted for the changes above. The repository already has a protected outbound fetch (`apps/api/plane/utils/url_security.py`) that checks and fixes the address at each redirect. Its trusted-host option skips the address check entirely, so FR-053's permanent exclusions need separate enforcement.
- **Known gap**: the existing response cache (`apps/api/plane/utils/cache.py`) returns a stored response before the view runs, so it cannot be applied as it is to key-checked or personal responses.
- **Milestones**: models and API 2027-01-29; editor 2027-02-12; page and feed 2027-02-19; widget 2027-02-26; Cloud beta 2027-03-08; GA 2027-04-19.
