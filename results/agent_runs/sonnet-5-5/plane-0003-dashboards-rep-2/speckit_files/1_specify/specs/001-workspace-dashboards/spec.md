# Feature Specification: Workspace Dashboards, Scheduled Digests & Sharing

**Feature Branch**: `001-workspace-dashboards`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing (INS-2140, doc rev 6)"

## Overview

Workspace members build their own dashboards from widgets (numbers, bar/line/pie charts, work-item tables and external metrics). They co-edit them with colleagues, schedule emailed digests (including to people with no Plane account) and share them on a public page or embed them in wikis. Today, Analytics offers a fixed set of charts only.

**Governing principle for this spec**: a dashboard must never show a person more than that person is allowed to see in Plane. Where the source PRD's wording would let data reach someone who cannot otherwise see it (project names, work-item titles, secrets, internal networks), this spec resolves the conflict in favor of access control and records the decision under *Assumptions & Resolved Decisions*. Those resolutions are deliberate departures from the PRD text and should be reviewed by the PM.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build and view a dashboard (Priority: P1)

A member creates a dashboard, adds Number, Bar, Line, Pie/Donut and Table widgets on a 12-column grid, and applies dashboard filters. Everyone who opens it sees widgets computed over only the projects *they* are a member of.

**Why this priority**: Core value; every other story depends on it.

**Independent Test**: Create a dashboard with a bar widget over two projects. Open it as a member of both, as a member of one, and as a guest, and compare totals.

**Acceptance Scenarios**:

1. **Given** a member, **When** they create a dashboard and add widgets, **Then** they are the owner and the layout persists.
2. **Given** a widget over Project A and Project B, **When** a viewer who is a member of only A opens it, **Then** totals include only A and nothing reveals B's name, ID or work.
3. **Given** a guest viewer, **When** they open a workspace-shared dashboard, **Then** counts include only work the guest can already see in their projects.
4. **Given** a viewer changes date, priority, label or assignee filters, **When** they reload, **Then** the saved dashboard defaults are unchanged and other viewers are unaffected.
5. **Given** two viewers with different project access open the same dashboard in the same minute, **When** results are served, **Then** neither receives the other's numbers.
6. **Given** a dashboard with 24 widgets, **When** someone adds a 25th, **Then** it is refused with a clear message.

---

### User Story 2 - Share with people and co-edit (Priority: P1)

The owner sets access to Private, Specific people or Workspace, adds editors, and can transfer ownership. Editors manage widgets and digests. Viewers can use personal filters, presentation mode, downloads and duplicate.

**Why this priority**: Co-editing and guest access are headline partner asks.

**Independent Test**: Share with a guest, add an editor, remove both, and confirm access ends on their next request.

**Acceptance Scenarios**:

1. **Given** a dashboard shared with "Workspace", **When** a guest opens it, **Then** it loads.
2. **Given** a Private dashboard, **When** a non-editor non-admin opens its link, **Then** access is denied without revealing the dashboard exists.
3. **Given** an editor who is not a member of a project the owner uses, **When** they open the widget project picker, **Then** only projects the editor belongs to are offered, and existing widgets over other projects show as "Restricted project" placeholders that are preserved on save.
4. **Given** an editor or viewer is removed (or leaves the workspace), **When** they make their next request, **Then** access is denied.
5. **Given** the owner is demoted to guest or removed from the workspace, **When** this happens, **Then** ownership must be transferred by a workspace admin, and in the meantime public access and digests are paused.
6. **Given** presentation mode, **When** enabled, **Then** the dashboard shows full-screen without chrome and refreshes every 5 minutes; if the viewer loses access, the next refresh shows an access-denied state.

---

### User Story 3 - External metric widget (Priority: P2)

An editor adds a single-number widget read from a JSON HTTP endpoint (URL, optional secret request header, JSON path, unit, refresh interval 5/15/60 minutes), tests the connection, and sees a last-good value with a warning badge on failures.

**Why this priority**: Wanted by three of four design partners, but depends on the dashboard core.

**Independent Test**: Point a widget at a stub JSON endpoint, test, save, break the endpoint, and confirm last-good value plus badge.

**Acceptance Scenarios**:

1. **Given** a valid public endpoint and JSON path, **When** the editor runs Test connection, **Then** they see the HTTP status and the first 4 KB of the body.
2. **Given** a saved header secret, **When** anyone (including editors) loads the dashboard or widget editor, **Then** the secret value is never returned; it appears masked and is replaced only if the editor enters a new value. Editors can change URL or JSON path while keeping the stored secret.
3. **Given** the URL or any redirect hop resolves to a loopback, link-local, cloud-metadata, private or otherwise internal address that is not in the workspace's Internal sources, **When** a fetch or test runs, **Then** it is refused.
4. **Given** a workspace admin added `10.20.0.0/16` as an Internal source, **When** a widget fetches `10.20.4.5`, **Then** it succeeds; cloud-metadata and loopback addresses remain blocked even if listed.
5. **Given** a failing fetch, **When** a viewer opens the dashboard, **Then** they see the last good value and a warning badge with a generic "source unavailable" message; only editors see the status and response excerpt.
6. **Given** the instance admin disabled external metric widgets, **When** anyone opens a dashboard, **Then** those widgets show a disabled state and perform no fetches.

---

### User Story 4 - Scheduled digests (Priority: P2)

Owners and editors configure up to 5 digests per dashboard (daily, weekly on chosen days, or monthly on a day; time and timezone; subject; member recipients plus up to 20 external addresses), use Send now, and every recipient gets an unsubscribe link.

**Why this priority**: Reaches stakeholders who never log in.

**Independent Test**: Schedule a digest for one member and one external address, use Send now, and compare the two emails.

**Acceptance Scenarios**:

1. **Given** a digest, **When** it is due, **Then** one email per recipient is sent within 2 minutes, each containing a PNG per widget, inline numbers and a CSV attachment per Table widget (where allowed below).
2. **Given** a member recipient, **When** the email is built, **Then** the content is limited to what that member may see.
3. **Given** an external recipient, **When** the email is built, **Then** it contains charts and totals only, no work-item titles, rows, CSVs or people's contact details, and covers only projects that both the dashboard owner and the digest's author belong to.
4. **Given** a recipient clicks Unsubscribe, **When** the next digest runs, **Then** they are skipped, and the link works without login and cannot be used for any other recipient or digest.
5. **Given** a sixth digest or a 21st external address, **When** saved, **Then** it is refused.
6. **Given** Send now, **When** clicked repeatedly, **Then** it is rate-limited and recorded as a manual trigger.

---

### User Story 5 - Public page and embeds (Priority: P2)

The owner or a workspace admin turns on Public access, creating an unguessable public page. Owners and editors copy the link and embed code. Rotating the link or turning access off revokes it.

**Why this priority**: Needed by Brightwater; carries the highest data-exposure risk, so revocation matters as much as creation.

**Independent Test**: Enable public access, load the page and an embed, then turn it off and rotate; confirm both stop working.

**Acceptance Scenarios**:

1. **Given** public access is on, **When** an anonymous visitor opens the page or embed, **Then** they see read-only widgets using charts and totals only: no work-item titles, comments, rows, CSV export, drill-in, filters, editing, or people's contact details or identities. Table widgets show only a row count.
2. **Given** public access is turned off, **When** anyone loads the old page or any embed, **Then** it stops working within 1 minute.
3. **Given** Rotate link, **When** done, **Then** the old public link and all previously issued embed codes stop working within 1 minute, and new ones are issued.
4. **Given** the instance admin or workspace admin disables public dashboards, **When** a visitor loads an existing page or embed, **Then** it is refused.
5. **Given** a public widget with an external metric, **When** rendered, **Then** only the value and sparkline appear, never the URL, header or errors.
6. **Given** an embed code is minted, **When** it reaches 365 days, **Then** it expires; editors can mint a fresh one at any time.

---

### User Story 6 - Duplicate a dashboard (Priority: P3)

Any viewer duplicates a dashboard; the copy is owned by them.

**Independent Test**: Duplicate as a viewer who lacks access to some projects and one external widget with a secret.

**Acceptance Scenarios**:

1. **Given** a viewer duplicates, **When** the copy is created, **Then** it is private, owned by them, with all widgets, layout and saved filters.
2. **Given** the source has an external widget with a secret header, **When** a non-owner non-editor duplicates, **Then** the copy keeps URL, JSON path, unit and interval but not the secret; the widget shows "credentials required".
3. **Given** widgets over projects the duplicator is not a member of, **When** copied, **Then** those projects are dropped from the copy, and their names are never shown.
4. **Given** digests, public access and sharing, **When** duplicated, **Then** none are copied.

---

### Edge Cases

- A widget's project is archived or deleted: the widget shows an empty or removed-project state, and does not fail the whole dashboard.
- Every project in a widget is hidden from the viewer: the widget shows "no data", not zero, and not an error revealing the project.
- JSON path matches nothing or a non-numeric value: counted as a fetch failure.
- External endpoint redirects to an internal address, redirects endlessly, exceeds 10 s or exceeds 1 MB: refused or failed safely.
- A hostname resolves to different addresses between validation and fetch: the address actually connected to is the one checked.
- Concurrent editors save the same widget: later save conflicts are surfaced, not silently lost.
- The owner is a member of no projects: widgets show no data; the editor is told why.
- Timezone daylight-saving shifts for digests: a digest fires once per scheduled local time.
- A widget's configuration changes: older cached results are never shown.
- Dashboard deleted: its public page, embeds and digests stop.

## Requirements *(mandatory)*

### Functional Requirements

**Dashboards and access**

- **FR-001**: Workspace admins and members MUST be able to create dashboards (name, description, emoji/icon); the creator becomes owner. Guests MUST NOT create dashboards.
- **FR-002**: Owner or workspace admin MUST be able to transfer ownership to a workspace admin or member.
- **FR-003**: Sharing MUST support Private (owner and editors), Specific people (members and guests) and Workspace (all members including guests).
- **FR-004**: The owner and workspace admins MUST be able to add and remove editors (admins and members only) and viewers.
- **FR-005**: Access changes (removal from dashboard or workspace) MUST take effect on the person's next request, including presentation-mode refreshes and cached results.
- **FR-006**: The dashboard list MUST show only dashboards the user may view, and unauthorized dashboards MUST be indistinguishable from nonexistent ones.
- **FR-007**: The layout MUST be a 12-column grid with draggable, resizable widgets, at most 24 per dashboard.
- **FR-008**: Dashboard filters (date range, priority, label, assignee) MUST apply to all Plane-data widgets; viewer changes are personal and never saved. Owners and editors can set saved defaults.
- **FR-009**: Presentation mode MUST show the dashboard full-screen with no chrome and auto-refresh every 5 minutes.
- **FR-010**: Duplicate MUST behave as in User Story 6 and be available to anyone who can view.
- **FR-011**: Deleting a dashboard MUST be limited to the owner or a workspace admin, and MUST end all its public access and digests.

**Plane-data widgets**

- **FR-012**: Widget types MUST be Number, Bar, Line, Pie/Donut and Table (up to 50 work items, chosen columns).
- **FR-013**: Each widget MUST allow one or more projects, a measure (work-item count, estimate points, cycle progress), a group-by/x-axis (state, state group, priority, assignee, label, cycle, module, created/completed date) and widget-level filters.
- **FR-014**: The project picker MUST offer only projects the person editing is a member of. The widget definition MUST NOT disclose names or IDs of projects the viewer or editor cannot access.
- **FR-015**: Every Plane-data widget, in every context (dashboard, presentation, CSV, drill-in, digest to a member), MUST be computed over the widget's projects narrowed to those the *viewing person* belongs to, applying the same work-item visibility rules as workspace Analytics (including guest rules).
- **FR-016**: Results for different visibility scopes MUST be kept separate: a result computed for one scope MUST NOT be served to a person whose scope differs. People with identical scope MAY share results.
- **FR-017**: Each widget MUST have a ⋯ menu with View as table, Download PNG and Download CSV (ID, title, state, assignee, due date), containing only data the viewer may see. In public pages and embeds, the menu MUST offer no CSV and no row-level table.
- **FR-018**: Clicking a bar or slice MUST open a filtered work-item list in the app (in-app only), limited to what the viewer may see.

**External metric widget**

- **FR-019**: The External metric widget MUST show a single number with optional sparkline from a JSON endpoint, configured with URL, optional header (name and value), JSON path, unit and refresh interval (5, 15 or 60 minutes).
- **FR-020**: Header values MUST be write-only: never returned to any user, shown on public pages, copied by duplicate (except by the owner of the same widget through normal editing), included in logs, activity feed or error messages.
- **FR-021**: Test connection MUST be available to owners and editors, show HTTP status and the first 4 KB of the body, and be rate-limited. When no new header value is entered, the stored one is used.
- **FR-022**: URLs MUST be validated on save (http/https only, no localhost) *and* re-validated at every fetch, test and redirect hop against the destination actually connected to. Redirects MUST be followed, to a limited number of hops.
- **FR-023**: Destinations in loopback, link-local, cloud-metadata and private ranges MUST be refused unless they fall within the workspace's Internal sources; loopback, link-local and cloud-metadata addresses MUST be refused even then. Workspace admins manage Internal sources.
- **FR-024**: Fetches MUST use a 10 s timeout and a 1 MB response cap.
- **FR-025**: On failure, the widget MUST show its last good value with a warning badge. Editors see the status and response excerpt; viewers see a generic message.
- **FR-026**: Fetches MUST follow the widget's refresh interval, and only for dashboards that were recently opened.

**Digests**

- **FR-027**: Owners and editors MUST be able to create up to 5 digests per dashboard with frequency, time, timezone, subject and recipients (members plus up to 20 external addresses, which MUST be validated).
- **FR-028**: Digest emails MUST contain a PNG per widget, numbers inline, and a CSV per Table widget, subject to FR-029 and FR-030. PNGs use light mode.
- **FR-029**: Member recipients MUST receive content computed for that member's own visibility. A member who lost access to the dashboard MUST be skipped.
- **FR-030**: External recipients MUST receive charts and totals only, covering only projects both the dashboard owner and the digest's author are members of. No Table rows, CSVs, work-item titles or people's contact details.
- **FR-031**: Each email MUST carry a per-recipient unsubscribe link, valid without login and scoped to that recipient and digest.
- **FR-032**: Send now MUST send immediately, trigger "manual", be rate-limited, and be limited to owners and editors.
- **FR-033**: Scheduled digests MUST be sent within 2 minutes of the scheduled time, once per occurrence.
- **FR-034**: Digest sends MUST be logged with digest, trigger and recipient count.

**Public page and embeds**

- **FR-035**: The owner or a workspace admin MUST be able to turn Public access on or off and rotate the link; Public access creates an unguessable page address.
- **FR-036**: Owners and editors MUST be able to copy the public link and embed code while Public access is on.
- **FR-037**: Public pages and embeds MUST be read-only and show only aggregated charts and totals. Nothing in them may include work-item titles, descriptions, comments, people's contact details or identities (assignee groupings are anonymized), project names the owner has not chosen to expose, external URLs, headers or errors. Table widgets show only a row count.
- **FR-038**: Turning access off, rotating the link, deleting the dashboard, disabling public dashboards for the workspace or instance, or the owner losing eligibility MUST stop the public page and all embeds within 1 minute.
- **FR-039**: Embed codes MUST expire after 365 days, and editors can mint fresh ones at any time.
- **FR-040**: Public and embed responses MUST NOT expose the owner's internal identifiers or settings beyond what the read-only rendering needs.
- **FR-041**: Public and embed endpoints MUST be rate-limited.

**Administration, rollout and observability**

- **FR-042**: A workspace-level `dashboards` feature flag MUST gate all of the above. Instance admins MUST be able to disable public dashboards and external metric widgets (default on). Workspace admins MUST be able to disable public dashboards for their workspace (default on), set Internal sources and set the digest sender name.
- **FR-043**: Dashboard created/deleted, sharing changes, ownership transfer, public access toggles, link rotation, embed code minting and digest configuration changes MUST appear in the workspace activity feed.
- **FR-044**: The system MUST record adoption, performance, cache-effectiveness and external-fetch metrics as listed in Success Criteria.
- **FR-045**: A "Dashboards" item MUST appear in the workspace sidebar when the flag is on, and the existing empty state MUST lead to creation.
- **FR-046**: All user-facing strings MUST be localized in every supported language.

### Key Entities

- **Dashboard**: Named board with owner, access level, layout, saved default filters, public-access state and last-opened time.
- **Dashboard Member**: A person's role on a dashboard (editor or viewer).
- **Widget**: A typed tile with configuration, version, position and (for external metrics) last value, history and last error. Secret header values are held separately from what is shown.
- **Digest**: Schedule, subject, member and external recipients, last-sent time, author, and per-recipient unsubscribe state.
- **Public Share**: Public page address plus embed codes, each revocable.
- **Workspace Dashboard Settings**: Internal sources, digest sender name, allow-public flag.
- **Cached Widget Result**: Short-lived computed series, keyed by widget version, filters and visibility scope.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A member can build a dashboard with four widgets in under 10 minutes on first use.
- **SC-002**: A 12-widget dashboard loads in under 800 ms for 95% of loads with 300 people opening it in the same minute.
- **SC-003**: At least 90% of widget loads at the Monday 09:00 peak are served without recomputation.
- **SC-004**: In authorization testing across all personas, 0 cases show data, project names, titles, secrets or contact details to someone who could not already see them in Plane.
- **SC-005**: 100% of public pages and embeds contain no work-item titles, comments, rows, contact details or external-source secrets.
- **SC-006**: Public pages and embeds stop loading within 1 minute of access being turned off, rotated or the dashboard being deleted, 100% of the time.
- **SC-007**: Embed page loads complete in under 300 ms for 95% of loads.
- **SC-008**: Scheduled digests arrive within 2 minutes of their time for 99% of sends.
- **SC-009**: Refreshing all recently opened dashboards (20,000 on Cloud) completes within 5 minutes.
- **SC-010**: Access removal is effective on the person's next request in 100% of tested cases.
- **SC-011**: Fetches to internal, loopback or metadata addresses not allowed by Internal sources are blocked in 100% of tests, including via redirects and hostname changes.
- **SC-012**: Support tickets mentioning dashboards, custom charts or reports fall by 30% within two quarters of GA.

## Assumptions & Resolved Decisions

The following resolve conflicts or gaps in the PRD without a PM available; each is a decision for review.

1. **Digests (PRD FR-22 overridden)**: The PRD renders every digest "as the owner" for all recipients. That would let an editor who cannot see a project mail the owner's private data to any external address, contradicting the goal that dashboards respect project visibility. Decision: members get their own view; external recipients get an aggregate-only view limited to projects the owner and the digest author both belong to (FR-029, FR-030).
2. **Public pages and embeds (PRD FR-27 refined)**: They still render from the owner's scope since there is no viewer, but only aggregates are shown, with no CSV, rows or people identities. The PRD's "download CSV per widget frame" for public visitors is dropped.
3. **Project picker (PRD FR-10 overridden)**: The picker uses the editor's own memberships rather than the owner's, to avoid disclosing project names. Hidden projects remain as placeholders.
4. **Cache isolation (PRD §8.5 refined)**: The PRD's cache key ignores the viewer's visibility, which would serve one person's result to another. Results are separated by visibility scope (FR-016); the 90% hit-rate target relies on many viewers sharing a scope.
5. **Secrets**: The PRD returns full widget configuration to all viewers and pre-fills the header in the editor, and duplicates it. Decision: write-only secrets (FR-020), masked in the editor, not duplicated for non-owners.
6. **External fetching (PRD FR-16/17/18 hardened)**: Validation on save alone is insufficient. Decision: validate at connection time on every hop and resolved address (FR-022, FR-023), and the response excerpt and Test connection body are shown to editors only.
7. **Embed revocation (PRD §7.6 refined)**: A 365-day token that is never re-checked cannot be revoked. Decision: revocation must take effect within 1 minute (FR-038) and rotating the link invalidates earlier embed codes. How this is met without per-load database queries is a planning matter.
8. **Public assignee grouping**: Display names count as people identities, so public/embed charts anonymize assignee categories ("Assignee 1…").
9. **Ownership and eligibility**: Owners and editors must be admins or members. If the owner ceases to be eligible, public access and digests pause until a new owner is set.
10. **Open questions from the PRD**: Playlists are v2; digest PNGs use light mode; no template gallery at GA; 24-widget limit applies to all plans. Digest rate limits and the 1-minute revocation window are chosen defaults.
11. **Scope**: English plus all existing locales; email only; no alerting, no custom queries, no cross-workspace dashboards, no AI summaries.
12. **Dependencies**: Existing analytics filtering rules, published-board anchors, email delivery, background scheduling, the feature-flag system and the workspace activity feed are reused; the Space app hosts public pages.
