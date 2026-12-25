# Contracts

Conventions shared by every contract file.

- App endpoints live under `/api/workspaces/<slug>/…` (session auth, `plane/app/urls/time_tracking.py`). Public API mirrors entries under `/api/v1/workspaces/<slug>/projects/<project_id>/work-items/<issue_id>/time-entries/` (API-key auth, acts as the key owner).
- Errors: `{"error": "<code>", "detail": "<human message>"}`. Shared codes: `time_tracking_disabled` (400), `feature_disabled` (404), `work_item_not_found` (404, always identical), `week_locked` (409), `week_changed` (409), `forbidden` (403), `validation_error` (400).
- **Privacy rule**: any field named in a "Rates" block below is present **only** when the caller is a workspace admin or billing manager; for everyone else the key is absent (never null/0).
- Minutes are integers; dates are ISO `YYYY-MM-DD`; timestamps ISO 8601 UTC.
