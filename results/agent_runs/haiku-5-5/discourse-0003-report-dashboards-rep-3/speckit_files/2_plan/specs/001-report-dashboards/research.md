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
