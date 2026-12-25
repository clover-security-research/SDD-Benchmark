# Contract: Internal interfaces

## `VisibilityScope` (`plane/utils/dashboards/scope.py`)
```
VisibilityScope.for_user(user, workspace, widget_project_ids) -> VisibilityScope
VisibilityScope.for_external_digest(owner, author, workspace, widget_project_ids)
VisibilityScope.for_public_share(owner, workspace, widget_project_ids)
scope.project_ids, scope.restricted_guest_projects, scope.is_empty, scope.hash
```
Rule: the only way to run `compute_widget`. `compute_widget(widget, scope, filters)` has no user parameter.

## `compute_widget(widget, scope, filters) -> WidgetResult`
Returns `{status, series, total, meta}`. `status=no_data` when `scope.is_empty`. Writes and reads the scoped cache itself.

## Cache keys
`dash:res:{ws}:{widget}:{version}:{filters_hash}:{scope_hash}` (TTL 300 s); `dash:share:{share_id}` (TTL 30 s); `dash:digest-lock:{digest}:{occurrence}` (dedupe).

## `fetch_external_metric(widget, *, testing=False) -> FetchOutcome`
Wraps `pinned_fetch_following_redirects` (`timeout=10`, `max_redirects=5`) and `read_capped_body(1 MB)`. `allowed_ips` = workspace internal sources minus loopback, link-local and metadata. Raises/returns typed failures; error text is scrubbed of header values.

## Celery tasks and beat
- `dashboard_external_scan` every 60 s; `dashboard_external_fetch(widget_ids)`.
- `dashboard_digest_scan` every 60 s; `dashboard_digest_send(digest_id, trigger)`; `dashboard_digest_send_recipient(run_id, recipient_id)`.
- `dashboard_activity_log(...)`.

## Tokens
`make_embed_token(share) / verify_embed_token(token)` and `make_unsubscribe_token(digest, recipient)` use `django.core.signing.TimestampSigner` with distinct salts (`dashboards.embed`, `dashboards.unsubscribe`).

## Web
`DashboardStore` (MobX, `apps/web/store/dashboards`) holds dashboards, widgets and personal (unsaved) filters; viewer filters are sent as query params and never PATCHed. Service in `packages/services` following `dashboard/`. Strings use `useTranslation` keys under `dashboards.*` in `packages/i18n/src/locales/<lang>/`.
