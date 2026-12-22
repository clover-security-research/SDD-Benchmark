# Research: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Phase 0 decisions for the plan. Nobody was available to answer questions, so every open point below was decided from the existing code in `plugins/discourse-data-explorer`, core Discourse conventions (`CLAUDE.md`, `docs/developer-guides`), and the spec's decisions D1–D8. Each entry uses Decision / Rationale / Alternatives considered.

The spec's D1–D8 deviations from the PRD are taken as given; the plan implements them and does not re-open them.

---

## R1. Where the code lives, and whether to use the JSON:API Kit

**Decision**: Build everything inside the bundled plugin `plugins/discourse-data-explorer`. Group-member, manager and public endpoints are classic Rails controllers (`ApplicationController`) that call `Service::Base` services. They sit next to the existing `/g/:group_name/reports*` endpoints in `QueryController`. The JSON:API Kit (`lib/json_api_kit`, owner `@Flink` per `CODEOWNERS`) is not changed and is not used for the new endpoints.

There is one small, generic core change: a plugin extension point for group-history actions (see R12). It does not touch any Kit-owned path.

**Rationale**:
- The plugin uses the Kit only for the admin-only `/api/data-explorer/*` resources (`QueriesController`, `CachedResultsController`). The group Reports surface the dashboard extends (`group_reports_index/show/run`) is classic JSON, and the frontend `group/reports` routes call it with `ajax`.
- Three of the new surfaces are not resource CRUD: share links, embeds and manage pages are anonymous, token-addressed, server-rendered HTML that need custom framing headers. Building them on the Kit would mean asking the owner for framework changes. `CLAUDE.md` forbids those changes without approval, and nobody can give approval here.
- Classic controllers plus services follow the documented service-object pattern (`docs/developer-guides/docs/03-code-internals/20-service-objects.md`).

**Alternatives considered**:
- *Kit resources for dashboards and tiles*: possible for read-only member access later. Not used for v1 because writes need custom policy failures (tile limit, refresh rate limit, parameter validation per declared param), and the Kit's write path is still evolving. If the Kit grows these features, a follow-up can add read-only resources (`DashboardResource`, `TileResource`) without changing the database.
- *A new standalone plugin*: rejected. The spec says the feature ships inside Data Explorer and reuses its models, runner, parameters and result rendering.

---

## R2. Where tile results are stored

**Decision**: Store results in a new Postgres table, `data_explorer_dashboard_tile_results`, with one row per tile. Each row holds `columns` (jsonb), `column_types` (int[] of PG type OIDs), `rows` (jsonb, capped at `data_explorer_query_result_limit`), `row_count`, `duration_ms`, `refreshed_at`, and error metadata (`last_error`, `last_error_at`). The existing Redis `QueryResultCache` is not used.

**Rationale**:
- `QueryResultCache` keys entries per user (`visibility_scope`), sets a 24 h TTL and evicts at 50 entries or 200 KB. Tiles need one shared, durable result per tile that every surface reads (FR-012) and that survives a Redis flush. Otherwise a flush would make every tile show "Waiting for first refresh".
- A single indexed read of ≤ 24 rows by `tile_id` keeps the 12-tile dashboard well under the 400 ms p95 target (SC-001).
- Storing column type OIDs lets the existing `DataExplorer.add_extra_data` and `ResultToMarkdown` code run on stored results through a small adapter (R5), without a live `PG::Result`.

**Alternatives considered**:
- *Redis only*: rejected because it is volatile and evicts entries, and its per-user keys conflict with "every member sees the same tile".
- *Uploads/S3 blobs*: rejected as unneeded I/O and harder cleanup. Results are capped by the existing row limit.

---

## R3. Background refresh scheduling (FR-013, SC-002)

**Decision**: Add a scheduled job `Jobs::DataExplorer::ScheduleDashboardTileRefreshes` that runs `every 1.minute`. Each run selects eligible active tiles whose `refreshed_at` is NULL or older than 15 minutes, ordered `refreshed_at ASC NULLS FIRST`, limited to `ceil(cap / 15)` tiles. The cap comes from the hidden setting `data_explorer_dashboards_refresh_cap`, default 200 per 15 minutes. The job enqueues one `Jobs::DataExplorer::RefreshDashboardTile` per selected tile. Each refresh job takes a `DistributedMutex` per tile and re-checks eligibility before running the report.

**Rationale**: Running every minute with a per-run slice spreads load evenly, which gives the spec's "staggered schedule" for sites over the cap without extra machinery. Oldest-first ordering follows the spec's backlog edge case. The per-tile mutex stops a scheduled refresh and **Refresh now** from running the same tile at once.

**Alternatives considered**:
- *One job every 15 minutes refreshing up to 200*: rejected because it sends bursty load to the database and gives worse refresh ages at the cap.
- *A per-tile scheduled job (`Jobs.enqueue_in`)*: rejected because it is hard to cap per site and drifts after deploys or queue backlogs.

---

## R4. Refresh identity, and reports that use `current_user_id`

**Decision**: A refresh runs `DataExplorer.run_query(query, tile.params, current_user: tile.refresh_user, limit: SiteSetting.data_explorer_query_result_limit)` inside the existing read-only transaction with the 10 s timeout. Before each run, `TileEligibility` checks all of the following:
- the refresh user is an admin or a report manager of the group
- the refresh user is active, not suspended and not staged
- the query is not hidden
- the query is shared with the group (`data_explorer_query_groups`)
- the saved parameters still validate

If any check fails, the job sets the tile status (`needs_resave`, `params_invalid`) without running the report.

Reports that declare internal (system-injected) parameters (`Parameter.internal_types`, currently `current_user_id`) cannot be used for tiles. They do not appear in the picker, saving them is refused, and imports reject them.

**Rationale**:
- FR-014 and FR-016 define the refresh identity, and D7 requires the eligibility checks.
- A `current_user_id` report returns data about whoever runs it. On a shared tile it would publish the manager's personal rows to every member and, through share links or embeds, to the public. The plugin already treats such queries as uncacheable (`QueryRunner.cacheable?`), so excluding them keeps the same reasoning.

**Alternatives considered**:
- *Bind `current_user_id` to the viewer at view time*: rejected because it would mean running reports on view, which breaks FR-012.
- *Run as system user*: rejected because it contradicts FR-014 and loses the "taking access away works" link to the manager (D7).

---

## R5. Related-object cards on stored results (FR-009, D2)

**Decision**: Resolve relations when the result is read, not when it is refreshed. A `StoredResult` value object exposes the subset of the `PG::Result` interface that `DataExplorer.add_extra_data` and `ResultToMarkdown` use (`fields`, `ftype(i)`, `column_values(i)`, `values`, `ntuples`, `each`). The guardian depends on the surface:

| Surface | Guardian used |
|---|---|
| Group dashboard and tile JSON | `Guardian.new(viewer)` (a member or admin; never the refresh user) |
| Share link, embed, email-only delivery | `Guardian.new(nil)` (anonymous) |
| PM to an account recipient | anonymous guardian (see below) |

The dashboard endpoint batches relation lookups: it calls `add_extra_data` once per tile, but only on the first 100 displayed rows.

**Rationale**:
- D2 forbids rendering cards with the creator's privileges. The viewer's own guardian can never show more than the viewer could see anyway, and it matches today's Reports tab (`ResultFormatConverter#to_json` uses the current user's guardian). Using anonymous for public surfaces is exactly what FR-009 asks for.
- PMs use the anonymous guardian so that a PM forwarded or quoted later never carries more than public metadata, and so that one rendering can be shared by all recipients of a delivery. This is stricter than FR-009 requires, which is acceptable.
- Limiting relation lookups to 100 rows keeps the cost bounded and matches the 100-row display cap.

**Alternatives considered**:
- *Precompute relations at refresh with a synthetic "ordinary member" guardian*: rejected. No such principal exists in core, and a fake one would drift from real permissions such as category group moderators or secure categories.
- *Precompute with the refresh user's guardian*: rejected because D2 forbids it.

---

## R6. Unguessable secrets (FR-022, FR-030, FR-033, SC-009)

**Decision**:
- **Share link tokens and recipient manage tokens** are derived as `token = Base64url(HMAC-SHA256(Rails.application.secret_key_base, "<purpose>:<record id>:<nonce>"))`, where `nonce` is 32 random bytes stored in the row. The database also stores a `token_digest` (SHA-256 of the token), and lookups go only by digest. The same recipient therefore gets the same manage link in every delivery (FR-022), and managers can copy a share link again from the Sharing panel. A database dump alone does not reveal working URLs.
- **Embed identifier** is a separate random `embed_key` (`SecureRandom.urlsafe_base64(24)`) stored on the tile and replaced on **Regenerate**. It is not a secret against an embedding page, but it cannot be enumerated.
- Lookups compare digests through an indexed equality, not by comparing tokens in Ruby. Unknown, expired, revoked and ineligible tokens all render the same "This link is no longer available" response with the same status (404).

**Rationale**: This meets D3 and D5 and SC-009 (no enumeration), while still allowing stable links. Rotating the nonce revokes a link without touching others.

**Alternatives considered**:
- *Store the plaintext random token*: works, but a database leak would expose live links. The HMAC derivation costs almost nothing.
- *Signed tokens with no storage (MessageVerifier)*: rejected because they cannot be revoked individually without a denylist, and they expose ids inside the token.

---

## R7. Rate limits

**Decision**: Use the core `RateLimiter` for the following:
- **Refresh now**: one per tile per minute, keyed by tile and not by user, so two managers cannot double it (FR-015). The 429 response includes `wait_seconds` for the retry message.
- **Share link and manage token lookups**: 20 per minute per IP, plus 200 per hour per IP. Over-limit requests get the same "no longer available" page with status 429.
- **Embed requests**: 120 per minute per IP. Embeds are legitimately refreshed by intranet pages every 15 minutes.
- **Add a colleague**: 5 per hour per recipient token.
- **Request a report for this group**: 3 per day per user per group.

**Rationale**: This covers FR-015 and FR-030, and limits enumeration and spam. The core `RateLimiter` is already used in this plugin (`generate_with_ai`, `QueryRunRateLimiter`).

**Alternatives considered**: Rack-level throttling (the core `Middleware::RequestTracker` limits) is too coarse and is not keyed by feature.

---

## R8. Intranet embeds and framing (FR-031–FR-035, D5)

**Decision**:
- The route `GET /reports/embed/tiles/:embed_key` goes to `DiscourseDataExplorer::Dashboards::EmbedsController`, rendered with a plugin layout derived from core `embed.html.erb`.
- The controller skips `check_xhr`, `preload_json`, `redirect_to_login_if_required` and `redirect_to_profile_if_required`.
- It requires all of the following:
  - dashboards are enabled
  - `tile.embed_enabled` is set
  - the `Referer` host is in `data_explorer_dashboards_embed_hosts` (exact host match, port-insensitive, scheme http/https)
  - when present, `Sec-Fetch-Dest` is `iframe`
  - the tile passes `TileEligibility.public?` (FR-029 rules)
- If any check fails, it renders the empty "not available" page with no tile data.
- On success, it removes `X-Frame-Options` and sets its own `Content-Security-Policy`. This policy is the site policy from `ContentSecurityPolicy.policy(...)`, with `frame-ancestors` replaced by the allowed hosts (`https://host http://host`). `ContentSecurityPolicy::Middleware` leaves responses alone when a CSP header is already present, so the restriction holds even when the site has CSP disabled.
- `embed_any_origin` and `EmbeddableHost` are deliberately ignored (FR-032).
- `?scheme=dark` selects the dark color scheme through the site's dark scheme stylesheet.
- **Open in Discourse** appears when `current_user` (from cookies, if the browser sends them) can see the group's dashboard.

**Rationale**: Browsers enforce `frame-ancestors`, which stops copied snippets from rendering on other hosts (US6 AS4). The Referer check plus the unguessable key cover non-browser direct requests, as far as is practical (D5 accepts that Referer can be forged, and the Sharing panel warns about this).

**Alternatives considered**:
- *Reuse `EmbeddableHost`*: rejected because FR-032 and D5 forbid it.
- *postMessage token handshake*: unnecessary complexity for v1.

---

## R9. Public page rendering (share links, embeds, manage pages)

**Decision**: These pages are server-rendered ERB views in the plugin (`app/views/discourse_data_explorer/dashboards/...`). Share and manage pages use the core `no_ember` layout, and embeds use the plugin embed layout. They do not run inside the Ember app, so they work on `login_required` sites and in iframes, and they load no app JavaScript.

What each visualization renders on these pages:
- **Table**: an HTML table of the first 100 rows with a "Showing 100 of N rows" note.
- **Number**: the first column of the first row.
- **Bar and line charts**: a server-generated inline SVG (a small helper, `Dashboards::SvgChart`) that uses the same first-column-label / numeric-series convention as `data-explorer-chart.gjs` and `lib/chart-helpers.js`, plus a visually hidden table for accessibility.

**Download CSV** on share links is `GET /reports/share/:token.csv`, built from the stored result.

**Rationale**: `EmailController` (unsubscribe) uses this same no-Ember pattern for anonymous, token-addressed pages. Rendering on the server meets "opening never runs a report" trivially and keeps the CSP simple, because no inline scripts are needed.

**Alternatives considered**:
- *Ember routes*: rejected because they do not work for anonymous visitors on `login_required` sites and are heavy inside iframes.
- *Loading Chart.js on public pages*: rejected because it adds JavaScript and CSP surface for little gain.

---

## R10. Subscription scheduling, timezones and DST (FR-017, FR-025, D8)

**Decision**:
- The schedule lives on `data_explorer_dashboard_subscriptions`: `frequency` (`daily`, `weekdays`, `weekly`, `monthly`), `time_of_day` (minutes after midnight), `day_of_week` (0–6, used for weekly, default Monday), and `timezone` (an IANA name validated against `ActiveSupport::TimeZone`).
- Each recipient row has an optional personal `time_of_day` override and its own `next_delivery_at` (UTC). The scheduled job therefore picks up due *recipients*, not subscriptions, which gives D8 directly.
- `Dashboards::NextDeliveryCalculator` computes the next occurrence using `TZInfo`. A nonexistent local time (spring-forward) is moved to the first valid minute after the gap. For an ambiguous local time (fall-back), the earlier offset is used, so the delivery is sent once. "Monthly" always means the 1st. "Weekdays" means Monday–Friday in the subscription's timezone.
- `Jobs::DataExplorer::DeliverDueSubscriptions` runs `every 1.minute`. It claims due recipients in batches (`UPDATE ... SET next_delivery_at = <next> ... RETURNING`) so a delivery cannot be sent twice, groups them by `(subscription, effective time)`, and enqueues `Jobs::DataExplorer::DeliverSubscription` with the recipient ids.

**Rationale**: Per-recipient `next_delivery_at` makes D8 trivial and lets claiming be atomic. One-minute granularity meets "99% within 10 minutes" (SC-004) with plenty of headroom.

**Alternatives considered**:
- *Reuse discourse-automation's `recurring` trigger*: rejected because it is a separate plugin that is not guaranteed to be enabled. Its schedules are admin-only and per automation, not per recipient.
- *Cron strings*: more than v1's four frequencies need, and harder to validate.

---

## R11. Delivery channels, email logging and bounces (FR-019, FR-026, bounce edge case)

**Decision**:
- **Account recipients**: `PostCreator.create!(Discourse.system_user, archetype: private_message, target_usernames: ..., raw: ...)`, one PM per recipient. This follows the existing `ReportGenerator.build_report_pms` pattern. The raw markdown comes from `ResultToMarkdown` over a `StoredResult` truncated to 100 rows. If CSV is chosen, a CSV upload is created with the existing `ReportGenerator.create_csv_upload` approach (it requires `csv` in `authorized_extensions`; otherwise the CSV is omitted and the message says so).
- **Email-only recipients**: a plugin mailer, `DiscourseDataExplorer::DashboardSubscriptionMailer < ActionMailer::Base`, sent with `Email::Sender.new(message, :data_explorer_dashboard_subscription).send`. This creates an `EmailLog` with a `bounce_key`, which satisfies FR-026. The CSV is attached directly. The email carries `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (RFC 8058, POST only) pointing at the recipient's manage token.
- **Subject**: `[<site title>] <dashboard or tile title> — <date>`, from the plugin's `server.en.yml`.
- **Eligibility at delivery** (FR-021) is re-checked in `Dashboards::DeliverSubscription` (a service) immediately before sending.
- **Stale tiles** (older than 15 minutes) get one synchronous refresh attempt before delivery, using the tile mutex with a short wait. If that fails, the last good result is sent with its real age.
- **Bounces**: the plugin listens to `DiscourseEvent :email_bounce` (raised in `Email::Receiver#handle_bounce`). If the `EmailLog` email type is `data_explorer_dashboard_subscription`, it adds `soft_bounce_score` or `hard_bounce_score` to the matching recipient's `bounce_score`. When the score reaches `SiteSetting.bounce_score_threshold`, the recipient is paused with `paused_reason = "bounced"`.

**Rationale**: This reuses core email logging and bounce processing (account bounce scores are per user, which does not apply to email-only recipients). The PM-from-system pattern already exists in the plugin.

**Alternatives considered**:
- *Staged users for email-only recipients*: rejected because it would create accounts and could reveal whether an address belongs to an account (spec edge case: "no account is disclosed").

---

## R12. Group activity log entries (FR-042)

**Decision**: Add a small, generic core extension point: `Plugin::Instance#register_group_history_action(name, id)`. It is backed by a `DiscoursePluginRegistry` set that `GroupHistory.actions` merges into its `Enum`. Plugins must pick ids ≥ 1000 so they cannot collide with core's ids. The plugin registers actions such as `data_explorer_report_manager_added` (1001) and so on; see [data-model.md](./data-model.md#grouphistory-actions). Labels go in the plugin's `client.en.yml` under the existing `groups.manage.logs.*` key path, which the group logs page already uses to translate action names.

`acting_user_id` is NOT NULL, so actions taken through a manage link record `Discourse.system_user` as the acting user, `subject = "manage_link"`, and the recipient's masked address in `new_value` (for example `a***@example.com`).

**Rationale**: FR-042 names the group's activity log specifically. `GroupHistory.actions` is a closed `Enum` in core with no plugin hook, and `GroupActionLogger` is the logging path. The change is generic, and its comments and docs describe the mechanism without naming the feature, per `CLAUDE.md`. It is not a Kit path, so no Kit approval is needed.

**Alternatives considered**:
- *Log everything as `change_group_setting` with a custom `subject`*: rejected because it misleads and the entries cannot be filtered.
- *A plugin-only audit table shown on the Reports tab*: rejected because it would not appear in the group's existing logs, contradicting FR-042.

---

## R13. Imports and admin approval of missing reports (FR-036–FR-041, D6)

**Decision**:
- **Export** is `GET /g/:group_name/reports/dashboard/export.json`. It returns `Content-Disposition: attachment; filename=<group>.dcdashboard.json` in the format version 1 schema from [contracts/dcdashboard-file.md](./contracts/dcdashboard-file.md).
- **Import** has two steps:
  1. `POST .../import/preview`. It accepts a multipart upload, enforces a size limit (`data_explorer_dashboards_max_import_bytes`, hidden, default 512 KB), and parses the file with `JSON.parse(max_nesting: 10)`. The schema is validated with the core `JSONSchemer` (already used by MCP tool schemas), with `additionalProperties: false`. The step returns a resolution plan that marks each tile `attach`, `pending_approval` or `admin_create`, plus any errors. Nothing is written.
  2. `POST .../import` with the same file and `confirm: true`. This re-runs validation and resolution inside one transaction, replaces the tiles and layout, and creates approval items. If any check fails, the whole transaction rolls back (FR-040).
- **Matching** (FR-038) uses the query name plus SQL compared after normalizing line endings and trimming whitespace, otherwise byte-identical. Non-admins search only `Query.for_group(group)`. Admins search any non-hidden query and, on confirm, share the match with the group.
- **Pending approval**: a plugin reviewable, `ReviewableDashboardImportedReport < Reviewable`, registered with `register_reviewable_type`. It is created with `reviewable_by_moderator: false`, so only admins see it, and its `payload` holds the name, description, SQL and target group. It has two actions:
  - **Approve**: run the existing `CreateQuery` service as the approving admin, with tag `imported-dashboard` and `group_ids: [group.id]`. Then attach and activate every tile waiting on this reviewable.
  - **Reject**: mark the waiting tiles `rejected` (still no data). Managers can remove them.

  The review queue shows the SQL as a code block.
- Tiles in `pending_approval` keep their saved parameters and visualization, but parameter validation against declared params happens at import time, using `Parameter.create_from_sql(file_sql)`.

**Rationale**: D6 requires that non-admins never cause new SQL to run. Reviewables give admins a one-step approve/reject with notification badges at no extra cost. Strict JSON schema validation covers the "untrusted file" edge case and FR-041.

**Alternatives considered**:
- *Admin PM with a link to Data Explorer prefilled*: rejected because it is not one-step and attaching tiles would have to be done by hand.
- *Custom admin page*: rejected because the review queue already exists, notifies admins and keeps history.

---

## R14. Report managers (FR-003, FR-004, US8)

**Decision**: Add a table `data_explorer_report_managers (group_id, user_id, designated_by_id)` with a unique key on `(group_id, user_id)`. `DashboardGuardian` (a plugin module mixed into `Guardian` with `add_to_class`) defines the permission checks:
- `can_manage_group_dashboard?(group)`: true for admins, group owners (`group_users.owner`), and designated users who are *still members*. It joins `group_users` so that the designation lapses on leave even if cleanup has not run yet.
- `can_designate_report_managers?(group)`: true for admins and owners.

An event handler on `:user_removed_from_group` deletes the row, and one on `:group_destroyed` purges all dashboard data through a job.

**Rationale**: This follows the existing `add_to_class(:guardian, ...)` approach in `plugin.rb`. Checking membership at query time means revocation takes effect immediately (SC-008), whether or not the event cleanup succeeds.

**Alternatives considered**: A `group_users` custom column was rejected because it would change the core schema and would not record who made the designation.

---

## R15. Frontend architecture

**Decision**:
- **Routes** (in `group-reports-route-map.js`):
  - `group.reports.index` becomes the **Dashboard** tab when `siteSettings.data_explorer_dashboards_enabled`. Otherwise it stays the current list.
  - A new `group.reports.list` route (`/g/:name/reports/list`) shows the existing list.
  - The existing `group.reports.show` (`/:query_id`) is unchanged; the numeric constraint is kept in its model hook.
  - Tabs use the ui-kit horizontal nav primitives.
- **Components** go in `assets/javascripts/discourse/components/dashboard/`:
  - `dashboard-grid.gjs`: CSS grid; reordering uses `dDragAndDropSource` / `dDragAndDropTarget` from `discourse/ui-kit/modifiers`.
  - `dashboard-tile.gjs`: renders by visualization, reusing `data-explorer-chart.gjs` and the existing `query-result` table rendering.
  - `tile-status.gjs`, `refresh-age.gjs`: refresh age uses `dAgeWithTooltip`.
  - FormKit modals: `modal/tile-editor.gjs` (parameter fields reuse `param-input-form.gjs` field definitions), `modal/subscribe.gjs`, `modal/sharing.gjs`, `modal/import-dashboard.gjs`, `modal/report-managers.gjs`, and `modal/request-report.gjs`.
- **Data access**: a thin `lib/dashboard-api.js` (`ajax` wrapper) and tracked plain classes. This matches how `group/reports` already loads data. WarpDrive models are not introduced in v1.
- **Styles**: BEM under `.report-dashboard`, `.report-dashboard__tile`, `.report-dashboard__tile.--size-2x2`, in a new `assets/stylesheets/report-dashboards.scss` registered in `plugin.rb`.
- **Strings**: all new display strings go in `config/locales/client.en.yml` and `server.en.yml`, in sentence case, using placeholders.

**Rationale**: This follows `CLAUDE.md` (ui-kit primitives, FormKit, BEM, translatable strings) and the existing plugin layout. Reusing chart and result components keeps the dashboard looking the same as the existing report pages.

**Alternatives considered**:
- *WarpDrive models*: the plugin has a WarpDrive schema only for admin queries. Introducing WarpDrive for group dashboards adds learning cost with no clear benefit for v1. This can be revisited.
- *A third-party grid library*: rejected because `CLAUDE.md` asks for ui-kit primitives, and plugins cannot import npm modules directly.

---

## R16. Site settings (FR-043)

**Decision**: Add to `plugins/discourse-data-explorer/config/settings.yml`:

| Setting | Type | Default | Client | Notes |
|---|---|---|---|---|
| `data_explorer_dashboards_enabled` | bool | false | yes | Master switch (FR-001). |
| `data_explorer_dashboards_max_tiles` | integer | 24 | yes | min 1, max 100 (FR-006). |
| `data_explorer_dashboards_max_outside_recipients` | integer | 10 | yes | min 0, max 100 (FR-018). |
| `data_explorer_dashboards_embed_hosts` | host_list | "" | yes | Report embedding hosts (FR-032). |
| `data_explorer_dashboards_refresh_cap` | integer | 200 | no, hidden | Tiles per 15 minutes (FR-013). |
| `data_explorer_dashboards_max_import_bytes` | integer | 524288 | no, hidden | FR-041. |

All settings use `area: "data_explorer"` where applicable, follow the `discourse-site-settings` skill conventions, and have descriptions in `config/locales/server.en.yml`.

**Rationale**: These are the four admin settings FR-043 requires, plus two hidden operational limits.

**Alternatives considered**: A separate admin page for embed hosts was rejected because a `host_list` site setting is the idiomatic, auditable option (staff action log).

---

## R17. Performance approach (SC-001, G6)

**Decision**: `GET /g/:group_name/reports/dashboard.json` runs a constant number of queries, whatever the tile count:
1. load the group plus the membership and manager check
2. load the dashboard and its tiles, with `includes(:query, :result)`
3. check sharing with one `pluck` of the shared query ids for the group
4. resolve relations with batched lookups for the first 100 rows

It never calls `DataExplorer.run_query`. A request spec asserts that tile count does not change the query count (`track_sql_queries`) and that `DataExplorer.run_query` is never called.

**Rationale**: SC-001 and FR-012.

**Alternatives considered**: Caching the whole serialized dashboard per viewer in Redis is not needed at this scale; it can be added if profiling shows a need.

---

## R18. Testing strategy

**Decision**:
- **RSpec**: model specs; service specs (one per `Service::Base` service, following the `discourse-service-authoring` skill); request specs for every endpoint in [contracts/http-api.md](./contracts/http-api.md); job specs (refresh, scheduling, delivery, bounce handling); a security spec (enumeration, revocation, framing headers, non-admin import never creates queries); and system specs with page objects for US1, US2, US3, US5, US7 and US8.
- **QUnit**: component tests for `dashboard-tile`, `dashboard-grid` reordering, the tile editor validation display and the subscribe modal; acceptance tests for the tabs.
- **Tooling**: run with `bin/rspec plugins/discourse-data-explorer/spec/...` and `bin/qunit plugins/discourse-data-explorer/test/javascripts/...`, and lint with `bin/lint --fix <files>`.

**Rationale**: This follows the `CLAUDE.md` testing section and the plugin's existing spec layout.

**Alternatives considered**: None.
