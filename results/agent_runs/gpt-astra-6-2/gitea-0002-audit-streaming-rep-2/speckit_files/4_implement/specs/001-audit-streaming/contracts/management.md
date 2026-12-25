# Audit management contract

## Routes and authority

Mount the following relative paths at `/api/v1/admin/audit` and `/api/v1/orgs/{org}/audit`. The site group requires a current site administrator. The organization group requires a current owner of the assigned organization or a site administrator. Apply Gitea's authenticated admin or organization token scope respectively, with read/write access matching the operation, and reject public-only tokens. Use session authorization and CSRF protection on web forms. Check authorization before looking up matching events, calculating counts, or returning destination or policy state.

| Relative path | Contract |
| --- | --- |
| GET /events | Return a JSON object with `events`, opaque `snapshot` and nullable `next_cursor`. Set `X-Total-Count` to the authorized filtered total. |
| GET /export | Send a downloadable UTF-8 `application/x-ndjson` attachment with one projected event per line and `X-Total-Count`. |
| GET /health | Report daily UTC volumes and query usage, scoped cleanup outcomes and hold coverage, effective retention, backlog, failures, successful deliveries, last success/recovery and last probe time/status. Separate an unconfigured destination, a healthy idle destination and a failing one. Restrict org aggregates to that organization's projection. |
| GET, PUT, DELETE /destination | Read, replace/configure or remove this scope's singleton configuration. Return only a sanitized receiver descriptor, transport, configuration version and credential-present indicator. Credential replacement uses a write-only input. Apply the queue and probe contract in [streaming.md](streaming.md). |
| POST /destination/probe | Run a policy-checked connectivity test against the saved configuration. Return a safe outcome code and UTC time. |

Register admin/org handlers in `routers/api/v1/`. Define JSON request and response structs in `modules/structs/`, register them under `routers/api/v1/swagger/`, and document successes and the shared default error response. Web handlers and API handlers call the same scoped services. An organization route always uses the organization's historical projection, including when the caller is a site admin. The full cross-organization record belongs to the site route. For transfers show the local repository reference, direction and local ownership change. Exclude the other organization's private identifiers, labels and changes. Apply the projection to predicates, aggregates and payloads so testing a private identifier cannot disclose a match.

## Filters and continuation

Use exact `actor_id`, `actor_type`, registered `action`, and paired `target_type`/`target_id`. Accept `from` (inclusive) and `until` (exclusive) as RFC 3339 timestamps and normalize to UTC. Combine supplied predicates with AND. Optional `scope` accepts `instance` (the site-wide view) or `org:<id>`. An omitted scope takes the route default. On an org route reject a different or broader selection with 403. On the site route an explicitly selected organization uses its projection. Malformed, conflicting, repeated or unknown filters return 400 before any rows or totals. A valid filter with no match returns an empty result.

Order by occurrence time descending, then committed append sequence descending. The first request captures the latest contiguous committed sequence. Every page restricts records to that high-water mark, even when a later arrival has an earlier timestamp. Use keyset comparison after the last pair and a bounded positive `limit` within the configured API page maximum. Issue opaque, integrity-protected continuation values bound to authenticated identity, route scope, canonical filter set and snapshot. Keep cross-tenant sequence numbers private. Validate all bindings and current permissions on reuse. A cursor determines the next page. Also support Gitea’s conventional positive `page` and `limit` for numbered access within the same snapshot and total order. Clients retain the returned snapshot across numbered requests. Reject simultaneous page and cursor inputs. Other list endpoints use page, limit and scoped totals. A snapshot supplied to export selects the whole matching set from the first row, irrespective of the page displayed. Without a snapshot, export starts a fresh search.

Read each export in bounded batches. Establish authorization, audit the privileged read, and fetch the first batch and count before sending headers. Freeze the upper bound before recording that read so it cannot appear in its own response. Detect authorized cleanup that invalidates a snapshot and ask the client to restart with 409 before output. Use a consistent database read view for the lifetime of a streaming request. On partial write or read failure, abort the stream and record a safe failure outcome. Clients reconcile complete lines against the total. Do not emit a diagnostic line as evidence.

## Site controls

All writes require a bounded, approved reason code. Use server-stamped actor, credential reference, endpoint scope and UTC time on requests, denials, approvals and effective outcomes. Never echo free-form input into evidence. All configuration writes carry their expected version to prevent lost updates.

| Site relative path | Inputs and response |
| --- | --- |
| GET, PUT /retention | Return the effective age in days. Accept a nonnegative integer. Zero gives indefinite retention. Any reduction in protection returns a pending decision. |
| GET, POST /holds | List active or historical holds. Create by stable org ID, user ID (actor or target), or nonempty UTC interval. Return the hold ID, acceptance time, status and previously purged coverage. An optional future expiry requires independent authorization before it can release the hold. |
| PATCH /holds/{id} | Extend, propose a shorter term, or request release. Apply an extension immediately. Preserve the active hold while a reduction is pending. |
| GET /decisions, POST /decisions/{id}/approve | Show recorded request, reason, proposed change, base version, effective time, actors and status. Atomically approve and apply exactly the requested version. A stale decision requires a new request. |
| GET, PUT /redaction | Read the mandatory and additional sensitive-field rules or replace additions. Reject attempts to override baseline masking. |
| GET, PUT /classification/{user_id} | Read or change service-account classification. Use the classification at occurrence for event filtering. |
| GET, PUT /coverage | Show collection and chaining periods and request a change. Ending collection or a verified period requires independent approval. |
| POST /verification, GET /verification/{id} | Start a site verification and return a report reference. Report intervals and trusted checkpoint, verified survivors, authorized expiry, gaps, edits, insertions, reorderings, truncation and unverifiable coverage. Report independent evidence unavailability explicitly. |

Return 200 for reads and PATCH edits, 201 for creation, 204 for immediately applied PUT or DELETE operations and 202 for pending decisions or running verification. Use 401 for missing authentication, 403 for unauthorized management or self-approval, 404 for resources hidden by existing routing, 409 for stale versions or conflicting state, 422 for invalid mutation fields and 503 for unavailable durable recording. Use existing Gitea error envelopes and safe message codes. Check both admins' current site roles before applying a reduction. Distinct tokens, sessions or impersonated identities of the same real administrator cannot authorize both steps. An administrator cannot submit audit rows or edit or delete individual events.

## Web surfaces

Admin → Audit opens scoped search, export and health alongside destination, retention, holds, decisions, redaction, classification and verification controls. Org → Audit exposes filtered search, export, its destination and health. Render coverage dates and unverifiable intervals distinctly from verified evidence. Show the actual actor, credential identifier, any delegated actor, target, outcome and safe changed fields together on the investigation view. Carry the filters and snapshot into Export and recheck permissions at download. Link to compliance views from the existing audit navigation on enablement. Preserve the existing legacy views and settings when disabled.

## Event representation

For example, a site view of a successful visibility change can return this projected JSON object. The change values are typed booleans. IDs remain stable after a rename or transfer.

```json
{"version":1,"event_id":"a563c50d-9f3a-42ed-a589-1f2f4abc5bea","time":"2026-12-25T11:20:00Z","action":"repository:visibility:update","outcome":"success","actor":{"type":"service_account","id":45},"credential":{"type":"access_token","id":3},"target":{"type":"repository","id":9},"scope":{"type":"organization","id":12},"origin":"api","ip_address":"192.0.2.4","changes":{"private":{"old":true,"new":false}}}
```

Use the registered Gitea action string. Encode an actual impersonator as `actor` and the effective principal as `delegated_actor`. Omit inapplicable credential, delegated identity and address fields. Distinguish system and unknown actors explicitly. `parameters` and `changes` accept only fields declared for that action. Apply the same typed envelope and field masking to each stream.
