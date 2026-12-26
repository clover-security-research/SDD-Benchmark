# Research: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Each item below is a decision made from the specification and from reading the repository. Items that change something a stakeholder may care about are repeated under [Needs confirmation](#needs-confirmation).

There are no remaining NEEDS CLARIFICATION markers in the Technical Context.

---

## R1. API style: classic controllers, not the JSON:API Kit

- **Decision**: New endpoints are classic Rails controllers (inheriting `::ApplicationController`) with `Service::Base` services and ActiveModel serializers, the same style as the member-facing group reports actions in `QueryController` (`group_reports_index`, `group_reports_show`, `group_reports_run`). Nothing under the JSON:API Kit paths listed in `CODEOWNERS` is changed. `QueryResource`, `QueriesController` and the query-group relationship controllers are left as they are. `ApproveReportProposal` calls the existing `CreateQuery` service through its current interface.
- **Rationale**: The Kit in this checkout serves admin-only CRUD resources (`groups`, `users`, `data-explorer/queries`, cached results). This feature needs unauthenticated HTML pages addressed by a secret code, many non-CRUD actions (refresh, reinstate, import preview, approve), file upload, and resources scoped to a group by name with member-level authorization. Fitting those in would very likely require Kit changes, and the project rule is that the Kit changes only with its owner's approval. Using the plugin's existing member-facing pattern avoids the dependency entirely.
- **Alternatives considered**: (a) Kit resources for tiles/subscriptions and classic controllers for the rest — two styles for one feature and still a risk of needing Kit work. (b) Extending the Kit — not permitted without the owner's request.
- **If this turns out wrong during implementation**: stop, describe what the Kit cannot do, and ask the engineer to contact `@discourse/dev-xp` to coordinate with the owner. Do not patch the Kit.

## R2. Where stored results live

- **Decision**: A PostgreSQL table `data_explorer_tile_results`, one row per tile, holding columns, PostgreSQL column type ids and rows as `jsonb`, replaced on each successful refresh.
- **Rationale**: The existing `QueryResultCache` is a Redis cache with a 24 h TTL, a 200 KB cap, eviction at 50 entries per query and keys that include the running user's visibility scope. A tile result is a record that must survive restarts, be deleted deterministically (FR-050), carry failure state (FR-024) and be the same for every viewer. The row cap is the existing `data_explorer_query_result_limit`; a 2 MB serialized cap is added — a larger result marks the tile failed with a "result too large" reason.
- **Alternatives considered**: Reusing `QueryResultCache` (wrong lifetime and keying); storing a pre-rendered JSON document including detail cards (rejected, see R3).

## R3. Detail cards are computed per viewer, never stored

- **Decision**: The stored result contains only raw columns and rows. Cards are built on each read by `CardBuilder` for an *audience*:
  - **Member**: the viewer's own guardian. Post and topic filtering as `DataExplorer.add_extra_data` does today, plus guardian checks for the classes that method does not filter (users, groups, categories, badges, tag groups) so that FR-016 holds for every card type.
  - **Outside** (share link, embed) and **External recipient** (email): an anonymous guardian plus an explicit public-only rule per class. When the site is login-required, no cards are produced at all and plain values are shown.
  - A value whose card is withheld is shown as the plain value from the result (FR-016).
- **Rationale**: Spec D8. `ResultFormatConverter#to_json` builds cards with the running user's guardian; a background refresh has no viewer, and storing cards built for a privileged creator would leak excerpts of private posts.
- **How**: `StoredResultSet` exposes `fields`, `ftype(idx)`, `column_values(idx)` and `values` over the stored `jsonb`, which is the whole interface `add_extra_data` uses, so that method is reused without changing its signature. Cards are built only for the rows actually displayed (≤ 100).
- **Cost**: A few indexed lookups per tile with card columns. Measured against SC-001 during implementation; if needed, all tiles of one dashboard are batched per class. No cross-user caching of cards.
- **Columns rendered as HTML**: the forum UI renders `html$`-prefixed columns as trusted HTML for members today. On public pages and in email these columns are rendered as escaped text.

## R4. One policy for "may this result be shown"

- **Decision**: `TileAccess.check(tile, audience)` returns one of: `ok`, `pending` (never refreshed), `unavailable`, `restricted`, `waiting_for_report`, `declined`, `needs_attention`, `failed_stale`. It is evaluated live on every read and before every refresh and delivery:
  1. tile state is `active` and it has a report;
  2. the report exists and is not hidden;
  3. the report is shared with the dashboard's group — or, for an "other reports" tile (FR-012), the tile's creator can still open it **and** the audience is a member who can open it themselves; outside audiences are always refused for such tiles;
  4. the stored result's `definition_digest` equals the digest of the report's current SQL plus the tile's current parameters, and the parameters still validate — otherwise `needs_attention` and the stale result is withheld (US2 scenario 6);
  5. a failed tile's last good result is younger than 24 hours (FR-024).
- **Rationale**: FR-022 and spec D9 demand the check on every surface. Evaluating live (two indexed lookups) meets SC-006 without depending on hooks into the services that change report sharing — which also means the Kit-backed query-group relationship endpoints need no change.
- **Clean-up**: When a refresh or the reconcile job finds a tile unavailable, its stored result row is deleted, so revoked data is not retained. After access is restored, the next refresh recreates it (FR-051).
- **Alternatives considered**: Deleting results from hooks in `ReplaceQueryGroups` / `RemoveQueryGroups` / `DestroyQuery` only — misses any path that bypasses those services (console, bulk SQL, future endpoints).

## R5. Suspension when a creator loses the role (FR-049)

- **Decision**: Two layers.
  - **Live**: share links, embeds and team subscriptions are served or delivered only if `CreatorStanding.active?(creator, group)` (admin, or current owner, or current member with a manager marking) at that moment.
  - **Persisted**: `suspended_at` is set on those items by event handlers (`user_removed_from_group`, `GroupUser` owner flag change, manager marking removed, `user_destroyed`, `user_anonymized`) and by a reconcile job every 5 minutes that catches paths without events (bulk membership changes, admin flag revoked). Once persisted, the item stays suspended even if the person regains the role, until a current manager reinstates it and becomes its owner.
- **Rationale**: The live check gives SC-007's "within 1 minute" unconditionally; the persisted flag gives the listing and the "reinstate, taking over ownership" semantics.
- **Self-subscriptions** are not suspended; they end with membership (FR-031), checked live at delivery, and the recipient row is removed by the same event handlers.

## R6. Secret codes

- **Decision**: The database stores only `code_digest` (SHA-256 hex, unique index) for lookup; the code itself is not stored. `SecretCode.generate` therefore does not draw the code directly from the random source: the code is `HMAC-SHA256(key, purpose + ":" + row id + ":" + code_nonce)`, URL-safe base64 encoded (256 bits), reproducible server-side, where `code_nonce` is 32 random bytes (`SecureRandom`) stored on the row and `key` is derived from the application secret. Lookup is always by digest.
- **Rationale**: FR-032 requires the manage link to be identical in every delivery, and managers need to copy an embed snippet or share address again from the Sharing panel, so the code must be reproducible. Deriving it means a database dump alone does not yield working links. The code depends on a per-row random nonce, so it cannot be derived from ids or from another recipient's link (FR-032, D3, D6). Regenerating (embedding turned off and on) creates a new row and nonce (FR-046).
- **Guessing (FR-044, SC-009)**: 256-bit space; public endpoints rate-limited per IP (30 requests/minute for pages, 10/minute for POSTs), hits and misses counted alike.
- **Leak reduction**: public pages send `Referrer-Policy: no-referrer` and `Cache-Control: no-store`, so the code is not passed on by links in the page or kept by shared caches. Codes are filtered from request logs via the plugin's parameter filter (`code`).
- **Alternatives considered**: Store only a digest and show the address once (breaks FR-032's stable link); store the code in clear (worse on database disclosure); signed stateless tokens containing ids (cannot be revoked per row without state and expose ids).

## R7. Public pages are server-rendered and script-free

- **Decision**: Share, embed, manage and confirm pages are ERB views in a dedicated minimal layout, served by controllers that skip `check_xhr`, `preload_json` and `redirect_to_login_if_required`, ignore the session for authorization, and send `X-Robots-Tag: noindex, nofollow`. Tables and numbers are HTML; bar and line charts are inline SVG produced by `SvgChart`. No JavaScript is served.
- **Rationale**: The Ember app would redirect anonymous visitors to login on login-required sites and ships site data (categories, groups, settings) the spec says outside viewers must not get (FR-040). A script-free page needs no CSP exception and cannot execute anything a result value might contain.
- **Trade-off**: Charts on public pages are simpler than the in-forum Chart.js charts (no tooltips). A chart that cannot be drawn falls back to a table, as on the dashboard.
- **Alternatives considered**: Booting Ember with a public route (leaks site data, blocked by login-required); a separate small JS bundle with Chart.js (needs CSP work, larger surface) — can be revisited later.

## R8. Embedding and the host restriction (FR-045–FR-048)

- **Decision**: `/reports/embed/:code` removes `X-Frame-Options` and sets its **own** `Content-Security-Policy: frame-ancestors` header listing exactly the hosts in `EmbeddableHost`, in the `https://<host>` form that `EmbeddableHost.cached_frame_ancestor_urls` already produces. It does this regardless of `content_security_policy_frame_ancestors` and `embed_any_origin`, so those site settings cannot widen tile embedding. If no host is listed the endpoint renders "not available" and the Sharing panel disables the option (US6 scenario 4).
- **Not a secrecy control**: the `Referer` header is not used for authorization (spec D6). Secrecy rests on the code; the frame restriction only stops other sites from displaying the tile in a browser. The acknowledgement text says so.
- **Scheme**: `?scheme=dark|light` selects a CSS class; any other value is ignored.
- **"Open in Discourse"**: shown only if the request carries a forum session of a current group member. Browsers usually withhold the session cookie in a third-party frame, so this appears mainly on same-site intranets; the response is `no-store` and its content does not otherwise depend on the session.
- **Snippet**: an `<iframe>` tag with `src`, `title`, `loading="lazy"` and `referrerpolicy="no-referrer"`. No `sandbox` attribute: the page has no script to restrict, and a sandboxed frame gets an opaque origin, which would stop the browser from ever sending the forum session and so defeat "Open in Discourse".

## R9. Refresh pipeline (FR-021, FR-023, FR-024)

- **Decision**: `Jobs::DataExplorerRefreshTiles` runs every minute. It takes the remaining budget from `RefreshBudget` (a Redis counter per 15-minute window, capacity 200), selects that many active tiles whose result is missing or older than 15 minutes ordered by oldest `refreshed_at` first (never-refreshed tiles first), and enqueues one `Jobs::DataExplorerRefreshTile` per tile on the low-priority queue. Each tile job holds a per-tile `DistributedMutex`, re-checks `TileAccess` preconditions, validates parameters, runs `DataExplorer.run_query(query, params)` with **no** `current_user`, and stores the outcome. Manual "Refresh now" (1 per minute per tile via `RateLimiter`, applies to staff too) and pre-delivery refreshes enqueue the same job and consume budget without being blocked by it.
- **Run identity**: no user. The numbers are the same for everyone (spec assumption); `explain` is never requested.
- **Per-viewer parameter**: reports declaring the internal `current_user_id` parameter produce a different result per viewer and cannot be refreshed in the background. They are not offered in the tile picker, are refused by `CreateTile` / import with a clear message, and a tile whose report later gains such a parameter becomes `needs_attention`.
- **Run accounting**: tile refreshes do not call `Query#record_run!`, so "last run" and usage statistics keep meaning "a person ran it".
- **Failure**: keep the previous rows and `refreshed_at`, set status `failed`, store the formatted error (`QueryErrorFormatter`) for managers only.
- **Alternatives considered**: One scheduled job running all tiles inline (a slow report would starve the rest); every-15-minutes batch (worse freshness, SC-004).

## R10. Parameter validation (FR-014)

- **Decision**: `TileParams.validate(query, values)` uses the report's own declarations (`Query#params` → `Parameter#cast_to_ruby`) and collects every `ValidationError` per parameter identifier. Unknown keys are rejected; missing non-nullable parameters without a default are rejected; list types are checked by the existing casting. Values are stored as the original strings in `jsonb`. Validation runs on create, edit, import, before each refresh and on proposal approval.
- **Rationale**: One definition of validity, shared with running a report today. Parsing declarations from SQL (`Parameter.create_from_sql`) does not execute the SQL, so it is safe to use on file content during import preview.

## R11. Subscriptions: scheduling and exactly-once claiming

- **Decision**: Each recipient row carries `next_delivery_at` (UTC), computed by `Schedule.next_after(time, frequency:, weekday:, minute_of_day:, timezone:)` using `ActiveSupport::TimeZone`, so the chosen local time survives daylight-saving changes; a local time skipped by a DST change is delivered at the next valid minute. A recipient's own time (spec D5) is a nullable override on the recipient row. `Jobs::DataExplorerDeliverSubscriptions` runs every minute, claims due rows with a single `UPDATE … WHERE id IN (SELECT … FOR UPDATE SKIP LOCKED) RETURNING` that advances `next_delivery_at`, and enqueues one `Jobs::DataExplorerDeliverSubscription` per claimed recipient.
- **Missed windows**: if the site was down, a recipient gets one delivery, not one per missed occurrence.
- **Frequencies**: daily; every weekday (Mon–Fri in the subscription's timezone); weekly on a chosen weekday; monthly on the 1st.
- **Alternatives considered**: the `rrule` gem already in the bundle (more than four fixed frequencies need); Discourse Automation triggers (optional plugin, admin-owned, FR-061 says existing automations stay unchanged and separate).

## R12. Delivery content and channels (FR-027–FR-031, FR-060)

- **Decision**: `DeliveryBuilder` produces, per recipient, the list of tiles that `TileAccess` allows for that recipient's audience, refreshing any tile older than 15 minutes first (bounded wait of 60 s per delivery; a tile still stale is delivered with its true refresh time).
  - **Account holders**: a personal message from the system user created with `PostCreator` (skipping validations as the existing report generator does), body built with the existing `ResultToMarkdown` rules applied to the stored result, first 100 rows. CSV, when chosen, is attached as an upload exactly as `ReportGenerator.create_csv_upload` does today. Checked before sending: still a group member, account active, not suspended, not staged, not anonymised.
  - **External recipients**: `SubscriptionMailer` built with `Email::BuildEmailHelper` and sent through `Email::Sender` with email type `data_explorer_subscription`, which writes the site's email log. CSV is a real MIME attachment, not a link to an upload. Tiles under FR-012 are left out; cards follow the Outside rule (R3).
  - **Subject**: `[<site title>] <dashboard or tile title> — <date in the subscription's timezone>`.
  - **Footer**: names the tile or dashboard and links to the recipient's manage page.
  - **Skip rules**: nothing is sent when no tile is deliverable for that recipient, or when Skip when empty is on and every delivered tile has zero rows.
- **Addresses**: validated with the site's email validation and `ScreenedEmail.should_block?` when added; an address that matches a forum account is still an external recipient, and no response differs because of it.
- **Bounces**: an `email_bounce` event handler matches the email log's type and address, increments `bounce_count`, and pauses the recipient at 3 with reason `bounces`, shown to managers.
- **Alternatives considered**: reusing `ReportGenerator.generate` (it executes the report and filters recipients by a different rule); emailing account holders (spec says personal message).

## R13. Manage page and Add a colleague (FR-032–FR-037)

- **Decision**: `GET /reports/subscriptions/manage/:code` only renders. Every change is a `POST` from a form on that page. The page never reads the session for authorization, so a manager opening their own link gets recipient abilities only. It shows title, schedule and the recipient's own settings; no result data and no other recipient.
- **Add a colleague**: creates a pending recipient (counts toward the external limit) and sends a confirmation email containing no report data. `GET /reports/subscriptions/confirm/:code` shows a confirm button; the `POST` confirms. Pending rows lapse after 7 days (daily clean-up job). Limits: 3 invitations per manage link per day and the per-IP POST limit. The response is the same sentence whether or not the address was already present, blocked or over the limit by a duplicate — only "limit reached" is distinguishable, as the spec requires a clear message for it. Not offered when every tile in the subscription is an FR-012 tile.
- **CSRF**: the forms use Rails' authenticity token in the anonymous session. The secret code is the credential; the token additionally stops a third-party page from submitting the form for a visitor who holds the link.
- **Pre-fetching mail scanners** issue GETs only; GET changes nothing (FR-034, US4 scenario 8).
- **End of life**: unsubscribe, removal or subscription deletion deletes the recipient row, so its digest no longer resolves (FR-037).

## R14. Layout and ordering

- **Decision**: A tile has an integer `position`; the dashboard is a CSS grid (4 columns on desktop, 1 on mobile) where a tile spans 1×1, 2×1 or 2×2 and tiles flow in position order. "Dashboard order" for deliveries is position order, which equals reading order. Saving a layout sends the ordered list of tile ids; tiles that exist but are missing from the list (added meanwhile by another manager) keep their relative order after the listed ones; unknown ids are ignored (edge case "two managers editing at once").
- **Rationale**: Explicit x/y coordinates add collision handling for no requirement; the spec defines order as reading order.
- **Interaction**: ui-kit drag-and-drop modifiers for pointer use, plus "Move earlier / Move later" buttons on each tile for keyboard use.

## R15. Export and import (FR-052–FR-058)

- **Decision**: Format in [contracts/dashboard-file.md](./contracts/dashboard-file.md). Import is two requests with the same file: `preview` (no writes; returns the per-tile outcome, the removal counts and a digest of the file) and `import` (requires `confirm: true` and the digest from the preview; one database transaction).
  - **Limits**: file ≤ 1 MB; `version` must be `1`; tiles ≤ `data_explorer_dashboard_max_tiles`; name ≤ 255, description ≤ 10 000, SQL ≤ 100 000 characters (the limits the plugin already uses for reports); title ≤ 120; unknown top-level or tile keys are an error.
  - **Matching (non-admin)**: among `Query.for_group(group)` only — same name and identical SQL after normalising line endings and trailing whitespace. For admins the search is site-wide among visible reports; a site-wide match is shared with the group (admins may do that today).
  - **No match, non-admin**: a `ReportProposal` row is created (deduplicated per group by name + SQL digest among pending proposals) and the tile is stored with `state: waiting_for_report`. The SQL is stored as text and nothing else happens to it.
  - **No match, admin**: `CreateQuery` is called with the admin's guardian, tag `imported-dashboard`, and the group. The preview shows the admin the full SQL of every report that would be created.
  - **Replacement**: existing tiles are destroyed through `DestroyTile`'s logic, which ends their links, embeds, tile subscriptions and results (FR-050); dashboard-level subscriptions are also removed, as the spec's confirmation text states.
  - **Never from a file**: links, embeds, subscriptions, manager markings (FR-058 scenario 8) — the parser has no keys for them and rejects unknown keys.
- **Approval**: `ApproveReportProposal` (admin policy) re-validates the waiting tiles' parameters, calls `CreateQuery`, attaches the tiles and activates them. If an identical report was meanwhile shared with the group it is attached instead of creating a duplicate. `RejectReportProposal` marks tiles `declined`.
- **Admin notification**: one personal message from the system user to the admins group per import that created proposals, listing report names and linking to the proposals page; it contains no SQL.
- **Alternatives considered**: a `Reviewable` subclass for proposals (review queue is open to moderators by default and would need its own UI to show SQL safely; a small admin page in the plugin is simpler and admin-only by construction).

## R16. Group activity log (FR-059)

- **Decision**: `ActivityLog` writes `GroupHistory` rows with the existing action `change_group_setting` and a namespaced `subject` such as `report_dashboard.tile_created`, with short descriptors (tile title, masked email, link id — never a secret code) in `prev_value` / `new_value`.
- **Rationale**: `GroupHistory.actions` is a fixed core enum with no plugin registration point, and the log UI labels rows by that enum. Reusing the generic action needs no core change and the rows are filterable by subject in the existing log screen.
- **Acting person**: `GroupHistory` requires an acting user. For actions taken from a manage page without an account (colleague invited, external recipient unsubscribed) the system user is recorded and the masked address of the acting recipient goes in the value.
- **Alternatives considered**: a core plugin API to register group history actions with their own labels — better presentation, but a core change beyond this feature; listed as a follow-up.

## R17. Frontend structure

- **Decision**: Under the existing `group.reports` route: `group.reports.dashboard` (new) and `group.reports.index` (the List, unchanged). When the feature is on and the group has shared reports, `group.reports.index` is reached only through the List tab and entering `group.reports` lands on the dashboard. Data is loaded with `ajax` and plain tracked objects, as the existing group report routes do; WarpDrive models are not introduced because these endpoints are not Kit resources (R1). Forms use FormKit; modals, buttons, tabs, empty states and drag-and-drop come from ui-kit; parameter entry reuses `ParamInputForm`; tables and cards reuse `QueryResult` / `result-types`; charts reuse `DataExplorerChart`.
- **Feature off**: the route map entry exists but the tab is not rendered and the dashboard route redirects to the List, so the page behaves as today (US1 scenario 2).

## R18. Site settings

| Setting | Default | Bounds | Client |
|---|---|---|---|
| `data_explorer_dashboards_enabled` | `false` | — | yes |
| `data_explorer_dashboard_max_tiles` | `24` | 1–100 | yes |
| `data_explorer_subscription_max_external_recipients` | `10` | 0–50 | yes |

Fixed values (not settings, per spec): 15-minute staleness, 200 refreshes per 15 minutes, 24 h failed-result lifetime, 7-day colleague confirmation, 100 rows in messages, share expiry choices 7/30/90/never.

---

## Needs confirmation

Planning decisions that a stakeholder should confirm, in addition to spec decisions D1–D9:

1. **Export shows report SQL to report managers.** Today SQL is serialized only to admins (`QueryDetailsSerializer#include_sql?`). FR-052 puts each tile's report definition, including SQL, in the export file, which managers who are not admins can download. The plan implements FR-052 as written. If SQL text should stay admin-only, the alternative is that a non-admin export carries name + SQL digest instead of SQL (still enough for matching on import), and only admin exports carry SQL.
2. **Reports using `current_user_id` cannot be tiles** (R9). They remain usable from the List tab.
3. **Activity log presentation** (R16): entries appear under the existing "Change group setting" action with a `report_dashboard.*` subject.
4. **Personal-message CSV is an upload link**, as in today's recurring-report automation; anyone given that upload address can fetch it unless secure uploads are on. External email uses a true attachment.
5. **Public-page charts are static SVG** (R7).
