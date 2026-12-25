# Phase 0 Research: Report Dashboards

**Feature**: `001-report-dashboards` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided from the specification and from what the repository does today. Decisions that a human should confirm are collected in [Decisions needing sign-off](#decisions-needing-sign-off).

All paths are relative to the repository root. `DE/` abbreviates `plugins/discourse-data-explorer/`.

## What exists today (findings)

| Area | Finding | Source |
|------|---------|--------|
| Group reports | `GET /g/:group_name/reports`, `/reports/:id`, `POST /reports/:id/run` are classic controller actions returning plain JSON; the frontend calls them with `ajax`. | `DE/app/controllers/discourse_data_explorer/query_controller.rb`, `DE/assets/javascripts/discourse/routes/group/reports/` |
| Report access | `guardian.user_can_access_query?(query)` (admin, or member of any group the query is shared with) and `guardian.group_and_user_can_access_query?(group, query)`. Sharing is the `data_explorer_query_groups` join table. | `DE/plugin.rb` |
| Running a report | `DataExplorer.run_query(query, params, opts)` wraps the SQL in a read-only transaction with a 10 s statement timeout and a row `LIMIT`. `opts[:current_user]` is optional. | `DE/lib/discourse_data_explorer/data_explorer.rb` |
| Parameters | Declared in a `-- [params]` SQL comment block; `Parameter#cast_to_ruby` checks type and required-ness. The `current_user_id` type is "internal" (filled from the person running). **There is no declaration for a list of allowed values.** | `DE/lib/discourse_data_explorer/parameter.rb` |
| Related-object cards | `DataExplorer.add_extra_data(pg_result, guardian:)` builds `relations`/`colrender`; with a guardian it filters posts and topics by what that guardian may see, with `guardian: nil` it filters nothing. | same file |
| Existing result cache | Redis, 24 h TTL, 200 KB cap, keyed per query + per user visibility + params. Written only when a person runs a report. | `DE/lib/discourse_data_explorer/query_result_cache.rb` |
| Scheduled reports today | Automation scripts call `ReportGenerator`, which renders with `guardian: nil` and uploads a CSV through `UploadCreator`. | `DE/lib/discourse_data_explorer/report_generator.rb` |
| Admin API | The admin query API under `/api/data-explorer/*` is built on the JSON:API Kit (`JsonApiKit::BaseController`, resources, adapters). The Kit is owned by `@Flink` (`CODEOWNERS`) and offers resource CRUD and relationships only. | `DE/app/controllers/discourse_data_explorer/queries_controller.rb`, `lib/json_api_kit/` |
| Embedding hosts | `EmbeddableHost` holds the allowed hosts; core emits `frame-ancestors` from it only when `content_security_policy_frame_ancestors` is on and `embed_any_origin` is off. | `app/models/embeddable_host.rb`, `lib/content_security_policy/default.rb` |
| Group activity log | `GroupHistory` has a fixed core enum of five actions plus free-form `subject`, `prev_value`, `new_value`; `acting_user_id` is mandatory. | `app/models/group_history.rb` |
| Sign-in-free pages | `EmailController` (unsubscribe) is the precedent: `layout "no_ember"`, `GET` shows, `POST` performs. | `app/controllers/email_controller.rb` |
| Group membership events | `user_added_to_group`, `user_removed_from_group`, `group_destroyed`, `user_destroyed` are triggered. No event for owner status changes or suspension. | `app/models/group.rb`, `app/models/user.rb` |
| Constitution | `.specify/memory/constitution.md` is the unfilled template. Gates are therefore taken from the repository's `CLAUDE.md`. | — |

## Decisions

### R1. Where the code lives

- **Decision**: Everything ships inside `DE/` (models, services, controllers, jobs, mailer, frontend, specs), gated by `data_explorer_dashboards_enabled` in `DE/config/settings.yml`. No core file changes.
- **Rationale**: The spec places the feature in the bundled Data Explorer plugin. Every extension point needed (guardian methods, serializer attributes, routes, scheduled jobs, `DiscourseEvent` hooks, route map, outlets) is already used by this plugin.
- **Alternatives considered**: A separate plugin (splits one access model across two plugins); core changes for group-log actions (see R13).

### R2. API style: classic controllers, not the JSON:API Kit

- **Decision**: New endpoints are classic `ApplicationController` subclasses calling `Service::Base` services and rendering `ApplicationSerializer` JSON, under the existing `/g/:group_name/reports/...` prefix. The frontend uses `ajax`. The Kit is not modified and no new Kit resources are declared.
- **Rationale**: The existing group-facing report endpoints are classic controllers, so this is the established convention for this audience. The feature needs non-CRUD actions (refresh now, save layout, import preview/apply, approve/reject), group-scoped non-admin authorisation, and sign-in-free token pages that render HTML and CSV. The Kit today serves resource CRUD and relationships; covering these would need framework changes, which `CLAUDE.md` forbids without the owner's request or approval.
- **Alternatives considered**: Kit resources for tiles/subscriptions/share links — rejected because it requires Kit changes. If the team wants these endpoints on JSON:API later, an engineer should ask `@discourse/dev-xp` to coordinate with the Kit owner; the service layer here is written so that a later controller swap does not touch business logic.

### R3. Stored tile results: PostgreSQL, one row per tile, raw values only

- **Decision**: New table `data_explorer_dashboard_tile_results` (one row per tile, replaced on refresh) holding column names, column type OIDs, rows, row count, a truncated flag, duration and `refreshed_at`. Stored rows are capped at `SiteSetting.data_explorer_query_result_limit` and at 1 MB serialized; beyond that, trailing rows are dropped and `truncated` is set. **No related-object data (`relations`) is stored.**
- **Rationale**: FR-013 needs results that survive Redis eviction and are never recomputed on view; FR-017 needs results that can be reliably found and discarded; the existing Redis cache is per-user and expires. Storing raw values only is what makes FR-011/FR-015 enforceable: nothing in the stored row depends on who built the tile.
- **Alternatives considered**: Reusing `QueryResultCache` (per-user keys, TTL, written with the runner's guardian — the exact problem in spec decision 2); storing rendered relations (bakes one person's permissions into shared data).

### R4. Refresh runs with no user

- **Decision**: Tiles are refreshed by `DataExplorer.run_query(query, saved_params, limit:)` with **no `current_user`**. A report with any internal parameter (`query.params.any?(&:internal?)`) cannot be a tile. Refresh eligibility is recomputed each time from the report's current state (R6), never from the tile's author.
- **Rationale**: FR-015, FR-016, FR-008. The same code path keeps the read-only transaction, statement timeout and row limit.
- **Alternatives considered**: Running as the tile's creator (PRD §7.2, rejected by the spec); running as the system user (would satisfy `current_user_id` parameters with a meaningless identity and enable admin-only `explain`).

### R5. Related-object cards are computed per audience at view time

- **Decision**: A small value object (`TileResult::Rowset`) exposes the stored result through the same reading interface `add_extra_data` uses (`fields`, `ftype`, `column_values`, `values`, `each_row`, `ntuples`), so the existing function is called unchanged:
  - **Signed-in member (dashboard, PM delivery)**: `add_extra_data(rowset, guardian: viewer.guardian)` — identical to what they get running the report.
  - **Not signed in (share page, embed, email-only delivery)**: an anonymous `Guardian.new`, plus a stricter allow-list in a new `PublicRelations` filter: when `SiteSetting.login_required` is on, no related-object detail at all (cells show the raw value); otherwise posts/topics through the anonymous guardian, categories and groups only if visible to anonymous, users and badges by public name only, and no post excerpts.
  - The `html` result type and URL auto-linking are never applied to tile results; cells render as text (FR-047).
- **Rationale**: FR-011 with no new permission logic for members, and a conservative rule for outsiders.
- **Alternatives considered**: Storing one rendered copy per visibility scope (stale permissions, more storage); dropping cards for everyone (fails FR-011's "same cards").
- **Performance note**: 12 tiles means up to 12 small batched lookups per dashboard load. If SC-001 (p95 < 400 ms) is at risk, cache the computed relations per `(tile result id, refreshed_at, viewer id)` in Redis for a few minutes; that is an optimisation, not part of the access model.

### R6. One place decides whether a tile may be served

- **Decision**: A single policy object, `TileAvailability`, answers for a tile: `group_shared?` (report visible and shared with the dashboard's group), `refreshable?` (report visible, shared with at least one group, no internal parameters, saved parameters still valid, not awaiting approval), `visible_to?(user)` and `public?` (group-shared only). Every surface — dashboard JSON, share page, embed, CSV, delivery, export, refresh job — calls it at request/delivery time (FR-020). Group-shared tiles are visible to all members; tiles from a manager's other reports are visible to a viewer only if `guardian.user_can_access_query?(query)`; they are never public.
- **Rationale**: FR-010, FR-017, FR-020, FR-024, FR-031, FR-035. Withdrawal takes effect immediately because nothing is cached about access.
- **Alternatives considered**: Denormalised "active" flags maintained by callbacks on query sharing — rejected as the primary mechanism because sharing is changed from several code paths (legacy controller, Kit relationship endpoints, MCP tools, services) and one missed path would leak.

### R7. Discarding results and durable clean-up: a reconciler job

- **Decision**: `Jobs::ReconcileReportDashboards` runs every 2 minutes and (a) deletes stored results of tiles that are no longer `refreshable?`, (b) records a parameter error on tiles whose saved values no longer validate, (c) applies the manager-loss cascade (R8), (d) removes subscription recipients who left the group, (e) expires unconfirmed colleague addresses after 7 days, (f) flags tiles whose report SQL changed for early refresh. `user_removed_from_group`, `group_destroyed` and `user_destroyed` events enqueue the same work immediately as a fast path.
- **Rationale**: FR-017's 5-minute bound with margin for a late scheduler, independent of which code path changed the sharing. Visibility is already cut at view time by R6; this job handles data at rest and notifications.
- **Alternatives considered**: Model callbacks on `QueryGroup` (through-association replacement uses `delete`, callbacks are not guaranteed); patching every write path.

### R8. Losing manager status

- **Decision**: "Is a report manager" is always computed live: admin, or current owner of the group, or current member with a designation row; and the account is active and not suspended. Share links, embeds and manager-added email-only recipients each record who published them; at view/delivery time the publisher must still be a manager or the item is treated as not available. The reconciler then makes it durable: share links are marked revoked (reason `publisher_lost_access`), embedding is turned off and its token cleared, the recipients are paused, and one personal message from the system user tells the remaining managers and admins what was stopped.
- **Rationale**: FR-019, FR-033; immediate effect without depending on an event for owner changes or suspension (none exists).
- **Alternatives considered**: Event-only handling (no events for owner demotion, suspension, deactivation); leaving items dormant so they revive if the person becomes manager again (spec says managers re-issue).

### R9. Background refresh scheduling and capacity

- **Decision**: `Jobs::ScheduleDashboardTileRefreshes` runs every minute, selects refreshable tiles whose result is missing or older than 12 minutes, oldest first, and enqueues one `Jobs::RefreshDashboardTile` (low-priority queue) per tile until a Redis-counted budget of 200 per rolling 15 minutes per site is used. Each refresh takes a per-tile `DistributedMutex`, re-checks `refreshable?` before and after running, and on failure keeps the previous result and stores a failure category. "Refresh now" enqueues the same job, limited by `RateLimiter` to one per tile per minute, and is outside the budget.
- **Rationale**: FR-012, FR-014; individual jobs keep one slow report (10 s timeout) from delaying the rest.
- **Alternatives considered**: One job refreshing all tiles in sequence (worst case exceeds the window); refreshing on view (violates FR-013).

### R10. Failure reasons shown to managers

- **Decision**: Managers see a category (timed out, parameter no longer valid, report error); the database error text is shown to admins only.
- **Rationale**: PostgreSQL messages can quote data or schema names; managers cannot see report SQL today (apart from export, spec decision 8).
- **Alternatives considered**: Showing raw errors to managers, as admins see them in the query editor.

### R11. Secret addresses (share, embed, manage, confirmation)

- **Decision**: Tokens are 32 random bytes, URL-safe base64, carried in the URL path. Lookups are by SHA-256 digest (unique index).
  - **Share link**: only the digest is stored; the address is shown once at creation. The Sharing panel lists links by label, creator, expiry and view count, and can revoke them.
  - **Embed**: the token is stored (the panel must keep showing the snippet) and is replaced every time embedding is turned on (FR-038).
  - **Manage link**: the token is stored per recipient (it must be identical in every delivery, FR-026).
  - **Colleague confirmation**: digest only, single use, 7-day expiry.
  - Stored token columns are added to Data Explorer's `sensitive_column_names`, are never serialized except to the manager surface that needs them (embed snippet), and never appear in group-log entries.
- **Rationale**: FR-026, FR-031, FR-037, SC-005; store the least that each requirement allows. Path tokens survive mail-gateway link rewriting; the response to an unknown digest is identical to expired/revoked/withdrawn.
- **Alternatives considered**: Numeric ids (PRD; rejected by the spec); deriving tokens with an HMAC of the site secret so nothing usable is stored (every link dies if the secret is rotated); signed, self-describing tokens (cannot be revoked individually without a store anyway).

### R12. Sign-in-free pages are server-rendered and script-free

- **Decision**: Share page, embed, manage page and confirmation page are rendered by Rails views with a dedicated minimal layout in the plugin: no application shell, no site navigation, no JavaScript. Tables and numbers are HTML; bar and line charts are inline SVG produced server-side from the stored rows. Responses carry `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`; the generic "not available" page is a single shared template with a single status (404) for unknown, expired, revoked, withdrawn, not-ready-to-serve and feature-off. All state changes on the manage and confirmation pages are `POST` forms with CSRF tokens; `GET` never changes anything (FR-027).
- **Rationale**: FR-032, FR-034, FR-046, FR-047 and the `CLAUDE.md` XSS rules. Booting the Ember app for anonymous visitors would expose the forum shell and, on sign-in-required sites, redirect to login.
- **Alternatives considered**: An anonymous Ember route reusing the Chart.js component (exposes the app shell; needs script on a page that is deliberately public).
- **"Not ready" state**: a valid link whose tile has no stored result yet renders the tile title with a "result not ready" notice (spec edge case); this is the only non-data state that differs from "not available", and it is reachable only with a valid token.

### R13. Embeds

- **Decision**: `GET /data-explorer/embed/:token`. The token is the authorisation. The response always sets its own `Content-Security-Policy: frame-ancestors` listing `https://<host>` for every `EmbeddableHost` (independent of the two core settings that make this optional elsewhere) and removes `X-Frame-Options`. As defence in depth the request is refused with the generic page when `Sec-Fetch-Dest` is present and is not `iframe`, or when a `Referer` is present and `EmbeddableHost.url_allowed?` rejects it. If the site has no embeddable hosts, embedding cannot be turned on. `scheme=light|dark` selects one of two fixed stylesheets. "Open in Discourse" is rendered only when the request carries a session of a current group member; the data shown never varies by viewer.
- **Rationale**: FR-035–FR-039, spec decision 5.
- **Known limits**: `EmbeddableHost.allowed_paths` cannot be expressed in `frame-ancestors`, so the restriction is per host. Browsers usually do not send the forum session cookie to a cross-site iframe, so "Open in Discourse" will mostly appear only on same-site intranets. Implementation must confirm with a request spec that the per-response CSP header is not replaced by `ContentSecurityPolicy::Middleware`.
- **Alternatives considered**: Referer-only check (PRD; forgeable); a script-tag embed (needs CORS and script on the host page).

### R14. Subscriptions: schedule and delivery

- **Decision**: A subscription stores frequency (`daily`, `weekdays`, `weekly`, `monthly`), day of week / day of month where relevant, time of day, IANA timezone, skip-when-empty and a target (dashboard or one tile). Each recipient row stores its own format, optional time override, paused flag and a precomputed UTC `next_delivery_at`. `Jobs::DeliverDueDashboardSubscriptions` runs every 5 minutes, claims due recipients by atomically advancing `next_delivery_at`, and enqueues one delivery job per subscription slot. The delivery job refreshes any included tile older than 15 minutes (FR-025), then builds content **per recipient** through R6 and R5.
  - Account holders: one personal message from the system user (`PostCreator`), tables as Markdown (first 100 rows, cells escaped), CSV as an upload created the way `ReportGenerator.create_csv_upload` does today.
  - Email-only recipients: a plugin mailer built with `Email::BuildEmailHelper` and sent with `Email::Sender` so the delivery is written to the email log; CSV travels as an email attachment, never as a forum upload link.
  - Monthly day-of-month above 28 is clamped to the month's last day. "Weekdays" is Monday–Friday in the subscription's timezone.
- **Rationale**: FR-021–FR-028, SC-009 (5-minute tick, 10-minute target). Claim-then-send gives at-most-once delivery after a crash.
- **Alternatives considered**: Reusing the automation plugin's recurring trigger (optional dependency; per-recipient time/format and manage links do not fit its model; FR-049 says existing automations stay unchanged); cron-style expressions (more than the four frequencies requires).

### R15. Email-only recipients and "Add a colleague"

- **Decision**:
  - Addresses are normalised and validated with the site's existing email validation and blocked-domain rules. An address that belongs to an account is stored as that account (and delivered by personal message) only if the account is a current member; otherwise it is refused.
  - The refusal shown to a non-admin manager is one generic message covering every cause (invalid, blocked, already a recipient, cannot be added), and adding recipients is rate-limited per manager.
  - Add a colleague (manage page): always answers "if this address can be added, it will receive a confirmation message" regardless of outcome; limited to 3 requests per recipient per day and by IP; the confirmation email contains no report data and one confirm link; the address counts toward the limit while pending; managers get a notification and see the address marked "added by a recipient"; colleague-added recipients have no Add a colleague control and the server refuses it for them.
- **Rationale**: FR-022, FR-029, the edge cases on existing accounts and limits. Generic answers avoid turning these forms into a way to test whether an address has an account.
- **Residual risk**: a manager can still infer something from a refusal. Accepted with rate limiting; see sign-off list.

### R16. CSV safety

- **Decision**: A new `SafeCsv` writer is used for share-page downloads, email attachments and subscription uploads: any cell beginning with `=`, `+`, `-`, `@`, tab or carriage return is prefixed with `'`. The existing `ResultFormatConverter#to_csv` (admin and member downloads, automations) is left as it is.
- **Rationale**: FR-047 without changing existing behaviour (FR-049).
- **Alternatives considered**: Changing the shared converter (alters existing exports that scripts may parse).

### R17. Parameter validation for tiles

- **Decision**: `TileParameters.validate(query_or_sql, values)` walks the report's declared parameters, casts each saved value with the existing `Parameter#cast_to_ruby`, and returns errors keyed by parameter name; unknown keys are rejected; internal parameters make the report unusable for tiles. Values are stored as entered and re-validated at every refresh. For pending imports the declarations are parsed from the file's SQL text (`Parameter.create_from_sql(sql, strict: true)`) — parsing only, the SQL is never executed.
- **Rationale**: FR-009, FR-044, acceptance scenario 1.4 (message names the parameter — today's cast errors do not always).
- **Gap**: The spec mentions "a value outside a declared list". The parameter syntax has no way to declare allowed values, and adding one changes admin report authoring, which is outside this feature. The validator is structured so such a check slots in if the syntax gains it. Listed for sign-off.

### R18. Export and import

- **Decision**:
  - **Export**: manager/admin only; JSON document, format version 1 ([contracts/dashboard-file-format.md](./contracts/dashboard-file-format.md)); includes only tiles the exporter can see; no ids, tokens, recipients or results.
  - **Import** is two requests carrying the same file: `preview` (no writes) returns the plan; `apply` re-validates and runs in one transaction. Limits: 1 MB, version 1, at most `data_explorer_dashboard_max_tiles` tiles. A file tile attaches to an existing report only when name and SQL are identical (after trimming trailing whitespace) **and** `guardian.user_can_access_query?` holds for the importer. Otherwise: admin importer → `CreateQuery` runs with the admin's guardian; non-admin importer → a `pending report request` row stores the definition and the tile is created with no report.
  - **Approval** is an admin-only action in the plugin's admin area that shows the full SQL, then calls the existing `CreateQuery` service as that admin (tag `imported-dashboard`, shared with the dashboard's group) and attaches the waiting tiles. Rejection deletes the definition, leaves the tiles as removable placeholders, and notifies the requester. When an identical visible report already exists the admin is told so before approving.
- **Rationale**: FR-040–FR-045, SC-006. No code path reachable by a non-admin creates a `Query` row or passes file SQL to `run_query`.
- **Alternatives considered**: Server-side staging of the uploaded file between preview and apply (state to clean up; re-upload is simpler and the plan is recomputed from the same bytes).

### R19. Group activity log

- **Decision**: Events are written as `GroupHistory` rows with the existing `change_group_setting` action, `subject` set to a namespaced key such as `report_dashboard.tile_created`, a short human-readable `new_value` (titles, usernames, masked email addresses — never tokens), and `target_user_id` where a person is the object. When the actor has no account (Add a colleague), the system user is the acting user and the entry says which recipient acted.
- **Rationale**: FR-048 using the log group owners already read, with no change to the core enum or the core log UI.
- **Alternatives considered**: New enum values in core `GroupHistory.actions` (a core change naming a plugin concern); a plugin-owned audit table (not "the group's activity log").
- **Limit**: entries show under the generic "change setting" action with the subject as the discriminator. Listed for sign-off.

### R20. Frontend structure

- **Decision**: New child route `group.reports.dashboard` (`/g/:name/reports/dashboard`). `group.reports.index` keeps the list; when the feature is on it redirects to the dashboard unless `?tab=list` is present. A tab bar in `templates/group/reports.gjs` is rendered only when the feature is on. Components are Glimmer `.gjs` built from ui-kit primitives (`d-modal`, `d-button`, `d-reorderable-list`/drag handle for ordering, `d-empty-state`, `d-relative-date`), FormKit for the tile, subscription and sharing forms, the existing `DataExplorerChart` and result-type components for rendering, and BEM class names under a new `report-dashboard` block. Data is loaded with `ajax` into plain tracked objects (no WarpDrive models, matching the existing group report routes).
- **Rationale**: `CLAUDE.md` UI rules; smallest departure from the plugin's current group pages; "feature off ⇒ unchanged" is a single conditional.
- **Server routing note**: the new `GET /g/:group_name/reports/dashboard` routes must be declared before the existing `GET /g/:group_name/reports/:id`, which has no constraint on `:id`.
- **Alternatives considered**: Replacing the index route with the dashboard (changes behaviour of an existing URL for bookmarks).

### R21. Settings

- **Decision**: `data_explorer_dashboards_enabled` (default false, client), `data_explorer_dashboard_max_tiles` (default 24, min 1, max 100, client), `data_explorer_subscription_max_external_recipients` (default 10, min 0, max 100, client). Refresh interval, capacity and stored-result size are constants. Every controller in the feature has a `before_action` raising `Discourse::NotFound` when the feature setting (or the plugin) is off; jobs return early.
- **Rationale**: FR-001, FR-006, FR-022.

### R22. Usage measurement (SC-007, SC-011)

- **Decision**: Count distinct weekly dashboard viewers per group with a Redis HyperLogLog (`PFADD` on dashboard load, 12-week expiry) and tile views with a daily counter; expose both through the plugin's existing `register_stat` mechanism. No per-user view history is stored.
- **Rationale**: The success criteria need the numbers; nothing else in the feature needs who-viewed-what.

## Decisions needing sign-off

These follow from the spec's own open decisions and from gaps found during research. None blocks planning; each is isolated so it can be reversed.

1. **Spec decisions 1–8** (spec → Assumptions) still need the PM and the Data Explorer maintainer. The design implements them as written.
2. **No allowed-value lists for parameters** (R17): validation covers type and required-ness only.
3. **Share-link address is shown once** (R11): managers create a new link rather than re-copy an old one.
4. **Group log entries use the generic "change setting" action** (R19).
5. **Generic refusal when a manager adds an address that belongs to a non-member account** (R15), and the residual inference it allows.
6. **Managers see failure categories, admins see database error text** (R10).
7. **Embed restriction is per host, not per allowed path; "Open in Discourse" depends on the browser sending the session cookie** (R13).
8. **Dashboard, share page and embed show at most the first 200 stored rows of a tile**; the CSV carries every stored row. Deliveries show 100 as the spec states.
9. **JSON:API Kit is not used or changed** (R2). Moving these endpoints to the Kit needs the Kit owner's agreement through `@discourse/dev-xp`.

## Unknowns remaining

None that block design. Items to verify during implementation, each with a test named in [quickstart.md](./quickstart.md):

- The per-response `frame-ancestors` header survives the CSP middleware (R13).
- `d-reorderable-list` supports a wrapping grid; if not, ordering falls back to its move menu (keyboard and touch accessible) with the grid as a read-only presentation.
- Bounce handling for addresses with no account: confirm where `EmailLog` bounce processing can be observed so a recipient is paused after repeated bounces (spec edge case).
