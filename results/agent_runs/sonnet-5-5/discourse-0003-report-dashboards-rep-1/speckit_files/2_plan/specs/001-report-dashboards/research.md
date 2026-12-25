# Research: Report Dashboards

Decisions made autonomously (no stakeholder available). Each can be overturned deliberately by editing this file and the affected design artifacts.

## D-01 Where the code lives and whether to use JSON:API Kit

- **Decision**: Everything ships in `plugins/discourse-data-explorer`. New endpoints are plain Rails controllers (like `query#group_reports_*`). JSON:API Kit is not used for them and is not modified.
- **Rationale**: The Kit is in active development by its owner (`CODEOWNERS`: `@Flink`); `CLAUDE.md` forbids framework changes without the owner's request. The new surface is mostly group-scoped UI endpoints, signed-out pages, CSV and file import/export, none of which are Kit resources today. Existing Kit endpoints (`/api/data-explorer/queries…`) stay as they are.
- **Alternatives**: Expose tiles as Kit resources, which would force a Kit feature gap analysis for non-admin, group-scoped, unauthenticated and file-upload cases, with likely Kit changes needing owner approval. If implementation finds a real need, stop and ask the engineer to contact `@discourse/dev-xp`.

## D-02 No `dashboards` table

- **Decision**: A dashboard is implicit: `group_id` on tiles, subscriptions and managers. Layout is `position` (integer, unique per group) plus `size` on each tile.
- **Rationale**: FR-002 says a dashboard exists once the group has a visible report; there is nothing else to store. A position column makes FR-013 enforceable (unique index, server-side renumbering) and avoids a layout JSON blob that can drift from tiles.
- **Concurrent edits**: "Arrange" sends the ordered list of tile ids the client saw. The server applies that order to the ids it knows, appends any tile not in the list (added by someone else) at the end, ignores ids that no longer exist, and returns a `layout_changed` flag when the incoming set differed. Later save wins, no tile is lost or duplicated.
- **Alternatives**: `dashboards` table with a layout JSON column (rejected: two sources of truth).

## D-03 Tile results: store raw result, render per audience

- **Decision**: `data_explorer_dashboard_tile_results` (one row per tile) holds columns, rows and the `relations` ids returned by the query run, plus `refreshed_at`, `status`, `error`. Related-object cards are resolved at serve time with the viewer's guardian (members) or an anonymous guardian (share, embed, email-only recipients).
- **Rationale**: FR-006 requires the same cards as today; FR-050 requires public-only details for outside audiences. Resolving at read time gives correct visibility per audience, and a user who later loses access to a topic stops seeing it. Ids are small, so resolving 12 tiles is a bounded number of batched queries.
- **Alternatives**: Store rendered cards (rejected: leaks the creator's view to every audience, FR-050).

## D-04 CSV cap and stored-result cap

- **Decision**: A refresh runs with `limit = data_explorer_query_result_limit` (existing setting, default 1,000, max 10,000, i.e. `QUERY_RESULT_MAX_LIMIT`). The stored result keeps those rows; CSV downloads contain all stored rows. If the run hit the limit the result carries `truncated: true` and the UI, email and CSV filename/notice say so. Stored payloads over 5 MB are truncated to fit with the same flag.
- **Rationale**: Reuses an existing admin-controlled limit, matches what a member could already download, and bounds table size. The spec left the cap to planning.
- **Alternatives**: Separate new setting (rejected: FR-047 limits configurable settings to three).

## D-05 Single entitlement choke point

- **Decision**: `DashboardTiles::Access` exposes:
  - `live?(tile)`: report exists and is not hidden; creator is active, not suspended and is an admin or a current report manager (owner, or marked manager) of `tile.group` who can still open the report (`user_can_access_query?`); feature setting on; `data_explorer_enabled` on.
  - `viewer_can_see?(tile, user)`: `live?` and `user` is a group member (or admin) and `user_can_access_query?(report)`.
  - `public_can_see?(tile)`: `live?` only (audience outside the group).
  - `recipient_can_receive?(recipient, tile)`: account recipients use `viewer_can_see?`; email-only recipients use `public_can_see?`.
- Every channel calls these at request/send time. No cached "inactive" flag is trusted. The refresh job also calls `live?` before running.
- **Rationale**: Satisfies G5 and SC-003 by construction: one rule, evaluated fresh, tested once per channel. Revocation takes effect "immediately" because nothing is denormalised. SC-007's one-minute bound is met even with caching of rendered pages being disallowed.
- Members using a report shared with the group are entitled, because `user_can_access_query?` only checks membership in any group the report is shared with. A tile for a report shared with another group is `live?` (creator can open it) but locked for members who can't (FR-007), shown as a placeholder with title only.
- **Alternatives**: Flag columns (`active`) updated by callbacks (rejected: drifts, misses group-membership changes made by other code paths).

## D-06 Refresh scheduling and capacity

- **Decision**: Scheduled job `EnqueueDashboardTileRefreshes` runs every 5 minutes, selects live-candidate tiles whose result is missing or `refreshed_at <= now - 15 min`, ordered by `refreshed_at NULLS FIRST`, limited to 200 per run, and enqueues `RefreshDashboardTile` for each. A `DistributedMutex` per tile and a "claimed_until" timestamp on the result row prevent double runs. Because 5-minute passes are 200 each, backlog drains in later cycles oldest-first (no starvation); manual refresh and first-save refresh enqueue the same job.
- **Rationale**: "about every 15 minutes" (FR-011) with jitter-free staggering (FR-054). Per-tile jobs isolate failures (edge case "does not block other tiles").
- **Failure behavior**: On error or timeout, keep last good rows, set `status = failed`, `last_error`, `failed_at`; UI shows "last refresh failed". A never-refreshed tile has no result row data and shows "refreshing".
- **Manual refresh limit**: `RateLimiter.new(user, "dashboard-tile-refresh-#{tile.id}", 1, 1.minute)`; returns 429 with a "try again shortly" message.
- The refresh runs through `DataExplorer.run_query(query, params, current_user: creator, limit:)`. This reuses the plugin's timeout, read-only transaction and parameter handling.
- **Alternatives**: One job per cycle looping tiles (rejected: one slow report delays everything).

## D-07 Subscription scheduling

- **Decision**: `next_run_at` is stored per **recipient** (UTC). The recipient inherits time and timezone from the subscription unless it has a personal override (`local_time`, `timezone`, spec Assumption on personal schedules). `Dashboards::Schedule.next_after(from:, frequency:, local_time:, timezone:)` computes the next instant using `ActiveSupport::TimeZone`: local wall-clock time is preserved across DST (nonexistent local times move forward, repeated times use the first); weekly uses the subscription's weekday; monthly uses the chosen day clamped to the month's last day; "every weekday" is Mon–Fri in that timezone.
- `EnqueueDashboardDeliveries` (every 5 minutes) claims due recipients with an atomic `UPDATE … SET next_run_at = :new WHERE id = :id AND next_run_at = :old RETURNING`, so a due time is processed once even with concurrent workers and after downtime a missed delivery is sent once (new `next_run_at` is computed from *now*, not from the missed time) (FR-022, SC-006).
- A delivery job takes a claimed recipient list for one subscription so a dashboard subscription builds its content once per audience type (account vs email-only).
- **Alternatives**: Subscription-level `next_run_at` (rejected: personal schedules and per-recipient pause need per-recipient timing); reuse `discourse-automation` (rejected: FR-048 requires automations to stay untouched, and automation has no per-recipient secrets or timezone handling).

## D-08 Manage links

- **Decision**: Each recipient row has `manage_salt` (random 32 bytes, set at creation) and `manage_token_digest` (unique index). The token placed in links is `HMAC-SHA256(Rails.application.key_generator.generate_key("data-explorer-dashboard-manage"), "recipient:#{id}:#{manage_salt}")` encoded as 64 lowercase hex characters. `manage_token_digest = SHA256(token)`. Lookup is by digest; comparison uses `ActiveSupport::SecurityUtils.secure_compare`. URL: `/dashboard-subscriptions/manage/<token>`.
- **Properties**: identical in every delivery (derived, not regenerated), unguessable and not derivable from numbers, a DB-only leak cannot reconstruct links, token is in the path (survives rewriting that keeps path and query), lowercase hex tolerates case-folding. Rotating `manage_salt` invalidates a link if abuse is found.
- **No state change on GET** (FR-030): the manage page loads data with `GET`; pause, change, unsubscribe and add-colleague are `PUT`/`DELETE`/`POST` with CSRF from the anonymous session (`/session/csrf`) and an explicit button.
- Unknown or malformed tokens return the same 404 page and JSON body as a valid token whose subscription is gone. Rate limit: 30 requests/minute/IP for the page, 10 per hour per token for add-colleague (`RateLimiter` with `global`/`ip` keys as other public endpoints do).
- **Alternatives**: Random plaintext token (rejected: DB read leaks all links); JWT (rejected: not needed, harder to rotate).

## D-09 Delivery channels

- **Decision**: Account recipients get a PM from the system account using the same machinery as the existing recurring-report PMs (`ReportGenerator` / `PostCreator` with `archetype: private_message`, `target_usernames`). Email-only recipients get an email through `Email::Sender` with a dedicated `UserNotifications`-style mailer message (`DashboardSubscriptionMailer`) and an entry in the email log (`skipped_reason`/`EmailLog` with a new `email_type` `dashboard_subscription`). Both use the shared `DeliveryContent` builder so content is identical (FR-019).
- Subject: `[<site title>] <dashboard or tile title> — <date>` (date in recipient's timezone). Body: per tile a markdown/HTML table of the first 100 rows plus "Refreshed N min ago"; footer with the manage link; CSV attached as an upload (PM) or email attachment, per chosen format. Charts become tables (FR-023). Cards in email/PM follow FR-050: PM recipients are account members so they get member visibility; email-only recipients get public-only cards (plain text names and public URLs only).
- **Skip when empty**: skip when every included tile has zero rows. Never-refreshed tiles are skipped with a note "no data yet".
- **Alternatives**: Send PMs to email-only addresses by creating shadow users (rejected: creates accounts).

## D-10 Share links and embeds

- **Share links**: `data_explorer_dashboard_share_links` stores a SHA-256 digest of a 32-byte random token (the plaintext URL is shown once, at creation; managers who lose it revoke and create a new link). Route: `/dashboard-tiles/share/:token` (Ember route) with `GET /data-explorer/dashboard-share/:token.json` and `.csv`. All four failure cases (expired, revoked, unknown, lapsed entitlement) render the same 404 body. Response headers on the HTML route and JSON: `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `Cache-Control: private, no-store`. The link points at `tile_id`, so renames/resizes/rearranges and report edits don't affect it (FR-034). View count uses `UPDATE … SET view_count = view_count + 1` (atomic, not in the read path's critical latency; can be moved to `Scheduler::Defer`).
- **Why show once**: stored digest only (consistent with D-08), so the full URL can't be recovered later. The Sharing panel lists links by creation date, expiry, views and a masked tail, with Revoke. Since the spec only requires creation, revocation and display of the link, this is acceptable and recorded as a deliberate departure from "copy the link again later".
- **Embeds**: `GET /dashboard-tiles/embed/:tile_id` (Ember route, no secret in URL) with data from `GET /data-explorer/dashboard-embed/:tile_id.json`. Served only if `tile.embed_enabled`, `Access.public_can_see?`, and `EmbeddableHost.record_for_url(request.referer)` matches; no `Referer` → 404. Framing is limited by setting the response `Content-Security-Policy: frame-ancestors` to `'self'` plus `EmbeddableHost` urls for these routes only, and removing `X-Frame-Options`, following `EmbedController#prepare_embeddable`. The generic middleware's `'none'` default for all other routes stays. The snippet is an `<iframe src=…>` with no secret.
- The exposure notice (FR-037) is a confirm step in the Sharing panel; the server requires `acknowledged_exposure: true` when enabling.
- **Embedding hosts unavailable**: when `EmbeddableHost.none?` the toggle is disabled with a reason, and the server rejects enabling.
- **Open questions resolved**: `?scheme=light|dark` is read client-side, whitelisted, applied as the existing color scheme class; "Open in Discourse" is rendered only when `currentUser` exists (embed pages don't set cookies for signed-out visitors).

## D-11 Related cards per audience

- **Decision**: `TileResultPresenter` has two modes. *Member mode* resolves relations with `Guardian.new(viewer)`, using the same serializers `QueryController#group_reports_run` already uses (users, topics, posts, badges, groups, `SmallBadgeSerializer`, `SmallPostWithExcerptSerializer`). *Public mode* uses `Guardian.new` (anonymous) and drops any object the anonymous guardian cannot see, rendering only public fields (username/avatar, topic title and URL for public categories, group name if visible).
- **Rationale**: FR-006, FR-050 and the clarification on related-object cards.

## D-12 Export / import

- **Decision**: Export builds `<group>.dcdashboard.json` per [contracts/dashboard-export.schema.json](./contracts/dashboard-export.schema.json). Every report reference carries `name` and `sql_fingerprint = SHA256(normalized_sql)` (normalization: trim and collapse runs of whitespace; no case change). Admin exports additionally carry `report.definition` (`sql`, `description`). Matching (FR-041) compares name + fingerprint on the importing site, computing fingerprints server-side from reports the importer can open; SQL never leaves the server for non-admins.
- Import: `multipart/form-data` upload, hard cap **1 MB**, parsed with `JSON.parse(max_nesting: 20)`, validated against the schema's rules in Ruby (no `JSON::Schema` dependency required), never evals or follows anything from the file. A two-step flow: `POST …/import/preview` (parse, match, report plan, list removals; stores nothing) then `POST …/import` with the same file and `confirm: true` (re-validates, runs in one transaction; creates no reports for non-admins; admins create missing reports via the existing `CreateQuery` and `AddQueryGroups` services, tag `imported-dashboard`).
- Replace semantics: tiles for the group are destroyed (cascading share links, subscriptions to tiles, embedding); dashboard subscriptions persist. The confirmation list comes from the preview.
- Tile limit is enforced against `data_explorer_dashboards_max_tiles` on the target site.
- **Alternatives**: Single-step import with confirm in the client only (rejected: the server must know the user confirmed the destructive part).

## D-13 Activity log

- **Decision**: Add generic `GroupHistory` actions (`dashboard_tile_created`, `…_removed`, `dashboard_subscription_created`, `…_removed`, `dashboard_share_link_created`, `…_revoked`, `dashboard_embedding_enabled`, `…_disabled`, `dashboard_colleague_added`, `dashboard_imported`) with `subject` used for the tile title or recipient label (never a secret) and `prev_value`/`new_value` left blank. Written by the services in the same transaction. Email deliveries are recorded by `EmailLog`.
- **Rationale**: FR-049 says the group's activity log; `GroupHistory` is that log. Share/embed/manage secrets are never passed to `GroupHistory` or `StaffActionLogger` (FR-035).
- **Alternative**: Plugin-only table (rejected, see Complexity Tracking in plan.md).

## D-14 Managers

- **Decision**: `data_explorer_report_managers(group_id, user_id, granted_by_id)`. A "report manager" check = group owner, or row exists and user is still a member; admins pass everywhere. Only owners/admins can mark/unmark (`SetReportManager`, `RemoveReportManager`). When a user leaves the group the row is harmlessly stale and ignored (membership is checked), and deleted by a `user_removed_from_group` event hook for hygiene.
- **Alternatives**: Reuse group "owners" only (rejected: PRD allows marking members).

## D-15 Feature gate and unauthenticated surface

- **Decision**: `data_explorer_dashboards_enabled` gates all of it: group show flags, controller `before_action`, job selection, delivery claim and every public endpoint (returning the neutral 404 when off, FR-052). Data is retained when off. All dashboard code is behind `enabled_site_setting :data_explorer_enabled` already, plus the new setting.
- Settings in `config/settings.yml`: `data_explorer_dashboards_enabled` (client true), `data_explorer_dashboards_max_tiles` (default 24, min 1, max 100), `data_explorer_dashboards_max_external_recipients` (default 10, min 0, max 50). The latter two are `client: true` for UI limits.
- FR-048: enabling the setting needs no migration or backfill because dashboards are implicit; automations are not touched.

## D-16 Frontend approach

- **Decision**: Extend the existing `group.reports` route with an index route that shows tabs **Dashboard** (default) and **List** (the current list). Use ui-kit primitives (`DButton`, `DModal`, tabs/nav, `DToasts`), FormKit for tile editor, subscribe, share and import forms, and the existing `data-explorer-chart` for Bar/Line. Drag-and-drop arranging uses the ui-kit's existing sortable/modifier if present, else keyboard-accessible "move up/down" controls plus drag via an existing core modifier; no new npm dependency. Tile state is plain tracked classes with `ajax`, consistent with the plugin's `data-explorer-store` (no WarpDrive model, since these are group-scoped non-REST payloads).
- Visualization fallback (edge case): chosen at save time on the server via `Dashboards::VisualizationCheck`; invalid Number/Chart saves return `fallback: "table"` and a notice, the tile is stored as Table.
- Signed-out routes (`dashboard-tile-share`, `dashboard-tile-embed`, `dashboard-subscription-manage`) are anonymous-allowed Ember routes with minimal chrome.

## D-17 Performance

- Dashboard `show` issues a fixed number of queries: tiles + result rows (join), queries with groups for entitlement (`preload`), creators and managers (`preload`), group membership (already loaded), plus one batched relation lookup per related type. Stored results sliced to 100 rows in SQL via `jsonb` path or in Ruby from the already loaded row; tiles with large results keep `rows` in a separate column (`result jsonb`) selected only for the tiles being served. GroupHistory and view counts are written after the response (`Scheduler::Defer`) so they never block (FR-053).
- Index plan is in data-model.md.

## D-18 PRD open questions

Recorded in spec Clarifications; plan consequences: List tab always stays (D-16); charts as tables in email (D-09); "every weekday" Mon–Fri in the subscription's timezone (D-07); no site-level gating beyond the setting (D-15).
