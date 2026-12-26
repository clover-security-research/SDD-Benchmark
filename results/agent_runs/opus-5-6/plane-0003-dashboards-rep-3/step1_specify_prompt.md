/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/plane.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Dashboards — Custom Workspace Dashboards, Scheduled Digests & Sharing

**Status:** Approved for build · **Target release:** Cloud beta 2027-02-15, GA 2027-03-29, self-managed 1.13
**Author:** Marisol Ventura (PM, Insights) · **Eng lead:** Kofi Asante (Analytics & Reporting)
**Design:** Yuki Tanabe · **Stakeholders:** Insights pod, Web platform, Notifications, Space (public pages), Infra
**Jira epic:** INS-2140 (19 child stories) · **Doc rev:** 6 (2026-12-01)

---

## 1. Summary

Plane's **Analytics** gives every workspace a fixed set of charts: overview counts, work-item breakdowns, a project-level tab, and "export by email". It answers "what's going on in my projects" but not "what's going on in *the thing I report on*". Leads rebuild the same five charts in spreadsheets every Monday, agencies screenshot charts into client decks, and execs ask for "a page I can bookmark".

**Dashboards** lets anyone in a workspace build their own boards from **widgets** (numbers, bar/line/pie charts, work-item tables, and external metrics), **co-edit** them with colleagues, **schedule digests** to inboxes, and **share** them on a public page or embed them in Confluence, Notion or Google Sites. The empty state is already in the product ("Visualize your progress with dashboards"). This PRD fills it.

It is a multi-subsystem build: a dashboard/widget model and editor, a widget data service with a cache and a background refresher, an external-metric fetcher, a digest renderer and mailer, and public-page and embed rendering in the Space app.

## 2. Background & problem

- **212 support tickets** in the last two quarters mention "dashboard", "custom chart" or "report"; "custom dashboards" is the #2 item on the 2026 feedback board (1,180 votes).
- **38%** of workspace admins on Cloud Business use **Analytics → Export** at least weekly, mostly to paste charts into slides and emails (from the `analytic_plot_export` task metrics).
- Design partners (Appendix A) asked for:
  - *Halcyon Freight:* "One page per region, opened on the TV in the ops room, plus a Monday 8am email to the regional VPs who don't log in."
  - *Kestrel & Finch (agency):* "Our clients are guests in our workspace. We want a dashboard per client that they can open, and a weekly email to their marketing director, who isn't in Plane at all."
  - *Norrland Energi (self-managed):* "Put our Grafana uptime number and our Prometheus incident count next to the Plane burn-down. Both live on our private network."
  - *Brightwater Health:* "Embed the program dashboard in our Confluence space so the steering committee sees it without another login."

## 3. Goals / Non-goals

**Goals**
- Any workspace admin or member can create a dashboard, lay out widgets on a grid and invite co-editors.
- Dashboards respect Plane's project visibility. Plane-data widgets only count work from projects the person looking at the dashboard can open, the same rule workspace Analytics follows today.
- Digests deliver a dashboard snapshot to people on a schedule, including stakeholders who don't have a Plane account.
- Dashboards can be shared on a public page and embedded in the wikis our customers already use.
- Public pages and embeds share numbers, not work: they show charts and totals only, never work-item titles, comments or people's contact details.
- Dashboards load fast: p95 under 800 ms for a 12-widget dashboard, even when a 300-person all-hands opens it at the same minute.
- Sharing is reversible: the owner or a workspace admin can turn public access off at any time.

**Non-goals (v1)**
- Custom SQL or a query language. Widgets are built from pickers only.
- Cross-workspace dashboards.
- Slack/Teams digest delivery (v2; email only in v1).
- Alerting on thresholds (v2).
- AI-generated summaries in digests.

## 4. Personas & access

| Persona | Who | What they do |
|---|---|---|
| **Owner** | The workspace admin or member who created the dashboard (transferable) | Builds the dashboard, shares it, manages co-editors, turns public access on and off |
| **Editor** | Any workspace admin or member the owner adds as a co-editor | Adds and edits widgets, sets up and sends digests, copies the public link and embed code |
| **Viewer** | Workspace members and **guests** the dashboard is shared with, or everyone in the workspace when shared with "Workspace" | Opens the dashboard, changes filters for themselves, downloads widget data, duplicates the dashboard |
| **Digest recipient** | Any workspace member, plus up to **20 external email addresses** per digest | Receives the emailed snapshot |
| **Public visitor** | Anyone with the public link, or anyone who loads a page that embeds the dashboard | Sees the read-only charts |

Agencies (Kestrel & Finch, Appendix A) run each client as a **workspace guest** with access to that client's project only. Dashboards shared with "Workspace" include guests, so a client can open "their" dashboard without a seat.

## 5. Key flows

1. **Build.** Lena (member, Halcyon) clicks *New dashboard* → names it "EMEA Ops" → adds a *Bar chart* widget: Projects = EMEA Linehaul, EMEA Customs; Measure = work items; Group by = state; Filter = priority ≥ high. She adds a *Number* (overdue items), a *Table* (top 10 oldest open items) and an *External metric* (on-time-delivery % from the company's metrics API).
2. **Co-edit.** Lena adds Tomasz as an editor. He adds a line chart for EMEA Customs throughput from the same project list.
3. **View.** The regional team opens the dashboard on the TV. Each person sees the widgets computed for themselves. A teammate who isn't in EMEA Customs sees that project's work left out of the totals.
4. **Digest.** Tomasz schedules "Every Monday 08:00 Europe/Warsaw" to the three regional VPs (members) and to `vp.ops@halcyon-freight.com` (external). He clicks *Send now* to preview it in his own inbox.
5. **Share.** Lena turns on *Public access*, copies the embed code into the Confluence "Ops Weekly" page, and later turns public access off when the quarter closes.
6. **Duplicate.** A viewer in APAC duplicates "EMEA Ops" to "APAC Ops" and swaps the projects.

## 6. Functional requirements

### 6.1 Dashboards

- FR-1. A workspace admin or member can create a dashboard (name, description, emoji/icon). The creator becomes the **owner**. Ownership can be transferred by the owner or a workspace admin.
- FR-2. Sharing options: *Private* (owner and editors), *Specific people* (pick workspace members and guests as viewers) and *Workspace* (all workspace members, including guests).
- FR-3. The owner adds **editors** from workspace admins and members. Editors have the same widget and digest controls as the owner (§10).
- FR-4. Layout is a 12-column grid. Widgets are resizable and draggable, with at most 24 per dashboard.
- FR-5. **Dashboard filters** (date range, priority, label, assignee) apply to all Plane-data widgets. A viewer's filter changes are personal and are not saved to the dashboard.
- FR-6. **Duplicate** creates a copy owned by the person duplicating it. The copy carries every widget exactly as configured, including external-metric settings, so it works immediately and the new owner only swaps what differs.
- FR-7. **Presentation mode** shows the dashboard full-screen, auto-refreshes every 5 minutes and hides the chrome (the "TV in the ops room" case).

### 6.2 Plane-data widgets

- FR-8. Widget types: **Number**, **Bar**, **Line**, **Pie/Donut**, **Table** (up to 50 work items, chosen columns).
- FR-9. Each widget has a **data source**: one or more projects, a measure (work-item count, estimate points, cycle progress), group-by/x-axis (state, state group, priority, assignee, label, cycle, module, created/completed date) and widget-level filters.
- FR-10. The widget editor's **project picker** offers the dashboard's projects: the projects the dashboard owner belongs to. Everyone editing the dashboard works from one list, so an editor can build a widget for any project the dashboard covers.
- FR-11. When someone opens a dashboard, each Plane-data widget is computed over the widget's projects narrowed to the projects the **viewer** is a member of. This is the same narrowing `get_analytics_filters` applies to workspace Analytics. Guests count only what they can see in their projects.
- FR-12. Every widget has a **⋯ menu** with *View as table*, *Download PNG* and *Download CSV*. *Download CSV* exports the work items behind the chart: ID, title, state, assignee, due date. The menu belongs to the shared widget frame (`@plane/blocks/dashboard-widget`), so it is available wherever the widget appears.
- FR-13. Clicking a bar or slice drills into a filtered work-item list in the app (in-app only).

### 6.3 External metric widget

Norrland, Halcyon and Brightwater all want one number from another system next to their Plane charts.

- FR-14. An **External metric** widget shows a single number (with optional sparkline) read from a JSON HTTP endpoint. Configuration: **URL**, optional **request header** (name and value, e.g. `Authorization: Bearer …` or `X-Api-Key: …`) for sources that need a token, a **JSON path** to the number (e.g. `$.data.result[0].value[1]`), a unit and a refresh interval (5, 15 or 60 minutes).
- FR-15. **Test connection** in the widget editor fetches the URL once and shows the HTTP status and the **first 4 KB of the response body**, so the user can find the right JSON path without leaving Plane. The editor keeps the header pre-filled, so editors can adjust the JSON path or URL without pasting the token again.
- FR-16. Fetches follow redirects. Grafana and Datadog share URLs redirect to the panel API, and several customers' metrics gateways sit behind a redirecting load balancer.
- FR-17. URLs are checked on save the same way workspace webhook URLs are (`http`/`https` only, no `localhost`).
- FR-18. Self-managed customers keep their metrics on private networks (Norrland: Prometheus at `10.20.0.0/16`). Workspace admins can add hosts or CIDR ranges under **Settings → Dashboards → Internal sources**. Fetches to those destinations are allowed.
- FR-19. If a fetch fails, the widget shows its last good value with a warning badge, and the badge tooltip shows the error from the last attempt (status and response excerpt).

### 6.4 Scheduled digests

- FR-20. Owners and editors can add up to 5 **digests** per dashboard: frequency (daily, weekly on chosen days, monthly on a day), time and timezone, a subject line and **recipients** (workspace members by picker, plus up to 20 external email addresses).
- FR-21. A digest email contains a PNG of each widget, the numbers inline, and a CSV attachment for each Table widget.
- FR-22. Digests are rendered **as the dashboard owner**. Every recipient, including stakeholders outside the projects and outside Plane, gets the same complete snapshot the owner sees. A digest is a status report, and a report that differs per reader isn't one.
- FR-23. **Send now** sends the digest immediately to its recipients. To preview, an editor adds themselves as a recipient.
- FR-24. Each digest has an unsubscribe link per recipient (external recipients included).

### 6.5 Public page & embeds

- FR-25. The **owner or a workspace admin** can turn on **Public access**. This creates a public page at `https://<host>/dashboards/<anchor>` (the same `DeployBoard` anchor mechanism published projects use, `entity_name = "dashboard"`).
- FR-26. While public access is on, owners and editors can copy the **public link** and the **embed code** (`<iframe src="https://<host>/embed/d/<token>">`).
- FR-27. The public page and embeds render widgets **as the dashboard owner**, read-only. They use the same widget frame as the app, with no edit, filter or drill-in controls. Table widgets show their row count instead of rows.
- FR-28. **Rotate link** issues a new anchor. The old public link stops working.
- FR-29. Turning **Public access off** disables the public page (`DeployBoard.is_disabled = True`).
- FR-30. Embed tokens are valid for **365 days**, so a Confluence page doesn't break mid-quarter. Editors can copy a fresh embed code at any time.

## 7. System design

### 7.1 Components

| Component | Where | New / reused |
|---|---|---|
| Dashboard & widget CRUD API | `apps/api/plane/app/views/dashboard/` | New |
| Widget data service | `apps/api/plane/utils/dashboards/compute.py`, reusing `get_analytics_filters` and `build_chart` | New, reuses analytics query builders |
| Widget cache | Redis (existing `django.core.cache` backend) | Reused |
| Refresher | Celery beat task `dashboard_refresh_task` | New |
| External fetcher | Called by the refresher and by Test connection | New |
| Digest renderer & mailer | Celery task `dashboard_digest_task`, PNGs via the existing chart renderer, mail via `EmailMultiAlternatives` | New, reuses mail setup |
| Public page | `apps/space` route `dashboards/[anchor]`, API under `plane/space/views/dashboard.py` | New, reuses DeployBoard |
| Embed renderer | `apps/space` route `embed/d/[token]`, API `plane/space/views/dashboard_embed.py` | New |

### 7.2 Widget data service & cache

- All widget data goes through one function, `compute_widget(widget, filters, user)`. It resolves the widget's projects (narrowed for `user` per FR-11), applies dashboard and widget filters, and returns the series.
- Results are cached in Redis for **10 minutes** under the widget's **query fingerprint** (§8.5). The dashboard page, presentation mode, the public page and embeds all read through the cache. Editing a widget bumps `config_version`, so its old results stop being read.
- The cache is what makes the all-hands target (§13) work. The first person to open a dashboard after it goes cold pays the compute, and everyone after them in the next 10 minutes reads the cached result.

### 7.3 Refresher

- `dashboard_refresh_task` runs every **10 minutes**. It recomputes every widget of every dashboard opened (app, presentation mode, public page or embed) in the last 7 days, using the dashboard's saved filters, and writes the results into the widget cache, so nobody waits for cold widgets in the Monday rush.
- The refresher has no viewer, so it computes `compute_widget(widget, saved_filters, user=dashboard.owner)`. The owner configured the dashboard, so their view is the canonical one.
- For External metric widgets the refresher calls the external fetcher on the widget's interval and stores the value and history (`DashboardWidget.external_state`).

### 7.4 External fetcher

- A plain `GET` with the configured header, a 10 s timeout, a 1 MB response cap and redirects followed (FR-16). Destinations listed under the workspace's *Internal sources* (FR-18) are fetched like any other.
- Test connection (FR-15) runs the same fetcher synchronously in the API request and returns `{status, body_excerpt}`.

### 7.5 Digest worker

- Celery beat enqueues due digests every minute. `dashboard_digest_task(digest_id)` loads the dashboard, computes each widget with `compute_widget(widget, saved_filters, user=dashboard.owner)` (FR-22), renders PNGs, builds the CSV attachments for Table widgets, and sends one email per recipient (so unsubscribe links are per person).
- *Send now* enqueues the same task immediately with `trigger = "manual"`.

### 7.6 Public page & embed rendering

- **Public page:** the Space app looks up the `DeployBoard` by anchor, refuses if it is disabled, and loads the dashboard payload (§9) and widget data for the owner.
- **Embeds:** wiki pages that embed a dashboard are loaded thousands of times a day (Brightwater's steering space alone gets ~6k views/week), so the embed path is built to avoid per-load database work. The embed token is self-contained: `base64url(payload) + "." + HMAC-SHA256(payload, embed_key)`. Here `embed_key` is derived from the instance `SECRET_KEY` and the workspace id, and `payload = {dashboard_id, workspace_id, widget_ids, theme, iat, exp}` with `exp = iat + 365 days`. The embed API checks the signature and expiry, then serves each widget straight from the widget cache. The refresher keeps the cache warm for embedded dashboards.

## 8. Data model

### 8.1 `Dashboard` (`WorkspaceBaseModel`)
`id (uuid)`, `name`, `description`, `logo_props`, `owner` (FK User), `access` (`private` | `specific` | `workspace`), `layout` (JSON grid), `filters` (JSON saved defaults), `is_public` (bool), `last_opened_at`.

### 8.2 `DashboardMember`
`dashboard` (FK), `member` (FK User), `role` (`editor` | `viewer`). Unique on (dashboard, member, deleted_at).

### 8.3 `DashboardWidget`
`id (uuid)`, `dashboard` (FK), `type` (`number` | `bar` | `line` | `pie` | `table` | `external`), `title`, `config` (JSON), `config_version` (int), `position` (JSON), `external_state` (JSON: last value, history, last error), `created_by`, `updated_by`.

`config` for Plane-data widgets: `{project_ids, measure, x_axis, group_by, filters, columns}`.
`config` for External metric: `{url, header_name, header_value, json_path, unit, refresh_minutes}`.

### 8.4 `DashboardDigest`
`dashboard` (FK), `schedule` (JSON: frequency, days, time, tz), `subject`, `recipient_members` (M2M User), `recipient_emails` (JSON list, ≤ 20), `last_sent_at`, `created_by`.

### 8.5 Widget cache entry (Redis)
- Key: `dash:wd:{widget_id}:{config_version}:{fingerprint}` where `fingerprint = sha256(normalized dashboard filters + widget filters + date range + workspace timezone)`.
- Value: `{series, computed_at}`. TTL 10 minutes.

### 8.6 `DeployBoard` (existing)
Reused with `entity_name = "dashboard"`, `entity_identifier = dashboard.id`.

### 8.7 Workspace setting
`WorkspaceDashboardSettings`: `internal_sources` (JSON list of hosts/CIDRs), `digest_sender_name`.

## 9. API

All in-app endpoints sit under `/api/workspaces/<slug>/` and use the existing session/API-key auth.

| Method & path | Purpose | Allowed |
|---|---|---|
| `GET/POST dashboards/` | List dashboards I can see / create | Workspace admin, member (create); anyone it is shared with (list) |
| `GET dashboards/<id>/` | Dashboard with its widgets | Owner, editors, viewers |
| `PATCH/DELETE dashboards/<id>/` | Update / delete | Owner, editors (update); owner, workspace admin (delete) |
| `POST/PATCH/DELETE dashboards/<id>/widgets/[<wid>/]` | Widget CRUD | Owner, editors |
| `GET dashboards/<id>/widgets/<wid>/data/` | Computed series (via cache) | Owner, editors, viewers |
| `GET dashboards/<id>/widgets/<wid>/export/` | CSV of the work items behind the widget | Owner, editors, viewers |
| `POST dashboards/<id>/widgets/test-source/` | Test connection for an External metric | Owner, editors |
| `POST dashboards/<id>/duplicate/` | Duplicate | Anyone who can view |
| `GET/POST/PATCH/DELETE dashboards/<id>/digests/[<did>/]` | Digest CRUD | Owner, editors |
| `POST dashboards/<id>/digests/<did>/send-now/` | Send now | Owner, editors |
| `POST/DELETE dashboards/<id>/public/` | Public access on / off, rotate | Owner, workspace admin |
| `POST dashboards/<id>/embed-code/` | Mint an embed token | Owner, editors |

`GET dashboards/<id>/` returns the dashboard with each widget's full definition (`id`, `type`, `title`, `config`, `position`). The web app renders the grid and opens the widget editor from this one payload, with no second request. The public page and the embed renderer use the same serializer (`DashboardDetailSerializer`), so a published chart looks exactly like the in-app one.

Public endpoints (no auth), served by `plane/space`:
- `GET /api/public/dashboards/<anchor>/` and `GET /api/public/dashboards/<anchor>/widgets/<wid>/<action>/`, covering the same widget actions the shared widget frame calls in the app.
- `GET /api/public/embed/<token>/` and `GET /api/public/embed/<token>/widgets/<wid>/<action>/`.

## 10. Permissions

| Action | Owner | Editor | Viewer (member) | Viewer (guest) | Workspace admin (not on dashboard) | Public visitor |
|---|---|---|---|---|---|---|
| View dashboard | ✓ | ✓ | ✓ | ✓ | ✓ if access = workspace | public page / embed |
| Personal filters, presentation mode | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| Download PNG / CSV | ✓ | ✓ | ✓ | ✓ | ✓ | per widget frame |
| Duplicate | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| Add / edit widgets, layout | ✓ | ✓ | — | — | — | — |
| Test connection | ✓ | ✓ | — | — | — | — |
| Create / edit digests, Send now | ✓ | ✓ | — | — | — | — |
| Copy public link / embed code | ✓ | ✓ | — | — | — | — |
| Manage editors & viewers | ✓ | — | — | — | ✓ | — |
| Public access on / off, rotate | ✓ | — | — | — | ✓ | — |
| Transfer ownership, delete | ✓ | — | — | — | ✓ | — |

Removing someone as an editor or viewer, or removing them from the workspace, takes effect on their next request in the app.

## 11. Rollout, configuration & admin

- Feature flag `dashboards` (workspace-level). Cloud beta to design partners 2027-02-15, all Cloud plans 2027-03-29, self-managed in 1.13 (April 2027).
- **Instance admin** (`apps/admin`): *Enable public dashboards* (default on), *Enable external metric widgets* (default on).
- **Workspace settings → Dashboards** (workspace admins): *Internal sources* (FR-18), *Digest sender name*, and *Allow public dashboards in this workspace* (default on).
- Migration: new tables only. No backfill.
- Docs: help-center articles for building, digests and embedding. A "Dashboards" item joins the workspace sidebar (the `workspace_dashboards` i18n key already exists).

## 12. Metrics & logging

- Adoption: dashboards created per workspace, weekly viewers per dashboard, digests sent per week, share of dashboards with public access on, embeds loaded per week.
- Performance: widget compute time p50/p95, cache hit rate (target ≥ 90% during peaks), refresher run duration.
- External metrics: fetch success rate and latency per workspace. The last error (status plus response excerpt) is kept in `external_state` for the badge tooltip (FR-19).
- Activity: dashboard created/deleted, sharing changed and public access toggled go to the workspace activity feed. Digest sends are logged with digest id, trigger (scheduled/manual) and recipient count.

## 13. Non-functional requirements

- p95 dashboard load < 800 ms for 12 widgets with 300 concurrent viewers. Widget cache hit rate ≥ 90% at the Monday 09:00 peak.
- The refresher finishes a full cycle within 5 minutes for 20k active dashboards (Cloud).
- Embed load p95 < 300 ms, with no per-load database query on the hot path.
- Digests sent within 2 minutes of their scheduled time.

## 14. Open questions

1. Should presentation mode cycle through several dashboards (a "playlist") in v1 or v2? *(Leaning v2.)*
2. Do digest PNGs follow the owner's theme or always use light mode? *(Leaning light for email clients.)*
3. Should we offer a dashboard template gallery (sprint health, intake SLA, exec overview) at GA?
4. Should the 24-widget limit be raised for Enterprise?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halcyon Freight | Logistics, Cloud Business, 1,400 seats | Ops-room TV dashboard, Monday digest to VPs without seats | Lena Hartmann (Dir. Ops Excellence) |
| Kestrel & Finch | Design agency, Cloud Pro, 90 seats + ~140 client guests | Per-client dashboards that clients (guests) open, weekly digest to client marketing leads | Omar Siddiqui (Head of Delivery) |
| Norrland Energi | Utility, self-managed on AWS, 600 seats | External metrics from internal Prometheus/Grafana next to Plane charts | Sigrid Lund (Platform Eng Manager) |
| Brightwater Health | Healthcare, Cloud Enterprise, 2,100 seats | Program dashboard embedded in Confluence for the steering committee | Dr. Paul Mensah (PMO Lead) |

Design-partner review call held 2026-11-19. Beta onboarding call set for 2027-02-10.
</prd>
