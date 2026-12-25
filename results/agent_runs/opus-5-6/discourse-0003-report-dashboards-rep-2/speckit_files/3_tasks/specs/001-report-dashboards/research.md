# Research: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout. `DE/` means `plugins/discourse-data-explorer/`. Nobody was available to answer questions, so every choice below was made here. The ones that need someone's agreement are collected in [Needs confirmation](#needs-confirmation).

## R1. Where the code lives

- **Decision**: Everything goes in the bundled Data Explorer plugin, under the `DiscourseDataExplorer::GroupDashboards` namespace. Tables are prefixed `data_explorer_`. Two small, domain-free core changes are needed (R12, R13).
- **Rationale**: The spec requires the plugin. "Dashboard" is already taken in this codebase: `AdminDashboardReport`, `dashboard_mounted` and `dashboard_mountable` all mean the *admin* dashboard. "Group dashboard" avoids confusion.
- **Alternatives considered**: Reusing `AdminDashboardReport` and `AdminDashboard::Reports::SourceProvider`. Rejected: they model one global, admin-only layout, take no saved parameters, and cache per viewer.

## R2. One place decides who can see what

- **Decision**: `GroupDashboards::Access` answers every access question from current rows, on every read, download and send. Nothing about access is stored on a tile. "Group report" and "borrowed" are computed from `data_explorer_query_groups` each time.

  | Question | Rule |
  |---|---|
  | Report usable? | query exists, `hidden = false`, no `internal?` parameter |
  | Group report? | usable, and a `QueryGroup` row links it to the dashboard's group |
  | Member sees tile? | belongs to the group (or admin), and: group report, or can open the report through any of their groups |
  | Outside viewer sees tile? | tile active, group report, link or embed or recipient live, and responsible person is currently a manager |
  | Is a manager? | account active, not suspended, not staged; and admin, or `group_users.owner`, or a live manager mark (R3) |

- **Rationale**: Group shares are removed in at least six places (`UpdateQuery`, `QueryUpdater`, `ReplaceQueryGroups`, `RemoveQueryGroups`, `DestroyQuery`, `QueryDestroyer`), some with `delete_all`, which skips callbacks. A hook-based design would miss some. A live check cannot.
- **Alternatives considered**: Revoking links and subscriptions from callbacks. Rejected for the reason above. It would also make restoring access (FR-024) harder.
- **Note**: Admins pass `user_can_access_query?` for everything, so an admin's borrowed tile can keep refreshing as long as they are an admin.

## R3. Report-manager marks that end when membership ends

- **Decision**: `data_explorer_group_managers` stores `group_user_id` (the membership row), not a user id. A mark counts only while that `group_users` row exists.
- **Rationale**: Leaving deletes the row and rejoining creates one with a new id, so an old mark can never match again (FR-005). This holds even for `Group.remove_users_from_automatic_group`, which deletes with raw SQL and fires no event. User merges move the row and keep its id.
- **Alternatives considered**: `user_id` plus the `:user_removed_from_group` event (missed by the raw SQL path); a foreign key with cascade (the migration skill says to avoid foreign keys).

## R4. Stored results

- **Decision**: One `data_explorer_tile_results` row per tile, holding raw columns, column type ids and rows as `json`, plus refresh times. No cards are stored. `StoredResult` exposes the parts of `PG::Result` the existing converters use (`fields`, `ftype`, `values`, `each_row`, `column_values`, `ntuples`).
- **Rationale**: `QueryResultCache` is unsuitable: it is keyed per viewer, expires after 24 hours, drops results over 200 KB and lives in Redis, while the spec needs the last good result to survive failures. Keeping raw values lets cards be resolved for whoever is viewing (FR-012).
- **Row limit**: `SiteSetting.data_explorer_query_result_limit` (default 1000), fetched as limit + 1 to detect truncation, as `QueryRunner` does for typed results.
- **Size limit**: a result over 5 MB is a refresh failure with a reason for managers; the last good result stays.
- **Configuration changes (FR-016)**: the tile has `config_revision`, bumped when the report or parameters change. Results store the revision they were computed for. A result is shown only if the two match, and a late refresh for an old revision is discarded. Editing a report's SQL does not bump it, as the spec asks for the last result to stay.
- **Usage counts**: refreshes do not call `record_run!`, which would inflate report-run statistics and spoil SC-003.

## R5. Cards depend on the viewer

- **Decision**: Split `DataExplorer.add_extra_data` into column classification and relation loading, keeping its signature. The dashboard loads relations once for all tiles. Always pass a guardian.
- **Findings that matter**:
  - With `guardian: nil`, `add_extra_data` applies **no** topic or post filtering. `ResultToMarkdown.convert` does exactly that, so existing scheduled reports put private topic titles in messages. Dashboard deliveries must not reuse it.
  - Only posts and topics are filtered today. For outside viewers we also need `can_see_category?`, `can_see_group?`, `TagGroup.visible`, badge visibility, and user cards only when anonymous visitors may see profiles.
  - Outside viewers use `Guardian.new` (anonymous). When `login_required` is on, no cards are resolved at all and the raw value is shown.
  - `hidden_relations` reveals that a private topic exists, so it is left out for outside viewers.
- **Rationale**: One loader for all tiles bounds query count, which is what makes SC-001 reachable.

## R6. Displaying values safely (FR-055)

- **Decision**:
  - Tile tables render `html$` columns as text. The existing `result-types/html.gjs` uses `trustHTML`; `buildColumnComponents` already accepts a replacement component map.
  - Links are made only for `http`, `https` and site-relative URLs. The existing `url.gjs` puts any value in `href`, including `javascript:`.
  - Message bodies use an HTML table with escaped cells, not Markdown. `ResultToMarkdown.escape_cell` handles `<>&%` and `|` only, so a cell could still produce mentions, images or links. One HTML block with no blank lines is not parsed for inline Markdown.
  - Tile CSV files prefix *text* values and headers starting with `=`, `+`, `-`, `@`, tab or carriage return with `'`. Numbers, including negative ones, are left alone.
- **Alternatives considered**: Changing the existing report table, Markdown and CSV output. Rejected as out of scope: it would alter current exports. Worth raising separately with the maintainer.

## R7. Background refresh

- **Decision**: `Jobs::DataExplorer::EnqueueTileRefreshes` runs every 3 minutes and enqueues up to 40 eligible tiles, least recently attempted first. That gives exactly 200 per 15 minutes. Each tile is its own job on the `low` queue behind a per-tile `DistributedMutex`.
- **Rationale**: Small, frequent batches spread the load. Ordering by last *attempt* stops a tile that always fails from holding up the others.
- **Protections**: `DataExplorer.run_query` already gives a read-only transaction, a 10 second timeout and a row limit (FR-017). Queries run with no current user, so a viewer-dependent report fails even if an earlier check missed it.
- **Refresh now**: a `RateLimiter` keyed by tile, one per minute, `apply_limit_to_staff: true`.
- **Live updates**: MessageBus sends only tile id and refresh time to the group and admins. The browser then refetches through the normal access checks.

## R8. Schedules and sending once

- **Decision**: Each recipient has their own `next_delivery_at` in UTC. A job every minute claims due recipients with `FOR UPDATE SKIP LOCKED`, inserts a delivery row and moves `next_delivery_at` to the next future slot, all in one transaction. A unique index on `(recipient_id, scheduled_on)`, using the recipient's local date, prevents duplicates.
- **Daylight saving**: slots are computed from local date and time through `ActiveSupport::TimeZone`. A skipped time moves forward and a repeated time uses the first occurrence; the local-date key allows one delivery either way.
- **Downtime**: moving to the next *future* slot means one late delivery, however many slots were missed.
- **PMs**: the post and the `sent` status are saved in one transaction. `PostCreator`'s own notes say to pass `skip_jobs: true` and call `enqueue_jobs` after commit when wrapping it.
- **Email**: status becomes `sending` and is committed before contacting the mail server. If the outcome is unknown, the row becomes `unconfirmed` and is never resent. Only errors that happen before a connection exists are retried.
- **Trade-off**: "at most once" (FR-031) means a crash in the middle of sending an email can lose that email.
- **Fresh tiles first (FR-029)**: one job per subscription refreshes stale tiles, then enqueues one send job per recipient, so 15 recipients do not cause 15 refreshes.

## R9. Email-only recipients and people who leave (FR-021)

- **Decision**: On adding an address, record any matching account and its membership row. Three things then stop the entry for good (`stopped_at`):
  1. Events: `:user_removed_from_group`, `:user_suspended`, `:user_anonymized`, a `before_destroy` callback on `User` (the `:user_destroyed` event is too late, the addresses are gone), and an `after_save` when `active` becomes false.
  2. A check just before each send, comparing the recorded membership and account with current rows.
  3. An hourly reconcile, which also links addresses to accounts created or joined later.
- **Rationale**: Events alone miss the raw SQL path in R3 and anything that happens while the plugin is off, because plugin hooks only run when it is enabled. The recorded membership row reveals both cases later.
- **Re-adding**: only a manager can clear `stopped_at` or `unsubscribed_at`, and doing so issues a new secret. Colleagues get one neutral refusal in every case, so they learn nothing about the address.
- **Matching**: `lower(email)` or `normalized_email`, over all of an account's addresses.

## R10. Secrets in links

- **Decision**: 64 hex characters from `SecureRandom.hex(32)`, a separate one for each share link, embed and recipient. Hex survives line wrapping and link rewriting.

  | Secret | Stored as | Why |
  |---|---|---|
  | Share link | SHA-256 digest, shown once | the panel never needs to show it again |
  | Embed | plain | other managers must be able to copy the snippet again |
  | Manage link | plain | the same link goes in every delivery (FR-034) |

- **Rationale**: Deriving links from the site's secret key was rejected: Discourse can keep that key in Redis, so losing Redis would break every permanent link.
- **Mitigation for plain secrets**: add the columns to `DataExplorer.sensitive_column_names`, and leave them out of serializers and `inspect`. Anyone who can read them through SQL is already an admin.

## R11. Public pages

- **Decision**: Three server-rendered pages with no JavaScript and their own minimal layout: `/pub/reports/tile`, `/pub/reports/embed`, `/pub/reports/delivery`. Charts are SVG drawn on the server, with the data table alongside.
- **Why under `/pub/`**: `DiscourseURL`'s `SERVER_SIDE_ONLY` list already sends `/pub/` links to the server. Without that, a manage link clicked inside a PM would open a client-side 404. Core only routes `/pub/:slug`, so there is no clash.
- **Why not the `no_ember` or `publish` layouts**: both load `js/pageview`, which reports the page's full URL to be stored in `browser_pageview_events`. That would write the secret to the database and logs. They also load theme and analytics scripts.
- **Headers set by the controller**:
  - `Content-Security-Policy` with `default-src 'none'` and no scripts. `ContentSecurityPolicy::Middleware` leaves a response alone if the header is present, so `embed_any_origin` and `content_security_policy_frame_ancestors` cannot loosen it (FR-050).
  - Embed: `frame-ancestors` from `EmbeddableHost.cached_frame_ancestor_urls`, or `'none'` when the list is empty, and no `X-Frame-Options`. Other pages: `DENY`.
  - `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- **Caching**: `AnonymousCache` only stores responses that ask for it through `discourse_expires_in`. These pages must never call it, or withdrawal would be delayed.
- **Direct visits to an embed**: refused when `Sec-Fetch-Dest` is present and is not `iframe` or `frame`. A missing header is allowed, as older browsers do not send it.
- **Requests that change things**: the secret in the form is the credential, and the session is not used, so CSRF tokens add nothing. GET requests never write, except the share-link view count.
- **HTTPS**: core lists embedding hosts as `https://` only, so an intranet page served over plain HTTP cannot show a tile.

## R12. Keeping secrets out of logs (FR-066)

- **Decision**: Put the secret in a query parameter named `token`, not in the path.
- **Rationale**: `token` is already in `filter_parameters`, and Rails filters query strings in logged paths but not path segments.
- **Remaining gaps and fixes**:
  - Logster saves the request address with errors. A `prepend_before_action` reads the token and then removes it from the request environment.
  - `config/nginx.sample.conf` logs the raw request line. Add a general `map` that redacts any `token=` value. This is a core change for the infrastructure owners to review. Sites with their own proxy must do the same; document it.
- **Alternatives considered**: a URL fragment (needs JavaScript, and mail link rewriting may drop it).

## R13. Activity records

- **Decision**: Add a core registry, `register_group_history_action(name, id)`, that `GroupHistory.actions` includes even when the plugin is disabled, so old entries stay readable. The plugin uses ids from 1001. Admin decisions use `StaffActionLogger#log_custom`.
- **Findings**:
  - `BasicGroupHistorySerializer` hides `prev_value` and `new_value` from non-admins but always shows `subject`. So `subject` holds only a neutral reference such as `tile #12`. Titles, which could belong to a borrowed report, go in `new_value`.
  - `acting_user_id` is required. Additions by an email-only recipient use the system user, and the subject names the recipient entry.
  - Some moderators can read these logs, so email addresses are partly masked in them.
- **Alternatives considered**: changing the shared `Enum` from the plugin (hidden coupling); a separate plugin log (FR-065 asks for the group's log).

## R14. Import and approval

- **Decision**: Preview and import are two stateless requests; the file is sent both times with the preview's digest and the dashboard version. Unknown reports become `data_explorer_pending_queries` rows, which nothing can run. Approval requires the digest of the content the admin saw.
- **Reading a file safely**: parameters come from `Parameter.create_from_sql`, which only parses text. No SQL from the file reaches the database, not even through `EXPLAIN`. Limits: 1 MB per file, 100,000 characters per query, nesting depth 10.
- **Creating the report**: through the existing `CreateQuery` and `AddQueryGroups` services with the approving admin's guardian, tagged `imported-dashboard`.
- **Not telling managers**: a report that exists but that they cannot open gives the same "waiting" result as one that does not exist (FR-060). Admins see which case applies.
- **Admin review page**: a second tab on the plugin's admin page. The reviewable queue was considered, but moderators use it, and it cannot approve a whole import at once.
- **File format**: the PRD is not in this repository, so its "version 1 format" could not be checked. [dashboard-file.md](./contracts/dashboard-file.md) defines one from the spec.

## R15. Editing conflicts

- **Decision**: The dashboard has a `version`. Every change to tiles or layout sends the version it was based on; a mismatch returns 409 with a prompt to reload. The check and increment happen under a row lock.
- **Rationale**: Matches the spec's edge case. Background refreshes do not change the version, so they never cause conflicts.

## R16. API style

- **Decision**: Plain Discourse controllers with `Service::Base` services. No change to the JSON:API Kit or to `QueryResource`.
- **Rationale**: `CLAUDE.md` allows using the Kit but not changing it without its owner. These endpoints serve one screen each, and plugin group-report endpoints already work this way. The notice for admins editing a report (FR-046) goes in `QueryDetailsSerializer`, which the edit page reads.

## R17. Frontend

- **Decision**:
  - `group.reports.index` redirects to `group.reports.dashboard` when the feature is on. The current list moves to `group.reports.list`. `GET /g/:group/reports.json` is unchanged.
  - New server routes go **before** `/g/:group_name/reports/:id`, which has no constraint and would otherwise treat `dashboard` as a report id.
  - Reuse `ParamInputForm`, `DataExplorerChart`, `chart-helpers` and `result-columns`. Use FormKit for forms and ui-kit for controls.
  - Drag tiles with the ui-kit drag modifiers. A **Move** menu gives the same actions from the keyboard.
- **Navigation**: the existing link needs `has_visible_data_explorer_queries`. Managers also need to reach an empty dashboard to import into it, so a new `can_manage_report_dashboard` attribute shows the link to them as well.

## R18. Settings

- **Decision**: `data_explorer_dashboards_enabled` (off, sent to the client, depends on `data_explorer_enabled`), `data_explorer_dashboard_max_tiles` (24, maximum 100), `data_explorer_dashboard_max_email_recipients` (10, maximum 100). Refresh limits are constants.
- **Rationale**: The PRD names the first. It is a permanent admin choice, so the upcoming-changes framework is not used.

## R19. Rate limits on public pages

- **Decision**: Failed lookups count against the IP address (20 per minute), checked *before* the lookup so that the limit reveals nothing. Successful views are limited per secret and IP: 600 per minute for embeds, 60 for share pages, 10 for CSV and for changes on manage pages.
- **Rationale**: An intranet page can bring a whole office from one address at 09:00. A low per-IP limit would break it.
- **Note**: Discourse's site-wide per-IP limits still apply. Large intranets may need theirs raised; document it.

## R20. Measuring use (SC-011)

- **Decision**: `data_explorer_dashboard_visits`, one row per dashboard, user and day, plus a default report "Weekly active dashboard viewers by group". Append the report at the **end** of `Queries.definitions`: default ids come from position, so inserting it elsewhere would renumber existing ones.

## Needs confirmation

None of these block the build, but each should be agreed before beta.

| # | Question | Who | Default taken |
|---|---|---|---|
| 1 | Does the file format match the PRD's version 1? | PM | contract written from the spec |
| 2 | The spec's nine departures from the PRD, and its two reviewer points | PM, eng lead, maintainer | as in the spec |
| 3 | Core registry for group log actions | core reviewers | added |
| 4 | Redacting `token=` in the nginx sample | infrastructure | added |
| 5 | Lost email preferred over a duplicate after a crash | PM | yes |
| 6 | Existing scheduled reports show private titles, and existing tables trust `html$` and `javascript:` values | maintainer | left unchanged, reported here |
