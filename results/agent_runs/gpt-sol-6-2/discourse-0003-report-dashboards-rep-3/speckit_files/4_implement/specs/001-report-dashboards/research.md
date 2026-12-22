# Research — Report dashboards

Paths under `plugins/discourse-data-explorer/` refer to the existing plugin unless otherwise noted.

## Feature boundary and management

**Decision** — Extend the plugin's group Reports routes and server engine. Use the existing Query and QueryGroup records, check current group membership and owner status, and store delegation separately. Require both Data Explorer and its new dashboard setting to be enabled. Admins use the same group-scoped screens with explicit admin authority. Group report sharing remains an independent check even for admins operating on tiles.

**Rationale** — `config/routes.rb`, `group-reports-route-map.js` and `query_controller.rb` already separate group runs from admin authoring. There is no need for a core JSON:API Kit change or a second report catalog.

**Alternatives considered** — Extending the core admin dashboard would conflate staff reports with group reporting. Granting group ownership for delegation would grant unrelated permissions.

## Stored results and disclosure

**Decision** — Execute with the current tile editor using the existing typed QueryRunner path and parameter pipeline. Persist bounded, typed rows with internal column metadata and no hydrated cards. Keep an execution signature that covers report definition, normalized parameters and executor context. Use a shared server-side publication service to verify current grants and project the same authorized data for HTML, JSON, charts, CSV and delivery. Resolve typed record references in batches with the actual viewer's Guardian. Drop rows with inaccessible or missing protected references before aggregation and rendering. External surfaces use guest-level reference visibility even when the manager can see more.

**Rationale** — `query_runner.rb` and `result_format_converter.rb` separate typed results from the current-user JSON cache. `data_explorer.rb` recognizes related records but filtering card metadata alone leaves raw data in the result. Arbitrary SQL aliases, joins and aggregates cannot reliably reveal the source audience of every scalar.

**Alternatives considered** — Reusing the editor's cached JSON or hiding rich cards in the client would retain unauthorized values in other surfaces. Running the query per viewer would violate stored-read and refresh limits.

**Decision** — Treat the admin's group share as approval of the report's scalar output for that group. Require an explicit admin-authored report publication policy for scalar output to leave the group, covering public links, embeds and external email, with manager/admin grants still required for each surface. Bind approval to the report definition and re-evaluate it on use. Validate allowed parameter domains and output schema, and deny external output for unsatisfied policy or missing provenance for protected-derived values. For identity-sensitive queries, deny shared snapshots unless their admin-approved parameter and output policy establishes that results are safe for the destination audience.

**Rationale** — The spec assumes an approved result for the intended audience. Group share and outward publication have different audiences. Report editing must invalidate outdated approvals and snapshots while keeping grant identities.

**Alternatives considered** — Treating a share link as approval of unknown scalar data would bypass admin control of report distribution. Parsing arbitrary SQL as proof of safe publication is unreliable.

## Jobs, recurrence and recipient links

**Decision** — Use plugin scheduled jobs and regular workers. A fair 15-minute scan claims at most 200 oldest-due tiles per site. Explicit refreshes and delivery-dependent refreshes coalesce by tile/signature. A 5-minute dispatcher claims due recipient occurrences using a unique occurrence key and a durable retry record. Wait for required refresh attempts to finish or time out before final selection. Use local calendar slots, a named timezone and a stored UTC due time, with one occurrence per local slot through DST.

**Rationale** — The engine already eagerly loads scheduled jobs. Discourse job retries and overlapping scans need durable claims. Existing automation's `ReportGenerator` provides PM and attachment patterns but runs queries inline, so dashboard delivery needs a snapshot-based path.

**Alternatives considered** — A scheduled job per subscription scales poorly. A single group message would share recipient-specific links and could expose a wider projection.

**Decision** — Use one high-entropy stable bearer credential per recipient, with digest lookup and recoverable encrypted storage for outbound link generation. Put it in the URL path and keep GET read-only. State changes require same-origin CSRF-protected submissions and live subscription/recipient authorization. Use equivalent secure storage for share links when they need to be copied again.

**Rationale** — Delivery and bookmarked management pages require the same credential across sends. A read-only landing tolerates link checkers and ordinary mail-link rewriting.

**Alternatives considered** — Record IDs are guessable, expiring one-time links would break bookmarks, and GET mutations would allow automated prefetch to alter delivery.

## Embeds, portability and rollout

**Decision** — Use the existing `EmbeddableHost` allowlist, check iframe request context and parent referrer on every request, and emit a route-specific CSP frame-ancestors policy limited to approved origins. Fail closed when the browser omits required parent context. Serve minimal HTML with inline projected data, no credential or separate anonymous result API. Accept only light or dark. Recognize a signed-in member when browser session context permits.

**Rationale** — `app/controllers/embed_controller.rb` and `app/models/embeddable_host.rb` provide the site's host policy. A browser-enforced ancestor policy and a request check address different disclosure paths.

**Alternatives considered** — Trusting a URL supplied in an iframe query string is insufficient. Reusing a public share link would make host-based revocation ineffective.

**Decision** — Resolve v1 exports by exact report name and a versioned canonical SQL/parameter-definition fingerprint, independent of database IDs. Preserve the report's parameter definitions and reject values that cannot be resolved or validated on the destination. Admin-only full definitions go through existing query creation and sharing services, inside the replacement transaction. Use a preview revision and revalidate under lock at confirmation.

**Rationale** — Query, sharing services and parameter definitions already belong to this plugin. A manager can transfer layout while leaving report approval with destination admins.

**Alternatives considered** — Local IDs do not travel. Matching by name alone can bind a different definition. Creating reports during preview would leave side effects after a failed or abandoned import.

**Decision** — Default the setting off. Record successful authenticated dashboard and tile impressions, distinguish manual report runs from scheduled refreshes, and use weekly group aggregates and four-week rollout comparisons. Track admin hours via the existing operational baseline process.

**Rationale** — The result read path must remain bounded and the rollout criteria require defined denominators. Historical changes in admin effort require a pre-rollout baseline.

**Alternatives considered** — Counting refresh jobs as manual runs would distort adoption measurements. Using delivery events as dashboard impressions would overcount usage.

## Implementation details resolved during review

- Reuse query casting with stricter dashboard checks for missing fields, booleans, lists and nulls. Preserve plugin query lookup conventions, including supported bundled IDs. Use the SQL/parameter signature rather than timestamps or manual-run statistics for snapshot validity.
- Honor the saved chart type using the plugin's chart helpers. Number needs one finite numeric cell. Validate data shape after projection and expose an accessible incompatible state without silently switching the saved visualization.
- The existing Group > Manage > Logs screen uses `GroupHistory`, `GroupActionLogger` and `BasicGroupHistorySerializer`. Add narrow core event and locale support if needed to surface dashboard activity there.
- Embed host controls govern browser framing. Referrer and fetch metadata are browser admission signals and can be forged by a direct HTTP client. A credential-free server response cannot prove intranet membership. Require public-safe output even for embeds, enforce frame-ancestors regardless of generic embedding settings, and document the required referrer policy.
- Use a recipient-scoped private PM attachment or protected download through Discourse upload authorization. Use Action Mailer and `Email::Sender` for MIME attachments and email logs. Retry known pre-transport failures. Treat ambiguous SMTP outcomes as unknown and suppress automatic duplicate sends.
