# Research: Custom Workspace Dashboards

## Existing repository patterns

### Backend and persistence

- **Decision**: Add the domain to the existing Django REST API (`plane.db.models`, `plane.app.views`, `plane.app.serializers`, and `plane.app.urls`) and create schema changes through Django migrations.
- **Rationale**: Workspace analytics and home-dashboard endpoints already use this routing surface; `BaseModel` supplies UUID identity and audit fields. Celery, Redis, and `django_celery_beat` are configured already.
- **Alternatives considered**: A new Django app would add registration and migration boundaries for one feature; placing custom dashboard records in frontend state would not support sharing, public access, or scheduled delivery.
- **Repository references**: `apps/api/plane/db/models/base.py`, `apps/api/plane/app/urls/analytic.py`, `apps/api/plane/app/views/analytic/base.py`, `apps/api/plane/celery.py`, `apps/api/plane/bgtasks/`.

### Web application and visualization

- **Decision**: Add custom-dashboard routes, components, service, MobX store, hook, and shared types/constants while leaving home-dashboard types and endpoints intact. Reuse existing chart and table primitives, and Atlaskit Pragmatic Drag and Drop for widget ordering; implement the 12-column resize/layout behavior in the feature component.
- **Rationale**: Existing `TWidget` and `DashboardStore` represent fixed home widgets and cannot express custom configuration or layout. Analytics already supplies charts, tables, export helpers, and Plane UI integration.
- **Alternatives considered**: Extending the legacy home-dashboard types would couple independent concepts and risk breaking the current home experience; adding a new chart or drag-and-drop library duplicates installed dependencies.
- **Repository references**: `apps/web/services/dashboard.service.ts`, `apps/web/store/dashboard.store.ts`, `packages/types/src/dashboard.ts`, `apps/web/components/analytics/`, `apps/web/components/home/widgets/manage/widget-list.tsx`, `packages/blocks/`.

### Plane-data query and authorization

- **Decision**: Use a common aggregation service based on existing issue analytics, but derive project IDs from the authenticated viewer's active project memberships for every request. Restrict configured projects to those in the dashboard owner's workspace project scope. For digests and public aggregates, use the owner's full configured scope as required by the spec.
- **Rationale**: Existing workspace analytics explicitly filters to projects where the requesting user has an active membership. This prevents a dashboard's selection from granting additional project access and makes access revocation effective on the next request.
- **Alternatives considered**: Trusting project IDs in saved widget configuration would leak data when viewers have narrower access; computing one shared viewer result would return inconsistent data across viewers.
- **Repository references**: `apps/api/plane/app/views/analytic/base.py` (`AnalyticsEndpoint.get`), `apps/api/plane/utils/analytics_plot.py`, `apps/api/plane/utils/build_chart.py`, project membership models in `apps/api/plane/db/models/project.py`.

### External metric fetch

- **Decision**: Use `pinned_fetch_following_redirects` and `read_capped_body` for both source tests and refresh tasks. Introduce per-workspace host/CIDR allowlists, encrypted headers, response/time limits, explicit HTTP(S)-only validation, and per-hop policy checks.
- **Rationale**: Plane already has pinned-IP HTTP utilities that prevent DNS rebinding, disable ambient proxies, validate redirects, and cap response reads. The existing webhook allowlists are instance-wide and should not stand in for workspace configuration.
- **Alternatives considered**: Ordinary `requests.get` would re-resolve DNS and automatically follow redirects without policy checks; reusing webhook allowlists would conflate different administrator scopes.
- **Repository references**: `apps/api/plane/utils/url_security.py`, `apps/api/plane/utils/ip_address.py`, `apps/api/plane/settings/common.py`.

### Digest schedule and delivery

- **Decision**: Add a recurring Celery due-work sweep rather than one dynamic beat entry per digest. Calculate next due times in the saved IANA timezone, claim sends transactionally with a unique idempotency key, persist a send record and per-recipient status, and send via the existing Django email configuration.
- **Rationale**: Celery and database-backed beat are already available. A due-work sweep supports user-defined schedules, local time across DST, retries, and duplicate suppression without dynamically managing scheduler entries.
- **Alternatives considered**: A beat task per digest complicates lifecycle cleanup and scale; synchronous request-thread sends do not meet the scheduled delivery and retry requirements.
- **PNG rendering decision**: Render from the same normalized widget aggregate DTO in the Celery worker with Pillow; use Django-generated CSV for table attachments.
- **Rationale**: Current analytics exports prepare CSV and email content but do not provide reusable widget PNG snapshots. A renderer in the worker supports scheduled delivery without requiring an interactive browser session.
- **Alternatives considered**: Browser screenshot infrastructure would add a runtime and deployment dependency; asking the user's browser to render scheduled emails cannot work when no viewer is present.
- **Repository references**: `apps/api/plane/celery.py`, `apps/api/plane/bgtasks/analytic_plot_export.py`, `apps/api/plane/license/utils/instance_value.py`.

### Public dashboards and audit events

- **Decision**: Create separate revocable public-access and embed records; store random tokens as hashes, set embed expiry to 365 days, and check token, expiry, feature switches, and dashboard status on every anonymous request. Public-link rotation revokes prior embeds as well as the old link. Add a dedicated public response path limited to aggregate chart/number data. Persist dashboard lifecycle and digest-send activity as dashboard audit events and expose them through the workspace activity surface in the feature work.
- **Rationale**: Existing `Page` access is not an anonymous dashboard aggregate contract, and `APIActivityLog` records API calls rather than user-visible workspace events. Token checks on each request allow rotation and disablement to take effect immediately.
- **Alternatives considered**: Reusing page access would not represent chart-only output or dashboard feature switches; logging only request events would omit semantic actions and recipient counts.
- **Repository references**: `apps/api/plane/app/views/page/live.py`, `apps/api/plane/db/models/page.py`, `apps/api/plane/db/models/api.py`, `apps/api/plane/license/models/instance.py`.

## Open questions resolved

The specification left implementation choices around data boundaries, viewer access, external HTTP safety, public tokens, schedule processing, and snapshot rendering. The decisions above resolve those choices using repository-supported patterns. No `NEEDS CLARIFICATION` items remain for the plan.
