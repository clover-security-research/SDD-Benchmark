# Contract: Calendar suggestions

| Method & path | Purpose |
|---|---|
| `GET    /workspaces/<slug>/calendar-feed/` | `{connected, host, last_synced_at, last_status, last_response_excerpt?, paused, retry_after?}`. Never returns the address. Hidden (404 `feature_disabled`) when workspace switch is off |
| `PUT    …/calendar-feed/` body `{url}` | Connect/replace; validates scheme http/https, stores encrypted; resumes if paused; triggers first sync |
| `DELETE …/calendar-feed/` | Deletes address and unconverted suggestions |
| `POST   …/calendar-feed/sync/` | Sync now; `429 {error: "sync_throttled", retry_after}` within 60 s |
| `GET    …/calendar-suggestions/?week=` | Suggestions for current/previous week: `{id, title, start, end, minutes, issue?{identifier,title}}` |
| `POST   …/calendar-suggestions/<id>/convert/` body `{issue?, duration?}` | Creates `calendar`-source entry; `week_locked` leaves suggestion available |
| `POST   …/calendar-suggestions/<id>/dismiss/` | Dismiss |

`last_response_excerpt` is ≤ 2 KB, text only, and **null** when the failure was a blocked destination (only `last_status` = error name, e.g. `BlockedDestination`, `Timeout`, `TooLarge`, `TooManyRedirects`, `HTTP 503`).
