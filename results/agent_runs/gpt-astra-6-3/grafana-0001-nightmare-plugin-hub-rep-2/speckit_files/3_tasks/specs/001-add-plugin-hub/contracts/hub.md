# Hub interfaces

## Browser API

Proposed JSON routes under `/api/plugin-hub` use Grafana authentication and request protections. Derive account from the authenticated context. Require entitled, enabled membership and active Hub except for admin activation. Scope all IDs before lookup. Return opaque cursor pagination for lists. Require Idempotency-Key for delivery commands and If-Match with current revision for state changes.

| Method and relative path | Authority | Input → output |
| --- | --- | --- |
| PUT /settings | Account admin | Active, internal IDs, allowed host subset, concurrency → safe settings and revision |
| GET /keys | Account admin | → fingerprints, purpose, state |
| POST /keys | Account admin | Generate, rotate with retention choice, retire by fingerprint or import authenticated public bundle → key status |
| GET /releases | Member | Search, publisher, cursor → upstream and private summaries, approval, signature class, source availability |
| GET /releases/{id} | Member | → summary, manifest inventory, signer, roots, permissions, backend privilege warning, predecessor and diff, safe template, approver and capabilities |
| POST /releases | plugins.catalog:submit | Multipart build or approved source locator, publisher, ID, version, manifest, signing request, roots and optional template → verified submission ID and review digest |
| POST /releases/{id}/decision | plugins.catalog:curate | Approve or revoke, digest and predecessor revision → recorded decision and rollout ID if applicable |
| PUT /stacks/{stack}/enrollment | Target plugins:install | Enabled and destination org → grant status |
| POST /stacks/{stack}/install | Target plugins:install | Release ID, org and optional explicit publisher switch acknowledgment → delivery ID |
| PUT or DELETE /stacks/{stack}/pins/{plugin} | Target plugins:install | Exact release ID on PUT → pending delivery or confirmed state. DELETE → unpinned state |
| GET /stacks/{stack}/installations | Target member | → active, pending, pinned, eligible, warnings and safe connection summary |
| GET /rollouts/{id} | Member with target visibility | → permitted stack progress, attempts, timestamps and safe reasons |
| POST /rollouts/{id}/retry | Target plugins:install | Failed stack ID → delivery ID |
| GET /usage | Account admin | Date range → local aggregate series and outstanding counts |

Return 200 for reads and completed changes, 201 for creation, 202 for queued work. Use 400 for malformed requests, 401 for missing identity, 403 for denied rights, 404 for unavailable or foreign resources, 409 for conflicts, 412 for stale revisions, 422 for invalid artifacts or configuration and 503 for unavailable dependencies. Errors contain stable code, safe remediation and correlation ID only.

Allowlist response fields. Template previews expose destination, auth mode, safe defaults and configured booleans only. Apply this rule to exports and ordinary data source views. Never include secrets in query strings, Redux actions, logs, traces or audit. Submit sensitive multipart fields directly via Grafana's authenticated client without caching request bodies.

## Stack and operator contract

Use deployment-authenticated service identities bound to one account and stack. Workers claim only their own jobs, receive immutable release references and a lease epoch, then request short-lived access to the intended template over authenticated encrypted transport. Recheck grant validity, target, activation, entitlement, pin and approval at commit. Serialize commit against revocation and pin writes. A lost response is reconciled by generation before retry. Report only epoch, generation, phase and safe reason. Reject stale reports.

Configure `[plugin_hub]` with `allowed_hosts` as comma-separated exact HTTPS hosts with optional port. Empty grants no extra origins. Custom-source mode disables external catalog, key refresh and telemetry. Require an internal account store and local trust bundle. Never fall back to public networking.

## UI

Offer member browsing even without plugin admin rights. Keep publisher visible in search, detail, approval and install confirmation. Display private results alongside a public outage notice. Review shows full first submission or changes and previous version. Show execution privileges and destination before one-click installation. Render queued progress separately from success, pin pending separately from confirmed, and per-stack recovery actions only when authorized.
