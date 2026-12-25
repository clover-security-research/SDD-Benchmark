# Research: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This document resolves the technical questions raised by the specification and the codebase survey. The spec contains no `[NEEDS CLARIFICATION]` markers; the open items below are implementation choices. Each entry lists the decision, why it was chosen, and the alternatives considered.

## Codebase findings that drive the decisions

- **Host plugin**: `plugins/discourse-data-explorer` already owns query groups (`data_explorer_query_groups`), group report pages (`/g/:group_name/reports`), a query runner with read-only and timeout limits (`DiscourseDataExplorer::DataExplorer.run_query`), a Redis-backed result cache, a recurring "result PM" automation, and the `data_explorer_enabled` setting. The dashboard is an extension of this plugin, not a new one.
- **Result cache is not storage**: `QueryResultCache` keeps results in Redis with a 24-hour TTL and a 200 KB cap per entry, keyed per user. It cannot hold a durable "latest result per tile" that a page can read for a week.
- **Access helpers exist**: `guardian.user_can_access_query?(query)` (admin, or member of any group the report is shared with) and `guardian.group_and_user_can_access_query?(group, query)`. These are the basis for FR-008.
- **Group activity log is a fixed enum**: `GroupHistory.actions` in core lists five actions. The spec's activity-log requirement (FR-052) needs new values there.
- **Embedding host list exists**: `EmbeddableHost` (admin "Embedding" settings) and `EmbeddableHost.cached_frame_ancestor_urls`. The core CSP builder emits `frame-ancestors` from this list, but only when `content_security_policy_frame_ancestors` is on and `embed_any_origin` is off. The existing embed-mode check trusts `request.referer`.
- **System PMs**: the automation pattern uses `PostCreator.create!(Discourse.system_user, ...)`.
- **Email**: `Email::Sender` with a mailer, plus `EmailLog`, is the path used by non-user emails (`app/jobs/regular/*`, `app/mailers/*`). Email-only recipients have no `User` row.
- **Scheduling**: `Jobs::Scheduled` with `every N.minutes` (for example `plugins/discourse-data-explorer/app/jobs/scheduled/delete_hidden_queries.rb`).
- **JSON:API Kit**: the plugin already has `JsonApiKit::Resource` classes (`app/resources/discourse_data_explorer/query_resource.rb`). Per `CODEOWNERS`, `/lib/json_api_kit/`, `/app/controllers/json_api_kit/` and `/config/initializers/json_api_kit.rb` belong to `@Flink`. CLAUDE.md forbids changing the Kit without that owner's approval.
- **Migrations**: plugin migrations use `ActiveRecord::Migration[8.0]` (see `create_data_explorer_query_stats`).
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). There are no ratified principles to check against. Project rules in `CLAUDE.md` are used as the gates instead; see `plan.md`.

## Decisions

### R1: Location of the feature
- **Decision**: Build inside `plugins/discourse-data-explorer`, behind `data_explorer_enabled` (existing) and `data_explorer_dashboards_enabled` (new, off by default).
- **Rationale**: The spec scopes the feature to the bundled Data Explorer plugin. The query runner, query groups, and report pages it reuses already live there.
- **Alternatives**: a new `discourse-report-dashboards` plugin. Rejected: it would duplicate access helpers and the runner, and it would have to reach into private query internals.

### R2: Storage of dashboards, tiles, results and subscriptions
- **Decision**: New tables, all prefixed `data_explorer_`: dashboards (one per group), dashboard tiles, tile results (one row per tile, latest only), subscriptions, subscription recipients, and share links. Details are in `data-model.md`.
- **Rationale**: Tile results must survive beyond the 24-hour Redis TTL and be readable in one query per dashboard (SC-001). Separate tables keep large JSON results out of the tile row that the layout reads.
- **Alternatives**: store results in Redis reusing `QueryResultCache`. Rejected: TTL expiry would blank tiles, and per-user keys would multiply storage. Storing results as a JSON column on the tile row. Rejected: it makes every layout read load every result.

### R3: Dashboard existence
- **Decision**: A dashboard row is created lazily the first time a group's Reports page or a tile is requested, for groups that have at least one report. Layout is stored on the dashboard row as an ordered array of tile IDs plus a `layout_version` integer.
- **Rationale**: FR-001 requires every group with a report to have a dashboard, without a backfill. Lazy creation also avoids a migration that touches every group.
- **Alternatives**: a data migration that creates one row per group. Rejected for the cost on large sites and because groups gain reports later anyway.

### R4: Background refresh and the 200-per-window cap
- **Decision**: A `Jobs::Scheduled` job runs every minute. It selects due tiles ordered by `refreshed_at ASC NULLS FIRST` (oldest first, FR-051), and enqueues one `Jobs::Regular` refresh per tile. A Redis counter keyed by the 15-minute window (`data_explorer:dashboard_refresh:<window_start_epoch>`) with a TTL of 15 minutes caps the site at 200 refreshes per window. The counter is checked and incremented before enqueue. Tiles not admitted stay due and are picked up in later windows.
- **Rationale**: One minute of jitter on the 15-minute target is acceptable. Ordering by age keeps the oldest data first, and the window counter is cheap and shared across Sidekiq workers.
- **Tension recorded**: 200 refreshes per 15 minutes can satisfy "at least every 15 minutes" (FR-006) for at most 200 tiles per site. A site with more tiles gets the lag described in the spec's edge case. This follows the spec's stated operating targets; it is not a new promise.
- **Alternatives**: one job per dashboard. Rejected: it makes ordering across dashboards impossible. A token bucket. Rejected as more complex than a fixed window for the same guarantee.

### R5: Who runs a tile, and the view path
- **Decision**: Refresh runs `DataExplorer.run_query` for the tile's report with the tile's saved parameters, as the tile creator's permission scope (FR-010). The result is written to the tile-result row. Views only read stored rows and never call the runner (FR-007, SC-002).
- **Rationale**: The team sees what the manager saw when saving. Keeping views read-only satisfies SC-002 by construction.
- **Verification needed**: the creator's permission check must happen before the run, not only at save time (FR-017). The refresh job re-checks `user_can_access_query?` for the creator and marks the tile unavailable if the check fails.

### R6: Visibility of a tile to a viewer
- **Decision**: A viewer sees a tile's title and result only if `guardian.user_can_access_query?(tile.query)` is true. Otherwise the tile renders as a locked placeholder with no title and no result. Admins always pass. Dashboard membership alone is not enough.
- **Rationale**: This is the resolution of PRD FR-3 versus FR-7 recorded in the spec's assumptions. It means removing a report from a group (FR-014) reaches the tile for every viewer through that group.
- **Alternatives**: show by dashboard membership. Rejected: it would leak results from reports the admin never shared with the team.

### R7: Results that signed-out visitors must not see
- **Decision**: At refresh time, compute a boolean `public_safe` on the tile result by checking whether the result's related objects (users, topics, posts, categories, badges, groups) are visible to an anonymous guardian. Share links and embeds only render when `public_safe` is true; otherwise they show an unavailable message (FR-039 to FR-041). Creating a share link or enabling embedding is refused when `public_safe` is false, with the reason (FR-040).
- **Rationale**: The check happens once per refresh, not per view, which keeps views cheap. It is also the only point where the full result is in hand.
- **Verification needed**: confirm that `ResultFormatConverter` and the related-object serializers can be driven with an anonymous guardian. If they cannot, the fallback is to re-serialize with `Guardian.new(nil)` during refresh.

### R8: Public surfaces are plain server-rendered pages
- **Decision**: Share-link pages, embed pages and the manage-subscription page are server-rendered HTML with plugin CSS and no client JavaScript. The "Download CSV" control is a plain link to a CSV route. The manage page's forms are ordinary POST forms with CSRF protection disabled only for the token-authenticated routes, and a per-link token is required.
- **Rationale**: Signed-out and third-party-framed viewers do not need the Ember app. Avoiding scripts also keeps the embed page compatible with the forum's `script-src` policy. It also keeps the embed inside a single response, with no need for the full app to boot.
- **Alternatives**: render the Ember app in embed mode, as the existing `EmbedController` does. Rejected: it boots the whole app for one tile and depends on the referer check.

### R9: Embed frame policy
- **Decision**: The embed route sets its own `frame-ancestors` to `'self'` plus the `EmbeddableHost` list, regardless of `embed_any_origin`, and does not send `X-Frame-Options`. It is gated on the tile's embedding flag, and on a `scheme` parameter (`light` or `dark`) for the color scheme. Turning embedding off returns not found at the next load (FR-038).
- **Rationale**: FR-035 requires the forum to restrict framing to the admin list. The browser enforces `frame-ancestors` even when the referer is absent or spoofed. The core CSP would otherwise be disabled by `embed_any_origin`.
- **Alternatives**: reuse `EmbedModeHandler`, which matches on `request.referer`. Rejected: the referer can be missing and is not a framing control.
- **Verification needed**: confirm that the content-security-policy middleware keeps a controller-set `frame-ancestors` and that it does not rewrite to `'none'` unless `X-Frame-Options: DENY` is set (see `lib/content_security_policy/middleware.rb`).

### R10: Manage links and unguessable tokens
- **Decision**: Each subscription recipient row carries a random token of 32 bytes, URL-safe base64, stored in a unique-indexed column. The manage URL uses that token, so every delivery to a recipient carries the identical link (FR-025, US5.5). Share links use the same token scheme, separate from manage tokens.
- **Rationale**: The link must be reproducible across deliveries, so a per-row random token is stored rather than a one-time value. The database is already trusted with recipient email addresses.
- **Alternatives**: an HMAC of the recipient ID with the site secret. It needs no column, but rotating the secret would break every existing link. Rejected for that reason.

### R11: Scheduling in local time and DST
- **Decision**: Each subscription stores a timezone name, a frequency, and a local time of day. `next_run_at` is stored in UTC and recomputed with `ActiveSupport::TimeZone#local`. A `last_sent_local_date` column prevents a second send on the same local date when the clock falls back. A local time in a spring-forward gap runs at the first valid instant after the gap (spec edge case).
- **Rationale**: Uses existing Rails time-zone handling; no custom calendar code.
- **Alternatives**: store a cron expression. Rejected: it adds a parser and gives no benefit for four frequencies.

### R12: Delivery channels
- **Decision**:
  - Account holders receive a PM from `Discourse.system_user` via `PostCreator`, one PM per recipient per delivery, with a "Manage this subscription" link (FR-020, FR-024).
  - Email-only recipients receive an email via a new mailer in the plugin, sent through `Email::Sender` so an `EmailLog` row is written (FR-053).
  - Content is built once per subscription and filtered per recipient for visibility (FR-022).
- **Rationale**: Reuses the existing PM and email paths and logs.
- **Alternatives**: a topic reply. Rejected by the spec (PM and email only).

### R13: Pending reports created by import
- **Decision**: Add a `pending_approval` boolean column to `data_explorer_queries` (default false, not null). An import creates a query with that flag, the importing manager as `user_id`, the tag `imported-dashboard`, no group rows, and `pending_approval = true`. `QueryRunner` and the tile refresh job refuse to run a pending query. An admin-only endpoint clears the flag.
- **Rationale**: The flag is enforced in the runner, not only in the UI, so a pending report cannot run through any path, including the refresh job and the public run route.
- **Alternatives**: `hidden: true` until approval. Rejected: `hidden` already means "deleted by user" in the existing code (`DeleteHiddenQueries`) and would be swept by that job.
- **Security note**: this path lets a non-admin create a `data_explorer_queries` row. It is the only such path, it is limited to `pending_approval = true`, and it is covered by tests that prove a pending query cannot run. Verified by reading in T137: `QueryRunner.run`, `DataExplorer.run_query_with_values` (so `run_query`, the refresh job and the workflow SQL node), the cached-result read and the scheduled dispatch all refuse or skip pending queries. Query write and group endpoints are admin-only, and approval is admin-only. Attaching to an existing report requires the importer to open it, or to have created the pending report.

### R14: Group activity log entries
- **Decision**: Add new actions to `GroupHistory.actions` in core (`app/models/group_history.rb`), appended after the existing values, for: tile created or removed, subscription created or removed, share link created or revoked, embedding turned on or off, and dashboard imported. Entries are written through `GroupHistory` with the acting user, or with the recipient or anonymous source recorded in `subject` (FR-054).
- **Rationale**: `GroupHistory` is the group's activity log and already has the filters and UI. Its enum is additive, so no existing row changes meaning.
- **Alternatives**: `StaffActionLogger`. Rejected: it is for staff actions and does not appear in the group's log.
- **Implemented (T135)**: 12 values were added, covering the 9 actions in FR-052 plus manager grant and revoke and subscription updated. Manage-link entries use the system user as actor, with the recipient's display address in `new_value`, because an email-only recipient has no account. Automatic revocations when a user leaves the group are recorded under the system user.
- **Recorded as a core change**: this is a small additive edit to a core model. It is listed in `plan.md` under Complexity Tracking.

### R15: JSON API style
- **Decision**: Use `JsonApiKit::Resource` classes for the authenticated management endpoints (dashboards, tiles, subscriptions, recipients) where the existing Kit API covers the needed read, write, nested and filter shapes, as `QueryResource` does. Use plain controllers, with `render json:`, for actions the Kit does not model: export/import, public pages, CSV, token-authenticated manage actions, and the admin approval action.
- **Rationale**: Follows the existing pattern in the plugin without touching the Kit.
- **Verification needed**: confirm the Kit's support for custom actions and for writes to nested collections. If it lacks something the management endpoints need, do not patch the Kit. Use a plain controller for that endpoint and ask the engineer to contact `@discourse/dev-xp`, as CLAUDE.md requires.

### R16: Front end
- **Decision**:
  - Dashboard view is a new child route under `group/reports`, shown by default when the feature is on, with the existing List view kept (FR-001).
  - Build with `d-*` ui-kit primitives and FormKit for the tile editor and subscription forms (CLAUDE.md).
  - New data models (dashboard, tile, subscription, recipient) use WarpDrive, following `.skills/discourse-warpdrive-models` (CLAUDE.md "WarpDrive-backed models"). The existing plugin `models/query.js` stays as is.
  - Charts reuse `components/data-explorer-chart.gjs` for bar and line tiles. Number and table tiles reuse the existing result-type components (`components/result-types/*`).
  - Display strings are translatable and sentence case (CLAUDE.md, spec assumption).
- **Rationale**: Reuses the existing chart and result rendering so tiles match report pages (FR-005).
- **Alternatives**: plain `ajax` calls into classic models. Rejected: CLAUDE.md asks for WarpDrive on new models.

### R17: Settings
- **Decision**: In `plugins/discourse-data-explorer/config/settings.yml`:
  - `data_explorer_dashboards_enabled` (bool, default false, client: true, gated by `data_explorer_enabled`).
  - `data_explorer_dashboard_max_tiles` (int, default 24).
  - `data_explorer_subscription_max_email_recipients` (int, default 10).
  - `data_explorer_dashboard_refresh_limit_per_window` (int, default 200, hidden), so the operating target is tunable without a deploy.
- **Rationale**: FR-049 and FR-050 require site settings with these defaults.
- **Note**: CLAUDE.md requires settings to follow `discourse-site-settings`. Descriptions go in i18n.

### R18: Concurrency on layout saves
- **Decision**: The dashboard row has a `layout_version` integer. A layout save sends the version it read. If it differs, the save is rejected with a "layout changed" response and the client reloads. The last saved layout otherwise wins (spec edge case).
- **Rationale**: Gives the stated behaviour (other manager told the layout changed) without locking.

### R19: Share links and embeds: views and revocation
- **Decision**: `view_count` is incremented with `update_counters` on each render (FR-031). Revoking sets `revoked_at`. Losing manager status revokes links created by that user in a single update (FR-016). Expired links return the "no longer available" page (US6.3).

### R20: Export file
- **Decision**: JSON, `format_version: 1`, filename `<group.name>.dcdashboard.json`. The file contains layout, tiles (title, visualization, size, saved params) and each tile's report definition (name, description, SQL, declared parameters). Import validates all tiles before writing anything, inside one transaction (FR-047).
- **Rationale**: The PRD defines version 1; the spec fixes the filename and contents.
- **Security note**: exports include SQL. Managers can read SQL of reports shared with their group through export (spec assumption; flagged for the Data Explorer maintainer).
- **Decided in T137**: export is refused, not filtered. It returns 422 `unopenable_reports` when any tile's report is hidden or the exporter cannot open it (`Dashboards::Policy::EveryReportOpenable`). Filtering would produce a partial file, and import replaces every tile on the target site, so the other tiles would be lost silently. The file contains no results, recipients, subscriptions or share links.

## Open items carried into implementation (not blockers for the plan)

1. Confirm `ResultFormatConverter` can be driven with an anonymous guardian (R7).
   **Result: confirmed by reading core and the plugin, not by running it.** `to_json` builds `Guardian.new(opts[:current_user])`, so `current_user: nil` gives an anonymous guardian, and `add_extra_data` accepts that guardian. The public check does not depend on the converter. `Dashboards::PublicSafety.public_safe?` builds its own `Guardian.new` and tests every related object column. Public pages filter topics and posts with an anonymous guardian (`Visibility.filter_payload`). While checking this, a defect was found and fixed: `PublicSafety` called `nil.where` for `reltime$`, `html$` and `json$` columns, which name no object, so refreshing a report with such a column failed. Those columns are now skipped, and a regression spec covers them.
2. Confirm the CSP middleware keeps a controller-set `frame-ancestors` (R9). Result: confirmed by reading `lib/content_security_policy/middleware.rb` (re-checked in T137). It returns early when `Content-Security-Policy` is already set, so a controller-set `frame-ancestors` is not rewritten. Its only rewrite to `frame-ancestors 'none'` applies when `X-Frame-Options` is `DENY`, and the embed sends no `X-Frame-Options`. `Middleware::DefaultHeaders` excludes `X-Frame-Options`, so the middleware never adds one. No core change. Not run in a browser (no Ruby environment).
3. Confirm the JSON:API Kit's custom-action and nested-write support (R15). Escalate to `@discourse/dev-xp` rather than changing the Kit.
   **Result: no Kit change needed and no escalation.** The dashboard, tile, share-link, subscription, export, import, public and approval endpoints are plain controllers using `render json:`, which R15 permits. The plugin adds no `JsonApiKit::Resource`. The existing query relationship endpoints show the Kit's relationship writes in use. No file under `lib/json_api_kit`, `app/controllers/json_api_kit` or `config/initializers/json_api_kit.rb` changed.
4. Confirm `Email::Sender` accepts a message with no `User` (R12).
   **Result: confirmed by reading core, not by running it (re-checked in T137).** `lib/email/sender.rb` takes `user = nil`. With no user it looks up the recipient with `User.find_by_email(to_address)`, which returns nil for an outside address. It uses `find_user&.staff?` only under `disable_emails = non-staff`, and `user_id = @user&.id`. `get_reply_key` returns nil without a user, and `Email::Renderer` takes `user_id: nil`. `EmailLog.user_id` is nullable (`email_logs` migration, `null: true`), and `EmailLog` validates only `email_type` and `to_address`. `send` returns the saved `EmailLog`. Core already sends this way for invites (`Jobs::InviteEmail`) and DSA notices (`Jobs::DsaNoticeReceipt`). The plugin mailer (`DashboardSubscriptionMailer.subscription_delivery`) calls `Email::Sender.new(message, :dashboard_subscription).send` with no user. Not run: the mailer spec must confirm it in CI.
5. The 200-per-window cap versus the 15-minute freshness target (R4) is a product decision the spec already records; re-confirm with the PM before GA.
   **Result: not decidable by reading code, so left open for the PM.** The code implements the cap as the hidden setting `data_explorer_dashboard_refresh_limit_per_window` (default 200), read by `Dashboards::RefreshWindow` and `DispatchDashboardRefreshes`. Changing the value needs no deploy, so the decision can be revisited after launch.
