# Research: Report Dashboards

This research resolves the planning choices for [spec.md](spec.md). The feature spec is the source of requirements; no separate copy of the referenced PRD was present in the feature directory. No `NEEDS CLARIFICATION` items remain for the plan. Because the user requested no follow-up questions, material assumptions and their effects are recorded below for implementation review.

## 1. Feature boundary and integration point

**Decision**: Implement this as an extension of the bundled `discourse-data-explorer` plugin. Keep its models, services, endpoints, settings, routes, UI, translations, migrations, and tests in that plugin. Reuse core group, job, PM/email, and `EmbeddableHost` facilities.

**Rationale**: Existing group reports already belong to the plugin. `DiscourseDataExplorer::Query`, `QueryGroup`, `QueryController`, plugin routes, and group report routes provide the feature's report and access context. Keeping dashboards there preserves the optional plugin boundary and avoids creating a core dependency on Data Explorer.

**Alternatives considered**: Put dashboards in Discourse core or create a separate plugin. Core would make an optional Data Explorer feature part of core, while a second plugin would duplicate route and model ownership without a separate product boundary.

## 2. Dashboard persistence and fast rendering

**Decision**: Persist one dashboard per group, ordered tile configuration, and a dedicated latest-result snapshot per tile. Opening a dashboard reads snapshots in a bounded set of database queries and never calls `QueryRunner`.

**Rationale**: `DiscourseDataExplorer::QueryResultCache` is Redis-backed, expires after 24 hours, is capped, and scopes results to a user visibility key plus query and parameters. It is not a durable shared dashboard result and cannot by itself promise that all members see one snapshot. A tile-owned snapshot records the last refresh time and serves the 15-minute freshness and under-400-ms rendering requirements.

**Alternatives considered**: Run reports during page load (violates the stated latency/no-wait behavior); treat the existing per-user Redis cache as the dashboard snapshot (does not provide durable tile state or a common refresh time); cache in the browser (cannot enforce current membership or revocation).

## 3. Query execution, parameters, and report access

**Decision**: Use the existing `DiscourseDataExplorer::Query` parameter parser/caster and `QueryRunner` result conversion. Validate required values and type/enum constraints before persisting tile settings. A tile stores the group through which its manager selected the report when it came from another group. Its dashboard group is the explicit audience for the saved result. Recheck tile, dashboard group, query visibility, and the selected source-group share on refresh and read; invalidate snapshots and suppress future delivery when the relevant report access is removed or the report is hidden/deleted.

**Rationale**: Existing group report controllers use `guardian.group_and_user_can_access_query?`, while query sharing is represented by `QueryGroup`. The feature spec intentionally permits a manager to expose a report available through another group to the dashboard's group. Capturing the source access context makes that selection deliberate and lets later access removal invalidate the derived result. `Query#params` and `Query#cast_params` already parse declared SQL parameters and perform typed conversion; Data Explorer query metadata also exposes enum values used by existing parameter/result interfaces.

**Alternatives considered**: Require every report to be shared directly with the dashboard group (contradicts the explicit cross-group picker assumption); trust a stale query reference forever (breaks access-removal requirements); execute as a member at page load (breaks latency and can produce per-viewer results).

**Assumption to preserve**: A refreshed tile result is a group-shared snapshot selected by a manager. Any per-user SQL behavior, including use of `current_user_id`, therefore uses the saved tile parameter/context chosen at configuration time and is exposed to the dashboard group by that manager's action. Keep the actor/context and selected source group auditable. This must be called out in manager-facing confirmation and security review; if product policy instead requires per-member query semantics, the snapshot model and performance target need to be revisited.

## 4. Refresh cadence and rate limiting

**Decision**: Add a scheduled plugin job that selects stale, eligible tiles and enqueues bounded refresh work. Refresh snapshots at least every 15 minutes during normal operation, record the refresh timestamp/status, and use a per-tile rate limiter for manager-triggered refreshes at one per minute. Refresh through `QueryRunner` so existing execution limits, typed conversion, and related-item formatting remain in force.

**Rationale**: Reports can execute for up to the existing Data Explorer statement timeout and must not run inline with the dashboard render. A scheduled/background path decouples page latency from report latency. A tile-scoped limit prevents repeated user-triggered work from bypassing refresh scheduling.

**Alternatives considered**: Synchronous refresh on dashboard access; refresh every tile on a single unbounded job; bypass Data Explorer's runner and duplicate SQL execution/result formatting.

## 5. Result display

**Decision**: Reuse `ResultFormatConverter`, `query-result.gjs`, the existing `result-types/*` components, `DataExplorerChart`, and chart helpers for tile rendering. Store the normalized result payload with the tile snapshot, and render no-result/error states explicitly. Email and PM output uses table representation for chart data.

**Rationale**: These components already represent users, topics, posts, badges, groups, and related excerpts/links used by query results. Sharing the rendering path avoids a second implementation of the plugin's result semantics.

**Alternatives considered**: Reformat result types in the dashboard UI or store generated HTML (harder to revoke safely, less accessible, and duplicates existing behavior).

## 6. Manager authorization

**Decision**: Add explicit dashboard-manager assignments. Group owners and site admins may manage by role; only current group members with a valid manager assignment may use manager actions. Check authorization server-side for every mutation and delivery/share/embed management action. Remove or invalidate assignments when membership ends. Keep report SQL create/update endpoints admin-only.

**Rationale**: Existing `GroupUser.owner` represents owners but there is no existing designated report-manager role. A join table allows owners/admins to assign managers without changing the general group role model. UI hiding is not an authorization boundary.

**Alternatives considered**: Treat all group members as managers (violates FR-007); modify global group roles (grants unrelated privileges); store a manager ID list in JSON (weaker referential integrity and harder revocation).

## 7. Subscriptions and delivery

**Decision**: Store a subscription target (one tile or a whole dashboard), schedule/frequency/timezone/format/empty preference, and recipient rows for account or email-only recipients. Persist each recipient's own format, pause/unsubscribe status, and a digest of an opaque, revocable management token. Dispatch due subscriptions with a scheduled job using local-time calculations and the latest eligible tile snapshots; deliver to accounts through PM and email-only recipients through existing mail delivery. Re-check group membership/report eligibility before every delivery.

**Rationale**: Recipients manage their own settings, so recipient state cannot live only on a shared subscription. A separate random token digest is recipient-specific, stable across emails and revocable without login. Existing user preferences and timed jobs show the established job/time-zone patterns; Data Explorer currently has no scheduled-report delivery subsystem to extend.

**Alternatives considered**: One shared manage token (does not identify an individual recipient); require email recipients to sign in (contradicts FR-015); execute SQL during sending (unbounded delivery job and inconsistent tile/dashboard snapshots); invent a second time-zone schedule format.

## 8. Public share links and embeds

**Decision**: Store share records against stable tile IDs, with hashed random tokens, expiry and revocation timestamps. For each request, re-check token state and tile/report access. Use the same tile identity in embed URLs, require the tile's embed flag and validate the request origin/referer against the existing administrator-managed `EmbeddableHost` allowlist. Apply the existing embed/CSP mechanisms and keep share access separate from embed permission.

**Rationale**: A stable tile ID survives title, size, or dashboard-order changes. Hashed opaque tokens can be revoked; expiry alone cannot meet manual revoke behavior. Existing embed host validation is the established security boundary for external frames.

**Alternatives considered**: Use numeric IDs or query definitions as public URLs (guessable and unstable); rely on `Referer` without allowlist validation; treat a public share as permission to embed on any host (violates FR-019).

## 9. Import/export integrity and atomicity

**Decision**: Define a versioned JSON export containing dashboard layout, tile settings/saved parameters, and report definitions needed for portability. Exclude share tokens, recipient data, subscriptions, snapshots, and manager assignments. Validate file size/version/shape, report SQL and parameters, tile constraints, duplicate/matching names, and configured limits before writing. Reuse a destination report only when both name and SQL are identical. In one database transaction create missing definitions and replace the target dashboard layout only after explicit confirmation. Record imported definitions as unchanged imported reports; expose no SQL edit control to managers. Validate imported definitions through Data Explorer's existing read-only query rules.

**Rationale**: Existing single-query `.dcquery.json` export does not model dashboards. The spec requires all-or-nothing changes, destination-specific reports, and a confirmation before replacing tiles. Transactional service patterns in the plugin (for example `CreateQuery` and query/group replacement services) are the local precedent.

**Assumption and risk**: A portable file is not cryptographic proof of its origin; cross-site imports cannot establish that the file's SQL was not edited. Under the feature spec, a manager with import permission is trusted to introduce the included admin-authored definition for execution by the destination group. The import confirmation must show the SQL definitions and destination audience, and import must keep definitions immutable through the manager UI. If that trust model is unacceptable, import of missing definitions needs an admin-approval step and the spec must change.

**Alternatives considered**: Mutate the dashboard before validating all rows (partial state on failure); import subscriptions and credentials (unsafe and site-specific); treat same-name/different-SQL as a match (silently changes report meaning); attempt to cryptographically verify a cross-site file without a shared trust key.

## 10. Project rules and constitution

**Decision**: Use the repository instructions and plugin conventions: `pnpm`/`bin` for JavaScript commands, `bundle`/`bin` helpers for Ruby, site settings in the plugin's `config/settings.yml`, and Discourse service objects for business logic. The `.specify/memory/constitution.md` file is a template rather than an adopted constitution; no constitution-specific gates can be inferred from placeholders.

**Rationale**: These are the repository's active coding and structure conventions. The plan makes the missing constitutional content visible instead of inventing project principles.

**Alternatives considered**: Treat placeholder text as actual requirements or infer detailed principles from the examples in its comments; both would mistake template guidance for adopted policy.

