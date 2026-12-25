/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/outline.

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
# PRD: Live Data Tables

| | |
|---|---|
| **Status** | Draft v0.7, in review |
| **Author** | Priya Natarajan (Product) |
| **Engineering lead** | Tomás Lindqvist (Editor) |
| **Design** | Aiko Mensah |
| **Contributors** | Rafael Ortiz (Integrations), Dana Whitfield (Self-hosted & enterprise), Callum Price (Support) |
| **Last updated** | 7 December 2026 |
| **Target release** | 1.15 (feature freeze 2 April 2027, GA 27 April 2027) |
| **Tracking** | Community discussion "Embed live data / Google Sheets in a document" (third most-voted editor request), "Tables from an API" support tag |

## 1. Summary

Put a table in a document that fills itself from a live source and stays current. A data table pulls rows from a JSON or CSV API that a workspace admin has connected once, from a link to a public CSV or JSON file, or from a range in a Google Sheet. Tables refresh on a schedule, can be refreshed on demand, and look and behave like the tables people already write by hand: they sort, they export, they appear on shared pages and in exports.

Today teams paste numbers into Outline and the numbers go stale the next morning. This feature replaces the paste.

## 2. Background and problem

Outline pages describe how things work; the numbers that say how things are going live somewhere else. Runbooks link to dashboards, onboarding pages link to spreadsheets, status pages are updated by hand on Friday afternoon. The "copy the table into the doc" workflow is everywhere, and so is the "this table is from March" comment.

What we heard (16 calls, September – November 2026; 74 support tickets tagged `tables` or `embed` in the last two quarters, 29 of them asking for live data):

- "Our stock levels come from the inventory service on our own network. The warehouse runbook should just show them. We run Outline in the same data center, so it can reach it." — IT lead, Northwind Logistics (self-hosted)
- "Our weekly KPI sheet is in Google Sheets and only the finance team has access to it. The point of putting it in Outline is that the whole company can read the numbers without us sharing the sheet." — Head of FP&A, Brightline Finance (cloud)
- "Every engineer wants to see their own on-call shifts at the top of the on-call page. Our rota API already returns the rows for whoever asks, it just needs to know who's asking." — Platform lead, Kestrel Robotics (cloud)
- "The same release-status table is on about thirty pages. If each of them hits our API every time someone opens a page, we'll rate-limit ourselves." — Engineering manager, Kestrel Robotics
- "When a table is broken I want to see exactly what you sent and what came back, so I can fix the path myself instead of opening a ticket with IT." — Operations analyst, Halden Studios (cloud)
- "Half our public docs site is reference tables — pricing tiers, supported regions. They should update when the data does." — Docs lead, Orbit Data Foundation (cloud, public shares on a custom domain)

In the last 90 days, 41% of documents with a table larger than 20 rows were edited only to change table contents, and 18% of published share pages contain at least one table.

## 3. Goals

- **G1. Fresh by default.** A data table shows data no older than its refresh interval (default one hour, minimum five minutes), and anyone who can edit the document can refresh it on demand.
- **G2. Set up once, use everywhere.** Admins connect a source once; after that anyone who can edit a document can add a table from it without credentials or help.
- **G3. Readers don't need the source.** Everyone who can read the document — members, viewers, guests and visitors to a shared page — sees the table without an account in the source system.
- **G4. Fast pages, polite to sources.** Opening a page never waits on the source when a recent result exists, and the same request is not sent to a source twice within its refresh interval, however many documents or readers show it.
- **G5. Editors fix their own tables.** When a table fails or looks wrong, the person who can edit it has what they need to fix it without asking an admin.
- **G6. Clean offboarding.** When someone leaves the workspace, nothing keeps reading data with their accounts.

### Non-goals

- Writing back to sources (editing a cell in Outline never changes the source).
- Direct database connections (Postgres, Snowflake, BigQuery). Follow-up once HTTP connections are proven.
- Charts. Tables first; charts reuse the same results in a later release.
- Formulas or computed columns.
- Joining two sources in one table.

## 4. Success metrics

- 25% of workspaces with more than 50 members create at least one data table within 60 days of GA.
- Median page load for documents with data tables within 50 ms of documents with ordinary tables (served from cache).
- Fewer than 2% of table loads end in an error that the editor could not resolve without support (measured by `tables` tickets per 1,000 tables).
- Support tickets tagged `tables` + "stale" down 50% quarter over quarter.

## 5. Personas and access

- **Workspace admins** set up connections in **Settings → Data**: name, base URL, how to sign in to the source, and which collections may use it.
- **Editors** — anyone who can edit a document — insert data tables, choose a connection, a quick link or a Google Sheet, set the path or range, pick and rename columns, set the refresh interval, refresh on demand and open the table inspector.
- **Readers** — anyone who can read the document, including viewers and guests — see the table, sort it, and download it as CSV if their role can download the document.
- **Shared page visitors** see the table on a public share, including shares on a custom domain.
- **Any member** can connect their own Google account in **Settings → Integrations → Google Sheets** and then add Sheets tables. The table reads the sheet with the Google account of the person who added it, so readers don't need access to the sheet (G3).

## 6. User flows

### Flow A — Admin connects a source

1. Admin opens Settings → Data → New connection, enters a name ("Inventory API"), a base URL (`https://inventory.northwind.internal/api/v2`) and sign-in (none, bearer token, API key in a header, API key in the query string, or username and password).
2. Optionally ticks **Send reader identity**, so each request carries the reader's email and Outline user id.
3. Chooses **Available in**: all collections, or selected collections.
4. Clicks **Test** (sends `GET` to the base URL and shows the status) and saves.

### Flow B — Editor adds a table from a connection

1. Types `/data` in a document, picks **From a connection**. The picker lists the connections available in the document's collection.
2. Enters a path (`/stock?warehouse=RTM`) and sees a live preview of the first 50 rows.
3. Picks columns, renames headers, sets the refresh interval and inserts the table.

### Flow C — Quick table from a link

1. Pastes a link to a CSV or JSON file (`https://data.gov.example/regions.csv`, a raw GitHub file, an exported report URL) after `/data` → **From a link**.
2. Preview, columns, insert — no connection or admin needed.

### Flow D — Google Sheet

1. Member connects Google once (Settings → Integrations → Google Sheets, read-only scope).
2. In a document, `/data` → **From Google Sheets**, pastes the sheet link and a range (`KPIs!A1:H40`), inserts.
3. Anyone who can edit the document can later change the range, columns or refresh interval from the table menu.

### Flow E — A table looks wrong

1. Editor opens the table menu → **Inspect**.
2. The inspector shows the request as it was sent (method, full URL, headers), the response status, timing, the first 64 KB of the response body, and the parse result. **Copy as cURL** copies the request so it can be re-run in a terminal.
3. Editor fixes the path or column mapping and refreshes.

## 7. Functional requirements

### 7.1 Connections

- **FR-1.** A connection has a name, a base URL (`http` or `https`), a sign-in method (none, bearer token, header API key, query-string API key, basic) and **Available in** (all collections or a list of collections). Secrets are entered once and are never shown again in Settings → Data; admins replace them rather than reading them.
- **FR-2.** **Send reader identity** adds `X-Outline-User-Email` and `X-Outline-User-Id` for the person viewing the table, so sources can return rows for that person (Kestrel's rota).
- **FR-3.** Every member can see the list of connections in Settings → Data (name, type, who created it, where it's available) so people know what exists and whom to ask. Only admins can open a connection's settings, edit it or delete it.
- **FR-4.** Deleting a connection turns its tables into a "Source removed" placeholder that keeps the last result for 30 days.

### 7.2 Tables

- **FR-5.** A data table is an editor block. Its configuration — source, connection, path or link, sheet and range, columns, refresh interval — lives on the block in the document, so it is versioned with the document, shows in revision history, and survives copy-paste, duplicating a document, templates, moving a document to another collection, and JSON or Markdown export and re-import. Moving a document never breaks its tables: the collection list in **Available in** decides which connections the picker offers, not whether existing tables keep loading.
- **FR-6.** The path is appended to the connection's base URL and may include a query string. When a response is paginated (a `Link: rel="next"` header, or a top-level `next` / `links.next` field), Outline follows the next links, up to 20 pages or 5,000 rows, with the same connection settings, and follows redirects up to 5 hops, the same way a browser would.
- **FR-7.** JSON responses: the editor picks the array to use (`$.items`, `$.data.rows`) in the preview; CSV responses use the first row as headers. Rows over 5,000 are cut with a notice.
- **FR-8.** Refresh interval: 5 minutes, 15 minutes, 1 hour (default), 6 hours, daily, or manual only. **Refresh now** in the table menu for anyone who can edit the document.
- **FR-9.** Sorting and filtering are client-side and not saved. Download as CSV follows the document's existing download permission.

### 7.3 Google Sheets

- **FR-10.** Sheets tables store the spreadsheet, the range and the table's author — the member whose connected Google account reads the sheet.
- **FR-11.** Anyone who can edit the document can change a Sheets table's range, sheet link, columns and refresh interval. Changing these settings keeps the table's author, so a teammate tweaking the range doesn't silently break a dashboard that relies on the author's access. **Use my Google account** in the table menu makes the person who clicks it the new author.
- **FR-12.** If a table's author disconnects Google, the table shows "Reconnect Google" to editors and keeps showing the last result to readers.

### 7.4 Shared pages, exports and the API

- **FR-13.** Shared pages (including custom-domain shares) show data tables with the latest result and the "Updated 12 minutes ago" label. Visitors cannot refresh.
- **FR-14.** HTML, Markdown and PDF exports include each table's latest result as a static table. JSON export keeps the block configuration so tables come back to life on import.
- **FR-15.** `documents.info` and the shared document payload include data table blocks with their configuration like any other block; results are loaded separately so documents stay small.

### 7.5 Inspector

- **FR-16.** The inspector (Flow E) is available to anyone who can edit the document. It shows the last request exactly as Outline sent it — method, full URL including query string, and all request headers — with status, timing, response headers, the first 64 KB of the raw response body and the parse result. **Copy as cURL** produces a command that reproduces the request.
- **FR-17.** The inspector is also available in the insert dialog's preview, so editors can debug before inserting.

## 8. System design

### 8.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `DataTable` editor node (`shared/editor/nodes/DataTable.tsx`) | New | Node view fetches results from the API and renders with the existing table styles. |
| `dataConnections.*` routes | New | Admin CRUD, `list` for members. |
| `dataTables.*` routes (`preview`, `results`, `refresh`, `inspect`) | New | Thin routes over `DataTableService`. |
| `DataTableService` (`server/services/DataTableService.ts`) | New | Resolves a table's configuration into a request, reads/writes the result cache, calls the fetcher. |
| `DataFetcher` (`server/utils/DataFetcher.ts`) | New | Builds the HTTP request, applies sign-in, pagination and parsing; uses the shared `server/utils/fetch` helper. |
| `SheetsFetcher` (`plugins/google/server/SheetsFetcher.ts`) | New | Reads ranges with the Sheets API `values.get`. |
| `RefreshDataTablesTask` (cron, every 5 minutes) | New | Refreshes expired results for tables viewed in the last 7 days. |
| Google plugin OAuth (`plugins/google`) | Reused | Adds `spreadsheets.readonly` via the existing `extraScopes` path; tokens in `IntegrationAuthentication` (encrypted). |
| `@Encrypted` column decorator | Reused | Connection secrets. |

### 8.2 Loading a table

1. The node view calls `dataTables.results({ documentId, tableId })` (or `{ shareId, tableId }` on a shared page).
2. The route authorizes `read` on the document (or resolves the share), then `DataTableService` finds the block with `tableId` in the document's current content and reads its configuration.
3. For connection tables it loads the connection by the block's `connectionId` and hands connection + path to `DataFetcher`. For quick tables it hands over the link. For Sheets tables it loads the Google token of the block's `authorId` and calls `SheetsFetcher`.
4. Before fetching, the service computes the cache key and returns the cached result if it is fresh (G4). Otherwise it fetches, stores the result with the request/response snapshot used by the inspector, and returns it.

### 8.3 Fetching

- `DataFetcher` builds the URL (base URL + path, or the quick link), adds the connection's sign-in (header, bearer, basic, or the key appended to the query string), adds reader identity headers when the connection has **Send reader identity** on, then calls `server/utils/fetch` with a 15 second timeout and a 10 MB cap.
- Data tables follow the workspace's **Reach internal services** preference (§11): when it is on, `DataFetcher` tells the fetch helper that private addresses are fine for connection tables and quick tables in that workspace, so sources on the company network — Northwind's inventory service — work. Pagination and redirects use the same settings as the first request (FR-6).
- `SheetsFetcher` refreshes the author's Google access token when needed and calls `https://sheets.googleapis.com/v4/spreadsheets/{id}/values/{range}`.

### 8.4 Result cache

- Results live in Redis via `CacheHelper` and in `data_table_results` (Postgres, so a Redis flush doesn't empty every page). The cache key is `sha256(source + connectionId + final request URL + Accept)` for HTTP tables and `sha256(spreadsheetId + range)` for Sheets tables, so the thirty Kestrel pages showing the same release table share one result (G4).
- A result is fresh for the shortest refresh interval among the tables using it. `RefreshDataTablesTask` refreshes expired results in the background so readers rarely see a fetch; it uses the same `DataTableService` path, picking any recently viewed table that uses the key.
- Shared pages and exports read the cache only; if nothing is cached, the shared page shows "Data not loaded yet".

## 9. Data model

**`data_connections`** (new)

| Column | Type | Notes |
|---|---|---|
| `id` | uuid | |
| `teamId` | uuid | |
| `name` | string | |
| `baseUrl` | string | |
| `authType` | enum | `none`, `bearer`, `header`, `query`, `basic` |
| `authHeaderName` / `authQueryParam` | string, nullable | |
| `secret` | text, `@Encrypted` | token, key or password |
| `sendReaderIdentity` | boolean | default false |
| `availableIn` | jsonb | `"all"` or a list of collection ids |
| `createdById` | uuid | |
| `createdAt`, `updatedAt`, `deletedAt` | | paranoid |

**`data_table` block attributes** (in document content)

| Attribute | Notes |
|---|---|
| `id` | uuid, generated on insert (repaired by `RepairPlugin` if missing) |
| `source` | `connection`, `link` or `sheets` |
| `connectionId` | connection tables |
| `path` | connection tables |
| `url` | quick tables |
| `spreadsheetId`, `range` | Sheets tables |
| `authorId` | Sheets tables: the member whose Google account reads the sheet |
| `columns` | list of `{ key, label }` |
| `refreshMinutes` | integer, `0` = manual |

**`data_table_results`** (new)

| Column | Type | Notes |
|---|---|---|
| `cacheKey` | string, PK | see §8.4 |
| `teamId` | uuid | |
| `rows` | jsonb | parsed rows, max 5,000 |
| `status` | enum | `ok`, `error` |
| `snapshot` | jsonb | request (method, URL, headers) and response (status, headers, first 64 KB) for the inspector |
| `fetchedAt`, `expiresAt` | timestamp | |

## 10. API

| Endpoint | Who | Notes |
|---|---|---|
| `dataConnections.list` | any member | id, name, type, createdBy, availableIn |
| `dataConnections.info` / `create` / `update` / `delete` / `test` | admin | `info` never returns `secret` |
| `dataTables.preview` | can edit the document | `{ documentId, config }` → rows + snapshot, nothing cached |
| `dataTables.results` | can read the document, or share visitor | `{ documentId \| shareId, tableId }` → rows, fetchedAt |
| `dataTables.refresh` | can edit the document | forces a fetch for `tableId` |
| `dataTables.inspect` | can edit the document | `{ documentId, tableId }` → snapshot of the last request and response |

All routes use the standard validation middleware; `preview` and `refresh` use `rateLimiter` (20 per minute per user).

## 11. Permissions and settings

| Action | Who |
|---|---|
| Create, edit, delete a connection | Workspace admins |
| See the list of connections | Any member |
| Insert a table from a connection | Can edit the document, connection available in the document's collection (picker) |
| Insert a quick table or Sheets table | Can edit the document |
| Change a table's settings, refresh, inspect | Can edit the document |
| See a table | Can read the document, or visitor of a share that includes the document |
| Reach internal services (workspace preference) | Workspace admins, Settings → Data |

**Reach internal services** is a workspace preference in Settings → Data. It defaults to **on** for self-hosted installations, where Outline normally runs inside the company network next to the services teams want to show (Northwind, and 9 of our 11 self-hosted design partners), and **off** on Outline cloud, where admins switch it on when their sources sit behind an allowlisted gateway.

## 12. Rollout and configuration

- Behind the `dataTables` feature flag for design partners from 1 March 2027; on for everyone at GA.
- Instance setting `DATA_TABLES_ENABLED` (default `true`) lets operators turn the feature off entirely.
- Existing `ALLOWED_PRIVATE_IP_ADDRESSES` keeps working for the rest of Outline (unfurls, webhooks, imports) as today.
- Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them; admins see these tables under Settings → Data → **Needs a new owner** and can reassign them in bulk.

## 13. Metrics and logging

- Events: `dataConnections.create`, `dataConnections.update`, `dataConnections.delete`, and `preferences.update` for Reach internal services, written to the existing Event model with actor and workspace.
- Per-fetch log line: table id, source type, status code, duration, bytes, rows, cache hit/miss.
- Dashboards: fetch error rate by source type, cache hit ratio (target ≥ 90%), p95 fetch time.

## 14. Milestones

| Date | Milestone |
|---|---|
| 18 December 2026 | Design review with Brightline, Kestrel, Northwind |
| 29 January 2027 | Connections + connection tables behind flag (internal dogfood) |
| 19 February 2027 | Quick tables, Sheets tables, inspector |
| 1 March 2027 | Design-partner beta |
| 2 April 2027 | Feature freeze |
| 27 April 2027 | GA in 1.15 |

## 15. Open questions

1. Should 5,000 rows be raised for Sheets tables, which are usually smaller but wider?
2. Do we show "Updated 12 minutes ago" to shared page visitors, or only to signed-in readers?
3. Should CSV download include hidden columns?
4. Should the slash command be `/data` or `/table from…`? Design is testing both.

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Logistics | Logistics, 1,400 staff, self-hosted | Inventory API tables in warehouse runbooks | IT lead (M. Okonkwo) |
| Brightline Finance | Fintech, 320 staff, cloud | Company-wide KPI tables from a finance-only Google Sheet | Head of FP&A (R. Castellanos) |
| Kestrel Robotics | Hardware, 600 staff, cloud | Per-engineer on-call rows; one release-status table on ~30 pages | Platform lead (J. Haverkamp) |
| Halden Studios | Media, 210 staff, cloud | Self-service debugging of broken tables | Operations analyst (S. Varga) |
| Orbit Data Foundation | Open-source foundation, cloud, custom-domain shares | Live reference tables on the public docs site | Docs lead (E. Brandt) |
</prd>
