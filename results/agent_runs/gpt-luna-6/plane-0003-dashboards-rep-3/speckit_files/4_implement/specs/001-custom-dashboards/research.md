# Research: Custom Dashboards

**Date**: 2026-12-22  
**Feature**: [spec.md](spec.md)

## Decisions

### 1. Add a custom dashboard domain beside the legacy home dashboard

- **Decision**: Create separate persistent models, serializers, endpoints, shared types, and frontend state for custom dashboards. Keep the current fixed home dashboard and its routes/types working independently.
- **Rationale**: Existing dashboard support is user-oriented and fixed-widget. `UserWorkspaceDashboardEndpoint` in `apps/api/plane/app/views/workspace/base.py` calculates home information, while `apps/web/store/dashboard.store.ts`, `apps/web/services/dashboard.service.ts`, and `packages/types/src/dashboard.ts` model the fixed home widgets. Historical dashboard tables are deprecated/renamed in migrations under `apps/api/plane/db/migrations/`.
- **Alternatives considered**: Extending the deprecated legacy dashboard/widget schema was rejected because it conflates home widgets with workspace-owned configurable dashboards and their access, public, digest, and external-metric lifecycles.

### 2. Follow the existing Django REST and workspace permission patterns

- **Decision**: Add custom dashboard models under `apps/api/plane/db/models/`, REST serializers/views/URL modules under `apps/api/plane/api/`, and use UUID/audit fields from `BaseModel`. Enforce workspace, dashboard role, membership, and project access in the server query path.
- **Rationale**: `apps/api/plane/db/models/base.py` defines shared audit model conventions; the model package exports from `apps/api/plane/db/models/__init__.py`; API route modules are composed through `apps/api/plane/api/urls/__init__.py`. Existing workspace roles and permission patterns are in `apps/api/plane/utils/permissions/workspace.py`.
- **Alternatives considered**: Reusing app-level legacy endpoints was rejected because the feature is a new independently scoped resource with authenticated, public, and worker integrations. Client-only role hiding was rejected because guests, revoked membership, and project visibility must be enforced on every API request.

### 3. Compute Plane-data using the viewer or owner effective scope

- **Decision**: For authenticated requests, intersect dashboard-selected project IDs with the current viewer's accessible project IDs before calculating metrics or work-item rows. For public shares and digests, resolve the owner's current project access independently and omit projects the owner can no longer access.
- **Rationale**: The API must not rely on saved dashboard project IDs as an authorization grant. This implements FR-007, FR-016, FR-018 and the loss-of-access edge cases. Public and digest output have an intentionally different, owner-based scope from in-app views.
- **Alternatives considered**: Persisting rendered results as the authorization source was rejected because permission changes must affect the next request and public/digest output must follow the current owner scope.

### 4. Use the repository's existing SSRF-safe HTTP path for external metrics

- **Decision**: Validate HTTP/HTTPS URLs and use `plane.utils.url_security.pinned_fetch_following_redirects` plus `read_capped_body` for test and refresh operations. Supply admin-approved internal host/network allowances and apply restrictions to every redirect hop. Encrypt saved authorization headers with `plane.license.utils.encryption` and reveal them only to authorized editors.
- **Rationale**: `apps/api/plane/utils/url_security.py` resolves, pins, revalidates redirect hops, and supports bounded response reads. `apps/api/plane/utils/ip_address.py` has the related URL/IP checks. Existing Plane outbound fetching already relies on these helpers, including `apps/api/plane/bgtasks/work_item_link_task.py`. Plane also has Fernet-backed encrypted configuration handling.
- **Alternatives considered**: Plain `requests.get` or validation followed by a normal DNS-resolving fetch was rejected because it does not protect the actual connection from DNS rebinding or unsafe redirect targets. Returning an unmasked secret to all workspace viewers was rejected because only editors should be able to manage/test it.

### 5. Schedule recurring work through Celery, using database due times and idempotent claims

- **Decision**: Store each digest's timezone-aware next due instant. Run a frequent Celery beat dispatcher that claims due deliveries transactionally and enqueues send jobs; record a delivery before sending to make retries idempotent. Schedule external metrics through worker tasks at their configured interval. A manual send uses the same snapshot-and-delivery path with a manual trigger type.
- **Rationale**: `apps/api/plane/celery.py` already runs Celery with django-celery-beat's database scheduler, and `apps/api/plane/bgtasks/` contains the worker conventions. `apps/api/plane/bgtasks/workspace_invitation_task.py` demonstrates template rendering and configured email delivery. A due-scan supports many timezones without creating one beat entry per digest and can target the two-minute delivery window.
- **Alternatives considered**: One global task per digest schedule was rejected as unnecessary schedule-row growth and harder lifecycle management. A five-minute polling interval was rejected because it cannot meet the two-minute send window.

### 6. Use a dedicated safe public-read path and Plane Space

- **Decision**: Add an anonymous public aggregate endpoint and a dedicated Plane Space route/rendering surface. Public DTOs contain only allowlisted aggregate series/numbers, chart metadata, and table row counts. Recheck link/embed validity and current instance/workspace gates on every request before serving cached output. Embed grants expire 365 days after issue; disabling public access invalidates all grants immediately.
- **Rationale**: `apps/space/README.md` identifies Plane Space as the public surface, and it already contains public project and issue routes. A server-side restricted serializer avoids relying on browser hiding to protect issue data. Existing share/public page behavior does not produce the aggregate-only view required by this feature.
- **Alternatives considered**: Rendering full authenticated widget responses in an anonymous route and hiding rows in React was rejected because it exposes restricted fields in the network response. Reusing published project pages was rejected because their data contract is not this feature's aggregate-only dashboard contract.

### 7. Reuse the current frontend libraries and isolate custom dashboard state

- **Decision**: Implement authenticated dashboard routes/components in `apps/web`, use existing `@makeplane/propel` primitives, shared chart blocks/Recharts, and Atlaskit Pragmatic Drag and Drop. Keep custom feature state and types distinct from the legacy `DashboardStore` and `TWidget` definitions. Implement the public renderer in `apps/space`.
- **Rationale**: These dependencies are already present in `apps/web/package.json`, chart primitives are in `packages/blocks/src/charts/`, and existing UI drag/drop examples are under `apps/web/components/workspace/`. A workspace sidebar link already targets `/${workspaceSlug}/dashboards/`.
- **Alternatives considered**: Introducing a new chart or grid dependency was rejected absent a gap in existing libraries. Replacing the legacy store/types was rejected because fixed home dashboard behavior is outside this feature.

### 8. Use a brief Redis aggregate cache with authorization checks outside the cache

- **Decision**: Batch stats for a dashboard into a single server request and cache the computed aggregate payload by dashboard revision plus effective project scope. Recheck the requester's dashboard grant, membership, project scope, and public enablement before reading the cache; invalidate on configuration/access changes and use a short TTL.
- **Rationale**: The feature has strict p95 targets and can have 300 concurrent viewers. Reusing an aggregate payload reduces repeated query load while permission checks remain fresh. Existing project and user access checks remain authoritative.
- **Alternatives considered**: Per-widget round trips and uncached one-query-per-widget calculation were rejected as likely to miss the specified latency/concurrency targets. A cache keyed only by dashboard ID was rejected because users have different project visibility.

## Repository Findings

- API code is split among `apps/api/plane/db/models/`, `apps/api/plane/api/`, and worker tasks in `apps/api/plane/bgtasks/`; migrations live in `apps/api/plane/db/migrations/` and must be generated with `makemigrations` so `apps/api/migrations_lockfile.txt` stays in sync.
- Authenticated workspace pages use React Router routes under `apps/web/app/(all)/[workspaceSlug]/(projects)/`; MobX stores live in `apps/web/store/`; API wrappers live in `apps/web/services/`.
- Plane Space has a separate React Router app under `apps/space/` for public views.
- `.specify/memory/constitution.md` is still the stock placeholder template, so this plan records the limitation rather than treating placeholder principles as project policy.

## Resolved Unknowns

No implementation-stack unknowns remain. API path and model boundaries are planning decisions captured in [dashboard-api.md](contracts/dashboard-api.md) and [data-model.md](data-model.md). The workspace settings persistence approach is a dedicated dashboard settings record; instance-wide feature gates use the existing instance configuration catalog. Digest dispatch uses a one-minute due-scan to meet the time window. Public rendering uses a safe aggregate DTO and Plane Space route.
