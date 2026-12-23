# Research: Report Dashboards

This research uses the current repository implementation as the source of truth. The `.specify/memory/constitution.md` file contains only template placeholders, so it does not define ratified project principles or actionable gates.

## Decisions

### Feature location and integration

- **Decision**: Implement the feature inside the bundled `plugins/discourse-data-explorer` plugin, extending its existing Group > Reports routes and UI. Keep the current report List view and add Dashboard as the default when the dashboard setting is enabled.
- **Rationale**: The plugin already owns group report navigation, report execution, query models, settings, automation, and client rendering. Extending it keeps feature-specific code with its domain and avoids new core abstractions.
- **Alternatives considered**: Core implementation or a new plugin. Core would couple report-specific behavior to general group code; a second plugin would need a fragile dependency on Data Explorer internals.

### Dashboard persistence and result snapshots

- **Decision**: Persist one dashboard per group, ordered tile rows, and a separate last-successful result snapshot for each tile. Read snapshots on dashboard GET; never run SQL from a dashboard view request. Enqueue stale refreshes from a bounded scheduled job and rate-limit manual refresh to one request per tile per minute.
- **Rationale**: `DiscourseDataExplorer::QueryResultCache` is Redis-backed and keyed by query, user, and parameters, so it cannot be used as a shared group dashboard result. A persisted snapshot gives every member the same result and timestamp and supports public views without a report run.
- **Alternatives considered**: Reuse the current per-user cache or run reports at page load. The former does not provide a shared result and the latter violates FR-007 and the dashboard latency target.
- **Execution identity**: A shared tile result cannot safely substitute each viewer's `current_user_id`. Disallow tiles whose SQL parameters require the internal current-user value unless a future product requirement defines a group-wide execution identity. Refresh and read policies must still check report availability and group access.

### Report permission and manager authorization

- **Decision**: Keep Data Explorer's existing report authorization as the source of report access. The tile picker uses `guardian.user_can_access_query?` so it can include reports shared through another group; dashboard reads require membership in the dashboard group and continued availability of the recorded source query-group share. Add explicit manager grants, with group owners and site administrators always authorized. Recheck relevant authorization and capability state for every dashboard, delivery, public share, embed, and export/import operation.
- **Rationale**: Current group report endpoints use `group_and_user_can_access_query?`, which requires a report to be shared directly with that group. Tiles are allowed to reference a report available through another group, so dashboard access needs an explicit policy that preserves both scopes.
- **Access decision for cross-group reports**: A manager's act of adding a report creates a dashboard-scoped read grant to current members of that dashboard, as required by the scenarios. The tile records the source query-group share used when selected. The result is withheld if that source share is removed or hidden, or when the dashboard-group member is no longer eligible. This does not create or mutate a `QueryGroup` relationship. Administrator-selected reports with no source group share may use a null source reference.
- **Alternatives considered**: Treat group membership as manager permission or copy report sharing onto the dashboard group. Membership alone violates FR-010; copying shares changes existing report ACLs and can broaden access outside the dashboard.

### Parameter validation and allowed values

- **Decision**: Validate and canonicalize saved values through the existing `Query#params`, `Query#cast_params`, and `Parameter#cast_to_ruby` path on tile writes and imports. Extend the parameter declaration/serialization contract with optional allowed-value metadata, preserving existing SQL declarations, and reject values outside a declared list. Reject values supplied for server-internal parameters.
- **Rationale**: Existing Data Explorer parameters already model types, required/null values, defaults, and identifier lookups, but do not currently expose parameter allowlists. Explicit allowlist metadata is required by FR-005 without weakening runtime casts.
- **Alternatives considered**: Validate only in the browser or infer allowed values from query results. Client validation is bypassable; inferred values are unstable and could disclose report output.

### Subscriptions and report rendering

- **Decision**: Add dashboard/tile subscription records and recipient records with recipient-specific schedule, timezone, format, pause state, and a stable manage capability. Deliver through scheduled plugin jobs, rechecking group/report access immediately before each delivery. Reuse `ReportGenerator`, `ResultToMarkdown`, and `ResultFormatConverter` where they fit; chart subscriptions render as tables and CSV uses the existing converter and attachment mechanisms.
- **Rationale**: Existing Data Explorer recurring PM/topic automations already provide delivery, related-resource rendering, CSV, empty-result, and recipient-access patterns. They must continue unchanged; conversion is an additional administrator action that creates a subscription.
- **Alternatives considered**: Replace automations with subscriptions or create a separate rendering stack. Replacing automations breaks existing behavior; duplicating report rendering risks divergent escaping and result formatting.

### Public links and embeds

- **Decision**: Store revocable tile share records with high-entropy random tokens and persist token digests for lookup; return the share URL on creation. Store each subscription recipient's stable manage token encrypted (and indexed by a digest), because future deliveries must reproduce the same URL. Check expiry and current dashboard/report eligibility on every request. Embed requests additionally validate the request referrer against the site's configured `EmbeddableHost` records and use a restrictive frame policy for approved hosts.
- **Rationale**: This follows existing tokenized share patterns and Discourse's host validation. It meets the requirement that revoked, expired, or access-invalidated links do not return cached content.
- **Alternatives considered**: Use a permanent signed URL or treat the share token as permanent authorization. Neither supports immediate revocation and access changes.

### Shared result rendering and related-resource visibility

- **Decision**: Persist the raw query result and column metadata as the shared snapshot. Convert/enrich it for the requesting member, anonymous share/embed viewer, or subscription recipient at response/delivery time using the corresponding Guardian context. Related resources that the current viewer cannot see are omitted or rendered without a sensitive link.
- **Rationale**: Data Explorer's related user/topic/post/group rendering is Guardian-aware. Persisting one user's enriched representation as a shared result could leak private resources or produce links inappropriate for another recipient.
- **Alternatives considered**: Persist a result converted as an administrator or as the manager who created the tile. That would make cross-viewer visibility depend on a privileged or stale viewer context.

### Dashboard import/export

- **Decision**: Define a version 1 JSON document with explicit group-independent report definitions, layout, tile settings, and saved parameters. Preview and validate the complete document before writes, then import reports and replace tiles in one database transaction. Reuse a report only when name and SQL definition match exactly. Newly imported report definitions are available to the destination group through a dedicated service, but remain non-editable by non-administrators.
- **Rationale**: This directly supports cross-site portability and all-or-nothing import. Data Explorer's existing `.dcquery.json` export provides a local format precedent; service-level transactions are established in the repository.
- **Alternatives considered**: Apply tiles one at a time or let the manager edit imported SQL. Partial application violates FR-026; SQL editing violates FR-027.

### Group activity history

- **Decision**: Record dashboard changes through `GroupHistory`/`GroupActionLogger` with new action values for tile changes, manager changes, subscription changes, share/embed changes, and imports.
- **Rationale**: This is the existing group activity history mechanism and captures acting user and group context.
- **Alternatives considered**: A plugin-only audit table would not appear in Group > History; generic server logs are not user-visible history.

### Settings and framework boundaries

- **Decision**: Add plugin site settings for feature enablement (default false), tile limit (default 24), external recipient limit (default 10), and administrator-approved embed hosts using existing Discourse host records/configuration. Keep Rails JSON routes/controllers and existing plugin serializers rather than introducing JSON:API Kit changes.
- **Rationale**: The plugin already gates availability through its own settings; repository instructions require coordination with JSON:API Kit owners for framework changes, and this feature does not need such a change.
- **Alternatives considered**: Change core group APIs or add a separate configuration framework. Both add broad coupling without a feature need.

## Repository patterns examined

- Group reports: `plugins/discourse-data-explorer/config/routes.rb`, `app/controllers/discourse_data_explorer/query_controller.rb`, and the plugin's `assets/javascripts/discourse/{routes,controllers,templates}/group/reports*`.
- Query parameters and execution: `app/models/discourse_data_explorer/query.rb`, `lib/discourse_data_explorer/parameter.rb`, `query_runner.rb`, and `result_format_converter.rb`.
- Scheduled reporting: `plugin.rb`, `lib/discourse_data_explorer/report_generator.rb`, `result_to_markdown.rb`, and the existing automation specs.
- Host validation and group history: `app/models/embeddable_host.rb`, `app/controllers/embed_controller.rb`, `app/models/group_history.rb`, and `app/services/group_action_logger.rb`.
- Existing report JSON export: `QueryController#show` and the `.dcquery.json` response.

## Open implementation considerations resolved for this plan

- Results are shared across members, so query parameters that depend on a specific logged-in user are not suitable for a shared tile snapshot.
- Each external subscription recipient gets an independent manage token and pause/format settings; one recipient changing delivery does not mutate other recipients.
- Public share and embed retrieval is capability-based but remains subject to current group membership, manager, and report-share eligibility checks.
- The source constitution is unratified placeholder text. The plan therefore treats repository guidance (plugin ownership, authorization, site settings, migrations, test conventions, and existing framework patterns) as the applicable design constraints.
