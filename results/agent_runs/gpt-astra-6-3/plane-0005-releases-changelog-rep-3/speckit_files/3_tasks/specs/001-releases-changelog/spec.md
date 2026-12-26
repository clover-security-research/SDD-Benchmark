# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRJ-2214 PRD revision 6, dated 2026-12-03

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

Sam needs to turn a spreadsheet into a workspace release without joining every contributing project.

**Why this priority**: Teams currently copy work by hand and repurpose modules.

**Independent Test**: Give Sam membership in two of five projects and a list of 46 known items across all five.

**Acceptance Scenarios**:

1. **Given** a workspace Member, **When** Sam creates Web 3.8.0 for March 22, 2027 from Releases in the sidebar, **Then** Sam owns a draft visible in the filtered list.
2. **Given** the five projects, **When** Sam searches and then pastes the list with an extra unknown reference and a duplicate link, **Then** search covers only the two joined projects, all 46 distinct items appear once and the unknown reference is listed for correction.
3. **Given** an invited editor, **When** Sam transfers ownership to that editor, **Then** the new owner controls invitations and a Guest cannot open the release.

### User Story 2 - Prepare customer-facing notes (Priority: P1)

Contributors write notes as they work. Priya finishes the draft and organizes screenshots without retyping titles.

**Why this priority**: Immediate drafts eliminate a second round of data entry.

**Independent Test**: Open a draft with one written note, one empty note and an unmapped label.

**Acceptance Scenarios**:

1. **Given** an empty note, **When** the item is added, **Then** the marked fallback appears immediately and the original note remains empty.
2. **Given** Priya edits a release outside her project memberships, **When** she replaces a fallback and moves it to Fixed, **Then** the work item records her note and activity, and only this release changes section.
3. **Given** a section intro, a pasted screenshot and an approved wiki image, **When** Priya previews the notes, **Then** both images and the chosen order appear with the intro.

### User Story 3 - Review and launch on time (Priority: P1)

A release manager needs independent review for launches and immediate publication for hotfixes.

**Why this priority**: Early disclosure breaks partner embargoes.

**Independent Test**: Use a controlled clock, an editor, a separate approver and a signed-out observer.

**Acceptance Scenarios**:

1. **Given** required review, **When** an editor submits 3.8.0, **Then** the owner cannot approve it and a designated reviewer can return it with a comment for revision and resubmission.
2. **Given** approval and a schedule for 09:00 Europe/Oslo on March 22, 2027, **When** Priya corrects a note at 08:59, **Then** approval remains, only authorized previews show the correction before 09:00, and all eligible channels receive the corrected edition during the 09:00 minute.
3. **Given** draft v3.8.1, **When** its on-call owner publishes immediately, **Then** no review is required and repeated publication attempts cause only one announcement.
4. **Given** a scheduled patch, **When** its editor cancels and changes the version to 3.9.0, **Then** it remains a draft requiring review and the original time passes without publication.

### User Story 4 - Follow a public changelog (Priority: P1)

Readers want consistent updates through Space, a feed or email.

**Why this priority**: These channels replace a separate public announcement service.

**Independent Test**: Enable a branded changelog with 51 published releases and confirmed and unconfirmed subscribers.

**Acceptance Scenarios**:

1. **Given** a mixed-audience release, **When** a reader opens its page and feed, **Then** both show only public notes and the feed contains the latest 50 eligible releases.
2. **Given** a new publication, **When** delivery starts, **Then** only confirmed active subscribers receive one public edition and one-click unsubscribe prevents subsequent updates.
3. **Given** a published release, **When** its owner corrects its version and then archives it, **Then** the correction appears without another email, followed by removal from all live channels and a 404 at its address.

### User Story 5 - Reach the right readers in the product (Priority: P2)

Corvid embeds What's new so enterprise customers can read targeted notes and send feedback.

**Why this priority**: In-app delivery extends the public launch to specific customers.

**Independent Test**: Switch between enterprise, standard and anonymous readers on the same device.

**Acceptance Scenarios**:

1. **Given** an enterprise section with a beta-only item, **When** readers open the panel, **Then** only readers in both groups see that item and only enterprise readers see the section.
2. **Given** an identified reader, **When** they read an entry, change their reaction and send feedback, **Then** only their unread count changes, one reaction remains and Intake shows the requester and linked release.
3. **Given** an anonymous reader, **When** they react, **Then** the reaction counts but feedback is unavailable. **When** an admin regenerates the widget key, **Then** the old embed immediately stops returning entries.

### Edge Cases

- Reject a batch of 501 before adding anything. Treat foreign workspace references like unknown references without disclosing details.
- For a title without a description use the title alone. For multiple mapped labels use the first match in workspace map order. Preserve manual placement.
- Reject nonexistent local times and require a choice of offset for ambiguous times. Reject past schedules and offer Publish now.
- If a scheduled version loses its review exemption without approval, cancel the schedule and explain why. Recheck eligibility at publication.
- Omit empty restricted groups, including their headings, counts, links and images. Switching identities or signing out must never show the prior reader's content, even on repeat visits.
- A failed image copy leaves a visible editor warning and omits the image from reader copies. Other notes still publish on time.
- If the feedback project becomes unavailable, explain the failure and retain the reader's text for retry.

## Requirements *(mandatory)*

### Functional Requirements

#### Assembly and access

- **FR-001** Members and Admins can view and create workspace releases. Guests cannot use Releases or preview. Each release tracks name, version (1–40 characters), target date, owner, editors, items, status, scheduled and actual publication times.
- **FR-002** The creator owns the release. Only the owner invites editors or transfers ownership to a current Member or Admin. Owners, editors and workspace admins can edit release content. Check current roles on every action, including automated creation and item addition on behalf of a user.
- **FR-003** Filter by status, contributing project, owner and target date. Display numeric badges for exactly three decimal components with optional leading v. Sort numerically descending, then by descending target date, placing free-text versions last by date.
- **FR-004** Search only joined projects. Accept up to 500 pasted identifiers or work-item links per submission, resolving project code and sequence or linked item identity within this workspace regardless of project membership. Report unresolved inputs individually. Allow the same item once per release and across multiple releases. Allow removal until publication.
- **FR-005** Show rich-text Release note under the description in detail and peek views. Anyone with item edit rights can edit it. Reject more than 2,000 visible characters without losing the prior note. Include note text in authorized work-item search.
- **FR-006** Show identifier, title, state, assignees, labels and note on each release row. Substitute title and first description paragraph marked “Draft from work item” when blank. Release content editors may update the shared note through a linked row regardless of project membership. Record changes in item activity. This grants no other project access.
- **FR-007** Group by workspace label map, initially feature → New, improvement → Improved, bug → Fixed and unmatched → Other. Support section intros, section and item ordering and dragging between sections.
- **FR-008** Accept uploads, pasted images and image links including GitHub, Figma exports, Google Drive, Confluence and approved internal wikis. Copy images into Plane before reader delivery. Verify actual image content even when labeled generically. Allow up to five redirects, 30 seconds and 10 MB per image by default. Enforce permitted destinations throughout. Only explicitly authorized internal hosts or network ranges may supply private images.
- **FR-009** Show editors per-image copy results with safe source identification, status and actionable failure details. Exclude credentials, private response content and sensitive link parameters. Readers must never contact the original host.

#### Review and publication

- **FR-010** Require approval by default. Owners and editors submit drafts for review. Admins and designated Members can review rendered notes, approve or return with a required comment. Owners cannot review their own release. Record approver and time.
- **FR-011** Only owners and editors publish, schedule or unschedule. Require approved status unless approval is disabled or a parsed patch component is greater than zero, in which cases draft suffices. Free-text versions have no patch exemption.
- **FR-012** Allow continued polishing in approved and scheduled states without losing approval. Support immediate publication or a date, minute and time zone. Unscheduling restores approved status for reviewed non-patches and draft for patches or unreviewed releases.
- **FR-013** Publish exactly once per edition, including concurrent attempts and retries. Freeze safe formatted notes, order, images and audience rules at publication. Deliver eligible content to Space, feed, widget and email and issue one workspace event named `release.published`. Later work-item changes cannot alter published notes.
- **FR-014** Allow name and version corrections in every state. Update published copies in place using frozen notes without new announcements. Only owners and admins may archive published releases. Immediately withdraw archived content from live pages, feed and widget, including previously cached copies. Return 404 for archived pages.
- **FR-015** Record actor and time for creation, invitations, ownership changes, item additions/removals with identifiers, all edits, submission, decisions and comments, scheduling changes, publication and archive. Distinguish scheduled execution from the person who arranged it.

#### Distribution and administration

- **FR-016** Only workspace admins manage changelog enablement, title, logo, accent color, optional Back to product link, sections, approval policy and approvers, audiences, widget, feedback project and internal image sources. Disabling public distribution hides live channels and stops new deliveries.
- **FR-017** Serve one Space changelog at `/{workspace_slug}/changelog` and detail pages beneath it by version slug. Show newest published releases first with sections, images and public reaction counts. Provide full formatted public notes for the latest 50 eligible publications at `feed.xml` under the changelog in RSS 2.0.
- **FR-018** Enforce embargo across all reader channels, assets and announcements. With existing Plane sign-in, show accessible draft, in-review, approved and scheduled releases in place with a Preview ribbon on list, detail and widget. Preview never triggers delivery or enters shared public copies.
- **FR-019** Accept email signup on Space. Require confirmation within 48 hours and allow renewed confirmation after expiry. Send one public edition per distinct active confirmed subscriber per publication, with one-click unsubscribe in every email.
- **FR-020** Admins define workspace-unique audience keys and display names. Content editors can assign multiple audiences at release, section and item levels. Require a match within each restricted level. Only verified widget readers qualify for targeted content outside workspace preview. Public channels omit targeted content entirely.
- **FR-021** On enablement generate a widget key beginning with `pcw_` followed by 32 hexadecimal characters. Supply a copyable workspace embed, immediate key rotation and short Node and Python identification examples. Require a current matching key even on repeated reads.
- **FR-022** Show a What's new badge, unread count and latest 20 eligible entries, following the reader's preferred color scheme. Accept customer-verified identity with stable user ID, email, name, audience keys and expiry within 24 hours. Invalid, expired or mismatched identity confers no reader privileges. Keep read history separate per workspace and reader.
- **FR-023** Allow one replaceable emoji reaction per reader per visible published entry, including anonymous readers. Only identified readers can send feedback. Create an Intake item titled “Feedback on <release> — <entry>” in the configured workspace project with message, requester name and email and release link.
- **FR-024** Limit Cloud access to beta workspaces from March 8, 2027 until general availability April 19, 2027. Enable by default for self-managed 1.15 with instance admin opt-out in God mode → Features. Existing items start without notes.
- **FR-025** Measure publishing workspaces, monthly releases per active workspace, paste share, handwritten note share at launch, draft-to-publication duration, page views, feed fetches, widget opens, email open rate, reactions, feedback created and delivery performance. Track widget cache hit ratio against 95% without sharing personalized results.

### Key Entities *(include if feature involves data)*

- **Release** belongs to one workspace and links an owner, editors, review decision, publication history and ordered sections.
- **Release item** associates a shared work item and its note with a release, contributor, position and section. A section carries an intro and order.
- **Published edition** preserves reader content, copied images and audience restrictions independently of source items. Activity and image logs explain its history.
- **Changelog settings** govern one workspace's presentation, delivery, access and audience definitions.
- **Subscriber** records workspace email, confirmation and unsubscribe state. **Widget reader** carries separate identity, audience membership, read state and entry reactions. Feedback links an Intake request to a release.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A release manager assembles the 46-item, five-project scenario in under five minutes. Every valid item immediately has written or fallback text.
- **SC-002** In launch rehearsals, zero embargoed details appear early and every scheduled release becomes available within its selected minute. Email and workspace notifications begin within that minute.
- **SC-003** Across anonymous, member, guest and mixed-audience tests, readers see all eligible entries and zero unauthorized entries or assets, including after account changes.
- **SC-004** At the delivery edge, the 95th percentile time to first byte for changelog pages is below 200 ms and widget entry retrieval is below 150 ms.
- **SC-005** Repeated publication, correction and archive trials produce exactly one original announcement per eligible recipient and no duplicate events. Every review and publication can be traced to its actors.
- **SC-006** In partner acceptance sessions, each of the four partner teams completes its primary workflow without a separate changelog tool and confirms the result is suitable for customers.

## Assumptions

- The embargo takes precedence over future-dated feed listings. Scheduled releases enter the feed only at publication, using scheduled time as publication date. RSS with 50 releases meets launch needs.
- The section map stays workspace-wide. Counts are public for visible entries only. Delivered email remains intact after archive, while links to archived Plane pages return 404. The widget follows system color preference at launch.
- Public embed information alone cannot prove reader identity. Customer verification requires independent private proof. Only identical public views may be shared across readers. Internal image access also requires instance authorization. Failed copies never fall back to external links or expose raw response excerpts.
- Use a stable unique address per release, disambiguating duplicate version slugs and retaining the original address after corrections. Only name and version remain editable after publication. Ownership transfer leaves the former owner with ordinary membership unless separately invited.
- Each item is a widget entry. Opening an entry marks it read. Anonymous read and reaction history stays local to that browser. Suppress releases without visible content. Changelog distribution starts disabled until configured.
- Delivery depends on Plane workspace membership, Space sign-in, asset storage, scheduled delivery, email, workspace notifications, customer identity verification and a configured Intake project for feedback.
- Scope excludes custom domains, translated notes, AI drafting, source-control release synchronization, deployment tracking and per-project changelogs.
