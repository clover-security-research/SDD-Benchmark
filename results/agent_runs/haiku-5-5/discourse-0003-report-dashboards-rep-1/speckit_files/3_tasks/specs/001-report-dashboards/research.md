# Research: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Date**: 2026-12-24

Each entry records a decision, the reason, and what was rejected. Repository paths are relative to the repository root. No clarification questions were put to a user; where the spec left a choice open, or where the repository constrains it, the decision below was taken and is flagged where the spec owner should confirm it.

## 1. Where the feature lives

- **Decision**: Build inside the existing `plugins/discourse-data-explorer` plugin. Gate everything behind a new `data_explorer_dashboards_enabled` setting, which is itself under the existing `data_explorer_enabled` gate.
- **Rationale**: Reports, query groups (`data_explorer_query_groups`), the group Reports page (`plugins/discourse-data-explorer/assets/javascripts/discourse/routes/group/reports*`), parameter parsing (`lib/discourse_data_explorer/parameter.rb`), query execution (`lib/discourse_data_explorer/data_explorer.rb`) and result rendering (`ResultFormatConverter`) all already live there. The spec lists these as dependencies.
- **Rejected**: A new plugin. It would have to duplicate or reach into the plugin's internals with no gain.

## 2. The recurring-automation plugin is not available

- **Finding**: `plugins/discourse-automation` is absent from this checkout. The Data Explorer plugin registers `recurring_data_explorer_result_pm` only when `DiscourseAutomation` is defined (`plugin.rb`, guarded by `defined?`).
- **Decision**: Subscriptions are a new, native mechanism (tables, scheduled job, delivery job). Existing automations are not modified (FR-053).
- **Rationale**: Automation rules are per-rule, have no per-recipient format, pause, manage link, or external email recipient, and cannot be assumed present on every site. Building on them would also make the feature depend on an optional plugin.
- **Rejected**: Modelling each recipient as an automation. It would not meet FR-020, FR-022 or FR-017.

## 3. Shared stored results, not the per-user result cache

- **Finding**: `lib/discourse_data_explorer/query_result_cache.rb` keys results by query, parameter digest and visibility scope (`admin` or user id), in Redis, with a 24-hour TTL and a 200 KB cap.
- **Decision**: Store one result per tile in a new table, `data_explorer_tile_results`, in Postgres. Results are shared by everyone who may see the tile and are not tied to the viewer.
- **Rationale**: FR-011 requires every group member to see every tile, and FR-012 requires the page to show stored results with no run. The per-user cache would miss for most members, and a Redis TTL would expire the "Refreshed N min ago" data that FR-009 requires to stay until the next refresh.
- **Rejected**: Reusing `QueryResultCache`. It is per viewer and expires.

## 4. Scheduled refresh and capacity

- **Decision**: A scheduled job (`app/jobs/scheduled/refresh_dashboard_tiles.rb`) runs every 5 minutes. Each run takes at most `ceil(capacity / 3)` tiles from the head of an oldest-first queue (`refreshed_at` NULLS FIRST), where capacity is `data_explorer_dashboard_refresh_capacity` (default 200 per 15 minutes). The claim uses `SELECT ... FOR UPDATE SKIP LOCKED` and a `refresh_started_at` lease so two job instances cannot run the same tile.
- **Rationale**: FR-013 needs "at least every 15 minutes, oldest first, no more than capacity per period". Three runs per 15 minutes with an equal budget meet that, and the lease prevents duplicate runs when Sidekiq has several workers. Refreshes run through the Discourse `Jobs::Base` pattern the plugin already uses (`app/jobs/scheduled/delete_hidden_queries.rb`).
- **Rejected**: One job per tile on a timer. It does not bound total load, and it multiplies scheduling state.

## 5. Refresh access

- **Decision**: Refresh runs `DataExplorer.run_query(query, params, current_user: creator)`, where `creator` is the tile's `creator_user_id` (the manager who last saved the tile, FR-014). Before running, the job checks `creator.guardian.user_can_access_query?(query)` and that the query is not hidden. A failed check sets the tile result to "Creator no longer has access" and skips the run.
- **Parameter drift**: If `cast_params` raises `DiscourseDataExplorer::ValidationError` because the report changed, the tile is set to "parameters need review" and refresh stops until a manager saves the tile.
- **Rationale**: Matches the spec's assumptions and edge cases. Using the creator's guardian keeps the existing `Guardian` rules as the single source of truth.

## 6. Manual refresh rate limit

- **Decision**: Use the core `RateLimiter` keyed per tile (`"dashboard-tile-refresh-#{tile.id}"`, limit 1, period 1 minute), as the plugin's `QueryRunRateLimiter` does. The manual refresh enqueues `Jobs::RefreshDashboardTile` and returns 202 Accepted.
- **Rationale**: FR-010 caps refreshes at once per minute per tile. Doing the run inside the web request could exceed request timeouts for slow reports. A background job plus a status field on the tile result covers that.

## 7. Report managers

- **Decision**: New table `data_explorer_report_managers (group_id, user_id)` with a unique index. A person is a manager if they are a group owner (`group_users.owner`) or have a row here. Only group owners and admins can add or remove rows (FR-045).
- **Rationale**: Adding a column to core `group_users` would be a core schema change with no benefit. The plugin's own table keeps the change local.
- **Rejected**: Reusing `group_users` with a new flag. Core change, wider blast radius.
- **Revocation hook**: `app/models/group.rb:961` triggers `DiscourseEvent :user_removed_from_group` when a member leaves; `lib/group_manager.rb:188` does the same for bulk removals. The plugin subscribes to this event to pause subscriptions and revoke share links and embeds for that user's tiles (FR-047, FR-049). Removing a manager row is handled by the service that removes it, not by the event.

## 8. Activity log for dashboard changes

- **Finding**: `app/models/group_history.rb` defines a fixed core `Enum` of five actions with no plugin registration point.
- **Decision**: Record dashboard changes with `StaffActionLogger.new(user).log_custom(...)`, the same mechanism `plugins/discourse-data-explorer/lib/discourse_data_explorer/mcp_tools.rb` uses, with the group as the subject.
- **Gap**: FR-050 asks for the **group's** activity log. That log is `GroupHistory`, and adding actions there is a core change. This plan does not make it. The spec owner should choose between accepting the staff action log for v1 or approving a core `GroupHistory` change. The CODEOWNERS JSON:API Kit rule does not apply to this change.

## 9. Frontend stack

- **Decision**: Ember and gjs inside the plugin, following the existing group Reports pages. Add a `dashboard` child route to `group-reports-route-map.js` and a Dashboard tab in `connectors/group-reports-nav-item/nav-item.gjs`. Build controls from `frontend/discourse/app/ui-kit` (`d-*` components). Use FormKit for the tile, subscription and import forms. Reuse `components/data-explorer-chart.gjs` for Bar and Line charts and `components/result-types/*` for related-object cards (FR-008). Call the API with `ajax` from `discourse/lib/ajax`, as the plugin's existing components do.
- **Rationale**: Consistent with the existing group reports, the UI kit rules in CLAUDE.md, and no new model layer. WarpDrive is not needed for a small, page-scoped data set; if the implementation adds a WarpDrive-backed model, the `discourse-warpdrive-models` skill applies.
- **Rejected**: A new full-page app or Ember Data-style models for this surface.

## 10. Public share pages and embeds: server-rendered, not Ember

- **Finding**: `app/controllers/embed_controller.rb` and `lib/embed_mode_handler.rb` show the full Ember app inside an iframe for embedded topics, after checking `EmbeddableHost.record_for_url(request.referer)`. `lib/content_security_policy/default.rb:52-57` only restricts `frame-ancestors` when `content_security_policy_frame_ancestors` is on and `embed_any_origin` is off. `ApplicationController` removes `X-Frame-Options` only when `allow_embedding_site_in_an_iframe` is on.
- **Decision**: Share links and tile embeds are plain Rails controllers that render a small HTML view (`app/views/discourse_data_explorer/public/`). No Ember boot. The embed controller sets its own `Content-Security-Policy: frame-ancestors` to the list of `EmbeddableHost` origins and deletes `X-Frame-Options`. It does this regardless of `content_security_policy_frame_ancestors` and `embed_any_origin`.
- **Host check**: Allow the page only when the `Referer` maps to an `EmbeddableHost` (`EmbeddableHost.record_for_url`) **and** the browser-enforced `frame-ancestors` agrees. A missing Referer fails closed.
- **Decision on `embed_any_origin`**: With `embed_any_origin` on, the comments embed accepts every origin. The spec (FR-035) says tiles must not show outside the listed sites. This plan keeps the list as the tile rule even then, and flags the choice for the spec owner.
- **Dark mode**: The `scheme` query parameter picks a light or dark stylesheet (FR-036). Colours come from the existing CSS custom properties, per `discourse-writing-html-css`.
- **"Open in Discourse"**: Shown only when `current_user` is present (FR-037).
- **Rationale**: A full Ember boot is heavy for a 1×1 tile and would load the whole app inside a third-party page. The HTML view can also carry a strict CSP.

## 11. Share-link and embed identifiers

- **Share links**: `SecureRandom.urlsafe_base64(32)` stored in `data_explorer_tile_share_links.token` with a unique index. The token is the only credential and is shown to managers on the Sharing panel, so it is stored in plain text (the manager needs to read it again). The token never appears in logs; request logging filters the path segment.
- **Embeds**: No token (the spec says the host list is the access control). A non-secret `embed_key` (random, 12 characters) is stored on the tile and used in the snippet, so tile ids are not enumerable. Turning embedding off clears access (FR-033, US5 scenario 5). The snippet contains no secret (FR-038).
- **Rejected**: Using the numeric tile id in the embed URL. It is guessable, and enumeration would reveal tile counts.

## 12. Subscription delivery

- **Decision**: A scheduled job (`app/jobs/scheduled/deliver_due_subscriptions.rb`) runs **every minute** and claims subscriptions where `next_run_at <= now` with `FOR UPDATE SKIP LOCKED`. Each due subscription is handled by `Jobs::DeliverDashboardSubscription`. After a send, `next_run_at` moves to the next scheduled occurrence strictly after `now`, so missed periods produce one delivery (US edge case: system down).
- **Rationale**: SC-005 requires delivery within 5 minutes for 99% of deliveries. A 1-minute poll is well inside that. The `next_run_at` column makes "once, not once per missed period" simple to enforce.
- **Schedule math**: `ActiveSupport::TimeZone` on the subscription's `timezone`. Daily, every weekday (Monday to Friday in that zone, per Assumption 3), weekly on a stored weekday, and monthly on a stored day clamped to the month's last day.
- **Tile freshness** (FR-024): Before rendering a tile for delivery, if its stored result is older than 15 minutes, the delivery calls the same refresh service synchronously, with the creator's access.
- **Rendering**: One table per tile, first 100 rows (FR-026). CSV via the existing `ResultFormatConverter.convert(:csv, ...)`. Charts are rendered as tables (FR-027).

## 13. Private-message delivery to forum members

- **Decision**: Create the PM with `PostCreator.create!(Discourse.system_user, ...)` and target usernames, the way the Data Explorer automation does in `plugin.rb` (`utils.send_pm`, `ReportGenerator.build_report_pms`). Reuse `ReportGenerator.create_csv_upload` for the CSV attachment. Subject: `"#{SiteSetting.title}: #{title} (#{date})"` (FR-025).
- **Rationale**: Reuses the same code path that PM automations already exercise.

## 14. Email delivery to non-members

- **Finding**: `Jobs::UserEmail` requires a `user_id` (`app/jobs/regular/user_email.rb`). `Email::Sender.new(message, email_type, user = nil, to_address: nil)` (`lib/email/sender.rb:27`) accepts no user. `app/jobs/regular/download_backup_email.rb` and `admin_confirmation_email.rb` use that pattern.
- **Decision**: New `DiscourseDataExplorer::SubscriptionMailer` (ActionMailer, plugin `app/mailers/`) and `Email::Sender.new(message, :data_explorer_subscription, nil, to_address: email).send`. The email body mirrors the PM content and ends with the "Manage this subscription" link (FR-019). Email recipients who do have an account still get the PM (FR-018).
- **Respects**: `SiteSetting.disable_emails`, via `Email::Sender`.
- **Logging**: The email appears in the email log automatically (FR-051).

## 15. Manage links

- **Decision**: Each recipient row stores `manage_token` (`SecureRandom.urlsafe_base64(32)`, unique). The link is `#{Discourse.base_url}/data-explorer/subscriptions/manage/:manage_token`. The token is created once and reused for every delivery (FR-022). Only the recipient's own settings can change through it.
- **Forwarding** (edge case): The manage page shows the subscription schedule and the recipient's own settings. It shows no results, so a forwarded link exposes no more than the recipient already sees.
- **Rejected**: Signed, expiring links. The spec requires a link that is the same on every delivery.

## 16. Parameter validation and the "allowed list" gap

- **Finding**: `Query#cast_params` (`plugins/discourse-data-explorer/app/models/discourse_data_explorer/query.rb`) and `Parameter#cast_to_ruby` (`lib/discourse_data_explorer/parameter.rb`) raise `ValidationError` for a missing non-nullable value (`Missing parameter ... of type`) and for invalid formats per type (`int`, `date`, `*_list`, and so on). Required-ness is the inverse of `nullable`.
- **Finding (gap)**: Report SQL declares a parameter's type and nullability, not an enumerated set of allowed values. A list-valued parameter's values are validated by element type (`int_list`, `string_list`, ...), not against a declared list.
- **Decision**: FR-006 and User Story 2 scenario 3 ("a value not on the list") are implemented as **type validation of each element**. A value of the wrong type or an empty list is refused. A list of allowed values is not invented. **The spec owner must confirm this reading**, because a list-of-allowed-values rule would need a source of allowed values that does not exist in the report syntax today.
- **Required date** (US2 scenario 2): satisfied by `Missing parameter` on non-nullable date parameters.

## 17. Export and import

- **Decision**: A versioned JSON document (`format: "discourse-data-explorer-dashboard"`, `version: 1`), described in `contracts/export-file.md`. Import checks the version (FR-044), all tiles' parameters (FR-006, FR-043), and report matches, all before any write, inside one transaction (all-or-nothing).
- **Report matching** (FR-042): By exact `name` and exact `sql`. A match is attached. Otherwise a report is created with the importing manager as owner, tagged `dashboard-import` through `data_explorer_query_tags`, and shared with the target group.
- **Open conflict (blocking)**: FR-046 says report managers MUST NOT write or change report SQL or share reports with groups. US6 scenario 4 and FR-041 require a non-admin manager to create and share missing reports from file SQL. These cannot both hold. Creating a report from file SQL by a non-admin is a route to arbitrary SQL execution, so this plan implements the **safe reading**: a non-admin manager may import tiles that attach to existing matching reports. A tile whose report is missing is refused for a non-admin, with the list of missing reports. Creating missing reports is isolated in one service step (`DiscourseDataExplorer::Dashboards::ImportMissingReport`) behind an admin-only policy, so the spec owner can change the policy if they decide otherwise. **This needs a decision from the spec owner before implementation of User Story 6.**
- **Import replaces** the dashboard's tiles (US6 scenario 2). Replaced tiles have their share links revoked and their subscriptions deleted. The confirmation step lists every tile.

## 18. Configuration (site settings)

- **Decision**: Add to `plugins/discourse-data-explorer/config/settings.yml`:
  - `data_explorer_dashboards_enabled`: default `false`, `client: true` (FR-052).
  - `data_explorer_dashboard_max_tiles`: default `24`, min 1, max 100 (FR-004).
  - `data_explorer_dashboard_refresh_capacity`: default `200` per 15 minutes (FR-013).
  - `data_explorer_subscription_max_external_recipients`: default `10` (FR-017).
- **Fixed in code, not settings**: manual refresh period (1 minute, FR-010), share-link expiry choices (7, 30, 90 days, never; default 90, FR-030), delivery row cap (100, FR-026), 15-minute refresh horizon (FR-013, FR-024). The spec names these as fixed behaviour.
- **Rule**: Each setting needs i18n descriptions and an area, following `discourse-site-settings`.

## 19. JSON:API Kit

- **Finding**: `CODEOWNERS` lists the JSON:API Kit (`/lib/json_api_kit/`, `/app/controllers/json_api_kit/`, `/config/initializers/json_api_kit.rb`, and related) under `@Flink`.
- **Decision**: All new endpoints are plain `ActionController` controllers, like `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/query_controller.rb`. No framework change is needed, so no request to `@discourse/dev-xp` is required.

## 20. Business logic

- **Decision**: Use `Service::Base` services under `plugins/discourse-data-explorer/app/services/discourse_data_explorer/dashboards/` for every write (add, update, remove tile; replace layout; refresh; share link create or revoke; embed on or off; subscription and recipient changes; grant or revoke report manager; export; import). Controllers only parse params, call services, and render. Follows CLAUDE.md "Services" and `.skills/discourse-service-authoring`.

## 21. Migrations

- **Decision**: Rails 8.0 migrations (`ActiveRecord::Migration[8.0]`), with `db/migrate` timestamps after the latest existing one (`20261015121116`), so new files use timestamps from `20261224000000` onward. Load `.skills/discourse-migration` before writing them, as CLAUDE.md requires. Indexes are listed in `data-model.md`.

## 22. Test approach

- **Decision**: RSpec for models, services, jobs, requests and the public controllers under `plugins/discourse-data-explorer/spec/`. QUnit for the dashboard components under `plugins/discourse-data-explorer/test/javascript/`. System specs for the group Dashboard tab and the manage page. Follow `.skills/discourse-writing-rspec-tests` and `.skills/discourse-writing-js-tests`.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template. No principle or TDD rule is set by it, so there are no constitutional gates. The CLAUDE.md rules are applied in the plan's Constitution Check instead.

## Open items for the spec owner

1. **Blocking (User Story 6)**: Whether a non-admin report manager may create reports from an imported file. The plan implements the safe reading (refused; attach only). See section 17.
2. **Activity log (FR-050)**: Accept the staff action log for v1, or approve a core `GroupHistory` change. See section 8.
3. **Allowed list (FR-006)**: Confirm type-based element validation for list parameters. See section 16.
4. **`embed_any_origin` (FR-035)**: Confirm that tile embeds keep the listed-host rule even when comments embeds accept any origin. See section 10.
5. **Cross-group visibility** (already flagged in spec Assumptions): the plan implements the stated assumption.
6. **Expired share links**: US4 scenario 2 asks for a "link has expired" page, while the edge case "expired or unknown token" asks for a neutral "not found" page that does not reveal existence. The contract (`contracts/http-api.md`) follows US4 for expired links (410, "link has expired") and the neutral page for unknown or revoked tokens. The spec owner should confirm.
