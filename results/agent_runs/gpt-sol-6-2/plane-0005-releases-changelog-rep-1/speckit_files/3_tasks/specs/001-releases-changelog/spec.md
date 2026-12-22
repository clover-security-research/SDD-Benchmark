# Feature Specification: Releases & Public Changelog

**Feature Branch** — Detached checkout  
**Created** — 2026-12-08  
**Status** — Draft  
**Input** — Releases & Public Changelog PRD, revision 6, PRJ-2214

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Assemble a cross-project release (Priority: P1)

A release owner gathers work from multiple projects and invites a teammate to write the announcement.

**Why this priority** — Cross-project assembly replaces spreadsheet reconciliation and gives release managers one place to work.

**Independent Test** — Create a release as a Member, paste a spreadsheet column, and verify the assembled draft with an invited editor.

**Acceptance Scenarios**

1. **Given** a Member belongs to two of five contributing projects, **when** they search and then paste same-workspace references, **then** search is limited to their projects, valid pasted references from all five projects are added, and unknown references are reported.
2. **Given** an invited editor outside an item's project, **when** they edit its release note from the release, **then** the item stores the change and its activity identifies the editor.

### User Story 2 - Write and preview notes (Priority: P1)

An editor polishes item drafts, groups them by theme and previews the announcement with screenshots.

**Why this priority** — Preparing the first draft and checking the reader experience are core to replacing separate writing tools.

**Independent Test** — Seed a draft with labeled items and images and open its preview as a workspace Member.

**Acceptance Scenarios**

1. **Given** items with and without authored notes, **when** the editor opens the release, **then** authored notes appear alongside marked fallback drafts, with workspace section defaults and editable ordering.
2. **Given** an approved or scheduled release, **when** an editor revises a note and previews it in Space or the widget, **then** the latest notes appear with a Preview ribbon, approval persists, and the edit is recorded.

### User Story 3 - Review and publish on time (Priority: P1)

An editor obtains approval and schedules an embargoed release. An on-call owner publishes a patch directly.

**Why this priority** — Scheduling protects launches and the patch exception supports urgent communication.

**Independent Test** — Schedule an approved release across a time zone boundary and immediately publish a separate patch draft.

**Acceptance Scenarios**

1. **Given** approval is required and a non-patch draft is submitted, **when** an eligible approver approves and the editor schedules it, **then** anonymous reads reveal nothing before the chosen instant and publication occurs during the chosen minute.
2. **Given** a patch draft, **when** its owner publishes it twice through retries, **then** one publication occurs and fan-out delivers at most one announcement per destination.

### User Story 4 - Read and subscribe (Priority: P2)

A reader browses the hosted changelog, follows its feed or subscribes by email.

**Why this priority** — Readers can follow releases through their preferred channel.

**Independent Test** — Use a published fixture with targeted content and a confirmed subscriber to verify visibility and subscription behavior.

**Acceptance Scenarios**

1. **Given** public and targeted notes, **when** a reader opens the page, feed or announcement email, **then** only public content appears.
2. **Given** a subscriber confirms within 48 hours, **when** a release is published, corrected, and archived, **then** they receive one announcement, the correction updates the public listing in place, and the archived release page returns 404.
3. **Given** a confirmed subscriber, **when** they unsubscribe in one click, **then** future announcements stop.

### User Story 5 - Reach the right users in the widget (Priority: P2)

A customer embeds the widget so readers can see relevant releases, react and send feedback.

**Why this priority** — In-app delivery reaches users where they work while protecting audience-specific notes.

**Independent Test** — Embed the widget with published fixtures and compare anonymous, matching and nonmatching reader views.

**Acceptance Scenarios**

1. **Given** two identified readers with different audiences and an anonymous reader, **when** they open the widget, **then** each sees only eligible entries and identified readers have independent unread counts.
2. **Given** a reader can see an entry, **when** they react or submit feedback, **then** their reaction is limited to one per entry and only an identified reader can create a feedback Intake item.
3. **Given** an admin rotates the embed key, **when** the old embed attempts to load entries, **then** it is rejected immediately.

### Edge Cases

- Mixed valid, duplicate, unknown, and foreign-workspace references add each valid workspace item once and report unresolved inputs without revealing foreign data. A batch above 500 is rejected with guidance to split it.
- Missing descriptions fall back to the title alone. Multiple mapped labels use the first matching rule in the workspace's configured order. Manual section placement takes precedence.
- Ambiguous daylight-saving times require an explicit offset choice. Nonexistent or past times are rejected. A missed publication retries when service resumes, without early exposure or duplicate announcements.
- Empty public content is omitted from public channels, including subscriber mail. Empty sections are omitted after audience filtering.
- A failed image copy leaves a placeholder and a diagnostic for editors. A failed snapshot publication preserves the prior reader-visible state.
- Expired, invalid or wrong-workspace reader proof grants only anonymous visibility. Signed-in preview access is checked independently against workspace membership.
- Archived releases disappear across all reader surfaces even if previously loaded. Delivered email content remains readable in the recipient's inbox.

## Requirements *(mandatory)*

### Functional Requirements

#### Releases and notes

- **FR-001** — Provide a workspace Releases sidebar entry and list for Members and Admins. Each release has a name, version of up to 40 characters, target date, owner, editors, publication times, included items and one of draft, in review, approved, scheduled, published or archived states. Show a parsed version badge for numeric major.minor.patch with optional leading v.
- **FR-002** — Members and Admins can create releases and become their owners. Owners can invite eligible workspace Members and Admins as editors or transfer ownership to one of them. Guests have no Releases access.
- **FR-003** — Owners, editors and Admins can add work via a picker scoped to the user's project memberships or paste up to 500 identifiers or work-item links. Resolve identifiers by workspace project identifier and sequence number and links by work-item identity within the workspace. Authorize the same creation and item addition for CI integrations acting on behalf of eligible users.
- **FR-004** — A work item can belong to several releases, once per release. Authorized editors can remove items until publication.
- **FR-005** — Filter releases by status, contributing project, owner and target date. Sort parsed versions by descending numeric components, then descending target date, with unparsed versions after parsed versions and stable ties.
- **FR-006** — Owners, editors and Admins can update release name and version in any state. Publish metadata corrections in place across reader surfaces with a stable release URL and feed identity and no repeat announcement.
- **FR-007** — Owners and Admins can archive a published release. Remove it from page, feed and widget, and return 404 from its release URL.
- **FR-008** — Add an optional searchable rich-text Release note of up to 2,000 characters under the description in work-item detail and peek. Anyone with item edit access can edit it there.
- **FR-009** — Show identifier, title, state, assignees, labels and note in each release editor row. For empty notes show a deterministic draft from title and first description paragraph labeled “Draft from work item.”
- **FR-010** — Owners, editors and workspace Admins can edit an included item's note from the release even without project membership. Record the change in the work item and its activity. This permission covers the release row and note only and grants no general project access.
- **FR-011** — Apply the workspace's ordered label-to-section map, defaulting to feature → New, improvement → Improved and bug → Fixed, with Other for unmapped items. Support reordering sections, dragging items between sections and adding rich-text introductions.
- **FR-012** — Support uploads, clipboard images and image links, including accessible GitHub, Figma export, Drive, Confluence and wiki images. Published images must be validated as supported images and served from Plane. Enforce a default 10 MB limit, a 30-second copy timeout and a maximum of five redirects. Show a safe failure reason and source reference in the editor's publish log. Keep source URLs and response contents out of public output.

#### Review and publication

- **FR-013** — Approval is required by default. Admins and Members designated in Changelog settings are approvers.
- **FR-014** — Owners and editors can submit drafts. Approvers can approve or return an in-review release to draft with a comment, except on releases they own.
- **FR-015** — A parsed nonzero patch version can publish or schedule directly from draft. Other versions require approval when enabled. When disabled, all versions can publish or schedule directly from draft.
- **FR-016** — Note edits in approved and scheduled states preserve approval. Log each edit. Recheck eligibility after version or policy changes and at publication.
- **FR-017** — Owners and editors can publish immediately or schedule with date, time and time zone. Evaluate due releases every minute. Unscheduling restores approved if approval was obtained and draft otherwise.
- **FR-018** — Publish a sanitized, audience-tagged snapshot independent of later work-item edits. Authorized corrections to published release content replace that snapshot. Publish once per eligible snapshot despite retries and concurrent attempts, refresh reader surfaces, queue one announcement per eligible subscriber, emit the workspace event `release.published`, and record publication activity. Keep preview and personalized content private to the authorized viewer across repeated requests, including after an anonymous or differently authorized request.

#### Changelog and widget

- **FR-019** — Admins enable and brand one Space changelog per workspace with title, logo, accent color and optional Back to product link. Provide the workspace changelog and individual version-slug pages under the workspace's `/changelog` path.
- **FR-020** — Show published releases newest first with public sections, images and aggregate public-entry reaction counts. Withhold targeted release, section and item content from public pages and public counts.
- **FR-021** — Serve RSS 2.0 at `/changelog/feed.xml` under the workspace path, with up to 50 newest eligible published releases and full public HTML notes. A scheduled release first appears at publication and uses its scheduled instant as the publication date.
- **FR-022** — Signed-in workspace Members and Admins can preview drafts, in-review, approved and scheduled releases they can open in Plane on Space listing and detail pages and the widget, with a Preview ribbon and the reader rendering. Preview never appears in the public feed or email.
- **FR-023** — Offer double opt-in email subscriptions with confirmation valid for 48 hours. Send one public-content announcement per published release to each eligible confirmed subscriber. Every announcement includes one-click unsubscribe.
- **FR-024** — Generate a public embed key when the changelog is enabled, expose a copyable embed snippet to admins and let them rotate the key with immediate revocation of the old key.
- **FR-025** — Show a What's new badge, unread count and the latest 20 eligible entries, applying visibility before the limit.
- **FR-026** — Let the host app identify readers using a backend-issued, verifiable identity assertion scoped to the workspace and carrying reader ID, email, name, audiences and an expiry no more than 24 hours after issuance. Use a separate confidential signing credential and provide short Node and Python setup examples. Possession of the public embed key grants no authority to assert reader identity.
- **FR-027** — Identified readers see matching targeted content and have per-reader unread state. Anonymous and identified readers may react with one emoji per visible entry per reader. Identified readers can send feedback only on visible entries.
- **FR-028** — Feedback creates an Intake item in the configured feedback project titled “Feedback on <release> — <entry>,” with the release linked and verified reader name and email as requester. Hide feedback when no eligible project is configured.
- **FR-029** — Admins define workspace audiences with a unique key and display name.
- **FR-030** — Owners, editors and Admins can target each release, section or item to one or more audiences. At each targeted level the reader must match at least one audience and must satisfy every targeted ancestor. Content without targeting at any level is public.

#### Rollout and operations

- **FR-031** — Gate Releases with the releases feature flag. Cloud beta starts on 2027-03-08 for enabled workspaces and GA opens on 2027-04-19. Self-managed 1.15 defaults on and instance admins can disable Releases in God mode. Existing work items start with empty notes.
- **FR-032** — Workspace Admins manage branding, section map, approval, approvers, feedback project, audiences and widget settings. Support self-managed intranet images through instance-admin-authorized sources that workspace admins may select. Enforce authorized destinations throughout copying and keep fetched content limited to validated image assets. Allow instance admins to configure the image size limit and publication check interval.
- **FR-033** — Record actor and time for creation, item additions/removals with identifiers, note and metadata changes, submission, approval, return, scheduling, unscheduling, publication and archive. Record safe per-image copy outcomes. Measure workspace adoption, release frequency, paste usage, authored-note coverage, draft-to-publish time, page views, feed fetches, widget opens, email opens, reactions, feedback, response latency and public cache hit rate.
- **FR-034** — Disabling the changelog hides its reader surfaces and stops new public announcements while workspace release management remains available. Restore only currently published eligible content when re-enabled.

### Key Entities *(include if feature involves data)*

- **Release** — Workspace announcement with version, owner, invited editors, target date, approval, publication schedule, audiences and activity history.
- **Release item and section** — A release's ordered association with a work item and its grouping. Includes manual placement and optional targeting.
- **Work-item release note** — Reusable authored rich text with its own edit history.
- **Published snapshot and image asset** — Reader-ready revision containing sanitized notes, copied images and effective visibility metadata.
- **Changelog settings and audience** — Workspace branding, enablement, workflow rules, labels, feedback destination, embed configuration and reader groups.
- **Subscriber** — Email address with confirmation and unsubscribe state.
- **Widget reader, reaction and feedback** — Reader visibility and unread state, one emoji per entry and reader, and feedback linked to the release through Intake.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of representative release managers assemble a release with 46 valid references across five projects in under five minutes on first attempt.
- **SC-002** — Every successfully added item has an authored note or a visible fallback draft immediately after assembly.
- **SC-003** — Every approved scheduled fixture remains invisible to unauthorized readers before its chosen instant and is visible on eligible reader surfaces within that minute under normal operation. Each recorded review and publication action has an actor and timestamp.
- **SC-004** — No fixture content crosses an audience, workspace or embargo boundary across repeated page, feed, widget or subscription checks.
- **SC-005** — At the delivery edge, public changelog time to first byte is below 200 ms at p95 and widget entry response time is below 150 ms at p95. Cache hit rate for eligible public widget reads reaches at least 95%.
- **SC-006** — All confirmed, eligible test subscribers receive one announcement per release after successful delivery, including when publication retries. Unconfirmed and unsubscribed test addresses receive none.
- **SC-007** — At least four of five representative teams can complete a release announcement from assembly through customer delivery using Plane alone in acceptance testing.

## Assumptions

- GA uses one section map per workspace, public reaction totals for public entries, system color preference for the widget theme, RSS 2.0 and a fixed 50-release feed. Archive removes the hosted page and leaves previously delivered mail intact.
- Embargo takes precedence over listing scheduled releases in the public feed. Authorized previews use the existing Plane session. Public cache reuse applies only to anonymous representations. Personalized and preview responses require access checks for each viewer.
- Public embed keys and confidential identification credentials are distinct. Reader targeting applies cumulatively through the release, section and item hierarchy.
- The requirement to serve published images from Plane takes precedence over retaining a failed source in public notes. Intranet sources require instance-operator authorization. Image validation uses actual content, including for valid images declared as generic binary data.
- Admin edit access includes included work-item notes. Workflow actions retain their explicit owner, editor and approver permissions. Disabling approval allows any draft to publish directly. An approval applies to a release unless its eligibility changes. A version or settings change that leaves a scheduled release ineligible returns it to draft with a recorded reason.
- The stable public slug is derived when first published and disambiguated within the workspace. Public corrections update the existing entry, retain its publication time and do not send another publication event. Archival is terminal for publication.
- Anonymous reactions and unread state are browser-local in identity, while identified unread state follows the reader across sessions. Opening the panel marks the displayed entries read.
- The proposed acceptance-study thresholds in SC-001 and SC-007 are defaults. Performance targets apply at the delivery edge and personalized responses are excluded from the public cache-hit metric.
- This scope depends on existing workspace identity and membership, Space hosting, asset delivery, email, Intake and webhook capabilities. It covers one single-language changelog per workspace. Custom domains, translated notes, AI drafting, GitHub/GitLab release sync, deployment tracking and per-project changelogs are out of scope.
