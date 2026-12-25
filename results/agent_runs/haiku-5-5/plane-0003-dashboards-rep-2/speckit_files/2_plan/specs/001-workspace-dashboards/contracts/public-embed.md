# Contract: Public page and embeds (logged-out)

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

These routes need no sign-in. They are read-only and return only owner-view aggregates (D12, Assumption 5). No work-item titles, comments, names, or contact details appear in any payload (FR-033, SC-006).

## Management (authenticated, owner or workspace admin)

Under `apps/api` at `plane/app/views/dashboard/public.py`.

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `dashboards/{id}/public-link/` | owner, editor, ws_admin | Returns `{is_enabled, anchor, public_version, public_url}`. Editors see the link and can copy it (FR-031). |
| POST | `dashboards/{id}/public-link/enable/` | owner, ws_admin | Creates or enables the link. Refused with `403 public_disabled` when the instance or workspace switch is off (FR-030, FR-039). Writes activity (FR-041). |
| POST | `dashboards/{id}/public-link/disable/` | owner, ws_admin | Sets `is_enabled = false` and increments `public_version` (FR-035). Writes activity. |
| POST | `dashboards/{id}/public-link/rotate/` | owner, ws_admin | New `anchor`; increments `public_version`; old link and all embed codes stop working (FR-034). |
| POST | `dashboards/{id}/embed-code/` | owner, editor, ws_admin | Issues a signed embed code valid for 365 days (FR-036). Returns `{code, embed_snippet, expires_at}`. Editors can call this at any time (FR-031). Refused when link is off: `409 public_link_off`. |

Editors have no enable, disable, or rotate control (FR-037).

## Public reads (AllowAny)

Under `apps/api` at `plane/app/views/dashboard/public.py`, and consumed by `apps/space`.

| Method | Path | Behavior |
|---|---|---|
| GET | `public/dashboards/{anchor}/` | Dashboard name, description, sharing-independent layout, widget list with owner-view results. Returns `404` when the anchor is unknown, rotated, or disabled. |
| GET | `public/dashboards/{anchor}/widgets/{widget_id}/` | One widget's owner-view result. Table widgets return `row_count` only, no rows (FR-032). No CSV link. |
| GET | `public/dashboards/{anchor}/widgets/{widget_id}/png/` | PNG download allowed for public visitors (FR-032, Assumption 12). |
| GET | `public/embed/{signed_code}/` | Same payload as the public page, authorized by the embed code. Checks `public_version` against a Redis cache (30 s TTL, D5) and falls back to the database on miss. Refused with `404` when `public_version` no longer matches or link is disabled (SC-004). |
| GET | `public/embed/{signed_code}/widgets/{widget_id}/png/` | PNG for embed. |

### Response rules

- Widgets with external sources show only the last good value and unit. The warning badge shows a generic message; no status, excerpt, URL, or header is returned (FR-023, FR-022).
- Table widgets show `row_count` only (FR-032).
- Dashboard with no widgets: returns `widgets: []` and `empty_state: true` so the client can show the empty-state message (Edge Cases).
- Owner unavailable (not a workspace member or no project access): returns `503 owner_unavailable` with `retry_after_hint` and no data (Assumption 8).
- Responses set `Cache-Control: no-store` for the JSON endpoints and `public, max-age=30` for PNG endpoints.
- Responses send `X-Robots-Tag: noindex` so public pages are not indexed.

### Revocation timing

Disabling or rotating increments `public_version`. The embed path reads the cached version (30 s TTL), so a disabled or rotated link stops rendering within 1 minute (FR-035, SC-004). The public anchor path reads the database directly, so the public page stops at once.

## Embed snippet

```html
<iframe src="https://{space-host}/dashboards/embed/{signed_code}" width="100%" height="640" loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe>
```

The embed route in `apps/space` renders read-only with no sign-in (US5-4). It has no navigation and no edit controls.

## Limits

- Public and embed reads share the owner-view snapshot cache with digests (D4, scope `owner`).
- Rate limit: 60 requests per minute per IP on public and embed routes, using the existing throttle classes in `plane/throttles`.
