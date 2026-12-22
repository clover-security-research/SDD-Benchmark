# Research — Report Dashboards

## Group access and UI

**Decision** — Extend the plugin's group Reports index with Dashboard and List, defaulting to Dashboard for eligible readers when enabled. Reuse QueryGroup grants, GroupUser membership/ownership and an appointed manager record. Cross-group picker entries which lack the destination grant may explain the admin action required. A tile can be saved when that grant exists. Use the existing effective membership semantics for reads and require an actual owner or current appointed member for management. Reuse the existing admin grant operations for authorization.

**Rationale** — The engine already registers the group report pages, and the manual run path already has its own permission and parameter flow. Destination authorization and manager authority apply independently.

**Alternatives considered** — A separate dashboard plugin or reusing admin dashboard report records would duplicate the group workflow or apply the wrong ownership model.

## Execution and audience

**Decision** — Reuse DataExplorer's read-only query runner and Parameter parser with the most recent editor. Pin parameter validation to the current SQL declarations and use admin-owned allowed-value metadata where the existing parser lacks it. Require group-wide suitability for shared tiles, reject internal viewer-dependent declarations such as current_user_id for dashboards, and require explicit report/destination approval for external raw results and separately for non-admin definition export. Use a typed, bounded snapshot and project it at read time for the viewer, recipient or anonymous audience. Remove unauthorized related IDs and their rendered values as well as cards from all formats. Require admin review for disclosure via arbitrary SQL fields. Store a definition fingerprint and tile configuration revision and compare them before publishing and reading.

**Rationale** — The existing Redis cache is user-scoped and unsuitable for a durable dashboard snapshot. The existing result downloader executes SQL. Guardian can protect known object references, while arbitrary SQL output needs a grant scoped to the intended audience.

**Alternatives considered** — Executor-rendered JSON exposes the editor's permissions to recipients. Running SQL per viewer violates dashboard read semantics. A separate query engine would duplicate parameter binding and execution safeguards.

## Refresh and delivery

**Decision** — Use site-local scheduled dispatchers and bounded per-tile workers. Order by last attempt with never-attempted tiles first so failures cannot starve later tiles. Keep one active execution per tile revision. Use independent recipient state and one durable claim per occurrence, with timezone-aware local-date computation and a stable email Message-ID. Check existing logs on retry, use a durable PM reference, and record ambiguous email attempts for reconciliation.

**Rationale** — Existing jobs provide site context, and Email::Sender and system-user PM creation preserve current delivery histories. A successful empty result has its own refresh timestamp. Failed stale results cannot be included in sends requiring fresh data.

**Alternatives considered** — Reusing the recurring-report automation would bind dashboard sends to its executor and schedule. Replaying an SMTP attempt with unknown acceptance can duplicate mail.

## Public links, recipient links and embedding

**Decision** — Use scoped high-entropy bearer links with stored digests for shares and recipient management. GET is safe to revisit through scanners. Invitation confirmation requires an explicit POST. For embeds, use a data-free iframe shell and enforced CSP frame-ancestors derived from live HTTPS EmbeddableHost origins. Require a direct top-level approved parent, approved page path where configured, and short-lived single-use host proof bound to a Discourse challenge, tile and origin. The approved intranet server signs proof issued to its authorized same-origin page. Bind the challenge to the live iframe session and validate exact-origin postMessage messages, iframe evidence and current policy before returning data. Serve data only through this framed exchange and use restrictive caching and referrer headers.

**Rationale** — CSP checks every ancestor in supporting browsers. Origin messages and the top-level parent check constrain the browser exchange. Server-authenticated proof supplies a trust signal for raw HTTP requests because request headers alone cannot attest framing. The snippet contains a public tile locator. An approved host must install the proof integration and keep its private key server-side. Discourse admin configuration binds public keys to existing allowlist entries.

**Alternatives considered** — A bare iframe with Referer/Fetch Metadata can be imitated by an HTTP client. A permanent URL token would make a copied snippet a reusable credential. Deny nested frames in v1 to avoid relying on an unverifiable chain of parent paths.

## Transfer and concurrency

**Decision** — Version 1 uses portable file-local report references. Eligible existing reports match by exact name and SQL, or by an exact SQL fingerprint when definitions are omitted. Preview reports errors per tile and returns a short-lived actor/group-bound confirmation bound to the file, current dashboard revision and any admin opt-ins. Confirm repeats all checks under transaction and creates new tile identities.

**Rationale** — IDs differ across sites and a preview may go stale. Replacing tile identities retires old links and tile deliveries while preserving group-level subscriptions.

**Alternatives considered** — Name-only matching can bind a different query. Partially applying eligible tiles violates replacement atomicity. Automatic grants from file content violate the admin boundary.
