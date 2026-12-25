# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached checkout, feature identifier `001-releases-changelog`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRJ-2214 PRD revision 6, dated 2026-12-03. Teams assemble cross-project releases and announce them through one workspace changelog.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a release across projects (Priority: P1)

Sam creates Web 3.8.0 from Releases in the workspace sidebar, sets March 22 as the target and invites Priya to edit.

**Why this priority**: Release managers need a complete shipping list even when they belong to only two of five projects.

**Independent Test**: Give Sam a spreadsheet with 46 known items across five projects and access to two project pickers.

**Acceptance Scenarios**:

1. **Given** Sam is a Member, **When** Sam searches and then pastes the list with one extra unknown identifier and a duplicate link, **Then** search covers only joined projects, all 46 distinct items appear once and the unknown value is listed for correction.
2. **Given** a fix also ships in 3.7.4, **When** Priya removes it from 3.8.0, **Then** the backport remains and Sam can find it by project, owner, date and status.
3. **Given** a Guest or an automation acting for one, **When** they attempt to open or create releases, **Then** access is denied.

### User Story 2 - Write notes once (Priority: P1)

Contributors write notes while working. Priya fills gaps, arranges sections and adds screenshots.

**Why this priority**: An immediate draft removes manual copying.

**Independent Test**: Start with a release containing a labelled item with a note and an unlabelled item without one.

**Acceptance Scenarios**:

1. **Given** a blank note, **When** Priya opens the editor, **Then** Other contains a marked draft from the title and first paragraph. A contributor saving a note in peek replaces that fallback.
2. **Given** Priya has no project membership, **When** she edits that attached note and moves it to Fixed, **Then** the work item records the note and actor, the section change stays local and other work-item fields remain outside her editing rights.
3. **Given** uploaded, pasted and linked screenshots including an approved wiki source, **When** the release goes live, **Then** readers can see copied images without contacting the source sites.

### User Story 3 - Review and launch on time (Priority: P1)

Priya previews a launch, obtains Lena's approval and schedules it for 09:00 Europe/Oslo. Dev can announce a patch immediately.

**Why this priority**: A premature announcement breaks the embargo and a delayed hotfix notice leaves customers uninformed.

**Independent Test**: Use two drafts, an independent approver, a confirmed subscriber and a clock spanning the launch minute.

**Acceptance Scenarios**:

1. **Given** 3.8.0 is submitted, **When** its approver-owner tries to approve, **Then** approval fails. Lena can return it with a comment, then approve after resubmission.
2. **Given** a scheduled release edited after approval, **When** a member previews the list, detail and staging widget at 08:59, **Then** each shows the revised content with a Preview ribbon. A subsequent anonymous visit reveals nothing about it.
3. **Given** the March 22, 2027 schedule, **When** 09:00 arrives, **Then** eligible readers see the final notes within that minute and repeated processing produces one email per eligible subscriber and one publication event.
4. **Given** draft 3.8.1, **When** Dev publishes at 02:00, **Then** publication succeeds without review. Changing a scheduled patch to 3.9.0 first blocks unapproved publication.

### User Story 4 - Follow a branded changelog (Priority: P2)

A reader follows updates through Space, a feed or email.

**Why this priority**: Teams can retire a separate announcement service.

**Independent Test**: Enable branding with 51 public releases and subscribe two addresses.

**Acceptance Scenarios**:

1. **Given** 51 releases, **When** a reader visits Space and the feed, **Then** the page shows workspace branding and public reaction counts and the feed contains the newest 50 public releases with full public notes.
2. **Given** one confirmation within 48 hours and one expired link, **When** a release ships, **Then** only the confirmed address receives it. One click stops future deliveries.
3. **Given** published notes, **When** an editor fixes the version and a contributor changes the source item, **Then** readers see the corrected version with unchanged notes and no repeat email. Archiving removes the entry everywhere online and its page returns 404.

### User Story 5 - Reach the right in-app readers (Priority: P2)

Corvid embeds What's new and collects feedback from eligible customers.

**Why this priority**: Customers need relevant announcements without exposing restricted launches.

**Independent Test**: Open the same widget successively as Enterprise, Basic and anonymous readers with a configured feedback project.

**Acceptance Scenarios**:

1. **Given** an Enterprise section containing a Beta-only item, **When** readers open the panel, **Then** only readers in both groups see that item. Basic and anonymous readers see only public entries and corresponding counts.
2. **Given** an identified reader, **When** they read an entry, change their reaction and send feedback, **Then** their unread count falls, one reaction remains and Intake receives the linked request. Anonymous readers can react only.
3. **Given** a regenerated widget key, **When** the old snippet requests entries, **Then** it fails immediately even for previously viewed content.

### Edge Cases

- Reject a paste over 500 without changes. Report malformed, missing and foreign references without disclosing another workspace's data.
- Reject nonexistent local times and require a choice of occurrence for repeated times. A cancelled schedule cannot publish later. After downtime, publish overdue eligible releases once and record actual time.
- Reject colliding or empty version slugs with a correction prompt. Preserve the previous working URL on failed edits.
- If a restricted audience disappears, keep affected content hidden until explicitly retargeted. Omit empty sections and releases with no visible entries, including their titles, assets, counts and notifications.
- With no usable feedback project, explain that feedback is unavailable. Never silently route requests elsewhere.

## Requirements *(mandatory)*

### Functional Requirements

#### Workspace and assembly

- **FR-001** Cloud availability starts with beta workspaces on 2027-03-08 and expands to all on 2027-04-19. Self-managed 1.15 enables Releases by default with an instance administrator switch in God mode → Features. Disabling suspends access and announcements while retaining data.
- **FR-002** Only current workspace Members and Admins can view and create releases. Creation assigns ownership to the creator. Only the owner invites eligible editors or transfers ownership to another current Member or Admin. Check current rights for every action, including automated creation and item addition on behalf of a user.
- **FR-003** Record name, free-text version of 1–40 characters, target date, owner, editors, items, status, scheduled and actual publication times. Show a numeric badge for exactly three dot-separated unsigned decimal components with optional lowercase v. Filter by status, contributing project, owner and target date. Sort numeric versions descending by component, then latest target date, followed by free text by latest target date.
- **FR-004** Owners, editors and workspace admins can edit release details, items, sections, notes and targeting. Search only joined projects. Accept up to 500 mixed identifiers and links per paste, matching project code and sequence or linked item identity within the workspace. Show matched rows and unresolved inputs. Allow one membership per item per release and removal at any unpublished stage.
- **FR-005** Show a rich-text Release note under the description in detail and peek, editable by work-item editors, limited to 2,000 visible characters. Reject excess without losing saved text. Existing items start blank.
- **FR-006** Show identifier, title, state, assignees, labels and note for each attached item. For empty notes show “Draft from work item” with title and first description paragraph, or title alone if absent. Release editors with FR-004 rights can update the shared note even outside joined projects. Record changes in item activity and affected unpublished releases. Grant no additional project access.
- **FR-007** Group by workspace label mapping, initially feature → New, improvement → Improved, bug → Fixed, otherwise Other. First configured match wins. Support section introductions, drag ordering of sections and items, and persistent manual moves within a release.
- **FR-008** Accept uploads, pasted images and direct image links including GitHub, Figma exports, Google Drive, Confluence and internal wikis. Admins configure permitted internal hostnames or network ranges within deployment-approved boundaries. Check every destination including up to five redirects. Allow valid images with generic file labels, reject non-images, and default to 10 MB per image and 30 seconds per copy.
- **FR-009** Serve publication-owned copies under the same visibility rules as their entries. Never expose source links on copy failure. Show a placeholder and record each result with safe source identification, response status when available and a diagnostic without credentials or private response contents.

#### Review and publication

- **FR-010** Approval defaults on. Workspace admins configure the policy and designate additional Member approvers. Owners and editors submit draft → in review. Admins and designated approvers other than the owner can approve → approved or send back with a required comment → draft. Record reviewer and time.
- **FR-011** Only owners and invited editors can publish now, schedule or unschedule. Require approval except for drafts when approval is off or the parsed patch component exceeds zero. Unparsed versions receive no patch exemption. Recheck eligibility at publication. Return schedules losing their exemption without approval to draft and notify the owner.
- **FR-012** Schedule by date, time and time zone → scheduled. Unscheduling restores approved for reviewed non-patches and draft for patches or unreviewed releases. Preserve approval and schedule through note polishing. Check due releases every minute by default, with an instance-configurable interval. Never announce early.
- **FR-013** Publish → published using one fixed, safely rendered copy of the latest sections, notes, images and audience restrictions. All delivery channels use this copy. Repeated or simultaneous attempts must yield one publication, one workspace `release.published` event and no duplicate subscriber deliveries. Refresh all affected views at publication.
- **FR-014** Allow name/version corrections in every state. Update published surfaces in place, preserving existing links and frozen content without another announcement. Only owner or workspace admin may archive a published release → archived. Remove it immediately from list, feed and widget and return 404 for all its page links.
- **FR-015** Release activity records actor and time for creation, ownership/editor changes, item additions/removals with identifiers, all edits, submission, review decisions and comments, scheduling, cancellation, publication and archive. Distinguish the scheduler and automated publication.

#### Reader experiences

- **FR-016** Workspace admins control one changelog in Settings → Changelog with enablement, title, logo, accent color and optional Back to product link. On Space serve `/{workspace_slug}/changelog`, release detail under `/{version-slug}` relative to that page and `feed.xml` beneath the changelog. Show newest publications first with public sections, images and aggregate reaction counts. Provide RSS 2.0 with full formatted public notes and publication dates for the latest 50 eligible releases.
- **FR-017** Signed-in Members and Admins see accessible draft, in-review, approved and scheduled releases in place with a Preview ribbon on list, detail and widget using their existing Plane session. Keep previews separate from public results, unread counts, subscriptions and feedback. No unpublished metadata or media may reach outsiders even after a preview visit.
- **FR-018** Confirm email subscriptions by single-use link valid for 48 hours. Send each confirmed, still subscribed address one public-only email per eligible release. Include one-click unsubscribe in every email. Repeated signup cannot duplicate delivery.
- **FR-019** Admins define unique workspace audience keys and display names. Allow targeting releases, sections and items. A reader must match at least one key at each restricted level. Only verified widget readers qualify outside internal preview. Apply visibility before limiting, counting or serving images, including on repeat visits and identity changes.
- **FR-020** On enablement generate a copyable Space widget snippet with workspace slug and public key (`pcw_` plus 32 hexadecimal characters). Admin regeneration immediately invalidates the old key. Reject mismatched workspaces. Follow the host's preferred color scheme.
- **FR-021** Support customer-verified identity with stable customer user ID, email, name, audience keys and expiry within 24 hours. Provide setup examples for customer teams. Public embed information alone cannot establish identity. Invalid, expired or foreign identity confers no identified privileges. Clear personalized results on logout or identity change.
- **FR-022** Show a What's new badge, unread count and latest 20 eligible entries. Track read entries per workspace and identified reader across devices, locally for anonymous visitors. Opening an entry marks it read. Allow one replaceable emoji reaction per reader per visible entry.
- **FR-023** Only identified readers can submit feedback on visible entries. Create an Intake item in the admin-selected workspace feedback project titled “Feedback on <release> — <entry>” with message, reader name and email as requester details and a release link.
- **FR-024** Measure publishing workspaces, monthly releases per active workspace, paste share, handwritten note share at publication, draft-to-publication duration, page views, feed fetches, widget opens, email open rate, reactions and Intake conversions. Track edge timings and widget cache hit ratio against a 95% target without sharing personalized results.

### Key Entities *(include if feature involves data)*

- **Release** belongs to one workspace and links its participants, approval, schedule, ordered sections, item memberships, activity, image log and versioned publication copy.
- **Work item** owns the shared Release note. Each release membership records who added it, its order, section and audience choices.
- **Changelog settings** belong to one workspace and govern branding, review, grouping, image permissions, widget access, audiences and feedback destination.
- **Audience** identifies a workspace reader group. **Reader** holds a customer-scoped identity, read history and entry reactions. Feedback links a reader's request to a release.
- **Subscriber** tracks confirmation and opt-out independently of widget identity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A manager belonging to two of five projects assembles the 46-item example in under five minutes without retyping titles. Every blank note has a draft on first display.
- **SC-002** In launch trials every eligible scheduled release appears during its chosen minute under normal service, with zero early disclosures, duplicate notices or missing review actors.
- **SC-003** Across anonymous, wrong-audience, matching, expired and preview sessions, all displayed entries, images and counts match expected visibility, including consecutive visits on the same device.
- **SC-004** At the delivery edge, 95th percentile time to first byte is below 200 ms for the changelog and widget entry retrieval takes below 150 ms at the 95th percentile.
- **SC-005** In a partner walkthrough a team completes assembly, review, publication, subscriber delivery and in-app feedback without a separate changelog tool and confirms the published notes match its approved launch intent.

## Assumptions

- The five PRD decisions for GA are workspace-wide grouping, public aggregate counts, retained delivered email copies with archived web links returning 404, automatic color preference and a 50-release feed.
- Embargo takes precedence over advance feed listing. Scheduled entries join the public feed only at publication with their scheduled date. No external preview distribution is included.
- Audience confidentiality requires private customer-side proof separate from the visible widget key. Only public content may be reused across readers. Copy failures favor reader privacy over external fallback links and raw diagnostic excerpts.
- A widget entry is one item with its section context. Generated drafts publish as displayed unless replaced. A release needs at least one item to publish. Corrections preserve the original public address. Equal versions sort by target date.
- Public delivery starts disabled. Disabling the changelog hides public channels and pauses scheduled announcements until explicitly resumed. Existing workspace membership, Space sessions, asset hosting, email, Intake and workspace event delivery are dependencies.
- Scope covers one language and one Space-hosted changelog per workspace. Custom domains, translation, generated AI summaries, source-control release sync, deployment tracking and project-specific changelogs are excluded.
