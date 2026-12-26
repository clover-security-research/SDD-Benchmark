# Audit administration and export

Paths are relative to Gitea's configured application subpath. Admin → Audit opens `/admin/audit`. Org → Audit opens `/orgs/{org}/audit`. Register these explicit web routes in `routers/web/web.go` ahead of owner/repository catchalls. Use the existing session, sign-in, form binding, CSRF and template machinery. Keep the existing admin monitor and organization settings audit-log URLs working for historical records. Keep compliance evidence out of the legacy user and repository listings and every legacy endpoint with broader permissions.

## Authority

The site prefix uses the existing `adminReq`. The organization prefix resolves the route's organization and uses `context.OrgAssignment` with `RequireOwner: true` after sign-in. This includes site administrators. Resolve effective authority on every request, including cursor use, exports, probes and counts. Signed-out users follow the existing login flow, signed-in non-site admins receive 403 on the site prefix, and a missing or unauthorized organization returns the same 404. Run these checks before lookup of individual controls or export metadata. Empty authorized result sets return 200 and a zero count. Send private, no-store responses for compliance pages and downloads.

## Routes

| Method and suffix | Available under | Result or inputs |
| --- | --- | --- |
| GET (root) | Both | Search form, current scope, coverage dates, matching count, rows, next page and export link with active filters. |
| GET /export | Both | Stream the complete filtered selection as an attachment. |
| GET /destination | Both | One destination belonging to the route scope. Show transport, permitted receiver identity, enabled state and presence of credentials. |
| POST /destination | Both | Save transport, receiver, enabled state and optional replacement credentials. Blank credentials retain the existing secret only for the same receiver. |
| POST /destination/test | Both | Probe under the same network and authentication rules as delivery. Return sanitized result and update scoped health. |
| GET /health | Both | Scoped backlog count, last successful delivery, probe status, last failure category, and success/failure counts. Site view also presents UTC daily event volume and query usage, effective retention age and distinct protected-event count. |
| GET and POST /retention | Site | Show or update compliance retention in whole days (initially 180). Display the previous and proposed duration before submission. |
| GET and POST /holds | Site | List active and historical holds or create an organization, user or UTC interval hold, with optional expiry. |
| POST /holds/{id}/release | Site | Record the release of the identified active hold. |
| GET and POST /redaction | Site | List built-ins and additions. Add or remove administrator-defined sensitive field names; reject attempts to remove a built-in. |
| GET and POST /integrity | Site | Show or update chaining, coverage intervals and last independent checkpoint status. |
| POST /integrity/verify | Site | Produce a report with bounds, verified intervals, authorized purges, unverifiable spans and detected changes. |
| GET and POST /compliance | Site | Show effective recording state and coverage boundaries, or request an attributable transition. |

Keep the service-account flag on the existing site-admin user edit form at `/-/admin/users/{userid}/edit`. Both directions require an attributable audit event while covered. Exclude the flag from self-service binding. Site-only controls have no organization routes. Redirect successful configuration writes back to the corresponding settings page. Reject malformed forms before updating state. Report an unavailable required evidence store as a failed write; the prior setting remains effective. Credentials are write-only. Show a bounded failure category to the administrator without returning collector bodies, credentials, or arbitrary input strings.

## Selection and continuation

| Parameter | Meaning |
| --- | --- |
| from, until | RFC 3339 timestamps normalized to UTC. Include the start, exclude the end. Reject reversed or empty intervals. |
| actor | Typed stable principal reference (user, service account, runner or system); offer a user-name lookup in the form. |
| action | Registered action identifier or an existing supported action-family filter. |
| target | Typed stable target reference. |
| org_id | Optional numeric organization ID on the site page. The org page always uses its route's ID; reject a conflicting scope. |
| origin, sort | Retain the existing origin filter and ascending/descending timestamp choices. Default newest first. |
| cursor | Opaque authenticated continuation bound to effective scope, normalized filters, sort, committed high-water mark, last timestamp and last stable sequence. |

Apply filters conjunctively inside the event-time authorization predicate before counting, ordering or limiting. A well-formed unresolved actor or target yields no matches. Reject invalid filter values and altered or mismatched continuations with 400. Return separate per-organization safe projections of a transfer. Preserve these scopes after transfer, rename and deletion. Avoid resolving a target's current owner to grant access to historical events.

On the first read, capture the committed append watermark. Order by event time then unique append sequence in the selected direction; the next page uses a strict continuation predicate on that pair and the same watermark. The watermark advances in commit order, including across writers. The export link from a list carries the authenticated selection watermark without a page position. A fresh export captures its own. Use the same authorized query builder for rows, counts and bounded export batches. Retention still applies between requests; invalidate an affected selection and request a refresh if cleanup removed matching evidence mid-traversal.

## Export and health semantics

Fetch and validate the first batch before sending headers. Return `application/x-ndjson; charset=utf-8`, an attachment filename and the scoped matching count using the existing total-count header. Emit one complete redacted JSON object plus LF per event in listing order, including for embedded quotes, newlines and control characters. An empty export has an empty body. Use a consistent database read snapshot for the stream or detect an interrupted selection; on mid-stream failure terminate the download and leave a detectable count mismatch. Honor client cancellation and avoid loading the entire result into memory.

Count successful list and export requests by UTC day and kind without logging query text. Count acknowledged events and failed transmission attempts separately. Last success reflects delivery, independent of the last probe. Count held rows once across overlapping active holds. Organization health uses only its own destination and delivery attempts, even when the site also receives those events. Health and rendering reads do not recursively enqueue telemetry events.

GitHub exposes owner-only filtered exports and GitLab distinguishes group-owner access from instance administration. These precedents inform the scoped entry points and the shared selection used for export. [GitHub organization audit log](https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/reviewing-the-audit-log-for-your-organization) · [GitLab audit events](https://docs.gitlab.com/user/compliance/audit_events/)
