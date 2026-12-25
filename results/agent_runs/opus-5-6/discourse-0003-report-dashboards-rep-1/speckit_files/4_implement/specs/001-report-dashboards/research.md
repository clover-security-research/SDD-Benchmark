# Research: Report Dashboards

Phase 0 output for [plan.md](./plan.md). Each entry resolves an unknown from the Technical Context or a design choice the spec leaves open. Paths under `DE/` mean `plugins/discourse-data-explorer/`.

## R1. Where the feature lives

- **Decision**: Everything ships in `DE/`, namespaced `DiscourseDataExplorer::ReportDashboards`. The only core source change is a small, domain-free `attachments:` option on `Email::Sender` (R12), plus the regenerated `db/structure.sql`.
- **Rationale**: The spec requires the bundled plugin. Queries, group sharing, parameter casting, execution limits and result components are already there.
- **Alternatives considered**: A new plugin (would depend on Data Explorer's private classes); building on the admin dashboard's `AdminDashboard::Reports` (admin-only, one per site, live results per viewer).

## R2. HTTP and frontend style

- **Decision**: Conventional Rails controllers that call `Service::Base` services, and plain `ajax` from Ember route/controllers, like the existing group report pages. Forms use FormKit.
- **Rationale**: Dashboard, preview, import and refresh are actions on an aggregate, not resource CRUD. No JSON:API Kit framework change is needed, so its owner's approval is not required. The one Kit-using file touched is the plugin's own `QueryResource`, to which `exportable_by_managers` is added.
- **Alternatives considered**: JSON:API Kit resources with WarpDrive models. Rejected for the aggregate endpoints; the plugin registers WarpDrive schemas only for admins today.

## R3. Report manager designation that dies with membership

- **Decision**: `data_explorer_report_managers` references `group_users.id`. A person is a manager when they are an admin, a group owner, or have a designation whose `group_user_id` still matches their *current* `group_users` row.
- **Rationale**: Leaving deletes the `group_users` row and rejoining creates one with a new id, so an old designation can never match again (FR-002). This holds even for bulk or SQL membership removals that fire no event. A daily job deletes orphans; correctness does not depend on it.
- **Alternatives considered**: Keying by `(group_id, user_id)` and cleaning up on `:user_removed_from_group` (one missed event silently restores the role); a column on core's `group_users` (plugin data in a core table).

## R4. One access policy, evaluated per request

- **Decision**: `ReportDashboards::Access` answers every permission question from current database state. Controllers, delivery jobs and public pages all go through it. Rules are listed in [data-model.md](./data-model.md#access-rules).
- **Rationale**: FR-005 forbids treating a stored result, queue entry or link as permission. A single object makes SC-003 testable with one shared example group run against each surface.
- **Alternatives considered**: Deleting tiles, links and subscriptions when access is removed. Rejected: the spec requires them to work again when access is restored, and queries are changed through several paths (`UpdateQuery`, `ReplaceQueryGroups`, `RemoveQueryGroups`, `QueryUpdater`, hidden-query deletion).

## R5. Storing results without viewer-specific details

- **Decision**: Refresh runs `DataExplorer.run_query` with `current_user: nil` and stores only columns, plain rows and per-column render types. Related objects are resolved when read, for each viewer.
- **Rationale**: FR-017 and FR-018. The existing `QueryResultCache` is unsuitable: it is keyed by user, contains resolved relations, expires after 24 hours and drops results over 200 KB.
- **How**: `StoredResult` exposes the subset of `PG::Result` that `add_extra_data` and `ResultFormatConverter` use (`fields`, `values`, `each_row`, `column_values`, `ftype`, `ntuples`). Column classification and relation loading are extracted from `DataExplorer.add_extra_data` into a loader that can batch ids across all tiles, so 12 tiles cost one set of relation queries. `add_extra_data` delegates to it with unchanged output.
- **Alternatives considered**: One stored copy per viewer class (stale permissions, more storage).

## R6. Details for each audience

- **Decision**: `RelationResolver` takes an audience:

  | Audience | Related objects |
  |---|---|
  | Signed-in viewer or PM recipient | Resolved with that user's `Guardian` |
  | Share page, embed, email-only recipient | Resolved with `Guardian.new` (anonymous) |
  | The same, when `login_required` is on | None; plain values only |
  | Email-only recipient, when `private_email` is on | None; plain values only |

  For dashboard surfaces the resolver also restricts types the existing code does not filter: tag groups through `TagGroup.visible`, and on server-rendered pages categories through `Category.secured` and groups through `Group.visible_groups`. Anonymous audiences get no user details when `hide_user_profiles_from_public` is on. Embeds use the anonymous audience even when the visitor is signed in.
- **Rationale**: FR-018, FR-019, SC-004.
- **Finding**: `ResultToMarkdown.convert` calls `add_extra_data(..., guardian: nil)`, which skips all permission checks and prints private topic titles. It must not be reused for deliveries. Its behaviour stays as is for existing automations (FR-055) and should be raised separately with the maintainer.

## R7. Rendering untrusted cell values

- **Decision**: One server-side `HtmlTable` renderer is used for PMs, emails, share pages and embeds. Every cell is HTML-escaped, newlines are collapsed, long cells are truncated with a note, and only `http`, `https` and `mailto` links become anchors. `html$` columns are shown as text there; in the app they are sanitized on the server before reaching the existing component. PM tables are emitted as one HTML block with no blank lines, so Markdown inside a cell (mentions, images, links) is not interpreted.
- **Rationale**: Cells often hold member-written text such as topic titles. Tiles render without a click and reach outsiders, so risk is higher than for a report someone runs.
- **Alternatives considered**: Markdown tables with escaping (fragile; easy to miss a construct).

## R8. CSV

- **Decision**: Extend `ResultFormatConverter#to_csv` with an opt-in that prefixes `'` to non-numeric cells starting with `=`, `+`, `-`, `@`, tab or carriage return. All dashboard CSVs use it. The default output is unchanged.
- **Rationale**: CSVs go to outsiders who open them in spreadsheets. CSVs contain plain values only, so they never need relation resolution.

## R9. Refresh scheduling

- **Decision**: A scheduled job runs every 5 minutes, claims due tiles (15 minutes or older, oldest attempt first) and enqueues one low-priority job per tile, spaced evenly over the next 5 minutes. A run claims at most a third of the cap, and never more than the cap minus claims in the last 15 minutes. Cap: hidden setting, default 200.
- **Rationale**: A 15-minute schedule would let healthy tiles approach or exceed 30 minutes. This gives a worst case of about 25 minutes plus run time (SC-006) and avoids a burst of heavy queries. Jobs are per site, so one multisite tenant does not hold up another, which `cluster_concurrency` would.
- **Failure handling**: Keep the last good rows and time, record a coarse error code, and back off (15 minutes doubling to 6 hours) so broken reports do not use up the cap. A per-tile `DistributedMutex` prevents two runs of the same tile.
- **Stale writes**: The result carries a digest of the query id and saved parameters. A write is dropped if the tile's digest changed during the run; a read ignores rows whose digest does not match.
- **Report edits**: Existing calls to `QueryRunner.invalidate` mark every place where SQL changes. Tiles of that query are enqueued for refresh there; the old result stays until the new one is ready.
- **Statistics**: Background refreshes do not call `record_run!`. Otherwise they would flood `data_explorer_query_stats` and the "last run" column of the List tab.

## R10. Limits on a result

- **Decision**: Keep the 10-second timeout, read-only transaction and `data_explorer_query_result_limit` rows (default 1000). Add a 2 MB ceiling on a stored result; larger results fail with "too large". Store the first 100 rows separately so a dashboard request loads only those for table tiles, and all rows for charts.
- **Rationale**: SC-001 (400 ms for 12 tiles). The byte ceiling bounds memory and storage for wide text columns; the row limit alone does not.

## R11. Deliveries: due times, duplicates, retries

- **Decision**: Each recipient has `next_delivery_at`. A job every minute locks due recipients with `FOR UPDATE SKIP LOCKED`, inserts a delivery row unique on `(recipient_id, occurrence_on)`, advances `next_delivery_at` and enqueues the delivery after commit. The delivery job claims the row (`pending` → `sending`) before it does anything.
  - Rows still `pending` after 5 minutes are enqueued again, covering a lost job.
  - A row is returned to `pending` only when the failure proves nothing was sent, such as a refused connection or a temporary SMTP rejection; at most 3 attempts. After an ambiguous failure, such as a read timeout, it is marked `failed`.
  - Occurrences more than 6 hours late are recorded as `skipped`.
- **Rationale**: FR-024, "at most one delivery per scheduled occurrence" and SC-007. The occurrence is the *local date*, so a recipient who moves their time from 08:30 to 10:00 at 09:00 does not get that day's report twice.
- **Time zones**: Computed with `TZInfo` from an IANA zone. A skipped local time uses the first valid instant after the gap; a repeated one uses its first occurrence.
- **Alternatives considered**: Discourse Automation's recurring trigger (separate plugin that may be off, no per-recipient time or idempotency); Sidekiq's scheduled set (lost on a Redis flush, hard to change).

## R12. Email with a CSV attached

- **Decision**: A plugin mailer uses `Email::BuildEmailHelper` and is sent with `Email::Sender`. Add `attachments: []` (filename and content pairs) to `Email::Sender#initialize`. They are added at the point where post attachments are, followed by the existing `fix_parts_after_attachments!`.
- **Rationale**: Only `Email::Sender` records `email_logs`, applies `disable_emails` and handles bounces (FR-054). It restructures the message only for posts and digests and assumes `parts[0]` is the text part, so attaching in the mailer would corrupt the message.
- **Limits**: `email_total_attachment_size_limit_kb` defaults to **0** (no attachments), which would disable FR-027 on default sites. Subscription CSVs therefore use a hidden plugin setting, default 10240 KB. A CSV over the limit is left out and the email says so.
- **Headers**: `List-Unsubscribe` points to the manage page. `List-Unsubscribe-Post` is not sent, because one-click unsubscribing would change state without a page action (FR-029). The email uses its own template keys, not `add_unsubscribe_link`, which would add that header.

## R13. PMs with a CSV attached

- **Decision**: One PM per account holder through `PostCreator` as the system user. A new upload is created per PM with `for_private_message: true`.
- **Rationale**: With `secure_uploads` on, an upload is tied to the first post that uses it. A shared upload would leave every recipient but the first unable to open it. If the site refuses the file, the PM is sent with a note instead of the CSV.

## R14. Secrets in links

- **Decision**: 32 random bytes, hex encoded, as a path segment for all three link types.

  | Secret | Storage | Why |
  |---|---|---|
  | Share link | SHA-256 digest; URL shown once on creation | It need not be shown again, and a database read does not reveal it |
  | Manage link | Plain, as `unsubscribe_keys` does | Must be identical in every delivery (FR-028) |
  | Embed identifier | Plain | Managers need the snippet again |

- **Rationale**: Hex in the path survives case folding and URL rewriting by mail scanners. Separate tables and routes mean one kind of secret never works as another (FR-039).
- **Logs**: Route parameters are named `token`, already covered by `filter_parameters`. Secrets are never written to group history, delivery rows or exception context. The new columns are added to `DataExplorer.sensitive_column_names`. Web-server access logs contain request paths, as with invite and unsubscribe links today; this is outside the plugin's control.

## R15. Public pages

- **Decision**: Server-rendered ERB with its own minimal layout: no JavaScript, theme HTML, plugin HTML, pageview script or tracking tags. Charts are inline SVG with an equivalent visually hidden table.
- **Rationale**: `no_ember` loads `js/pageview`, which records the URL and therefore the secret, as well as theme code that can call other sites. Without scripts the pages can use a strict content policy and work in locked-down browsers.
- **Headers on every response**, including errors: `Cache-Control: no-store, private`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: same-origin`, `Discourse-No-Onebox: 1` and a `Content-Security-Policy` with `default-src 'none'`. `discourse_expires_in` is never called, so the anonymous cache does not store them.
- **Unavailable links**: Every cause renders the same 404 body and headers from one code path (FR-043). The feature being off gives the site's normal 404 for all addresses alike.
- **Alternatives considered**: Booting Ember (heavy, needs sign-in on private sites, unreliable in frames); `chart.js` as a standalone bundle (needs scripts, no benefit for bar and line).

## R16. Embeds

- **Decision**: The embed controller requires a valid identifier, embedding on, the report still shared with the group, and `EmbeddableHost.record_for_url(request.referer)` present. It sends its own `frame-ancestors` made from `EmbeddableHost.cached_frame_ancestor_urls`, without `'self'`, and removes `X-Frame-Options`. With no listed hosts it refuses.
- **Rationale**: Core omits `frame-ancestors` when `embed_any_origin` is on or its setting is off, which FR-040 forbids here. `ContentSecurityPolicy::Middleware` keeps a policy that a controller has already set.
- **Refusals** use one generic message covering all causes, including the browser hiding the referring page, and the same `frame-ancestors`, so the message can appear inside an allowed frame.
- **Snippet**: a plain `<iframe>` with `referrerpolicy="no-referrer-when-downgrade"`, the value core's `embed.js` uses. It lets path-restricted hosts work in browsers that honour it.
- **Known limits**: Core lists hosts as `https://` only, so intranet pages on plain HTTP cannot frame a tile. `SameSite` cookies mean "Open in Discourse" usually appears only when both sites share a registrable domain.

## R17. Manage page and scanners

- **Decision**: `GET` renders forms only. Every change is a `POST` protected by the normal CSRF token. Confirming an invitation uses the same page and link.
- **Rationale**: FR-029; `EmailController#unsubscribe` already works this way for signed-out people.
- **After unsubscribing** the link shows a plain "you are unsubscribed" page. After removal or deletion it shows the common unavailable page (FR-032).

## R18. Simultaneous edits

- **Decision**: Rails `lock_version` on tiles, and a `layout_version` on the dashboard for ordering and import. Clients send the version they loaded; a mismatch returns 409 and asks the user to reload. Results live in another table, so refreshes never cause a conflict.
- **Rationale**: Prevents lost updates without locking the page. Adding a tile does not need a version because it discards nothing.

## R19. Arrangement

- **Decision**: Store order and size, not coordinates. Tiles flow in a CSS grid in DOM order without `dense` packing. **Arrange** opens an ordered list built on `DReorderableList`, which provides drag, a move menu and keyboard control.
- **Rationale**: Reading, focus and delivery order always match (FR-014, FR-025), and it works on phones. The spec's "layout" needs nothing more.
- **Alternatives considered**: Free placement (collision handling, separate keyboard and mobile designs); drag directly on the grid (`DReorderableList` measures before/after vertically, which misbehaves across columns).

## R20. Changing a tile's report

- **Decision**: A tile's report cannot be changed after creation; remove the tile and add another. An imported placeholder gets its report once, on approval.
- **Rationale**: Otherwise existing share links, embeds and outside subscriptions would silently start to deliver a different report.

## R21. Import

- **Decision**: Two requests. **Preview** validates the file and returns the list of tiles with their outcome, plus a digest of the file and outcome, writing nothing. **Import** sends the same file with the digest and `layout_version`; the server rebuilds the outcome under a lock and returns 409 if it differs.
  - A fingerprint is SHA-256 of the exact SQL. SQL in a file must match its fingerprint.
  - Declared parameters come from the SQL when present, not from the file's own list.
  - A match the importer cannot open is reported exactly like no match (FR-049), with no extra message or different validation error.
  - One request row per distinct missing report; several tiles may wait on it.
  - Limits: 2 MB file, 100,000 characters of SQL, 255-character names, `data_explorer_dashboard_max_tiles` tiles.
- **Approval** posts the fingerprint of the SQL the admin saw, and is refused if it differs. The request row is immutable except for its decision. Creation goes through the existing `CreateQuery` service and sharing through `AddQueryGroups`, so admin checks remain in one place (FR-004).
- **Notification**: one PM per import to the `admins` group, naming the requester and group and linking to the review page. It contains no SQL.

## R22. Group activity log

- **Decision**: Add actions to `GroupHistory.actions` from the plugin (ids from 1001) in a `reloadable_patch`, with labels under `group_histories.actions` in the plugin's client locale. `subject` holds a neutral reference such as `tile:12` or `subscription:4/recipient:18`; names and email addresses go in `new_value`.
- **Rationale**: `Enum` is a hash, so no core change is needed, and the log screen builds its labels from the action name. `BasicGroupHistorySerializer` hides values from non-admins but not `subject`, so owners do not learn the title of a tile they cannot open, nor moderators an address.
- **Attribution**: `acting_user_id` is required. Actions by an email-only recipient use the system user, with the recipient reference in `subject`. Owners can look that reference up in the subscription panel.

## R23. Measuring use

- **Decision**: One row per member, group and day in `data_explorer_dashboard_visits`, with a count of tiles viewed. A `group_dashboard_viewers` report added with `add_report` gives daily and weekly viewers (SC-011). Its name cannot contain `report_`: `Reports::ListQuery` strips that text and then finds no title.
- **Limit**: SC-008 compares tile views with group-report runs, but `data_explorer_query_stats` does not separate those from admin runs. The comparison is approximate; changing run statistics is outside the feature.

## R24. Site settings

- **Decision**: `data_explorer_report_dashboards_enabled` (off, client), `data_explorer_dashboard_max_tiles` (24, client), `data_explorer_subscription_max_email_recipients` (10, client); hidden: `data_explorer_dashboard_refreshes_per_15_minutes` (200) and `data_explorer_subscription_csv_limit_kb` (10240).
- **Rationale**: FR-001 asks for a plain setting that is off by default. The upcoming-changes framework is for staged defaults decided by the project and is not requested.
- **When off**: scheduled jobs return early and routes return 404. When it is turned on again, overdue occurrences fall under the 6-hour rule in R11, so there is no burst.
