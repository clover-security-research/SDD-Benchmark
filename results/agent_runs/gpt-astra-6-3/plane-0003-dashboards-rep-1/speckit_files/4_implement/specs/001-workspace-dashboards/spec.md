# Feature Specification: Custom workspace dashboards, scheduled digests and sharing

**Feature Branch**: Detached checkout, no branch created  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved Dashboards PRD revision 6, INS-2140, 2026-12-01

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build a reusable regional report (Priority: P1)

Lena replaces her Monday spreadsheet with a dashboard she and Tomasz maintain together.

**Why this priority**: Every reporting channel depends on an accurate saved report.

**Independent Test**: Build a private report from two projects with known priorities, states and completion dates. Reopen it as each collaborator.

**Acceptance Scenarios**:

1. **Given** a member with two projects, **When** she creates EMEA Ops and groups high or urgent items by state, **Then** each bar matches the corresponding filtered list across those projects.
2. **Given** an overdue total and a table of the ten oldest open items, **When** an invited editor adds a throughput line and rearranges the grid, **Then** both collaborators see the saved layout and the editor cannot change sharing.

### User Story 2 - Read and adapt a report safely (Priority: P1)

An agency shares one dashboard with clients who have different project memberships.

**Why this priority**: A shared report must preserve each client's project boundaries.

**Independent Test**: Open the same report successively as its owner and two guests with disjoint projects. Compare all outputs against each guest's visible work.

**Acceptance Scenarios**:

1. **Given** the owner has just loaded both projects, **When** a guest opens, drills into and exports a chart, **Then** totals, rows and files include only work that guest can open.
2. **Given** a viewer changes priority and starts presentation mode, **When** five minutes pass, **Then** the full-screen report refreshes with that choice and other viewers retain their defaults.
3. **Given** an APAC viewer, **When** they duplicate the report and replace projects, **Then** they own an independent private copy and EMEA Ops remains unchanged.

### User Story 3 - Email a consistent status report (Priority: P2)

Tomasz sends regional VPs the same weekly report even when they have no Plane account.

**Why this priority**: Scheduled delivery removes repeated preparation and distribution.

**Independent Test**: Schedule a report with a table for Monday at 08:00 Europe/Warsaw and inspect member and external inboxes.

**Acceptance Scenarios**:

1. **Given** three members and one external address, **When** the schedule falls due, **Then** four separate messages contain matching owner-visible numbers, images and table files, each with a personal unsubscribe link.
2. **Given** one recipient unsubscribes, **When** an editor selects Send now, **Then** only the remaining recipients receive the report and the next scheduled time stays unchanged.

### User Story 4 - Publish a reversible summary (Priority: P2)

A program lead shares progress through a bookmark and a wiki without exposing individual work.

**Why this priority**: Steering committees need access without a Plane login.

**Independent Test**: Publish a dashboard containing a chart and a table, open both formats signed out, rotate the link and disable publication.

**Acceptance Scenarios**:

1. **Given** publication is enabled, **When** a visitor opens either format, **Then** they see owner totals and a table count with no underlying rows or contact details.
2. **Given** an existing link and embed, **When** the owner rotates the link, **Then** only the new page link works and the embed remains available until publication is disabled or it expires.
3. **Given** both formats recently loaded, **When** an admin disables publication, **Then** neither format can retrieve further content.

### User Story 5 - Compare operational metrics with Plane work (Priority: P2)

A self-managed team displays private uptime data beside delivery trends.

**Why this priority**: Teams can review service health and workload together.

**Independent Test**: Use a controlled internal source with a known value, a redirect and a subsequent failure.

**Acceptance Scenarios**:

1. **Given** an unapproved internal host, **When** an editor tests it, **Then** access is refused until a workspace admin approves the destination.
2. **Given** an approved source, **When** the editor tests it and selects a numeric field, **Then** the preview supports field selection and the widget displays the expected value and unit.
3. **Given** a previous success, **When** the next refresh times out, **Then** the previous value remains visibly marked stale.

### Edge Cases

- With no accessible projects, show an empty result and no rows. Never fall back to all projects. A failed calculation must be distinguishable from zero.
- Reject a 25th widget, 51st table row setting, sixth digest or 21st external address without changing the saved report.
- On ownership transfer, recompute owner reports and project choices using the successor's rights. Suspend publication and sends if no eligible owner remains.
- A missing numeric field, oversized response or blocked redirect counts as a failed fetch. Before the first success show unavailable.
- Deleted dashboards disappear from lists and stop all future delivery, refresh and public access, including pending sends.

## Requirements *(mandatory)*

### Functional Requirements

#### Creation and access

- **FR-01** Workspace admins and members can create a named dashboard with description and emoji or icon from the Dashboards sidebar. The creator owns it. Users can list and open only dashboards available to them.
- **FR-02** Private admits owner and editors. Specific people adds selected members and guests. Workspace adds everyone including guests. All assignments and project choices stay within one workspace.
- **FR-03** Owners and workspace admins manage viewers, sharing and editors, transfer ownership to an active admin or member, and delete dashboards. Only admins and members can be editors. Administrative authority alone grants no private report viewing rights. Recheck effective rights on every request after role or membership changes.
- **FR-04** Owners and editors can update details, add, edit and remove widgets, drag and resize up to 24 widgets on a 12-column grid and save layout changes.
- **FR-05** Saved date range, priority, label and assignee filters combine with widget filters across all Plane widgets. Owners and editors can save defaults. Personal changes by any reader affect only their current view.
- **FR-06** Every authorized in-app reader, including a guest, can duplicate into a private dashboard they own. Preserve layout, defaults and every widget configuration including working external settings. Exclude sharing, schedules, public links and previous results. Apply the new owner's permissions immediately.
- **FR-07** All in-app readers can present full-screen without navigation or editing controls, refreshing every five minutes.

#### Work data and exports

- **FR-08** Offer Number, Bar, Line, Pie/Donut and Table. Tables support chosen columns, sorting and a limit of 1–50 work items.
- **FR-09** Provide pickers for one or more projects, work-item count, estimate points or cycle progress, widget filters and applicable axes or groups by state, state group, priority, assignee, label, cycle, module and created or completed date. Support overdue counts, priority thresholds and oldest-open ordering.
- **FR-10** All editors select from the owner's project memberships, including projects they cannot read themselves. Selection confers no work access.
- **FR-11** For every in-app result, intersect configured projects with the reader's current memberships and enforce item visibility, including guest restrictions. Apply this equally to reused results, presentation, details and downloads.
- **FR-12** Every in-app widget menu offers View as table, Download PNG and Download CSV. Export the current visual and underlying filtered work items with ID, title, state, assignee and due date. External exports contain only displayed measurements.
- **FR-13** In-app bar and slice selections open the matching work-item list with all current filters applied.

#### External metrics

- **FR-14** Owners and editors configure a JSON source URL, optional request header name and value, numeric JSON path, unit, optional sparkline and refresh every 5, 15 or 60 minutes. Retain successful readings for the trend.
- **FR-15** Test connection makes one immediate retrieval and displays status and the first 4 KB of the response when available, masking secrets. Preserve the configured header for editing without revealing its value or requiring re-entry for path changes.
- **FR-16** Follow permitted redirects. Apply the same destination rules on save, test, refresh and every redirect. Limit each retrieval to ten seconds and 1 MB.
- **FR-17** Permit only HTTP or HTTPS, never localhost or loopback. Keep credentials bound to the approved origin, including after duplication. Require replacement credentials for a different origin and never forward them across origins.
- **FR-18** Block private destinations unless a self-managed workspace admin lists the host or network range under Settings → Dashboards → Internal sources. Check actual destinations against current workspace approvals on each fetch.
- **FR-19** Retain the last good value with a warning badge on failure. Show the latest status and redacted response excerpt in the editor tooltip when available. Other readers see only a safe failure summary. Clear warnings on success.

#### Email reports

- **FR-20** Owners and editors can list, create, change and remove up to five digests per dashboard. Require a subject, local time, time zone, daily, weekly on chosen days or monthly on a chosen day, and at least one workspace member or external address. Allow up to 20 external addresses per digest.
- **FR-21** Send separate emails with a light-theme PNG for every widget, inline numbers and a CSV for each Table's displayed rows.
- **FR-22** Use saved defaults and the current owner's visible work for a single snapshot shared by all recipients, including external recipients. Explain this disclosure alongside recipient selection and manual sending.
- **FR-23** Check due schedules every minute. Send now immediately requests the same report for all subscribed recipients. An editor can preview by setting themselves as sole recipient.
- **FR-24** Each recipient can unsubscribe from that digest without signing in or affecting anyone else. Honor opt-outs for manual and scheduled sends, deduplicate addresses and skip inactive member selections.

#### Public access

- **FR-25** Only the owner or workspace admin can enable, disable or rotate publication. Enabling creates a unique public page at `/dashboards/<anchor>` when both instance and workspace allow it.
- **FR-26** While published, owners and editors can copy the link and iframe code for `/embed/d/<token>` for Confluence, Notion and Google Sites.
- **FR-27** Both formats show the same read-only owner aggregates with saved filters, external values and table row counts. Exclude work-item details, titles of work items, comments, contact information, source settings and diagnostics from all public content and downloads. Suppress identifying labels. Disable editing, filtering and drill-in. Public table views and PNG or CSV downloads may contain only the published aggregates.
- **FR-28** Rotation immediately invalidates the previous page link and its widget actions.
- **FR-29** Disabling publication at any level blocks the next page, embed and widget request, even for recently loaded data. Re-enabling requires fresh links and codes.
- **FR-30** Each embed expires 365 days after issue. Owners and editors may copy fresh codes while published. Reject altered or expired codes and requests for unrelated or removed widgets.

#### Operations and rollout

- **FR-31** Reuse results for at most ten minutes only for equivalent visibility, workspace, widget configuration, filters, dates and workspace time zone. Changes invalidate affected results immediately. Every ten minutes refresh saved owner views for dashboards opened through any format in the preceding seven days. Honor external intervals independently.
- **FR-32** Gate availability by workspace. Instance admins control public dashboards and external metrics separately, both enabled by default. Workspace admins set digest sender name and allow public dashboards by default. Disabling external metrics stops creation, testing and retrieval and marks existing metrics unavailable.
- **FR-33** Record creation, deletion, sharing and publication changes in workspace activity. Log each digest's identity, manual or scheduled trigger and recipient count. Track creations by workspace, weekly viewers per dashboard, weekly sends and embed loads, published proportion, median and p95 widget calculation time, result reuse rate, refresh duration and per-workspace external success rate and latency.
- **FR-34** Target design-partner Cloud beta on 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027. Start with no imported dashboards. Provide help articles on building, digests and embedding.

### Key Entities

- **Dashboard** belongs to one workspace and records its owner, identity, appearance, layout, saved filters, audience, publication and last opening.
- **Dashboard membership** assigns one editor or viewer role to a person on a dashboard.
- **Widget** belongs to one dashboard and records title, type, position, configuration, revision and authors. External widgets also track protected source settings, value history and last error.
- **Digest** ties a dashboard to a schedule, subject, recipients, opt-outs, creator and last send.
- **Publication** associates a dashboard with its current public link, active status and time-limited embed permissions.
- **Workspace dashboard settings** govern internal destinations, sender name and public sharing.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** With 300 concurrent viewers, the 95th percentile time to see all 12 widgets is under 800 ms. At Monday 09:00 peak, at least 90% of widget reads reuse valid results.
- **SC-02** A full refresh of 20,000 active Cloud dashboards finishes within five minutes. The 95th percentile embed load takes under 300 ms.
- **SC-03** In scheduled delivery tests, every subscribed destination is sent one message within two minutes of its scheduled time. All report contents match the owner snapshot.
- **SC-04** Across mixed-membership tests in both viewing orders, zero unauthorized work items contribute to in-app results and zero public outputs disclose restricted details. All revoked links and embeds fail on the next request.
- **SC-05** In acceptance sessions, at least four of five first-time report builders independently create a two-project chart, invite an editor and schedule a report. Each successful participant can explain which data an external recipient sees.

## Assumptions

- V1 presents one dashboard at a time. Defer playlists and the template gallery, use light email images for readability and retain 24 widgets for every plan including Enterprise. Exclude custom queries, cross-workspace reporting, chat delivery, threshold alerts and AI summaries.
- New dashboards begin private. Guest duplication is an explicit exception to creation eligibility. Ownership applies only to the copy and never expands project rights. A transferred dashboard retains its audience and schedules.
- The public summary goal governs shared menus. Aggregate-only downloads preserve the public chart experience. Rotation affects the page alone because embeds have a separate lifetime. Revocation overrides that lifetime. Already delivered files cannot be recalled.
- Retained headers are reusable without revealing credentials. Origin changes require a new secret to protect the original source. Diagnostic excerpts are limited to collaborators who can test connections.
- Send now follows the recipient list even for previews. Skip months missing the selected day, send once at the first occurrence of a repeated local time and use the next valid minute for a skipped time.
- Existing workspace and project memberships, Analytics visibility rules, outbound email, public hosting and customer-approved metric sources are dependencies. The usability threshold in SC-05 is a proposed acceptance benchmark.
