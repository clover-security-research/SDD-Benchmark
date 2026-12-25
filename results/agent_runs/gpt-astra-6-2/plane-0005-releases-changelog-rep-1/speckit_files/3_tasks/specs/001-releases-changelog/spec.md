# Feature Specification: Releases & Public Changelog

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD revision 6, PRJ-2214. Teams need to assemble releases across projects and announce them to customers from the same workspace.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble and edit a cross-project release (Priority: P1)

Sam owns a release spanning five projects but belongs to only two. Priya edits its notes while engineers continue working on their items.

**Why this priority**: The release spreadsheet and the first draft can both be replaced before the team changes its publishing workflow.

**Independent Test**: Give Sam a spreadsheet containing 46 known identifiers across the five projects and one mistyped identifier. Have Priya finish one note from outside her projects.

**Acceptance Scenarios**:

1. **Given** a new Web 3.8.0 release, **when** Sam searches and then pastes the spreadsheet, **then** search covers Sam’s projects, paste adds all 46 distinct matches, and the mistyped identifier is shown for correction.
2. **Given** an item with an empty note, **when** Priya accepts an editor invitation and opens the release, **then** she sees a labeled draft and can save a replacement that its engineer sees on the work item and in its history.

### User Story 2 - Review and deliver an embargoed announcement (Priority: P1)

An editor needs to schedule approved notes for 09:00 in Oslo. An on-call engineer needs to announce a patch without waiting for an approver.

**Why this priority**: The launch must respect both the embargo and the workspace’s approval policy.

**Independent Test**: Exercise a scheduled minor release and an immediate patch using an owner, a separate approver, and an anonymous reader.

**Acceptance Scenarios**:

1. **Given** mandatory approval, **when** an owner submits a minor release, **then** self-approval is refused and a separate approver can return it with a comment or approve it.
2. **Given** an approved release scheduled for 09:00, **when** the editor polishes a note at 08:55, **then** approval remains, the edit is recorded and readers first see the revised notes during the 09:00 minute.
3. **Given** a draft version 3.8.1, **when** its owner publishes immediately, **then** it appears once and the activity shows who published it.

### User Story 3 - Preview and maintain the public changelog (Priority: P1)

An editor checks the announcement on the branded Space page and staging widget before launch. Customers follow the page or its feed.

**Why this priority**: These surfaces provide the customer-facing record of what shipped.

**Independent Test**: Open the same release as a workspace editor and as a signed-out reader before publication, after publication, after a correction and after archive.

**Acceptance Scenarios**:

1. **Given** a scheduled release, **when** the editor previews it, **then** the page, detail view and widget mark it Preview, while an anonymous request immediately afterward reveals no trace of it.
2. **Given** a published release, **when** the owner corrects its version and later archives it, **then** the correction updates the existing announcement and archiving removes it from discovery and makes its release URL return 404.

### User Story 4 - Receive relevant in-app announcements (Priority: P2)

Corvid embeds the widget so Enterprise readers can discover relevant changes and send feedback to the product team.

**Why this priority**: Audience-specific announcements let teams retire a separate in-app announcement tool.

**Independent Test**: Open one embed as an Enterprise reader, a different identified reader and an anonymous visitor using a release with public and Enterprise sections.

**Acceptance Scenarios**:

1. **Given** the same published release, **when** the three readers open the widget, **then** all see its public entries and only the Enterprise reader sees its Enterprise section.
2. **Given** an identified reader, **when** they react and send feedback, **then** their entry has one reaction from them and Intake receives their message linked to the release. An anonymous visitor can react but cannot submit feedback.

### User Story 5 - Follow releases by email (Priority: P2)

A reader subscribes from the changelog and receives public notes without creating a Plane account.

**Why this priority**: Subscribers can follow releases without visiting the page or opening the customer’s app.

**Independent Test**: Publish with confirmed, pending and unsubscribed addresses on the list, then retry publication.

**Acceptance Scenarios**:

1. **Given** those three addresses, **when** a release with public content goes live, **then** only the confirmed subscriber receives one copy even after retry.
2. **Given** a received email, **when** the reader unsubscribes in one click, **then** subsequent releases produce no email for that subscription.

### Edge Cases

- Reject a paste exceeding 500 inputs before adding items. Repeated identifiers and links to the same item produce one membership. Foreign-workspace links and unknown identifiers report unresolved inputs.
- Reject ambiguous or nonexistent local schedule times until the editor selects an unambiguous instant. Unscheduling before the due time prevents publication.
- Reject a version change that would collide with another release URL. Changing a scheduled patch to a version requiring approval cancels its schedule and returns it to draft if it lacks approval.
- Omit empty sections and releases after audience filtering, including their counts, titles, images and links. Readers with expired or invalid identification see only anonymous content.
- An unavailable or invalid image produces an editor-visible diagnostic. Public notes may ship with that image omitted. Readers never need network access to the source wiki.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A workspace release records name, version (free text, up to 40 characters), target date, status, owner, editors, items and publication times. Recognize three numeric version components with an optional lowercase v prefix for badges and numeric ordering.
- **FR-002** Members and Admins can open Releases in the workspace sidebar and create releases. The creator owns the release and can invite Members or Admins as editors and transfer ownership to one. Guests have no internal Releases access.
- **FR-003** Owners, editors and workspace admins can maintain release details, items, notes, sections and audiences. Search covers the acting user’s project memberships. Paste resolves up to 500 workspace item identifiers by project and sequence, or work-item links by item identity, across project memberships. Authenticated release automation can create releases and add items with the acting user’s permissions.
- **FR-004** An item can appear once in each of several releases. Editors can remove it before publication without changing other releases. Filter releases by status, contributing project, owner and target date. Sort by parsed version descending, then target date descending, placing unparsed versions after parsed versions.
- **FR-005** People with work-item edit access can edit a rich-text Release note of up to 2,000 visible characters below the description in detail and peek views. Existing items start with an empty note.
- **FR-006** Each editor row shows identifier, title, state, assignees, labels and note. Empty notes display the title and first description paragraph, labeled “Draft from work item.” An empty description yields the title alone. Owners and invited editors can save notes on attached items across project memberships. Saving updates the source note and records activity on both the item and release. This grant covers only release-related fields and actions.
- **FR-007** Apply the workspace’s ordered label map initially: feature → New, improvement → Improved, bug → Fixed, otherwise Other. Use the first matching map entry. Editors can reorder sections and items, move an item between sections and write a section introduction.
- **FR-008** Support uploaded and pasted images and image links from GitHub, Figma exports, Drive, Confluence and approved internal wikis. Serve validated copies with the published notes without third-party hotlinks. Enforce a default 10 MB limit, 30-second timeout and at most five redirects per image. Record outcomes and actionable failure details privately, without exposing credentials or source response bodies.
- **FR-009** Require approval by default. Owners and editors can submit drafts for review. Admins and designated Member approvers can approve an in-review release they do not own or return it to draft with a comment. Record the reviewer, decision and time.
- **FR-010** Owners and editors can publish now or schedule by date, time and zone from approved status. Drafts qualify directly when approval is disabled or the parsed patch component is nonzero. Every other version, including free text, needs approval when the setting is on.
- **FR-011** Edits to approved or scheduled notes retain approval and appear in activity. Unscheduling returns a release to approved if review was required and obtained, otherwise draft. Recheck eligibility at publication.
- **FR-012** At publication capture the current sanitized entries, order, audience rules and copied images as a versioned snapshot. Serve customer content from this edition. Later work-item edits leave the edition intact. Publish once per edition across concurrent attempts or retries, update all eligible surfaces, queue subscriber delivery, emit the workspace event release.published and record publication.
- **FR-013** Authorized editors can correct name and version even after publication. Update the existing announcement and feed in place without another notification. Owners and admins can archive a published release. Remove it from the page, feed and widget and return 404 for its release page, including links from old emails.
- **FR-014** Admins can enable one Space changelog per workspace and set title, logo, accent color and optional Back to product link. At /{workspace_slug}/changelog list published releases newest first, with sections, images and visible-entry reaction counts. Serve release detail at /{workspace_slug}/changelog/{version-slug}.
- **FR-015** Provide a syndication feed at /{workspace_slug}/changelog/feed.xml containing the latest 50 eligible releases with full public HTML notes and publication dates. Scheduled releases enter the public feed in their publish minute.
- **FR-016** On the page, release detail and widget, signed-in workspace Members and Admins can preview accessible draft, in-review, approved and scheduled releases in place with a Preview ribbon. Enforce workspace access on every preview including images. Shared responses must preserve embargo, audience eligibility and reader privacy before and after any other reader’s visit.
- **FR-017** Readers can subscribe by email using double opt-in with a 48-hour confirmation window. Send each confirmed, subscribed address one email per newly published release with public notes, excluding targeted content. Every email supports one-click unsubscribe.
- **FR-018** Admins can copy a workspace embed snippet with its Space script, workspace slug and generated widget key (pcw_ plus 32 hex characters). Regenerating the key immediately invalidates the old embed, including previously cached requests.
- **FR-019** The widget shows a What’s new badge, unread count and the latest 20 eligible entries. The customer’s app can identify a reader using a backend-issued assertion with customer user ID, email, name, audiences and expiry within 24 hours. Verify identity and audience membership for that workspace independently of the public embed key. Supply short Node and Python integration examples.
- **FR-020** Admins define audiences by unique workspace key and display name. Owners and editors can target a release, section or item to one or more audiences. Within a level any listed audience qualifies. Readers must qualify at every targeted ancestor and at the entry itself. Restricted content is available to eligible identified readers only in the widget, except for authorized workspace preview.
- **FR-021** Track unread entries per identified reader across visits. Opening the panel marks displayed entries read. Allow one emoji reaction per reader per entry and allow changing it. Anonymous widget readers can react. Identified readers can send entry feedback to the admin-selected feedback project as an Intake item titled “Feedback on <release> — <entry>” with the message, requester name and email, and release link.
- **FR-022** Admin settings cover branding, section map, approval policy and approvers, audiences, feedback project, widget and internal image sources. Private image access requires instance-authorized destinations and workspace selection by hostname or network range. Apply destination restrictions throughout redirects. Copied images inherit the entry’s visibility.
- **FR-023** Expose actor and time for creation, item additions/removals with identifiers, edits, submission, approval/return, scheduling/unscheduling, publication, corrections and archive. Attribute scheduled delivery to the scheduling actor and distinguish automatic publication. Editors can inspect per-image publish results.
- **FR-024** Measure workspaces with a publication, releases per active workspace per month, paste usage, handwritten-note share at publication and draft-to-publish time. Track page views, feed fetches, widget opens, email opens, reactions, feedback items, edge latency and widget cache hit ratio.
- **FR-025** Gate Releases by instance availability and public surfaces by workspace enablement. Target Cloud beta workspaces on 2027-03-08 and general availability on 2027-04-19. Self-managed 1.15 defaults Releases on, with an instance-admin Features switch. Instance operators can configure the image size limit and publication check interval (default 60 seconds).

### Key Entities

- **Release and edition** — a workspace announcement with ownership, editors, lifecycle, approval and schedule. A published edition freezes the customer-visible notes and audience rules.
- **Release item and section** — an ordered placement of a work item within one release, with section introduction, placement overrides and targeting. The source work item owns the editable Release note.
- **Changelog settings and audience** — workspace publication identity, appearance, review policy, destinations and named groups of customer readers.
- **Subscriber and widget reader** — separate email consent and customer identity records. The latter associates eligible entries with read state, reactions and feedback.
- **Release image, activity and publish log** — copied media with the edition’s visibility, an attributed history of changes, and private delivery diagnostics.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A release manager belonging to two of five contributing projects can assemble the 46-item partner example in under five minutes, including identifying an unresolved row.
- **SC-002** Every attached item immediately has either its handwritten note or a labeled deterministic draft. A marketer can finish the release without retyping a work-item title.
- **SC-003** In scheduled-launch acceptance tests, zero unpublished titles, notes or assets reach unauthorized readers. All eligible read surfaces show the release during the selected minute, and each eligible subscriber is queued once.
- **SC-004** In a mixed-audience test, all readers see exactly their eligible entries and counts across repeated visits with different identities. No restricted content appears in public email or feeds.
- **SC-005** At the delivery edge, p95 changelog time to first byte is below 200 ms and p95 widget entries response time is below 150 ms. Target at least 95% cache hits for widget entries while preserving reader isolation.
- **SC-006** A design-partner team can complete assembly, review, scheduled announcement, email delivery and in-app feedback using Plane alone. An auditor can identify who submitted, approved and published each reviewed release from its history.

## Assumptions

- The five PRD open decisions resolve to a workspace-wide section map, public reaction counts on visible entries, preservation of already-delivered email content, widget colors following the host’s preferred color scheme, and a feed limit of 50. Archive links to live release pages follow the 404 rule. Use RSS 2.0 for the single feed URL.
- The embargo governs the PRD’s conflicting request for future-dated public feed entries. Only authorized previews show scheduled content early. Publication means availability and email dispatch during the selected minute. Arrival in an external inbox depends on the recipient’s mail provider.
- The public embed key identifies an installation. Customer-backend identity verification needs a separate private credential. Shared delivery may reuse only content appropriate for the requesting reader.
- Internal screenshots require access authorized by the instance operator. Failed copies are omitted with private diagnostics so publication never sends a reader to an internal source. Binary downloads are acceptable when the content is a valid supported image.
- Parsed-version ordering, label precedence, eligibility changes after version edits, URL collision handling, hierarchical audience matching and read-on-open follow the rules above. Retain a stable announcement identity across version corrections. Anonymous read state and reaction identity are local to the browser.
- Supporting services are existing Plane workspace membership, work items and activity, Space sessions, asset hosting, scheduled jobs, email delivery, workspace webhooks and Intake. Customer apps supply verified audience assignments. The workspace’s feedback project must have Intake enabled.
- Scope is one Space-hosted changelog in one language per workspace. Custom domains, translation, AI drafting, source-control release synchronization, deployment tracking and project-specific changelogs are outside this release.
