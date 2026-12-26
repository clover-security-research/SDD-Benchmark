# Phase 0 Research: Report Dashboards

All unknowns from the Technical Context are resolved here. `DE` = `plugins/discourse-data-explorer`. Nobody was available to answer questions, so choices the spec leaves open were made here; those with product impact are repeated in [plan.md](plan.md#decisions-for-product-review).

## R1. Where the feature lives

- **Decision**: In DE, under a `DiscourseDataExplorer::Dashboards` namespace, with small generic changes in core (R17).
- **Rationale**: The spec ships it in the bundled plugin; queries, group sharing, parameters, charts and the group Reports pages are already there. JSON is served by ordinary Rails controllers. The JSON:API Kit is not needed and is not changed.
- **Alternatives considered**: A new plugin (needs DE internals and could be enabled without it). Extending core `lib/admin_dashboard` (admin-only, one per site, no group dimension).

## R2. Making withdrawal dependable (FR-045 to FR-048)

**Findings**: callbacks and events cannot be the source of truth.

| Path | Behaviour today |
|---|---|
| `RemoveQueryGroups`, `QueryUpdater`, `query.groups = …` | Delete `data_explorer_query_groups` rows, mostly with `delete_all`: no callbacks |
| `GroupManager#remove` | `delete_all`, then `:user_removed_from_group` |
| `Group.remove_users_from_automatic_group` | Raw SQL `DELETE`: no event |
| `GroupOwnerManager#remove` | `update_all(owner: false)`: no event at all |
| Plugin `on(:event)`, `add_model_callback` | Do not fire while the plugin is disabled |
| `DestroyQuery`, `QueryDestroyer` | Only set `hidden: true`; grants stay, and saving the query un-hides it |

- **Decision**: three layers, in order of authority.
  1. **Bind to the identity of the grant.** Share links and embeds store the `data_explorer_query_groups.id` and `group_users.id` they were created under; recipients store their `group_users.id`. Re-sharing or rejoining creates a new row with a new id, so the old binding can never become valid again, whichever code path removed it.
  2. **Check live on every request and immediately before every send** through one object, `Dashboards::Access`. No channel has its own rule. A failed check denies first, then records the end durably.
  3. **Record eagerly** with `Dashboards::EndAccess`: called from the sharing and destroy services, a `Query` callback on `hidden` changes, and handlers for membership, owner and admin changes. It revokes, turns off, logs and notifies. `Jobs::ReconcileDashboardAccess` (every 10 minutes, and when either setting is re-enabled) catches the rest.
- Handlers use `DiscourseEvent.on` and model callbacks **not gated** by `enabled?`, so withdrawals made while the feature is off still count.
- Owner and admin status change without a new row id, so for those the durable record comes from layer 3. This is why core must emit an event on owner removal (R17).
- **Alternatives considered**: Events only (misses the paths above). Database triggers (Discourse uses them only for column retirement). A periodic sweep only (violates "from the next request").

## R3. Who may see a tile

- **Decision**: `Access#can_view_tile?` = query exists, is not hidden, and the user is an admin or belongs to a group the query is shared with. Built on the existing guardian rule plus an explicit `hidden` check, because `user_can_access_query?` returns true to admins for hidden queries. Grants are preloaded for the whole dashboard to avoid N+1.
- A manager who cannot open a tile's report may still move or remove it and stop its links and embed (protective actions), but may not see its title, edit, refresh, share or subscribe to it.
- Everywhere a hidden tile must be named to such a person (activity log, notifications, import summary, Sharing panel) it is called "Tile in position N" or `tile:<id>`. The group activity log is readable by owners who may not have access to the report, so **it never contains tile titles or report names**.

## R4. Stored results

- **Decision**: One row per tile in `data_explorer_tile_results` (`columns`, `column_types`, `rows` as `jsonb`), with a `definition_digest` = SHA-256 of the query SQL and the tile's saved values.
- The digest is compared **on read** with the current definition. A mismatch means "Waiting for first refresh". This enforces FR-019 for every way a query can change, including `DefaultQuerySync`, which rewrites bundled queries on deploy.
- Rows are raw values. Related objects are resolved per viewer at read time (R5), never stored.
- Refresh writes only if the digest it ran is still current. Results over 5 MB serialized are a failed refresh with a clear reason.
- **Alternatives considered**: `QueryResultCache` (Redis, 24-hour expiry, 200 KB cap, 50 entries, keyed by viewer, and stores relations rendered with the *runner's* access). It cannot keep a last good result and would breach FR-013.

## R5. Related objects per viewer (FR-013)

**Findings**: `DataExplorer.add_extra_data` filters only topics and posts by guardian. Users, badges and tag groups are not filtered; groups and categories are resolved in the browser. `ResultToMarkdown` passes `guardian: nil`, so existing automation messages include every title. `hidden_relations` reveals which ids were withheld.

- **Decision**: `Dashboards::ViewerRelations` reuses the column detection and pluck definitions from `add_extra_data`, through a `StoredResult` object that offers the same reader methods as `PG::Result`, and applies a visibility rule for every type:

| Type | Rule |
|---|---|
| topic, post | Existing guardian filtering |
| user | `guardian.can_see_profile?` (honours `hide_user_profiles_from_public`) |
| group / category | `can_see_group?` / `can_see_category?`, resolved on the server |
| tag group | `TagGroup.visible(guardian)` |
| badge | Badges enabled and badge enabled, unless admin |
| reviewable | Link only, to staff |

- An object the viewer cannot see is shown as its bare id. `hidden_relations` is never sent for tiles.
- Share pages, embeds and email always use an **anonymous guardian**, even if the browser is signed in as an admin. Anonymous topic visibility does not consult `login_required`, so the result matches the spec's "public version of the forum".
- `ResultToMarkdown` is left alone so existing automations do not change.

## R6. Reports that depend on who runs them (FR-012)

- **Decision**: A query with any `internal?` parameter (`current_user_id`) is refused as a tile, on save and on import. A tile whose query gains one goes to state `viewer_dependent`. Background refreshes run with no current user.

## R7. Validating saved values (FR-010)

**Findings**: `Parameter#cast_to_ruby` validates types, but `user_list` and `group_list` raise `NoMethodError` for unknown names, `int_list` turns `"abc"` into `0`, integer patterns use line anchors, and `create_from_sql` silently drops malformed declarations.

- **Decision**: `Dashboards::ParamValues` wraps the existing cast: rejects unknown keys and non-scalar values, checks list elements strictly, converts unexpected errors to validation errors, and always names the parameter. Shared by save, import and refresh.
- Validation runs on save and on refresh, not on each view, because casting can query the database. When the definition digest changes, the tile is queued for refresh and shows "Waiting for first refresh" or "Needs attention".

## R8. Background refresh (FR-015 to FR-018)

- **Decision**: `Jobs::ScheduleTileRefreshes` runs every minute and enqueues `Jobs::RefreshTile` on the `low` queue for tiles whose last success **and** last attempt are both over 15 minutes ago, ordered by the later of the two, oldest first. Budget: 200 minus background attempts in the last 15 minutes, counted in the database. Ordering by attempt stops permanently failing tiles from starving others.
- `RefreshTile` takes a per-tile `DistributedMutex`, then skips if someone else refreshed meanwhile. The existing read-only transaction, 10-second timeout and row limit apply.
- **Refresh now**: `RateLimiter.new(nil, "de-tile-refresh-#{id}", 1, 1.minute)`. The user is `nil` on purpose: it makes the limit shared by all managers and avoids the staff exemption. The response carries the retry time.
- Refreshes do not call `record_run!`, so `QueryStat` keeps measuring runs by people. SC-003 is measured from it.
- Failure stores a category and the primary database message only, without PostgreSQL's `LINE 1: …` context, because that quotes the query. Only managers who can open the report see it.

## R9. Credentials: storage and derivation (FR-028, FR-036, FR-041, FR-058)

**Constraint**: Data Explorer can read every table, so nothing stored may be usable as a link. Yet manage links and embed codes must be shown again, unchanged.

- **Decision**:
  - *Share links and confirmation links*: random 256-bit token, shown or sent once, stored only as SHA-256. The Sharing panel cannot show an old link again; the manager creates another.
  - *Manage links and embed codes*: `HMAC-SHA256(safe_secret_key_base, "de-dashboards:v1:<database>:<purpose>:<nonce>")`. The table holds the random nonce and the SHA-256 of the token. The nonce is useless without the server secret, which is in no table. There is precedent in `EmailLoginCode`.
  - Tokens are 64 lower-case hex characters, and lookup strips whitespace and ignores case, which survives mail-security rewriting.
- **Alternatives considered**: `UnsubscribeKey`-style plaintext keys (readable by a report). Numbers from the PRD (guessable). A site setting as the key (`site_settings.value` is readable by a report). Encrypting stored tokens (same dependency on the server secret, more machinery).
- **Consequence**: if a site changes its secret key, links already sent keep working (digest lookup) until the next delivery, which carries a new link and replaces the digest. Embedded pages also keep working, but the Sharing panel can no longer rebuild their snippet: it says so and offers Reset. Documented for operators.

## R10. Keeping credentials out of logs and tables

**Findings**:

| Place | Risk |
|---|---|
| Rails and lograge | Parameters matching `token` are already filtered, path segments are not |
| nginx (`config/nginx.sample.conf`) | Logs `$request` and `$http_referer` in full |
| Logster | Captures the raw URI of requests that raise |
| `js/pageview`, loaded by the `no_ember` layout | Sends the full URL to `/srv/pv`, stored in `browser_pageview_events`, **readable by a report** |
| `posts.raw`, `posts.cooked`, `topic_links` | A manage link in a personal message would be **readable by a report** |
| Sidekiq | Job arguments can be logged |

- **Decision**:
  - The credential is always a query parameter called `token`, never a path segment.
  - Public pages use their own layout with **no scripts at all**: no beacon, no theme or plugin HTML.
  - The controller moves the token into an instance variable and scrubs the request environment before anything else runs. Unexpected errors are reported without the URI.
  - `nginx.sample.conf` gets a `map` that redacts `token=` values in `$request` and `$http_referer`. Self-hosters with their own nginx file are told in the setting description.
  - `Referrer-Policy: no-referrer` on every public page.
  - Jobs receive record ids only. No tokens, no addresses.

## R11. Manage links in personal messages

- **Decision**: The message contains `/report-dashboards/deliveries/<recipient id>/open`, which is not a credential: it requires sign-in as that recipient and redirects to their manage link. When Discourse emails the message, a `:reduce_cooked` handler replaces that URL in the HTML with the real manage link, so it works from a mailbox without signing in. The replacement happens only if the recipient and the system user are the message's only participants.
- **Rationale**: It is the only way to satisfy both FR-028 (works without sign-in) and FR-058 (not retrievable by a report), since posts are ordinary rows. Both URLs are the same in every delivery.
- **Cost**: The plain-text part of that notification email carries the sign-in URL.
- **Alternatives considered**: The real link in the post (breaches FR-058). Only the sign-in link everywhere (breaches FR-028).

## R12. Public pages (share, manage, confirm, embed)

- **Decision**: Server-rendered ERB with a minimal layout. Bar and line charts are inline SVG built on the server. Forms are plain HTML and work without JavaScript.
- Every response: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`, no cookies set, and its own `Content-Security-Policy` (core middleware leaves an existing one alone): `default-src 'none'`, own styles only, `form-action 'self'`, `base-uri 'none'`, `frame-ancestors 'none'` except for embeds.
- They skip `redirect_to_login_if_required`, `block_if_requires_login` and `redirect_to_profile_if_required`, as `EmailController` does, so they work on sign-in-only forums. Nothing else in DE skips them.
- Unknown, expired and revoked tokens run through the same code and return the same 404 body.
- Changes are `POST` with the token in the body. The unguessable token takes the place of the CSRF token, and no ambient session is used.
- Limits per IP: 60 page views, 20 changes and 20 downloads a minute.
- **Alternatives considered**: Ember pages (would preload site data, load the page-view beacon, and are too heavy for an iframe). Chart.js on public pages (needs scripts and a wider policy).

## R13. Embedding (FR-040 to FR-044)

**Findings**: core's `EmbedController` accepts any origin with `embed_any_origin`; the core `frame-ancestors` policy can be switched off by a setting and lists `https://` only.

- **Decision**: a separate action that ignores those settings and requires **both**:
  1. `frame-ancestors` built only from `EmbeddableHost` rows (`http://` and `https://`), enforced by the browser. No rows gives `'none'`. `X-Frame-Options` is removed for this response only.
  2. A `Referer` for which `EmbeddableHost.record_for_url` finds a row. This also applies path limits. A missing `Referer`, or an origin-only one for a path-limited host, is refused.
- The snippet is an `<iframe>` with `referrerpolicy="no-referrer-when-downgrade"` so that path limits can be checked.
- Failure of either check returns the same neutral page with no data. The code, not the `Referer`, is what protects the data (FR-041, FR-044).
- `scheme=light|dark` selects the default theme's scheme with the existing stylesheet helpers. "Open in Discourse" appears only for a signed-in viewer who may open the dashboard, so it never reveals the group's name.

## R14. Schedules and at-most-once delivery (FR-020, FR-026)

- **Decision**:
  - Frequency and day belong to the subscription; time, timezone and format can be overridden per recipient. `Dashboards::Schedule` is a pure function from those values to the next UTC instant and its **local date**. A skipped local time moves to the first valid instant after the gap; a repeated one uses the first occurrence; months without the chosen date use their last day.
  - `Jobs::ScheduleDashboardDeliveries` (every minute) selects recipients with `next_delivery_at <= now`. In one transaction it inserts a delivery row and advances `next_delivery_at` from *now*, so an outage yields one catch-up.
  - A unique index on `(subscription_id, destination_key, occurrence_on)` guarantees one per day. `destination_key` identifies a user or a normalized address, so someone listed both by name and by address gets one.
  - States: `claimed` → `sending` → `sent`, `skipped` or `failed`. Retries are allowed only from `claimed`. A crash during `sending` is not retried, because duplicates are forbidden and a miss is within the 1% allowance.
  - A catch-up more than 24 hours late is skipped, so re-enabling the feature does not send stale reports.
  - Tiles needed within 5 minutes are refreshed ahead, so morning peaks share one refresh per tile.
- **Alternatives considered**: `DiscourseAutomation` recurring triggers (admin-only, no per-recipient state, spec keeps them unchanged). Mini Scheduler `daily at:` (static, UTC).

## R15. Message content (FR-022, FR-023, FR-057)

**Findings**: `ResultToMarkdown` escapes only `<>&%` and `|`. Result text could still contain images, links, mentions or BBCode. The existing CSV writer does not guard against formulas.

- **Decision**:
  - *Personal message*: tables are written as an HTML block with every cell escaped and newlines removed. Markdown, mentions, emoji and BBCode are not processed inside it. Sent with `PostCreator` as the system user, one message per recipient.
  - *Email*: `DashboardDeliveryMailer` with `Email::Sender`, giving an `EmailLog` row. One recipient per message; headers and titles are squished to a single line. Text in the recipient's locale, or the site default for outside addresses.
  - *CSV*: `Dashboards::SafeCsv` prefixes `'` to any cell or heading beginning with `=`, `+`, `-`, `@`, tab or carriage return, except plain numbers.
  - *Dashboard cells*: always text. `html$` columns are shown as text rather than as HTML, and URL cells are links only for `http`, `https` and relative addresses, with `rel="noopener noreferrer nofollow ugc"`.
- CSV in personal messages is an upload and needs `csv` in `authorized_extensions`, as the automation already requires. Checked when choosing the format **and** when sending.
- Email attachments are **not** subject to `email_total_attachment_size_limit_kb`: it governs post uploads and defaults to 0, which would break FR-023 on every default site. A 10 MB cap per email applies instead; beyond it, the table is sent with a note.

## R16. Outside addresses that belong to members

- **Decision**: On add, on membership changes and at each delivery, the address is matched (case-insensitive, all addresses of the account) against current group members. A match binds `user_id` and `group_user_id` privately, so the delivery goes by personal message and ends when they leave. Managers see only what was typed, and the row still counts toward the limit, so nothing in responses or counts reveals the match.
- The limit is enforced by locking the subscription row and counting active, paused and pending rows.

## R17. Core changes

| File | Change | Why |
|---|---|---|
| `lib/group_owner_manager.rb` | Trigger `:user_removed_as_group_owner` per user | No signal exists (R2) |
| `app/models/group_history.rb`, `lib/plugin/instance.rb` | `register_group_history_action(name, value)` | FR-060 needs group log actions; the enum is closed. Plugin values start at 1001 |
| `lib/email/sender.rb` | Optional `attachments:` argument reusing `fix_parts_after_attachments!` | Attachments added earlier break the sender's assumption that `parts[0]` is the text |
| `config/nginx.sample.conf` | Redact `token=` in the access log | FR-058 (R10) |

None touches files listed under JSON:API Kit in `CODEOWNERS`. `lib/plugin/instance.rb` is the server plugin API; only the front-end `plugin-api.gjs` is owned by dev-xp.

## R18. Import and export (FR-050 to FR-056)

- **Decision**: JSON, `format_version: 1`, at most 1 MB, SQL at most 100,000 characters each. Schema in [contracts/dashboard-file.md](contracts/dashboard-file.md).
- **Import replaces the dashboard's tiles.** The spec asks for a list of what is added, replaced and stopped, which only fits a replacement. Dashboard subscriptions continue; tile subscriptions, links and embeds of replaced tiles stop.
- Two steps: *preview* changes nothing and returns a digest over the file and `layout_version`; *apply* resends the file with that digest and is refused with 409 if either changed.
- Matching requires the same name and SQL, or name and fingerprint when SQL is absent, among reports the importer can open. If SQL is present, the fingerprint is computed here; the one in the file is ignored.
- "Does not exist" and "exists but you cannot open it" give the same response, wording and request. Only admins see that an identical report exists.
- Approval sends the digest of what the admin reviewed and is refused if it differs. The query is created by `CreateQuery` with the tag `imported`.
- Exports contain no ids, addresses, creators, links, codes or subscriptions.

## R19. Group Reports pages

- **Decision**: `/g/:name/reports` opens the dashboard when the setting is on and the list otherwise. New child routes `dashboard` and `list`, declared before `/:query_id` on the client and `/reports/:id` on the server. Existing report URLs and bookmarks are unchanged.
- Data is loaded with `ajax` into tracked classes, not a new WarpDrive model: one screen uses it, and results are not a normalizable resource.
- Arranging uses the ui-kit `DReorderableList`, which already provides drag, a move menu, keyboard handling and announcements. The layout is therefore an ordered list with sizes that a CSS grid flows; there are no free coordinates.
- Forms use FormKit. Charts use the existing `DataExplorerChart` with a table alternative for screen readers.
- Tables show the first 100 rows with the total count; the CSV holds all stored rows.

## R20. Measurement

- **Decision**: `data_explorer_dashboard_views` holds one row per dashboard, user and day, written after the response. A bundled default query, "Weekly active dashboard viewers per group", reports SC-010. Rows are kept for 400 days.
