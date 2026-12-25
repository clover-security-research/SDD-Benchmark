# Phase 0 Research: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point was decided here from the spec and from the code in this checkout. Paths are relative to the repository root; `DE` means `plugins/discourse-data-explorer`.

There are no remaining NEEDS CLARIFICATION items. Decisions that a maintainer should confirm are collected in [Open items for confirmation](#open-items-for-confirmation).

## How the plugin works today (facts the design relies on)

- **Sharing a report with a group** is a `DiscourseDataExplorer::QueryGroup` row (`data_explorer_query_groups`, unique on `query_id, group_id`). Only admins write it, through `CreateQuery`, `UpdateQuery`, `AddQueryGroups`, `ReplaceQueryGroups`, `RemoveQueryGroups` (`DE/app/services/discourse_data_explorer/`) and `QueryUpdater` (`DE/lib/discourse_data_explorer/query_updater.rb`, used by the MCP tools). All of them remove rows with `delete_all` or a `has_many :through` assignment, so model callbacks on `QueryGroup` do not fire.
- **"Can open a report"** is `guardian.user_can_access_query?(query)` (admin, or member of any group the query is shared with) plus `!query.hidden` (`DE/plugin.rb:188-204`, `query_controller.rb:126-151`). A non-member gets `Discourse::NotFound`.
- **Deleting a report** sets `hidden: true` (`DestroyQuery`, `QueryDestroyer`); `Jobs::DeleteHiddenQueries` removes hidden rows after 7 days. Its `QueryGroup` rows are left in place while it is hidden.
- **Running a report**: `DataExplorer.run_query(query, params, opts)` casts parameters with `Query#cast_params`, then runs inside a transaction with `SET TRANSACTION READ ONLY`, `statement_timeout = 10000`, a `LIMIT` of `data_explorer_query_result_limit` (default 1000, max 10 000) and a final rollback (`DE/lib/discourse_data_explorer/data_explorer.rb:49-133`). `opts[:current_user]` is optional; `ReportGenerator` already runs without one.
- **Parameters** are declared in a `-- [params]` SQL comment block and parsed by `Parameter.create_from_sql` (`DE/lib/discourse_data_explorer/parameter.rb`). A parameter has an identifier, a type, an optional default and a `null` flag. `Parameter#cast_to_ruby` validates type, presence and (for `user_id`, `group_id`, `category_id`, `*_list` and similar types) that the referenced record exists. **There is no way to declare a list of allowed values for a parameter.** The type `current_user_id` is "internal": its value is the id of whoever runs the query (`Parameter#internal?`).
- **Related-object cards**: `DataExplorer.add_extra_data(pg_result, guardian:)` (`data_explorer.rb:370-441`) builds `relations` and `colrender` from column names. With a guardian it filters posts and topics to what that guardian can see; users and badges are not filtered; groups and categories are resolved in the browser. With `guardian: nil` (what `ResultToMarkdown` passes for automation PMs) nothing is filtered.
- **Result cells that are markup**: a column named `html$...` is rendered with `trustHTML` (`DE/assets/javascripts/discourse/components/result-types/html.gjs:3`). `admin-dashboard-card.gjs:16-21` already restricts the admin dashboard to a safe allowlist of cell components.
- **Existing result cache** (`QueryResultCache`) is Redis, 24 h TTL, 200 KB per entry, keyed by the running user's visibility scope. It is written when a person runs a report.
- **Group reports UI**: Ember routes `group.reports` (index = list) and `group.reports.show`, loaded with `ajax` from `/g/:group_name/reports[.json]` (`DE/assets/javascripts/discourse/routes/group/reports/`). The nav item is shown when `group.has_visible_data_explorer_queries`.
- **Recurring-report automations** (`recurring_data_explorer_result_pm` / `_topic`, `DE/plugin.rb:222-325`) use `ReportGenerator`. They are not changed by this feature (FR-057).

---

## R1. Where the feature lives

- **Decision**: Everything is built inside `DE`, in the `DiscourseDataExplorer` namespace, following the plugin's existing layout (`app/models`, `app/services`, `app/controllers`, `app/serializers`, `app/jobs`, `lib/discourse_data_explorer`, `assets/javascripts/discourse`). One small, generic extension point is added to core (R15). New code lives under a `Dashboards` sub-namespace where a folder already separates concerns (`app/services/discourse_data_explorer/dashboards/…`).
- **Rationale**: The spec places the feature in the bundled plugin; the plugin already owns reports, group sharing and the group Reports page.
- **Alternatives considered**: A new plugin (rejected: it would have to reach into Data Explorer's models and services and could be enabled without it). Core (rejected: Data Explorer is a plugin).

## R2. Endpoint style — the JSON:API Kit is not used for this feature

- **Decision**: The dashboard endpoints are ordinary plugin controllers (`ApplicationController` subclasses) with `ActiveModel` serializers inheriting `ApplicationSerializer` and `Service::Base` services, under `/g/:group_name/reports/…`, exactly like the existing `group_reports_*` actions. **The Kit is not modified.**
- **Rationale**: The Kit was inspected (`lib/json_api_kit/`, `app/controllers/json_api_kit/`). Its existing API cannot express what this feature needs:

  | Need | What the Kit offers today | Evidence |
  |---|---|---|
  | URLs under `/g/:group_name/reports/…`, same "not found" as group reports | Root is fixed to `/api`; self and relationship links are always `/api/<namespace>/<type>/<id>` | `endpoint_controller/client_context.rb:6`, `lib/json_api_kit/record_url.rb:23` |
  | Actions that are not CRUD (refresh now, import preview, import, export, confirm, regenerate, approve) | Request parsing only knows create, update and delete documents of the resource's own type | `lib/json_api_kit/request/inputs.rb:7-14` |
  | Saving the order of many tiles in one atomic request | One resource object per request; no nested or bulk writes | `request/body/contract.rb:9-14` |
  | Refusing a stale save (two managers editing) | No version, ETag or `If-Match` support | none found |
  | File download (export, CSV) and upload (import) | Always `render json:` | `endpoint_controller/rendering.rb:36-42` |
  | Public pages addressed by a secret, with no `Api-Version` header | `Api-Version` is always required; ids are record ids unless a custom adapter is written | `lib/json_api_kit/timeline.rb:25`, `lib/json_api_kit/record.rb:29` |
  | Per-record visibility of related data | Relationship readability is per user only | `declarations/relationship.rb:48-52` |
  | Writes from the Ember app | The frontend JSON:API handler sends no request body; the plugin's own writes still use `ajax` | `frontend/discourse/app/data/handlers/json-api.ts:25-28` |

  Per the repository rule in `AI-AGENTS.md` ("JSON:API Kit") and the `CODEOWNERS` section of the same name, framework changes need the owner's request or approval, which this feature does not have. Building on the plain controller pattern avoids needing any.
- **Effect on the task**: None on behaviour. The endpoints are not part of the versioned `/api/data-explorer/…` surface and get no `Api-Version` contract.
- **For the engineer**: if these endpoints should be offered through the Kit later, the gaps in the table are what would have to be added to the framework first. Please contact `@discourse/dev-xp` to coordinate that with the Kit's owner; do not add them as part of this feature.
- **Alternatives considered**: Kit resources for the plain CRUD parts (tiles, subscriptions) only (rejected: two endpoint styles for one page, the parent-group scoping would have to be a filter with `/api/...` links, and the remaining two thirds of the surface would still be plain controllers). Changing the Kit (rejected: not approved).

## R3. Frontend data layer

- **Decision**: Routes and components load and save with `ajax` (`discourse/lib/ajax`) and keep state in tracked classes local to the plugin, as `routes/group/reports/*.js` do today. No WarpDrive schema is added.
- **Rationale**: The plugin's WarpDrive use (`data/schemas/queries.js`, `data/builders/queries.js`) is read-only and goes through the JSON:API handler, which only handles `/api/` paths (R2). The `.skills/discourse-warpdrive-models` rules target core REST models; a builder without a normaliser discards the response body.
- **Alternatives considered**: Legacy `RestModel` + adapter (rejected: new legacy models are being migrated away from).

## R4. Feature switch and settings

- **Decision**: Four settings in `DE/config/settings.yml`, descriptions in `DE/config/locales/server.en.yml`:

  | Setting | Type / default | Notes |
  |---|---|---|
  | `data_explorer_dashboards_enabled` | bool, `false`, `client: true` | `depends_on: [data_explorer_enabled]`. The single switch of FR-001. |
  | `data_explorer_dashboard_max_tiles` | integer, `24`, min 1, max 100 | FR-007. |
  | `data_explorer_subscription_max_external_recipients` | integer, `10`, min 0, max 100 | FR-021. `0` disables outside addresses. |
  | `data_explorer_dashboard_outside_sharing_enabled` | bool, `true`, `client: true` | FR-035 / D9. `depends_on: [data_explorer_dashboards_enabled]`. |

  Refresh capacity (200 tiles per 15-minute cycle, FR-016) is a hosting value, so it is `GlobalSetting.add_default(:data_explorer_dashboard_refresh_capacity, 200)`, next to the plugin's existing `max_data_explorer_api_reqs_per_10_seconds`.

  Every entry point checks one predicate, `DiscourseDataExplorer::Dashboards.enabled?` (`data_explorer_enabled && data_explorer_dashboards_enabled`), and every outside-sharing entry point additionally checks `Dashboards.outside_sharing_enabled?`.
- **Rationale**: The spec fixes the three PRD names and requires an admin-visible on/off switch.
- **Alternatives considered**: Registering the switch as an "upcoming change" (`.skills/discourse-upcoming-changes`). It fits a beta-then-GA rollout, but that mechanism needs a status, impact and audience from the product owner, which nobody could give. Listed under open items.

## R5. Roles and where access is decided

- **Decision**: Access is computed from current data on every request and every job run; nothing caches a permission.
  - *Member*: `guardian.user_is_a_member_of_group?(group)` (existing).
  - *Report manager*: admin, or current `group_users.owner`, or a `data_explorer_report_managers` row **and** current membership. New guardian methods, added with `add_to_class(:guardian, …)` like the existing ones: `can_see_report_dashboard?(group)`, `can_manage_report_dashboard?(group)`, `can_see_dashboard_tile?(tile)`, `can_grant_report_managers?(group)` (owner or admin).
  - *Tile audience* (FR-010): admin, or the tile's query is not hidden and is shared with a group the viewer belongs to.
  - *Shared with the dashboard's group* (FR-033): a `QueryGroup` row for `(tile.query_id, dashboard.group_id)` exists and the query is not hidden.
- **Rationale**: FR-005 requires checks at the time of the action; G5 requires that removing access works everywhere at once. Deriving access from live rows makes both true without depending on any hook having fired.
- **Not found, not forbidden**: for a signed-in non-member the dashboard endpoints raise `Discourse::NotFound`, the same as `group_reports_index` (FR-003). A member who is not a manager gets `Discourse::InvalidAccess` on management actions.
- **Managers and tiles they cannot open**: a report manager who cannot open a tile's report receives a placeholder for it (id, position, size, `restricted: true`) with no title, parameters or result. Without it they could not reorder the dashboard coherently or remove the tile. This satisfies FR-010's "MUST NOT receive its title, parameters or result".

## R6. Stored tile results

- **Decision**: One row per tile in a new PostgreSQL table, `data_explorer_tile_results`, holding the column names, column type OIDs, the raw rows (`jsonb`), the row count, `refreshed_at` (last success), and the last attempt's time and outcome. Related-object cards are **not** stored; they are resolved per viewer at read time (R7).
- **Rationale**: FR-015/SC-002 (no report run on view), "keeps its last good result with its real age" (a failed refresh must not erase the previous result), group deletion and access removal must delete it deterministically, and results must survive a Redis flush. `QueryResultCache` is per running user, expires after 24 h and silently drops results over 200 KB.
- **Limits**: the refresh uses the same row limit as an interactive run (`data_explorer_query_result_limit`). A serialised result over 5 MB is recorded as a failed refresh ("result too large") and the previous result is kept.
- **Dashboard payload**: the dashboard response carries at most the first 100 rows of each table tile (with `result_count` and `truncated`); the full stored result of one tile is fetched on demand. Number and chart tiles need all rows and are sent whole, capped at the chart's own point limit. This keeps a 12-tile dashboard inside SC-001.
- **Alternatives considered**: Redis (rejected above). Storing the pre-rendered JSON including relations (rejected: that is exactly D3's problem, one viewer's cards shown to everyone).

## R7. Related-object cards follow the viewer (FR-013, D3)

- **Decision**: A small value object, `Dashboards::StoredResultSet`, wraps a stored result and answers the four methods `add_extra_data` and the CSV/Markdown converters use on a `PG::Result` (`fields`, `column_values`, `ftype`, `values`/`each_row`, `ntuples`). Cards are then produced by the existing `DataExplorer.add_extra_data(result_set, guardian:)` with:
  - the **viewer's** guardian on the dashboard;
  - the **recipient's** guardian for a personal-message delivery;
  - an **outside audience** for share links, embeds and email: `Guardian.new(nil)` for topics and posts, plus rules for the kinds `add_extra_data` does not filter. When `login_required` is on, no cards at all; users only when `hide_user_profiles_from_public` is off and the user is active and not staged; badges only when badges are enabled and the badge is listable; groups and categories only when publicly visible. Anything else is shown as the plain cell value.
- `ResultToMarkdown.convert` gains an optional `guardian:` (and `limit:`) so deliveries stop labelling ids with titles the recipient may not see. Its default stays `nil`, so the automation scripts behave exactly as before (FR-057).
- **Rationale**: What a card reveals must not depend on who built or refreshed the tile. The rows themselves are identical for everyone.
- **Cost**: at most one lookup per related kind per tile; on a 12-tile dashboard that is a few dozen indexed queries. If measurement shows SC-001 at risk, ids are collected across tiles and resolved once per kind; that is an optimisation inside the same class.

## R8. Text only (FR-014)

- **Decision**:
  - In the Ember dashboard, tile tables are built with `buildColumnComponents(…, allowlist)` as `admin-dashboard-card.gjs` does. The allowlist is `badge, category, group, post, text, topic, user, url, reltime`. `html` and `json` columns fall back to the text cell. Titles are plain `{{…}}` bindings.
  - Share, embed and manage pages are server-rendered ERB with default escaping; no `raw`, `html_safe` or `sanitize` on tile data. `url` cells become links only for `http`/`https` URLs, with `rel="noopener noreferrer nofollow"`.
  - Delivery tables go through `ResultToMarkdown.escape_cell` as today.
- **Rationale**: `html$` columns are trusted markup written by an admin for admins and members; on a tile they would reach outside viewers.

## R9. Refresh (FR-015 – FR-019)

- **Decision**:
  - `Jobs::DataExplorer::ScheduleTileRefreshes` (`Jobs::Scheduled`, `every 1.minute`, `cluster_concurrency 1`) picks the tiles whose last attempt is older than 15 minutes (or that have none), oldest first, up to `capacity / 15` per run (13 with the default 200), and enqueues one `Jobs::DataExplorer::RefreshTile` each on the `low` queue. Spreading the cycle over fifteen one-minute slices is the "staggered schedule"; sites over capacity simply take longer to come round, and the age shown is always `refreshed_at`.
  - Only eligible tiles are picked: feature on, tile attached to a visible query, query shared with at least one group.
  - `RefreshTile` takes a `DistributedMutex` per tile, re-reads the tile, validates the saved parameters (R10), runs `DataExplorer.run_query(query, tile.params, limit:)` **with no `current_user`**, and writes the result or the failure. It does not call `Query#record_run!`, so background refreshes do not count as report runs (SC-011 compares runs with tile views) and do not keep hidden queries alive.
  - Saving a tile, importing, approving a pending report and "Refresh now" enqueue `RefreshTile` immediately; these do not count against the cycle capacity.
  - "Refresh now" is limited with `RateLimiter.new(nil, "data-explorer-tile-refresh-#{tile.id}", 1, 1.minute)` in the controller (the service skill keeps rate limits out of services).
  - A delivery that finds a tile older than 15 minutes runs the same refresh inline first (FR-026).
- **Failure kinds** stored on the result: `failed` (with the formatted database error), `timeout`, `params_invalid`, `too_large`. The reason is serialised to managers only.
- **Rationale**: Reuses the existing safeguards unchanged (FR-017) and has no dependency on any account.
- **Alternatives considered**: One job refreshing all due tiles in a loop (rejected: 200 tiles at up to 10 s each can exceed the cycle and blocks a worker). Sharing one result between tiles with the same report and parameters (deferred: an optimisation that complicates access removal).

## R10. Saved parameter checks (FR-011, FR-012)

- **Decision**: `Dashboards::TileParams.validate(query, params)` is the single check used when a tile is saved, imported, approved and refreshed:
  1. The query must have no internal parameter (`query.params.any?(&:internal?)`, i.e. `current_user_id`). Such a report is refused with an explanation, and the picker marks it as unavailable (FR-012).
  2. Keys must be declared parameters; unknown keys are rejected.
  3. Each declared parameter is cast with `Parameter#cast_to_ruby`, which enforces type, "required" (no default and not nullable) and, for record-backed types, that the referenced user, group, category, badge, topic or post exists. The first failure is reported with the parameter's identifier.
- **"Allowed list values"**: the spec asks for values to be checked against a parameter's list of allowed values. Data Explorer has no syntax to declare such a list today. In this plan the phrase is met by the checks the parameter types already imply (three-state booleans, record-backed ids, list types). No new SQL-comment syntax is introduced, because that would change report authoring, which is outside the feature. Listed under open items.
- **Report changed later**: if an admin edits the SQL so that the saved values no longer validate, the next refresh records `params_invalid`, keeps the last result, and stops refreshing until a manager fixes the tile (edge case in the spec).

## R11. Secret addresses (FR-028, FR-040, FR-047, D4, D6)

- **Decision**: Share links, embeds and manage links use one concern, `Dashboards::SecretAddress`:
  - Each row stores a random `secret_key` (`SecureRandom.hex(32)`) and `token_digest` (SHA-256 of the token, unique index).
  - The token placed in the URL is `HMAC-SHA256(k, "<purpose>:<site db>:<secret_key>")` in lowercase hex (64 characters), where `k` comes from `Rails.application.key_generator.generate_key("data-explorer-dashboards")` (the pattern `app/models/web_hook.rb:34` uses).
  - Lookup is by `token_digest`, so no comparison of secrets is needed and nothing sequential appears in an address.
  - Regenerating an address replaces `secret_key` and `token_digest`; the old address stops working in the same statement.
- **Rationale**: The manage link must be identical in every delivery and the embed snippet must be re-displayed, so the address must be reproducible; storing the usable address in plain text (as `UnsubscribeKey` does) would make every database backup a set of working public links to report data. With this scheme a backup alone cannot produce an address. 256 bits cannot be guessed, and addresses of different rows are unrelated.
- **Link-rewriting gateways** (SC-010): the token is a path segment made of `[0-9a-f]`, with no query string, fragment or case sensitivity; a `GET` never changes anything (R13).
- **Consequence to document for operators**: rotating the site's `secret_key_base` invalidates all share links, embed snippets and manage links, as it does sessions.
- **Alternatives considered**: Plain random tokens (rejected above). Signed, self-describing tokens (rejected: cannot be revoked individually without a lookup anyway, and are long).

## R12. Public pages are standalone, server-rendered and script-free

- **Decision**: Share link, embed, manage and colleague-confirmation pages are rendered by one plugin controller family (`Dashboards::Public::*Controller`) with `layout false` ERB views, modelled on `EmailController` (`app/controllers/email_controller.rb:4-9`) and the standalone share page at `plugins/discourse-ai/app/controllers/discourse_ai/ai_bot/shared_ai_conversations_controller.rb`. They skip `check_xhr`, `preload_json`, `redirect_to_login_if_required` and `redirect_to_profile_if_required`, so they work on login-required sites.
  - The Ember application is **not** booted: it would ship the site's preloaded data (settings, categories, groups) to outside viewers, against FR-034.
  - No JavaScript at all. Number tiles are text, tables are HTML tables, bar and line charts are inline SVG produced by a small server-side renderer (`Dashboards::SvgChart`) with the data table available underneath in a `<details>` element. The embed refreshes itself with `<meta http-equiv="refresh">`.
  - Headers on every response: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, and a restrictive `Content-Security-Policy` (`default-src 'none'`, images from the site and its CDN, one nonce'd inline stylesheet, `form-action 'self'`, `base-uri 'none'`).
  - Unknown, expired, revoked, suspended and disabled addresses all render the same generic page with status 404 and the same headers.
  - Per-IP `RateLimiter` on every public route (R19).
- **Rationale**: Smallest possible disclosure and attack surface; nothing a manager types or a report returns can become script because the pages have none and forbid it by policy.
- **Alternatives considered**: Ember route in embed mode (rejected for the disclosure above and for load time inside an iframe). A separate small JS bundle with Chart.js (rejected: plugins cannot ship a second entry bundle without build changes, and it needs `script-src`). Showing charts as tables on outside pages (kept as the fallback when a result is not chartable).

## R13. Manage links and "Add a colleague" (FR-028 – FR-031, D4, D5)

- **Decision**:
  - `GET /data-explorer/subscriptions/manage/:token` only renders. Changes are `POST`s from forms on that page (pause, resume, format, time, unsubscribe), protected by the normal CSRF token like the email unsubscribe page.
  - One extra endpoint accepts RFC 8058 one-click unsubscribe (`POST …/manage/:token/unsubscribe` with `List-Unsubscribe=One-Click`), without CSRF, as `EmailController` does for its own one-click route. It is the target of the `List-Unsubscribe` header on emails.
  - The page is generic (404) when the feature is off, the token is unknown, the recipient is removed or suspended, or — for a recipient with an account — the user is no longer an active member of the group (FR-038).
  - It shows the subscription's name, schedule and that recipient's settings. The name is the tile or dashboard title only while that recipient may still see it; otherwise a neutral label.
  - "Add a colleague" is rendered and accepted only when the recipient is an outside address added by a manager, the subscription allows it, and outside sharing is on. It creates an unconfirmed recipient (`added_via: colleague`) that counts toward the limit, sends a confirmation email, and notifies the managers. The colleague's own confirmation page is `GET` (shows a button) + `POST` (confirms). Unconfirmed rows are deleted after 7 days.
  - The response to "Add a colleague" is the same whether the address was new, already a recipient, or screened, so the page cannot be used to learn who else receives the subscription. The only distinct answer is "limit reached", which the spec requires.
- **Rationale**: Spec FR-029 (opening changes nothing), FR-030, FR-031.

## R14. Access removal (FR-036 – FR-038, D7)

Three layers, in order of authority:

1. **Live checks (authoritative, immediate)**. A share link or embed is served only if, at request time: the feature and outside sharing are on; the row is not revoked, expired or suspended; the tile's query is visible; the `QueryGroup` row the grant was created under (`query_group_id` stored on the grant) still exists for this tile's query and the dashboard's group; and the grant's responsible user is still a report manager of the group. Deliveries re-check each recipient and each tile the same way (FR-025).
   - Binding the grant to the **id** of the `QueryGroup` row makes "does not come back by itself" structural: un-sharing deletes the row, and sharing again creates a new id, so old links and embeds stay off until a manager re-enables them (which re-binds them).
2. **Hooks (prompt bookkeeping and notification)**.
   - One call, `Dashboards::ReportAccessChanged.call(query)`, is added as a step to the plugin's own write paths: `UpdateQuery`, `ReplaceQueryGroups`, `RemoveQueryGroups`, `DestroyQuery`, `QueryUpdater`, `QueryDestroyer`. It deletes stored results of that query's tiles on dashboards whose group lost the report, and marks their share links and embeds suspended (`report_access_removed`). Hiding a report does the same for all its tiles.
   - `on(:user_removed_from_group)`, `on(:user_destroyed)`, `on(:group_destroyed)` and an `after_commit` on `User` for `active` changes call `Dashboards::MembershipChanged` / `Dashboards::GroupRemoved`: delete the report-manager mark, delete the user's own recipient rows for that group's dashboard, suspend the outside sharing the person was responsible for (FR-037), and notify the remaining managers.
3. **Reconciliation job (safety net)**. `Jobs::DataExplorer::ReconcileDashboardAccess` runs every minute and applies the same rules from a few set-based queries, because several core paths fire no event (`GroupOwnerManager#remove` uses `update_all`; direct `GroupUser` deletion; site-setting changes). It also deletes tiles whose query row is gone, results of tiles nobody but admins can open, expired colleague invitations and old delivery files, and reads bounced email logs (R17).

- **Rationale**: Layer 1 alone already satisfies "at once" and SC-005/SC-006; layers 2 and 3 keep stored state and the Sharing panel truthful and send the notifications. No core class is monkey-patched.
- **Known limit**: if a report is un-shared and shared again through a path that bypasses the plugin's services (direct SQL), an old stored result up to 15 minutes old could be shown until the next refresh. Access has been granted again at that point, so nothing is disclosed that the viewer could not get by running the report.
- **Confirming a suspended item** (FR-037): a current report manager or admin takes responsibility; the grant's `responsible_user_id` and `query_group_id` are set to current values and the suspension is cleared, provided the tile is currently shareable.

## R15. Group activity log (FR-055) — one small core extension point

- **Finding**: `GroupHistory.actions` is a hard-coded enum of five actions (`app/models/group_history.rb:12-21`) with no plugin hook; the log is shown to group owners and admins at `/g/:name/manage/logs`, and action labels come from `js.group_histories.actions.<name>`.
- **Decision**: Add a generic registry to core so a plugin can register group-history actions: `DiscoursePluginRegistry` list + `Plugin::Instance#register_group_history_action(name, id)`, merged into `GroupHistory.actions`, with ids from 1000 upward reserved for plugins. The plugin registers its actions (listed in [data-model.md](./data-model.md#group-activity-log-entries)), supplies the labels in its `client.en.yml`, and writes rows through one helper, `Dashboards::ActivityLog.log(group:, acting_user:, action:, target_user: nil, subject: nil)`. Core comments describe the mechanism only and name no plugin.
- **What goes in the row**: `subject` holds a short, non-secret identifier (tile title, "share link #12", masked email such as `a…@example.org`). `prev_value`/`new_value` are redacted for non-admins by `BasicGroupHistorySerializer` unless the subject is allow-listed, so nothing sensitive is put there. Secrets, SQL text and full outside addresses are never logged here.
- **Actions by people without an account** (a colleague confirming, an address unsubscribing): `acting_user_id` is required, so these rows use the system user as actor and say so in `subject` ("confirmed by recipient").
- **Alternatives considered**: Prepending onto `GroupHistory.singleton_class` from the plugin (rejected: fragile monkey patch of a memoised enum). `StaffActionLogger#log_custom` (rejected: writes the staff action log, which group owners cannot see, so it does not meet "the group's activity log").

## R16. Subscriptions and scheduling (FR-020, FR-024 – FR-026)

- **Decision**:
  - A subscription holds the schedule (frequency, weekday or day of month, minutes after midnight, IANA timezone). Each recipient may override the time of day and holds `next_delivery_at` (UTC).
  - `Dashboards::Schedule.next_occurrence(subscription, recipient, after:)` computes the next local occurrence with `ActiveSupport::TimeZone`: "every weekday" is Monday–Friday in the subscription's timezone; monthly days 29–31 clamp to the last day of the month; a local time that does not exist on a DST change moves forward to the next valid instant, and one that occurs twice uses the first.
  - `Jobs::DataExplorer::DeliverDueSubscriptions` (every minute) claims due recipients with a conditional update (`UPDATE … SET next_delivery_at = :next WHERE id = :id AND next_delivery_at = :due`) and enqueues `Jobs::DataExplorer::DeliverSubscription` for each claimed recipient. The claim makes delivery at-most-once per occurrence even with overlapping runs; a recipient whose due time is more than 24 hours in the past is rescheduled without sending (no backlog burst after an outage or after the feature was off).
  - `DeliverSubscription` re-checks everything at send time (feature on; recipient not paused, suspended or unconfirmed; member recipients still active members; outside recipients only while outside sharing is on), refreshes stale tiles, builds the content for that recipient's audience, applies "Skip when empty", and sends.
- **Rationale**: Plain timezone arithmetic covers the four frequencies; the `rrule` gem used by the automation plugin has no per-timezone handling there and is not needed.
- **Alternatives considered**: Reusing the automation plugin's recurring trigger (rejected: Data Explorer must not depend on another plugin being enabled, and automations have no per-recipient state or access re-check).

## R17. Delivery (FR-023, FR-027, FR-056)

- **Personal messages**: `PostCreator` as `Discourse.system_user`, `archetype: private_message`, `target_usernames: [recipient]`, one message per recipient per delivery, so each is traceable as a message and each carries only that recipient's tiles and manage link. The plugin does not go through the automation plugin's `utils.send_pm`.
- **Email to outside addresses**: a plugin mailer (`DiscourseDataExplorer::DashboardMailer < ActionMailer::Base`, `include Email::BuildEmailHelper`) sent with `Email::Sender.new(message, :data_explorer_subscription).send`. `Email::Sender` writes the `EmailLog` row with `to_address` and no user (`lib/email/sender.rb:104`), which is the traceability FR-056 asks for. Outside addresses are **not** turned into staged users.
- **Subject**: `[%{site_title}] %{title} — %{date}`, date in the subscription's timezone.
- **Body**: per tile, heading, Markdown table of at most 100 rows built for the recipient's audience (R7), refresh age; then the reason sentence and the manage link.
- **CSV**:
  - Email: a real attachment set on the message (`attachments["<slug>.csv"] = …`). If the combined attachments exceed 5 MB the CSVs are left out and the email says so.
  - Personal message: **not** a regular upload. Today's automation uses `UploadCreator(type: "csv_export")`; with `secure_uploads` off (the default) such a file is served to anyone who has the URL (`UploadsController#show`), the URL is derived from the SHA-1 of the content (which can be brute-forced for small results), and it keeps working after the member leaves the group. Instead the CSV is stored as a **delivery file** (`data_explorer_delivery_files`) and the message links to `/data-explorer/delivery-files/:id.csv`, which requires the signed-in user to be the recipient of that delivery, still a member of the group and still allowed to see the tile. Delivery files are deleted after 30 days.
- **Site email switches**: with `disable_emails` set to `yes` or `non-staff`, `Email::Sender` drops mail to outside addresses silently; the delivery records a skipped reason on the recipient so managers can see why.
- **Bounces and unsubscribes**: `on(:email_bounce)` (fired by `Email::Receiver#handle_bounce`) and, for webhook-reported bounces which fire no event, a query over `EmailLog` rows of type `data_explorer_subscription` with `bounced: true` in the reconciliation job. A bounced outside recipient is removed and its slot is freed, with a log entry.
- **Notifications to managers and admins** (suspended sharing, colleague added, import needs approval): one system personal message per event to the current report managers (or to the `admins` group), built from `system_messages`-style locale strings in the plugin.

## R18. Export and import (FR-050 – FR-054, D2, D8)

- **File**: JSON, UTF-8, described by [contracts/dashboard-export.schema.json](./contracts/dashboard-export.schema.json). `format: "discourse-data-explorer-dashboard"`, `version: 1`. Served as an attachment named `<group name>.dcdashboard.json`. Export is refused to non-managers and logged.
- **Import is two stateless requests** carrying the same file: *preview* returns the plan and a `plan_digest` (SHA-256 over the file bytes, the dashboard's `lock_version` and the resolved plan); *confirm* recomputes the plan and applies it only if the digest still matches, so what the manager confirmed is what happens. Max file size 3 MB; JSON is parsed with a depth limit and validated field by field before any database work.
- **Resolving each tile's report** (FR-052):
  1. Candidates are the reports the importer could choose in "Add tile" (FR-009) — for an admin, every visible report.
  2. A candidate matches when its name is equal and its SQL is equal after normalising line endings and trailing whitespace. (Declared parameters derive from the SQL; the description is not part of the match.)
  3. A tile exported with a name only (a report that was not shared with the source group) can only match an existing candidate; if none matches the import fails for that tile.
  4. No match + admin importer → the report will be created (owner: the admin; tagged `imported` through the existing `QueryTag` mechanism) and shared with the dashboard's group.
  5. No match + non-admin importer → a **pending report** row holds the definition; the tile points at it and shows "Waiting for admin approval". Its SQL is stored, never executed.
- **All-or-nothing**: validation of the whole file (version, sizes, enums, tile count, FR-011/FR-012 for every tile against the matched or declared SQL) happens before a single transaction that deletes the old tiles (with their links, embeds and tile subscriptions), creates the new ones and bumps `lock_version`. Any failure reports the tile index and field and changes nothing.
- **Approval**: admins see pending reports with the full SQL on a Data Explorer admin page and approve or reject each. Approval carries the SQL digest the admin was shown; if the pending row changed, it is refused. Approving creates the query and its `QueryGroup`, attaches the waiting tiles and enqueues their refresh; rejecting deletes the waiting tiles. Both are logged in the group log.
- **Rationale**: D2 — no text supplied by a non-admin ever becomes runnable without an admin reading it (FR-006, SC-009).
- **Alternatives considered**: Core's review queue (`register_reviewable_type`) for approvals (rejected: the queue is a moderation surface that moderators and category moderators work in, the item is a block of SQL for admins only, and the Data Explorer admin page is needed anyway for FR-035). Storing the uploaded file server-side between preview and confirm (rejected: needs cleanup and another secret).

## R19. Rate limits

| Action | Limit | Key |
|---|---|---|
| "Refresh now" | 1 per minute | tile |
| Public share / embed / manage / confirm `GET` | 60 per minute | IP |
| Unknown-token responses on public routes | 20 per minute, then 429 | IP |
| Manage `POST`s | 10 per minute | IP, and 30 per day per recipient |
| "Add a colleague" | 3 per day per inviting recipient; 10 per day per IP; 1 confirmation email per address per day | recipient / IP / address |
| Import preview / confirm | 10 per minute | user |
| Share link creation | 20 per hour | user |

All use `RateLimiter` in controller `before_action`s (`apply_limit_to_staff: true` where a signed-in user is the key).

## R20. Dashboard UI

- **Routes**: under the existing `group.reports` route: `index` becomes the dashboard, a new static `list` route (`/g/:name/reports/list`) hosts today's list, `show` (`/:query_id`) is unchanged. `templates/group/reports.gjs` gains the two tabs (`DHorizontalOverflowNav` + `DNavItem`). When the feature is off the index route renders the list exactly as today, so existing URLs and `spec/system/reports_spec.rb` keep passing; when it is on and the group has no report, the Dashboard tab is not shown.
- **Server paths**: JSON endpoints use distinct static segments (`/g/:group_name/reports/dashboard…`, `/report-managers…`) declared **before** the existing `/g/:group_name/reports/:id` route, which has no id constraint.
- **Grid**: CSS grid, four columns on desktop (two on narrow screens, one on mobile), tiles span 1×1, 2×1 or 2×2 and flow in `position` order. BEM block `de-dashboard`.
- **Rearranging**: `DReorderableList` (`frontend/discourse/app/ui-kit/d-reorderable-list.gts`) with `@controls="manual"` handles, which provides drag, a move menu, keyboard support and announcements. Its documentation targets lists; if it cannot drive a CSS grid, the fallback is the `dDragAndDropSource` / `dDragAndDropTarget` modifiers plus a move menu. To be verified at the start of implementation; either way no new drag code is hand-rolled.
- **Tiles**: table → the existing column components with the allowlist of R8; bar/line → the existing `DataExplorerChart` with `chart-helpers.js`; number → `DStatTiles`. A visualization that does not fit the result falls back to a table, with a notice for managers.
- **Forms and dialogs**: `DModal` + FormKit for tile, subscription, share link and import dialogs; parameter entry reuses `ParamInputForm` (it renders its own `<Form>`, so it is placed beside, not inside, the tile form); `TimezoneInput` and `DTimeInput` for schedules; `dialog` service for the FR-039/FR-048 confirmations; `DCopyButton` for links and the snippet; `DEmptyState` for an empty dashboard.
- **Admin page**: a "Dashboards" tab in the Data Explorer admin area (`admin-plugins/show/explorer`) listing share links, embeds, outside recipients and pending reports, built per `.skills/discourse-admin-ui`.

## R21. Embeds (FR-044 – FR-049, D6)

- **Decision**: `GET /data-explorer/embed/:token`. The response removes `X-Frame-Options` and sets its own `Content-Security-Policy` whose `frame-ancestors` lists exactly the origins from `EmbeddableHost` (the list admins maintain for embedded comments), regardless of `embed_any_origin`. With no host in the list, embedding cannot be turned on and existing embeds render the generic page.
- The `Referer` header is **not** consulted for access (it is requester-supplied and often absent). Access is the secret address plus the live checks of R14; the host list controls where a browser will display the frame.
- `?scheme=light|dark` selects a colour scheme class; anything else uses the default (`prefers-color-scheme`).
- "Open in Discourse" is rendered only when the request carries a session for a user who may see the tile. In a cross-site iframe the session cookie is usually not sent, so most viewers will not see it; that is the intended reading of "recognised as a signed-in member". Because the page can differ per viewer it is never cached.
- Turning embedding on requires `acknowledged: true` in the request after the FR-048 notice; the server refuses otherwise.
- The snippet shown to managers is `<iframe src="…/data-explorer/embed/<token>" width="600" height="400" loading="lazy" referrerpolicy="no-referrer" title="…"></iframe>`.

## R22. Measuring use (SC-011, SC-013)

- **Decision**: A daily-distinct table `data_explorer_dashboard_views (dashboard_id, user_id, viewed_on)` written with an upsert when a member loads the dashboard, and `view_count` on share links. Weekly active viewers per group is a `COUNT(DISTINCT user_id)` over seven days and is queryable by Data Explorer itself. Report runs are already counted in `data_explorer_query_stats`.
- **Alternatives considered**: Counting every view (rejected: write on every read, and the metric only needs distinct viewers).

## R23. Testing approach

- **RSpec** (`bin/rspec DE/spec/...`): model specs; service specs with the service matchers (`.skills/discourse-service-authoring`, `.skills/discourse-writing-rspec-tests`); request specs for every endpoint including an access matrix (anonymous, non-member, member, marked manager, owner, admin × each route) and enumeration tests for every secret address (SC-007); job specs with frozen time for refresh capacity, schedule arithmetic (DST, month ends) and the reconciliation rules; a spec asserting zero query executions on dashboard, share and embed views (SC-002); card-visibility specs per audience (SC-008); import specs asserting no `Query` row is created by a non-admin (SC-009).
- **QUnit** (`bin/qunit DE/test/javascripts/...`): component tests for the tile renderers (including that an `html$` column is shown as text), the tile and subscription forms, and the route tabs.
- **System specs**: the P1 journey (build a three-tile dashboard, a member views it), share link while signed out, and the manage page without signing in, with page objects under `DE/spec/system/page_objects/`.
- **Lint**: `bin/lint --fix` on changed files once implementation is complete.

---

## Open items for confirmation

None of these blocks implementation; each has a decision above that can be changed in one place.

1. **Spec decisions D1–D9** still need the PM and the Data Explorer maintainer, as the spec says. This plan implements them as written.
2. **"Allowed list values" (R10)**: there is no such declaration in Data Explorer. Confirm that the existing type checks are what was meant, or schedule the new parameter syntax as its own feature.
3. **Feature switch as an upcoming change (R4)**: needs status, impact and audience from the product owner if wanted.
4. **JSON:API Kit (R2)**: the dashboard endpoints are deliberately outside the Kit. If they should move onto it, `@discourse/dev-xp` needs to coordinate the framework additions with the owner first.
5. **Core extension point for group-history actions (R15)**: a small core change; needs a core reviewer's agreement on the plugin-id range.
6. **`DReorderableList` on a CSS grid (R20)**: verify first; fallback named.
7. **Charts on outside pages as server-rendered SVG (R12)**: visually simpler than the in-app Chart.js charts. Confirm this is acceptable for the intranet design partner.
8. **CSV in personal messages as an access-checked delivery file (R17)** rather than an upload, which differs from the existing automation's behaviour (the automation itself is unchanged).
