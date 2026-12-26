# Feature Specification: Report dashboards

**Feature Branch**: `001-report-dashboards` (feature identifier, no branch created)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved Data Explorer report dashboards PRD v1.2 for the January 2027 partner beta and March 2027 general release.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and read a team dashboard (Priority: P1)

Maya arranges Support's most useful reports so colleagues can check the backlog without running five reports each morning.

**Why this priority**: Every delivery and sharing workflow depends on a reliable team view.

**Independent Test**: Give Support three reports, designate a manager and compare the saved dashboard with a member's view.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and Support receives its first report, **When** a member opens Reports, **Then** Dashboard opens with an empty state and List still offers manual runs.
2. **Given** Maya manages Support, **When** she saves a 14-day backlog bar chart, median response number and unanswered topics table and drags them into order, **Then** members see that order, saved values and refresh ages after refresh and cannot edit them.
3. **Given** Maya also belongs to Support Leads, **When** she selects its escalations report, **Then** Support sees results only if the admin has authorized that audience. Otherwise Maya sees which permission is missing.
4. **Given** a populated tile, **When** the admin withdraws the relevant report grant, **Then** the next view, download, embed and delivery disclose none of its previous results.

### User Story 2 - Receive a scheduled report (Priority: P2)

Tomás wants a weekday summary. Priya wants a monthly board pack that recipients can manage themselves.

**Why this priority**: Scheduling removes recurring admin requests.

**Independent Test**: Schedule one populated tile for a member and a two-tile dashboard for five outside addresses. Observe two due dates and change one recipient's preferences.

**Acceptance Scenarios**:

1. **Given** Table + CSV at 08:30 Europe/Madrid every weekday, **When** Friday through Monday passes, **Then** Tomás receives one system PM on Friday and one on Monday with both formats.
2. **Given** a monthly board pack, **When** the first of the month arrives, **Then** each board member gets a separate email in dashboard order and can use the same personal link from either of two deliveries without signing in.
3. **Given** a board member adds an assistant and pauses their own delivery, **When** the next pack goes out, **Then** the assistant receives it and the board member does not. Other recipients remain unchanged.
4. **Given** a member leaves before delivery, **When** a previously scheduled message becomes due, **Then** that person receives nothing and cannot resume via an old link.

### User Story 3 - Publish one tile outside the forum (Priority: P2)

Priya shares satisfaction figures with the board. Sam places a health chart on the company intranet.

**Why this priority**: Outside readers need current figures without forum accounts.

**Independent Test**: Open a published tile signed out via its link and on an approved intranet page, then withdraw each publication independently.

**Acceptance Scenarios**:

1. **Given** a live link, **When** the tile moves or changes title, **Then** the same link shows the current tile and its CSV. Expiry or revocation ends both forms of access.
2. **Given** embedding is enabled, **When** an approved page requests dark mode without forum cookies, **Then** it displays the dark tile. Copying the snippet to another host fails.
3. **Given** the publishing manager loses management rights, **When** someone reopens either publication, **Then** neither returns results even if the publisher remains a member.

### User Story 4 - Move a dashboard between sites (Priority: P3)

Ade moves the alumni dashboard from staging to production without rebuilding tiles or requesting routine admin help.

**Why this priority**: Portability saves setup work for teams operating multiple sites.

**Independent Test**: Import a dashboard containing one existing and one missing approved report, then repeat with an invalid parameter.

**Acceptance Scenarios**:

1. **Given** authorized definitions, **When** Ade reviews the replacement list and confirms, **Then** production reuses the exact match, creates the missing report and refreshes both tiles with the original layout and values.
2. **Given** an invalid tile or unauthorized definition, **When** Ade attempts import, **Then** the error identifies the affected tile and no report, grant or dashboard changes. Cancellation also leaves everything intact.

### Edge Cases

- A new tile shows pending until its first success. A failed refresh shows a failure and the last successful age only while the result remains authorized and matches the current definition and parameters.
- Removing a tile ends its subscriptions, links and embeds. Replacement tiles never inherit these. Whole-dashboard subscriptions follow the confirmed new layout.
- Losing the last report hides the dashboard and stops distribution. Reinstating a role does not reactivate withdrawn publications.
- An empty result differs from a failed refresh. An unavailable tile must never appear as a zero count or cause an outdated attachment to be sent.
- Concurrent colleague additions cannot exceed the address cap. Duplicate addresses count once and receive one copy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01**: Administrators can enable dashboards site-wide in bundled Data Explorer. The default is off. When enabled, each group with reports gets one default Dashboard tab alongside List. Disabling suppresses dashboard access, refreshes, publications and delivery while retaining configuration. Existing reports and recurring PM automations continue unchanged.
- **FR-02**: Admins manage every dashboard. Group owners automatically manage their own. Only owners and admins may designate or remove current members as report managers on Reports. Delegation is group-specific and ends on departure.
- **FR-03**: Members can read every active tile in their group. Only managers and admins can add, edit, remove, resize, reorder, manually refresh, publish, transfer or schedule for others. Outside access is limited to explicitly distributed content and personal delivery controls.
- **FR-04**: Add tile separates This group's reports from Your other reports, covering reports the manager can open through other groups. Selection alone cannot extend a report's audience. Check destination authorization before activation and throughout distribution. Only admins author or change SQL and authorize group sharing.
- **FR-05**: Each tile requires one report, title of 1–120 characters, saved parameters, Table, Number, Bar chart or Line chart, and size 1×1, 2×1 or 2×2. Reject missing required values, wrong types, unknown parameters and disallowed list values with field feedback. Enforce the site tile limit (default 24) on creation and import.
- **FR-06**: Persist drag ordering and sizes. Show elapsed time since each success and familiar user, topic, post, badge and group cards, including permitted excerpts and links. Omit related details unavailable to the audience. Members can vary parameters only through existing manual report runs.
- **FR-07**: Opening dashboards, links or embeds never runs reports. All use the latest valid saved result. Refresh new and changed tiles in the background under the creator's current rights. Editing transfers creator responsibility to the editor. Preserve existing read-only execution and ten-second timeout.
- **FR-08**: Every 15 minutes prioritize missing and oldest results over 15 minutes old, staggering excess beyond 200 scheduled tile refreshes per site per cycle. Refresh now requests the same work at most once per minute per tile across managers.
- **FR-09**: Recheck feature status, report grants, creator authority, publication authority and recipient eligibility before refresh, release and delivery, including queued work and CSV access. Immediately suppress invalid results across all channels. Suspend tiles whose creator loses management or source access until an authorized manager takes responsibility. End team distributions created under lost authority. A demoted member retains ordinary member access only.
- **FR-10**: Members may subscribe themselves to one tile or the whole dashboard. Managers may also select group members and email-only outsiders. Enforce the site limit of 10 external addresses by default per subscription across all additions. Reject invalid addresses and prevent account holders bypassing membership via email.
- **FR-11**: Offer daily, weekday, weekly and monthly schedules with local time and time zone, Table, CSV or Table + CSV, and Skip when empty. Check due deliveries every five minutes. Refresh results older than 15 minutes before sending. Deliver current tiles in dashboard order, skipping the entire message when requested and all results are empty. Withhold incomplete packs pending successful refresh.
- **FR-12**: Send individual system-user PMs to accounts and equivalent emails to outsiders. Use subject `[site title] dashboard or tile title — date`, refresh ages, first 100 rows per included table, charts as tables and a full result CSV per tile when selected. End each message with the subscription reason and Manage this subscription.
- **FR-13**: Provide a stable, private, recipient-specific link usable signed out after mail-link rewriting. Opening it changes nothing. Require proof carried by the personal link beyond subscription and recipient numbers. Show schedule and permit only that recipient's pause, resume, format, time and unsubscribe actions. Unsubscribe ends link authority.
- **FR-14**: Add a colleague allows a recipient of a manager-authorized team subscription to add an eligible outside address to that subscription within its cap. Give the colleague separate controls. Never expose the recipient list or permit a self-subscription to grant outside access.
- **FR-15**: Managers can issue unpredictable, read-only tile links at `/reports/share/<token>` for 7, 30 or 90 days (default 90) or Never. Show title, latest result, age and Download CSV without login. Count successful views. Keep identity through reorder, rename, resize and admin report edits. Invalidate obsolete data on edits. Managers can revoke individual links in Sharing immediately.
- **FR-16**: Sharing offers Allow embedding per tile, initially off, and a copyable 600×400 frame for `/reports/embed/tiles/<tile id>` without a share token. Permit only currently approved pages from Admin > Customize > Embedding. Deny direct, unverifiable and unapproved contexts. Support signed-out viewing, light and dark scheme selection and Open in Discourse for signed-in members. Disabling or removing a host takes effect on the next view.
- **FR-17**: Export downloads `<group>.dcdashboard.json` version 1 with source site, group, tile references, positions and dimensions, titles, visualizations, sizes, saved values and report names, descriptions, SQL and parameter declarations. Exclude results, recipients, subscriptions and publication credentials.
- **FR-18**: Import targets the selected authorized group. Preview all replacement tiles and require confirmation. Reject unsupported versions, invalid references, inconsistent layout, excess tiles and invalid parameters. Validate all tiles against destination rules and apply everything together or nothing.
- **FR-19**: Reuse authorized local reports matching both name and exact SQL. For missing matches with prior destination-admin authorization covering the exact definition and group, automatically create, tag `imported-dashboard`, assign to the importer and share as approved. Ownership confers no SQL editing rights. Never overwrite existing reports or trust a file as permission. Make the importer tile creator and request refresh after success.
- **FR-20**: Record actor and action in group history for tile and subscription creation/removal, link creation/revocation, embedding changes and successful imports. Preserve email delivery records and sent PMs. Track weekly distinct dashboard viewers per group, tile views and manual runs without logging personal link credentials.

### Key Entities *(include if feature involves data)*

- **Dashboard and tile** — One group's ordered layout and its individually identifiable report presentations, each with a responsible creator and latest dated result.
- **Report and grant** — An admin-authored definition and its authorized audiences. A manager designation conveys separate group-specific arrangement rights.
- **Subscription and recipient** — A scheduled dashboard or tile distribution and individual destinations with origin, preferences, status and personal management access.
- **Share link and embed permission** — Independent tile publications with responsible managers. Links carry expiry, revocation and view counts. Embeds depend on approved hosts.
- **Dashboard export** — A portable definition of reports, tiles and layout independent of site-local identities.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01**: A 12-tile dashboard displays saved results in under 400 ms at the 95th percentile of partner page opens, with zero report runs caused by opening.
- **SC-02**: At Lumen, manual runs per weekly active viewer for dashboard reports fall at least 50% against the four weeks before rollout, measured over four full weeks after adoption. Report weekly viewer counts and tile views alongside this comparison.
- **SC-03**: Partner admins spend at least 80% fewer hours handling recurring-report requests over the same comparison periods.
- **SC-04**: In partner trials, at least one lead at each of the four sites completes their primary workflow without admin intervention after initial authorization and rates it easy or very easy.
- **SC-05**: All tested withdrawals prevent further affected views, downloads and deliveries from the next access attempt, including previously scheduled sends.
- **SC-06**: Across a test week, every eligible scheduled recipient receives exactly one correctly formatted copy per due occurrence, with no sends to paused or unsubscribed recipients.

## Assumptions

- Admin authorship and revocation take precedence where examples conflict. Cross-group display requires prior admin approval for the destination. Self-service creation of missing reports assumes prior destination approval of exact definitions and audiences. Without it, import fails safely. This narrows the unrestricted staging example while allowing repeat transfers without IT.
- Managers authorize external distribution by creating team subscriptions. Add a colleague applies there only. Personal links remain stable until withdrawn. Revocation governs future access and cannot recall delivered messages, downloads or copies already made.
- Weekdays mean Monday–Friday in each recipient's chosen zone regardless of creator locale. Weekly uses a selected weekday, monthly the first. Use the next valid time for a skipped local time and send once at the first occurrence of a repeated time.
- Keep List at every dashboard size. Defer chart images to v2 at earliest. Assume all plans with Data Explorer can use sharing and embeds when enabled. Automation conversion is deferred to v1.1.
- Existing group reports, private messaging, email, attachments and admin embedding settings are dependencies. No query builder, member dashboard overrides, combined live data from multiple sites, chat delivery or webhooks in v1.
- The four-week comparison, normalized manual-run measure and partner ease ratings are proposed acceptance measures. Beta targets 25 January 2027 and general availability targets 16 March 2027 with Discourse 3.7.
