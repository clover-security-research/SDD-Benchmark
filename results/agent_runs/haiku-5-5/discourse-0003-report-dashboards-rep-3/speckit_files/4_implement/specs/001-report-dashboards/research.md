# Research: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file resolves every open technical question for the plan. Each entry gives the decision, the rationale and the alternatives considered. Spec conflicts that required a call are listed last under *Spec conflicts*, with the decision taken and what a reviewer should confirm.

## Constitution status

`.specify/memory/constitution.md` is the unfilled template, so it has no ratified principles. The Constitution Check in `plan.md` uses `CLAUDE.md` instead. Recommend that someone fill in the constitution before the next feature, so `/speckit-plan` gates come from a real document.

## Codebase findings that shape the design

These facts were checked in the repository and are the basis for the decisions below.

| Finding | Where | Consequence |
|---|---|---|
| Group access to reports is `Guardian#user_can_access_query?`: admin, or member of any group in `query.groups`. | `plugins/discourse-data-explorer/plugin.rb` | Reused for the creator-access rule. Admins always pass, so the tile rule adds an explicit "shared with at least one group" check (see R1 and C9). |
| The existing result cache is `QueryResultCache`: Redis, keyed per user, 24 h TTL, 200 KB cap, 50 entries per query. | `lib/discourse_data_explorer/query_result_cache.rb` | Cannot be the shared tile-result store. A new table is used (R1). |
| Query runs are read-only with a 10-second limit, through `DataExplorer.run_query` via `QueryRunner.run(query, raw_params, current_user:)`. | `lib/discourse_data_explorer/query_runner.rb` | Tile refresh calls `QueryRunner.run` with `current_user: creator`, so related-object cards use the creator's access. |
| `QueryRunRateLimiter` is a global run limiter, not per tile. | `lib/discourse_data_explorer/query_run_rate_limiter.rb` | Manual refresh uses core `RateLimiter` keyed by tile ID (R7). |
| `Group#remove` triggers `DiscourseEvent :user_removed_from_group`. Other plugins already subscribe to it. | `app/models/group.rb:961`, `plugins/discourse-assign/plugin.rb:965` | Recipient cleanup (FR-027) uses this event. Other removal paths are checked during implementation (see R8). |
| The site-wide CSP sets `frame_ancestors` from `EmbeddableHost` whenever `content_security_policy_frame_ancestors` is on and `embed_any_origin` is off. | `lib/content_security_policy/default.rb:19,56` | Embedding-host enforcement (FR-035) is already done by the browser for every page. No core CSP change is needed (R6). |
| `EmbeddableHost.record_for_url(referer)` resolves a referer to a configured host. | `app/controllers/embed_controller.rb:192` | Used to check that an embed request comes from a listed host (R6). |
| `GroupHistory.actions` is a closed `Enum` with five values. | `app/models/group_history.rb:12` | Nine values are added, append only (R9). |
| `GroupActionLogger` writes `GroupHistory` with an acting user. | `app/services/group_action_logger.rb` | Reused for FR-044 logging. |
| `EmailLog` has a `bounced` flag. | `app/models/email_log.rb:27` | Used to mark undeliverable email-only recipients (R5). |
| The recurring Data Explorer PM is an automation script in `plugin.rb` that calls `utils.send_pm` from the automation plugin. | `plugins/discourse-data-explorer/plugin.rb:228` | Not reused as a dependency. Deliveries are sent directly with `PostCreator` as the system user (R5). |
| `warm_dashboard_reports.rb` is an existing scheduled job for admin dashboard reports. | `app/jobs/scheduled/warm_dashboard_reports.rb` | Unrelated to tiles. Kept separate. |
| The plugin already uses `JsonApiKit::BaseController` with `resource :cached_results`. The Kit is owned by `@Flink` (CODEOWNERS). | `plugins/discourse-data-explorer/app/controllers/discourse_data_explorer/cached_results_controller.rb`, `CODEOWNERS:51-62` | Kit use is allowed. Kit changes are not (R2). |
| The group Reports page is an Ember route set (`group.reports` with `index` and `show`). | `plugins/discourse-data-explorer/assets/javascripts/discourse/group-reports-route-map.js` | Dashboard and List tabs are added as child routes (R8). |
| `CODEOWNERS` has no entry for `app/models/group_history.rb` or for the DE plugin. | `CODEOWNERS` | The core `GroupHistory` change has no listed owner gate. The PR should still tag the activity-log owner if one exists. |

## R1. Where tile results are stored

- **Decision**: A new table `data_explorer_dashboard_tile_results`, one row per tile, holding a `jsonb` payload (columns, rows capped for display, related-object cards, row count, truncation flag), `refreshed_at`, `failed_at` and a short `failure_reason`. The payload is capped at 500 KB. Larger results are recorded as a failed refresh with a clear reason.
- **Rationale**: Every surface needs the same stored result, with a durable timestamp, a suspension state and an audit trail. The table can be read with one indexed join for SC-001 (12 tiles, under 400 ms). Rows can be deleted with the tile.
- **Alternatives considered**:
  - *Reuse `QueryResultCache` (Redis)*: rejected. It is keyed per user, expires after 24 h, caps at 200 KB and loses data on Redis eviction. Shared results and suspension cannot be expressed in it.
  - *Store the payload on the tile row*: rejected. It would bloat the hot tile list read. A separate table keeps the dashboard read narrow.

## R2. API shape: JSON:API Kit or plain controllers

- **Decision**: Use the JSON:API Kit for the resource-shaped endpoints where its existing API fits (dashboards, tiles, subscriptions, recipients, share links), matching the plugin's other `JsonApiKit::BaseController` controllers. Use plain plugin controllers for four cases that are not resources: the public HTML pages, the CSV download, the file export and import, and the token-based manage actions (which must not require a session). No Kit file is changed.
- **Rationale**: CLAUDE.md requires Kit-owner approval for any Kit change, and `@Flink` owns `lib/json_api_kit/`. The plugin already uses the Kit, so this stays consistent with existing code.
- **Open item (task T0)**: Before implementing a resource, spike it against the Kit's existing API. If the Kit cannot express an endpoint (for example, a relationship action that needs a non-resource request body), do not change the Kit. Use a plain controller for that endpoint and tell the engineer to contact `@discourse/dev-xp` to coordinate with the Kit owner. This is the same escalation path CLAUDE.md prescribes.
- **Alternatives considered**: Plain controllers for everything (rejected: diverges from the plugin's newer endpoints). Kit change for missing features (rejected: requires owner approval that the plan does not have).
- **Spike outcome (T029, read-only)**: `JsonApiKit::BaseController` provides `index` and `show` for a declared `resource`. `RelationshipsController` provides relationship `show`, and relationship declarations carry write methods (to-one `PATCH`, to-many `PATCH`/`POST`/`DELETE`). The Kit has no generic create, update or destroy. The plugin's `QueriesController` and `QueryGroupRelationshipsController` already add those by hand, calling services with `service_params`. Resource-shaped dashboard, tile, subscription, recipient and share-link endpoints therefore fit the Kit as the plugin already uses it, with hand-written write actions. No Kit file was changed and no escalation to `@discourse/dev-xp` is needed for these. Plain controllers remain for the public share, embed and manage pages, the CSV download, the file export and import, and token-only manage actions, because they are not resources. Verified by reading only; the Kit was not run against a dashboard resource.

## R3. Background refresh and delivery scheduling

- **Decision**: Three scheduled jobs run every 5 minutes or hourly:
  - `RefreshDashboardTiles` (every 5 min) selects active tiles that are never refreshed or whose `refreshed_at` is older than 15 minutes, oldest first. It enqueues one `RefreshDashboardTile` regular job per tile, up to 67 per run (200 × 5/15, rounded down), after consuming budget (R7).
  - `DeliverDashboardSubscriptions` (every 5 min) selects recipients whose `next_delivery_at` is due and enqueues one `DeliverSubscriptionRecipient` regular job per recipient.
  - `SweepDashboardAccess` (hourly) checks every tile's creator access, sets `suspended_at` where access is lost and clears it where it is restored.
- **Rationale**: Per-tile and per-recipient regular jobs run in parallel across Sidekiq workers, so the 10-second query limit does not serialize a sweep. Enqueueing a bounded number per run keeps the 200-per-15-minutes cap. The hourly sweep is not needed for correctness, because `TileAccess` is evaluated on every read (R4). It exists to show a "needs a manager" state in the UI without waiting for a refresh.
- **Alternatives considered**: One large job that refreshes everything (rejected: one slow query blocks the rest and retries are hard). A 15-minute cron (rejected: freshness could reach 30 minutes).

## R4. The tile access rule

- **Decision**: One class, `DiscourseDataExplorer::Dashboards::TileAccess`, returns whether a tile may be shown to a given *audience*. Audiences are `:viewer` (a signed-in user, for the dashboard), `:share` (the link's creator), `:embed` (no user), and `:delivery` (a recipient). Its rules, in order:
  1. The tile is not suspended (`suspended_at` is null).
  2. The report exists and is not hidden (`query.hidden = false`).
  3. The report is shared with at least one group (`query.groups.exists?`). This catches the "removed from every group" case even when the creator is an admin.
  4. The creator is active, not suspended and not anonymous, and `creator.guardian.user_can_access_query?(query)` is true.
  5. For `:viewer`, the viewer is an admin or a member of the dashboard's group (FR-011).
  6. For `:share` and `:embed`, the link is not revoked or expired, and the tile's `allow_embedding` flag is on for embeds (FR-035).
  7. For `:delivery`, the recipient is eligible under `RecipientEligibility` (R10).
- **Rationale**: FR-012 and SC-003 require that every surface stops on the next request. A single rule evaluated at read time does this without depending on cache or event timing. Rules 2 and 3 close the gap that admin creators would otherwise bypass.
- **Alternatives considered**: Invalidate caches or delete stored results on each permission change (rejected: misses any path that is not hooked, and produces stale results during a race). Evaluate access only in background jobs (rejected: the dashboard and share pages would serve results between sweeps).

## R5. Delivery channels and idempotency

- **Decision**:
  - **Account holders** get a private message from the system user through `PostCreator` (`Discourse.system_user`). Long deliveries that would exceed `max_post_length` are split into one message per tile, in dashboard order.
  - **Email-only recipients** get an email from `DashboardDeliveryMailer` through the standard `Email::Sender` path, which writes the `EmailLog` (FR-045).
  - Each attempt writes a `SubscriptionDelivery` row with a unique key on `(recipient_id, scheduled_for)`, so retries do not double-send. The row stores `post_id` or `email_log_id`.
  - Undeliverable email-only recipients are detected by checking `EmailLog.bounced` for their delivery rows. When one is found, `undeliverable_at` is set and the manager sees it on the subscription.
- **Rationale**: Matches the delivery mechanisms the spec names. Using `PostCreator` directly avoids a dependency on the automation plugin, which is not present in every install.
- **Alternatives considered**: Reusing the automation plugin's `send_pm` (rejected: plugin dependency). A custom SMTP path (rejected: bypasses the email log).
- **Verify during implementation**: the exact `EmailLog.bounced` update path, so that a bounce is seen without a polling delay longer than one delivery cycle.

## R6. Embedding and framing

- **Decision**: No core CSP change. The site-wide frame-ancestors policy from `EmbeddableHost` already restricts which hosts can frame the embed route. The embed controller adds a second check: the request must have a `Referer` that resolves through `EmbeddableHost.record_for_url`, and where `Sec-Fetch-Dest` is present it must be `iframe`. A direct visit or a non-listed host returns 404 with no tile content, so existence is not leaked (FR-035).
- **Rationale**: The browser enforces the host list for framing. The referer and fetch-metadata checks are a second layer for direct visits, not authentication. The spec already accepts this (Assumption: embed access).
- **Alternatives considered**: A signed token in the snippet (rejected: FR-034 forbids a secret in the snippet). `X-Frame-Options` (rejected: cannot express an allowlist).

## R7. Rate limits and the refresh budget

- **Decision**:
  - Manual **Refresh now** is limited to once per minute per tile with core `RateLimiter` keyed by tile ID (FR-006). The second request returns 429 with `retry_after`.
  - One Redis counter per site per 15-minute window (`RefreshBudget`) is consumed by both manual and scheduled refreshes. The 200 cap applies to all refresh work, as the spec's edge case requires.
  - Public manage-link actions are rate limited per IP with core `RateLimiter`.
- **Rationale**: One counter for all refresh work matches the spec's "refresh work is capped" wording. Keying the minute limit to the tile stops one manager from starving the budget on a single tile.
- **Alternatives considered**: Separate budgets (rejected: the spec describes one cap). Queueing manual refreshes past the budget (rejected: it hides the limit from the user; a 429 with `retry_after` is clearer).

## R8. Frontend integration

- **Decision**:
  - Add child routes under the existing `group.reports` route: `dashboard` is the default when the feature is on (FR-001), and `list` keeps today's index content. The existing `show` route (`/:query_id`) is unchanged. When the feature is off, routes behave exactly as today (FR-043).
  - Build UI from `d-*` ui-kit primitives (`d-modal`, `d-table`, `d-button`, `d-page-header`, `d-tabs`) and FormKit forms for the tile editor, subscription and recipient forms. Tiles use BEM classes in `dashboard.scss`.
  - Reuse `data-explorer-chart.gjs` for signed-in bar and line charts and the existing `result-types/*` components for result cells, so related-object cards match today's report results (FR-005).
  - Data for dashboard resources follows the plugin's existing `data/builders` and `data/schemas` pattern. New WarpDrive-backed models follow `.skills/discourse-warpdrive-models`.
  - Client-side relative time for "Refreshed N min ago", computed from `refreshed_at`.
- **Alternatives considered**: A new Ember app for dashboards (rejected: duplicates routing and styling). Hand-rolled tabs and modals (rejected by CLAUDE.md).
- **Membership and access removal audit (T074, read-only)**:
  - `GroupManager#remove` (`lib/group_manager.rb:38`) and the automatic-group path (`app/models/group.rb:867`) trigger `user_removed_from_group`. T073 handles recipient cleanup on these.
  - Removals with no event: `Group.user_trust_level_change!` (`app/models/group.rb:883`), `DiscourseConnect#remove_user_from_groups` (`app/models/discourse_connect.rb:451`), and user or group destroy (`dependent: :destroy`). Stale recipient rows stay, but reads and deliveries check membership live, so nothing is served. No cleanup added. A later task can trigger the event if FR-027 needs strict row removal.
  - Owner demotion (`lib/group_owner_manager.rb:45`, `update_all(owner: false)`) fires no event. `can_manage_dashboard?` reads `owner` live, and sponsored email recipients stop at delivery (R10). No cleanup needed.
  - `ReportManager` row removal: no code path exists in the plugin yet. Access must not depend on an event here.
  - `query_groups` removal (`RemoveQueryGroups`): `TileAccess` rules 3 and 4 deny on the next read and on refresh. No cleanup needed.
  - **Gap closed (T075)**: rule 4 now also requires the creator to pass `can_manage_dashboard?` (see the decision below), so a creator who loses manager rights is hidden and then suspended.

## R9. Core change: `GroupHistory` values

- **Decision**: Append nine values to `GroupHistory.actions` with the next integer IDs (6 to 14): `dashboard_tile_created`, `dashboard_tile_removed`, `dashboard_subscription_created`, `dashboard_subscription_removed`, `dashboard_share_link_created`, `dashboard_share_link_revoked`, `dashboard_embedding_enabled`, `dashboard_embedding_disabled`, `dashboard_imported`. Values are only appended, never reordered, because the integer is stored.
- **Rationale**: FR-044 requires these actions in the group activity log. The enum is closed in core, so the change belongs there. The names describe the action, not the feature.
- **Alternatives considered**: One generic `dashboard_changed` value with a `subject` string (rejected: the spec lists specific actions, and filtering by action in the log UI depends on distinct values).

## R10. Recipient eligibility

- **Decision**:
  - **Account recipients** are eligible when they are an admin or a member of the dashboard's group, and the tile passes `TileAccess` with `:delivery` (FR-013, FR-024).
  - **Email-only recipients** have no account, so they cannot be checked as group members. Each one records a `sponsor_user_id`: the manager who added the address, or the sponsor of the colleague who added it. An email-only recipient is eligible while the sponsor is still a report manager (owner, marked manager or admin) of the dashboard's group, and the tile passes `TileAccess` for the sponsor (FR-013, US3 AC4).
  - A recipient removed from the group (`user_removed_from_group`) is deleted from the subscriptions that group's dashboard owns (FR-027). Recipients whose sponsor loses the role stop delivering at the next cycle, because eligibility is checked at delivery time.
- **Alternatives considered**: Treating email-only recipients as public (rejected: the spec requires the manager's group rules). Removing all sponsored recipients when a sponsor loses the role (rejected: the spec asks that deliveries stop, not that entries be destroyed; the manager can still see and remove them).

## R11. Manage link credential

- **Decision**: Each recipient row stores its own `manage_token` (32 random bytes, URL-safe base64, unique index). The token is generated once and does not change between deliveries (FR-026). It is stored in plaintext, because it must be placed in every delivery. The manage page is `GET`, and it never changes state. Changes use `POST` or `PATCH`, so mail scanners that prefetch links cannot unsubscribe anyone. Tokens are excluded from logs, `GroupHistory`, serializers for other users, and exports.
- **CSRF (T094)**: The manage-token writes (`PATCH /data-explorer/manage/:manage_token`, `POST .../colleagues`) skip `verify_authenticity_token`. Reason: the token in the path is the credential, and no cookie or session grants access. A cross-site page cannot act on a recipient without already holding the token, so a CSRF token would add nothing. These actions never read `current_user`. Only `SubscriptionManageController` skips the check, and the rest of the plugin keeps it.
- **Rationale**: The spec requires a stable, unguessable credential that works without sign-in and survives scanners (FR-026, Assumption: manage link credential).
- **Alternatives considered**: An HMAC of the recipient ID (rejected: cannot be revoked short of a secret rotation). A hashed token (rejected: the token must be recoverable to reappear in the next delivery).

## R12. Share links and view counts

- **Decision**: A share link is a row with a 32-byte token, an optional `expires_at` (7, 30 or 90 days from creation, or null for Never), `revoked_at` and `view_count`. Each HTML view of the share page increments `view_count` with an atomic `UPDATE`, so concurrent views are counted correctly (FR-033). The CSV download does not count as a view. Expired and revoked links return 410 with an explanation and no result (FR-030).
- **Known limit**: Mail and chat link previews can fetch the page and count as views. The spec does not ask for bot filtering, so none is added. This should be noted in the UI help text.
- **Alternatives considered**: Counting views in Redis (rejected: the count must survive restarts and appear in the manager's Sharing panel).

## R13. Import and export

- **Decision**:
  - Export builds `<group>.dcdashboard.json` on request. It contains the layout, each tile's title, visualization, size and saved parameters, and each tile's report definition (name, description, SQL, declared parameters). It excludes subscriptions, recipients, emails, tokens, share links, creators and IDs, because those are personal data or credentials.
  - Import runs in two steps. `preview` parses and validates the file and reports, per tile, whether it will attach to an existing report or create a new one, with any failure. `import` repeats the validation and applies everything in one transaction. Any failure rolls back everything (FR-041).
  - Attachment matches an existing report by exact name and exact SQL, restricted to reports the importing user can already open. This avoids attaching a tile to a report the user cannot use. It also avoids a tile that is suspended immediately after import.
  - File size is capped at 1 MB and the tile count at the dashboard limit.
- **Alternatives considered**: Storing the preview server-side and confirming with a token (rejected: adds a table and expiry handling; re-sending the file and re-validating is simpler and equally safe).

## R14. Limits and settings

- **Decision**: Four settings in `settings.yml`, using the names the spec gives where it names one (see [data-model.md](./data-model.md#site-settings)).
- **Alternatives considered**: Hard-coded constants (rejected: the spec names `data_explorer_dashboard_max_tiles` and `data_explorer_subscription_max_external_recipients` as site settings).

## Spec conflicts

These are places where the spec's requirements contradict each other, or where an assumption cannot be met as written. Each one needs a decision. The decision below is what the plan implements, and each can be changed in one place.

### C1. Managers cannot write SQL, but import creates reports from file SQL (FR-015 vs FR-038 to FR-042, US6 AC4, SC-007)

- **Conflict**: FR-015 says managers MUST NOT write or change report SQL and MUST NOT share reports with groups, and only admins may do either. FR-040 has import create new reports from file SQL, owned by the importer, shared with the dashboard's group. FR-042 says import must not need an admin.
- **Risk**: If a manager can import arbitrary SQL and share it with a group, the manager can read any table the DE database role can reach (for example, user emails or private messages) and expose it to a group. That is the privilege escalation FR-015 exists to prevent.
- **Decision**: For **non-admin** importers, a tile attaches only to an existing report the importer can open (R13). When no match exists, the preview lists that tile as "needs an admin to create", and the import is refused with the tile named. **Admins** can create new reports and share them with the dashboard's group. This keeps FR-015 intact and gives the manager a clear path: ask an admin to create the report, then import.
- **Confirm before beta**: PM and security owner. Changing this to the spec's literal behaviour means editing one policy in `ImportDashboard`, and it should only be done after a security review of SQL execution rights for managers.

### C2. A tile whose report is no longer shared with the dashboard group is both shown and hidden (Edge case vs FR-003, FR-011, Assumption: access to other groups' reports)

- **Conflict**: The edge case says such a tile "is hidden from the dashboard's members". FR-003 and the assumption say a manager's tile may show a report from another group they belong to, and that members of the dashboard's group then see its results.
- **Decision**: Follow FR-011 and the assumption. The tile is visible to dashboard members when the creator can open the report (R4 rule 4). The edge case's "hidden" outcome applies only where the creator can no longer open the report. This keeps the PRD's cross-group use case (FR-003).
- **Confirm before beta**: PM and Dev Patel, as the assumption already asks. The rule is isolated in `TileAccess`.

### C3. Admin creators bypass "removed from every group" (FR-012, FR-014 vs `user_can_access_query?`)

- **Conflict**: `user_can_access_query?` returns true for every admin, even when the report belongs to no group. FR-012 says a report removed from every group stops showing.
- **Decision**: `TileAccess` rule 3 requires the report to be shared with at least one group, regardless of the creator's role (R4). Admins viewing the dashboard are unaffected because rule 5 admits admins.

### C4. "Open in Discourse" for signed-in members in an iframe (FR-037)

- **Conflict**: Embedded content is in a cross-site iframe. Session cookies normally use `SameSite=Lax`, so the browser does not send them. A "signed-in" check on the embed page would then be false for almost everyone.
- **Decision**: Show **Open in Discourse** to every embed visitor. The link goes to the forum tile page, which requires sign-in anyway, so no data is exposed.
- **Verify during implementation**: the session cookie's `SameSite` setting. If it is `None`, the spec's behaviour can be restored.

### C5. Weekly and monthly anchors are not specified (FR-019)

- **Conflict**: FR-019 names weekly and monthly frequencies but not the day.
- **Decision**: Weekly deliveries repeat on the weekday of the first scheduled delivery, and monthly deliveries repeat on its day of month. Months shorter than that day use their last day. Times and zones follow the recipient's setting (R10 and `Schedule`).

### C6. One schedule per subscription, or one per recipient (PRD §8 vs FR-11, Assumption: per-recipient delivery time)

- **Decision**: The schedule (frequency, time, time zone and format) lives on each recipient. The subscription holds only its scope, creator and "Skip when empty" flag. New recipients copy the subscription's defaults, which the manager can change for the team. Each recipient can later change their own schedule (FR-025) without affecting others.

### C7. Share links and embeds of suspended or hidden tiles (FR-014, Assumption: share links and suspended tiles)

- **Decision**: As the spec states, share links and embeds stop when the tile is suspended, hidden or the creator loses access (R4). They keep working through ordinary edits, renames, resizes and rearrangements, because those do not change the access inputs.

### C8. Export includes report SQL, which managers may not otherwise see (FR-038 vs FR-015 spirit)

- **Conflict**: FR-038 gives managers an export that contains each report's SQL text. FR-015's intent is that managers do not handle SQL.
- **Decision**: Implement FR-038 as written, because the spec requires it. Flag it for the security review in C1, since a manager can then copy SQL off-site and reuse it on a site where they are admin.
- **Confirm before beta**: security owner.

### C9. Dashboards must "exist" for every group with a report (FR-001, FR-043)

- **Decision**: Dashboards are created on first access (get-or-create, guarded by a unique index on `group_id`). Users see the same state as if the dashboard had been created when the feature was turned on, and no data migration is needed. The first-access race is handled by catching `RecordNotUnique` and re-reading.

### C10. Email-only recipients and FR-011 viewer rule (FR-011 vs FR-021)

- **Decision**: Covered by R10. Email-only recipients are not viewers. They receive deliveries under the sponsor rule.

## Assumptions carried from the spec

These remain as the spec states them. The plan does not change them.

- Creator-based refresh (tiles refresh with the creator's access, and suspend when it is lost).
- Related-object cards follow today's card rules, rendered with the creator's access.
- Charts are not in email; the email body shows tables.
- Plan gating of share links and embeds is left to the PM (Q4).
- The embed access model (host list plus frame-ancestors, with no token) is accepted, subject to Dev Patel's review before beta.

## Implementation decisions

- T001: Setting min/max bounds taken from the `data-model.md` Site settings table (tiles 1 to 100, recipients 1 to 50). Refresh budget is hidden.
- T002: Fabricator names are `data_explorer_dashboard`, `data_explorer_dashboard_tile`, `data_explorer_tile_result`, `data_explorer_report_manager`, `data_explorer_share_link`, `data_explorer_dashboard_subscription`, `data_explorer_subscription_recipient`, `data_explorer_email_recipient` (email-only), `data_explorer_subscription_delivery`. `format` is set in `after_build` with `||=` because a block named `format` would resolve to `Kernel#format`.
- T003: `dashboard.scss` is registered with a second `register_asset` line in `plugin.rb`, the existing mechanism. Block names are `dashboard` and `dashboard-tile` as the task states.
- T004 to T011: No foreign keys, per the migration skill. T010 also indexes `subscription_id` on its own, since the partial unique indexes do not cover recipients without a user.
- T014: The 500 KB payload cap uses ActiveSupport's `500.kilobytes` (1024-based). Over-cap results are rejected by model validation. `RefreshTile` (T030) must record these as failed refreshes.
- T018: `added_via` uses `prefix: true` because its `self` value would otherwise create a `self` scope. `manage_token` is `attr_readonly`. Default serialization excludes `email` and `manage_token`.
- T020: Action labels go in `client.en.yml` under `group_histories.actions`, because the group logs filter renders from the client locale. Labels use neutral wording and avoid the feature name. The enum keys keep the names from `data-model.md`.
- T021: Guardian helpers are `data_explorer_dashboards_enabled?`, `can_view_dashboard?(group)` (member or admin) and `can_manage_dashboard?(group)` (admin, group owner, or a `ReportManager` row). Reason: same shape as `user_can_access_query?`.
- T022: `DiscourseDataExplorer::DashboardFeatureGate` concern (404 when the setting is off). Include it before other `before_action`s so the 404 comes before any auth check.
- T023: `RefreshBudget.consume(n)` uses one INCRBY counter per 15-minute epoch window, with a TTL set on the first increment. It returns the granted count clamped to the remaining budget, and callers enqueue only what was granted.
- T024: `TileAccess` takes an extra `:refresh` audience that applies rules 1 to 4 only, so `RefreshTile` can share the creator-side rules. Reason: refresh is neither a viewer, share, embed nor delivery read.
- T024: Rule 6 link check applies to `:share` only. Embeds use the tile ID with no link (contracts/public-pages.md), so the embed branch checks `allow_embedding` alone.
- T024: Email-only recipients follow their sponsor (`can_manage_dashboard?` plus viewer rules for the sponsor), as R10 states. The rule is in `TileAccess`, not a separate `RecipientEligibility` class, to keep to T024's scope. Revisit if US4 needs it elsewhere.
- T025: `SavedParams.validate!` returns nil or the first refusal `{ parameter:, message: }` and does not raise. Reason: the spec describes refusals as returned values.
- T025: `Parameter` has no declared list of allowed values, so the "value outside list values" rule has no source to check. List types are validated by casting, and JSON arrays are joined with commas first. Revisit if reports gain enumerated values.
- T030: `RefreshTile` runs with `limit + 1` to detect truncation without a second query. It stores up to `data_explorer_query_result_limit` rows. Timeouts are detected from `PG::QueryCanceled`. The service succeeds for both outcomes, and the stored row says which one happened.
- T030: Refresh does not set `suspended_at` when the creator has lost access. That transition is left to the sweep (US3), so T030 stays with "not run". Reason: the sweep owns suspension state.
- T032: The regular job sets `retry: false`. Failures are recorded on the tile, and a retry would spend more of the shared budget.
- T033: Enqueues up to 67 per run. The "200 x 5/15 rounded down" note in R3 gives 66, but T033 and T034 name 67, so 67 is used. Reason: the task text is explicit.
- T033: Budget is consumed for the due tiles that were selected, not before selection. Reason: consuming first would spend budget on empty runs and starve manual refresh.
- T033: A tile is due only if its last attempt was also over 15 minutes ago, not just its last success. Reason: a tile that keeps failing would otherwise stay oldest and use the whole budget each run.
- T035: Tiles that TileAccess withholds for creator or report reasons are listed with a state (`needs_manager`, `report_unavailable`), not omitted, because the states and the UI text in T045 need them. Their result, query and saved params are withheld. Reason: FR-010 says a suspended tile is "marked as needing a manager". This is a tension with FR-011's literal "see only if", so confirm with PM.
- T035: A tile is omitted only when the viewer check fails with no creator-side reason. Omitted tiles are not counted in the response. Reason: T038 asks for no count.
- T035: `TileAccess#unavailable_reason` exposes the creator-side reason for the states, and `query.groups` uses `any?` so a preloaded association avoids one query per tile. Semantics are unchanged.
- T035: `subscribed_by_viewer` is not returned yet. It depends on subscriptions (US4). Reason: no semantics are invented before US4.
- T036: A non-member gets 404 (`Discourse::NotFound`), not 403, because `group_reports_index` raises NotFound. The contract said 403, but the brief asks for the same refusal as the group Reports endpoints. The contract is updated to match.
- T036: The result also returns `colrender` and `hidden_relations`, because the related-object cards need them. This is an addition to the contract's `result`.
- T039: The response has no WarpDrive model, so its types live in `assets/javascripts/discourse/models/dashboard.ts`. `model-types.ts` is unchanged because it augments only registered models. Compile-time checks are in `test/javascripts/type-tests/dashboard-types.ts`.
- T040: The data layer is a plain `ajax` call (`data/dashboard.js`), not JSON:API, so no builder or schema is needed.
- T042: The index keeps the List markup and redirects to `dashboard` only when the setting is on, so the URL is unchanged when off. `list.js` and the list components share the markup.
- T045: The tile reuses `QueryRowContent`, `DataExplorerChart` and the `result-columns` helpers. Route tabs use `DHorizontalOverflowNav`, not `DTabs`, because they are route links.
- T048: The rendering tests are `.js` with `hbs` and pass components through the test context, which needs no `<template>`.
- T025: Still no "value outside list values" check. The `Parameter` class declares no list of allowed values; the declaration syntax has no such field. Nothing to check against until a parameter can declare one.
- T051: Saved-parameter refusals use the step's own `fail!(refusal)`, because a context-only `fail!` does not set `result.step.<name>`, so `on_failed_step` would not match. Reason: the controller reads `step.error` for the parameter name.
- T051: The duplicate warning uses an optional model (`duplicate_tile`), the first tile with the same report and saved values. It is found outside the lock because it only warns. Reason: duplicates are allowed, so the check cannot block a save.
- T052: Every successful save queues a refresh as the new creator, since saved values or access may have changed. `allow_embedding` changes write the matching GroupHistory entry only when the value changes.
- T053: Tile-scoped subscriptions are deleted with their recipients and deliveries in one transaction. Reason: there are no foreign keys, so the cascade is explicit.
- T054: Arrange locks the dashboard row, rejects any list that is not the exact tile set, then sets positions in order. Reason: a concurrent add or remove would otherwise change the set between the check and the write.
- T055: The one-per-minute `RateLimiter` lives in the service, as the task text specifies, although the service guide prefers controllers. The minute slot is reserved before the budget check, so a budget refusal also uses that slot. Reason: the task and its spec pin the behaviour to the service.
- T056: The existing query listing is admin-only (`ensure_admin`) and cannot filter by group for managers, so `GET .../dashboard/tile-sources` was added. Each section is capped at 100 reports and items carry their declared parameters, so the editor needs no second request. Reports in no group are left out.
- T057: Tile writes return 404 to non-members and 403 to members, as reads do. Write responses omit `result`; the client reloads the dashboard to see results. A failed refresh-now with a suspended tile returns 422 `report_unavailable`.
- T058: Phase 3 bug fixed: `DashboardsController#service_params` passed `group_id` outside `params:`, so `show` would always have returned 404. It now passes `params: { group_id: }`.
- T066: The editor sends `saved_params` only when the report's declared parameters are known. Editing a tile whose report the manager can no longer open keeps the stored values.
- T067: The picker dialog also edits a tile (`@model.tile`), so one dialog covers add and edit. The duplicate warning shows after a save, because duplicates depend on the saved values chosen in the editor.
- T068: The grid reloads the dashboard after each successful write. A queued refresh shows no pending state yet, because the result arrives later (a known gap for review).
- T071: Client strings sit under `explorer.group_dashboard`, and server error strings under `discourse_data_explorer.dashboards.errors`.
- T072: The sweep suspends only on creator-side loss (`TileAccess#creator_access_lost?`), not on a hidden or ungrouped report, which the read path already denies. A tile with a deleted report is left alone. Reason: data-model says suspension means the creator lost access.
- T072: The sweep's update is scoped to the creator it read, so a save that reassigns the tile during the sweep is not overwritten. Reason: avoids suspending a tile a current manager just saved.
- T073: Removed-member deliveries are deleted with their recipients, as T053 does. Reason: no foreign keys, so the deliveries would otherwise point at nothing. Email-only rows are kept.
- T075: `TileAccess` rule 4 requires the creator to still manage the dashboard (`can_manage_dashboard?`: owner, report manager or admin), as well as report access. Reason: US3 AC4 and FR-010 hide a former manager's tiles. R4 did not state this, so R4 is amended here. It applies to every audience, including refresh, and the sweep uses the same check.

- T078: Weekly and monthly anchors are stored in a new nullable column `schedule_anchor_on` (migration 20261224140009). Reason: a monthly day must survive a short month, and no column held it. The model fills it from `next_delivery_at` on create when a service did not, so a row never falls back to daily.
- T078: Occurrences are built on local days in the recipient's zone, searched up to 400 days ahead. Reason: the bound covers monthly and weekday gaps. A local time in a DST gap uses ActiveSupport's shifted time, which is not tested.
- T080: `RecipientEligibility` is added as a class, which supersedes the T024 note. Reason: T080 names the file, and US4 delivery needs the recipient-level check (member or sponsor role) apart from the tile checks. The tile rule stays in `TileAccess`.
- T082: One subscription per scope (dashboard or tile). A second POST for the same scope returns 422 `parameter_invalid`, and people are added through `AddRecipient`. Reason: two subscriptions for one scope would send two deliveries to the same person.
- T082: The schedule and format sit on each recipient (C6), so the request's schedule is copied to every recipient it creates. Reason: the subscription has no schedule column.
- T083: `AddRecipient` copies the schedule and format from the subscription's earliest recipient, or daily at 08:00 UTC as table when there is none. Reason: C6 says new recipients copy the subscription's defaults, and there is no subscription-level schedule to copy.
- T083: A colleague is added only through a live email-only recipient, with the same sponsor, so account holders get no colleague form on the manage page. Reason: email-only eligibility needs a sponsor who still manages the group, and an account holder has none.
- T088: Delivery is at most once per slot. The schedule moves (compare-and-set on `next_delivery_at`) and the ledger row is claimed before anything is sent. A crash after the claim loses that slot, rather than sending it twice. Reason: duplicate emails are worse than one missed delivery. Missed slots while the job was late are skipped, not sent in a burst.
- T088: A stale tile refresh during delivery draws from `RefreshBudget`. If the budget is spent, the stored result is sent with its refreshed time shown. Reason: R7 caps all refresh work.
- T088: The bounce check runs before each email send, so a bounce is seen at the next slot. Reason: `EmailLog.bounced` is set asynchronously.
- T090: The regular job uses `retry: false`. Reason: the next slot is tried on the next cycle, and retrying one slot would only spend more time.
- T091: Due recipients are enqueued in batches with the timestamp as the job argument. Duplicate enqueues across runs are harmless, because the claim allows one send per slot.
- T092: `LoadSubscriptions` is a service, so the list endpoint follows the service rule. Emails are masked for non-managers. Manage links go only to the viewer's own account rows. On create, a manager also gets the links of the email-only rows they added.
- T092: The request body `format` is also the response format for Rails. JSON responses still render correctly, because the controllers call `render json:` explicitly. Reason: the contract names the field `format`.
- T093: GET on an ineligible recipient returns 200 with the unavailable message and no controls (contract). PATCH on the same recipient returns 410 (T093). Reason: the contract and T093 describe different verbs. T103 tests both.
- T093: The manage forms post `recipient_format`, not `format`, because an HTML form field named `format` would be read as the response format. The JSON contract still uses `format`.
- T093: Token writes are limited per IP to 20 a minute with core `RateLimiter`. Reason: the contract asks for a per-IP limit, and the number is a judgment call. Revisit with the security review.
- T093: Manage responses send `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, and `Referrer-Policy: no-referrer`. Reason: the token is in the URL, so a referrer to third-party assets would leak it. Caveat: the token is in the request path, which the web server's access log records. Rails parameter filtering does not cover paths. Flagged for the security review.
- T094 is recorded under R11 (CSRF). Only the manage controller skips the check.
- T095: The manage page is HTML forms that answer with a redirect for HTML requests and with JSON for others. Reason: a browser must not show raw JSON after a form post.
- T096: The subscribe dialog has a scope select (whole dashboard or one tile) and the subscriptions list has the only entry point. Reason: the server needs `tile_id`, and the tile component stays unchanged.
- T097: The member picker yields usernames, but the recipient API takes `user_id`, so the client looks the ID up at `/u/:username.json`. Reason: no API change was in scope.
- T097: `data_explorer_subscription_max_external_recipients` is now `client: true`, so the remaining count can be shown. Reason: the limit is the only way the client knows it.
- T098: Members can pause, resume or unsubscribe their own row from the dashboard. Format and time changes stay on the manage link. Reason: the manage page already covers them, and the dashboard has no edit dialog for recipients.
- T098: A member cannot join someone else's subscription from the dashboard, because adding recipients is manager or sponsor only (contract). A second subscription for the same scope shows the server's 422 message.
- T099: Subscription and recipient types are plain interfaces in `models/dashboard.ts`, because there is no WarpDrive model. `model-types.ts` is unchanged. Compile-time checks are in `test/javascripts/type-tests/dashboard-types.ts`.
- T106: Server strings for the manage page, delivery and subscriptions were already in `server.en.yml`. Every key used by the views, mailer and services was checked against the file. Client strings are under `explorer.group_dashboard.subscriptions`.
- T107: A missing `expiry` means 90 days. `never` stores a null `expires_at`. Any other value is refused with 422 `share_expiry_invalid` and the parameter named. Reason: the contract gives 90 as the default and the task lists only these values.
- T107/T111: Creating a link needs a manager and a tile that `TileAccess` reports as available. Reason: a new link must not start out showing "no longer available".
- T111: Listing and creating return the token-bearing `url` only to managers, through `ShareLinkSerializer`. The tile serializers never include share links. Reason: the token is the credential.
- T111/T118: `GroupHistory` gets one entry per created link and one per first revocation. A second revoke changes nothing and writes no entry. Reason: the log should reflect changes, not repeated requests.
- T112: The public controller is `PublicTilesController` (the task names it, but the file did not exist). Visibility and view counting live in a new service, `Dashboards::LoadSharedTile`, which the task does not list. Reason: the service rule.
- T112: A view is counted with `ShareLink.update_counters` after the visibility check, which is one atomic UPDATE. An unavailable tile (200 "no longer available") counts no view. Reason: the viewer sees no result.
- T112: The CSV for an unavailable tile returns 404, and for a revoked or expired link returns 410, the same as the page. Reason: the contract's "no-result" is read as 404 so the response does not reveal the tile.
- T113: Share page strings sit in `server.en.yml` under `discourse_data_explorer.share.page`, because the page is server-rendered. The expiry error text is under `discourse_data_explorer.share.errors`.
- T109: Number charts draw the first value of the first row. Bar and line charts skip rows whose second cell is not a finite number, and clamp negative values to zero height. Reason: a missing value must not look like zero, and a negative value must not break the SVG.
- T115: The Sharing panel is a modal opened from a Share button on each tile, shown to managers only, and it is extended by T136. Reason: the tile needs a place to open the panel.
- T115: Copy uses `clipboardCopy` from `discourse/lib/utilities`, because `copyText` needs a DOM element to select. A refused copy leaves the URL on screen for manual copying.
- T119: Share link types live in `models/dashboard.ts`, not `model-types.ts`, because share links are not WarpDrive models. Reason: the same as T099.
- T112/T093-delivery (formula injection): `Dashboards::CsvExport` is the one CSV writer for share downloads and delivery attachments. A text cell (header or value) that starts with `=`, `+`, `-`, `@`, tab or carriage return gets a leading single quote. Numbers and nil are unchanged, since they cannot carry a formula, so a negative number is not quoted. Reason: report text can hold user-written content, and a public download must not run as a formula.
- T121: Export leaves out tiles whose report is deleted or hidden, because their SQL cannot be exported. Reason: a file should only carry reports an import can recreate.
- T121: Layout positions are renumbered 0..n-1 in file order on read and write. Reason: the contract needs unique positions only, and dense positions keep the stored layout simple.
- T121/T124: Declared parameters are compared with the SQL's identifier and type pairs. `required`, `default` and `list` are informational. Reason: `Parameter` has no list of allowed values, so `list` has nothing to check against.
- T124: Preview returns 200 with `can_import` and one action per tile (attach, create, requires_admin, failure), not 422 for a refused tile. Reason: the user needs every tile listed; 422 is kept for an invalid file.
- T125: A failing tile (422) is checked before a tile that needs an admin (403). Reason: the contract says a file that an admin could import is refused for a manager with `import_requires_admin`, so parameter problems must still be reported first.
- T125: New reports go through `CreateQuery`, the existing admin-only creation path. `QueryUpdater` only updates existing reports. Reason: the task names the creation path, and `CreateQuery` owns the admin rule and the tag and group sync.
- T125: Tiles in one file with the same new name and SQL share one created report. Reason: a file should not create duplicate reports.
- T125: The file is parsed in a `validate_file` step (which can refuse) and again in a model step that keeps the value. Reason: `fail!` records only on `step`s, and a model step turns exceptions into not-found.
- T125: Import deletes the old tiles' share links, tile-scoped subscriptions and deliveries, and results in the transaction, as RemoveTile does. Dashboard-scoped subscriptions are kept. Reason: no foreign keys, and those subscriptions do not belong to a tile.
- T125: Refresh jobs are queued with `DB.after_commit`. Reason: a job must not run before the new tiles are committed.
- T126: Import takes a multipart `file` and a boolean `confirm`. The controller reads at most 1 MB plus one byte. Reason: an oversized upload is refused without being read whole.
- T129: Export is a plain link to the GET endpoint, not an ajax call. Reason: the browser saves the attachment, and no response is read in script.
- T129: The client checks the 1 MB size before upload, and the server still enforces it. Reason: quick feedback only.
- T129: Confirm re-sends the picked file rather than a stored preview. Reason: R13 chooses re-validation over a server-side preview token.
- T129: The import button and export link sit in the grid toolbar, shown to managers only. Reason: FR-038 and FR-039 allow managers and admins, and the toolbar already holds manager actions.
- T133: Embed refusals live in `Dashboards::LoadEmbeddedTile` (a service), so the controller only renders. Every refusal renders the shared not-found page under the embed layout, so the body is identical. Reason: the service rule and the no-leak rule.
- T133: The embed action deletes `X-Frame-Options` whatever `allow_embedding_site_in_an_iframe` says, because the frame-ancestors policy is the gate (R6). With `embed_any_origin` on, no frame-ancestors policy is sent, so the referer check is the only host gate. Flagged for the security review.
- T133/T134: The presentation moved to `Dashboards::TilePresentation`, and the result markup to `public_tiles/_result`, so the embed and share pages render the same result. Reason: the contract says "the same result rendering as the share page".
- T134: The embed uses its own layout (`layouts/discourse_data_explorer_embed`) with stylesheets only. It has no forum header, theme scripts or preloads, which the no_ember layout includes. Reason: "load no forum scripts".
- T134: **Open in Discourse** links to the group dashboard, since no per-tile page exists, and the tile is shown there. Reason: that page needs sign-in anyway.
- T134/C4: `same_site_cookies` defaults to `Lax` (a hidden setting), so a cross-site iframe does not send the session cookie. The link stays on for all visitors, as C4 decided. The embed never reads the user, so a `None` setting changes nothing here.
- T134: The dark scheme swaps the site's `--primary` and `--secondary` rather than defining a second palette. Reason: the contract says to use the site's custom properties only.
- T136: The snippet shows only while embedding is on, otherwise a note. Reason: an off tile's snippet would only show a 404. The switch reverts when the write is refused, so it never shows a state the server did not keep.
- T139: The matrix spec asserts a baseline (every surface serves the marker before any change) before the removal cases, so the negative checks cannot pass vacuously. Reason: SC-003 needs proof the surfaces served the result to begin with.
- T140: The query-count check compares 1 tile with 12 tiles instead of an absolute number. Reason: no environment could run the suite to calibrate a fixed count; the absolute count can be pinned after the first CI run.
- T140: The timing smoke check takes p95 over 50 reads with a 400 ms bound and stays in CI. Reason: quickstart section 10 names that target; the staging measurement stays the real check.
- T141: No view change was needed. The share, embed and manage views escape all values, and the SVG escapes labels before it is marked safe. Reason: the spec adds the regression coverage rather than changing working output.
- T142: `email` is added to the core `filter_parameter_logging` list. Reason: recipient addresses in subscription request bodies were written to production request logs, and `token` does not match `email`.
- T142: `ShareLink` declares `token` in `filter_attributes`, as `SubscriptionRecipient` does for `manage_token`. Reason: record inspection output must not expose the share credential.
- T142: No change to the manage-link rule. On create, every email row is sponsored by the requester, and the index shows only the viewer's own rows, so the rule matches R11. Reason: the rule was audited, not changed.
- T142: Known limit: share and manage tokens sit in the URL path, so the web server access log and the Rails `Started GET` line record them. Reason: fixing that needs a path filter in core, so it is a separate follow-up.
- T143: The README documents the feature setting, the four site settings and the three scheduled jobs. Reason: the plugin README is where plugin operators look.
- T144: Quickstart section 9 has a run-status note saying the commands were not run, and it lists which checks were verified by reading. Reason: the environment has no Ruby or Postgres, so claiming a run would be false.
- T145: Lint was not run. Manual checks found one line over 100 characters in a new spec, which was fixed. Reason: `bin/lint` could not run here.
