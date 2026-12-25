# Research: Workspace Dashboards

Constitution is an unfilled template; no clarifications were outstanding after reading the spec. Decisions below were made autonomously, based on a review of the existing codebase.

## R1 – Naming vs. legacy dashboard models
- **Decision**: New models `WorkspaceDashboard`, `WorkspaceDashboardMember`, `WorkspaceDashboardWidget`, `WorkspaceDashboardDigest`, `WorkspaceDashboardDigestRecipient`, `WorkspaceDashboardDigestLog`, `WorkspaceDashboardSettings`; tables prefixed `workspace_dashboard`. Legacy `DeprecatedDashboard*` untouched.
- **Rationale**: Avoid clashing with the renamed legacy tables/classes; migration stays additive (spec assumption).
- **Alternatives**: Reuse legacy tables (different shape, deprecated); drop legacy (violates "no data modified").

## R2 – Per-viewer visibility and cache scoping (FR-014/015, SC-004)
- **Decision**: `utils/dashboards/visibility.py` returns the viewer's accessible project IDs using the same rule as workspace Analytics (active `ProjectMember` rows; guests only projects they are members of). Effective projects = `widget.projects ∩ viewer_projects`. Cache key = `dash:res:{widget_id}:{widget_version}:{sha256(sorted visible project ids)}:{filters_hash}`; the user id is *not* in the key (high hit rate across equally-scoped viewers) but the project-set hash is. Widget edit bumps `version` → old keys unreachable (FR-015). TTL 10 min.
- **Rationale**: Equal scope ⇒ identical figures, so sharing is safe and meets SC-003; differing scope never collides.
- **Alternatives**: Per-user key (low hit rate, fails SC-003); owner-scoped cache + post-filter (cannot narrow aggregates).
- Viewers with an empty effective set get a `no_data` marker, not zeros (edge case).

## R3 – Role model and permissions (FR-003/004/005)
- **Decision**: `permissions/dashboard.py` with helpers `can_view`, `can_edit` (owner/editor), `can_manage` (owner or workspace admin). Private/Specific/Workspace access evaluated in a single queryset (`visible_dashboards(user, workspace)`) used for list and detail; detail on non-visible returns 404 (FR-010). Workspace admin without view rights can only hit manage endpoints (transfer, sharing, public off, delete), not content endpoints.
- **Rationale**: Matches existing `allow_permission` + `ROLE` pattern.
- Every request re-checks membership (no long-lived grants) → FR-009 satisfied by construction, including data/export/refresh calls.

## R3b – Feature flag (FR-039)
- **Decision**: No feature-flag framework exists in the repo. Workspace flag = `WorkspaceDashboardSettings.is_enabled` (default false, flipped by ops/admin shell for rollout); exposed through a workspace feature endpoint consumed by the sidebar. Instance toggles `ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRIC_WIDGETS` added to `instance_config_variables/core.py` (default "1") and read through `InstanceConfiguration` with a short cache.
- **Alternatives**: Third-party flag service (new infra, unjustified).

## R4 – External metric fetching and SSRF (FR-018–026, SC-010)
- **Decision**: Reuse `plane.utils.url_security.pinned_fetch_following_redirects` (resolve → validate → pin IP → manual redirect handling), `max_redirects=5`, GET, `timeout=10`, `read_capped_body(…, 1 MB, 10 s)`. Save-time validation reuses webhook validators (`validate_schema`, `validate_domain`) plus `validate_url`. Allow-list passed as `allowed_ips` = workspace internal sources only when `settings.IS_MULTI_TENANT` (instance config) is false; cloud metadata / link-local always stay blocked (filter allow-list entries overlapping 169.254.0.0/16, fd00:ec2::/…, and `is_link_local`). Fetch runs only in Celery (never in a view) except Test connection, which runs synchronously with the same client.
- **Open point resolved**: the multi-tenant flag is an instance-level setting (spec assumption); implemented as env/instance config `IS_MULTI_TENANT` default false.
- Header value: encrypted at rest with the project's existing field-encryption/`SECRET_KEY`-derived Fernet helper (add `utils/dashboards/secrets.py` if none), stored with `header_host` = host it was saved for; sent only if current host == `header_host`; never serialised (serializer exposes `header_secret_set: bool`); redaction removes the value from excerpts/logs.
- Last good value, history (≤ 48 points), `last_error` (status + redacted excerpt ≤ 1 KB) stored on the widget row; viewers get a generic stale flag.

## R5 – Public page, embeds, revocation (FR-033–038, SC-006/007)
- **Decision**: Dashboard has `public_anchor` (random, unique) and `share_generation` (int). Embed token = PyJWT-signed `{did, gen, exp ≤ 365 d}` (signing key derived from `SECRET_KEY` with a dedicated salt). Public endpoints (space app) verify signature, then read **share state from Redis** (`dash:share:{dashboard_id}` → `{enabled, generation, owner_projects_hash}`, TTL 60 s, populated on miss by one DB read). Public payload served from Redis (`dash:pub:{dashboard_id}:{generation}:{layout_version}`), filled by the refresher and on first miss. State-changing actions (toggle off, rotate → generation+1, delete, owner removal, workspace/instance disable) write the new state to cache immediately and the TTL bounds the worst case at 60 s even if invalidation is missed.
- **Rationale**: Gives ≤ 1 min revocation, zero DB per hit when warm, and embeds issued earlier die with the generation bump.
- **Alternatives**: Stateless long-lived JWT only (not revocable); DB lookup per visit (violates FR-038).
- Public computation scope = dashboard owner's accessible projects at refresh time (FR-035); payload passes through `redaction.py` whitelisting (type, title, layout, aggregates, labels, unit, stale flag; Tables → row count; assignee labels = display name only).
- Embeds served with `frame-ancestors *` only on the embed route; headers `Cache-Control: public, max-age=30`, `X-Robots-Tag: noindex`.

## R6 – Digests (FR-027–032, SC-008)
- **Decision**: Celery beat task `dispatch_due_digests` every minute: select digests whose next-due time (computed from frequency/time/timezone via `zoneinfo`; monthly day clamped to month length) ≤ now and `last_sent_at` < due; enqueue one `send_digest_to_recipient` task per recipient (parallel, so ≤ 2 min). Each task renders using the recipient class: member → viewer scope of that member; external → `redaction` + author's project scope. Idempotency via `DigestLog` unique (digest, recipient, scheduled_for). Send-now endpoint enqueues the same tasks with trigger=`manual`, throttled (DRF throttle, 3/min per dashboard-user + Redis lock). Unsubscribe link = signed token (recipient id) → anonymous endpoint sets `unsubscribed_at`.
- Email via existing `plane.utils.email`/`EmailMultiAlternatives` setup; sender name from `WorkspaceDashboardSettings.digest_sender_name`. Recipients de-duplicated by lower-cased email; member removed/inactive → skipped.
- PNG attachments: rendered with **matplotlib (Agg)** in-process using result series (new dep via `uv add`). Light theme. External copies contain no titles/labels beyond aggregate labels.
- **Alternatives**: headless browser screenshots (heavy ops footprint, risk of leaking authenticated context); Pillow-only drawing (poor charts).

## R7 – CSV export (FR-016)
- **Decision**: Authenticated endpoint streams CSV (ID, title, state, assignee, due date) restricted to viewer's accessible projects, capped (10k rows), prefixing cells that begin with `= + - @` (also tab/CR) with `'`. Not routed under `space`.

## R8 – Background refresh (FR-043, SC-009)
- **Decision**: Beat every 10 min `refresh_active_dashboards`: select dashboards with `last_opened_at ≥ now-7d` (updated, debounced to 1/min, on app/presentation/public/embed loads), fan out in batches of dashboards via a Celery group; for each distinct scope (owner scope for public, plus the scopes recently seen — tracked as a small Redis set `dash:scopes:{id}`) recompute widgets into cache. External metrics refresh on their own interval via a per-minute beat that finds widgets due. Prometheus-style metrics emitted through the existing logging/OTLP utilities.

## R9 – Audit and metrics (FR-040/041)
- **Decision**: A lightweight `WorkspaceDashboardActivity` table (see data-model.md) records action, actor, dashboard, metadata. Digest sends logged in `DigestLog`. Metrics emitted as structured log events/OTLP counters named per FR-041.

## R10 – Frontend
- **Decision**: Web: new route under `(projects)/dashboards`; store in `apps/web/core/store`; service class like other `*.service.ts`; grid via the layout library already in the web app if one exists, otherwise a CSS-grid implementation with pointer-drag (avoids a new dependency); charts via the chart components used by Analytics. Presentation mode uses the Fullscreen API + 5-min interval refetch. Space: separate read-only renderer reusing chart components, no drill-in/filters/CSV. Sidebar entry uses the pre-existing translation key and is hidden when the flag is off. Admin app: two toggles on instance settings.
- Viewer filters (date, priority, label, assignee) are URL/query state only, never persisted (FR-007).

## R11 – Optimistic concurrency (edge case)
- **Decision**: Each widget has `version`; PATCH carries `If-Match`/`version`; mismatch → 409 with a conflict message (later saver warned); different widgets edit independently (per-widget rows), layout saved per widget position in a single bulk call that touches only changed widgets.

## R12 – Widget editor project picker (FR-013)
- **Decision**: `GET /dashboards/{id}/project-options` returns only the editor's projects. Dashboard/widget payloads for editors include for non-accessible projects only `{id: null-less placeholder, restricted: true}` counts with an opaque per-widget placeholder id — never names. Saving keeps placeholders unless explicitly removed; the server re-adds hidden projects the client could not see so edits cannot silently drop them.
