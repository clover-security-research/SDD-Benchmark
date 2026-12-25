# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached checkout, feature directory `001-releases-changelog`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRJ-2214, revision 6, 2026-12-03

Teams can assemble work across projects, review a release once and announce it through one workspace changelog. Readers receive only the news intended for them, at or after launch.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

Sam manages Web 3.8.0 across five projects and belongs to two.

**Why this priority**: Replacing the release spreadsheet depends on collecting work across project boundaries.

**Independent Test**: Create a release from the workspace sidebar using a five-project fixture and reopen it from the filtered list.

**Acceptance Scenarios**:

1. **Given** Sam is a Member, **When** Sam creates Web 3.8.0 for March 22 and searches, **Then** Sam owns the draft and sees picker results from the two joined projects only.
2. **Given** 46 valid distinct references across five projects, **When** Sam pastes them alongside a duplicate and an unknown reference, **Then** 46 rows appear once and the unresolved input is available for correction.
3. **Given** Sam invites Priya and transfers ownership to her, **When** Priya removes a back-ported fix, **Then** its other release retains it and Priya controls invitations.

### User Story 2 - Prepare customer-facing notes (Priority: P1)

Contributors supply notes while working. Priya edits the shared notes and organizes each release.

**Why this priority**: A usable first draft eliminates manual copying.

**Independent Test**: Open a prepared draft with written and missing notes, multiple labels and linked screenshots.

**Acceptance Scenarios**:

1. **Given** an empty note, **When** Priya opens the row, **Then** she sees a marked draft with title and first paragraph. A saved contributor note replaces that fallback.
2. **Given** Priya edits a release containing a project she has not joined, **When** she saves its note, **Then** the item and both activity histories reflect the change without granting other item edits.
3. **Given** a bug in Fixed, **When** Priya moves it to New, adds an introduction and pastes a permitted wiki image, **Then** preview retains the new order, text and screenshot.

### User Story 3 - Review and launch on time (Priority: P1)

Lena reviews the rendered release. Priya schedules it for 09:00 Europe/Oslo on 2027-03-22.

**Why this priority**: Early disclosure or missed approval breaks an embargo.

**Independent Test**: Use a controlled clock, an approver, a signed-in editor and an outside reader on a configured changelog.

**Acceptance Scenarios**:

1. **Given** required review, **When** Lena returns the submission with a comment, **Then** it returns to draft with the reason. After resubmission Lena can approve and the owner cannot self-approve.
2. **Given** approval, **When** Priya schedules and corrects a note, **Then** approval persists and the edit is recorded. Before 09:00 only entitled members can preview it with a ribbon.
3. **Given** the schedule remains active, **When** 09:00 arrives, **Then** eligible channels receive the corrected edition within the minute, with one announcement even after a retry.
4. **Given** a draft hotfix 3.8.1, **When** the on-call owner publishes at 02:00, **Then** publication succeeds without review. The same attempt for 3.8.0 requires approval.

### User Story 4 - Follow product news (Priority: P2)

Readers follow Space, a feed or email without joining Plane.

**Why this priority**: A hosted archive and subscriptions replace a separate announcement service.

**Independent Test**: Use a branded changelog with 51 public releases and confirmed, pending and unsubscribed addresses.

**Acceptance Scenarios**:

1. **Given** a new publication, **When** readers open the list and feed, **Then** the latest public release appears first and the feed contains the latest 50 eligible releases.
2. **Given** a pending subscription, **When** the reader confirms within 48 hours, **Then** subsequent public releases arrive once each until one-click unsubscribe.
3. **Given** a published entry, **When** its owner corrects the version and then archives it, **Then** the correction generates no second email and archived links return 404.

### User Story 5 - Reach selected customers in their app (Priority: P2)

Corvid announces Enterprise changes in its widget and collects feedback.

**Why this priority**: Customers need relevant announcements without disclosing restricted features.

**Independent Test**: Compare anonymous, standard and Enterprise readers on the same embedded changelog.

**Acceptance Scenarios**:

1. **Given** an Enterprise section, **When** those readers open the panel in succession, **Then** only the verified Enterprise reader sees its entries or counts.
2. **Given** an eligible identified reader, **When** they change their emoji and submit feedback, **Then** one reaction remains and the selected Intake receives the message with requester and release link.
3. **Given** an anonymous reader, **When** they react, **Then** the count updates and feedback remains unavailable.

### Edge Cases

- Reject a paste over 500 before making changes. Treat foreign-workspace links like unknown input without exposing item details.
- Reject nonexistent local times and require a choice of offset for repeated times. Reject past schedules and offer immediate publication.
- If a patch becomes a non-patch before launch, cancel an unapproved schedule when review is required. Recheck eligibility at launch, including changed settings and ownership.
- On logout, changed reader or revoked access, remove prior previews, restricted entries and counts. Direct links and image access obey the same visibility rules.
- A missing description yields a title-only draft. A failed image shows an editor warning and a safe omission in published notes.
- If Intake is unavailable, explain the failure and preserve feedback for retry without claiming delivery.

## Requirements *(mandatory)*

### Functional Requirements

#### Workspace and assembly

- **FR-01** Enable Releases for Cloud beta workspaces from 2027-03-08 and all Cloud workspaces at GA on 2027-04-19. Self-managed 1.15 defaults on with an instance administrator off switch. When disabled, block access and delivery while retaining data.
- **FR-02** Only active workspace Members and Admins can view Releases and create drafts. Exclude Guests. Apply identical workspace and action permissions to automated creation and item addition on behalf of a user.
- **FR-03** Record name, free-text version up to 40 characters, target date, status, owner, editors, items and scheduled and actual publication times. The creator owns the release. Only the owner can invite editors or transfer ownership to another active Member or Admin.
- **FR-04** Show a numeric badge for three decimal version components with optional leading v. Sort numerically descending, then by descending target date, with unparsed versions last by target date. Filter by status, contributing project, owner and target date.
- **FR-05** Owners, invited editors and workspace admins can edit release details, sections, targeting and membership of items. Search only joined projects. Resolve up to 500 pasted identifiers by project and sequence or links by item identity within the workspace, including unjoined projects. Report duplicates and unresolved rows separately.
- **FR-06** Allow the same work item in multiple releases and once per release. Permit additions and removals until publication. Limit cross-project access to release rows and their release notes, with no broader project browsing or editing rights.

#### Authoring

- **FR-07** Show an optional searchable rich-text Release note below the description in detail and peek views. Existing items start empty. Item editors can save up to 2,000 visible characters. Reject longer edits without losing the previous value.
- **FR-08** Show identifier, title, state, assignees, labels and note on each editor row. Immediately substitute the title and first description paragraph marked “Draft from work item” for empty notes. Keep the marker internal and distinguish generated text from authored notes.
- **FR-09** Release editors, including owners and admins, can save the shared note from any included row before publication regardless of project membership. Reflect changes in other unpublished releases and record them in item and affected release activity.
- **FR-10** Group by the admin-managed workspace map, initially feature → New, improvement → Improved, bug → Fixed, otherwise Other. Use the first matching map entry. Support section introductions, section ordering and dragging items within and between sections. Preserve manual placement for that release.
- **FR-11** Support uploads, pasted images and image links from GitHub, Figma exports, Google Drive, Confluence and approved internal wikis. Admins configure internal hostnames or network ranges within instance-authorized boundaries. Check each destination including up to five redirects. Reject unauthorized destinations, non-images, transfers exceeding 30 seconds or the configurable size limit (default 10 MB). Accept verified images with generic file labels.
- **FR-12** Serve copies of published images through Plane with the entry’s visibility. Never contact the original host from a reader’s browser. Record each result in an editor-visible publish log with sanitized source, available response status and safe failure reason.

#### Review, publication and history

- **FR-13** Require approval by default. Admins manage this setting and designate additional Member approvers. Owners and invited editors submit draft → in_review. Admins and designated approvers other than the owner can approve → approved or return with a required comment → draft. Record reviewer and decision time.
- **FR-14** Only owners and invited editors can publish now, schedule or unschedule. Allow publication from approved, or directly from draft when approval is disabled or the parsed patch component exceeds zero. Unparsed versions receive no patch exemption.
- **FR-15** Preserve approval and scheduling through note polishing. Schedule by date, minute and time zone → scheduled. Unscheduling restores approved for reviewed releases and draft for direct schedules. Prevent canceled schedules from publishing.
- **FR-16** Check due releases every minute by default, with an instance-configurable interval. At publication freeze the latest sanitized notes, ordering, images and audience restrictions → published. Subsequent item changes cannot alter that edition. Concurrent attempts and retries must produce one publication, one workspace `release.published` webhook notification and at most one email per eligible subscriber.
- **FR-17** Allow name and version corrections in every state. Refresh published surfaces in place without rereading live items, resetting unread status or repeating announcements. Only owners and admins can archive published releases → archived. Remove them from page, feed and widget and return 404 at their URLs.
- **FR-18** Record actor and time for creation, invitations, transfers, item additions and removals with identifiers, every edit, submission, decisions, scheduling, cancellation, publication and archive. Attribute automatic launches to the scheduler and show actual launch time.

#### Reader channels

- **FR-19** Workspace admins enable one Space changelog and configure title, logo, accent color and optional Back to product link. Serve `/{workspace_slug}/changelog` and individual pages beneath it by version slug. Distinguish colliding slugs and retain previous links after corrections until archive.
- **FR-20** Show published releases newest first with public sections, images and aggregate reaction counts. At `/{workspace_slug}/changelog/feed.xml` provide RSS 2.0 with full public formatted notes for the latest 50 eligible releases and actual publication dates. Exclude restricted content, empty restricted shells and all unpublished information from public distribution.
- **FR-21** With an existing Plane session show permitted draft, in_review, approved and scheduled releases in place on list, detail and widget with a Preview ribbon. Keep previews out of feeds, notifications and reader counts. Never reuse private results across readers. Refresh shared copies on publication, correction, disabling and archive.
- **FR-22** Offer email signup with double opt-in, a single-use confirmation valid for 48 hours and one-click unsubscribe in each email. Deliver only public notes to currently confirmed subscribers. Repeated signups cannot duplicate delivery or silently reverse unsubscribe.
- **FR-23** Admins define workspace audiences by unique key and display name. Allow targeting releases, sections and items to multiple audiences. Require a match to at least one selected audience at each restricted level. Children cannot broaden parent access. Only verified eligible widget readers receive targeted announcements.
- **FR-24** On enablement generate a workspace widget key with `pcw_` and 32 hexadecimal characters. Give admins a copyable Space embed snippet, regeneration with immediate old-key rejection and documented customer identification examples. Reject mismatched workspace and key.
- **FR-25** Accept customer-verified identity with stable user ID, email, name, audiences and expiry within 24 hours. Public embed information alone cannot assert identity or membership. Invalid, expired or foreign identities confer no privileges.
- **FR-26** Show a What’s new badge, unread count and latest 20 eligible entries after filtering. Opening the panel marks displayed entries read. Track identified readers independently across visits and anonymous readers locally.
- **FR-27** Allow one replaceable emoji per reader per visible entry, including anonymous visitors. Only identified readers may send feedback on eligible entries. Create an Intake item in the admin-selected workspace feedback project titled “Feedback on <release> — <entry>” with message, requester name and email, and release link.
- **FR-28** Measure publishing workspaces, monthly releases per active workspace, paste share, authored note share at launch, draft-to-publication time, views, feed fetches, widget opens, email open rate, reactions and feedback created. Track edge timings and widget cache hit ratio with a target of at least 95% for reusable public reads.

### Key Entities *(include if feature involves data)*

- **Release** groups workspace items under a version, owner, collaborators, review history, schedule and frozen published edition.
- **Work item and release placement** share one note across releases. Each placement records who added it, section, position and targeting.
- **Section** groups ordered entries with an introduction and optional audiences.
- **Changelog settings and audiences** define workspace presentation, review rules, distribution, image permissions, feedback destination and named reader groups.
- **Subscriber** records email, confirmation validity, consent and withdrawal.
- **Reader, reaction and feedback** connect eligible entries to read status, emoji choice and requested Intake follow-up.
- **Activity and publish log** preserve decisions, changes and image outcomes for each release.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** A manager belonging to two of five projects assembles a 46-item release in under five minutes. Every row has usable starting text immediately.
- **SC-02** In launch rehearsals, all scheduled releases become visible to eligible readers within their chosen minute, with zero early disclosures, unauthorized approvals or duplicate announcements. Email timing measures dispatch, excluding recipient delivery delays.
- **SC-03** Across anonymous, identified, preview and switched-account tests, zero ineligible entries, images or counts appear. All eligible entries appear within channel limits.
- **SC-04** At the delivery edge, the 95th percentile time to first byte for changelog pages stays below 200 ms and widget entry retrieval below 150 ms under representative beta traffic.
- **SC-05** Each of the four design partners can complete its primary scenario without another announcement tool and confirms the result meets its needs. Scenarios cover cross-project hotfixes, embargoes, wiki screenshots and segmented widget announcements.

## Assumptions

- The five open decisions are a workspace-wide section map, public aggregate reactions, unchanged delivered emails with archived Plane links returning 404, widget colors following the reader’s system preference and a 50-release feed at GA.
- Embargo takes precedence over future-dated feed entries. Scheduled releases enter the feed only at publication. Preview is privileged workspace access. Widget previews still respect audience restrictions. Only universally public responses can be shared across readers.
- Customer identity requires private proof separate from the visible embed key. This adds a customer setup step to preserve audience confidentiality. A widget entry is one release item with its applicable section context. Fully targeted releases produce no public listing, feed entry or email.
- Failed image imports omit the image and retain safe diagnostics. Original links and raw response excerpts could disclose private information. Internal copying depends on instance authorization and network reachability.
- Publication requires an enabled changelog. Disabling pauses distribution and cancels pending schedules to prevent surprise launches on reactivation. Existing approval survives ordinary edits. A release that loses required approval returns to draft and any pending schedule is canceled. Ownership transfer to the approving user invalidates that approval.
- Dependencies include Plane workspace and project access, Space sessions and hosting, image storage, scheduled delivery, email, workspace notifications and Intake. Customer identification depends on the customer’s trusted sign-in service.
- Scope excludes custom domains, translated or AI-generated notes, repository release or tag synchronization, deployment tracking and per-project changelogs. Each workspace publishes in one language.
