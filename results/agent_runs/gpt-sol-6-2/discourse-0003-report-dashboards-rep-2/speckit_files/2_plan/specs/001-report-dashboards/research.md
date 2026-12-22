# Research: Report Dashboards

## Ownership and audience

**Decision.** Keep the feature in bundled Data Explorer. Use destination QueryGroup authorization for every tile, a separate admin-managed external permission on that association, and a group-scoped manager designation. Group ownership and admin status confer management dynamically. Preserve the existing list and manual run endpoints.

**Rationale.** Existing group report routes and query sharing already identify reports available to a group. A manager’s personal report access through other groups can inform discovery without broadening the target audience. A single plugin policy can centralize live checks for all entry points.

**Alternatives considered.** Broadening existing query shares would conflate internal and external access. Moving dashboards into the core admin dashboard would put a group feature in a staff interface.

## Execution and presentation

**Decision.** Reuse Data Explorer parameter parsing and read-only runner with the last saving manager as execution principal. Persist one bounded raw snapshot per tile, keyed to the current execution inputs and query revision. Resolve typed entity decorations under the consumer’s Guardian at render time. For anonymous consumers and external email, suppress restricted typed cells and omit privileged decorations. Treat query-produced free-text and scalar data as part of the admin-approved report output.

**Rationale.** A viewer request can retrieve a batch of snapshots without running SQL or receiving the saver’s serialized entity metadata. A durable snapshot supports background work and survives temporary refresh failures.

**Alternatives considered.** Reusing the ordinary result cache as the source of truth would couple freshness and lifecycle to manual runs and cache eviction. Storing fully rendered results would bind disclosure decisions to the execution principal.

## Refresh and delivery

**Decision.** Use Sidekiq scheduled dispatch and persisted claim state. Sweep refresh due times frequently, maintaining a 15-minute target per tile. Apply the 200-start hosted quota per site per 15 minutes to scheduled, stale-delivery and manual work together. Use persisted per-recipient due times calculated from IANA timezones, fixed monthly day 1, and a unique occurrence key. Use a 15-minute stale threshold and a five-minute delivery grace period to allow a background refresh, then use any still-eligible last good result. Send Table rows up to 100 per tile. CSV contains the bounded snapshot rows.

**Rationale.** Claiming before enqueueing, lease recovery and execution-time rechecks support multiple workers and feature disablement. Recipient-specific due times let time overrides keep the parent recurrence and timezone. Bound the waiting period so an overloaded or failing refresh can’t stall a subscription indefinitely.

**Alternatives considered.** One cron job per recipient complicates edits, DST and retries. Running the report in the delivery worker bypasses the shared refresh budget.

## External grants and embed context

**Decision.** Use independent high-entropy bearer tokens for individual shares and recipient management. Persist digests for lookup and keep the recipient token encrypted at rest for reusing its URL in later deliveries. Require an iframe Fetch Metadata destination, an actual browser Referer that matches existing Embedding host/path policy, and a response CSP restricting ancestors to the validated origin. Use an iframe snippet with explicit referrer policy and allowlisted light/dark values.

**Rationale.** Recipient GET pages can be opened by mail scanners without changing state. Per-tile sharing and manager provenance can be revoked independently. Browser enforcement and request evidence address different parts of anonymous embedding. Referer and Fetch Metadata are browser context signals and do not authenticate arbitrary HTTP clients, so embedded output must carry explicit external publication approval.

**Alternatives considered.** A signed tile ID alone provides no approved framing context. Origin-only CSP cannot enforce a page path.

## Portability and revocation

**Decision.** Use a versioned JSON document and deterministic report-definition digest over SQL and execution-relevant options, excluding site-local IDs. Use immutable original creator and last saver as separate provenance fields and recheck both. Persist revocation of due external grants on qualifying authority or policy changes. Confirm import by submitting the same validated file and the previewed dashboard version, then revalidate under the replacement transaction.

**Rationale.** Exact digest matching disambiguates same-name reports while keeping manager exports free of SQL. An atomic replacement keeps old state intact on error and lets dashboard-level subscriptions continue against the new layout.

**Alternatives considered.** Name-only matching can silently bind a tile to different SQL. Cross-site numeric IDs are unreliable. Reusing prior tile IDs would preserve obsolete external grants.

## Repository integration details

- Dashboard access must explicitly look up an active destination `QueryGroup`. The existing Guardian helper in `plugins/discourse-data-explorer/plugin.rb` grants admins a bypass for ordinary reports.
- Reuse `Query#cast_params`, `Parameter` and the typed runner path, with explicit requiredness and canonical type validation. Inject reserved internal parameters through the runner. Keep SQL execution outside dashboard write transactions. Do not use the admin dashboard provider, which can run queries on a cache miss.
- Reuse classification and result components from Data Explorer. Adapt relation resolution to neutral stored rows, batch lookups by entity kind and filter cells as well as decorations with the audience policy.
- Model recurring dispatch on `app/jobs/scheduled/bookmark_reminder_notifications.rb`. Use system `PostCreator` for PMs, and a plugin mailer with `Email::Sender` for one external address per message. The existing automation's `ReportGenerator` executes SQL and remains on its independent path.
- Use `EmbeddableHost.record_for_url` and build a response CSP preserving normal directives, including when site-wide CSP is disabled. Override framing headers only after successful authorization.
- Extend `GroupActionLogger` and `GroupHistory` using a minimal generic plugin action registration surface if required by the fixed action enum. Ensure translated action labels and existing history filters work. Exclude bearer credentials, SQL, parameters, result data and addresses from history metadata.
