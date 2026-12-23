# Research: Custom Workspace Dashboards

## Existing dashboard and route architecture

**Decision**: Add a workspace custom-dashboard resource, routes, and UI in the existing Django API and `apps/web`; reuse the current dashboard store/service patterns for compatible data fetching, but keep the existing home-dashboard preference endpoint and response semantics separate.

**Rationale**: This repository's web app already has a `DashboardStore` and `DashboardService`, and the API has workspace home-dashboard endpoints and analytics endpoints. They support the app's existing home widgets and analytics; they do not model dashboard ownership, sharing, 12-column layout, collaborators, digests, or public access. A separate domain avoids changing existing home behavior while reusing service, store, routing, permission, and chart conventions.

**Alternatives considered**: Replace or extend home-dashboard preferences as the custom-dashboard store; rejected because per-user home preferences do not represent shared, owned workspace objects and would couple two different access models. Create a new backend service; rejected because Django already owns workspace, project, issue, and analytics data and has the required persistence and task infrastructure.

## Plane-data authorization and aggregation

**Decision**: Resolve the dashboard viewer's active project access on every data request, then intersect it with the widget's configured project IDs before querying. Restrict the widget project picker to projects accessible to the dashboard owner. Use a shared aggregation service for interactive views, CSV, digests, cache refreshes, and public snapshots, with explicit result modes for viewer-scoped rows and owner-scoped aggregates.

**Rationale**: Workspace membership alone is insufficient for guests and project-limited users. Computing the intersection server-side on every request handles changed membership on the next request and prevents client filters or cached data from broadening access. Shared query semantics reduce drift between normal views, exports, and scheduled rendering.

**Alternatives considered**: Trust project IDs in the client or rely on dashboard access only; rejected because dashboard access must not grant project access. Cache raw results by dashboard/widget only; rejected because viewers may have different project scopes. Prefer cache keys containing the normalized effective project set and configuration; always perform current access checks before serving a hit.

## Layout and visualization

**Decision**: Store 12-column grid coordinates (`x`, `y`, `w`, `h`) with each widget and render with CSS Grid plus the repository's `@atlaskit/pragmatic-drag-and-drop` interactions. Use Recharts for number trend/sparkline and Bar, Line, and Pie/Donut visuals; use the existing TanStack table dependency for table widgets.

**Rationale**: The web app already depends on Recharts, pragmatic drag-and-drop, and TanStack Table. The `apps/web` package does not depend on a grid-layout or chart-export package. A compact CSS Grid implementation avoids adding a second drag system and stores explicit 12-column coordinates; server validation remains authoritative for bounds, overlap policy, and widget count.

**Alternatives considered**: Add a new grid-layout library; rejected absent an existing package convention and because the interaction can use existing dependencies. Add a charting package; rejected because Recharts is already used in the application. Allow layout data to be client-only; rejected because shared editors and viewers need the same persisted arrangement.

## Refresh and cache strategy

**Decision**: Use Redis for short-lived aggregate-result caching with keys that include widget configuration, effective project scope, filter inputs, and an owner/viewer scope identifier. Record `last_viewed_at` per dashboard/viewer. Run a Celery beat dispatcher every minute: enqueue due external metric fetches according to their 5/15/60-minute intervals and refresh saved-default Plane data for dashboard/viewer scopes opened in the preceding seven days at least every ten minutes. Each refresh re-resolves current membership before computing results; inactive/revoked viewers are skipped. Persist last-view/refresh metadata in PostgreSQL. Presentation mode requests refresh every five minutes, subject to the same server-side authorization and cache rules.

**Rationale**: Redis and Celery are already part of this backend. The spec requires refresh even when no viewer is the first request after expiry, so request-triggered lazy refresh alone is inadequate. Per-viewer last-view markers let a periodic task find active dashboard/access scopes without scanning historical data; a one-minute dispatcher can honor the shortest five-minute external metric interval and leave room for the two-minute digest delivery target. Refresh workers recompute the current effective project set rather than trusting a stale scope record. Cache keys isolate viewer-scoped project access; public/digest rendering uses a separate owner scope and aggregate-only data.

**Alternatives considered**: Calculate all widgets synchronously on every page view; rejected because it risks the stated p95 under concurrent 12-widget use. Refresh only on a viewer request; rejected because FR-024 requires background freshness for recently viewed dashboards. Share one dashboard cache across all viewers; rejected because it can leak project-specific results.

## External metric source security

**Decision**: Fetch external sources only in Celery tasks via `plane.utils.url_security.pinned_fetch_following_redirects`, with explicit ten-second timeout, streaming body cap at 1 MB, five-hop redirect ceiling, JSON content validation, and JSON-path numeric validation. Apply the same checks to editor test requests. Admin-configured CIDR allowlists map to `ipaddress.ip_network` entries passed to the existing pinned client. Reject localhost explicitly. Encrypt request-header credentials with the existing `plane.license.utils.encryption` Fernet helpers and never return them in viewer/public/digest serializers.

**Rationale**: The repository already pins connections to validated DNS results, checks each redirect, supports operator-trusted hosts/IP networks, and caps streamed reads. Reusing that code avoids introducing a parallel SSRF policy. Existing instance configuration secrets use Fernet encryption derived from Django's `SECRET_KEY`; this matches the application's current storage approach. Endpoint status/body excerpts remain editor-only and capped at 4 KB.

**Alternatives considered**: Use ordinary `requests.get` with URL validation before the request; rejected because a second DNS lookup can permit rebinding and redirects can change the destination. Follow redirects automatically; rejected because each hop must be revalidated. Persist request headers in clear text; rejected because the spec treats them as credentials.

## Digests and scheduled delivery

**Decision**: Store digest schedules and per-recipient delivery preferences in PostgreSQL. Run schedule dispatch with Celery beat, then queue one Celery delivery per recipient. Render the same owner-scoped widget snapshot for every recipient, generate a light-theme PNG image per widget with Pillow, attach CSVs for table widgets, and issue an individual high-entropy unsubscribe token stored as a one-way hash. Add Pillow to `apps/api/pyproject.toml` and update `uv.lock` during implementation.

**Rationale**: Celery beat, background tasks, Django email helpers, and existing HTML email patterns are already present. No image renderer is currently pinned in `apps/api/uv.lock`; Pillow is a focused raster dependency that can draw the supported chart primitives and number/table summaries without introducing a browser runtime. One delivery per recipient enforces independent unsubscribe behavior and the owner-scoped render produces the same data regardless of recipient project access. Raster PNGs are selected for broad email-client compatibility; chart data and imagery are generated by a server-side renderer so scheduled delivery does not depend on an editor's browser session.

**Alternatives considered**: Render the digest in a viewer's browser; rejected because scheduled emails must render while no user is online. Add a headless browser; rejected because it would add a larger runtime and browser lifecycle to the backend for simple widget images. Send a single message with all recipients; rejected because each recipient must unsubscribe independently. Use public dashboard links as the email content; rejected because the digest must include widget images, inline numbers, and table CSVs.

## Public links and embeds

**Decision**: Generate cryptographically random public-link and embed bearer tokens, store only token hashes, and resolve them only when the dashboard's public access is enabled and applicable workspace/instance flags allow it. Rotation replaces the active public-link hash; disabling public access invalidates all public reads immediately. Store embed issue/expiry timestamps and enforce the 365-day limit. Return aggregate-only serializers with no work-item row payloads.

**Rationale**: High-entropy opaque bearer tokens are appropriate for unauthenticated access, while storing hashes limits exposure from a database read. Resolving the token and live settings on each request ensures disable/rotation takes effect on the next request. A distinct public serializer and aggregate-only query mode make content omissions explicit.

**Alternatives considered**: Reuse the signed-in dashboard API and hide fields in the client; rejected because public visitors can inspect API responses and hidden controls are not authorization. Cache public data without checking the current share state; rejected because disable/rotation must invalidate access on the next request.

## API contract documentation

**Decision**: Define the feature's REST surface in `contracts/dashboard-api.md` and annotate implemented endpoints with the repository's drf-spectacular schema conventions.

**Rationale**: The API is part of an existing Django REST service and already uses drf-spectacular. A concise endpoint contract is useful during planning; generated OpenAPI annotations remain the source integrated with the repository's API schema when implementation begins.

**Alternatives considered**: Omit contracts because the API is internal to Plane; rejected because dashboard routes are consumed by the web app and unauthenticated public/embed clients, and request/response privacy boundaries need to be explicit.

## Dashboard activity and audit history

**Decision**: Persist append-only dashboard audit events for the actions named in FR-025 and expose them through the workspace activity/audit surface. Each event records dashboard ID/name, actor, action, and timestamp; it omits bearer tokens, external headers, and widget result data.

**Rationale**: Existing activity data is centered on project work-item events and no general workspace audit model for these configuration actions was found. A feature event model gives the required history durable semantics and can be surfaced through workspace activity without misrepresenting issue activity. Write events in the same transaction as each mutation where possible.

**Alternatives considered**: Log to application text logs only; rejected because operators and workspace users need durable, queryable activity history. Treat work-item activity as a generic workspace audit stream; rejected because the repository's current activity endpoints/models are work-item/user activity oriented.
