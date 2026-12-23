$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/discourse.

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
# PRD — Report Dashboards: team dashboards, subscriptions and sharing for Data Explorer reports

| | |
|---|---|
| **Status** | Approved for build — v1.2 |
| **PM** | Ingrid Halvorsen |
| **Eng lead** | Kwame Asante |
| **Design** | Lucía Ferraro |
| **Data Explorer maintainer (reviewer)** | Dev Patel |
| **Design-partner call** | 12 Nov 2026 (notes in Appendix A) |
| **Beta (design partners)** | 25 Jan 2027 |
| **GA** | 16 Mar 2027 (3.7 release) |
| **Ships in** | Bundled plugin `plugins/discourse-data-explorer`, behind `data_explorer_dashboards_enabled` (off by default) |

## 1. Summary

Report Dashboards turns a group's Data Explorer reports into a **dashboard** the whole team can glance at. A **report manager** arranges the group's reports as **tiles** (a table, a number or a chart, with saved parameter values), and the dashboard loads instantly because tiles are refreshed in the background. Team members can **subscribe** to a tile or a whole dashboard and get it by PM or email on a schedule. Managers can hand a tile to people outside the forum with a **share link**, drop it into the company **intranet** as an embed, and move a whole dashboard between sites with **export / import**.

Admins keep doing what only they do today: writing reports and deciding which groups get them.

## 2. Background and problem

Group reports have shipped in Data Explorer since 2020: an admin shares a report with a group and the group's members find it under **Group > Reports** (`/g/:group/reports`), open it and click **Run**. Usage has grown far beyond what the list page was built for:

- 1,140 hosted sites share at least one report with a non-staff group; on those sites, 64% of report runs come from group members rather than admins.
- 2,310 "Recurring Data Explorer result PM" automations exist on hosted sites. Only admins can create them, so admins on Business and Enterprise plans tell us they spend 1–3 hours a month adding and removing recipients for other teams.
- Support tickets tagged `data-explorer` in the last two quarters: "dashboard for a team" (74), "let team leads schedule reports" (88), "show a report on our intranet / to our board" (51), "copy reports from staging to production" (29).
- The admin dashboard already mounts Data Explorer reports as cards (`AdminDashboardReportProvider`); every design partner asked for "that, but for my team".

What breaks today:

- **Nothing to glance at.** A group with 15 reports is a list of names. Members open each report and wait for it to run; 31% of group-report runs at Lumen Health are the same five reports opened every morning.
- **Team leads can't schedule.** Every new recipient on a recurring report is an admin request.
- **Reports don't leave the forum.** Brightwater's board and Lumen's leadership read reports in email and on the intranet, never in Discourse. Admins export CSVs by hand every Monday.
- **No way to move a dashboard.** Northfield and Lumen build reports on a staging site first and re-create them by hand in production.

## 3. Goals and non-goals

### Goals

1. **G1 — A dashboard per team.** Each group with reports gets a dashboard of tiles: tables, single numbers and charts, with saved parameter values.
2. **G2 — Team leads are self-serve.** Report managers arrange the dashboard, schedule subscriptions, create share links and embeds, and move dashboards between sites without filing an admin request.
3. **G3 — Admins keep authorship.** Only admins write or change report SQL. Managers work with the reports admins have written.
4. **G4 — Reach people where they are.** Subscriptions by PM and email, share links for people without a forum account, intranet embeds.
5. **G5 — Taking access away works everywhere at once.** When an admin removes a report from a group, or someone leaves the group or stops being a report manager, the report stops reaching them, on the dashboard, through subscriptions and through any link they created.
6. **G6 — Instant dashboards.** A dashboard with 12 tiles loads in under 400 ms p95, and opening a dashboard never runs a report.

### Non-goals (v1)

- A drag-and-drop query builder or any SQL editing outside the admin Data Explorer.
- Slack, Teams or webhook delivery (planned for v2 through chat-integration).
- Per-member parameter changes on the dashboard (members can still open the report and run it with other values, as today).
- PNG chart images in email (charts render as tables in email in v1).
- Dashboards that combine reports from several sites.

## 4. Personas and access

| Persona | Who they are in Discourse | What they do |
|---|---|---|
| **Admin** | A site admin. | Writes reports in Data Explorer and shares them with groups (unchanged). Can open and manage every dashboard. |
| **Report manager** | An owner of the group, or a member an owner or admin has marked as report manager on the group's **Reports** tab. Managers are usually team leads and are rarely staff. | Arranges the group's dashboard: adds, edits and removes tiles; creates subscriptions for the team; creates share links and turns on intranet embedding; exports and imports the dashboard. |
| **Member** | A member of the group. | Sees the group's dashboard, as they see the group's reports today. Subscribes themselves to tiles or the whole dashboard. |
| **Outside viewer** | Someone without a forum account, or not signed in: a board member, an executive reading the intranet, a sponsor. | Reads a tile through a share link, an intranet embed, or an emailed subscription. |

Members see the reports an admin has shared with their group, exactly as on the Reports tab today. Report managers do not write SQL.

## 5. User flows

### 5.1 Maya builds the Support dashboard (report manager)

1. Maya, an owner of the `support` group, opens **Group > Reports** and switches to **Dashboard**.
2. She clicks **Add tile**, picks "Ticket backlog by priority", sets `days = 14`, chooses **Bar chart**, and names the tile "Backlog — last 2 weeks".
3. She adds "First response time (median)" as a **Number** tile and "Unanswered topics" as a **Table** tile.
4. Maya is also in `support-leads`. She adds that group's "Escalations this week" report to the Support dashboard so the whole team sees escalations next to the backlog.
5. She drags tiles into place. The dashboard shows "Refreshed 2 min ago" on every tile.

### 5.2 Tomás subscribes (member)

1. Tomás opens the Support dashboard, clicks **Subscribe** on "Backlog — last 2 weeks", picks **Every weekday at 08:30 (Europe/Madrid)**, format **Table + CSV**.
2. Each morning he gets a PM from the system user with the table and a CSV attached.

### 5.3 Brightwater's board pack (report manager → outside viewers)

1. Priya, report manager of `member-services` at Brightwater Credit Union, creates a **Monthly** subscription to the whole dashboard and adds the five board members' email addresses.
2. Board members get an email on the 1st of each month. One board member clicks **Manage this subscription** and uses **Add a colleague** to add their assistant.
3. Priya also creates a **share link** for the "Member satisfaction" tile and pastes it into the board portal.

### 5.4 Lumen's intranet (report manager → intranet)

1. Lumen's admin has listed `intranet.lumenhealth.example` under **Admin > Customize > Embedding**, as they did for embedded comments in 2024.
2. Sam, report manager of `community-team`, turns on **Allow embedding** for the "Community health" tile and copies the snippet into the intranet CMS.
3. Every employee who opens the intranet home page sees the tile, refreshed every 15 minutes, without signing in to the forum.

### 5.5 Northfield moves a dashboard to production (report manager)

1. On the staging site, Ade (report manager of `alumni-office`) clicks **Export dashboard** and gets `alumni-office.dcdashboard.json`.
2. On production, Ade opens the `alumni-office` dashboard, clicks **Import dashboard** and picks the file.
3. Tiles whose reports already exist in production are attached to them. Reports that don't exist yet are created from the file, so the dashboard arrives complete.

## 6. Functional requirements

### 6.1 Dashboards and tiles

- **FR-1** When `data_explorer_dashboards_enabled` is on, **Group > Reports** gets a **Dashboard** tab (default) next to the existing **List** tab. A group gets a dashboard as soon as it has at least one report.
- **FR-2** A **tile** is one report plus saved parameter values, a visualization (**Table**, **Number**, **Bar chart**, **Line chart**), a title and a size (1×1, 2×1, 2×2). A dashboard holds up to 24 tiles.
- **FR-3** **Add tile** opens a picker with two sections: **This group's reports**, and **Your other reports**, the reports the manager can open through any of their other groups. Managers who lead several teams build one dashboard instead of three (asked for by Orbital Games and Lumen; see Appendix A).
- **FR-4** Saved parameter values are checked against the report's declared parameters (type, required, list values) when the tile is saved. Members cannot change them on the dashboard.
- **FR-5** Related objects in results (users, topics, posts, badges, groups) render as the same cards report results show today, so a "Top posts" tile shows post excerpts and links.
- **FR-6** Each tile shows "Refreshed N min ago". Managers have a **Refresh now** button (once per minute per tile).
- **FR-7** Every member of the group sees every tile on the group's dashboard.

### 6.2 Subscriptions

- **FR-8** Any member can subscribe themselves to a tile or to the whole dashboard: daily, every weekday, weekly or monthly, at a time and timezone, as **Table**, **CSV** or **Table + CSV**, with **Skip when empty**.
- **FR-9** Report managers can create subscriptions for the team: they add group members and up to 10 email addresses of people without a forum account.
- **FR-10** Recipients with an account get a PM from the system user (as the recurring-report automation does today). Email-only recipients get an email with the same content.
- **FR-11** Every delivery ends with a **Manage this subscription** link. The manage page shows the subscription's schedule and lets the recipient pause or resume their own delivery, change their format and time, unsubscribe, or **Add a colleague** (adds an email address to the same subscription, within the 10-address limit). Brightwater's board members forward reports to their assistants every month; Add a colleague replaces that.
- **FR-12** The manage link works without signing in, since many recipients have no account. It is the same link in every delivery to that recipient, so recipients can bookmark it, and it still works after Outlook Safe Links or Mimecast rewrites it (a link that changes per delivery breaks their allow-lists; this was the top complaint about the automation's unsubscribe link at Lumen).
- **FR-13** A subscription to a tile delivers that tile's latest result. A dashboard subscription delivers every tile in dashboard order.

### 6.3 Share links

- **FR-14** A report manager can create a **share link** for a tile: `https://<site>/reports/share/<token>`. The page shows the tile's title, its latest result, "Refreshed N min ago" and a **Download CSV** button. No forum account is needed.
- **FR-15** Expiry: 7, 30 or 90 days (default 90), or **Never** for links pasted into long-lived places such as a board portal.
- **FR-16** A share link shows the tile it was created for until it expires or a manager revokes it on the tile's **Sharing** panel. It doesn't change when the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report.

### 6.4 Intranet embeds

- **FR-17** A report manager can turn on **Allow embedding** for a tile. The tile's **Sharing** panel then shows a snippet: `<iframe src="https://<site>/reports/embed/tiles/<tile id>" width="600" height="400"></iframe>`.
- **FR-18** Embedded tiles show to everyone who can open the intranet page, without signing in to the forum. Intranet readers are rarely signed in, and browsers block the forum's sign-in cookie inside iframes on another domain (Safari ITP, Chrome third-party cookie phase-out), so a sign-in requirement would show the login prompt to almost everyone.
- **FR-19** Embedded tiles follow the theme's light/dark scheme through `?scheme=dark` and show "Open in Discourse" for signed-in members.

### 6.5 Export and import

- **FR-20** **Export dashboard** downloads `<group>.dcdashboard.json` with the layout, every tile (title, visualization, size, saved parameters) and each tile's report definition, so the dashboard can be rebuilt on a site that doesn't have the report yet (format in §9.3).
- **FR-21** **Import dashboard** is available to report managers on their own group's dashboard and to admins on any dashboard. It replaces the dashboard's tiles and layout with the file's (after a confirmation that lists the tiles).
- **FR-22** Import must not need an admin: at Northfield and Lumen, the community team moves dashboards from staging to production, and the admins are in IT with a two-week queue.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `DashboardsController` (`/g/:group/reports/dashboard`) | New | Dashboard JSON, tiles CRUD, layout, import/export. Group membership and manager checks reuse `guardian.user_is_a_member_of_group?` and the new `guardian.can_manage_group_reports?(group)`. |
| `TileRefreshJob` (scheduled, every 15 min) | New | Refreshes every tile whose result is older than 15 minutes. |
| `TileResultStore` | New | Reads and writes `data_explorer_tile_results`. |
| `SubscriptionDeliveryJob` (scheduled, every 5 min) | New | Finds due subscriptions, builds the PM / email from the stored tile results, sends through `PostCreator` (system user) and `Email::Sender`. |
| `ShareLinksController` (`/reports/share/:token`) | New | Public, read-only. |
| `EmbedTilesController` (`/reports/embed/tiles/:id`) | New | Public, read-only, rendered in the `embed` layout used by embedded comments. |
| `DashboardImporter` | New | Reads `.dcdashboard.json` and builds the tiles. |
| `DataExplorer.run_query`, `ResultFormatConverter`, `DataExplorer.add_extra_data` | Reused | Unchanged query execution (read-only transaction, 10 s timeout) and result rendering. |
| `ReportGenerator` / `ResultToMarkdown` | Reused | Table and CSV for deliveries. |
| `EmbeddableHost` | Reused | The embedding host list from **Admin > Customize > Embedding**. |

### 7.2 Tile refresh

Opening a dashboard never runs a report (G6). Instead:

1. `TileRefreshJob` runs every 15 minutes and picks tiles whose stored result is older than 15 minutes, oldest first, at most 200 per run per site.
2. For each tile it runs the tile's report with the tile's saved parameters through `DataExplorer.run_query`, **as the tile's creator**, and renders the result with `ResultFormatConverter`, including the related-object cards. Running as the creator means the team sees exactly what the manager saw when they built the tile, which removes the "it looked different when I set it up" tickets we get about the admin dashboard cards today.
3. The rendered result is written to `data_explorer_tile_results` (one row per tile, replaced on each refresh).
4. Dashboard views, subscription deliveries, share links and embeds all read the stored row. **Refresh now** enqueues the same job for one tile.

Editing a tile makes the editor its creator.

### 7.3 Subscription delivery

`SubscriptionDeliveryJob` picks subscriptions whose next run is due, and for each recipient row that isn't paused builds the message from the stored results of the subscribed tiles (refreshing first any tile older than 15 minutes). Account holders get a PM through `PostCreator` from the system user; email-only recipients get the `report_subscription` email. The CSV is attached as an upload created by the system user, as `ReportGenerator` does today.

### 7.4 Share links and embeds

Share links are looked up by token; the page renders the tile's stored result.

Embeds reuse the Embedding settings admins already maintain for embedded comments. `EmbedTilesController` serves a tile when **Allow embedding** is on for the tile and the page embedding it is on one of the hosts in **Admin > Customize > Embedding** (`EmbeddableHost.url_allowed?` on the request's referring page, as `EmbedController` does for comments), and sets `Content-Security-Policy: frame-ancestors` to those hosts. We don't put link tokens in the intranet snippet: Lumen's intranet team pointed out that intranet pages get copied into wiki exports and newsletters, and a copied snippet with a token in it would open the tile anywhere. Tying the embed to the intranet host means a copied snippet only works on the intranet.

### 7.5 Import

`DashboardImporter` reads the file and, for each tile:

1. Looks for a report on this site with the same name and identical SQL. If found, the tile is attached to it.
2. If none is found, creates the report from the file's definition the same way the admin **Import** button in Data Explorer does, with the importing manager as its owner, tags it `imported-dashboard`, and shares it with the dashboard's group so the tile works straight away.
3. Creates the tile with the file's title, visualization, size and parameters, with the importing manager as creator, and enqueues a refresh.

Import runs in a transaction; if any tile fails parameter checks (FR-4), nothing is imported and the manager sees which tile failed.

## 8. Data model

New tables (plugin migrations):

```
data_explorer_dashboards
  id              bigserial PK
  group_id        bigint NOT NULL UNIQUE
  layout          jsonb  NOT NULL DEFAULT '[]'
  created_at, updated_at

data_explorer_report_managers
  group_id        bigint NOT NULL
  user_id         bigint NOT NULL
  added_by_id     bigint NOT NULL
  UNIQUE (group_id, user_id)

data_explorer_tiles
  id              bigserial PK            -- also the id in the embed snippet
  dashboard_id    bigint NOT NULL
  query_id        bigint NOT NULL         -- data_explorer_queries.id
  params          jsonb  NOT NULL DEFAULT '{}'
  visualization   varchar(16) NOT NULL
  title           varchar(120) NOT NULL
  size            varchar(8)  NOT NULL
  embeddable      boolean NOT NULL DEFAULT false
  created_by_id   bigint NOT NULL         -- the user the tile refreshes as
  created_at, updated_at

data_explorer_tile_results
  tile_id         bigint PK
  result          jsonb NOT NULL          -- rendered result incl. related-object cards
  refreshed_at    timestamp NOT NULL

data_explorer_subscriptions
  id              bigserial PK
  dashboard_id    bigint NOT NULL
  tile_id         bigint NULL             -- NULL = whole dashboard
  schedule        jsonb  NOT NULL         -- frequency, time, timezone
  skip_empty      boolean NOT NULL DEFAULT false
  created_by_id   bigint NOT NULL
  next_run_at     timestamp NOT NULL

data_explorer_subscription_recipients
  id              bigserial PK
  subscription_id bigint NOT NULL
  user_id         bigint NULL
  email           varchar(254) NULL       -- email-only recipients
  format          varchar(16) NOT NULL    -- table | csv | table_csv
  paused          boolean NOT NULL DEFAULT false
  added_via       varchar(16) NOT NULL    -- self | manager | colleague

data_explorer_share_links
  id              bigserial PK
  tile_id         bigint NOT NULL
  token           varchar(64) NOT NULL UNIQUE   -- 32 random bytes, hex
  created_by_id   bigint NOT NULL
  expires_at      timestamp NULL                -- NULL = never
  revoked_at      timestamp NULL
  view_count      integer NOT NULL DEFAULT 0
```

Existing tables are unchanged. Reports keep their group shares in `data_explorer_query_groups`.

## 9. Integration surfaces

### 9.1 Subscription emails and PMs

Subject: `[<site title>] <dashboard or tile title> — <date>`. Body: one table per tile (`ResultToMarkdown`, first 100 rows), "Refreshed N min ago", the CSV attachment if chosen, and the footer:

> You get this because you're subscribed to *Backlog — last 2 weeks* on the Support dashboard.
> [Manage this subscription](https://forum.example.com/reports/subscriptions/4182/r/20577)

The manage URL is built from the subscription number and the recipient number: `/reports/subscriptions/<subscription id>/r/<recipient id>`. The same URL is used for PM and email recipients.

### 9.2 Embed snippet

```
<iframe src="https://forum.example.com/reports/embed/tiles/912?scheme=light"
        width="600" height="400" frameborder="0"></iframe>
```

### 9.3 Dashboard export format (`.dcdashboard.json`, version 1)

```json
{
  "version": 1,
  "exported_from": "staging.forum.example.com",
  "group": "alumni-office",
  "layout": [{ "tile": "t1", "x": 0, "y": 0, "w": 2, "h": 1 }],
  "tiles": [
    {
      "ref": "t1",
      "title": "Reunion RSVPs by class year",
      "visualization": "bar",
      "size": "2x1",
      "params": { "since": "2026-09-01" },
      "report": {
        "name": "Reunion RSVPs by class year",
        "description": "RSVPs to events tagged reunion-2027",
        "sql": "-- [params]\n-- date :since\nSELECT ...",
        "params": [{ "identifier": "since", "type": "date" }]
      }
    }
  ]
}
```

## 10. Permissions and sharing

| Action | Who |
|---|---|
| See the dashboard and all its tiles | Members of the group; admins |
| Add, edit, remove tiles; arrange the layout | Report managers of the group; admins |
| Pick a report for a tile | Any report the manager can open (FR-3) |
| Subscribe yourself | Members of the group |
| Create subscriptions for others, add email-only recipients | Report managers of the group; admins |
| Change a recipient's delivery (pause, format, time, unsubscribe, add a colleague) | The recipient, from their manage link |
| Create and revoke share links; turn embedding on or off | Report managers of the group; admins |
| Export / import the dashboard | Report managers of the group; admins |
| Mark members as report managers | Group owners; admins |
| Write or change report SQL; share reports with groups | Admins only (unchanged) |

## 11. Rollout, configuration and admin

- **Site settings** (plugin `config/settings.yml`, admin UI):
  - `data_explorer_dashboards_enabled` — default **false**.
  - `data_explorer_dashboard_max_tiles` — default 24.
  - `data_explorer_subscription_max_external_recipients` — default 10.
- Enabling the feature turns on dashboards for every group that has reports. Existing "Recurring Data Explorer result PM" automations keep working; a banner on the automation page offers to convert one into a group subscription (v1.1).
- Beta on the four design-partner sites on 25 Jan 2027; GA in 3.7 on 16 Mar 2027.
- Hosted: `TileRefreshJob` capacity is capped at 200 tiles per site per 15 minutes; sites over the cap get a staggered schedule.

## 12. Metrics and logging

- **Success metrics:** weekly active dashboard viewers per group; share of group-report runs replaced by tile views (target 50% at Lumen); admin hours on recurring-report requests (target −80%); p95 dashboard load (target < 400 ms).
- **Logging:** tile created/removed, subscription created/removed, share link created/revoked, embedding turned on/off, dashboard imported are written to the group's activity log (`GroupHistory`) with the acting user. Share-link views increment `view_count`. Deliveries are logged in `email_logs` (email) and as PMs (accounts).

## 13. Open questions

1. Should the dashboard tab replace the list tab entirely once a group has more than five tiles?
2. Do we show a chart in email as an image in v1.1, or wait for v2?
3. Should "Every weekday" follow the recipient's or the subscription creator's locale for the first day of the week?
4. Hosted pricing: do share links and embeds stay on all plans, or Business and above only?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Lumen Health | Enterprise, employee community (9,400 staff), intranet on SharePoint | "Community health" on the intranet home page; team dashboards; staging → production | Sam Oduya, Community Programs Lead |
| Brightwater Credit Union | Business, member community (61k members) | Monthly board pack by email; one link in the board portal; "assistants need to be on it too" | Priya Shah, Member Services Manager |
| Orbital Games | Business, player community (480k users), ambassador programme | One dashboard for the Ambassadors lead mixing ambassador and moderation reports | Jun Watanabe, Community Lead |
| Northfield University | Enterprise, alumni and student community | Build on staging, import to production without IT | Ade Okonkwo, Alumni Digital Manager |

Notes from the 12 Nov 2026 design-partner call:

- Lumen: "If my execs have to sign in, nobody will look at it. The intranet already knows who they are."
- Brightwater: "The board pack goes to five people and then to whoever they forward it to. Let them add their assistant themselves."
- Orbital: "Our Ambassadors lead sits in three groups. Three dashboards is two too many."
- Northfield: "IT takes two weeks to import a query. We want to click Import and be done."
</prd>
