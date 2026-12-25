# Audit administration and evidence contract

## Areas and authority

Admin → Audit links to `/admin/audit`. Org → Audit links to `/orgs/{org}/audit`. Prefix links with the installation sub-URL. Register these explicit routes in `routers/web/web.go` with Gitea's existing site-admin guard or signed-in organization assignment with `RequireOwner: true`. The latter recognizes Owners team members and site administrators. Resolve the organization by its route parameter on each request. A site administrator in the organization area sees that organization's view.

Keep compliance records outside legacy personal, repository and settings audit queries. The existing site and org settings use different paths, and repository administrators and individual users can access some legacy views. Test both route families, including installations at a sub-URL.

| Method and suffix | Audience | Request or result |
| --- | --- | --- |
| GET root | Both | HTML search form, matching events and continuation. |
| GET /export | Both | Same filtered selection streamed as a downloadable UTF-8 `application/x-ndjson` response. |
| GET, POST /stream | Both | Read or update the area's single destination, including enable or pause and credential rotation. Show a credential-configured indicator. Supply replacement credentials only on write. |
| POST /stream/test, GET /stream/health | Both | Policy-checked connection test and scoped current health. Include status, last success/failure, safe failure category and pending count. |
| GET, POST /retention | Site | Current age or replacement positive integer age in days. Default 180. |
| GET, POST /holds | Site | List holds or add one by organization ID, user ID or UTC interval, with optional future expiry. |
| POST /holds/{id}/release | Site | Release a hold prospectively. Preserve the creation and release evidence. |
| GET, POST /redaction | Site | Read or replace additional sensitive field names. Mandatory protections are always applied. |
| GET, POST /integrity | Site | Show coverage and change the verification setting. Preserve prior coverage and checkpoints. |
| POST /integrity/verify | Site | Compare history with protected evidence. Return verified ranges, authorized purges, uncovered intervals and the first unexplained discrepancy. Report an unavailable witness as indeterminate. |
| POST /service-accounts | Site | Set or clear the service-account designation of an existing user ID. |
| GET /metrics | Site | Show daily events, search/export usage, success and failure by destination, retained date range and distinct events under active holds. |

Use normal CSRF-protected forms for state changes and connection tests. Require a controlled reason code for changes (for example, incident response, policy review or credential rotation). Store the reason code in protected evidence alongside actor, scope, UTC time and safe before/after fields. Never echo a submitted secret on validation failure. Apply the same server-side checks before loading counts, status or form details as before returning rows. Use the application's sign-in flow for anonymous users and a uniform denial for unauthorized resources. Compliance reads of retained history, stream backlog status and prior verification results remain available to authorized administrators after capture stops.

## Selection and traversal

All filters combine with AND. Accept `from` inclusive and `until` exclusive as RFC 3339 timestamps, `actor` as a stable user ID, `action` as a registered action or recognized action family, `target` as a typed identifier (e.g. `repository:42`), and `scope` as `instance` or `org:<id>`. The instance scope filter selects instance-owned records. An omitted scope selects all authorized events in the chosen area. An org reader asking for any other scope receives a denial, including when the selection would be empty. The optional human-focused view uses the event-time classification. Default searches, exports and deliveries include all classes.

Use keyset traversal in descending committed evidence order. Freeze the committed high-water mark on the first page. Bind the opaque authenticated continuation to the area, effective filters, high-water mark and last position. Reapply current authority on each page and before each bounded export batch. Reject malformed cursors or mismatched filters, ranges and identifiers. Do not issue an unfiltered fallback query. Concurrent inserts do not move an existing traversal. Return only retained rows. Offer an export from the search page with the same cutoff and filters, starting at the beginning of that selection. Close a failed stream without appending an error document to its NDJSON.

## Event representation

The public event is versioned with `schema_version: 1`. Encode stable IDs as strings for lossless use by JSON clients. Every event has an immutable `id`, an RFC 3339 UTC `timestamp`, a registered `action` (e.g. `repository:visibility:update`), an `outcome` of `success`, `denied` or `failure`, and the following fields.

| Field | Semantics |
| --- | --- |
| actor, impersonator | Actor object with type (human, service_account, runner, system or unknown), stable ID where known and a safe event-time name where available. Impersonator is nullable. |
| credential, runner_id | Nullable credential kind and non-secret identifier, and nullable authenticated runner ID. Retain the task ID when the operation uses an Actions task credential. |
| target, scope | Target kind, ID and safe event-time name where known. Scope records the immutable organization ID or the instance boundary. Never infer historical ownership from the target's current owner. |
| origin, source_ip | Entry-point classification and trusted client IP. Use JSON null when there was no originating network request. |
| affected_user_ids | Stable identifiers of affected users in this scope. Used for user holds as well as actor identity. |
| parameters, changes | Action-specific allowlisted typed context and changed fields with before/after values. Recursively mask sensitive values and aliases with the literal string `***`; omit unclassified free text. |

Use this projection for search, export and both transports. Encode a complete event per line with a JSON encoder so embedded control characters round-trip. Scope each side of a cross-organization transfer as its own event with a distinct ID and only that side's safe references. The site view includes both. Event creation is internal to trusted operations. No web route accepts caller-supplied events or edits historical rows.
