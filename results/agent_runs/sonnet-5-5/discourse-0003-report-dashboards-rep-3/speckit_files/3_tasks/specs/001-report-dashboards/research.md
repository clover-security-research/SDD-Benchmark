# Research: Report Dashboards

All Technical Context unknowns are resolved below. Each entry: Decision / Rationale / Alternatives.

## R1. Where the feature lives and how it is gated
- **Decision**: In `plugins/discourse-data-explorer`. New setting `data_explorer_dashboards_enabled`
  (default false, `client: true`, `depends_on: data_explorer_enabled`), plus `data_explorer_dashboard_max_tiles`
  (24) and `data_explorer_dashboard_max_email_recipients` (10). Every controller, job and page checks the
  setting first and answers as "not found" when off; stored data is untouched (FR-034).
- **Rationale**: The plugin already owns group reports, `Query#for_group`, and the Reports nav connector.
- **Alternatives**: Upcoming-change flag (rejected: spec requires an admin setting); a new plugin (rejected:
  needs the plugin's private query/result code).

## R2. HTTP layer and the JSON:API Kit
- **Decision**: Plain `ApplicationController` subclasses (as `QueryController`). Do not add Kit resources.
- **Rationale**: `CLAUDE.md` forbids Kit changes without the owner's approval; the Kit's current surface
  (resources/adapters used for queries and cached results) cannot express action endpoints, secret-path
  public pages or file import/export. Using it unchanged for these would be a stretch, and no approval
  exists.
- **Alternatives**: Extend the Kit (blocked, needs `@Flink`/`@discourse/dev-xp`). If a later change wants Kit
  resources, the engineer should contact `@discourse/dev-xp`; nothing here depends on it.

## R3. Dashboard model and roles
- **Decision**: A `dashboards` row per group, created lazily on first tile or first manager action. Report
  managers are rows in `dashboard_report_managers` (group_id, user_id, granted_by_id). "Is manager" =
  admin OR group owner OR row exists, AND still a group member, AND not suspended/deleted. Owners are implicit
  (no row).
- **Rationale**: Group ownership already exists; the extra table records only the grant and who made it.
- **Alternatives**: Custom group field / a flag on `group_users` (core table; rejected, no core edits).

## R4. Stored results
- **Decision**: `tile_results` holds `columns` (names), `column_types` (PG type OIDs, needed by
  `add_extra_data` for JSON-typed columns), `rows` (JSON array), `row_count`, `refreshed_at`, `duration_ms`.
  Cap at `QUERY_RESULT_MAX_LIMIT`-bounded rows and 1 MB serialized; over the cap the result is truncated and
  flagged `truncated`. CSV carries the full stored result (which is that stored set).
- **Rationale**: Sensible bound on DB growth; dashboard reads stay one indexed row per tile (SC-001).
- **Alternatives**: Redis (rejected: lost on flush, not an audit-able source, no join with access checks);
  reusing `QueryResultCache` (rejected: keyed per viewing user, 24 h TTL, 50-entry cap, wrong semantics).

## R5. Per-viewer cards without leaking the refresher's visibility
- **Decision**: Store raw rows only. At read time, build a `Dashboards::StoredResult` that responds to
  `fields`, `ftype`, `column_values` and `values` (the surface `DataExplorer.add_extra_data` uses), and call
  `add_extra_data(stored, guardian:)` with the viewer's guardian (members), or `Guardian.new` (anonymous)
  for share, embed and email. Hidden ids are dropped; the placeholder rule follows the existing
  `hidden_relations` output.
- **Rationale**: Reuses the exact card logic reports use today (FR-007), so no second visibility
  implementation to drift. Columns flagged by `sensitive_column_names` are handled the same as for live runs
  (the refresher is not an admin unless the creator is; for admins, outside channels still hide them, see R12).
- **Alternatives**: Storing the rendered relations (rejected: would bake the refresher's visibility in).

## R6. Public pages (share, embed, manage) are server-rendered
- **Decision**: ERB views with a dedicated minimal layout, strict CSP, no Ember boot, and forms that use
  Rails CSRF tokens. Table and Number render as HTML. Bar and Line render as server-built inline SVG with
  an accessible data table fallback.
- **Rationale**: Must work signed-out, on `login_required` sites, inside frames from other origins, and be
  fast. `EmbedController` already sets this precedent. Avoids shipping Chart.js to anonymous pages.
- **Alternatives**: Ember routes (rejected: login_required redirect, heavy, hard to frame safely); client
  Chart.js (rejected for these pages only).

## R7. Share links
- **Decision**: `/data-explorer/shared/:secret`; 32 random bytes, URL-safe base64 (256 bits). Store only
  `SHA256(secret)` plus the last 4 characters as a hint for the manager list. The full URL is shown once at
  creation. Lookup by digest (unique index). Unknown, expired, revoked, disabled-feature and withdrawn-access
  all render the same 404 page with identical status, body and headers. `view_count` is an atomic
  increment. Rate-limit by IP.
- **Rationale**: Digest storage means a DB read does not yield working links. "List" meets the spec (manager
  sees and revokes links) without redisplaying secrets.
- **Alternatives**: Plaintext secret (rejected: DB read leaks all links); signed token (rejected: revocation
  needs a row anyway).

## R8. Embeds
- **Decision**: `/data-explorer/embed/:public_id`, where `public_id` is a random 128-bit identifier on the tile,
  not its integer id. Served only if embedding is on AND `EmbeddableHost.url_allowed?(request.referer)`;
  missing referer fails closed. Response sets `Content-Security-Policy: frame-ancestors` from
  `EmbeddableHost.cached_frame_ancestor_urls` and removes `X-Frame-Options` for that response only. All
  failures (no tile, embedding off, bad host, no referer, access withdrawn) give one identical 404 page that
  is itself not frameable. `?scheme=light|dark`. Signed-in members see "Open in Discourse". A tile refresh
  tick (15 min) is communicated with `Cache-Control: private, max-age=60`.
- **Rationale**: Matches the spec's assumptions: host list is the control, referer is not authentication, so
  the Sharing panel states the result is readable by anyone who can reach the address from an allowed host.
- **Alternatives**: Per-embed signed token (a better security posture, but the spec keeps "no token in the
  snippet" and tying to hosts; recorded as a follow-up suggestion).

## R9. Activity history
- **Decision**: Write `GroupHistory` rows with the existing `change_group_setting` action and a plugin
  `subject` (`report_dashboard_tile_created`, `..._tile_removed`, `..._subscription_created`,
  `..._subscription_removed`, `..._share_link_created`, `..._share_link_revoked`, `..._embedding_on`,
  `..._embedding_off`, `..._imported`), acting user recorded, identifier in `new_value`/`prev_value`.
  Subscription and PM/email delivery rely on existing email logs and PM records.
- **Rationale**: Core's `GroupHistory.actions` enum cannot be extended from a plugin without a core edit.
- **Alternatives**: Own audit table (rejected: spec says group activity history; two logs would diverge).
  Adding enum values in core (rejected: out of scope; can be a later follow-up).

## R10. Frontend structure
- **Decision**: Convert the group `reports` route into a parent with two children: `reports.dashboard`
  (default) and `reports.list` (current index). Route map in `group-reports-route-map.js` gains the new
  children; the nav-item connector stays. When the setting is off or the group has no reports, the existing
  list route renders unchanged. Use FormKit for tile/subscription forms, `DModal`, `DButton`, `DMenu`, and
  existing result-type components for cards and `data-explorer-chart.gjs` for charts. Arranging: use an
  existing ui-kit reorder primitive if present, else keyboard-operable "move earlier/later" buttons; drag
  is then a progressive enhancement with no new dependency.
- **Rationale**: Keeps current list URLs working, satisfies keyboard/screen-reader needs (FR-035).

## R11. Refresh scheduling
- **Decision**: `Jobs::Scheduled` dispatcher every 5 minutes selects tiles with no result or
  `refreshed_at < now - 15 min`, ordered by `refreshed_at NULLS FIRST`, `LIMIT 200`, and enqueues
  `RefreshDashboardTile` with `enqueue_in` spread across the interval (staggering). Oldest-first
  ordering guarantees nobody is starved. Each job takes a row lock / `SKIP LOCKED` claim so a tile is never
  refreshed twice concurrently. Manual "Refresh now" uses a `RateLimiter` of 1/60 s per tile and enqueues
  the same job. Scheduled and manual refresh share `RefreshTile`.
- **Refresh logic**: load refreshing user; check `Access.tile_refreshable?`; if not, set `status =
  needs_attention`, `attention_reason`, and keep serving nothing to non-managers (R12). Else re-validate
  params, run via `DataExplorer.run_query` with `current_user`, on success replace the result and clear
  status; on failure keep last good result, set `last_error` (managers see it).
- **Rationale**: Max result age ≈ 15 + 5 = 20 min (SC-008). Multisite: the job runs per database.

## R12. One read-time access gate
- **Decision**: `Dashboards::Access` answers, per channel, with no caching:
  - `member_can_view_tile?(user, tile)` — user in group (or admin), feature on, report currently in
    `query_groups` for the group, query not hidden, tile status not needs_attention.
  - `outside_can_view_tile?(tile, via:, link/embed)` — as above, plus the creating manager (link creator, or
    embedding enabler) is still a manager, link not expired/revoked.
  - `recipient_can_receive?(recipient, tile)` — account holder: still in group; email-only: the
    subscription creator is still a manager, and (for colleagues) the manager that owns the parent.
  - `tile_refreshable?` — refreshing user is member+query-shared (or admin) and not suspended.
  Withdrawal events (member removed, manager removed, report unshared, user deleted/suspended) additionally
  run `AccessWithdrawal`, which marks tiles needing attention, switches off embedding enabled by a
  non-manager, and revokes links and subscriptions created by them, so state matches reads (FR-021).
  `AccessWithdrawal` is a backstop run from model callbacks/DiscourseEvent and the dispatchers; read-time
  checks are the guarantee. Restored access never silently revives a revoked link (US6-5).
- **Admin-created content**: tiles owned by an admin are refreshed with admin visibility, so
  columns that `sensitive_column_names` would hide from non-admins are not exposed to non-admin viewers: for
  any non-admin viewer or outside channel the stored result is filtered through the same sensitive-column
  rule at read time.
- **Rationale**: A single object makes "all channels" testable with one shared example group.

## R13. Subscriptions and delivery
- **Decision**: `Jobs::DispatchDashboardDeliveries` (every minute) claims subscriptions where
  `next_due_at <= now` (`FOR UPDATE SKIP LOCKED`), enqueues `DeliverDashboardSubscription`, and advances
  `next_due_at` using the schedule in its timezone. "Weekday" = Mon–Fri in that timezone; "monthly" on a
  missing day runs on the last day. Because recipients may set their own time/timezone (Assumptions),
  schedule fields live on the **recipient** and `next_due_at` is per recipient; the subscription holds
  target, creator, skip_when_empty and defaults copied to new recipients.
  The job re-checks access per tile and recipient, refreshes any tile whose result is older than 15 min
  first (inline, using `RefreshTile`), renders per recipient format, then delivers: PM from
  `Discourse.system_user` (`PostCreator`) for account holders, and `DashboardMailer` email for email-only
  recipients. One failing recipient is rescued and logged and never stops others. CSV is created via the
  same `UploadCreator` flow `ReportGenerator` uses for PMs, and attached as a file for email.
  Subject: `[<site title>] <title> — <date>`. Tables: first 100 rows via the existing `ResultToMarkdown`.
  Charts render as tables (FR-036).
- **Deliverability**: bounce/complaint on an email-only address sets the recipient `suppressed_at`; managers
  see it. Uses `Email::Sender` message-id/`List-Unsubscribe` headers pointing at the manage URL.
- **Alternatives**: Reusing Discourse Automation (rejected: spec requires own scheduling and recipients;
  existing automations stay untouched).

## R14. Manage links
- **Decision**: `/data-explorer/subscriptions/manage/:secret`. `secret` is 32 random bytes URL-safe base64,
  generated once per recipient and stored (plaintext, unique index) because it must be re-rendered
  identically in every delivery (FR-014b). It is independent of ids, so it cannot be derived from other
  links. Path-based so link rewriters keep it. Pages and POSTs are rate-limited (IP + secret);
  unknown/removed/withdrawn recipient entries give the same generic page as "not available". The page shows
  only the recipient's own schedule, never other recipients or data. "Add a colleague" is shown only if the
  subscription was created by a manager, enforces the shared email limit, and creates a recipient with
  `added_via: colleague`, `added_by_recipient_id`, its own secret, and a confirmation-free first delivery
  (the delivery states why they receive it).
- **Alternatives**: Digest-only storage (rejected: link must be re-sendable); HMAC-derived secret (rejected:
  rotation/derivation risk, no benefit over a random column).
- **Email matching an account** (Edge case): on create, `User.with_email` match converts to an account-holder
  recipient.

## R15. Export / import
- **Decision**: `Dashboards::ExportFile` builds `{ format_version: 1, source_site, exported_at, layout, tiles:
  [{ref, title, visualization, size, params, report: {name, description, sql, params_declaration}}] }`. No
  results, identities, links or recipients. Import is a service in a single transaction: strict schema
  validation, size and count limits (file ≤ 1 MB, tiles ≤ setting), ignore any group in the file, never run
  SQL. Matching report = same name and identical `sql` AND shared with this group. Non-admin with any missing
  report: fail, list them. Admin: create missing `Query` rows (owner importer, tag `imported-dashboard`,
  group = dashboard group) through the existing `CreateQuery` service, then attach. Parameter validation per
  tile is done against the matched/created report's declarations; any failure rolls back everything.
  Replaced tiles are destroyed with dependents (FR-029). A preview endpoint (`dry_run`) powers the
  confirmation list without persisting.
- **Rationale**: Closes the privilege gap noted in the spec's Assumptions.

## R16. Sharing across multiple groups (FR-005)
- **Decision**: Add-tile picker calls an endpoint returning two lists; each "other" item carries
  `available: bool` (true only when also shared with this group). Server re-validates on save.

## R17. Concurrency
- **Decision**: Tiles carry `lock_version` (Rails optimistic locking). Reorder submits `[{id, position,
  lock_version}]`; stale rows are rejected individually with a `stale` list so the UI can tell the user; other
  rows apply, so no tile is lost silently.

## R18. Performance of dashboard reads
- **Decision**: One query for tiles joined to results and queries for the group, one for visible-card
  relations over all tiles combined (batched `add_extra_data` per tile), serialized by plain serializers.
  Dashboard payload excludes rows beyond a bounded preview (first 20 rows for tables). Verified by a request
  spec asserting a constant query count and no `DataExplorer.run_query` call.
