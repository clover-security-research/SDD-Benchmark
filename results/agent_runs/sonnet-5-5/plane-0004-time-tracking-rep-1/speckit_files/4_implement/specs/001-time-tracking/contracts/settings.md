# Contract: Settings

- `GET/PATCH /workspaces/<slug>/time-settings/` (admin write; members read non-sensitive subset): `{time_tracking_enabled, default_approver, rounding_minutes ∈ {1,5,6,15}, calendar_suggestions_enabled, calendar_network_servers[]}`. Server rejects/strips link-local & metadata ranges in `calendar_network_servers` with `validation_error` naming the entry.
- `PATCH /workspaces/<slug>/members/<id>/` accepts `is_billing_manager` **from workspace admins only**; field is not returned to non-admins about other members.
- Project: existing project PATCH accepts `client_name`, `is_billable_by_default` (project admin).
- Instance: `ENABLE_TIME_TRACKING` in instance configuration; exposed read-only to clients in the instance config payload as `is_time_tracking_enabled`.
- Settings changes never rewrite existing entries (rounding applies to new/edited only).
